"""
core/attendance_engine.py
=========================
Attendance business logic: ENTRY / EXIT / AUTO routing, cooldown
management, and event publishing.

This engine processes RecognitionResult objects from the recognition
engine and decides whether to mark attendance. It writes to the DB
and publishes events to the event bus.
"""

import time
from datetime import datetime

from logger_config import get_attendance_logger
from config import (
    DUPLICATE_COOLDOWN_SECONDS, AUTO_EXIT_COOLDOWN_SECONDS,
    DATE_FORMAT, TIME_FORMAT, ENTRY_MODE, EXIT_MODE, AUTO_MODE,
)
from core.event_bus import EventBus, Events
from core.recognition_engine import RecognitionResult
from state_manager import StateManager

att_logger = get_attendance_logger()

# In-memory cooldown tracker: {student_id: last_marked_epoch}
_last_marked: dict[int, float] = {}


def can_mark_again(student_id: int, cooldown: float = None) -> bool:
    """Return True if cooldown has elapsed for this student."""
    cd = cooldown if cooldown is not None else DUPLICATE_COOLDOWN_SECONDS
    last = _last_marked.get(student_id)
    if last is None:
        return True
    return (time.time() - last) >= cd


def _touch_cooldown(student_id: int) -> None:
    _last_marked[student_id] = time.time()


def reset_cooldowns() -> None:
    """Clear all cooldown entries."""
    _last_marked.clear()


def process_recognition(result: RecognitionResult, mode: str) -> str:
    """
    Process a single recognition result in the given mode.

    Parameters
    ----------
    result : RecognitionResult
        Must have is_known=True and a valid student_id.
    mode : str
        ENTRY_MODE, EXIT_MODE, or AUTO_MODE.

    Returns
    -------
    str
        Status message.
    """
    if not result.is_known or result.student_id is None:
        return ""

    if mode == ENTRY_MODE:
        return mark_entry(result.student_id, result.confidence, result.name)
    elif mode == EXIT_MODE:
        return mark_exit(result.student_id, result.confidence, result.name)
    elif mode == AUTO_MODE:
        return mark_auto(result.student_id, result.confidence, result.name)
    return ""


def mark_entry(student_id: int, confidence: float, name: str = "") -> str:
    """Mark ENTRY attendance for a student today."""
    from database.attendance_repository import (
        create_entry, get_for_student_date, log_event,
    )
    bus = EventBus()
    state = StateManager()
    today = datetime.now().strftime(DATE_FORMAT)
    now_time = datetime.now().strftime(TIME_FORMAT)

    if not can_mark_again(student_id):
        log_event(student_id, "DUPLICATE_IGNORED", confidence, "Cooldown active")
        return f"[COOLDOWN] {name}"

    existing = get_for_student_date(student_id, today)

    if existing and existing.get("in_time"):
        log_event(student_id, "DUPLICATE_IGNORED", confidence,
                  "Entry already marked today")
        _touch_cooldown(student_id)
        msg = f"[ALREADY] Entry already marked for {name}"
        att_logger.info(msg)
        bus.publish(Events.DUPLICATE_IGNORED, {
            "student_id": student_id, "name": name, "type": "entry"
        })
        return msg

    try:
        create_entry(student_id, today, now_time)
        log_event(student_id, "ENTRY_MARKED", confidence, f"IN at {now_time}")
        _touch_cooldown(student_id)
        state.increment_entries()
        msg = f"[ENTRY] {name} — IN at {now_time} (conf: {confidence:.2f})"
        att_logger.info(msg)
        print(msg)
        bus.publish(Events.ENTRY_MARKED, {
            "student_id": student_id, "name": name,
            "time": now_time, "confidence": confidence,
        })
        return msg
    except Exception as exc:
        att_logger.exception("Failed to mark entry for %s", name)
        log_event(student_id, "DUPLICATE_IGNORED", confidence, str(exc))
        _touch_cooldown(student_id)
        return f"[WARN] Entry failed for {name}: {exc}"


def mark_exit(student_id: int, confidence: float, name: str = "") -> str:
    """Mark EXIT attendance for a student today."""
    from database.attendance_repository import (
        update_exit, get_for_student_date, log_event,
    )
    bus = EventBus()
    state = StateManager()
    today = datetime.now().strftime(DATE_FORMAT)
    now_time = datetime.now().strftime(TIME_FORMAT)

    if not can_mark_again(student_id):
        log_event(student_id, "DUPLICATE_IGNORED", confidence, "Cooldown (exit)")
        return f"[COOLDOWN] {name}"

    existing = get_for_student_date(student_id, today)

    if not existing or not existing.get("in_time"):
        log_event(student_id, "NO_ENTRY_FOUND", confidence,
                  "Exit attempted without entry")
        _touch_cooldown(student_id)
        msg = f"[NO ENTRY] No entry record for {name} today"
        att_logger.info(msg)
        bus.publish(Events.NO_ENTRY_FOUND, {
            "student_id": student_id, "name": name,
        })
        return msg

    if existing.get("out_time"):
        log_event(student_id, "ALREADY_EXITED", confidence, "Exit already recorded")
        _touch_cooldown(student_id)
        msg = f"[ALREADY] Exit already marked for {name}"
        att_logger.info(msg)
        bus.publish(Events.ALREADY_EXITED, {
            "student_id": student_id, "name": name,
        })
        return msg

    try:
        update_exit(student_id, today, now_time)
        log_event(student_id, "EXIT_MARKED", confidence, f"OUT at {now_time}")
        _touch_cooldown(student_id)
        state.increment_exits()
        msg = f"[EXIT] {name} — OUT at {now_time} (conf: {confidence:.2f})"
        att_logger.info(msg)
        print(msg)
        bus.publish(Events.EXIT_MARKED, {
            "student_id": student_id, "name": name,
            "time": now_time, "confidence": confidence,
        })
        return msg
    except Exception as exc:
        att_logger.exception("Failed to mark exit for %s", name)
        _touch_cooldown(student_id)
        return f"[WARN] Exit failed for {name}: {exc}"


def mark_auto(student_id: int, confidence: float, name: str = "") -> str:
    """
    AUTO mode: If no entry today → mark entry.
    If entry exists but no exit → mark exit (with larger cooldown).
    """
    from database.attendance_repository import get_for_student_date

    today = datetime.now().strftime(DATE_FORMAT)
    existing = get_for_student_date(student_id, today)

    if not existing or not existing.get("in_time"):
        return mark_entry(student_id, confidence, name)

    if not existing.get("out_time"):
        # Use larger cooldown for auto-exit to prevent accidental exit
        if not can_mark_again(student_id, cooldown=AUTO_EXIT_COOLDOWN_SECONDS):
            return f"[COOLDOWN] {name} — auto-exit cooldown"
        return mark_exit(student_id, confidence, name)

    # Both entry and exit already exist
    _touch_cooldown(student_id)
    return f"[COMPLETE] {name} — both entry and exit already marked"
