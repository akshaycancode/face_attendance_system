"""
camera_factory.py
=================
Factory for creating the appropriate camera backend.

Provides :func:`create_camera`, which inspects the ``CAMERA_BACKEND``
configuration value (or an explicit *backend* argument) and returns an
un-started :class:`~webcam_camera.BaseCamera` instance.  The caller is
responsible for invoking :meth:`~webcam_camera.BaseCamera.start` before
reading frames.

Supported backend values:

* ``'auto'``      — auto-detect: PiCamera2 on Raspberry Pi, else webcam.
* ``'webcam'``    — force OpenCV USB webcam.
* ``'picamera2'`` — force Raspberry Pi PiCamera2.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import CAMERA_BACKEND
from logger_config import get_runtime_logger

from hardware.hardware_detector import is_raspberry_pi, is_picamera2_available
from hardware.webcam_camera import BaseCamera, WebcamCamera
from hardware.picamera2_camera import PiCamera2Camera

logger = get_runtime_logger()


def create_camera(backend: str | None = None) -> BaseCamera:
    """Instantiate and return the appropriate camera backend.

    Parameters:
        backend (str | None):
            One of ``'auto'``, ``'webcam'``, or ``'picamera2'``.
            When ``None``, the value of :data:`config.CAMERA_BACKEND` is
            used.

    Returns:
        BaseCamera: An **un-started** camera instance.  Call
        :meth:`~webcam_camera.BaseCamera.start` before reading frames.

    Raises:
        ValueError: If *backend* is not a recognised value.
    """
    if backend is None:
        backend = CAMERA_BACKEND
    backend = backend.strip().lower()

    logger.info("Camera factory — requested backend: '%s'", backend)

    if backend == "auto":
        return _auto_select()
    elif backend == "webcam":
        logger.info("Camera factory → WebcamCamera (forced)")
        return WebcamCamera()
    elif backend == "picamera2":
        logger.info("Camera factory → PiCamera2Camera (forced)")
        return PiCamera2Camera()
    else:
        raise ValueError(
            f"Unknown camera backend '{backend}'. "
            f"Expected 'auto', 'webcam', or 'picamera2'."
        )


# ---------------------------------------------------------------------------
# Auto-detection helper
# ---------------------------------------------------------------------------

def _auto_select() -> BaseCamera:
    """Choose the best available backend automatically.

    Decision logic:
    1. If the host is a Raspberry Pi **and** ``picamera2`` is importable,
       use :class:`PiCamera2Camera`.
    2. Otherwise fall back to :class:`WebcamCamera`.

    Returns:
        BaseCamera: An un-started camera instance.
    """
    pi = is_raspberry_pi()
    picam2 = is_picamera2_available()

    logger.info(
        "Auto-detect — is_pi=%s  has_picamera2=%s", pi, picam2
    )

    if pi and picam2:
        logger.info("Camera factory → PiCamera2Camera (auto-detected Pi)")
        return PiCamera2Camera()

    logger.info("Camera factory → WebcamCamera (auto fallback)")
    return WebcamCamera()
