"""
Configuration module for File Manager Application
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Application settings
APP_NAME = "File Manager Pro"
APP_VERSION = "1.0.0"
APP_AUTHOR = "Developer"

# API Configuration
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
DEFAULT_MODEL = "claude-3-5-sonnet-20241022"

# GUI Configuration
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 800
WINDOW_TITLE = f"{APP_NAME} v{APP_VERSION}"

# File Manager Configuration
SUPPORTED_DOCUMENT_TYPES = [".pdf", ".jpg", ".jpeg", ".png", ".tiff", ".tif"]
MAX_FILE_SIZE_MB = 20  # Maximum file size for AI analysis
CACHE_DIR = Path.home() / ".file_manager_cache"

# Create cache directory if it doesn't exist
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FILE = CACHE_DIR / "app.log"

# File sorting options
SORT_OPTIONS = ["Название", "Тип файла", "Дата изменения", "Размер", "Версия"]
