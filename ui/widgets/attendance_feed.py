"""
ui/widgets/attendance_feed.py
==============================
Scrolling real-time attendance event list.
Subscribes to EventBus for live updates.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from ui.theme import ThemeManager, Fonts, Spacing


class AttendanceFeedItem(tk.Canvas):
    """Single row in the attendance feed."""

    def __init__(self, parent, name, roll, time_str, event_type="entry",
                 verified=True, **kwargs):
        self._theme = ThemeManager()
        t = self._theme

        super().__init__(parent, height=52, highlightthickness=0,
                         bg=t.get("surface"), **kwargs)

        self._name = name
        self._roll = roll
        self._time = time_str
        self._type = event_type
        self._verified = verified

        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 50:
            return

        t = self._theme

        # Avatar circle
        avatar_color = t.get("primary_light") if self._type == "entry" else t.get("info_light")
        text_color = t.get("primary") if self._type == "entry" else t.get("info")
        self.create_oval(12, 10, 42, 40, fill=avatar_color, outline="")
        initial = self._name[0].upper() if self._name else "?"
        self.create_text(27, 25, text=initial,
                         font=(Fonts.FAMILY, 12, "bold"), fill=text_color)

        # Name and roll
        self.create_text(52, 16, text=self._name,
                         font=Fonts.TITLE_SM, fill=t.get("text"), anchor="w")
        self.create_text(52, 34, text=self._roll,
                         font=Fonts.BODY_XS, fill=t.get("text_muted"), anchor="w")

        # Time
        self.create_text(w - 16, 16, text=self._time,
                         font=Fonts.BODY_XS, fill=t.get("text_muted"), anchor="e")

        # Verified badge
        if self._verified:
            badge_x = w - 16
            self._rounded_rect(badge_x - 52, 28, badge_x, 42, 6,
                                fill=t.get("badge_verified"), outline="")
            self.create_text(badge_x - 26, 35, text="Verified",
                             font=Fonts.BADGE, fill=t.get("badge_verified_text"))

        # Bottom border
        self.create_line(12, h - 1, w - 12, h - 1, fill=t.get("border_light"))

    def _rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)


class AttendanceFeed(ttk.Frame):
    """
    Scrollable real-time attendance feed card.
    Shows recent entry/exit events with names, times, and badges.
    """

    MAX_ITEMS = 50

    def __init__(self, parent, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="Card.TFrame", **kwargs)

        self._items_data = []
        self._build()

    def _build(self):
        t = self._theme

        # Title bar
        title_frame = tk.Frame(self, bg=t.get("surface"))
        title_frame.pack(fill="x", padx=Spacing.CARD_PAD,
                         pady=(Spacing.CARD_PAD, Spacing.SM))

        tk.Label(title_frame, text="Real-Time Attendance Feed",
                 font=Fonts.TITLE_SM, fg=t.get("text"),
                 bg=t.get("surface")).pack(side="left")

        tk.Label(title_frame, text="View all",
                 font=Fonts.BODY_XS, fg=t.get("primary"),
                 bg=t.get("surface"), cursor="hand2").pack(side="right")

        # Scrollable content
        self._canvas = tk.Canvas(self, highlightthickness=0,
                                 bg=t.get("surface"))
        self._scrollbar = ttk.Scrollbar(self, orient="vertical",
                                         command=self._canvas.yview)
        self._inner = tk.Frame(self._canvas, bg=t.get("surface"))

        self._inner.bind("<Configure>",
                         lambda e: self._canvas.configure(
                             scrollregion=self._canvas.bbox("all")))

        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._inner, anchor="nw")

        self._canvas.configure(yscrollcommand=self._scrollbar.set)
        self._canvas.pack(fill="both", expand=True, padx=4)

        # Bind canvas resize to inner frame width
        self._canvas.bind("<Configure>", self._on_canvas_resize)

        # Bottom status
        bottom = tk.Frame(self, bg=t.get("surface"))
        bottom.pack(fill="x", padx=Spacing.CARD_PAD, pady=(4, Spacing.SM))

        self._status_dot = tk.Canvas(bottom, width=8, height=8,
                                     highlightthickness=0,
                                     bg=t.get("surface"))
        self._status_dot.pack(side="left", padx=(0, 6))
        self._status_dot.create_oval(0, 0, 8, 8, fill=t.get("success"),
                                     outline="")
        tk.Label(bottom, text="Live updates active",
                 font=Fonts.BODY_XS, fg=t.get("success_text"),
                 bg=t.get("surface")).pack(side="left")

    def _on_canvas_resize(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    def add_event(self, name: str, roll: str, event_type: str = "entry",
                  confidence: float = 0.0):
        """Add a new attendance event to the top of the feed."""
        time_str = datetime.now().strftime("%I:%M:%S %p")

        item = AttendanceFeedItem(self._inner, name, roll, time_str,
                                  event_type, verified=(confidence > 0.4))
        item.pack(fill="x", before=self._inner.winfo_children()[0]
                  if self._inner.winfo_children() else None)

        self._items_data.insert(0, {"name": name, "roll": roll,
                                    "type": event_type, "time": time_str})

        # Trim old items
        children = self._inner.winfo_children()
        while len(children) > self.MAX_ITEMS:
            children[-1].destroy()
            children = self._inner.winfo_children()
            if self._items_data:
                self._items_data.pop()

        # Scroll to top
        self._canvas.yview_moveto(0)

    def clear(self):
        """Clear all items."""
        for child in self._inner.winfo_children():
            child.destroy()
        self._items_data.clear()
