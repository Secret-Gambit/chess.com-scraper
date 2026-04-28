"""
Chess.com platform scraper implementation.
"""
from typing import List, Dict, Any, Optional
import logging
import json

from .base import BasePlatform
from ..config import RATE_LIMIT

logger = logging.getLogger(__name__)


class ChessComPlatform(BasePlatform):
    """Scraper for Chess.com API."""
    
    def __init__(self):
        super().__init__(delay=RATE_LIMIT.get("chess.com", 0.2))
        self.base_url = "https://api.chess.com/pub/player"
    
    @property
    def name(self) -> str:
        return "chess.com"
    
    def get_archives(self, username: str, progress: Optional[Dict] = None) -> List[str]:
        """Get monthly archives for a user."""
        url = f"{self.base_url}/{username}/games/archives"
        self.rate_limit()
        
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            archives = data.get("archives", [])
            
            # Filter out already processed archives if resuming
            if progress and username in progress:
                last_archive = progress[username].get("last_archive")
                if last_archive:
                    try:
                        idx = archives.index(last_archive)
                        archives = archives[idx + 1:]
                        logger.info(f"Resuming {username}: {len(archives)} new archives")
                    except ValueError:
                        pass
            
            return archives
            
        except Exception as e:
            logger.error(f"Failed to get archives for {username}: {e}")
            return []
    
    def fetch_games(self, archive_url: str) -> List[Dict[str, Any]]:
        """Fetch games from a monthly archive."""
        self.rate_limit()
        
        try:
            resp = self.session.get(archive_url, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            return data.get("games", [])
        except Exception as e:
            logger.error(f"Failed to fetch games from {archive_url}: {e}")
            return []
    
    def parse_game(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Chess.com game data to standard format."""
        white = game_data.get("white", {})
        black = game_data.get("black", {})
        
        return {
            "url": game_data.get("url"),
            "white_username": white.get("username", ""),
            "black_username": black.get("username", ""),
            "white_rating": white.get("rating", 0),
            "black_rating": black.get("rating", 0),
            "result": self._normalize_result(game_data.get("result")),
            "time_class": game_data.get("time_class", "").lower(),
            "end_time": game_data.get("end_time"),
            "pgn": game_data.get("pgn", ""),
            "raw": game_data,
        }
    
    def _normalize_result(self, result: Optional[str]) -> str:
        """Normalize result string."""
        if not result:
            return "unknown"
        result = result.lower()
        if result in ["win", "checkmated", "resigned", "timeout", "abandoned"]:
            return result
        if result in ["draw", "stalemate", "agreed", "repetition", "insufficient"]:
            return "draw"
        return "unknown"
    
    def get_user_rating(self, username: str) -> Optional[int]:
        """Get user's rapid rating."""
        url = f"{self.base_url}/{username}/stats"
        self.rate_limit()
        
        try:
            resp = self.session.get(url, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                # Prefer rapid, fall back to blitz
                for category in ["chess_rapid", "chess_blitz", "chess_bullet"]:
                    if category in data:
                        return data[category].get("last", {}).get("rating")
        except Exception as e:
            logger.warning(f"Could not get rating for {username}: {e}")
        
        return None
