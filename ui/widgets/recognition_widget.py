"""
ui/widgets/recognition_widget.py
=================================
AI Recognition panel showing last recognized person.
Displays: name, roll, confidence score bar, timestamp, match status.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from ui.theme import ThemeManager, Fonts, Spacing


class RecognitionWidget(ttk.Frame):
    """
    AI Recognition panel matching the EduVision dashboard reference.
    Shows last recognized student with confidence bar and status.
    """

    def __init__(self, parent, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="Card.TFrame", **kwargs)

        self._last_name = ""
        self._last_roll = ""
        self._last_confidence = 0.0
        self._last_time = ""
        self._match_success = False
        self._fade_after_id = None

        self._build()

    def _build(self):
        t = self._theme

        # Title bar with match status
        title_frame = tk.Frame(self, bg=t.get("surface"))
        title_frame.pack(fill="x", padx=Spacing.CARD_PAD,
                         pady=(Spacing.CARD_PAD, Spacing.SM))

        tk.Label(title_frame, text="AI Recognition",
                 font=Fonts.TITLE_SM, fg=t.get("text"),
                 bg=t.get("surface")).pack(side="left")

        self._match_frame = tk.Frame(title_frame, bg=t.get("surface"))
        self._match_frame.pack(side="right")

        self._match_dot = tk.Canvas(self._match_frame, width=8, height=8,
                                    highlightthickness=0,
                                    bg=t.get("surface"))
        self._match_dot.pack(side="left", padx=(0, 4))

        self._match_label = tk.Label(self._match_frame, text="Waiting...",
                                     font=Fonts.BADGE, fg=t.get("text_muted"),
                                     bg=t.get("surface"))
        self._match_label.pack(side="left")

        # Content area
        content = tk.Frame(self, bg=t.get("surface"))
        content.pack(fill="both", expand=True, padx=Spacing.CARD_PAD)

        # Name and roll
        self._name_label = tk.Label(content, text="--",
                                    font=Fonts.TITLE_MD, fg=t.get("text"),
                                    bg=t.get("surface"))
        self._name_label.pack(anchor="w", pady=(Spacing.SM, 0))

        roll_frame = tk.Frame(content, bg=t.get("surface"))
        roll_frame.pack(anchor="w", pady=(2, Spacing.MD))

        self._roll_label = tk.Label(roll_frame, text="",
                                    font=Fonts.BODY_SM,
                                    fg=t.get("text_muted"),
                                    bg=t.get("surface"))
        self._roll_label.pack(side="left")

        self._verified_label = tk.Label(roll_frame, text="",
                                        font=Fonts.BADGE,
                                        bg=t.get("surface"))
        self._verified_label.pack(side="left", padx=(8, 0))

        # Confidence score
        conf_title = tk.Label(content, text="Confidence Score",
                              font=Fonts.BODY_XS, fg=t.get("text_muted"),
                              bg=t.get("surface"))
        conf_title.pack(anchor="w")

        self._conf_value = tk.Label(content, text="--",
                                    font=(Fonts.FAMILY, 24, "bold"),
                                    fg=t.get("text"),
                                    bg=t.get("surface"))
        self._conf_value.pack(anchor="w")

        # Confidence bar
        bar_frame = tk.Frame(content, bg=t.get("surface"), height=8)
        bar_frame.pack(fill="x", pady=(4, Spacing.MD))
        bar_frame.pack_propagate(False)

        self._conf_bar_bg = tk.Frame(bar_frame, bg=t.get("confidence_bg"))
        self._conf_bar_bg.place(relx=0, rely=0, relwidth=1, relheight=1)

        self._conf_bar = tk.Frame(bar_frame, bg=t.get("confidence_high"))
        self._conf_bar.place(relx=0, rely=0, relwidth=0, relheight=1)

        # Time and location
        details = tk.Frame(content, bg=t.get("surface"))
        details.pack(fill="x", pady=(0, Spacing.SM))

        time_frame = tk.Frame(details, bg=t.get("surface"))
        time_frame.pack(side="left")
        tk.Label(time_frame, text="Time", font=Fonts.BODY_XS,
                 fg=t.get("text_muted"), bg=t.get("surface")).pack(anchor="w")
        self._time_label = tk.Label(time_frame, text="--",
                                    font=Fonts.BODY_SM, fg=t.get("text"),
                                    bg=t.get("surface"))
        self._time_label.pack(anchor="w")

        loc_frame = tk.Frame(details, bg=t.get("surface"))
        loc_frame.pack(side="right")
        tk.Label(loc_frame, text="Mode", font=Fonts.BODY_XS,
                 fg=t.get("text_muted"), bg=t.get("surface")).pack(anchor="e")
        self._mode_label = tk.Label(loc_frame, text="--",
                                    font=Fonts.BODY_SM, fg=t.get("text"),
                                    bg=t.get("surface"))
        self._mode_label.pack(anchor="e")

        # Bottom success banner
        self._banner_frame = tk.Frame(self, bg=t.get("success_light"))
        self._banner_frame.pack(fill="x", padx=Spacing.SM,
                                pady=(0, Spacing.SM), ipady=8)

        self._banner_label = tk.Label(self._banner_frame,
                                      text="Waiting for recognition...",
                                      font=Fonts.BODY_SM,
                                      fg=t.get("text_muted"),
                                      bg=t.get("success_light"))
        self._banner_label.pack()

    def update_recognition(self, name: str, roll: str, confidence: float,
                           event_type: str = "entry", mode: str = "AUTO"):
        """Update the panel with a new recognition result."""
        t = self._theme
        self._last_name = name
        self._last_roll = roll
        self._last_confidence = confidence
        self._last_time = datetime.now().strftime("%I:%M:%S %p")
        self._match_success = confidence > 0.4

        # Name and roll
        self._name_label.config(text=name)
        self._roll_label.config(text=roll)

        # Verified badge
        if self._match_success:
            self._verified_label.config(text=" Verified ",
                                        fg=t.get("badge_verified_text"),
                                        bg=t.get("badge_verified"))
        else:
            self._verified_label.config(text=" Low Match ",
                                        fg=t.get("warning_text"),
                                        bg=t.get("warning_light"))

        # Match status
        if self._match_success:
            self._match_dot.delete("all")
            self._match_dot.create_oval(0, 0, 8, 8,
                                        fill=t.get("success"), outline="")
            self._match_label.config(text="Match Successful",
                                     fg=t.get("success_text"))
        else:
            self._match_dot.delete("all")
            self._match_dot.create_oval(0, 0, 8, 8,
                                        fill=t.get("warning"), outline="")
            self._match_label.config(text="Low Confidence",
                                     fg=t.get("warning_text"))

        # Confidence
        pct = confidence * 100
        self._conf_value.config(text=f"{pct:.2f}%")

        # Confidence bar color
        if confidence >= 0.7:
            bar_color = t.get("confidence_high")
        elif confidence >= 0.45:
            bar_color = t.get("confidence_med")
        else:
            bar_color = t.get("confidence_low")
        self._conf_bar.config(bg=bar_color)
        self._conf_bar.place(relx=0, rely=0, relwidth=min(confidence, 1.0),
                             relheight=1)

        # Time and mode
        self._time_label.config(text=self._last_time)
        self._mode_label.config(text=mode)

        # Banner
        if event_type == "entry":
            self._banner_frame.config(bg=t.get("success_light"))
            self._banner_label.config(text="Attendance Recorded Successfully",
                                      fg=t.get("success_text"),
                                      bg=t.get("success_light"))
        elif event_type == "exit":
            self._banner_frame.config(bg=t.get("info_light"))
            self._banner_label.config(text="Exit Recorded Successfully",
                                      fg=t.get("info"),
                                      bg=t.get("info_light"))
        else:
            self._banner_frame.config(bg=t.get("warning_light"))
            self._banner_label.config(text="Recognition Event",
                                      fg=t.get("warning_text"),
                                      bg=t.get("warning_light"))

    def reset(self):
        """Reset to waiting state."""
        t = self._theme
        self._name_label.config(text="--")
        self._roll_label.config(text="")
        self._verified_label.config(text="", bg=t.get("surface"))
        self._conf_value.config(text="--")
        self._conf_bar.place(relwidth=0)
        self._time_label.config(text="--")
        self._mode_label.config(text="--")
        self._match_dot.delete("all")
        self._match_label.config(text="Waiting...", fg=t.get("text_muted"))
        self._banner_label.config(text="Waiting for recognition...",
                                  fg=t.get("text_muted"))
