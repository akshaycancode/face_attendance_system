"""
ui/theme.py
===========
Design token system inspired by the EduVision reference dashboard.

Light-first professional SaaS design:
- Clean white cards on light gray background
- Blue accent, green success badges
- Soft shadows, rounded corners
- Corporate typography

Supports dark mode toggle but defaults to light.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class Colors:
    """Design tokens — color palette."""

    # ── Light Mode ──────────────────────────────────────────────────────
    LIGHT = {
        # Backgrounds
        "bg":               "#f0f2f5",      # Page background (light gray)
        "surface":          "#ffffff",      # Card / panel surface
        "sidebar_bg":       "#ffffff",      # Sidebar background
        "navbar_bg":        "#ffffff",      # Top navbar background
        "input_bg":         "#f8fafc",      # Input field background

        # Borders
        "border":           "#e2e8f0",      # Card / divider borders
        "border_light":     "#f1f5f9",      # Subtle separators
        "border_focus":     "#3b82f6",      # Focused input border

        # Primary accent
        "primary":          "#3b82f6",      # Blue accent (active nav, buttons)
        "primary_hover":    "#2563eb",      # Darker blue on hover
        "primary_light":    "#eff6ff",      # Light blue tint (active nav bg)
        "primary_text":     "#ffffff",      # Text on primary buttons

        # Success
        "success":          "#22c55e",      # Green (online, verified, entry)
        "success_light":    "#f0fdf4",      # Light green bg
        "success_text":     "#15803d",      # Green text

        # Warning
        "warning":          "#f59e0b",      # Amber (late, caution)
        "warning_light":    "#fffbeb",      # Light amber bg
        "warning_text":     "#b45309",      # Amber text

        # Danger
        "danger":           "#ef4444",      # Red (unknown, errors)
        "danger_light":     "#fef2f2",      # Light red bg
        "danger_text":      "#dc2626",      # Red text

        # Info
        "info":             "#6366f1",      # Indigo (exit, analytics)
        "info_light":       "#eef2ff",      # Light indigo bg

        # Text
        "text":             "#1e293b",      # Primary text (dark slate)
        "text_secondary":   "#475569",      # Secondary text
        "text_muted":       "#94a3b8",      # Muted / placeholder
        "text_white":       "#ffffff",      # Text on dark surfaces

        # Status indicators
        "online":           "#22c55e",      # Green dot
        "offline":          "#ef4444",      # Red dot
        "idle":             "#f59e0b",      # Amber dot

        # Stat card backgrounds (subtle tints)
        "stat_blue":        "#eff6ff",
        "stat_green":       "#f0fdf4",
        "stat_purple":      "#faf5ff",
        "stat_orange":      "#fff7ed",
        "stat_blue_icon":   "#3b82f6",
        "stat_green_icon":  "#22c55e",
        "stat_purple_icon": "#a855f7",
        "stat_orange_icon": "#f97316",

        # Chart
        "chart_line":       "#3b82f6",
        "chart_fill":       "#dbeafe",
        "chart_grid":       "#f1f5f9",
        "chart_dot":        "#3b82f6",

        # Confidence bar
        "confidence_high":  "#22c55e",
        "confidence_med":   "#f59e0b",
        "confidence_low":   "#ef4444",
        "confidence_bg":    "#e2e8f0",

        # Misc
        "shadow":           "#00000010",    # Very subtle shadow color
        "overlay":          "#00000040",    # Modal overlay
        "badge_verified":   "#dcfce7",      # Verified badge bg
        "badge_verified_text": "#15803d",
    }

    # ── Dark Mode ───────────────────────────────────────────────────────
    DARK = {
        "bg":               "#0f172a",
        "surface":          "#1e293b",
        "sidebar_bg":       "#1e293b",
        "navbar_bg":        "#1e293b",
        "input_bg":         "#334155",
        "border":           "#334155",
        "border_light":     "#1e293b",
        "border_focus":     "#3b82f6",
        "primary":          "#3b82f6",
        "primary_hover":    "#60a5fa",
        "primary_light":    "#1e3a5f",
        "primary_text":     "#ffffff",
        "success":          "#22c55e",
        "success_light":    "#14532d",
        "success_text":     "#4ade80",
        "warning":          "#f59e0b",
        "warning_light":    "#451a03",
        "warning_text":     "#fbbf24",
        "danger":           "#ef4444",
        "danger_light":     "#450a0a",
        "danger_text":      "#f87171",
        "info":             "#6366f1",
        "info_light":       "#312e81",
        "text":             "#f8fafc",
        "text_secondary":   "#cbd5e1",
        "text_muted":       "#64748b",
        "text_white":       "#ffffff",
        "online":           "#22c55e",
        "offline":          "#ef4444",
        "idle":             "#f59e0b",
        "stat_blue":        "#1e3a5f",
        "stat_green":       "#14532d",
        "stat_purple":      "#3b0764",
        "stat_orange":      "#431407",
        "stat_blue_icon":   "#60a5fa",
        "stat_green_icon":  "#4ade80",
        "stat_purple_icon": "#c084fc",
        "stat_orange_icon": "#fb923c",
        "chart_line":       "#60a5fa",
        "chart_fill":       "#1e3a5f",
        "chart_grid":       "#334155",
        "chart_dot":        "#60a5fa",
        "confidence_high":  "#22c55e",
        "confidence_med":   "#f59e0b",
        "confidence_low":   "#ef4444",
        "confidence_bg":    "#334155",
        "shadow":           "#00000030",
        "overlay":          "#00000060",
        "badge_verified":   "#14532d",
        "badge_verified_text": "#4ade80",
    }


class Fonts:
    """Typography tokens."""
    FAMILY = "Segoe UI"
    FAMILY_MONO = "Consolas"

    # Sizes
    TITLE_XL = (FAMILY, 28, "bold")     # Page titles
    TITLE_LG = (FAMILY, 22, "bold")     # Section headers
    TITLE_MD = (FAMILY, 18, "bold")     # Card titles
    TITLE_SM = (FAMILY, 14, "bold")     # Widget headers
    STAT_VALUE = (FAMILY, 32, "bold")   # Large stat numbers
    STAT_LABEL = (FAMILY, 11)           # Stat card labels
    BODY = (FAMILY, 12)                 # Regular body text
    BODY_SM = (FAMILY, 11)             # Small body text
    BODY_XS = (FAMILY, 10)            # Extra small
    CAPTION = (FAMILY, 9)              # Tiny captions
    BUTTON = (FAMILY, 12, "bold")       # Button text
    NAV_ITEM = (FAMILY, 13)            # Sidebar nav items
    NAV_ITEM_ACTIVE = (FAMILY, 13, "bold")
    BADGE = (FAMILY, 9, "bold")        # Badge labels
    INPUT = (FAMILY, 12)               # Form inputs
    CLOCK = (FAMILY, 13)               # Navbar clock
    MONO = (FAMILY_MONO, 11)           # Code / IDs


class Spacing:
    """Spacing tokens (pixels)."""
    XS = 4
    SM = 8
    MD = 12
    LG = 16
    XL = 20
    XXL = 24
    XXXL = 32

    # Card specific
    CARD_PAD = 20
    CARD_RADIUS = 12
    SIDEBAR_WIDTH = 220
    SIDEBAR_COLLAPSED = 60
    NAVBAR_HEIGHT = 56


class ThemeManager:
    """
    Singleton theme manager. Defaults to light mode.

    Usage
    -----
    >>> theme = ThemeManager()
    >>> bg_color = theme.get("bg")
    >>> theme.toggle()
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._mode = "light"
            cls._instance._listeners = []
        return cls._instance

    @property
    def mode(self) -> str:
        return self._mode

    def get(self, key: str) -> str:
        """Get a color value by key for the current theme."""
        palette = Colors.LIGHT if self._mode == "light" else Colors.DARK
        return palette.get(key, "#ff00ff")  # Magenta = missing token

    def toggle(self) -> str:
        """Toggle between light and dark mode. Returns new mode."""
        self._mode = "dark" if self._mode == "light" else "light"
        for cb in self._listeners:
            try:
                cb(self._mode)
            except Exception:
                pass
        return self._mode

    def set_mode(self, mode: str) -> None:
        """Set theme mode explicitly."""
        if mode in ("light", "dark"):
            self._mode = mode
            for cb in self._listeners:
                try:
                    cb(self._mode)
                except Exception:
                    pass

    def on_change(self, callback) -> None:
        """Register a callback for theme changes."""
        self._listeners.append(callback)

    def palette(self) -> dict:
        """Return the full current palette dict."""
        return Colors.LIGHT if self._mode == "light" else Colors.DARK
