"""
ui/widgets/navbar.py
=====================
Top navigation bar with date, clock, search, mode selector, and profile area.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from ui.theme import ThemeManager, Fonts, Spacing
from config import ENTRY_MODE, EXIT_MODE, AUTO_MODE, IDLE_MODE


class Navbar(ttk.Frame):
    """
    Top navigation bar matching EduVision reference.

    Shows: date, clock, search bar, mode selector, notification area.
    """

    def __init__(self, parent, on_mode_change=None, on_search=None, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="Navbar.TFrame",
                         height=Spacing.NAVBAR_HEIGHT, **kwargs)
        self.pack_propagate(False)

        self._on_mode_change = on_mode_change
        self._on_search = on_search

        self._build()
        self._update_clock()

    def _build(self):
        t = self._theme

        # Main container with border bottom
        inner = tk.Frame(self, bg=t.get("navbar_bg"))
        inner.pack(fill="both", expand=True, padx=0, pady=0)

        # Bottom border line
        border = tk.Frame(self, bg=t.get("border"), height=1)
        border.pack(fill="x", side="bottom")

        # ── Left: Date and Clock ──────────────────────────────────────────
        left = tk.Frame(inner, bg=t.get("navbar_bg"))
        left.pack(side="left", padx=(20, 0), fill="y")

        self._date_label = tk.Label(left, text="",
                                    font=Fonts.BODY,
                                    fg=t.get("text"),
                                    bg=t.get("navbar_bg"))
        self._date_label.pack(side="left", pady=12)

        clock_icon = tk.Label(left, text="\u23F0",
                              font=(Fonts.FAMILY, 12),
                              fg=t.get("text_muted"),
                              bg=t.get("navbar_bg"))
        clock_icon.pack(side="left", padx=(16, 4), pady=12)

        self._clock_label = tk.Label(left, text="",
                                     font=Fonts.CLOCK,
                                     fg=t.get("text_secondary"),
                                     bg=t.get("navbar_bg"))
        self._clock_label.pack(side="left", pady=12)

        # ── Center: Search ────────────────────────────────────────────────
        center = tk.Frame(inner, bg=t.get("navbar_bg"))
        center.pack(side="left", expand=True, padx=40, fill="y")

        search_frame = tk.Frame(center, bg=t.get("input_bg"),
                                highlightbackground=t.get("border"),
                                highlightthickness=1, bd=0)
        search_frame.pack(pady=10, fill="x", padx=20)

        search_icon = tk.Label(search_frame, text="\u2315",
                               font=(Fonts.FAMILY, 12),
                               fg=t.get("text_muted"),
                               bg=t.get("input_bg"))
        search_icon.pack(side="left", padx=(8, 4))

        self._search_var = tk.StringVar()
        self._search_entry = tk.Entry(search_frame,
                                      textvariable=self._search_var,
                                      font=Fonts.INPUT,
                                      fg=t.get("text"),
                                      bg=t.get("input_bg"),
                                      insertbackground=t.get("text"),
                                      relief="flat", bd=0)
        self._search_entry.insert(0, "Search students, ID, or events...")
        self._search_entry.config(fg=t.get("text_muted"))
        self._search_entry.bind("<FocusIn>", self._on_search_focus)
        self._search_entry.bind("<FocusOut>", self._on_search_blur)
        self._search_entry.bind("<Return>", self._on_search_submit)
        self._search_entry.pack(side="left", fill="both", expand=True,
                                padx=4, pady=6)

        # ── Right: Mode selector + profile ────────────────────────────────
        right = tk.Frame(inner, bg=t.get("navbar_bg"))
        right.pack(side="right", padx=(0, 20), fill="y")

        # Mode selector
        mode_frame = tk.Frame(right, bg=t.get("navbar_bg"))
        mode_frame.pack(side="left", padx=(0, 16), pady=10)

        mode_label = tk.Label(mode_frame, text="Mode:",
                              font=Fonts.BODY_SM, fg=t.get("text_muted"),
                              bg=t.get("navbar_bg"))
        mode_label.pack(side="left", padx=(0, 6))

        self._mode_var = tk.StringVar(value=AUTO_MODE)
        self._mode_combo = ttk.Combobox(mode_frame,
                                         textvariable=self._mode_var,
                                         values=[ENTRY_MODE, EXIT_MODE,
                                                 AUTO_MODE, IDLE_MODE],
                                         state="readonly", width=8,
                                         font=Fonts.BODY_SM)
        self._mode_combo.pack(side="left")
        self._mode_combo.bind("<<ComboboxSelected>>", self._on_mode_select)

        # Profile area
        profile_frame = tk.Frame(right, bg=t.get("navbar_bg"))
        profile_frame.pack(side="left", pady=8)

        # Avatar circle
        avatar = tk.Canvas(profile_frame, width=36, height=36,
                           highlightthickness=0, bg=t.get("navbar_bg"))
        avatar.pack(side="left", padx=(8, 6))
        avatar.create_oval(2, 2, 34, 34, fill=t.get("primary_light"),
                           outline=t.get("border"))
        avatar.create_text(18, 18, text="A",
                           font=(Fonts.FAMILY, 13, "bold"),
                           fill=t.get("primary"))

        profile_text = tk.Frame(profile_frame, bg=t.get("navbar_bg"))
        profile_text.pack(side="left")
        tk.Label(profile_text, text="Admin",
                 font=Fonts.TITLE_SM, fg=t.get("text"),
                 bg=t.get("navbar_bg")).pack(anchor="w")
        tk.Label(profile_text, text="Administrator",
                 font=Fonts.BODY_XS, fg=t.get("text_muted"),
                 bg=t.get("navbar_bg")).pack(anchor="w")

    def _update_clock(self):
        now = datetime.now()
        self._date_label.config(
            text=now.strftime("%A, %B %d, %Y"))
        self._clock_label.config(
            text=now.strftime("%I:%M:%S %p"))
        self.after(1000, self._update_clock)

    def _on_mode_select(self, event):
        mode = self._mode_var.get()
        if self._on_mode_change:
            self._on_mode_change(mode)

    def _on_search_focus(self, e):
        t = self._theme
        if self._search_entry.get() == "Search students, ID, or events...":
            self._search_entry.delete(0, "end")
            self._search_entry.config(fg=t.get("text"))

    def _on_search_blur(self, e):
        t = self._theme
        if not self._search_entry.get():
            self._search_entry.insert(0, "Search students, ID, or events...")
            self._search_entry.config(fg=t.get("text_muted"))

    def _on_search_submit(self, e):
        query = self._search_var.get().strip()
        if query and query != "Search students, ID, or events...":
            if self._on_search:
                self._on_search(query)

    def set_mode(self, mode: str):
        """Set mode combo externally."""
        self._mode_var.set(mode)

    def get_mode(self) -> str:
        return self._mode_var.get()
