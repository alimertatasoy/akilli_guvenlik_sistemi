import cv2
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class CameraDetector:
    def __init__(self, motion_threshold=1000):
        self.motion_threshold = motion_threshold
        self.avg_frame = None
        
        # Initialize OpenCV HOG Human Detector
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        logging.info("HOG Human Detector initialized.")

    def reset_reference(self):
        """Resets the background model."""
        self.avg_frame = None

    def detect_motion(self, frame_gray):
        """
        Detects if there is significant motion compared to the running average.
        Returns: (has_motion, motion_delta_visualization)
        """
        # If the average frame is None, initialize it
        if self.avg_frame is None:
            self.avg_frame = frame_gray.copy().astype("float")
            return False

        # Accumulate the weighted average between the current frame and previous frames
        # 0.5 represents the learning rate (how fast the background model updates)
        cv2.accumulateWeighted(frame_gray, self.avg_frame, 0.5)
        frame_delta = cv2.absdiff(frame_gray, cv2.convertScaleAbs(self.avg_frame))

        # Threshold the delta image
        thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)[1]
        thresh = cv2.dilate(thresh, None, iterations=2)

        # Count the number of non-zero pixels
        motion_pixel_count = cv2.countNonZero(thresh)
        has_motion = motion_pixel_count > self.motion_threshold
        
        if has_motion:
            logging.debug(f"Motion detected! Pixel diff count: {motion_pixel_count}")
            
        return has_motion

    def detect_human(self, frame):
        """
        Detects humans in the frame using HOG + SVM.
        Returns: (has_human, list_of_bounding_boxes)
        """
        # Resize frame for faster HOG detection (HOG can be slow on large images)
        height, width = frame.shape[:2]
        max_width = 400
        
        if width > max_width:
            scale = max_width / float(width)
            resized_frame = cv2.resize(frame, (max_width, int(height * scale)))
        else:
            scale = 1.0
            resized_frame = frame.copy()

        # Run HOG detector
        (rects, weights) = self.hog.detectMultiScale(
            resized_frame, 
            winStride=(8, 8), 
            padding=(8, 8), 
            scale=1.05
        )

        has_human = len(rects) > 0
        
        # Scale rectangles back to original frame size
        scaled_rects = []
        if has_human:
            logging.info(f"Human detected in frame! Count: {len(rects)}")
            for (x, y, w, h) in rects:
                scaled_rects.append((
                    int(x / scale),
                    int(y / scale),
                    int(w / scale),
                    int(h / scale)
                ))
                
        return has_human, scaled_rects
