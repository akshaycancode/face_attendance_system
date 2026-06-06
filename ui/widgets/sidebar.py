"""
ui/widgets/sidebar.py
======================
Left navigation panel matching the EduVision reference.
White background, blue active highlight, clean icons + labels.
System status at bottom.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from ui.theme import ThemeManager, Fonts, Spacing
from ui.widgets.status_indicator import StatusIndicator


class SidebarItem(tk.Canvas):
    """A single navigation item in the sidebar."""

    def __init__(self, parent, icon, label, page_name, command=None, **kwargs):
        self._theme = ThemeManager()
        self._icon = icon
        self._label = label
        self._page_name = page_name
        self._command = command
        self._active = False
        self._hovered = False

        super().__init__(parent, height=42, highlightthickness=0,
                         bg=self._theme.get("sidebar_bg"), cursor="hand2", **kwargs)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_click)
        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10:
            return

        t = self._theme
        if self._active:
            # Active: blue left border + light blue background
            self._rounded_rect(4, 2, w - 4, h - 2, 8,
                                fill=t.get("primary_light"), outline="")
            self.create_line(4, 8, 4, h - 8, fill=t.get("primary"), width=3)
            text_color = t.get("primary")
            font = Fonts.NAV_ITEM_ACTIVE
        elif self._hovered:
            self._rounded_rect(4, 2, w - 4, h - 2, 8,
                                fill=t.get("bg"), outline="")
            text_color = t.get("text")
            font = Fonts.NAV_ITEM
        else:
            text_color = t.get("text_secondary")
            font = Fonts.NAV_ITEM

        # Icon
        self.create_text(32, h // 2, text=self._icon,
                         font=(Fonts.FAMILY, 14), fill=text_color)
        # Label
        self.create_text(56, h // 2, text=self._label,
                         font=font, fill=text_color, anchor="w")

    def _on_enter(self, e):
        self._hovered = True
        self._draw()

    def _on_leave(self, e):
        self._hovered = False
        self._draw()

    def _on_click(self, e):
        if self._command:
            self._command(self._page_name)

    def set_active(self, active: bool):
        self._active = active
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


class Sidebar(ttk.Frame):
    """
    Left sidebar with logo, nav items, and system status.

    Parameters
    ----------
    parent : tk.Widget
    on_navigate : callable  receives page_name string
    """

    NAV_ITEMS = [
        ("\u2302", "Dashboard",  "dashboard"),    # House icon
        ("\u2611", "Attendance", "attendance"),    # Checkbox
        ("\u263A", "Students",   "students"),      # Smiley
        ("\u2261", "Analytics",  "analytics"),     # Bars
        ("\u2637", "Reports",    "reports"),       # Trigram
        ("\u270E", "Enrollment", "enrollment"),    # Pencil
        ("\u2699", "Settings",   "settings"),      # Gear
    ]

    def __init__(self, parent, on_navigate=None, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="Sidebar.TFrame",
                         width=Spacing.SIDEBAR_WIDTH, **kwargs)
        self.pack_propagate(False)

        self._on_navigate = on_navigate
        self._items: dict[str, SidebarItem] = {}
        self._active_page = "dashboard"

        self._build()

    def _build(self):
        t = self._theme

        # ── Logo area ────────────────────────────────────────────────────
        logo_frame = tk.Frame(self, bg=t.get("sidebar_bg"), height=70)
        logo_frame.pack(fill="x", pady=(0, 8))
        logo_frame.pack_propagate(False)

        logo_canvas = tk.Canvas(logo_frame, height=70, highlightthickness=0,
                                bg=t.get("sidebar_bg"))
        logo_canvas.pack(fill="x")

        # Logo icon circle
        logo_canvas.create_oval(16, 15, 46, 45, fill=t.get("primary"),
                                outline="")
        logo_canvas.create_text(31, 30, text="AV",
                                font=(Fonts.FAMILY, 11, "bold"),
                                fill=t.get("text_white"))
        # App name
        logo_canvas.create_text(56, 24, text="AttendVision",
                                font=(Fonts.FAMILY, 14, "bold"),
                                fill=t.get("text"), anchor="w")
        logo_canvas.create_text(56, 42, text="Smart Attendance",
                                font=Fonts.BODY_XS, fill=t.get("text_muted"),
                                anchor="w")

        # ── Separator ────────────────────────────────────────────────────
        sep = tk.Frame(self, bg=t.get("border"), height=1)
        sep.pack(fill="x", padx=16, pady=(0, 8))

        # ── Nav items ────────────────────────────────────────────────────
        nav_frame = tk.Frame(self, bg=t.get("sidebar_bg"))
        nav_frame.pack(fill="both", expand=True, padx=8)

        for icon, label, page_name in self.NAV_ITEMS:
            item = SidebarItem(nav_frame, icon, label, page_name,
                               command=self._handle_nav)
            item.pack(fill="x", pady=2)
            self._items[page_name] = item

        # Set initial active
        if "dashboard" in self._items:
            self._items["dashboard"].set_active(True)

        # ── Bottom status ────────────────────────────────────────────────
        bottom = tk.Frame(self, bg=t.get("sidebar_bg"))
        bottom.pack(fill="x", side="bottom", padx=16, pady=12)

        sep2 = tk.Frame(bottom, bg=t.get("border"), height=1)
        sep2.pack(fill="x", pady=(0, 10))

        # System status indicator
        status_frame = tk.Frame(bottom, bg=t.get("sidebar_bg"))
        status_frame.pack(fill="x")

        self._sys_dot = tk.Canvas(status_frame, width=12, height=12,
                                  highlightthickness=0, bg=t.get("sidebar_bg"))
        self._sys_dot.pack(side="left", padx=(0, 6))
        self._sys_dot.create_oval(1, 1, 11, 11, fill=t.get("success"),
                                  outline="")

        self._sys_label = tk.Label(status_frame, text="System Status",
                                   font=Fonts.BODY_SM, fg=t.get("text"),
                                   bg=t.get("sidebar_bg"))
        self._sys_label.pack(side="left")

        self._sys_sub = tk.Label(bottom, text="All Systems Operational",
                                 font=Fonts.BODY_XS, fg=t.get("success_text"),
                                 bg=t.get("sidebar_bg"))
        self._sys_sub.pack(anchor="w", padx=(18, 0))

    def _handle_nav(self, page_name: str):
        if page_name == self._active_page:
            return
        # Deactivate old
        if self._active_page in self._items:
            self._items[self._active_page].set_active(False)
        # Activate new
        self._active_page = page_name
        if page_name in self._items:
            self._items[page_name].set_active(True)
        # Callback
        if self._on_navigate:
            self._on_navigate(page_name)

    def set_active(self, page_name: str):
        """Programmatically set the active nav item."""
        self._handle_nav(page_name)

    def update_system_status(self, online: bool, message: str = ""):
        """Update the bottom system status indicator."""
        t = self._theme
        color = t.get("success") if online else t.get("danger")
        self._sys_dot.delete("all")
        self._sys_dot.create_oval(1, 1, 11, 11, fill=color, outline="")
        if message:
            self._sys_sub.config(
                text=message,
                fg=t.get("success_text") if online else t.get("danger_text"))
