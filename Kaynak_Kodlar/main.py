import sys
import os

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

import cv2
import time
import logging
import threading
import config
from detector import CameraDetector
from telegram_sender import start_command_listener, send_telegram_photo, send_telegram_message

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app.log", encoding="utf-8"),
        logging.StreamHandler(sys.stderr)
    ]
)

# Global variables for sharing frames safely between threads
frame_lock = threading.Lock()
latest_frame = None
photo_requested = False

def handle_telegram_photo_request():
    """Callback triggered when the user sends a /resim command via Telegram."""
    global photo_requested
    with frame_lock:
        photo_requested = True

def main():
    global latest_frame, photo_requested

    # Validate configurations
    is_valid, errors = config.validate_config()
    if not is_valid:
        logging.error("Configuration Validation Failed:")
        for err in errors:
            logging.error(f" - {err}")
        logging.error("Please configure the .env file with your Telegram credentials before running.")
        return

    logging.info("Initializing camera...")
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    if not cap.isOpened():
        logging.error(f"Could not open camera index {config.CAMERA_INDEX}.")
        return

    # Warmup camera
    time.sleep(1.0)
    
    # Initialize Detector
    detector = CameraDetector(motion_threshold=config.MOTION_THRESHOLD)
    
    # Start Telegram Command Listener
    start_command_listener(handle_telegram_photo_request)
    
    send_telegram_message("Güvenlik Kamerası uygulaması başarıyla başlatıldı! 🎥")
    logging.info("Security camera system is running. Press Ctrl+C to stop.")

    last_alert_time = 0
    frame_interval = 1.0 / config.PROCESS_FPS
    
    try:
        while True:
            start_time = time.time()
            
            # Read frame
            ret, frame = cap.read()
            if not ret or frame is None:
                logging.warning("Failed to grab frame. Retrying...")
                detector.reset_reference()
                time.sleep(1)
                continue

            # Update latest frame for manual requests
            with frame_lock:
                latest_frame = frame.copy()

            # Process frame for detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (21, 21), 0)

            # Check if current time is within active hours
            from datetime import datetime
            current_hour = datetime.now().hour
            if config.ACTIVE_HOURS_START <= config.ACTIVE_HOURS_END:
                is_active_hour = config.ACTIVE_HOURS_START <= current_hour < config.ACTIVE_HOURS_END
            else:  # overnight range, e.g. start=22, end=8
                is_active_hour = current_hour >= config.ACTIVE_HOURS_START or current_hour < config.ACTIVE_HOURS_END

            # Check Motion Detection only during active hours (Stage 1 - Very lightweight)
            has_motion = detector.detect_motion(gray) if is_active_hour else False
            
            
            current_time = time.time()
            alert_cooldown_passed = (current_time - last_alert_time) > config.DETECTION_COOLDOWN_SECONDS

            if has_motion and alert_cooldown_passed:
                # Run Human Detection (Stage 2 - Heavy, only run when needed)
                has_human, boxes = detector.detect_human(frame)
                
                if has_human:
                    logging.info("Human detected! Preparing Telegram alert...")
                    
                    # Draw boxes on the alert frame
                    alert_frame = frame.copy()
                    for (x, y, w, h) in boxes:
                        cv2.rectangle(alert_frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
                        cv2.putText(alert_frame, "Insan Algilandi", (x, y - 10), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                    
                    # Encode to JPEG
                    is_encoded, buffer = cv2.imencode('.jpg', alert_frame)
                    if is_encoded:
                        photo_bytes = buffer.tobytes()
                        send_telegram_photo(
                            photo_bytes, 
                            caption=f"⚠️ UYARI: Hareket ve İnsan Algılandı!\nSaat: {time.strftime('%H:%M:%S')}"
                        )
                        last_alert_time = current_time
                    else:
                        logging.error("Failed to encode detection frame.")

            # Check if there is an on-demand request from Telegram
            should_send_manual_photo = False
            with frame_lock:
                if photo_requested:
                    should_send_manual_photo = True
                    photo_requested = False

            if should_send_manual_photo:
                logging.info("Processing manual photo request...")
                with frame_lock:
                    capture_to_send = latest_frame.copy() if latest_frame is not None else None
                
                if capture_to_send is not None:
                    # Draw a timestamp or header
                    cv2.putText(capture_to_send, f"Anlik Goruntu: {time.strftime('%Y-%m-%d %H:%M:%S')}", 
                                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    is_encoded, buffer = cv2.imencode('.jpg', capture_to_send)
                    if is_encoded:
                        send_telegram_photo(buffer.tobytes(), caption="📸 İstediğiniz anlık görüntü.")
                    else:
                        logging.error("Failed to encode manual request frame.")
                        send_telegram_message("Görüntü kodlanırken bir hata oluştu.")
                else:
                    send_telegram_message("Kameradan henüz görüntü alınamadı.")

            # Enforce FPS limit to save power
            elapsed = time.time() - start_time
            sleep_time = max(0.01, frame_interval - elapsed)
            time.sleep(sleep_time)

    except KeyboardInterrupt:
        logging.info("Shutting down security camera...")
        send_telegram_message("Güvenlik Kamerası uygulaması sonlandırıldı. 🔴")
    finally:
        cap.release()
        logging.info("Camera released. Goodbye.")

if __name__ == "__main__":
    main()
