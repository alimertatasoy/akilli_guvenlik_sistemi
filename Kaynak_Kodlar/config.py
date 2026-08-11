import os
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
DETECTION_COOLDOWN_SECONDS = int(os.getenv("DETECTION_COOLDOWN_SECONDS", "30"))
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
PROCESS_FPS = float(os.getenv("PROCESS_FPS", "1.0"))
MOTION_THRESHOLD = int(os.getenv("MOTION_THRESHOLD", "1000"))
ACTIVE_HOURS_START = int(os.getenv("ACTIVE_HOURS_START", "0"))
ACTIVE_HOURS_END = int(os.getenv("ACTIVE_HOURS_END", "24"))

def validate_config():
    errors = []
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "your_telegram_bot_token_here":
        errors.append("TELEGRAM_BOT_TOKEN is not configured or has default placeholder value.")
    if not TELEGRAM_CHAT_ID or TELEGRAM_CHAT_ID == "your_telegram_chat_id_here":
        errors.append("TELEGRAM_CHAT_ID is not configured or has default placeholder value.")
    if not (0 <= ACTIVE_HOURS_START <= 23):
        errors.append(f"ACTIVE_HOURS_START must be between 0 and 23 (got {ACTIVE_HOURS_START}).")
    if not (0 <= ACTIVE_HOURS_END <= 24):
        errors.append(f"ACTIVE_HOURS_END must be between 0 and 24 (got {ACTIVE_HOURS_END}).")
    return len(errors) == 0, errors

