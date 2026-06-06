"""
picamera2_camera.py
===================
Raspberry Pi Camera Module 2 / 3 backend via the ``picamera2`` library.

This module implements :class:`PiCamera2Camera`, a concrete
:class:`~webcam_camera.BaseCamera` subclass that drives the Pi camera
through ``libcamera`` and ``picamera2``.

On non-Pi systems where ``picamera2`` is not installed the module still
imports cleanly — :meth:`PiCamera2Camera.start` will log a warning and
return ``False``.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import time

import cv2
import numpy as np

from config import (
    PICAMERA2_RESOLUTION,
    PICAMERA2_FORMAT,
    CAMERA_RECONNECT_DELAY,
    CAMERA_MAX_RECONNECT,
)
from logger_config import get_runtime_logger
from hardware.webcam_camera import BaseCamera

logger = get_runtime_logger()


class PiCamera2Camera(BaseCamera):
    """Camera backend for the Raspberry Pi Camera Module using ``picamera2``.

    The ``picamera2`` library is imported lazily inside :meth:`start` so
    that this class can be defined — and even instantiated — on machines
    where ``picamera2`` is unavailable.  If the import fails,
    :meth:`start` logs a warning and returns ``False``.

    Parameters:
        resolution (tuple[int, int] | None):
            ``(width, height)`` for the camera preview configuration.
            Defaults to :data:`config.PICAMERA2_RESOLUTION`.
        fmt (str | None):
            Pixel format string (e.g. ``'RGB888'``).
            Defaults to :data:`config.PICAMERA2_FORMAT`.
    """

    def __init__(
        self,
        resolution: tuple[int, int] | None = None,
        fmt: str | None = None,
    ) -> None:
        self._resolution: tuple[int, int] = (
            resolution if resolution is not None else PICAMERA2_RESOLUTION
        )
        self._format: str = fmt if fmt is not None else PICAMERA2_FORMAT
        self._picam = None  # Will hold the Picamera2 instance

        logger.debug(
            "PiCamera2Camera created — resolution=%s  format=%s",
            self._resolution,
            self._format,
        )

    # ── Lifecycle ───────────────────────────────────────────────────────

    def start(self) -> bool:
        """Import ``picamera2``, configure, and start the camera.

        The camera is configured using the ``create_preview_configuration``
        helper with the ``main`` stream set to the requested *size* and
        *format*.

        Returns:
            bool: ``True`` if the camera started successfully.

        Raises:
            No exceptions are propagated — errors are caught, logged,
            and ``False`` is returned.
        """
        # --- Lazy import (safe on non-Pi) ---
        try:
            from picamera2 import Picamera2
        except ImportError:
            logger.warning(
                "picamera2 is not installed — PiCamera2Camera cannot start. "
                "Install with: pip install picamera2"
            )
            return False

        # --- Create and configure ---
        try:
            self._picam = Picamera2()

            config = self._picam.create_preview_configuration(
                main={
                    "size": self._resolution,
                    "format": self._format,
                }
            )
            self._picam.configure(config)
            self._picam.start()

            logger.info(
                "PiCamera2 started — resolution=%s  format=%s",
                self._resolution,
                self._format,
            )
            return True

        except RuntimeError as exc:
            logger.error("PiCamera2 runtime error during start: %s", exc)
            self._cleanup_picam()
            return False
        except Exception as exc:
            logger.exception("Unexpected error starting PiCamera2: %s", exc)
            self._cleanup_picam()
            return False

    def stop(self) -> None:
        """Stop and close the ``Picamera2`` instance, releasing resources."""
        self._cleanup_picam()
        logger.info("PiCamera2 stopped")

    # ── Frame capture ───────────────────────────────────────────────────

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Capture a single frame and convert from RGB to BGR.

        ``picamera2.capture_array()`` returns an RGB numpy array when the
        configured format is ``RGB888``.  OpenCV expects BGR, so the
        conversion is applied automatically.

        Returns:
            tuple[bool, numpy.ndarray | None]:
                ``(True, frame_bgr)`` on success, ``(False, None)``
                otherwise.
        """
        if self._picam is None:
            return False, None

        try:
            frame_rgb = self._picam.capture_array()

            # Convert RGB → BGR for OpenCV compatibility
            frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

            return True, frame_bgr

        except Exception as exc:
            logger.warning("PiCamera2 read failed: %s", exc)
            return False, None

    # ── Recovery ────────────────────────────────────────────────────────

    def reconnect(self) -> bool:
        """Stop the camera, wait, and try to start it again.

        Uses :data:`config.CAMERA_RECONNECT_DELAY` between attempts and
        retries up to :data:`config.CAMERA_MAX_RECONNECT` times.

        Returns:
            bool: ``True`` if the camera was successfully restarted.
        """
        logger.info("Attempting PiCamera2 reconnect …")
        self.stop()

        for attempt in range(1, CAMERA_MAX_RECONNECT + 1):
            time.sleep(CAMERA_RECONNECT_DELAY)
            logger.debug(
                "PiCamera2 reconnect attempt %d/%d",
                attempt,
                CAMERA_MAX_RECONNECT,
            )
            if self.start():
                logger.info(
                    "PiCamera2 reconnected on attempt %d/%d",
                    attempt,
                    CAMERA_MAX_RECONNECT,
                )
                return True

        logger.error(
            "PiCamera2 reconnect failed after %d attempts",
            CAMERA_MAX_RECONNECT,
        )
        return False

    # ── Introspection ───────────────────────────────────────────────────

    def is_available(self) -> bool:
        """Return ``True`` if a ``Picamera2`` instance is active."""
        return self._picam is not None

    def get_backend_name(self) -> str:
        """Return the string ``'picamera2'``."""
        return "picamera2"

    # ── Internal helpers ────────────────────────────────────────────────

    def _cleanup_picam(self) -> None:
        """Safely stop and close the Picamera2 instance."""
        if self._picam is not None:
            try:
                self._picam.stop()
            except Exception:
                pass
            try:
                self._picam.close()
            except Exception:
                pass
            self._picam = None
