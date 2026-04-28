"""
Data models for the chess scraper.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class GameStyle(Enum):
    """Classification of game playing style."""
    AGGRESSIVE = "aggressive"
    POSITIONAL = "positional"
    NEUTRAL = "neutral"


class TimeClass(Enum):
    """Time control categories."""
    BULLET = "bullet"
    BLITZ = "blitz"
    RAPID = "rapid"
    CLASSICAL = "classical"


@dataclass
class GameMetadata:
    """Metadata for a chess game."""
    hash: str
    platform: str  # "chess.com" or "lichess"
    url: Optional[str]
    white_username: str
    black_username: str
    white_rating: int
    black_rating: int
    result: str
    time_class: str
    end_time: Optional[int]
    pgn: str
    style: GameStyle = GameStyle.NEUTRAL
    move_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "hash": self.hash,
            "platform": self.platform,
            "url": self.url,
            "white": self.white_username,
            "black": self.black_username,
            "white_rating": self.white_rating,
            "black_rating": self.black_rating,
            "result": self.result,
            "time_class": self.time_class,
            "end_time": self.end_time,
            "style": self.style.value,
            "moves": self.move_count,
        }


@dataclass
class ScrapingConfig:
    """Configuration for scraping operation."""
    username_file: str = "data/usernames.txt"
    output_file: str = "data/outputs/chess_dataset.pgn"
    meta_file: str = "data/outputs/chess_dataset.jsonl"
    progress_file: str = "data/outputs/progress.json"
    
    # Filtering
    elo_min: int = 2200
    elo_max: int = 2600
    time_classes: list = field(default_factory=lambda: ["rapid", "blitz"])
    results: list = field(default_factory=lambda: ["win", "resigned", "checkmated"])
    min_moves: int = 10
    date_from: Optional[str] = None  # YYYY-MM format
    date_to: Optional[str] = None  # YYYY-MM format
    
    # Performance
    max_workers: int = 4
    request_delay: float = 0.2
    
    # Balancing
    enable_balancing: bool = True
    max_per_category: int = 500
    rating_brackets: list = field(default_factory=lambda: [
        (2200, 2300), (2300, 2400), (2400, 2500), (2500, 3000)
    ])
    
    # Platforms
    platforms: list = field(default_factory=lambda: ["chess.com"])
    
    # Resume
    resume: bool = False


@dataclass
class ScrapingStats:
    """Statistics for a scraping session."""
    total_saved: int = 0
    total_rejected: Dict[str, int] = field(default_factory=dict)
    category_counts: Dict[str, int] = field(default_factory=dict)
    current_user: str = "Idle"
    start_time: Optional[datetime] = None
    
    @property
    def speed(self) -> float:
        """Calculate games per second."""
        if not self.start_time:
            return 0.0
        elapsed = (datetime.now() - self.start_time).total_seconds()
        return self.total_saved / max(elapsed, 0.1)
    
    def get_top_categories(self, n: int = 20) -> list:
        """Get top N categories by count."""
        return sorted(
            self.category_counts.items(),
            key=lambda x: -x[1]
        )[:n]
