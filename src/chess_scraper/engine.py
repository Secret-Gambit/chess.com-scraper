"""
Core scraping engine that orchestrates the scraping process.
"""
import threading
import logging
from pathlib import Path
from typing import Optional, Callable, Dict, Any
from collections import defaultdict
from datetime import datetime
import json

from .models import ScrapingConfig, ScrapingStats, GameMetadata, GameStyle
from .config import DEFAULT_RATING_BRACKETS
from .utils import hash_game, count_moves, analyze_style, save_progress
from .platforms import BasePlatform, ChessComPlatform, LichessPlatform

logger = logging.getLogger(__name__)


class ScrapingEngine:
    """
    Main engine for scraping chess games.
    
    Handles:
    - Platform management
    - Filtering and validation
    - Dataset balancing
    - Progress tracking
    - Thread-safe file writing
    """
    
    def __init__(
        self,
        config: ScrapingConfig,
        progress_callback: Optional[Callable[[str], None]] = None,
        stats_callback: Optional[Callable[[ScrapingStats], None]] = None,
        stop_event: Optional[threading.Event] = None
    ):
        self.config = config
        self.progress_callback = progress_callback or (lambda x: None)
        self.stats_callback = stats_callback or (lambda x: None)
        self.stop_event = stop_event or threading.Event()
        
        self.stats = ScrapingStats()
        self.stats.start_time = datetime.now()
        
        # Thread-safe locks
        self._file_lock = threading.Lock()
        self._stats_lock = threading.Lock()
        
        # State
        self._seen_hashes: set = set()
        self._progress: Dict[str, Any] = {}
        self._platforms: Dict[str, BasePlatform] = {}
        
        self._setup_platforms()
        self._setup_files()
    
    def _setup_platforms(self) -> None:
        """Initialize platform scrapers."""
        for name in self.config.platforms:
            if name == "chess.com":
                self._platforms[name] = ChessComPlatform()
            elif name == "lichess":
                self._platforms[name] = LichessPlatform()
        
        if not self._platforms:
            raise ValueError("No valid platforms configured")
    
    def _setup_files(self) -> None:
        """Initialize output files."""
        if not self.config.resume:
            # Clear files if not resuming
            Path(self.config.output_file).parent.mkdir(parents=True, exist_ok=True)
            Path(self.config.meta_file).parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config.output_file, "w", encoding="utf-8") as f:
                pass
            with open(self.config.meta_file, "w", encoding="utf-8") as f:
                pass
    
    def _log(self, message: str) -> None:
        """Log progress via callback."""
        self.progress_callback(message)
        logger.info(message)
    
    def _should_stop(self) -> bool:
        """Check if scraping should stop."""
        return self.stop_event.is_set()
    
    def _get_rating_bracket(self, elo: int) -> str:
        """Get rating bracket for an ELO."""
        brackets = self.config.rating_brackets or DEFAULT_RATING_BRACKETS
        for low, high in brackets:
            if low <= elo < high:
                return f"{low}-{high}"
        return f"{brackets[-1][0]}+"
    
    def _is_valid_game(self, meta: GameMetadata) -> tuple[bool, Optional[str]]:
        """
        Check if a game passes all filters.
        
        Returns:
            (is_valid, rejection_reason)
        """
        # Check duplicate
        if meta.hash in self._seen_hashes:
            return False, "duplicate"
        
        # Check ELO
        min_elo = min(meta.white_rating, meta.black_rating)
        max_elo = max(meta.white_rating, meta.black_rating)
        
        if min_elo < self.config.elo_min:
            return False, "elo_too_low"
        if max_elo > self.config.elo_max:
            return False, "elo_too_high"
        
        # Check time class
        time_class = meta.time_class.lower()
        valid_classes = [tc.lower() for tc in self.config.time_classes]
        
        # Platform-specific mappings
        if meta.platform == "lichess":
            mapping = {"classical": "rapid", "bullet": "bullet", "blitz": "blitz"}
            time_class = mapping.get(time_class, time_class)
        
        if time_class not in valid_classes:
            return False, "wrong_time_class"
        
        # Check move count
        if meta.move_count < self.config.min_moves:
            return False, "too_few_moves"
        
        return True, None
    
    def _check_balance(self, meta: GameMetadata) -> bool:
        """Check if adding this game would violate balance constraints."""
        if not self.config.enable_balancing:
            return True
        
        avg_elo = (meta.white_rating + meta.black_rating) / 2
        bracket = self._get_rating_bracket(int(avg_elo))
        category = f"{meta.platform}_{meta.time_class}_{meta.style.value}_{bracket}"
        
        with self._stats_lock:
            current_count = self.stats.category_counts.get(category, 0)
            if current_count >= self.config.max_per_category:
                return False
            self.stats.category_counts[category] = current_count + 1
        
        return True
    
    def _write_game(self, meta: GameMetadata) -> None:
        """Write game to output files (thread-safe)."""
        with self._file_lock:
            # Write PGN
            with open(self.config.output_file, "a", encoding="utf-8") as f:
                f.write(meta.pgn + "\n\n")
            
            # Write metadata
            with open(self.config.meta_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(meta.to_dict(), ensure_ascii=False) + "\n")
    
    def _update_stats(self, saved: bool = True, rejection: Optional[str] = None) -> None:
        """Update statistics (thread-safe)."""
        with self._stats_lock:
            if saved:
                self.stats.total_saved += 1
            elif rejection:
                self.stats.total_rejected[rejection] = \
                    self.stats.total_rejected.get(rejection, 0) + 1
            
            self.stats_callback(self.stats)
    
    def process_game(self, game_data: Dict[str, Any], platform: str) -> bool:
        """
        Process a single game through the pipeline.
        
        Args:
            game_data: Raw game data from platform
            platform: Platform name
            
        Returns:
            True if game was saved, False otherwise
        """
        if self._should_stop():
            return False
        
        # Parse game
        platform_obj = self._platforms.get(platform)
        if not platform_obj:
            return False
        
        parsed = platform_obj.parse_game(game_data)
        
        # Create metadata
        move_count = count_moves(parsed.get("pgn", ""))
        style_enum = GameStyle(parsed.get("style", "neutral"))
        
        meta = GameMetadata(
            hash=hash_game(parsed),
            platform=platform,
            url=parsed.get("url"),
            white_username=parsed.get("white_username", ""),
            black_username=parsed.get("black_username", ""),
            white_rating=parsed.get("white_rating", 0),
            black_rating=parsed.get("black_rating", 0),
            result=parsed.get("result", ""),
            time_class=parsed.get("time_class", ""),
            end_time=parsed.get("end_time"),
            pgn=parsed.get("pgn", ""),
            style=style_enum,
            move_count=move_count
        )
        
        # Validate
        is_valid, reason = self._is_valid_game(meta)
        if not is_valid:
            self._update_stats(saved=False, rejection=reason)
            return False
        
        # Check balance
        if not self._check_balance(meta):
            self._update_stats(saved=False, rejection="balance_limit")
            return False
        
        # Mark as seen
        self._seen_hashes.add(meta.hash)
        
        # Write
        self._write_game(meta)
        self._update_stats(saved=True)
        
        return True
    
    def scrape_user(self, username: str, platform: str) -> int:
        """
        Scrape all games for a single user.
        
        Args:
            username: Username to scrape
            platform: Platform name
            
        Returns:
            Number of games saved
        """
        platform_obj = self._platforms.get(platform)
        if not platform_obj:
            return 0
        
        self.stats.current_user = f"{platform}/{username}"
        self._log(f"[{platform}] Processing: {username}")
        
        # Parse date range
        date_from = None
        date_to = None
        if self.config.date_from:
            year, month = map(int, self.config.date_from.split("-"))
            date_from = datetime(year, month, 1)
        if self.config.date_to:
            year, month = map(int, self.config.date_to.split("-"))
            date_to = datetime(year, month, 1)
        
        # Get archives
        archives = platform_obj.get_archives(username, self._progress)
        if not archives:
            self._log(f"  [!] No archives found")
            return 0
        
        # Filter by date
        from .utils.helpers import archive_in_range
        archives = [a for a in archives if archive_in_range(a, date_from, date_to)]
        if not archives:
            self._log(f"  [!] No archives in date range")
            return 0
        
        self._log(f"  [+] {len(archives)} archives to process")
        
        # Process archives
        saved_count = 0
        last_archive = None
        
        for archive_url in archives:
            if self._should_stop():
                break
            
            games = platform_obj.fetch_games(archive_url)
            
            for game_data in games:
                if self._should_stop():
                    break
                
                if self.process_game(game_data, platform):
                    saved_count += 1
            
            last_archive = archive_url
            platform_obj.rate_limit()
        
        # Update progress
        progress_key = f"{platform}:{username}"
        self._progress[progress_key] = {"last_archive": last_archive}
        
        self._log(f"  [✓] Saved {saved_count} games")
        return saved_count
    
    def run(self, usernames: Dict[str, list]) -> ScrapingStats:
        """
        Run the scraping engine.
        
        Args:
            usernames: Dict mapping platform name to list of usernames
            
        Returns:
            Final scraping statistics
        """
        self._log("=" * 60)
        self._log("[START] Scraping Session")
        self._log("=" * 60)
        self._log(f"Platforms: {', '.join(self.config.platforms)}")
        self._log(f"ELO Range: {self.config.elo_min}-{self.config.elo_max}")
        self._log(f"Time Classes: {', '.join(self.config.time_classes)}")
        self._log(f"Balancing: {'ON' if self.config.enable_balancing else 'OFF'}")
        self._log("")
        
        # Count total users
        total_users = sum(len(users) for users in usernames.values())
        processed = 0
        
        # Process each platform
        for platform, users in usernames.items():
            if self._should_stop():
                break
            
            self._log(f"\n[Platform: {platform}]")
            self._log("-" * 40)
            
            for username in users:
                if self._should_stop():
                    self._log("[STOPPED] Scraping interrupted")
                    break
                
                processed += 1
                self.scrape_user(username, platform)
                
                # Save progress periodically
                if processed % 5 == 0:
                    save_progress(self._progress, self.config.progress_file)
        
        # Final save
        save_progress(self._progress, self.config.progress_file)
        
        # Summary
        self._log("\n" + "=" * 60)
        self._log("[DONE] Scraping Complete")
        self._log("=" * 60)
        self._log(f"Total games saved: {self.stats.total_saved}")
        self._log(f"Time: {self.stats.speed * (datetime.now() - self.stats.start_time).total_seconds() / max(self.stats.total_saved, 1):.1f}s")
        self._log(f"Speed: {self.stats.speed:.1f} games/sec")
        
        return self.stats
