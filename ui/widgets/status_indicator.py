"""
ui/widgets/status_indicator.py
===============================
Small colored dot with label for system status display.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from ui.theme import ThemeManager, Fonts


class StatusIndicator(ttk.Frame):
    """
    Colored dot + label for status display.

    Parameters
    ----------
    parent : tk.Widget
    label : str
    status : str   "online", "offline", "idle"
    """

    STATUS_COLORS = {
        "online":  "online",
        "offline": "offline",
        "idle":    "idle",
        "success": "success",
        "danger":  "danger",
        "warning": "warning",
    }

    def __init__(self, parent, label="Status", status="offline", **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="Card.TFrame", **kwargs)

        self._dot = tk.Canvas(self, width=10, height=10, highlightthickness=0,
                              bg=self._theme.get("surface"))
        self._dot.pack(side="left", padx=(0, 6))

        self._label = ttk.Label(self, text=label, style="Card.TLabel",
                                font=Fonts.BODY_SM)
        self._label.pack(side="left")

        self._status = status
        self._draw_dot()

    def _draw_dot(self):
        self._dot.delete("all")
        color_key = self.STATUS_COLORS.get(self._status, "offline")
        color = self._theme.get(color_key)
        self._dot.create_oval(1, 1, 9, 9, fill=color, outline="")

    def set_status(self, status: str, label: str = None):
        self._status = status
        self._draw_dot()
        if label:
            self._label.config(text=label)

    def set_label(self, label: str):
        self._label.config(text=label)
