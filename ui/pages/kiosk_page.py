"""
ui/pages/kiosk_page.py
=======================
Fullscreen kiosk mode for unattended recognition.
Full-width camera feed with large overlay for recognized persons.
No sidebar/navbar — clean fullscreen.
Admin unlock: Ctrl+Shift+A -> password dialog.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk, simpledialog
from datetime import datetime
import time

from ui.theme import ThemeManager, Fonts, Spacing
from state_manager import StateManager
from core.event_bus import EventBus, Events

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class KioskPage(tk.Frame):
    """
    Fullscreen kiosk display for 24/7 unattended operation.

    Features:
    - Full camera feed background
    - Large recognition overlay (name + roll + entry/exit)
    - Clock display
    - FPS counter
    - Admin unlock (Ctrl+Shift+A)
    """

    OVERLAY_DURATION_MS = 4000  # How long recognition overlay shows

    def __init__(self, parent, frame_source=None,
                 on_admin_unlock=None, **kwargs):
        self._theme = ThemeManager()
        t = self._theme
        super().__init__(parent, bg="#000000", **kwargs)

        self._frame_source = frame_source
        self._on_admin_unlock = on_admin_unlock
        self._state = StateManager()
        self._bus = EventBus()
        self._photo = None
        self._running = False
        self._overlay_visible = False
        self._overlay_hide_id = None

        self._build()
        self._subscribe_events()

    def _build(self):
        t = self._theme

        # Full canvas for camera + overlays
        self._canvas = tk.Canvas(self, bg="#000000", highlightthickness=0)
        self._canvas.pack(fill="both", expand=True)

        # Bind keyboard
        self.bind_all("<Control-Shift-A>", self._on_admin_shortcut)

    def _subscribe_events(self):
        self._bus.subscribe(Events.ENTRY_MARKED, self._on_recognition)
        self._bus.subscribe(Events.EXIT_MARKED, self._on_recognition)
        self._bus.subscribe(Events.UNKNOWN_FACE, self._on_unknown)

    def start(self):
        """Start the kiosk display loop."""
        self._running = True
        self._poll_frame()

    def stop(self):
        """Stop the kiosk display."""
        self._running = False

    def set_frame_source(self, source):
        self._frame_source = source

    def _poll_frame(self):
        if not self._running:
            return

        w = self._canvas.winfo_width()
        h = self._canvas.winfo_height()

        if w > 10 and h > 10 and self._frame_source:
            try:
                frame = self._frame_source()
                if frame is not None:
                    self._render_frame(frame, w, h)
                else:
                    self._render_idle(w, h)
            except Exception:
                self._render_idle(w, h)
        else:
            self._render_idle(w, h)

        self.after(33, self._poll_frame)

    def _render_frame(self, frame, w, h):
        if not HAS_PIL:
            return

        import cv2
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb)

        # Scale to fill
        img_w, img_h = img.size
        scale = max(w / img_w, h / img_h)
        new_w = int(img_w * scale)
        new_h = int(img_h * scale)
        img = img.resize((new_w, new_h), Image.LANCZOS)

        # Center crop
        left = (new_w - w) // 2
        top_ = (new_h - h) // 2
        img = img.crop((left, top_, left + w, top_ + h))

        self._photo = ImageTk.PhotoImage(img)
        self._canvas.delete("camera")
        self._canvas.create_image(0, 0, image=self._photo, anchor="nw",
                                  tags="camera")

        # Overlays on top
        self._draw_overlays(w, h)

    def _render_idle(self, w, h):
        self._canvas.delete("camera")
        self._canvas.create_rectangle(0, 0, w, h, fill="#0f172a",
                                      tags="camera")
        self._canvas.create_text(w // 2, h // 2 - 20,
                                 text="ATTENDVISION",
                                 font=(Fonts.FAMILY, 36, "bold"),
                                 fill="#3b82f6", tags="camera")
        self._canvas.create_text(w // 2, h // 2 + 20,
                                 text="Waiting for camera...",
                                 font=Fonts.BODY, fill="#94a3b8",
                                 tags="camera")
        self._draw_overlays(w, h)

    def _draw_overlays(self, w, h):
        """Draw persistent overlays (clock, FPS, mode)."""
        self._canvas.delete("overlay_static")

        # Clock (top right)
        now = datetime.now()
        clock_text = now.strftime("%I:%M:%S %p")
        date_text = now.strftime("%A, %B %d")
        self._canvas.create_text(w - 20, 20, text=clock_text,
                                 font=(Fonts.FAMILY, 20, "bold"),
                                 fill="#ffffff", anchor="ne",
                                 tags="overlay_static")
        self._canvas.create_text(w - 20, 48, text=date_text,
                                 font=Fonts.BODY, fill="#94a3b8",
                                 anchor="ne", tags="overlay_static")

        # Mode badge (top left)
        mode = self._state.get_mode()
        mode_colors = {"ENTRY": "#22c55e", "EXIT": "#6366f1",
                       "AUTO": "#3b82f6", "IDLE": "#94a3b8"}
        mode_color = mode_colors.get(mode, "#94a3b8")

        self._canvas.create_oval(16, 16, 28, 28, fill=mode_color,
                                 outline="", tags="overlay_static")
        self._canvas.create_text(36, 22, text=f"Mode: {mode}",
                                 font=(Fonts.FAMILY, 13, "bold"),
                                 fill="#ffffff", anchor="w",
                                 tags="overlay_static")

        # FPS (bottom left)
        snap = self._state.snapshot()
        self._canvas.create_text(20, h - 20, text=f"FPS: {snap.fps:.1f}",
                                 font=Fonts.MONO, fill="#64748b",
                                 anchor="sw", tags="overlay_static")

    def _on_recognition(self, event):
        """Show recognition overlay."""
        data = event.data
        name = data.get("name", "Unknown")
        roll = data.get("roll_no", "")
        confidence = data.get("confidence", 0.0)
        event_type = data.get("event_type", "entry")

        self.after(0, lambda: self._show_overlay(name, roll, confidence,
                                                  event_type))

    def _on_unknown(self, event):
        self.after(0, lambda: self._show_overlay("Unknown Person", "",
                                                  0.0, "unknown"))

    def _show_overlay(self, name, roll, confidence, event_type):
        """Display large recognition overlay."""
        self._canvas.delete("recognition_overlay")

        w = self._canvas.winfo_width()
        h = self._canvas.winfo_height()
        if w < 100:
            return

        # Semi-transparent bar at bottom
        bar_h = 140
        bar_y = h - bar_h

        # Background bar
        colors = {"entry": "#22c55e", "exit": "#6366f1", "unknown": "#ef4444"}
        accent = colors.get(event_type, "#3b82f6")

        self._canvas.create_rectangle(0, bar_y, w, h, fill="#000000",
                                      stipple="gray50",
                                      tags="recognition_overlay")
        self._canvas.create_rectangle(0, bar_y, w, bar_y + 4, fill=accent,
                                      tags="recognition_overlay")

        # Name
        self._canvas.create_text(w // 2, bar_y + 35, text=name,
                                 font=(Fonts.FAMILY, 32, "bold"),
                                 fill="#ffffff",
                                 tags="recognition_overlay")

        # Roll + event type
        label = f"{roll}  |  {event_type.upper()}" if roll else event_type.upper()
        self._canvas.create_text(w // 2, bar_y + 70, text=label,
                                 font=(Fonts.FAMILY, 16),
                                 fill="#e2e8f0",
                                 tags="recognition_overlay")

        # Confidence bar
        bar_left = w // 2 - 100
        bar_right = w // 2 + 100
        bar_top = bar_y + 90
        bar_bot = bar_y + 100

        self._canvas.create_rectangle(bar_left, bar_top, bar_right, bar_bot,
                                      fill="#334155", outline="",
                                      tags="recognition_overlay")
        fill_right = bar_left + int(200 * min(confidence, 1.0))
        self._canvas.create_rectangle(bar_left, bar_top, fill_right, bar_bot,
                                      fill=accent, outline="",
                                      tags="recognition_overlay")

        conf_text = f"{confidence * 100:.1f}%"
        self._canvas.create_text(w // 2, bar_y + 118, text=conf_text,
                                 font=Fonts.BODY_SM, fill="#94a3b8",
                                 tags="recognition_overlay")

        # Auto-hide
        if self._overlay_hide_id:
            self.after_cancel(self._overlay_hide_id)
        self._overlay_hide_id = self.after(
            self.OVERLAY_DURATION_MS,
            lambda: self._canvas.delete("recognition_overlay"))

    def _on_admin_shortcut(self, event):
        """Ctrl+Shift+A: prompt for admin password."""
        pwd = simpledialog.askstring("Admin Unlock", "Enter admin password:",
                                     show="*", parent=self)
        if pwd == "admin123":
            if self._on_admin_unlock:
                self._on_admin_unlock()

    def cleanup(self):
        """Unsubscribe from events."""
        try:
            self._bus.unsubscribe(Events.ENTRY_MARKED, self._on_recognition)
            self._bus.unsubscribe(Events.EXIT_MARKED, self._on_recognition)
            self._bus.unsubscribe(Events.UNKNOWN_FACE, self._on_unknown)
        except Exception:
            pass
        self._running = False
