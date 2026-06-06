"""
hardware_detector.py
====================
Detects the current hardware platform and available peripherals.

Provides utility functions to determine whether the system is a
Raspberry Pi, whether PiCamera2 or RPi.GPIO are importable, and
a convenience function that bundles all detection results into a
single dictionary for downstream consumers.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import platform

from logger_config import get_runtime_logger

logger = get_runtime_logger()


# ---------------------------------------------------------------------------
# Detection helpers
# ---------------------------------------------------------------------------

def is_raspberry_pi() -> bool:
    """Check whether the current system is a Raspberry Pi.

    Detection strategy:
    1. On Windows / macOS, return ``False`` immediately.
    2. On Linux, inspect ``/proc/cpuinfo`` for the ``Hardware`` or ``Model``
       lines that contain ``BCM`` or ``Raspberry Pi``.
    3. Falls back to ``platform.machine()`` for ``aarch64`` / ``armv7l``
       heuristics combined with ``/proc/device-tree/model`` when available.

    Returns:
        bool: ``True`` if the host appears to be a Raspberry Pi.
    """
    current_platform = platform.system().lower()
    if current_platform in ("windows", "darwin"):
        return False

    # --- Primary: /proc/cpuinfo ---
    try:
        with open("/proc/cpuinfo", "r", encoding="utf-8") as fh:
            cpuinfo = fh.read().lower()
        if "bcm" in cpuinfo or "raspberry pi" in cpuinfo:
            return True
    except (FileNotFoundError, PermissionError, OSError):
        pass

    # --- Secondary: device-tree model ---
    try:
        with open("/proc/device-tree/model", "r", encoding="utf-8") as fh:
            model = fh.read().lower()
        if "raspberry pi" in model:
            return True
    except (FileNotFoundError, PermissionError, OSError):
        pass

    return False


def is_picamera2_available() -> bool:
    """Check whether the ``picamera2`` library can be imported.

    Returns:
        bool: ``True`` if ``import picamera2`` succeeds.
    """
    try:
        import picamera2  # noqa: F401
        return True
    except ImportError:
        return False
    except Exception as exc:  # pragma: no cover — unexpected runtime errors
        logger.debug("Unexpected error probing picamera2: %s", exc)
        return False


def is_gpio_available() -> bool:
    """Check whether ``RPi.GPIO`` can be imported.

    Returns:
        bool: ``True`` if ``import RPi.GPIO`` succeeds.
    """
    try:
        import RPi.GPIO  # noqa: F401
        return True
    except ImportError:
        return False
    except Exception as exc:  # pragma: no cover
        logger.debug("Unexpected error probing RPi.GPIO: %s", exc)
        return False


# ---------------------------------------------------------------------------
# Aggregate info
# ---------------------------------------------------------------------------

def get_hardware_info() -> dict:
    """Return a dictionary summarising the detected hardware environment.

    Keys returned:
        * ``is_pi``          – bool, True if running on a Raspberry Pi.
        * ``has_picamera2``  – bool, True if picamera2 is importable.
        * ``has_gpio``       – bool, True if RPi.GPIO is importable.
        * ``platform``       – str, e.g. ``'Linux'``, ``'Windows'``.
        * ``python_version`` – str, e.g. ``'3.11.2'``.

    Returns:
        dict: Hardware capability summary.
    """
    info = {
        "is_pi": is_raspberry_pi(),
        "has_picamera2": is_picamera2_available(),
        "has_gpio": is_gpio_available(),
        "platform": platform.system(),
        "python_version": platform.python_version(),
    }
    logger.info(
        "Hardware info — Pi=%s  PiCamera2=%s  GPIO=%s  OS=%s  Python=%s",
        info["is_pi"],
        info["has_picamera2"],
        info["has_gpio"],
        info["platform"],
        info["python_version"],
    )
    return info
