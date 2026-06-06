"""
ui/widgets/camera_widget.py
============================
Live camera feed renderer using Canvas + PIL ImageTk.
Polls RuntimeManager.get_latest_frame() at ~30ms intervals.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from ui.theme import ThemeManager, Fonts, Spacing

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class CameraWidget(tk.Canvas):
    """
    Renders OpenCV BGR frames into a Tkinter Canvas.

    Polls a frame_source callable every refresh_ms milliseconds.
    Shows FPS, mode overlay, and "System Online"/"No Camera" badges.

    Parameters
    ----------
    parent : tk.Widget
    frame_source : callable  Returns np.ndarray (BGR) or None
    refresh_ms : int         Polling interval in ms (default 33 = ~30fps)
    show_overlay : bool      Show FPS/status overlay
    title : str              Card title
    """

    def __init__(self, parent, frame_source=None, refresh_ms=33,
                 show_overlay=True, title="Live Camera Status", **kwargs):
        self._theme = ThemeManager()
        self._frame_source = frame_source
        self._refresh_ms = refresh_ms
        self._show_overlay = show_overlay
        self._title = title
        self._photo = None  # Keep reference to prevent GC
        self._running = False
        self._fps_count = 0

        super().__init__(parent, highlightthickness=0,
                         bg=self._theme.get("surface"), **kwargs)

        self.bind("<Configure>", self._on_resize)

    def start(self):
        """Start polling frames."""
        self._running = True
        self._poll_frame()

    def stop(self):
        """Stop polling frames."""
        self._running = False

    def set_frame_source(self, source):
        """Set the frame source callable."""
        self._frame_source = source

    def _poll_frame(self):
        if not self._running:
            return

        if self._frame_source:
            try:
                frame = self._frame_source()
                if frame is not None:
                    self._render_frame(frame)
                else:
                    self._render_no_camera()
            except Exception:
                self._render_no_camera()
        else:
            self._render_no_camera()

        self.after(self._refresh_ms, self._poll_frame)

    def _render_frame(self, frame):
        """Convert BGR numpy array to ImageTk and display."""
        if not HAS_PIL:
            self._render_no_camera()
            return

        import cv2
        import numpy as np

        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10 or h < 10:
            return

        # Reserve space for title bar
        title_h = 36
        display_h = h - title_h

        # Convert BGR to RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb)

        # Scale to fit while maintaining aspect ratio
        img_w, img_h = img.size
        scale = min(w / img_w, display_h / img_h)
        new_w = int(img_w * scale)
        new_h = int(img_h * scale)
        img = img.resize((new_w, new_h), Image.LANCZOS)

        self._photo = ImageTk.PhotoImage(img)

        self.delete("all")
        t = self._theme

        # Card background
        self.create_rectangle(0, 0, w, h, fill=t.get("surface"), outline="")

        # Title bar
        self.create_text(Spacing.CARD_PAD, title_h // 2, text=self._title,
                         font=Fonts.TITLE_SM, fill=t.get("text"), anchor="w")

        # Online badge
        badge_x = w - Spacing.CARD_PAD
        self.create_oval(badge_x - 70, title_h // 2 - 5,
                         badge_x - 62, title_h // 2 + 3,
                         fill=t.get("success"), outline="")
        self.create_text(badge_x - 58, title_h // 2, text="System Online",
                         font=Fonts.BADGE, fill=t.get("success_text"), anchor="w")

        # Image centered below title
        offset_x = (w - new_w) // 2
        offset_y = title_h + (display_h - new_h) // 2
        self.create_image(offset_x, offset_y, image=self._photo, anchor="nw")

    def _render_no_camera(self):
        """Show placeholder when no camera feed."""
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10 or h < 10:
            return

        t = self._theme
        self.create_rectangle(0, 0, w, h, fill=t.get("surface"), outline="")

        title_h = 36
        self.create_text(Spacing.CARD_PAD, title_h // 2, text=self._title,
                         font=Fonts.TITLE_SM, fill=t.get("text"), anchor="w")

        # Offline badge
        badge_x = w - Spacing.CARD_PAD
        self.create_oval(badge_x - 60, title_h // 2 - 5,
                         badge_x - 52, title_h // 2 + 3,
                         fill=t.get("danger"), outline="")
        self.create_text(badge_x - 48, title_h // 2, text="Offline",
                         font=Fonts.BADGE, fill=t.get("danger_text"), anchor="w")

        # Placeholder center
        cy = title_h + (h - title_h) // 2
        self.create_text(w // 2, cy - 16, text="\u25A3",
                         font=(Fonts.FAMILY, 48), fill=t.get("text_muted"))
        self.create_text(w // 2, cy + 30, text="No Camera Feed",
                         font=Fonts.BODY, fill=t.get("text_muted"))
        self.create_text(w // 2, cy + 50, text="Start recognition to enable",
                         font=Fonts.BODY_XS, fill=t.get("text_muted"))

    def _on_resize(self, event=None):
        if not self._running:
            self._render_no_camera()
