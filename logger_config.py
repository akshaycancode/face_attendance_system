"""
logger_config.py
================
Production logging configuration with rotating file handlers.
Separate log files for runtime, recognition, attendance, and errors.
"""

import os
import logging
from logging.handlers import RotatingFileHandler

from config import LOGS_DIR, LOG_MAX_BYTES, LOG_BACKUP_COUNT

# Ensure log directory
os.makedirs(LOGS_DIR, exist_ok=True)

_FMT = "%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s"
_DATEFMT = "%Y-%m-%d %H:%M:%S"
_CONSOLE_FMT = "%(levelname)s: %(message)s"


def _make_rotating_handler(filename: str, level: int = logging.DEBUG) -> RotatingFileHandler:
    """Create a size-based rotating file handler."""
    path = os.path.join(LOGS_DIR, filename)
    handler = RotatingFileHandler(
        path, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUP_COUNT, encoding="utf-8"
    )
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(_FMT, datefmt=_DATEFMT))
    return handler


def _make_console_handler(level: int = logging.INFO) -> logging.StreamHandler:
    """Create a clean console handler."""
    handler = logging.StreamHandler()
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(_CONSOLE_FMT))
    return handler


def _setup_logger(name: str, log_file: str, console: bool = False) -> logging.Logger:
    """Configure a named logger with file + optional console output."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)
    logger.addHandler(_make_rotating_handler(log_file))
    if console:
        logger.addHandler(_make_console_handler())
    return logger


# ── Public loggers ──────────────────────────────────────────────────────────

def get_runtime_logger() -> logging.Logger:
    """General application runtime events."""
    return _setup_logger("runtime", "runtime.log", console=True)


def get_recognition_logger() -> logging.Logger:
    """Face detection / recognition events."""
    return _setup_logger("recognition", "recognition.log")


def get_attendance_logger() -> logging.Logger:
    """Attendance marking events."""
    return _setup_logger("attendance", "attendance.log", console=True)


def get_error_logger() -> logging.Logger:
    """Errors and exceptions only."""
    return _setup_logger("errors", "errors.log", console=True)


# Convenience: default runtime logger (backward compat)
logger = get_runtime_logger()
