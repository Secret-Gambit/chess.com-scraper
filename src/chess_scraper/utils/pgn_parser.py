"""
PGN parsing and game analysis utilities.
"""
import re
import hashlib
from typing import Tuple, Dict, Any, Optional
from ..models import GameStyle


class PGNParser:
    """Parse and analyze PGN game data."""
    
    # Regex patterns
    MOVE_PATTERN = re.compile(r"\d+\.(?:\s*\.{3})?\s*([KQRBNP]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?|[O0]-[O0](?:-[O0])?)")
    CHECK_PATTERN = re.compile(r"[+#]")
    CAPTURE_PATTERN = re.compile(r"x")
    CASTLE_PATTERN = re.compile(r"[O0]-[O0](?:-[O0])?")
    PROMOTION_PATTERN = re.compile(r"=[QRBN]")
    
    @classmethod
    def count_moves(cls, pgn: str) -> int:
        """Count the number of moves in a PGN string."""
        if not pgn:
            return 0
        moves = cls.MOVE_PATTERN.findall(pgn)
        return len(moves)
    
    @classmethod
    def extract_metadata(cls, pgn: str) -> Dict[str, str]:
        """Extract header metadata from PGN."""
        metadata = {}
        for match in re.finditer(r'\[([A-Za-z0-9_]+)\s+"([^"]*)"\]', pgn):
            key, value = match.groups()
            metadata[key] = value
        return metadata
    
    @classmethod
    def analyze_style(cls, pgn: str, moves: Optional[list] = None) -> GameStyle:
        """
        Analyze playing style from PGN and move data.
        
        Returns:
            GameStyle enum: AGGRESSIVE, POSITIONAL, or NEUTRAL
        """
        if not pgn:
            return GameStyle.NEUTRAL
        
        move_count = cls.count_moves(pgn)
        if move_count == 0:
            return GameStyle.NEUTRAL
        
        # Count tactical indicators
        checks = len(cls.CHECK_PATTERN.findall(pgn))
        captures = len(cls.CAPTURE_PATTERN.findall(pgn))
        castles = len(cls.CASTLE_PATTERN.findall(pgn))
        promotions = len(cls.PROMOTION_PATTERN.findall(pgn))
        
        # Calculate per-game rates
        check_rate = checks / move_count
        capture_rate = captures / move_count
        
        # Style heuristics
        aggressive_score = 0
        aggressive_score += check_rate * 3
        aggressive_score += capture_rate * 2
        aggressive_score += (promotions / move_count) * 5
        
        positional_score = 0
        positional_score += (castles / move_count) * 3
        positional_score += (1 - capture_rate) * 1  # Fewer captures = more positional
        
        # Determine style
        if aggressive_score > 1.5 and aggressive_score > positional_score:
            return GameStyle.AGGRESSIVE
        elif positional_score > 1.5 and positional_score > aggressive_score:
            return GameStyle.POSITIONAL
        else:
            return GameStyle.NEUTRAL


# Convenience functions
def count_moves(pgn: str) -> int:
    """Count moves in a PGN string."""
    return PGNParser.count_moves(pgn)


def analyze_style(pgn: str, platform: str = "chess.com") -> str:
    """
    Analyze playing style and return as string.
    
    Args:
        pgn: The PGN string
        platform: Platform name (for future platform-specific analysis)
        
    Returns:
        Style string: "aggressive", "positional", or "neutral"
    """
    style = PGNParser.analyze_style(pgn)
    return style.value
