"""
webcam_camera.py
================
Abstract camera interface and OpenCV USB webcam implementation.

This module defines :class:`BaseCamera`, the abstract base class that
every camera backend must implement, and :class:`WebcamCamera`, the
default backend using :pymod:`cv2.VideoCapture` for USB / built-in
webcams.

``BaseCamera`` is intentionally placed in this file so that other
backends (e.g. :mod:`picamera2_camera`) can import it without
introducing circular dependencies.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import time
from abc import ABC, abstractmethod

import cv2
import numpy as np

from config import (
    CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT,
    CAMERA_RECONNECT_DELAY,
    CAMERA_MAX_RECONNECT,
)
from logger_config import get_runtime_logger

logger = get_runtime_logger()


# ---------------------------------------------------------------------------
# Abstract Base Camera
# ---------------------------------------------------------------------------

class BaseCamera(ABC):
    """Abstract interface that every camera backend must implement.

    All methods mirror a simple lifecycle:
    ``start`` → ``read`` (loop) → ``stop``, with ``reconnect`` for
    error-recovery and ``is_available`` / ``get_backend_name`` for
    introspection.
    """

    @abstractmethod
    def start(self) -> bool:
        """Initialise the camera hardware and begin capturing.

        Returns:
            bool: ``True`` if the camera was opened successfully.
        """
        ...

    @abstractmethod
    def stop(self) -> None:
        """Release the camera hardware and free resources."""
        ...

    @abstractmethod
    def read(self) -> tuple[bool, np.ndarray | None]:
        """Capture a single frame.

        Returns:
            tuple[bool, numpy.ndarray | None]:
                A ``(success, frame)`` pair.  ``frame`` is a BGR
                ``numpy.ndarray`` when *success* is ``True``, otherwise
                ``None``.
        """
        ...

    @abstractmethod
    def reconnect(self) -> bool:
        """Attempt to recover the camera connection.

        Returns:
            bool: ``True`` if the camera is available after reconnection.
        """
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check whether the camera is currently open and usable.

        Returns:
            bool: ``True`` if the camera is ready to deliver frames.
        """
        ...

    @abstractmethod
    def get_backend_name(self) -> str:
        """Return a human-readable identifier for this backend.

        Returns:
            str: Backend name, e.g. ``'webcam'`` or ``'picamera2'``.
        """
        ...


# ---------------------------------------------------------------------------
# OpenCV Webcam Implementation
# ---------------------------------------------------------------------------

class WebcamCamera(BaseCamera):
    """OpenCV ``VideoCapture`` backend for USB and built-in webcams.

    Parameters:
        index (int | None):
            Device index passed to ``cv2.VideoCapture``.
            Defaults to :data:`config.CAMERA_INDEX`.
        width (int | None):
            Desired frame width.  Defaults to :data:`config.FRAME_WIDTH`.
        height (int | None):
            Desired frame height.  Defaults to :data:`config.FRAME_HEIGHT`.
    """

    def __init__(
        self,
        index: int | None = None,
        width: int | None = None,
        height: int | None = None,
    ) -> None:
        self._index: int = index if index is not None else CAMERA_INDEX
        self._width: int = width if width is not None else FRAME_WIDTH
        self._height: int = height if height is not None else FRAME_HEIGHT
        self._cap: cv2.VideoCapture | None = None

        logger.debug(
            "WebcamCamera created — index=%d  resolution=%dx%d",
            self._index,
            self._width,
            self._height,
        )

    # ── Lifecycle ───────────────────────────────────────────────────────

    def start(self) -> bool:
        """Open the webcam via ``cv2.VideoCapture`` and apply resolution.

        Returns:
            bool: ``True`` if the device was opened successfully.
        """
        try:
            self._cap = cv2.VideoCapture(self._index)
            if not self._cap.isOpened():
                logger.error(
                    "Failed to open webcam at index %d", self._index
                )
                self._cap = None
                return False

            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)

            actual_w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            logger.info(
                "Webcam started — index=%d  requested=%dx%d  actual=%dx%d",
                self._index,
                self._width,
                self._height,
                actual_w,
                actual_h,
            )
            return True

        except Exception as exc:
            logger.exception("Webcam start failed: %s", exc)
            self._cap = None
            return False

    def stop(self) -> None:
        """Release the ``VideoCapture`` object and free the device."""
        if self._cap is not None:
            try:
                self._cap.release()
                logger.info("Webcam stopped — index=%d", self._index)
            except Exception as exc:
                logger.warning("Error releasing webcam: %s", exc)
            finally:
                self._cap = None

    # ── Frame capture ───────────────────────────────────────────────────

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Grab and decode a single BGR frame from the webcam.

        Returns:
            tuple[bool, numpy.ndarray | None]:
                ``(True, frame_bgr)`` on success, ``(False, None)``
                otherwise.
        """
        if self._cap is None or not self._cap.isOpened():
            return False, None

        ret, frame = self._cap.read()
        if not ret:
            logger.warning("Webcam read failed (index=%d)", self._index)
            return False, None

        return True, frame

    # ── Recovery ────────────────────────────────────────────────────────

    def reconnect(self) -> bool:
        """Stop, wait briefly, then re-open the webcam.

        Uses :data:`config.CAMERA_RECONNECT_DELAY` between attempts and
        retries up to :data:`config.CAMERA_MAX_RECONNECT` times.

        Returns:
            bool: ``True`` if the camera was successfully reopened.
        """
        logger.info("Attempting webcam reconnect (index=%d) …", self._index)
        self.stop()

        for attempt in range(1, CAMERA_MAX_RECONNECT + 1):
            time.sleep(CAMERA_RECONNECT_DELAY)
            logger.debug("Reconnect attempt %d/%d", attempt, CAMERA_MAX_RECONNECT)
            if self.start():
                logger.info(
                    "Webcam reconnected on attempt %d/%d",
                    attempt,
                    CAMERA_MAX_RECONNECT,
                )
                return True

        logger.error(
            "Webcam reconnect failed after %d attempts", CAMERA_MAX_RECONNECT
        )
        return False

    # ── Introspection ───────────────────────────────────────────────────

    def is_available(self) -> bool:
        """Return ``True`` if the underlying ``VideoCapture`` is open."""
        return self._cap is not None and self._cap.isOpened()

    def get_backend_name(self) -> str:
        """Return the string ``'webcam'``."""
        return "webcam"
