"""
student_repository.py
=====================
Data-access layer for the ``students`` table.

Every function opens its own connection via ``get_connection()`` and closes
it before returning, keeping the module fully thread-safe with no shared
state.  All queries use parameterized SQL (``?`` placeholders) to prevent
injection.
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
from logger_config import get_runtime_logger

from database.db_manager import get_connection

logger = get_runtime_logger()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def add_student(
    roll_no: str,
    name: str,
    class_name: str | None = None,
    section: str | None = None,
) -> int:
    """Insert a new student and return the generated row id.

    Args:
        roll_no:    Unique roll/registration number.
        name:       Full name of the student.
        class_name: Optional class or grade label.
        section:    Optional section identifier.

    Returns:
        int: The ``id`` (primary key) of the newly inserted student.

    Raises:
        sqlite3.IntegrityError: If ``roll_no`` already exists.
    """
    now = datetime.now().strftime(DATETIME_FORMAT)
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO students (roll_no, name, class_name, section, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'active', ?, ?)",
            (roll_no, name, class_name, section, now, now),
        )
        conn.commit()
        student_id = cursor.lastrowid
        logger.info("Added student id=%d roll_no=%s name=%s", student_id, roll_no, name)
        return student_id
    except sqlite3.IntegrityError:
        logger.warning("Duplicate roll_no rejected: %s", roll_no)
        raise
    finally:
        conn.close()


def get_student_by_roll(roll_no: str) -> dict | None:
    """Fetch a single student by roll number.

    Args:
        roll_no: The unique roll number to look up.

    Returns:
        A ``dict`` of the student row, or ``None`` if not found.
    """
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM students WHERE roll_no = ?", (roll_no,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_student_by_id(student_id: int) -> dict | None:
    """Fetch a single student by primary-key id.

    Args:
        student_id: The integer primary key.

    Returns:
        A ``dict`` of the student row, or ``None`` if not found.
    """
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_all_students(active_only: bool = True) -> list[dict]:
    """Return all students, optionally filtered to active ones.

    Args:
        active_only: When ``True`` (default), only rows with
                     ``status = 'active'`` are returned.

    Returns:
        A list of ``dict`` objects, one per student.
    """
    conn = get_connection()
    try:
        if active_only:
            rows = conn.execute(
                "SELECT * FROM students WHERE status = 'active' ORDER BY name"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM students ORDER BY name"
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def update_student(
    student_id: int,
    name: str | None = None,
    class_name: str | None = None,
    section: str | None = None,
    status: str | None = None,
) -> None:
    """Update one or more fields on an existing student.

    Only the keyword arguments that are not ``None`` will be written.

    Args:
        student_id: Primary key of the student to update.
        name:       New name (optional).
        class_name: New class label (optional).
        section:    New section (optional).
        status:     New status, e.g. ``'active'`` / ``'inactive'`` (optional).

    Raises:
        ValueError: If no fields are supplied for update.
    """
    fields: list[str] = []
    values: list = []

    if name is not None:
        fields.append("name = ?")
        values.append(name)
    if class_name is not None:
        fields.append("class_name = ?")
        values.append(class_name)
    if section is not None:
        fields.append("section = ?")
        values.append(section)
    if status is not None:
        fields.append("status = ?")
        values.append(status)

    if not fields:
        raise ValueError("At least one field must be provided for update.")

    now = datetime.now().strftime(DATETIME_FORMAT)
    fields.append("updated_at = ?")
    values.append(now)
    values.append(student_id)

    sql = f"UPDATE students SET {', '.join(fields)} WHERE id = ?"

    conn = get_connection()
    try:
        conn.execute(sql, values)
        conn.commit()
        logger.info("Updated student id=%d fields=%s", student_id, fields)
    finally:
        conn.close()


def deactivate_student(student_id: int) -> None:
    """Mark a student as inactive (soft-delete).

    Args:
        student_id: Primary key of the student to deactivate.
    """
    update_student(student_id, status="inactive")
    logger.info("Deactivated student id=%d", student_id)
