"""
core/sync_engine.py
===================
Placeholder sync engine for future cloud synchronization.
Scans the attendance table for pending records and prepares
JSON payloads. No actual HTTP calls — just the interface.
"""

import json
from datetime import datetime
from logger_config import get_runtime_logger
from config import DATETIME_FORMAT

logger = get_runtime_logger()


class SyncEngine:
    """
    Future cloud synchronization engine.

    Currently implements:
    - Scanning for unsynced records
    - Preparing JSON payloads
    - Marking records as synced (locally)

    Does NOT implement actual HTTP transport yet.
    """

    def __init__(self, api_url: str = None):
        self._api_url = api_url  # Future: REST endpoint
        self._enabled = False

    def is_enabled(self) -> bool:
        return self._enabled and self._api_url is not None

    def get_pending_records(self) -> list[dict]:
        """Return attendance records with sync_status='pending'."""
        from database.attendance_repository import get_all
        all_records = get_all()
        pending = [r for r in all_records if r.get("sync_status") == "pending"]
        logger.debug("Found %d pending sync records", len(pending))
        return pending

    def prepare_payload(self, records: list[dict]) -> str:
        """Convert attendance records to JSON payload."""
        payload = {
            "device_id": "local_prototype",
            "sync_time": datetime.now().strftime(DATETIME_FORMAT),
            "records": [],
        }
        for r in records:
            payload["records"].append({
                "student_id": r.get("student_id"),
                "roll_no": r.get("roll_no", ""),
                "name": r.get("name", ""),
                "attendance_date": r.get("attendance_date", ""),
                "in_time": r.get("in_time", ""),
                "out_time": r.get("out_time", ""),
                "status": r.get("status", ""),
            })
        return json.dumps(payload, indent=2)

    def sync(self) -> dict:
        """
        Run a sync cycle (placeholder).

        Returns
        -------
        dict with keys: success, records_synced, message
        """
        if not self.is_enabled():
            return {
                "success": False,
                "records_synced": 0,
                "message": "Sync not enabled — set api_url to activate",
            }

        pending = self.get_pending_records()
        if not pending:
            return {
                "success": True,
                "records_synced": 0,
                "message": "No pending records",
            }

        # TODO: Implement actual HTTP POST to self._api_url
        # payload = self.prepare_payload(pending)
        # response = requests.post(self._api_url, data=payload)

        logger.info("Sync placeholder: %d records would be synced", len(pending))
        return {
            "success": False,
            "records_synced": 0,
            "message": f"Sync not implemented yet ({len(pending)} records pending)",
        }
