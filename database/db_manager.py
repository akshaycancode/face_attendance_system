"""
db_manager.py
=============
Thread-safe SQLite connection manager for the Face Recognition Attendance System.

Every call to ``get_connection()`` opens a **fresh** connection so that
each thread owns its own handle — no sharing, no locking headaches.

``init_db()`` creates every table the system needs using
``CREATE TABLE IF NOT EXISTS``, making it safe to call at startup.
"""

import os
import sys
import sqlite3

# ---------------------------------------------------------------------------
# Resolve imports from project root
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import DATABASE_PATH
from logger_config import get_runtime_logger

logger = get_runtime_logger()

# ---------------------------------------------------------------------------
# Schema DDL — executed once by init_db()
# ---------------------------------------------------------------------------
_SCHEMA_SQL = """\
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_no TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    class_name TEXT,
    section TEXT,
    status TEXT DEFAULT 'active',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS face_embeddings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    embedding BLOB NOT NULL,
    image_path TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(id)
);

CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    attendance_date TEXT NOT NULL,
    in_time TEXT,
    out_time TEXT,
    status TEXT DEFAULT 'present',
    sync_status TEXT DEFAULT 'pending',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(id),
    UNIQUE (student_id, attendance_date)
);

CREATE TABLE IF NOT EXISTS attendance_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    event_type TEXT NOT NULL,
    event_time TEXT NOT NULL,
    confidence REAL,
    message TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS device_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_name TEXT,
    device_location TEXT,
    created_at TEXT NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    """Open and return a **new** SQLite connection.

    Each call creates a fresh connection so that different threads never
    share the same handle.  The connection is configured with:

    * **WAL journal mode** — allows concurrent readers/writers.
    * **Foreign-key enforcement** enabled.
    * **sqlite3.Row** row factory for dict-like column access.

    The ``data/`` directory is created automatically if it does not exist.

    Returns:
        sqlite3.Connection: Ready-to-use database connection.
    """
    # Ensure the parent directory for the database file exists
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.row_factory = sqlite3.Row

    logger.debug("Opened new SQLite connection to %s", DATABASE_PATH)
    return conn


def init_db() -> None:
    """Create all required tables if they do not already exist.

    Uses ``executescript`` so every ``CREATE TABLE IF NOT EXISTS`` statement
    runs in a single call.  Safe to invoke on every application startup.
    """
    conn = get_connection()
    try:
        conn.executescript(_SCHEMA_SQL)
        conn.commit()
        logger.info("Database initialised — all tables verified at %s", DATABASE_PATH)
    except sqlite3.Error as exc:
        logger.error("Failed to initialise database: %s", exc)
        raise
    finally:
        conn.close()
