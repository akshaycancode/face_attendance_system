"""
services/scheduler_service.py
==============================
Time-based automatic mode switching.
Runs in its own daemon thread, checking the clock against
configured ENTRY / EXIT / IDLE times.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import threading
import time
from datetime import datetime

from logger_config import get_runtime_logger
from config import (
    SCHEDULER_ENABLED, SCHEDULER_ENTRY_TIME, SCHEDULER_EXIT_TIME,
    SCHEDULER_IDLE_TIME, SCHEDULER_CHECK_INTERVAL,
    ENTRY_MODE, EXIT_MODE, IDLE_MODE,
)
from state_manager import StateManager
from core.event_bus import EventBus, Events

logger = get_runtime_logger()


class SchedulerService:
    """
    Background service that automatically switches attendance mode
    based on time of day.

    Configuration (from config.py):
        SCHEDULER_ENTRY_TIME = "08:00"   -> switch to ENTRY
        SCHEDULER_EXIT_TIME  = "15:00"   -> switch to EXIT
        SCHEDULER_IDLE_TIME  = "17:00"   -> switch to IDLE
    """

    def __init__(self):
        self._state = StateManager()
        self._bus = EventBus()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_switch: str = ""   # Track last mode switch to avoid repeats

    def start(self) -> None:
        """Start the scheduler in a background thread."""
        if not SCHEDULER_ENABLED:
            logger.info("Scheduler is disabled in config")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run, name="SchedulerThread", daemon=True
        )
        self._thread.start()
        logger.info("Scheduler started (entry=%s, exit=%s, idle=%s)",
                    SCHEDULER_ENTRY_TIME, SCHEDULER_EXIT_TIME, SCHEDULER_IDLE_TIME)

    def stop(self) -> None:
        """Stop the scheduler."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info("Scheduler stopped")

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _run(self) -> None:
        """Main scheduler loop."""
        while not self._stop_event.is_set():
            try:
                self._check_schedule()
            except Exception:
                logger.exception("Scheduler error")
            self._stop_event.wait(timeout=SCHEDULER_CHECK_INTERVAL)

    def _check_schedule(self) -> None:
        """Compare current time against configured schedule."""
        now = datetime.now()
        current_hm = now.strftime("%H:%M")

        # Parse scheduled times for comparison
        try:
            entry_t = datetime.strptime(SCHEDULER_ENTRY_TIME, "%H:%M").time()
            exit_t = datetime.strptime(SCHEDULER_EXIT_TIME, "%H:%M").time()
            idle_t = datetime.strptime(SCHEDULER_IDLE_TIME, "%H:%M").time()
        except ValueError:
            logger.error("Invalid scheduler time format in config")
            return

        current_time = now.time()
        target_mode = IDLE_MODE

        if entry_t <= current_time < exit_t:
            target_mode = ENTRY_MODE
        elif exit_t <= current_time < idle_t:
            target_mode = EXIT_MODE
        else:
            target_mode = IDLE_MODE

        # Only switch if mode actually changed
        current_mode = self._state.get_mode()
        switch_key = f"{now.strftime('%Y-%m-%d')}_{target_mode}"

        if current_mode != target_mode and self._last_switch != switch_key:
            self._state.set_mode(target_mode)
            self._last_switch = switch_key
            self._bus.publish(Events.MODE_CHANGED, {
                "old": current_mode, "new": target_mode,
                "reason": "scheduler",
            })
            logger.info("Scheduler switched mode: %s -> %s", current_mode, target_mode)
            print(f"  [SCHEDULER] Mode changed to {target_mode} at {current_hm}")

    def get_schedule_info(self) -> dict:
        """Return the current schedule configuration."""
        return {
            "enabled": SCHEDULER_ENABLED,
            "entry_time": SCHEDULER_ENTRY_TIME,
            "exit_time": SCHEDULER_EXIT_TIME,
            "idle_time": SCHEDULER_IDLE_TIME,
            "check_interval": SCHEDULER_CHECK_INTERVAL,
            "running": self.is_running(),
        }
