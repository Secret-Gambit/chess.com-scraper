"""
Application configuration and constants.
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = DATA_DIR / "outputs"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Default file paths
DEFAULT_USERNAME_FILE = DATA_DIR / "usernames.txt"
DEFAULT_OUTPUT_FILE = OUTPUT_DIR / "chess_dataset.pgn"
DEFAULT_META_FILE = OUTPUT_DIR / "chess_dataset.jsonl"
DEFAULT_PROGRESS_FILE = OUTPUT_DIR / "progress.json"

# HTTP Settings
DEFAULT_HEADERS = {
    "User-Agent": "ChessScraper/2.0 (educational purposes; contact: your.email@example.com)"
}
DEFAULT_TIMEOUT = 15
MAX_RETRIES = 3
BACKOFF_FACTOR = 0.5

# Rate limiting (seconds between requests)
RATE_LIMIT = {
    "chess.com": 0.2,
    "lichess": 0.1,
}

# Style analysis thresholds
STYLE_THRESHOLDS = {
    "aggressive_sacrifice": 1,  # Sacrifices per game
    "aggressive_tactical": 3,   # Tactical moves per game
    "aggressive_check": 5,      # Checks per game
}

# GUI Settings
GUI_SETTINGS = {
    "theme": "cosmo",  # ttkbootstrap theme
    "window_width": 1000,
    "window_height": 800,
    "min_width": 800,
    "min_height": 600,
    "log_refresh_ms": 100,
}

# Version info
VERSION = "2.0.0"
APP_NAME = "Chess Multi-Platform Scraper"

# Rating brackets for balancing
DEFAULT_RATING_BRACKETS = [
    (2200, 2300),
    (2300, 2400),
    (2400, 2500),
    (2500, 3000),
]
