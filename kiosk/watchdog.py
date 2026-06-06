"""
kiosk/watchdog.py
==================
Background thread that monitors system health.
Detects dead threads, camera disconnects, and memory issues.
Auto-restarts failed services.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import threading
import time
from logger_config import get_runtime_logger, get_error_logger
from config import (
    WATCHDOG_ENABLED, WATCHDOG_CHECK_INTERVAL,
    WATCHDOG_MAX_RESTARTS, WATCHDOG_MEMORY_LIMIT_MB,
)
from state_manager import StateManager
from core.event_bus import EventBus, Events

logger = get_runtime_logger()
err_logger = get_error_logger()


class Watchdog:
    """
    Monitors the runtime health and auto-recovers from failures.

    Checks:
    - Camera thread alive
    - Recognition thread alive
    - Attendance thread alive
    - Memory usage within limits
    """

    def __init__(self, runtime_manager=None):
        self._runtime = runtime_manager
        self._state = StateManager()
        self._bus = EventBus()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._restart_count = 0

    def set_runtime(self, runtime_manager) -> None:
        """Set the runtime manager to monitor."""
        self._runtime = runtime_manager

    def start(self) -> None:
        """Start the watchdog in a background thread."""
        if not WATCHDOG_ENABLED:
            logger.info("Watchdog disabled in config")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run, name="WatchdogThread", daemon=True
        )
        self._thread.start()
        logger.info("Watchdog started (interval=%ds)", WATCHDOG_CHECK_INTERVAL)

    def stop(self) -> None:
        """Stop the watchdog."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info("Watchdog stopped")

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _run(self) -> None:
        """Main watchdog loop."""
        while not self._stop_event.is_set():
            try:
                self._check_health()
            except Exception:
                err_logger.exception("Watchdog check failed")
            self._stop_event.wait(timeout=WATCHDOG_CHECK_INTERVAL)

    def _check_health(self) -> None:
        """Run all health checks."""
        if self._runtime is None:
            return

        if not self._runtime.is_running():
            return

        issues = []

        # Check camera thread
        if not self._runtime.is_camera_alive():
            issues.append("Camera thread dead")

        # Check recognition thread
        if not self._runtime.is_recognition_alive():
            issues.append("Recognition thread dead")

        # Check attendance thread
        if not self._runtime.is_attendance_alive():
            issues.append("Attendance thread dead")

        # Check memory usage
        mem_mb = self._get_memory_mb()
        if mem_mb > WATCHDOG_MEMORY_LIMIT_MB:
            issues.append(f"Memory {mem_mb:.0f}MB > {WATCHDOG_MEMORY_LIMIT_MB}MB")

        if issues:
            msg = "; ".join(issues)
            logger.warning("Watchdog detected issues: %s", msg)
            err_logger.error("Watchdog: %s", msg)
            self._state.set_error(msg)

            if self._restart_count < WATCHDOG_MAX_RESTARTS:
                self._restart_count += 1
                self._state.record_watchdog_restart()
                self._bus.publish(Events.WATCHDOG_RESTART, {
                    "issues": issues,
                    "restart_count": self._restart_count,
                })
                logger.warning("Watchdog restart %d/%d",
                               self._restart_count, WATCHDOG_MAX_RESTARTS)
                self._attempt_recovery()
            else:
                err_logger.critical("Watchdog max restarts (%d) reached",
                                    WATCHDOG_MAX_RESTARTS)
                self._bus.publish(Events.SYSTEM_ERROR, {
                    "message": "Watchdog max restarts exceeded",
                    "restart_count": self._restart_count,
                })

    def _attempt_recovery(self) -> None:
        """Try to recover the runtime by restarting it."""
        if self._runtime is None:
            return

        try:
            mode = self._state.get_mode()
            logger.info("Watchdog attempting recovery (mode=%s)", mode)

            # Stop current runtime
            self._runtime.stop()
            time.sleep(2)

            # Restart
            success = self._runtime.start(mode)
            if success:
                logger.info("Watchdog recovery successful")
            else:
                err_logger.error("Watchdog recovery failed")
        except Exception:
            err_logger.exception("Watchdog recovery crashed")

    def _get_memory_mb(self) -> float:
        """Get current process RSS in MB."""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            return process.memory_info().rss / (1024 * 1024)
        except ImportError:
            # psutil not available — skip memory check
            return 0.0
        except Exception:
            return 0.0
