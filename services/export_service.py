"""
services/export_service.py
===========================
CSV export for attendance and student data.
Uses Python built-in csv module.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import csv
from logger_config import get_runtime_logger
from config import EXPORTS_DIR

logger = get_runtime_logger()


def _calculate_duration(in_time: str, out_time: str) -> str:
    """Calculate duration between HH:MM:SS strings."""
    if not in_time or not out_time:
        return "--"
    try:
        from datetime import datetime, timedelta
        t_in = datetime.strptime(in_time, "%H:%M:%S")
        t_out = datetime.strptime(out_time, "%H:%M:%S")
        delta = t_out - t_in
        if delta.total_seconds() < 0:
            delta += timedelta(days=1)
        total = int(delta.total_seconds())
        h, rem = divmod(total, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}"
    except ValueError:
        return "--"


def export_attendance_by_date(attendance_date: str) -> str | None:
    """
    Export attendance for a date to CSV.

    Returns
    -------
    str or None
        Path to the CSV file, or None if no records.
    """
    from database.attendance_repository import get_by_date
    records = get_by_date(attendance_date)
    if not records:
        print(f"\n[INFO] No attendance records for {attendance_date}.")
        return None

    os.makedirs(EXPORTS_DIR, exist_ok=True)
    filepath = os.path.join(EXPORTS_DIR, f"attendance_{attendance_date}.csv")

    headers = ["attendance_date", "roll_no", "name", "class_name", "section",
               "in_time", "out_time", "total_duration", "status", "sync_status"]

    try:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for r in records:
                in_t = r.get("in_time", "")
                out_t = r.get("out_time", "")
                dur = _calculate_duration(in_t, out_t)
                writer.writerow([
                    r.get("attendance_date", ""), r.get("roll_no", ""),
                    r.get("name", ""), r.get("class_name", ""),
                    r.get("section", ""), in_t or "", out_t or "", dur,
                    r.get("status", ""), r.get("sync_status", ""),
                ])
        print(f"\n[OK] Exported to: {filepath} ({len(records)} records)")
        logger.info("CSV exported: %s", filepath)
        return filepath
    except Exception as exc:
        logger.exception("CSV export failed")
        print(f"\n[ERROR] Export failed: {exc}")
        return None


def export_students() -> str | None:
    """Export all students to CSV."""
    from database.student_repository import get_all_students
    students = get_all_students(active_only=False)
    if not students:
        print("\n[INFO] No students.")
        return None

    os.makedirs(EXPORTS_DIR, exist_ok=True)
    filepath = os.path.join(EXPORTS_DIR, "students.csv")
    headers = ["id", "roll_no", "name", "class_name", "section", "status", "created_at"]

    try:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for s in students:
                writer.writerow([s.get(k, "") for k in headers])
        print(f"\n[OK] Students exported to: {filepath}")
        logger.info("Students CSV: %s", filepath)
        return filepath
    except Exception as exc:
        logger.exception("Student export failed")
        print(f"\n[ERROR] Export failed: {exc}")
        return None
