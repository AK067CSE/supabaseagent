
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Set UTF-8 encoding for console output (Windows compatibility)
if sys.platform == 'win32' and not hasattr(sys.stdout, 'buffer'):
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Load environment variables from .env file
load_dotenv()

# Google API Configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

# Model configuration
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gemini-2.5-flash")
DEFAULT_TEMPERATURE = float(os.getenv("DEFAULT_TEMPERATURE", "0.3"))

# Assistant configuration
ASSISTANT_ID = os.getenv("ASSISTANT_ID", "")
DEFAULT_DURATION_MINUTES = int(os.getenv("DEFAULT_DURATION_MINUTES", "30"))
DEFAULT_TIMEZONE = os.getenv("DEFAULT_TIMEZONE", "Asia/Kolkata")

# Backend API configuration
APPOINTMENT_BACKEND_URL = os.getenv("APPOINTMENT_BACKEND_URL", "")
USER_BACKEND_URL = os.getenv("USER_BACKEND_URL", "")

# Streamlit UI configuration
STREAMLIT_TITLE = "AI Booking Assistant"
STREAMLIT_ICON = "robot"
STREAMLIT_LAYOUT = "centered"

# Validation constants
MIN_BOOKING_ADVANCE_HOURS = 1
MAX_BOOKING_ADVANCE_DAYS = 180
BUSINESS_HOURS_START = 9  # 9 AM
BUSINESS_HOURS_END = 18   # 6 PM