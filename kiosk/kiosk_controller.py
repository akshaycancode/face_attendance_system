"""
kiosk/kiosk_controller.py
==========================
Coordinates kiosk mode: fullscreen display, auto-start recognition,
auto-recovery, watchdog integration.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import signal
from logger_config import get_runtime_logger
from config import KIOSK_AUTO_START_MODE, KIOSK_FULLSCREEN
from state_manager import StateManager
from services.recognition_service import RecognitionService
from services.scheduler_service import SchedulerService
from kiosk.watchdog import Watchdog

logger = get_runtime_logger()


class KioskController:
    """
    Entry point for 24/7 kiosk operation.

    Launches:
    - Recognition pipeline (threaded)
    - Scheduler service (if enabled)
    - Watchdog thread
    - Fullscreen OpenCV display on main thread

    Usage
    -----
    >>> controller = KioskController()
    >>> controller.run(mode="AUTO", fullscreen=True)
    """

    def __init__(self):
        self._state = StateManager()
        self._rec_service = RecognitionService()
        self._scheduler = SchedulerService()
        self._watchdog = Watchdog()

    def run(self, mode: str = None, fullscreen: bool = None) -> None:
        """
        Start the kiosk and block until shutdown.

        Parameters
        ----------
        mode : str
            Attendance mode. Defaults to KIOSK_AUTO_START_MODE.
        fullscreen : bool
            Fullscreen display. Defaults to KIOSK_FULLSCREEN.
        """
        mode = mode or KIOSK_AUTO_START_MODE
        fullscreen = fullscreen if fullscreen is not None else KIOSK_FULLSCREEN

        self._state.set_kiosk(True, fullscreen)

        # Register signal handlers for clean shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        logger.info("Kiosk starting: mode=%s, fullscreen=%s", mode, fullscreen)
        print(f"\n  [KIOSK] Starting in {mode} mode (fullscreen={fullscreen})")

        # Start recognition pipeline
        success = self._rec_service.start(mode, fullscreen)
        if not success:
            logger.error("Failed to start recognition — kiosk cannot launch")
            print("[ERROR] Could not start recognition. Check camera and model.")
            return

        # Start watchdog
        self._watchdog.set_runtime(self._rec_service.runtime)
        self._watchdog.start()

        # Start scheduler (if enabled)
        self._scheduler.start()

        # Run display loop on main thread (blocking)
        try:
            self._rec_service.run_display(fullscreen)
        except Exception:
            logger.exception("Kiosk display loop crashed")
        finally:
            self._shutdown()

    def _shutdown(self) -> None:
        """Clean shutdown of all services."""
        logger.info("Kiosk shutting down ...")
        self._scheduler.stop()
        self._watchdog.stop()
        self._rec_service.stop()
        self._state.set_kiosk(False, False)
        logger.info("Kiosk shutdown complete")

    def _signal_handler(self, signum, frame) -> None:
        """Handle SIGINT/SIGTERM for graceful shutdown."""
        logger.info("Signal %d received — initiating shutdown", signum)
        print("\n  [KIOSK] Shutdown signal received ...")
        self._shutdown()
        sys.exit(0)
