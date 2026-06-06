"""
ui/layouts/kiosk_layout.py
============================
Fullscreen layout with NO sidebar/navbar.
Just the kiosk page occupying the full window.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk


class KioskLayout(ttk.Frame):
    """
    Minimal fullscreen layout for kiosk mode.
    No sidebar, no navbar — full content area.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, style="TFrame", **kwargs)

        self._content = ttk.Frame(self, style="TFrame")
        self._content.pack(fill="both", expand=True)

    @property
    def content(self) -> ttk.Frame:
        return self._content
