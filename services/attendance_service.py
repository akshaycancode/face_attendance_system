"""
services/attendance_service.py
===============================
Business-logic wrapper over the attendance engine.
Provides query functions and mark_auto for kiosk operation.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime
from logger_config import get_attendance_logger
from config import DATE_FORMAT, TIME_FORMAT
from core.attendance_engine import mark_entry, mark_exit, mark_auto, reset_cooldowns

att_logger = get_attendance_logger()


def get_today_stats() -> dict:
    """
    Return today's attendance summary.

    Returns
    -------
    dict with keys: date, total_entries, total_exits, records.
    """
    from database.attendance_repository import get_by_date
    today = datetime.now().strftime(DATE_FORMAT)
    records = get_by_date(today)
    entries = sum(1 for r in records if r.get("in_time"))
    exits = sum(1 for r in records if r.get("out_time"))
    return {
        "date": today,
        "total_entries": entries,
        "total_exits": exits,
        "records": records,
    }


def get_attendance_by_date(date_str: str) -> list[dict]:
    """Return attendance records for a specific date."""
    from database.attendance_repository import get_by_date
    return get_by_date(date_str)


def get_all_attendance() -> list[dict]:
    """Return all attendance records."""
    from database.attendance_repository import get_all
    return get_all()
