"""
ui/layouts/dashboard_layout.py
================================
Standard app layout: sidebar (left) + navbar (top) + content area (center).
Content area swaps pages via router.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from ui.theme import ThemeManager, Spacing
from ui.widgets.sidebar import Sidebar
from ui.widgets.navbar import Navbar


class DashboardLayout(ttk.Frame):
    """
    Standard application layout with sidebar, navbar, and content area.

    Parameters
    ----------
    parent : tk.Widget
    on_navigate : callable   page_name -> None
    on_mode_change : callable  mode_str -> None
    """

    def __init__(self, parent, on_navigate=None,
                 on_mode_change=None, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="TFrame", **kwargs)

        self._on_navigate = on_navigate
        self._on_mode_change = on_mode_change

        self._build()

    def _build(self):
        t = self._theme

        # ── Sidebar (left) ────────────────────────────────────────────────
        self._sidebar = Sidebar(self, on_navigate=self._handle_nav)
        self._sidebar.pack(side="left", fill="y")

        # ── Right panel (navbar + content) ────────────────────────────────
        right = ttk.Frame(self, style="TFrame")
        right.pack(side="left", fill="both", expand=True)

        # Navbar (top)
        self._navbar = Navbar(right, on_mode_change=self._handle_mode)
        self._navbar.pack(fill="x", side="top")

        # Content area
        self._content = ttk.Frame(right, style="TFrame")
        self._content.pack(fill="both", expand=True)

    def _handle_nav(self, page_name: str):
        if self._on_navigate:
            self._on_navigate(page_name)

    def _handle_mode(self, mode: str):
        if self._on_mode_change:
            self._on_mode_change(mode)

    @property
    def content(self) -> ttk.Frame:
        """Get the content frame where pages are placed."""
        return self._content

    @property
    def sidebar(self) -> Sidebar:
        return self._sidebar

    @property
    def navbar(self) -> Navbar:
        return self._navbar
