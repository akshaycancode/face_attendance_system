"""
ui/app_window.py
=================
Main Tk application window.

Creates the root Tk instance, applies theme/styles, initializes backend
services, creates the router and layout, and starts the main loop.

Supports:
- Dashboard mode (sidebar + navbar + pages)
- Kiosk mode (fullscreen camera recognition)
- Toggle between modes
- F11 fullscreen toggle
- Clean shutdown
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import tkinter as tk
from tkinter import ttk, messagebox
import threading

from ui.theme import ThemeManager, Fonts
from ui.styles import configure_styles, refresh_styles
from ui.layouts.dashboard_layout import DashboardLayout
from ui.layouts.kiosk_layout import KioskLayout
from ui.ui_router import UIRouter

from config import (
    KIOSK_WINDOW_NAME, KIOSK_FULLSCREEN, AUTO_MODE,
    ENTRY_MODE, EXIT_MODE, IDLE_MODE,
)
from state_manager import StateManager
from core.event_bus import EventBus, Events
from logger_config import logger


class AppWindow:
    """
    Main application window.

    Parameters
    ----------
    kiosk_mode : bool     Start in kiosk mode (fullscreen camera)
    fullscreen : bool     Start fullscreen
    start_mode : str      Initial recognition mode
    """

    def __init__(self, kiosk_mode: bool = False, fullscreen: bool = False,
                 start_mode: str = AUTO_MODE):
        self._kiosk_mode = kiosk_mode
        self._fullscreen = fullscreen or kiosk_mode
        self._start_mode = start_mode

        self._state = StateManager()
        self._bus = EventBus()
        self._runtime = None
        self._recognition_svc = None

        # Create root window
        self._root = tk.Tk()
        self._root.title(KIOSK_WINDOW_NAME)
        self._root.geometry("1280x800")
        self._root.minsize(900, 600)

        # Apply theme and styles
        self._theme = ThemeManager()
        configure_styles(self._root)
        self._root.configure(bg=self._theme.get("bg"))

        # Fullscreen
        if self._fullscreen:
            self._root.attributes("-fullscreen", True)

        # Key bindings
        self._root.bind("<F11>", self._toggle_fullscreen)
        self._root.bind("<Escape>", self._on_escape)
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Build UI
        if self._kiosk_mode:
            self._build_kiosk()
        else:
            self._build_dashboard()

    def _build_dashboard(self):
        """Build the standard dashboard layout with sidebar + pages."""
        self._layout = DashboardLayout(
            self._root,
            on_navigate=self._on_navigate,
            on_mode_change=self._on_mode_change
        )
        self._layout.pack(fill="both", expand=True)

        # Router
        self._router = UIRouter(self._layout.content)
        self._register_pages()
        self._router.navigate_to("dashboard")

    def _build_kiosk(self):
        """Build the kiosk fullscreen layout."""
        self._kiosk_layout = KioskLayout(self._root)
        self._kiosk_layout.pack(fill="both", expand=True)

        from ui.pages.kiosk_page import KioskPage
        frame_source = self._get_frame_source()
        self._kiosk_page = KioskPage(
            self._kiosk_layout.content,
            frame_source=frame_source,
            on_admin_unlock=self._switch_to_dashboard
        )
        self._kiosk_page.pack(fill="both", expand=True)

    def _register_pages(self):
        """Register all page factories with the router."""
        frame_source = self._get_frame_source()

        # Dashboard
        self._router.register("dashboard", lambda parent:
            self._create_dashboard_page(parent, frame_source))

        # Kiosk
        self._router.register("kiosk", lambda parent:
            self._create_kiosk_page(parent, frame_source))

        # Students
        self._router.register("students", lambda parent:
            self._safe_import_page("ui.pages.students_page", "StudentsPage",
                                    parent))

        # Attendance
        self._router.register("attendance", lambda parent:
            self._safe_import_page("ui.pages.attendance_page",
                                    "AttendancePage", parent))

        # Analytics
        self._router.register("analytics", lambda parent:
            self._safe_import_page("ui.pages.analytics_page",
                                    "AnalyticsPage", parent))

        # Reports
        self._router.register("reports", lambda parent:
            self._safe_import_page("ui.pages.reports_page",
                                    "ReportsPage", parent))

        # Enrollment
        self._router.register("enrollment", lambda parent:
            self._safe_import_page("ui.pages.enrollment_page",
                                    "EnrollmentPage", parent))

        # Settings
        self._router.register("settings", lambda parent:
            self._safe_import_page("ui.pages.settings_page",
                                    "SettingsPage", parent))

    def _create_dashboard_page(self, parent, frame_source):
        from ui.pages.dashboard_page import DashboardPage
        page = DashboardPage(
            parent,
            on_start_recognition=self._on_dashboard_start,
            on_stop_recognition=self._on_dashboard_stop,
        )
        # If recognition was already running before navigating here, reflect it
        if self._recognition_svc and self._recognition_svc.is_running():
            page.notify_recognition_started(self._state.get_mode())
        return page

    def _create_kiosk_page(self, parent, frame_source):
        from ui.pages.kiosk_page import KioskPage
        page = KioskPage(parent, frame_source=frame_source,
                         on_admin_unlock=self._switch_to_dashboard)
        if self._recognition_svc and self._recognition_svc.is_running():
            page.start()
        return page

    def _safe_import_page(self, module_name, class_name, parent):
        """Safely import and create a page, returning placeholder on failure."""
        try:
            import importlib
            mod = importlib.import_module(module_name)
            cls = getattr(mod, class_name)
            return cls(parent)
        except Exception as exc:
            logger.warning("Failed to load page %s: %s", class_name, exc)
            frame = ttk.Frame(parent, style="TFrame")
            t = self._theme
            inner = tk.Frame(frame, bg=t.get("bg"))
            inner.pack(expand=True)
            tk.Label(inner, text=f"Page: {class_name}",
                     font=Fonts.TITLE_LG, fg=t.get("text"),
                     bg=t.get("bg")).pack(pady=(0, 8))
            tk.Label(inner, text=f"Error loading: {exc}",
                     font=Fonts.BODY, fg=t.get("danger"),
                     bg=t.get("bg")).pack()
            return frame

    def _get_frame_source(self):
        """Get the frame source callable from RuntimeManager."""
        def get_frame():
            if self._runtime:
                return self._runtime.get_latest_frame()
            return None
        return get_frame

    # ── Navigation ───────────────────────────────────────────────────────

    def _on_navigate(self, page_name: str):
        """Handle sidebar navigation."""
        self._router.navigate_to(page_name)
        # Camera is demand-driven: no auto start/stop on navigation

    def _on_mode_change(self, mode: str):
        """Handle mode change from navbar."""
        if self._recognition_svc:
            self._recognition_svc.set_mode(mode)
        self._state.set_mode(mode)
        logger.info("UI mode changed to: %s", mode)

    # ── Mode switching ───────────────────────────────────────────────────

    def _switch_to_dashboard(self):
        """Switch from kiosk to dashboard mode."""
        if self._kiosk_mode:
            # Tear down kiosk layout
            if hasattr(self, "_kiosk_page"):
                self._kiosk_page.cleanup()
                self._kiosk_page.stop()
            if hasattr(self, "_kiosk_layout"):
                self._kiosk_layout.destroy()
            self._kiosk_mode = False

            # Build dashboard
            self._build_dashboard()

            # Restore non-fullscreen
            self._root.attributes("-fullscreen", False)
            self._fullscreen = False

    def _switch_to_kiosk(self):
        """Switch from dashboard to kiosk mode."""
        if not self._kiosk_mode:
            # Tear down dashboard
            dashboard = self._router.get_page("dashboard")
            if dashboard and hasattr(dashboard, "cleanup"):
                dashboard.cleanup()
            if hasattr(self, "_layout"):
                self._layout.destroy()
            self._kiosk_mode = True

            # Build kiosk
            self._build_kiosk()
            self._root.attributes("-fullscreen", True)
            self._fullscreen = True

            if self._recognition_svc and self._recognition_svc.is_running():
                self._kiosk_page.start()

    # ── Recognition control ──────────────────────────────────────────────

    def start_recognition(self, mode: str = None):
        """Start backend recognition service."""
        if mode is None:
            mode = self._start_mode

        try:
            from services.recognition_service import RecognitionService
            self._recognition_svc = RecognitionService()
            self._runtime = self._recognition_svc.runtime

            success = self._recognition_svc.start(mode)
            if success:
                logger.info("Recognition started in %s mode", mode)

                # Kiosk: start the fullscreen display loop
                if self._kiosk_mode and hasattr(self, "_kiosk_page"):
                    self._kiosk_page.start()
                else:
                    # Dashboard: notify the status card (no camera widget)
                    dashboard = self._router.get_page("dashboard")
                    if dashboard and hasattr(dashboard, "notify_recognition_started"):
                        dashboard.notify_recognition_started(mode)
            else:
                logger.warning("Recognition failed to start")

        except Exception as exc:
            logger.exception("Failed to start recognition: %s", exc)

    def stop_recognition(self):
        """Stop backend recognition service."""
        if self._recognition_svc:
            self._recognition_svc.stop()
            self._recognition_svc = None
            self._runtime = None
            # Notify dashboard status card
            if not self._kiosk_mode:
                dashboard = self._router.get_page("dashboard")
                if dashboard and hasattr(dashboard, "notify_recognition_stopped"):
                    dashboard.notify_recognition_stopped()

    def _on_dashboard_start(self, mode: str):
        """Called when user presses Start on the dashboard status card."""
        self.start_recognition(mode)

    def _on_dashboard_stop(self):
        """Called when user presses Stop on the dashboard status card."""
        self.stop_recognition()

    # ── Window controls ──────────────────────────────────────────────────

    def _toggle_fullscreen(self, event=None):
        self._fullscreen = not self._fullscreen
        self._root.attributes("-fullscreen", self._fullscreen)

    def _on_escape(self, event=None):
        if self._fullscreen:
            self._fullscreen = False
            self._root.attributes("-fullscreen", False)

    def _on_close(self):
        """Clean shutdown."""
        if messagebox.askyesno("Exit", "Shut down the attendance system?"):
            logger.info("Application shutting down...")
            self.stop_recognition()

            # Cleanup pages
            if not self._kiosk_mode:
                dashboard = self._router.get_page("dashboard")
                if dashboard and hasattr(dashboard, "cleanup"):
                    dashboard.cleanup()
            else:
                if hasattr(self, "_kiosk_page"):
                    self._kiosk_page.cleanup()

            self._root.destroy()

    # ── Main loop ────────────────────────────────────────────────────────

    def run(self):
        """Start the Tkinter main loop."""
        logger.info("Starting GUI application (kiosk=%s, fullscreen=%s)",
                     self._kiosk_mode, self._fullscreen)

        # Kiosk mode auto-starts recognition immediately.
        # Dashboard mode: user explicitly presses Start — no auto-start.
        if self._kiosk_mode:
            self._root.after(500, lambda: self.start_recognition(self._start_mode))

        self._root.mainloop()
