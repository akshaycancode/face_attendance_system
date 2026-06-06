"""
ui/ui_router.py
================
Page router for the application.
Manages page instances, lazy-loads pages on first navigation,
and handles show/hide transitions.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import tkinter as tk
from tkinter import ttk

from ui.theme import ThemeManager


class UIRouter:
    """
    Manages page navigation within a content frame.

    Pages are lazy-loaded: instantiated only on first navigation.
    Only one page is visible at a time.
    """

    def __init__(self, content_frame: ttk.Frame):
        self._content = content_frame
        self._pages: dict[str, ttk.Frame] = {}
        self._factories: dict[str, callable] = {}
        self._current: str = ""
        self._history: list[str] = []

    def register(self, name: str, factory: callable):
        """
        Register a page factory.

        Parameters
        ----------
        name : str       Page name (e.g. 'dashboard')
        factory : callable  Function returning a ttk.Frame instance.
                            Called with (parent_frame,) as argument.
        """
        self._factories[name] = factory

    def navigate_to(self, name: str):
        """
        Navigate to a page by name.
        Lazy-loads the page if it hasn't been created yet.
        """
        if name == self._current:
            return

        # Hide current page
        if self._current and self._current in self._pages:
            self._pages[self._current].pack_forget()

        # Create page if first visit
        if name not in self._pages:
            if name in self._factories:
                page = self._factories[name](self._content)
                self._pages[name] = page
            else:
                # Create placeholder
                page = ttk.Frame(self._content, style="TFrame")
                lbl = ttk.Label(page, text=f"Page '{name}' not implemented",
                                style="PageTitle.TLabel")
                lbl.pack(expand=True)
                self._pages[name] = page

        # Show new page
        self._pages[name].pack(fill="both", expand=True)

        # Track history
        if self._current:
            self._history.append(self._current)
        self._current = name

    def go_back(self) -> bool:
        """Navigate to the previous page. Returns False if no history."""
        if not self._history:
            return False
        prev = self._history.pop()
        self.navigate_to(prev)
        return True

    def get_current(self) -> str:
        return self._current

    def get_page(self, name: str):
        """Get a page instance (may be None if not yet created)."""
        return self._pages.get(name)

    def refresh_current(self):
        """Call refresh() on the current page if it has one."""
        page = self._pages.get(self._current)
        if page and hasattr(page, "refresh"):
            page.refresh()
