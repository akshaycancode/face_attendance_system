"""
ui/pages/settings_page.py
===========================
System configuration page with grouped setting cards.
Changes update config module attributes at runtime.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk

import config
from ui.theme import ThemeManager, Fonts, Spacing
from ui.widgets.modern_button import ModernButton


class SettingsPage(ttk.Frame):
    """
    Settings page with grouped configuration cards.

    Groups:
    1. Recognition Settings
    2. Camera Settings
    3. Scheduler Settings
    4. Kiosk Settings
    5. System / Watchdog Settings
    """

    def __init__(self, parent, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="TFrame", **kwargs)
        self._vars = {}
        self._build()

    def _build(self):
        t = self._theme

        # Scrollable container
        outer = tk.Frame(self, bg=t.get("bg"))
        outer.pack(fill="both", expand=True)

        canvas = tk.Canvas(outer, bg=t.get("bg"), highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        self._scroll_frame = tk.Frame(canvas, bg=t.get("bg"))

        self._scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        canvas_win = canvas.create_window((0, 0), window=self._scroll_frame,
                                           anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(canvas_win, width=e.width))

        # Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        main = self._scroll_frame

        # ── Title ─────────────────────────────────────────────────────────
        title_frame = tk.Frame(main, bg=t.get("bg"))
        title_frame.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.XL, Spacing.LG))

        tk.Label(title_frame, text="Settings",
                 font=Fonts.TITLE_LG, fg=t.get("text"),
                 bg=t.get("bg")).pack(side="left")

        # ── 1. Recognition Settings ──────────────────────────────────────
        self._build_card(main, "Recognition Settings", [
            ("Recognition Threshold", "scale", "RECOGNITION_THRESHOLD",
             config.RECOGNITION_THRESHOLD, 0.1, 1.0, 0.01),
            ("Frame Skip (inference every Nth frame)", "spinbox", "FRAME_SKIP",
             config.FRAME_SKIP, 1, 10),
            ("Min Detection Confidence", "scale", "MIN_FACE_DETECTION_CONFIDENCE",
             config.MIN_FACE_DETECTION_CONFIDENCE, 0.1, 1.0, 0.05),
            ("Recognition Interval (ms)", "spinbox", "RECOGNITION_INTERVAL_MS",
             config.RECOGNITION_INTERVAL_MS, 50, 1000),
            ("Tracking Re-ID Frames", "spinbox", "TRACKING_RE_ID_FRAMES",
             config.TRACKING_RE_ID_FRAMES, 5, 60),
            ("Duplicate Cooldown (seconds)", "spinbox", "DUPLICATE_COOLDOWN_SECONDS",
             config.DUPLICATE_COOLDOWN_SECONDS, 10, 600),
        ])

        # ── 2. Camera Settings ───────────────────────────────────────────
        self._build_card(main, "Camera Settings", [
            ("Camera Backend", "combo", "CAMERA_BACKEND",
             config.CAMERA_BACKEND, ["auto", "webcam", "picamera2"]),
            ("Camera Index (USB)", "spinbox", "CAMERA_INDEX",
             config.CAMERA_INDEX, 0, 10),
            ("Frame Width", "spinbox", "FRAME_WIDTH",
             config.FRAME_WIDTH, 320, 1920),
            ("Frame Height", "spinbox", "FRAME_HEIGHT",
             config.FRAME_HEIGHT, 240, 1080),
        ])

        # ── 3. Scheduler Settings ────────────────────────────────────────
        self._build_card(main, "Scheduler Settings", [
            ("Enable Scheduler", "check", "SCHEDULER_ENABLED",
             config.SCHEDULER_ENABLED),
            ("Entry Time (HH:MM)", "entry", "SCHEDULER_ENTRY_TIME",
             config.SCHEDULER_ENTRY_TIME),
            ("Exit Time (HH:MM)", "entry", "SCHEDULER_EXIT_TIME",
             config.SCHEDULER_EXIT_TIME),
            ("Idle Time (HH:MM)", "entry", "SCHEDULER_IDLE_TIME",
             config.SCHEDULER_IDLE_TIME),
            ("Check Interval (seconds)", "spinbox", "SCHEDULER_CHECK_INTERVAL",
             config.SCHEDULER_CHECK_INTERVAL, 5, 300),
        ])

        # ── 4. Kiosk Settings ────────────────────────────────────────────
        self._build_card(main, "Kiosk Settings", [
            ("Fullscreen on Start", "check", "KIOSK_FULLSCREEN",
             config.KIOSK_FULLSCREEN),
            ("Show FPS", "check", "KIOSK_SHOW_FPS",
             config.KIOSK_SHOW_FPS),
            ("Show Clock", "check", "KIOSK_SHOW_CLOCK",
             config.KIOSK_SHOW_CLOCK),
            ("Auto Start Mode", "combo", "KIOSK_AUTO_START_MODE",
             config.KIOSK_AUTO_START_MODE,
             ["ENTRY", "EXIT", "AUTO", "IDLE"]),
        ])

        # ── 5. System / Watchdog ─────────────────────────────────────────
        self._build_card(main, "System & Watchdog", [
            ("Enable Watchdog", "check", "WATCHDOG_ENABLED",
             config.WATCHDOG_ENABLED),
            ("Health Check Interval (s)", "spinbox", "WATCHDOG_CHECK_INTERVAL",
             config.WATCHDOG_CHECK_INTERVAL, 5, 120),
            ("Max Thread Restarts", "spinbox", "WATCHDOG_MAX_RESTARTS",
             config.WATCHDOG_MAX_RESTARTS, 1, 20),
            ("Memory Limit (MB)", "spinbox", "WATCHDOG_MEMORY_LIMIT_MB",
             config.WATCHDOG_MEMORY_LIMIT_MB, 200, 2048),
        ])

        # ── Buttons ──────────────────────────────────────────────────────
        btn_frame = tk.Frame(main, bg=t.get("bg"))
        btn_frame.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.LG, Spacing.XXL))

        apply_btn = ModernButton(btn_frame, text="Apply Settings",
                                 command=self._apply, color="primary",
                                 width=160, height=40)
        apply_btn.pack(side="left", padx=(0, Spacing.SM))

        reset_btn = ModernButton(btn_frame, text="Reset to Defaults",
                                 command=self._reset, color="secondary",
                                 width=160, height=40)
        reset_btn.pack(side="left", padx=(0, Spacing.SM))

        self._status_label = tk.Label(btn_frame, text="",
                                      font=Fonts.BODY_SM,
                                      fg=t.get("success_text"),
                                      bg=t.get("bg"))
        self._status_label.pack(side="left", padx=Spacing.LG)

    def _build_card(self, parent, title: str, fields: list):
        """Build a settings card with grouped fields."""
        t = self._theme

        card = tk.Frame(parent, bg=t.get("surface"),
                        highlightbackground=t.get("border"),
                        highlightthickness=1)
        card.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.MD))

        # Card title
        tk.Label(card, text=title, font=Fonts.TITLE_SM,
                 fg=t.get("text"), bg=t.get("surface")).pack(
            anchor="w", padx=Spacing.CARD_PAD,
            pady=(Spacing.CARD_PAD, Spacing.SM))

        # Separator
        tk.Frame(card, bg=t.get("border"), height=1).pack(
            fill="x", padx=Spacing.CARD_PAD)

        # Fields
        for field_def in fields:
            self._build_field(card, field_def)

        # Bottom padding
        tk.Frame(card, bg=t.get("surface"), height=Spacing.SM).pack()

    def _build_field(self, parent, field_def):
        """Build a single settings field row."""
        t = self._theme
        label_text = field_def[0]
        field_type = field_def[1]
        config_key = field_def[2]
        current_val = field_def[3]

        row = tk.Frame(parent, bg=t.get("surface"))
        row.pack(fill="x", padx=Spacing.CARD_PAD, pady=(Spacing.SM, 0))

        # Label
        tk.Label(row, text=label_text, font=Fonts.BODY,
                 fg=t.get("text_secondary"),
                 bg=t.get("surface")).pack(side="left")

        # Widget
        if field_type == "scale":
            from_, to_ = field_def[4], field_def[5]
            resolution = field_def[6] if len(field_def) > 6 else 0.01
            var = tk.DoubleVar(value=current_val)
            self._vars[config_key] = var

            val_label = tk.Label(row, text=f"{current_val:.2f}",
                                 font=Fonts.MONO, fg=t.get("text"),
                                 bg=t.get("surface"), width=6)
            val_label.pack(side="right", padx=(Spacing.SM, 0))

            scale = ttk.Scale(row, from_=from_, to=to_, variable=var,
                              orient="horizontal", length=200,
                              command=lambda v, lbl=val_label:
                                  lbl.config(text=f"{float(v):.2f}"))
            scale.pack(side="right")

        elif field_type == "spinbox":
            from_, to_ = field_def[4], field_def[5]
            var = tk.IntVar(value=int(current_val))
            self._vars[config_key] = var
            spin = ttk.Spinbox(row, from_=from_, to=to_,
                               textvariable=var, width=8,
                               font=Fonts.INPUT)
            spin.pack(side="right")

        elif field_type == "combo":
            options = field_def[4]
            var = tk.StringVar(value=str(current_val))
            self._vars[config_key] = var
            combo = ttk.Combobox(row, textvariable=var,
                                 values=options, state="readonly",
                                 width=14, font=Fonts.INPUT)
            combo.pack(side="right")

        elif field_type == "check":
            var = tk.BooleanVar(value=bool(current_val))
            self._vars[config_key] = var
            chk = ttk.Checkbutton(row, variable=var)
            chk.pack(side="right")

        elif field_type == "entry":
            var = tk.StringVar(value=str(current_val))
            self._vars[config_key] = var
            entry = ttk.Entry(row, textvariable=var, width=12,
                              font=Fonts.INPUT)
            entry.pack(side="right")

    def _apply(self):
        """Apply all settings to the config module at runtime."""
        applied = 0
        for key, var in self._vars.items():
            try:
                val = var.get()
                old = getattr(config, key, None)
                if old is not None:
                    # Cast to original type
                    if isinstance(old, float):
                        val = float(val)
                    elif isinstance(old, int):
                        val = int(val)
                    elif isinstance(old, bool):
                        val = bool(val)
                    else:
                        val = str(val)
                    setattr(config, key, val)
                    applied += 1
            except Exception as exc:
                print(f"[Settings] Error applying {key}: {exc}")

        t = self._theme
        self._status_label.config(
            text=f"Applied {applied} settings successfully",
            fg=t.get("success_text"))
        self.after(3000, lambda: self._status_label.config(text=""))

    def _reset(self):
        """Reset all fields to current config values."""
        defaults = {
            "RECOGNITION_THRESHOLD": 0.42,
            "FRAME_SKIP": 2,
            "MIN_FACE_DETECTION_CONFIDENCE": 0.5,
            "RECOGNITION_INTERVAL_MS": 100,
            "TRACKING_RE_ID_FRAMES": 15,
            "DUPLICATE_COOLDOWN_SECONDS": 60,
            "CAMERA_BACKEND": "auto",
            "CAMERA_INDEX": 0,
            "FRAME_WIDTH": 1280,
            "FRAME_HEIGHT": 720,
            "SCHEDULER_ENABLED": False,
            "SCHEDULER_ENTRY_TIME": "08:00",
            "SCHEDULER_EXIT_TIME": "15:00",
            "SCHEDULER_IDLE_TIME": "17:00",
            "SCHEDULER_CHECK_INTERVAL": 30,
            "KIOSK_FULLSCREEN": True,
            "KIOSK_SHOW_FPS": True,
            "KIOSK_SHOW_CLOCK": True,
            "KIOSK_AUTO_START_MODE": "AUTO",
            "WATCHDOG_ENABLED": True,
            "WATCHDOG_CHECK_INTERVAL": 10,
            "WATCHDOG_MAX_RESTARTS": 5,
            "WATCHDOG_MEMORY_LIMIT_MB": 800,
        }

        for key, default_val in defaults.items():
            if key in self._vars:
                self._vars[key].set(default_val)
                setattr(config, key, default_val)

        t = self._theme
        self._status_label.config(
            text="Reset to defaults",
            fg=t.get("warning_text"))
        self.after(3000, lambda: self._status_label.config(text=""))

    def refresh(self):
        """Reload current config values into fields."""
        for key, var in self._vars.items():
            val = getattr(config, key, None)
            if val is not None:
                var.set(val)
