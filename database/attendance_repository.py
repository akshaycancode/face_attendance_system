"""
attendance_repository.py
========================
Data-access layer for the ``attendance`` and ``attendance_events`` tables.

All functions follow the open/close-per-call pattern for thread safety and
use parameterized SQL exclusively.
"""

import os
import sys
import sqlite3
from datetime import datetime

# ---------------------------------------------------------------------------
# Resolve imports from project root
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import DATETIME_FORMAT
from logger_config import get_attendance_logger

from database.db_manager import get_connection

logger = get_attendance_logger()


# ---------------------------------------------------------------------------
# Attendance records
# ---------------------------------------------------------------------------

def create_entry(student_id: int, attendance_date: str, in_time: str) -> int:
    """Create a new attendance record for a student on a given date.

    Args:
        student_id:      FK referencing ``students.id``.
        attendance_date: Date string (e.g. ``'2026-05-25'``).
        in_time:         Timestamp of entry.

    Returns:
        int: Primary key of the new ``attendance`` row.

    Raises:
        sqlite3.IntegrityError: If a record already exists for this
            student + date combination (UNIQUE constraint).
    """
    now = datetime.now().strftime(DATETIME_FORMAT)
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO attendance "
            "(student_id, attendance_date, in_time, status, sync_status, created_at, updated_at) "
            "VALUES (?, ?, ?, 'present', 'pending', ?, ?)",
            (student_id, attendance_date, in_time, now, now),
        )
        conn.commit()
        record_id = cursor.lastrowid
        logger.info(
            "Attendance entry created id=%d student_id=%d date=%s in_time=%s",
            record_id, student_id, attendance_date, in_time,
        )
        return record_id
    except sqlite3.IntegrityError:
        logger.warning(
            "Duplicate attendance entry rejected: student_id=%d date=%s",
            student_id, attendance_date,
        )
        raise
    finally:
        conn.close()


def update_exit(student_id: int, attendance_date: str, out_time: str) -> bool:
    """Set the exit time on an existing attendance record.

    Args:
        student_id:      FK referencing ``students.id``.
        attendance_date: Date of the attendance record.
        out_time:        Timestamp of exit.

    Returns:
        bool: ``True`` if a row was updated, ``False`` if no matching record
              was found.
    """
    now = datetime.now().strftime(DATETIME_FORMAT)
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE attendance SET out_time = ?, updated_at = ? "
            "WHERE student_id = ? AND attendance_date = ?",
            (out_time, now, student_id, attendance_date),
        )
        conn.commit()
        updated = cursor.rowcount > 0
        if updated:
            logger.info(
                "Attendance exit updated student_id=%d date=%s out_time=%s",
                student_id, attendance_date, out_time,
            )
        else:
            logger.warning(
                "No attendance record found to update exit: student_id=%d date=%s",
                student_id, attendance_date,
            )
        return updated
    finally:
        conn.close()


def get_for_student_date(student_id: int, attendance_date: str) -> dict | None:
    """Fetch the attendance record for a specific student and date.

    Args:
        student_id:      FK referencing ``students.id``.
        attendance_date: Target date string.

    Returns:
        dict or None: The attendance row, or ``None`` if not found.
    """
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM attendance WHERE student_id = ? AND attendance_date = ?",
            (student_id, attendance_date),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_by_date(attendance_date: str) -> list[dict]:
    """Return all attendance records for a given date, joined with student info.

    Args:
        attendance_date: Target date string.

    Returns:
        list[dict]: Each dict contains attendance fields plus ``roll_no``
                    and ``name`` from the ``students`` table.
    """
    sql = (
        "SELECT a.*, s.roll_no, s.name "
        "FROM attendance a "
        "JOIN students s ON a.student_id = s.id "
        "WHERE a.attendance_date = ? "
        "ORDER BY a.in_time"
    )
    conn = get_connection()
    try:
        rows = conn.execute(sql, (attendance_date,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_all() -> list[dict]:
    """Return every attendance record, joined with student info.

    Results are ordered by ``attendance_date DESC`` (most recent first).

    Returns:
        list[dict]: All attendance rows with ``roll_no`` and ``name``.
    """
    sql = (
        "SELECT a.*, s.roll_no, s.name "
        "FROM attendance a "
        "JOIN students s ON a.student_id = s.id "
        "ORDER BY a.attendance_date DESC, a.in_time DESC"
    )
    conn = get_connection()
    try:
        rows = conn.execute(sql).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Attendance events (granular audit log)
# ---------------------------------------------------------------------------

def log_event(
    student_id: int,
    event_type: str,
    confidence: float | None = None,
    message: str | None = None,
) -> None:
    """Write a row to the ``attendance_events`` audit table.

    Args:
        student_id:  FK referencing ``students.id`` (may be ``None`` for
                     system-level events).
        event_type:  Short label, e.g. ``'ENTRY'``, ``'EXIT'``,
                     ``'RECOGNITION'``.
        confidence:  Optional recognition confidence score.
        message:     Optional free-text note.
    """
    now = datetime.now().strftime(DATETIME_FORMAT)
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO attendance_events "
            "(student_id, event_type, event_time, confidence, message, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (student_id, event_type, now, confidence, message, now),
        )
        conn.commit()
        logger.debug(
            "Logged event type=%s student_id=%s confidence=%s",
            event_type, student_id, confidence,
        )
    finally:
        conn.close()
