"""
Lichess.org platform scraper implementation.
"""
from typing import List, Dict, Any, Optional
import logging

from .base import BasePlatform
from ..config import RATE_LIMIT

logger = logging.getLogger(__name__)


class LichessPlatform(BasePlatform):
    """Scraper for Lichess API."""
    
    def __init__(self):
        super().__init__(delay=RATE_LIMIT.get("lichess", 0.1))
        self.base_url = "https://lichess.org/api"
    
    @property
    def name(self) -> str:
        return "lichess"
    
    def get_archives(self, username: str, progress: Optional[Dict] = None) -> List[str]:
        """
        Lichess doesn't have traditional archives.
        Return a marker to fetch recent games.
        """
        # Check progress
        if progress and f"lichess:{username}" in progress:
            logger.info(f"Resuming {username} on lichess")
        
        return [f"lichess://{username}"]
    
    def fetch_games(self, archive_url: str) -> List[Dict[str, Any]]:
        """Fetch games from Lichess."""
        if not archive_url.startswith("lichess://"):
            return []
        
        username = archive_url.replace("lichess://", "")
        url = f"{self.base_url}/games/user/{username}"
        
        self.rate_limit()
        
        try:
            resp = self.session.get(
                url,
                params={"max": 100, "moves": "false"},
                headers={**self.session.headers, "Accept": "application/x-ndjson"},
                timeout=15,
                stream=True
            )
            
            if resp.status_code == 429:
                logger.warning("Rate limited by Lichess, backing off...")
                import time
                time.sleep(5)
                resp = self.session.get(
                    url,
                    params={"max": 100, "moves": "false"},
                    headers={**self.session.headers, "Accept": "application/x-ndjson"},
                    timeout=15,
                    stream=True
                )
            
            resp.raise_for_status()
            
            games = []
            for line in resp.iter_lines():
                if line:
                    try:
                        import json
                        games.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
            
            return games
            
        except Exception as e:
            logger.error(f"Failed to fetch games for {username}: {e}")
            return []
    
    def parse_game(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Lichess game data to standard format."""
        players = game_data.get("players", {})
        white = players.get("white", {})
        black = players.get("black", {})
        
        return {
            "url": f"https://lichess.org/{game_data.get('id', '')}",
            "white_username": white.get("name", ""),
            "black_username": black.get("name", ""),
            "white_rating": white.get("rating", 0),
            "black_rating": black.get("rating", 0),
            "result": self._normalize_result(game_data.get("status"), game_data.get("winner")),
            "time_class": self._map_speed(game_data.get("speed", "")),
            "end_time": game_data.get("createdAt", 0) // 1000,
            "pgn": "",  # Would need separate API call
            "raw": game_data,
        }
    
    def _normalize_result(self, status: Optional[str], winner: Optional[str]) -> str:
        """Normalize Lichess result."""
        if not status:
            return "unknown"
        
        if status in ["mate", "resign", "timeout", "outoftime", "cheat"]:
            return "win" if winner else "resigned"
        if status in ["draw", "stalemate", "repetition", "insufficient"]:
            return "draw"
        return "unknown"
    
    def _map_speed(self, speed: str) -> str:
        """Map Lichess speed to time class."""
        mapping = {
            "bullet": "bullet",
            "blitz": "blitz",
            "rapid": "rapid",
            "classical": "rapid",
        }
        return mapping.get(speed, speed)
