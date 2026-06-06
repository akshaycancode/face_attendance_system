"""
kiosk/fullscreen_manager.py
============================
OpenCV fullscreen window management.
Handles window creation, fullscreen toggle, and resolution detection.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import cv2
from logger_config import get_runtime_logger
from config import KIOSK_WINDOW_NAME

logger = get_runtime_logger()


def create_fullscreen_window(name: str = None) -> str:
    """
    Create a named OpenCV window in fullscreen mode.

    Parameters
    ----------
    name : str
        Window name. Defaults to KIOSK_WINDOW_NAME.

    Returns
    -------
    str
        The window name (for passing to imshow).
    """
    window = name or KIOSK_WINDOW_NAME
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(window, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    logger.info("Fullscreen window created: %s", window)
    return window


def create_windowed(name: str = None) -> str:
    """Create a regular (non-fullscreen) OpenCV window."""
    window = name or KIOSK_WINDOW_NAME
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
    logger.info("Windowed display created: %s", window)
    return window


def destroy_window(name: str = None) -> None:
    """Destroy a specific or all OpenCV windows."""
    if name:
        cv2.destroyWindow(name)
    else:
        cv2.destroyAllWindows()


def toggle_fullscreen(name: str = None) -> bool:
    """
    Toggle fullscreen on/off for a window.

    Returns
    -------
    bool
        True if now fullscreen, False if windowed.
    """
    window = name or KIOSK_WINDOW_NAME
    current = cv2.getWindowProperty(window, cv2.WND_PROP_FULLSCREEN)
    if current == cv2.WINDOW_FULLSCREEN:
        cv2.setWindowProperty(window, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
        return False
    else:
        cv2.setWindowProperty(window, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        return True


def get_screen_resolution() -> tuple[int, int]:
    """
    Attempt to detect screen resolution.
    Falls back to (800, 480) for typical 4-inch Pi LCD.
    """
    try:
        # Try creating a temp fullscreen window to measure
        temp = "__res_detect__"
        cv2.namedWindow(temp, cv2.WINDOW_NORMAL)
        cv2.setWindowProperty(temp, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        # OpenCV doesn't expose screen res directly, use a reasonable default
        cv2.destroyWindow(temp)
    except Exception:
        pass

    # Default for 4-inch RPi IPS LCD
    return (800, 480)
