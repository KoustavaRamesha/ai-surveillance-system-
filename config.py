import os
import logging
from dotenv import load_dotenv

# Load variables from .env
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("surveillance-config")

# Twilio Configuration
TWILIO_SID = os.getenv("TWILIO_SID")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN")
TWILIO_FROM = os.getenv("TWILIO_FROM")
TWILIO_TO = os.getenv("TWILIO_TO")

# MongoDB Configuration
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "surveillance")

# API Configuration
API_PORT = int(os.getenv("API_PORT", "8000"))
API_KEY = os.getenv("API_KEY")

if not API_KEY:
    logger.critical("CRITICAL: API_KEY is missing from environment. Application cannot start securely.")
    raise ValueError("Missing environment variable: API_KEY")

DASHBOARD_URL = os.getenv("DASHBOARD_URL", "http://localhost:5173")

# Video Source Configuration
_video_src = os.getenv("VIDEO_SOURCE", "0")
VIDEO_SOURCE = int(_video_src) if _video_src.isdigit() else _video_src
