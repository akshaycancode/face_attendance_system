"""
core/event_bus.py
=================
Lightweight thread-safe publish-subscribe event system.
Decouples recognition/attendance engines from any UI layer.
Future Tkinter GUI will subscribe to these events.
"""

import threading
from dataclasses import dataclass, field
from typing import Any, Callable
from logger_config import get_runtime_logger

logger = get_runtime_logger()


# ── Event types ─────────────────────────────────────────────────────────────

class Events:
    """String constants for all supported event types."""
    STUDENT_RECOGNIZED = "STUDENT_RECOGNIZED"
    UNKNOWN_FACE = "UNKNOWN_FACE"
    ENTRY_MARKED = "ENTRY_MARKED"
    EXIT_MARKED = "EXIT_MARKED"
    DUPLICATE_IGNORED = "DUPLICATE_IGNORED"
    NO_ENTRY_FOUND = "NO_ENTRY_FOUND"
    ALREADY_EXITED = "ALREADY_EXITED"
    CAMERA_DISCONNECTED = "CAMERA_DISCONNECTED"
    CAMERA_RECONNECTED = "CAMERA_RECONNECTED"
    SYSTEM_ERROR = "SYSTEM_ERROR"
    MODE_CHANGED = "MODE_CHANGED"
    ENROLLMENT_STARTED = "ENROLLMENT_STARTED"
    ENROLLMENT_COMPLETED = "ENROLLMENT_COMPLETED"
    RECOGNITION_STARTED = "RECOGNITION_STARTED"
    RECOGNITION_STOPPED = "RECOGNITION_STOPPED"
    WATCHDOG_RESTART = "WATCHDOG_RESTART"
    FRAME_PROCESSED = "FRAME_PROCESSED"


@dataclass
class Event:
    """Payload for a published event."""
    event_type: str
    data: dict = field(default_factory=dict)
    timestamp: float = 0.0

    def __post_init__(self):
        if self.timestamp == 0.0:
            import time
            self.timestamp = time.time()


# ── EventBus ────────────────────────────────────────────────────────────────

class EventBus:
    """
    Thread-safe publish-subscribe event bus.

    Usage
    -----
    >>> bus = EventBus()
    >>> bus.subscribe(Events.ENTRY_MARKED, my_handler)
    >>> bus.publish(Events.ENTRY_MARKED, {"student_id": 1, "name": "Akshay"})

    Subscribers are called synchronously on the publisher's thread.
    If a subscriber raises, it is logged and skipped — other subscribers
    still execute.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._subscribers: dict[str, list[Callable]] = {}
                cls._instance._sub_lock = threading.RLock()
            return cls._instance

    def subscribe(self, event_type: str, callback: Callable[[Event], Any]) -> None:
        """Register a callback for an event type."""
        with self._sub_lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(callback)
            logger.debug("Subscriber added for %s (total: %d)",
                         event_type, len(self._subscribers[event_type]))

    def unsubscribe(self, event_type: str, callback: Callable) -> None:
        """Remove a specific callback for an event type."""
        with self._sub_lock:
            if event_type in self._subscribers:
                try:
                    self._subscribers[event_type].remove(callback)
                except ValueError:
                    pass

    def unsubscribe_all(self, event_type: str = None) -> None:
        """Remove all subscribers for an event type, or all events if None."""
        with self._sub_lock:
            if event_type:
                self._subscribers.pop(event_type, None)
            else:
                self._subscribers.clear()

    def publish(self, event_type: str, data: dict = None) -> None:
        """
        Publish an event to all subscribers.
        Subscribers are called inline (synchronously).
        """
        event = Event(event_type=event_type, data=data or {})
        with self._sub_lock:
            callbacks = list(self._subscribers.get(event_type, []))

        for cb in callbacks:
            try:
                cb(event)
            except Exception:
                logger.exception("Subscriber error for event %s", event_type)

    def has_subscribers(self, event_type: str) -> bool:
        """Return True if any callbacks are registered for this event."""
        with self._sub_lock:
            return bool(self._subscribers.get(event_type))
