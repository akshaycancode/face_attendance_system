"""
ui/pages/dashboard_page.py
============================
Main dashboard page matching the EduVision reference.

Layout:
- Row 1: Camera STATUS card (no live feed) + Attendance feed + 4 Stat cards (2x2 grid)
- Row 2: Attendance trend chart + AI Recognition panel

Camera feed is NOT shown here by design — it only activates when the user
explicitly starts recognition via the recognition mode buttons.
The camera status card shows whether recognition is currently running
and provides Start/Stop controls.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from datetime import datetime

from ui.theme import ThemeManager, Fonts, Spacing
from ui.widgets.stat_card import StatCard
from ui.widgets.attendance_feed import AttendanceFeed
from ui.widgets.recognition_widget import RecognitionWidget
from ui.widgets.analytics_chart import LineChart

from state_manager import StateManager
from core.event_bus import EventBus, Events
from config import ENTRY_MODE, EXIT_MODE, AUTO_MODE, IDLE_MODE


class CameraStatusCard(tk.Frame):
    """
    Static camera status card for the dashboard.
    Shows recognition state, current mode, session stats,
    and Start/Stop controls — NO live video feed.
    """

    def __init__(self, parent, on_start=None, on_stop=None, **kwargs):
        self._theme = ThemeManager()
        t = self._theme
        super().__init__(parent, bg=t.get("surface"), **kwargs)

        self._on_start = on_start
        self._on_stop = on_stop
        self._is_running = False

        self._build()

    def _build(self):
        t = self._theme
        pad = Spacing.CARD_PAD

        # ── Header ────────────────────────────────────────────────────────
        header = tk.Frame(self, bg=t.get("surface"))
        header.pack(fill="x", padx=pad, pady=(pad, Spacing.SM))

        tk.Label(header, text="Camera Status",
                 font=Fonts.TITLE_SM, fg=t.get("text"),
                 bg=t.get("surface")).pack(side="left")

        # Status badge (top right)
        self._badge_frame = tk.Frame(header, bg=t.get("surface"))
        self._badge_frame.pack(side="right")
        self._status_dot = tk.Canvas(self._badge_frame, width=10, height=10,
                                     highlightthickness=0,
                                     bg=t.get("surface"))
        self._status_dot.pack(side="left", padx=(0, 5))
        self._badge_label = tk.Label(self._badge_frame, text="System Offline",
                                     font=Fonts.BADGE,
                                     fg=t.get("danger_text"),
                                     bg=t.get("surface"))
        self._badge_label.pack(side="left")

        # Separator
        tk.Frame(self, bg=t.get("border"), height=1).pack(fill="x", padx=pad)

        # ── Big status icon ───────────────────────────────────────────────
        icon_frame = tk.Frame(self, bg=t.get("surface"))
        icon_frame.pack(expand=True, fill="both", padx=pad, pady=(Spacing.LG, 0))

        self._icon_canvas = tk.Canvas(icon_frame, width=80, height=80,
                                      highlightthickness=0,
                                      bg=t.get("surface"))
        self._icon_canvas.pack(pady=(Spacing.LG, Spacing.SM))

        self._status_title = tk.Label(icon_frame,
                                      text="Recognition Stopped",
                                      font=Fonts.TITLE_MD,
                                      fg=t.get("text"),
                                      bg=t.get("surface"))
        self._status_title.pack()

        self._status_sub = tk.Label(icon_frame,
                                    text="Press Start to begin attendance",
                                    font=Fonts.BODY_SM,
                                    fg=t.get("text_muted"),
                                    bg=t.get("surface"))
        self._status_sub.pack(pady=(4, 0))

        # ── Session stats row ─────────────────────────────────────────────
        stats_row = tk.Frame(self, bg=t.get("bg"))
        stats_row.pack(fill="x", padx=pad, pady=(Spacing.LG, 0))

        for label, attr in [("Mode", "_mode_val"),
                             ("Entries", "_entries_val"),
                             ("Exits", "_exits_val"),
                             ("FPS", "_fps_val")]:
            col = tk.Frame(stats_row, bg=t.get("bg"))
            col.pack(side="left", expand=True)
            tk.Label(col, text=label, font=Fonts.BODY_XS,
                     fg=t.get("text_muted"), bg=t.get("bg")).pack()
            val = tk.Label(col, text="--", font=Fonts.TITLE_SM,
                           fg=t.get("text"), bg=t.get("bg"))
            val.pack()
            setattr(self, attr, val)

        # ── Mode selector row ─────────────────────────────────────────────
        mode_row = tk.Frame(self, bg=t.get("surface"))
        mode_row.pack(fill="x", padx=pad, pady=(Spacing.LG, Spacing.XS))

        tk.Label(mode_row, text="Attendance Mode:",
                 font=Fonts.BODY_SM, fg=t.get("text_muted"),
                 bg=t.get("surface")).pack(side="left", padx=(0, 8))

        self._mode_var = tk.StringVar(value=AUTO_MODE)
        mode_combo = ttk.Combobox(mode_row, textvariable=self._mode_var,
                                   values=[ENTRY_MODE, EXIT_MODE,
                                           AUTO_MODE, IDLE_MODE],
                                   state="readonly", width=10,
                                   font=Fonts.BODY_SM)
        mode_combo.pack(side="left")

        # ── Start / Stop buttons row ──────────────────────────────────────
        btn_row = tk.Frame(self, bg=t.get("surface"))
        btn_row.pack(fill="x", padx=pad, pady=(Spacing.XS, pad))
        btn_row.columnconfigure(0, weight=1)
        btn_row.columnconfigure(1, weight=1)

        self._start_btn = tk.Button(
            btn_row, text="  \u25B6  Start Recognition  ",
            font=Fonts.BUTTON,
            bg=t.get("success"), fg=t.get("text_white"),
            activebackground=t.get("success_text"),
            activeforeground=t.get("text_white"),
            relief="flat", bd=0, cursor="hand2",
            padx=6, pady=8,
            command=self._handle_start)
        self._start_btn.grid(row=0, column=0, sticky="ew", padx=(0, Spacing.XS))

        self._stop_btn = tk.Button(
            btn_row, text="  \u25A0  Stop  ",
            font=Fonts.BUTTON,
            bg=t.get("danger"), fg=t.get("text_white"),
            activebackground=t.get("danger_text"),
            activeforeground=t.get("text_white"),
            relief="flat", bd=0, cursor="hand2",
            padx=6, pady=8,
            command=self._handle_stop)
        self._stop_btn.grid(row=0, column=1, sticky="ew", padx=(Spacing.XS, 0))

        # Initial draw
        self._draw_icon(running=False)

    def _draw_icon(self, running: bool):
        """Draw the large status circle icon."""
        c = self._icon_canvas
        c.delete("all")
        t = self._theme

        # Outer ring
        ring_color = t.get("success_light") if running else t.get("danger_light")
        icon_color = t.get("success") if running else t.get("danger")

        c.create_oval(5, 5, 75, 75, fill=ring_color, outline=icon_color, width=3)

        # Inner symbol: camera icon or stop square
        if running:
            # Camera lens circles
            c.create_oval(25, 25, 55, 55, fill=icon_color, outline="")
            c.create_oval(33, 33, 47, 47, fill=ring_color, outline="")
            # Camera body rectangle hint
            c.create_rectangle(18, 30, 62, 50, fill="", outline="")
        else:
            # Pause / off symbol
            c.create_rectangle(28, 28, 37, 52, fill=icon_color, outline="")
            c.create_rectangle(43, 28, 52, 52, fill=icon_color, outline="")

    def _handle_start(self):
        mode = self._mode_var.get()
        if self._on_start:
            self._on_start(mode)

    def _handle_stop(self):
        if self._on_stop:
            self._on_stop()

    def set_running(self, running: bool, mode: str = "--"):
        """Update the card to reflect recognition running/stopped state."""
        t = self._theme
        self._is_running = running
        self._draw_icon(running)

        if running:
            # Online badge
            self._status_dot.delete("all")
            self._status_dot.create_oval(0, 0, 10, 10,
                                         fill=t.get("success"), outline="")
            self._badge_label.config(text="System Online",
                                     fg=t.get("success_text"))
            self._status_title.config(text="Recognition Active")
            self._status_sub.config(
                text="Camera is scanning for faces",
                fg=t.get("success_text"))
            self._mode_val.config(text=mode)
        else:
            # Offline badge
            self._status_dot.delete("all")
            self._status_dot.create_oval(0, 0, 10, 10,
                                         fill=t.get("danger"), outline="")
            self._badge_label.config(text="System Offline",
                                     fg=t.get("danger_text"))
            self._status_title.config(text="Recognition Stopped")
            self._status_sub.config(
                text="Press Start to begin attendance",
                fg=t.get("text_muted"))
            self._mode_val.config(text="--")
            self._entries_val.config(text="--")
            self._exits_val.config(text="--")
            self._fps_val.config(text="--")

    def update_stats(self, entries: int, exits: int, fps: float, mode: str):
        """Refresh the session stat mini-cards."""
        if self._is_running:
            self._entries_val.config(text=str(entries))
            self._exits_val.config(text=str(exits))
            self._fps_val.config(text=f"{fps:.1f}")
            self._mode_val.config(text=mode)


class DashboardPage(ttk.Frame):
    """
    Main dashboard with camera STATUS card (no live feed),
    attendance feed, stat cards, trend chart, and AI recognition panel.

    Camera activates only when user explicitly presses Start on this page
    or when recognition is started from another part of the app.
    """

    def __init__(self, parent, on_start_recognition=None,
                 on_stop_recognition=None, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="TFrame", **kwargs)

        self._state = StateManager()
        self._bus = EventBus()
        self._total_students = 0
        self._on_start_recognition = on_start_recognition
        self._on_stop_recognition = on_stop_recognition

        self._build()
        self._subscribe_events()
        self._start_polling()

    def _build(self):
        t = self._theme

        self._main = tk.Frame(self, bg=t.get("bg"))
        self._main.pack(fill="both", expand=True, padx=Spacing.LG,
                        pady=Spacing.LG)

        # ════════════════════════════════════════════════════════════════
        # ROW 1: Camera STATUS + Attendance feed + Stats
        # ════════════════════════════════════════════════════════════════
        row1 = tk.Frame(self._main, bg=t.get("bg"))
        row1.pack(fill="both", expand=True, pady=(0, Spacing.LG))
        row1.columnconfigure(0, weight=3)
        row1.columnconfigure(1, weight=3)
        row1.columnconfigure(2, weight=2)
        row1.rowconfigure(0, weight=1)

        # ── Camera STATUS card (no live feed) ────────────────────────────
        cam_outer = tk.Frame(row1, bg=t.get("surface"),
                             highlightbackground=t.get("border"),
                             highlightthickness=1)
        cam_outer.grid(row=0, column=0, sticky="nsew",
                       padx=(0, Spacing.SM), pady=0)

        self._cam_status = CameraStatusCard(
            cam_outer,
            on_start=self._handle_start,
            on_stop=self._handle_stop
        )
        self._cam_status.pack(fill="both", expand=True)

        # ── Attendance feed ───────────────────────────────────────────────
        feed_frame = tk.Frame(row1, bg=t.get("surface"),
                              highlightbackground=t.get("border"),
                              highlightthickness=1)
        feed_frame.grid(row=0, column=1, sticky="nsew",
                        padx=Spacing.SM, pady=0)
        self._feed = AttendanceFeed(feed_frame)
        self._feed.pack(fill="both", expand=True)

        # ── Stat cards (2×2) ─────────────────────────────────────────────
        stats_frame = tk.Frame(row1, bg=t.get("bg"))
        stats_frame.grid(row=0, column=2, sticky="nsew",
                         padx=(Spacing.SM, 0), pady=0)
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)
        stats_frame.rowconfigure(0, weight=1)
        stats_frame.rowconfigure(1, weight=1)

        self._stat_present = StatCard(stats_frame, title="Present Today",
                                       value="0", subtitle="vs Yesterday",
                                       icon_text="\u2714", color_key="green",
                                       trend_up=True)
        self._stat_present.grid(row=0, column=0, sticky="nsew",
                                 padx=(0, 4), pady=(0, 4))

        self._stat_total = StatCard(stats_frame, title="Total Students",
                                     value="0", subtitle="Active Enrollments",
                                     icon_text="\u263A", color_key="blue")
        self._stat_total.grid(row=0, column=1, sticky="nsew",
                               padx=(4, 0), pady=(0, 4))

        self._stat_accuracy = StatCard(stats_frame, title="Recognition Accuracy",
                                        value="--", subtitle="vs Yesterday",
                                        icon_text="\u2261", color_key="purple",
                                        trend_up=True)
        self._stat_accuracy.grid(row=1, column=0, sticky="nsew",
                                  padx=(0, 4), pady=(4, 0))

        self._stat_late = StatCard(stats_frame, title="Unknown / Late",
                                    value="0", subtitle="vs Yesterday",
                                    icon_text="\u23F0", color_key="orange",
                                    trend_up=False)
        self._stat_late.grid(row=1, column=1, sticky="nsew",
                              padx=(4, 0), pady=(4, 0))

        # ════════════════════════════════════════════════════════════════
        # ROW 2: Trend chart + Recognition panel
        # ════════════════════════════════════════════════════════════════
        row2 = tk.Frame(self._main, bg=t.get("bg"))
        row2.pack(fill="both", expand=True)
        row2.columnconfigure(0, weight=3)
        row2.columnconfigure(1, weight=2)
        row2.rowconfigure(0, weight=1)

        chart_frame = tk.Frame(row2, bg=t.get("surface"),
                               highlightbackground=t.get("border"),
                               highlightthickness=1)
        chart_frame.grid(row=0, column=0, sticky="nsew",
                         padx=(0, Spacing.SM))
        self._trend_chart = LineChart(chart_frame, title="Attendance Trend",
                                      labels=["Sun", "Mon", "Tue", "Wed",
                                              "Thu", "Fri", "Sat"],
                                      values=[0, 0, 0, 0, 0, 0, 0])
        self._trend_chart.pack(fill="both", expand=True)

        recog_frame = tk.Frame(row2, bg=t.get("surface"),
                               highlightbackground=t.get("border"),
                               highlightthickness=1)
        recog_frame.grid(row=0, column=1, sticky="nsew",
                         padx=(Spacing.SM, 0))
        self._recognition = RecognitionWidget(recog_frame)
        self._recognition.pack(fill="both", expand=True)

    # ── Button handlers ──────────────────────────────────────────────────

    def _handle_start(self, mode: str):
        """User pressed Start on the camera status card."""
        if self._on_start_recognition:
            self._on_start_recognition(mode)

    def _handle_stop(self):
        """User pressed Stop on the camera status card."""
        if self._on_stop_recognition:
            self._on_stop_recognition()

    # ── Event bus ────────────────────────────────────────────────────────

    def _subscribe_events(self):
        self._bus.subscribe(Events.ENTRY_MARKED, self._on_entry)
        self._bus.subscribe(Events.EXIT_MARKED, self._on_exit)
        self._bus.subscribe(Events.UNKNOWN_FACE, self._on_unknown)
        self._bus.subscribe(Events.STUDENT_RECOGNIZED, self._on_recognized)
        self._bus.subscribe(Events.RECOGNITION_STARTED, self._on_recog_started)
        self._bus.subscribe(Events.RECOGNITION_STOPPED, self._on_recog_stopped)

    def _on_entry(self, event):
        data = event.data
        self.after(0, lambda: self._feed.add_event(
            data.get("name", "Unknown"),
            data.get("roll_no", ""),
            "entry", data.get("confidence", 0.0)))
        self.after(0, self._refresh_stats)

    def _on_exit(self, event):
        data = event.data
        self.after(0, lambda: self._feed.add_event(
            data.get("name", "Unknown"),
            data.get("roll_no", ""),
            "exit", data.get("confidence", 0.0)))
        self.after(0, self._refresh_stats)

    def _on_unknown(self, event):
        self.after(0, self._refresh_stats)

    def _on_recognized(self, event):
        data = event.data
        self.after(0, lambda: self._recognition.update_recognition(
            data.get("name", "Unknown"),
            data.get("roll_no", ""),
            data.get("confidence", 0.0),
            data.get("event_type", "entry"),
            self._state.get_mode()))

    def _on_recog_started(self, event):
        mode = self._state.get_mode()
        self.after(0, lambda: self._cam_status.set_running(True, mode))

    def _on_recog_stopped(self, event):
        self.after(0, lambda: self._cam_status.set_running(False))

    # ── Polling ──────────────────────────────────────────────────────────

    def _start_polling(self):
        self._refresh_stats()
        self.after(2000, self._start_polling)

    def _refresh_stats(self):
        snap = self._state.snapshot()

        self._stat_present.update_value(str(snap.entries_today))

        try:
            from database.student_repository import get_all_students
            students = get_all_students(active_only=True)
            self._total_students = len(students)
        except Exception:
            pass
        self._stat_total.update_value(f"{self._total_students:,}",
                                       "Active Enrollments")

        if snap.faces_detected_total > 0:
            total_recognized = snap.entries_today + snap.exits_today
            acc = (total_recognized / max(snap.faces_detected_total, 1)) * 100
            self._stat_accuracy.update_value(f"{acc:.2f}%")
        else:
            self._stat_accuracy.update_value("--")

        self._stat_late.update_value(str(snap.unknowns_today))

        # Update the status card mini-stats if running
        self._cam_status.update_stats(
            snap.entries_today,
            snap.exits_today,
            snap.fps,
            snap.current_mode
        )

    # ── Public API ───────────────────────────────────────────────────────

    def notify_recognition_started(self, mode: str):
        """Called by AppWindow when recognition starts externally."""
        self._cam_status.set_running(True, mode)

    def notify_recognition_stopped(self):
        """Called by AppWindow when recognition stops externally."""
        self._cam_status.set_running(False)

    def cleanup(self):
        """Unsubscribe from all events."""
        try:
            self._bus.unsubscribe(Events.ENTRY_MARKED, self._on_entry)
            self._bus.unsubscribe(Events.EXIT_MARKED, self._on_exit)
            self._bus.unsubscribe(Events.UNKNOWN_FACE, self._on_unknown)
            self._bus.unsubscribe(Events.STUDENT_RECOGNIZED, self._on_recognized)
            self._bus.unsubscribe(Events.RECOGNITION_STARTED,
                                   self._on_recog_started)
            self._bus.unsubscribe(Events.RECOGNITION_STOPPED,
                                   self._on_recog_stopped)
        except Exception:
            pass
