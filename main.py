"""
Chess Multi-Platform Scraper - Main Entry Point

Run with: python main.py
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from chess_scraper.gui.app import main

if __name__ == "__main__":
    main()
