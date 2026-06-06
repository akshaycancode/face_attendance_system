"""
ui/widgets/stat_card.py
========================
Modern stat card with icon circle, large value, subtitle, and trend indicator.
Renders on Canvas for rounded corners and visual polish.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from ui.theme import ThemeManager, Fonts, Spacing


class StatCard(tk.Canvas):
    """
    Stat card widget inspired by the EduVision dashboard.

    Parameters
    ----------
    parent : tk.Widget
    title : str          e.g. "Present Today"
    value : str          e.g. "1,248"
    subtitle : str       e.g. "12.5% vs Yesterday"
    icon_text : str      e.g. emoji or single char for icon circle
    color_key : str      e.g. "blue", "green", "purple", "orange"
    trend_up : bool      True = green arrow up, False = red arrow down, None = neutral
    """

    COLOR_MAP = {
        "blue":   ("stat_blue", "stat_blue_icon"),
        "green":  ("stat_green", "stat_green_icon"),
        "purple": ("stat_purple", "stat_purple_icon"),
        "orange": ("stat_orange", "stat_orange_icon"),
    }

    def __init__(self, parent, title="", value="0", subtitle="",
                 icon_text="", color_key="blue", trend_up=None, **kwargs):
        self._theme = ThemeManager()
        self._title = title
        self._value = value
        self._subtitle = subtitle
        self._icon_text = icon_text
        self._color_key = color_key
        self._trend_up = trend_up

        super().__init__(parent, highlightthickness=0,
                         bg=self._theme.get("bg"), **kwargs)

        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event=None):
        self.delete("all")
        self._draw()

    def _draw(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10 or h < 10:
            return

        t = self._theme
        r = Spacing.CARD_RADIUS

        # Card background with rounded corners
        self._rounded_rect(2, 2, w - 2, h - 2, r,
                           fill=t.get("surface"), outline=t.get("border"), width=1)

        pad = Spacing.CARD_PAD
        bg_key, icon_key = self.COLOR_MAP.get(self._color_key,
                                               ("stat_blue", "stat_blue_icon"))

        # Icon circle (top right area)
        icon_r = 20
        icon_cx = w - pad - icon_r
        icon_cy = pad + icon_r
        self.create_oval(icon_cx - icon_r, icon_cy - icon_r,
                         icon_cx + icon_r, icon_cy + icon_r,
                         fill=t.get(bg_key), outline="")
        self.create_text(icon_cx, icon_cy, text=self._icon_text,
                         font=(Fonts.FAMILY, 14), fill=t.get(icon_key))

        # Title
        self.create_text(pad, pad + 4, text=self._title, anchor="nw",
                         font=Fonts.BODY_SM, fill=t.get("text_secondary"))

        # Value
        self.create_text(pad, pad + 28, text=self._value, anchor="nw",
                         font=Fonts.STAT_VALUE, fill=t.get("text"))

        # Subtitle with trend
        if self._subtitle:
            trend_color = t.get("success_text") if self._trend_up else t.get("danger_text")
            if self._trend_up is None:
                trend_color = t.get("text_muted")
            arrow = ""
            if self._trend_up is True:
                arrow = "^ "
            elif self._trend_up is False:
                arrow = "v "
            self.create_text(pad, h - pad - 4, text=arrow + self._subtitle,
                             anchor="sw", font=Fonts.BODY_XS, fill=trend_color)

    def update_value(self, value: str, subtitle: str = None, trend_up=None):
        """Update the stat value and redraw."""
        self._value = value
        if subtitle is not None:
            self._subtitle = subtitle
        if trend_up is not None:
            self._trend_up = trend_up
        self.delete("all")
        self._draw()

    def _rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        """Draw a rounded rectangle on the canvas."""
        points = [
            x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1,
            x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r,
            x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
            x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
            x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
