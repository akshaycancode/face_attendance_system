"""
state_manager.py
================
Thread-safe centralized application state.
All mutable runtime state is accessed and modified through this singleton.
"""

import threading
import time
from dataclasses import dataclass, field
from config import IDLE_MODE


@dataclass
class AppState:
    """Snapshot of the application's runtime state."""
    # ── Mode ────────────────────────────────────────────────────────────
    current_mode: str = IDLE_MODE
    recognition_active: bool = False

    # ── Camera ──────────────────────────────────────────────────────────
    camera_connected: bool = False
    camera_backend: str = "unknown"

    # ── Performance ─────────────────────────────────────────────────────
    fps: float = 0.0
    frames_processed: int = 0
    faces_detected_total: int = 0

    # ── Last events ─────────────────────────────────────────────────────
    last_recognition_time: float = 0.0
    last_recognized_name: str = ""
    last_recognized_roll: str = ""
    last_confidence: float = 0.0

    # ── Kiosk ───────────────────────────────────────────────────────────
    kiosk_enabled: bool = False
    fullscreen: bool = False

    # ── Daily stats ─────────────────────────────────────────────────────
    entries_today: int = 0
    exits_today: int = 0
    unknowns_today: int = 0

    # ── System health ───────────────────────────────────────────────────
    uptime_start: float = field(default_factory=time.time)
    watchdog_restarts: int = 0
    last_error: str = ""


class StateManager:
    """
    Thread-safe singleton that holds all mutable application state.

    Usage
    -----
    >>> state = StateManager()
    >>> state.set_mode("ENTRY")
    >>> snap = state.snapshot()
    >>> print(snap.current_mode)
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._state = AppState()
                cls._instance._state_lock = threading.RLock()
            return cls._instance

    # ── Mode ────────────────────────────────────────────────────────────

    def set_mode(self, mode: str) -> None:
        with self._state_lock:
            self._state.current_mode = mode

    def get_mode(self) -> str:
        with self._state_lock:
            return self._state.current_mode

    # ── Recognition ─────────────────────────────────────────────────────

    def set_recognition_active(self, active: bool) -> None:
        with self._state_lock:
            self._state.recognition_active = active

    def is_recognition_active(self) -> bool:
        with self._state_lock:
            return self._state.recognition_active

    # ── Camera ──────────────────────────────────────────────────────────

    def set_camera_connected(self, connected: bool, backend: str = "") -> None:
        with self._state_lock:
            self._state.camera_connected = connected
            if backend:
                self._state.camera_backend = backend

    def is_camera_connected(self) -> bool:
        with self._state_lock:
            return self._state.camera_connected

    # ── FPS ─────────────────────────────────────────────────────────────

    def update_fps(self, fps: float) -> None:
        with self._state_lock:
            self._state.fps = fps

    def get_fps(self) -> float:
        with self._state_lock:
            return self._state.fps

    def increment_frames(self) -> None:
        with self._state_lock:
            self._state.frames_processed += 1

    def increment_faces(self, count: int = 1) -> None:
        with self._state_lock:
            self._state.faces_detected_total += count

    # ── Last recognition ────────────────────────────────────────────────

    def set_last_recognition(self, name: str, roll: str, confidence: float) -> None:
        with self._state_lock:
            self._state.last_recognition_time = time.time()
            self._state.last_recognized_name = name
            self._state.last_recognized_roll = roll
            self._state.last_confidence = confidence

    # ── Daily stats ─────────────────────────────────────────────────────

    def increment_entries(self) -> None:
        with self._state_lock:
            self._state.entries_today += 1

    def increment_exits(self) -> None:
        with self._state_lock:
            self._state.exits_today += 1

    def increment_unknowns(self) -> None:
        with self._state_lock:
            self._state.unknowns_today += 1

    def reset_daily_stats(self) -> None:
        with self._state_lock:
            self._state.entries_today = 0
            self._state.exits_today = 0
            self._state.unknowns_today = 0

    # ── Kiosk ───────────────────────────────────────────────────────────

    def set_kiosk(self, enabled: bool, fullscreen: bool = False) -> None:
        with self._state_lock:
            self._state.kiosk_enabled = enabled
            self._state.fullscreen = fullscreen

    # ── Health ──────────────────────────────────────────────────────────

    def record_watchdog_restart(self) -> None:
        with self._state_lock:
            self._state.watchdog_restarts += 1

    def set_error(self, msg: str) -> None:
        with self._state_lock:
            self._state.last_error = msg

    # ── Snapshot ────────────────────────────────────────────────────────

    def snapshot(self) -> AppState:
        """Return a frozen copy of the current state (safe to read outside lock)."""
        import copy
        with self._state_lock:
            return copy.copy(self._state)

    def uptime_seconds(self) -> float:
        with self._state_lock:
            return time.time() - self._state.uptime_start
