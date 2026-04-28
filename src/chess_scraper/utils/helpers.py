"""
Helper utilities for file operations and data processing.
"""
import hashlib
import json
import os
from pathlib import Path
from typing import Dict, Any, Set, List, Optional

from ..config import DEFAULT_PROGRESS_FILE


def hash_game(game_data: Dict[str, Any]) -> str:
    """
    Generate a unique hash for a game.
    
    Args:
        game_data: Game dictionary with url, end_time, white, black, etc.
        
    Returns:
        MD5 hash string
    """
    url = game_data.get("url", "")
    end_time = str(game_data.get("end_time", ""))
    white = game_data.get("white_username", game_data.get("white", ""))
    black = game_data.get("black_username", game_data.get("black", ""))
    
    key = f"{url}|{end_time}|{white}|{black}"
    return hashlib.md5(key.encode("utf-8")).hexdigest()[:16]


def load_usernames(filepath: str) -> List[str]:
    """
    Load usernames from a text file.
    
    Args:
        filepath: Path to the username file
        
    Returns:
        List of non-empty username strings
    """
    path = Path(filepath)
    if not path.exists():
        return []
    
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def save_progress(progress: Dict[str, Any], filepath: Optional[str] = None) -> None:
    """
    Save progress to a JSON file.
    
    Args:
        progress: Dictionary containing progress data
        filepath: Optional custom path, defaults to config.PROGRESS_FILE
    """
    path = Path(filepath or DEFAULT_PROGRESS_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, "w", encoding="utf-8") as f:
        json.dump(progress, f, indent=2)


def load_progress(filepath: Optional[str] = None) -> Dict[str, Any]:
    """
    Load progress from a JSON file.
    
    Args:
        filepath: Optional custom path, defaults to config.PROGRESS_FILE
        
    Returns:
        Progress dictionary or empty dict if file doesn't exist
    """
    path = Path(filepath or DEFAULT_PROGRESS_FILE)
    
    if not path.exists():
        return {}
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def load_existing_hashes(meta_filepath: str) -> Set[str]:
    """
    Load existing game hashes from a metadata file.
    
    Args:
        meta_filepath: Path to the JSONL metadata file
        
    Returns:
        Set of existing hash strings
    """
    hashes = set()
    path = Path(meta_filepath)
    
    if not path.exists():
        return hashes
    
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
                h = obj.get("hash")
                if h:
                    hashes.add(h)
            except json.JSONDecodeError:
                continue
    
    return hashes


def archive_in_range(archive_url: str, date_from: Optional[Any], date_to: Optional[Any]) -> bool:
    """
    Check if an archive URL falls within a date range.
    
    Args:
        archive_url: Archive URL (e.g., https://api.chess.com/.../2024/01)
        date_from: Optional start date (datetime)
        date_to: Optional end date (datetime)
        
    Returns:
        True if archive is within range
    """
    from datetime import datetime
    
    # Parse year/month from URL
    parts = archive_url.rstrip("/").split("/")
    if len(parts) < 2:
        return True
    
    try:
        year = int(parts[-2])
        month = int(parts[-1])
        archive_date = datetime(year, month, 1)
    except (ValueError, IndexError):
        return True
    
    if date_from and archive_date < date_from:
        return False
    if date_to and archive_date > date_to:
        return False
    
    return True


def format_duration(seconds: float) -> str:
    """Format seconds as human-readable duration."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        return f"{seconds/60:.1f}m"
    else:
        return f"{seconds/3600:.1f}h"
