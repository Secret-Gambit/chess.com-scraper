"""
Platform scrapers for Chess.com and Lichess.
"""
from .base import BasePlatform
from .chesscom import ChessComPlatform
from .lichess import LichessPlatform

__all__ = ["BasePlatform", "ChessComPlatform", "LichessPlatform"]
