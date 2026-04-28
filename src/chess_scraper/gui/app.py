"""
Main GUI application for Chess Scraper.
"""
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import queue
import logging
from pathlib import Path
from datetime import datetime

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledText
from ttkbootstrap.widgets import Meter

from ..models import ScrapingConfig, ScrapingStats
from ..config import (
    VERSION, APP_NAME, DEFAULT_USERNAME_FILE,
    DEFAULT_OUTPUT_FILE, DEFAULT_META_FILE
)
from ..utils import load_usernames
from ..engine import ScrapingEngine
from .styles import FONTS, apply_styles

logger = logging.getLogger(__name__)


class ChessScraperApp:
    """
    Main application window for the Chess Scraper.
    
    Features:
    - Modern ttkbootstrap UI
    - Real-time progress tracking
    - Live statistics dashboard
    - Category distribution visualization
    - Thread-safe logging
    """
    
    def __init__(self, root: ttk.Window):
        self.root = root
        self.root.title(f"{APP_NAME} v{VERSION}")
        self.root.geometry("1100x850")
        self.root.minsize(900, 700)
        
        # Setup theme
        self.style = ttk.Style()
        apply_styles(self.style)
        
        # Threading
        self.scraper_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.log_queue = queue.Queue()
        
        # State
        self.current_stats: Optional[ScrapingStats] = None
        
        self._build_ui()
        self._start_log_processor()
    
    def _build_ui(self) -> None:
        """Build the user interface."""
        # Main container
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=BOTH, expand=True)
        
        # Configure grid
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)  # Log area
        
        # ========== HEADER ==========
        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, sticky=EW, pady=(0, 15))
        
        title_label = ttk.Label(
            header_frame,
            text=f"♟ {APP_NAME}",
            style="Title.TLabel"
        )
        title_label.pack(side=LEFT)
        
        version_label = ttk.Label(
            header_frame,
            text=f"v{VERSION}",
            font=FONTS["small"],
            bootstyle=SECONDARY
        )
        version_label.pack(side=LEFT, padx=(10, 0), pady=(8, 0))
        
        # ========== SETTINGS PANEL ==========
        settings_frame = ttk.LabelFrame(
            main_frame,
            text="Configuration"
        )
        inner_frame = ttk.Frame(settings_frame, padding=15)
        inner_frame.pack(fill=BOTH, expand=True)
        settings_frame.grid(row=1, column=0, sticky=EW, pady=(0, 15))
        
        # Row 0: Username file
        ttk.Label(inner_frame, text="Usernames:", font=FONTS["normal"]).grid(
            row=0, column=0, sticky=W, padx=5, pady=5
        )
        
        file_frame = ttk.Frame(inner_frame)
        file_frame.grid(row=0, column=1, sticky=EW, padx=5, pady=5)
        file_frame.columnconfigure(0, weight=1)
        
        self.username_var = ttk.StringVar(value=str(DEFAULT_USERNAME_FILE))
        username_entry = ttk.Entry(file_frame, textvariable=self.username_var)
        username_entry.grid(row=0, column=0, sticky=EW, padx=(0, 5))
        
        browse_btn = ttk.Button(
            file_frame,
            text="Browse",
            command=self._browse_file,
            width=10
        )
        browse_btn.grid(row=0, column=1)
        
        # Row 1: Output files
        ttk.Label(inner_frame, text="Output PGN:", font=FONTS["normal"]).grid(
            row=1, column=0, sticky=W, padx=5, pady=5
        )
        self.output_var = ttk.StringVar(value=str(DEFAULT_OUTPUT_FILE))
        ttk.Entry(inner_frame, textvariable=self.output_var).grid(
            row=1, column=1, sticky=EW, padx=5, pady=5
        )
        
        ttk.Label(inner_frame, text="Output JSON:", font=FONTS["normal"]).grid(
            row=2, column=0, sticky=W, padx=5, pady=5
        )
        self.meta_var = ttk.StringVar(value=str(DEFAULT_META_FILE))
        ttk.Entry(inner_frame, textvariable=self.meta_var).grid(
            row=2, column=1, sticky=EW, padx=5, pady=5
        )
        inner_frame.columnconfigure(1, weight=1)
        
        # Row 3: Platforms
        ttk.Label(inner_frame, text="Platforms:", font=FONTS["normal"]).grid(
            row=3, column=0, sticky=W, padx=5, pady=5
        )
        
        platform_frame = ttk.Frame(inner_frame)
        platform_frame.grid(row=3, column=1, sticky=W, padx=5, pady=5)
        
        self.chesscom_var = ttk.BooleanVar(value=True)
        self.lichess_var = ttk.BooleanVar(value=False)
        
        ttk.Checkbutton(
            platform_frame,
            text="Chess.com",
            variable=self.chesscom_var,
            bootstyle=PRIMARY
        ).pack(side=LEFT, padx=(0, 15))
        
        ttk.Checkbutton(
            platform_frame,
            text="Lichess.org",
            variable=self.lichess_var,
            bootstyle=PRIMARY
        ).pack(side=LEFT)
        
        # ========== FILTERS PANEL ==========
        filters_frame = ttk.LabelFrame(
            main_frame,
            text="Filters"
        )
        filters_frame.grid(row=2, column=0, sticky=EW, pady=(0, 15))
        filters_inner = ttk.Frame(filters_frame, padding=15)
        filters_inner.pack(fill=BOTH, expand=True)
        
        # Filter grid
        for i in range(4):
            filters_inner.columnconfigure(i, weight=1)
        
        # ELO Range
        ttk.Label(filters_inner, text="ELO Min:", font=FONTS["normal"]).grid(
            row=0, column=0, sticky=W, padx=5, pady=5
        )
        self.elo_min_var = ttk.IntVar(value=2200)
        ttk.Spinbox(filters_inner, from_=0, to=3000, textvariable=self.elo_min_var, width=10).grid(
            row=0, column=1, sticky=W, padx=5, pady=5
        )
        
        ttk.Label(filters_inner, text="ELO Max:", font=FONTS["normal"]).grid(
            row=0, column=2, sticky=W, padx=5, pady=5
        )
        self.elo_max_var = ttk.IntVar(value=2600)
        ttk.Spinbox(filters_inner, from_=0, to=3000, textvariable=self.elo_max_var, width=10).grid(
            row=0, column=3, sticky=W, padx=5, pady=5
        )
        
        # Time Classes
        ttk.Label(filters_inner, text="Time Classes:", font=FONTS["normal"]).grid(
            row=1, column=0, sticky=W, padx=5, pady=5
        )
        
        time_frame = ttk.Frame(filters_inner)
        time_frame.grid(row=1, column=1, columnspan=3, sticky=W, padx=5, pady=5)
        
        self.rapid_var = ttk.BooleanVar(value=True)
        self.blitz_var = ttk.BooleanVar(value=True)
        self.bullet_var = ttk.BooleanVar(value=False)
        
        ttk.Checkbutton(time_frame, text="Rapid", variable=self.rapid_var).pack(side=LEFT, padx=(0, 10))
        ttk.Checkbutton(time_frame, text="Blitz", variable=self.blitz_var).pack(side=LEFT, padx=(0, 10))
        ttk.Checkbutton(time_frame, text="Bullet", variable=self.bullet_var).pack(side=LEFT)
        
        # Min Moves and Workers
        ttk.Label(filters_inner, text="Min Moves:", font=FONTS["normal"]).grid(
            row=2, column=0, sticky=W, padx=5, pady=5
        )
        self.min_moves_var = ttk.IntVar(value=10)
        ttk.Spinbox(filters_inner, from_=1, to=200, textvariable=self.min_moves_var, width=10).grid(
            row=2, column=1, sticky=W, padx=5, pady=5
        )
        
        ttk.Label(filters_inner, text="Workers:", font=FONTS["normal"]).grid(
            row=2, column=2, sticky=W, padx=5, pady=5
        )
        self.workers_var = ttk.IntVar(value=4)
        ttk.Spinbox(filters_inner, from_=1, to=16, textvariable=self.workers_var, width=10).grid(
            row=2, column=3, sticky=W, padx=5, pady=5
        )
        
        # Options
        options_frame = ttk.Frame(filters_inner)
        options_frame.grid(row=3, column=0, columnspan=4, sticky=EW, pady=(10, 0))
        
        self.balance_var = ttk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Enable Dataset Balancing",
            variable=self.balance_var
        ).pack(side=LEFT, padx=(0, 20))
        
        self.resume_var = ttk.BooleanVar(value=False)
        ttk.Checkbutton(
            options_frame,
            text="Resume from Progress",
            variable=self.resume_var
        ).pack(side=LEFT, padx=(0, 20))
        
        # ========== PROGRESS & STATS PANEL ==========
        stats_frame = ttk.LabelFrame(
            main_frame,
            text="Live Statistics"
        )
        stats_frame.grid(row=3, column=0, sticky=NSEW, pady=(0, 15))
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.rowconfigure(1, weight=1)
        stats_inner = ttk.Frame(stats_frame, padding=15)
        stats_inner.pack(fill=BOTH, expand=True)
        stats_inner.columnconfigure(0, weight=1)
        stats_inner.rowconfigure(1, weight=1)
        
        # Stats header
        stats_header = ttk.Frame(stats_inner)
        stats_header.grid(row=0, column=0, sticky=EW, pady=(0, 10))
        
        self.current_user_var = ttk.StringVar(value="Idle")
        ttk.Label(stats_header, text="Current:", font=FONTS["header"]).pack(side=LEFT)
        ttk.Label(
            stats_header,
            textvariable=self.current_user_var,
            font=FONTS["header"],
            bootstyle=INFO
        ).pack(side=LEFT, padx=(5, 20))
        
        self.saved_var = ttk.StringVar(value="0")
        ttk.Label(stats_header, text="Saved:", font=FONTS["header"]).pack(side=LEFT)
        ttk.Label(
            stats_header,
            textvariable=self.saved_var,
            font=FONTS["header"],
            bootstyle=SUCCESS
        ).pack(side=LEFT, padx=(5, 20))
        
        self.speed_var = ttk.StringVar(value="0.0/min")
        ttk.Label(stats_header, text="Speed:", font=FONTS["header"]).pack(side=LEFT)
        ttk.Label(
            stats_header,
            textvariable=self.speed_var,
            font=FONTS["header"]
        ).pack(side=LEFT)
        
        # Stats content
        stats_content = ttk.Frame(stats_inner)
        stats_content.grid(row=1, column=0, sticky=NSEW)
        stats_content.columnconfigure(0, weight=1)
        stats_content.rowconfigure(0, weight=1)
        
        # Category treeview
        columns = ("category", "count")
        self.cat_tree = ttk.Treeview(
            stats_content,
            columns=columns,
            show=HEADINGS,
            height=8,
            style="Custom.Treeview"
        )
        self.cat_tree.heading("category", text="Category")
        self.cat_tree.heading("count", text="Count")
        self.cat_tree.column("category", width=300)
        self.cat_tree.column("count", width=100, anchor=CENTER)
        self.cat_tree.grid(row=0, column=0, sticky=NSEW)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(stats_content, orient=VERTICAL, command=self.cat_tree.yview)
        scrollbar.grid(row=0, column=1, sticky=NS)
        self.cat_tree.configure(yscrollcommand=scrollbar.set)
        
        # ========== LOG PANEL ==========
        log_frame = ttk.LabelFrame(
            main_frame,
            text="Log Output"
        )
        log_frame.grid(row=4, column=0, sticky=NSEW, pady=(0, 15))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        log_inner = ttk.Frame(log_frame, padding=10)
        log_inner.pack(fill=BOTH, expand=True)
        log_inner.columnconfigure(0, weight=1)
        log_inner.rowconfigure(0, weight=1)
        
        self.log_text = ScrolledText(
            log_inner,
            wrap=tk.WORD,
            font=FONTS["mono"],
            height=10,
            autohide=True
        )
        self.log_text.grid(row=0, column=0, sticky=NSEW)
        
        # ========== BUTTONS ==========
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, sticky=EW, pady=(0, 10))
        
        self.start_btn = ttk.Button(
            button_frame,
            text="▶  Start Scraping",
            command=self._start_scraping,
            bootstyle=SUCCESS,
            width=20
        )
        self.start_btn.pack(side=LEFT, padx=(0, 10))
        
        self.stop_btn = ttk.Button(
            button_frame,
            text="⏹  Stop",
            command=self._stop_scraping,
            bootstyle=DANGER,
            width=15,
            state=DISABLED
        )
        self.stop_btn.pack(side=LEFT, padx=(0, 10))
        
        ttk.Button(
            button_frame,
            text="🗑  Clear Log",
            command=self._clear_log,
            width=15
        ).pack(side=LEFT, padx=(0, 10))
        
        ttk.Button(
            button_frame,
            text="⭘  Reset Progress",
            command=self._reset_progress,
            width=15
        ).pack(side=LEFT)
    
    def _browse_file(self) -> None:
        """Open file browser for username file."""
        filename = filedialog.askopenfilename(
            title="Select Usernames File",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            self.username_var.set(filename)
    
    def _start_log_processor(self) -> None:
        """Start the log queue processor."""
        self._process_log_queue()
    
    def _process_log_queue(self) -> None:
        """Process log messages from the queue."""
        try:
            while True:
                message = self.log_queue.get_nowait()
                self.log_text.insert(tk.END, message + "\n")
                self.log_text.see(tk.END)
        except queue.Empty:
            pass
        
        self.root.after(100, self._process_log_queue)
    
    def _log(self, message: str) -> None:
        """Add a message to the log queue."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put(f"[{timestamp}] {message}")
    
    def _update_stats(self, stats: ScrapingStats) -> None:
        """Update the statistics display."""
        self.current_stats = stats
        
        # Update header stats
        self.current_user_var.set(stats.current_user)
        self.saved_var.set(str(stats.total_saved))
        self.speed_var.set(f"{stats.speed * 60:.1f}/min")
        
        # Update category tree
        for item in self.cat_tree.get_children():
            self.cat_tree.delete(item)
        
        for cat, count in stats.get_top_categories(20):
            self.cat_tree.insert("", END, values=(cat, count))
    
    def _get_config(self) -> ScrapingConfig:
        """Build ScrapingConfig from UI values."""
        time_classes = []
        if self.rapid_var.get(): time_classes.append("rapid")
        if self.blitz_var.get(): time_classes.append("blitz")
        if self.bullet_var.get(): time_classes.append("bullet")
        
        platforms = []
        if self.chesscom_var.get(): platforms.append("chess.com")
        if self.lichess_var.get(): platforms.append("lichess")
        
        return ScrapingConfig(
            username_file=self.username_var.get(),
            output_file=self.output_var.get(),
            meta_file=self.meta_var.get(),
            elo_min=self.elo_min_var.get(),
            elo_max=self.elo_max_var.get(),
            time_classes=time_classes,
            min_moves=self.min_moves_var.get(),
            max_workers=self.workers_var.get(),
            enable_balancing=self.balance_var.get(),
            platforms=platforms,
            resume=self.resume_var.get(),
        )
    
    def _start_scraping(self) -> None:
        """Start the scraping process."""
        config = self._get_config()
        
        # Validate
        if not config.platforms:
            messagebox.showwarning("Validation", "Please select at least one platform.")
            return
        
        if not config.time_classes:
            messagebox.showwarning("Validation", "Please select at least one time class.")
            return
        
        # Load usernames
        usernames = {config.platforms[0]: load_usernames(config.username_file)}
        if not usernames[config.platforms[0]]:
            messagebox.showwarning("Validation", f"No usernames found in: {config.username_file}")
            return
        
        # Update UI
        self.start_btn.configure(state=DISABLED)
        self.stop_btn.configure(state=NORMAL)
        self.stop_event.clear()
        
        # Start thread
        self.scraper_thread = threading.Thread(
            target=self._scraping_worker,
            args=(config, usernames),
            daemon=True
        )
        self.scraper_thread.start()
    
    def _scraping_worker(self, config: ScrapingConfig, usernames: dict) -> None:
        """Worker thread for scraping."""
        try:
            engine = ScrapingEngine(
                config=config,
                progress_callback=self._log,
                stats_callback=self._update_stats,
                stop_event=self.stop_event
            )
            engine.run(usernames)
        except Exception as e:
            logger.exception("Scraping failed")
            self._log(f"[ERROR] {str(e)}")
        finally:
            self.root.after(0, self._scraping_done)
    
    def _scraping_done(self) -> None:
        """Called when scraping completes."""
        self.start_btn.configure(state=NORMAL)
        self.stop_btn.configure(state=DISABLED)
        self.current_user_var.set("Done")
        messagebox.showinfo("Complete", "Scraping finished!")
    
    def _stop_scraping(self) -> None:
        """Request scraping to stop."""
        self.stop_event.set()
        self._log("[STOPPING] Requested stop...")
        self.stop_btn.configure(state=DISABLED)
    
    def _clear_log(self) -> None:
        """Clear the log output."""
        self.log_text.delete(1.0, tk.END)
    
    def _reset_progress(self) -> None:
        """Reset the progress file."""
        progress_file = Path(self._get_config().progress_file)
        if progress_file.exists():
            progress_file.unlink()
        self._log("[INFO] Progress reset. Next run will start fresh.")


def main():
    """Main entry point for the GUI application."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Create window
    root = ttk.Window(themename="cosmo")
    app = ChessScraperApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
