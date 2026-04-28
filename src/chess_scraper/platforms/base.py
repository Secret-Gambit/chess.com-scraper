"""
Base platform scraper interface.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Callable
import requests
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter
import time
import logging

from ..config import DEFAULT_HEADERS, DEFAULT_TIMEOUT, MAX_RETRIES, BACKOFF_FACTOR

logger = logging.getLogger(__name__)


class BasePlatform(ABC):
    """Abstract base class for chess platform scrapers."""
    
    def __init__(self, delay: float = 0.2):
        self.delay = delay
        self.session = self._create_session()
        self._last_request_time = 0
        
    def _create_session(self) -> requests.Session:
        """Create a configured requests session with retries."""
        session = requests.Session()
        session.headers.update(DEFAULT_HEADERS)
        
        retry = Retry(
            total=MAX_RETRIES,
            backoff_factor=BACKOFF_FACTOR,
            status_forcelist=[429, 500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        
        return session
    
    def rate_limit(self) -> None:
        """Enforce rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request_time = time.time()
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the platform name."""
        pass
    
    @abstractmethod
    def get_archives(self, username: str, progress: Optional[Dict] = None) -> List[str]:
        """
        Get list of game archive URLs for a user.
        
        Args:
            username: The username to fetch archives for
            progress: Optional progress dict to skip already-processed archives
            
        Returns:
            List of archive URLs or identifiers
        """
        pass
    
    @abstractmethod
    def fetch_games(self, archive_url: str) -> List[Dict[str, Any]]:
        """
        Fetch games from an archive URL.
        
        Args:
            archive_url: URL or identifier returned by get_archives
            
        Returns:
            List of game dictionaries in platform-specific format
        """
        pass
    
    @abstractmethod
    def parse_game(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse platform-specific game data into standard format.
        
        Args:
            game_data: Raw game data from the platform
            
        Returns:
            Standardized game dictionary with keys:
            - url, white, black, white_rating, black_rating, result,
            - time_class, end_time, pgn
        """
        pass
    
    def get_user_rating(self, username: str) -> Optional[int]:
        """
        Get the current rating for a user.
        
        Args:
            username: The username to look up
            
        Returns:
            Rating as integer, or None if not available
        """
        return None  # Optional: platforms can override
    
    def discover_users(
        self,
        target_count: int,
        rating_range: tuple,
        seed_users: Optional[List[str]] = None,
        log_callback: Optional[Callable[[str], None]] = None
    ) -> List[str]:
        """
        Discover users within a rating range.
        
        Args:
            target_count: Number of users to find
            rating_range: (min, max) rating tuple
            seed_users: Optional starting users
            log_callback: Optional callback for progress logging
            
        Returns:
            List of discovered usernames
        """
        return []  # Optional: platforms can override
