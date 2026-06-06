"""
ui/widgets/modern_button.py
============================
Custom Canvas button with hover animation, rounded corners, icon support.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from ui.theme import ThemeManager, Fonts, Spacing


class ModernButton(tk.Canvas):
    """
    Modern rounded button with hover effects.

    Parameters
    ----------
    parent : tk.Widget
    text : str
    command : callable
    color : str          "primary", "success", "danger", "secondary"
    width : int          Fixed width (0 = auto)
    height : int         Fixed height
    icon : str           Optional icon character
    """

    PRESETS = {
        "primary":   ("primary", "primary_hover", "primary_text"),
        "success":   ("success", "success_text", "text_white"),
        "danger":    ("danger", "danger_text", "text_white"),
        "secondary": ("surface", "bg", "text"),
    }

    def __init__(self, parent, text="Button", command=None,
                 color="primary", width=0, height=36, icon="", **kwargs):
        self._theme = ThemeManager()
        self._text = text
        self._command = command
        self._icon = icon
        self._hovered = False
        self._pressed = False

        bg_key, hover_key, fg_key = self.PRESETS.get(color, self.PRESETS["primary"])
        self._bg_color = self._theme.get(bg_key)
        self._hover_color = self._theme.get(hover_key)
        self._fg_color = self._theme.get(fg_key)
        self._border_color = self._theme.get("border") if color == "secondary" else ""

        calc_width = width if width > 0 else max(len(text) * 9 + 32, 100)

        super().__init__(parent, width=calc_width, height=height,
                         highlightthickness=0, bg=self._theme.get("bg"),
                         cursor="hand2", **kwargs)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 5 or h < 5:
            return

        fill = self._hover_color if self._hovered else self._bg_color
        outline = self._border_color
        r = 8

        self._rounded_rect(1, 1, w - 1, h - 1, r, fill=fill,
                           outline=outline, width=1 if outline else 0)

        display = self._icon + " " + self._text if self._icon else self._text
        self.create_text(w // 2, h // 2, text=display,
                         font=Fonts.BUTTON, fill=self._fg_color)

    def _on_enter(self, e):
        self._hovered = True
        self._draw()

    def _on_leave(self, e):
        self._hovered = False
        self._pressed = False
        self._draw()

    def _on_press(self, e):
        self._pressed = True

    def _on_release(self, e):
        if self._pressed and self._hovered and self._command:
            self._command()
        self._pressed = False

    def set_text(self, text: str):
        self._text = text
        self._draw()

    def _rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1,
            x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r,
            x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
            x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
            x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
