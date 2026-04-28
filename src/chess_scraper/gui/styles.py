"""
GUI styles and theme configuration.
"""
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

# Color scheme
COLORS = {
    "success": "#28a745",
    "warning": "#ffc107",
    "danger": "#dc3545",
    "info": "#17a2b8",
    "primary": "#007bff",
    "secondary": "#6c757d",
}

# Font configuration
FONTS = {
    "title": ("Segoe UI", 18, "bold"),
    "header": ("Segoe UI", 12, "bold"),
    "normal": ("Segoe UI", 10),
    "small": ("Segoe UI", 9),
    "mono": ("Consolas", 9),
}

# Widget styles
STYLE_CONFIG = {
    "Button": {
        "font": FONTS["normal"],
    },
    "TEntry": {
        "font": FONTS["normal"],
    },
    "TCombobox": {
        "font": FONTS["normal"],
    },
    "TSpinbox": {
        "font": FONTS["normal"],
    },
}


def apply_styles(style: ttk.Style) -> None:
    """Apply custom styles to ttkbootstrap."""
    # Configure treeview
    style.configure("Custom.Treeview", font=FONTS["normal"])
    style.configure("Custom.Treeview.Heading", font=FONTS["header"])
    
    # Configure labels
    style.configure("Title.TLabel", font=FONTS["title"])
    style.configure("Header.TLabel", font=FONTS["header"])
