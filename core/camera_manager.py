"""
core/camera_manager.py
======================
Orchestrates camera lifecycle using the hardware abstraction layer.
Handles start, stop, reconnect, health checks, and event publishing.
"""

import time
import threading
from logger_config import get_runtime_logger
from core.event_bus import EventBus, Events
from state_manager import StateManager
from config import CAMERA_RECONNECT_DELAY, CAMERA_MAX_RECONNECT

logger = get_runtime_logger()


class CameraManager:
    """
    High-level camera controller.

    Uses camera_factory to create the correct backend, then manages
    its lifecycle: start, stop, auto-reconnect on failure.
    """

    def __init__(self, camera=None):
        """
        Parameters
        ----------
        camera : BaseCamera, optional
            If None, camera_factory.create_camera() is used.
        """
        self._camera = camera
        self._bus = EventBus()
        self._state = StateManager()
        self._lock = threading.Lock()
        self._reconnect_count = 0

    def start(self) -> bool:
        """Start the camera. Returns True on success."""
        with self._lock:
            if self._camera is None:
                from hardware.camera_factory import create_camera
                self._camera = create_camera()

            success = self._camera.start()
            if success:
                backend = self._camera.get_backend_name()
                self._state.set_camera_connected(True, backend)
                self._reconnect_count = 0
                logger.info("Camera started (backend=%s)", backend)
            else:
                self._state.set_camera_connected(False)
                logger.error("Camera failed to start")
                self._bus.publish(Events.CAMERA_DISCONNECTED)
            return success

    def stop(self) -> None:
        """Stop and release the camera."""
        with self._lock:
            if self._camera is not None:
                self._camera.stop()
                self._state.set_camera_connected(False)
                logger.info("Camera stopped")

    def read(self):
        """
        Read a frame from the camera.

        Returns
        -------
        tuple (bool, ndarray or None)
        """
        if self._camera is None:
            return False, None
        return self._camera.read()

    def reconnect(self) -> bool:
        """
        Attempt to reconnect the camera.
        Publishes CAMERA_DISCONNECTED / CAMERA_RECONNECTED events.
        """
        with self._lock:
            self._reconnect_count += 1
            if self._reconnect_count > CAMERA_MAX_RECONNECT:
                logger.error("Max reconnect attempts (%d) exceeded",
                             CAMERA_MAX_RECONNECT)
                self._bus.publish(Events.SYSTEM_ERROR, {
                    "message": "Camera reconnect limit exceeded"
                })
                return False

            logger.warning("Reconnecting camera (attempt %d/%d) ...",
                           self._reconnect_count, CAMERA_MAX_RECONNECT)
            self._state.set_camera_connected(False)
            self._bus.publish(Events.CAMERA_DISCONNECTED)

            time.sleep(CAMERA_RECONNECT_DELAY)

            if self._camera is not None:
                success = self._camera.reconnect()
            else:
                from hardware.camera_factory import create_camera
                self._camera = create_camera()
                success = self._camera.start()

            if success:
                backend = self._camera.get_backend_name()
                self._state.set_camera_connected(True, backend)
                self._reconnect_count = 0
                logger.info("Camera reconnected (backend=%s)", backend)
                self._bus.publish(Events.CAMERA_RECONNECTED)
            else:
                logger.warning("Reconnect attempt %d failed",
                               self._reconnect_count)

            return success

    def is_available(self) -> bool:
        """Return True if the camera is open and ready."""
        if self._camera is None:
            return False
        return self._camera.is_available()

    def get_backend_name(self) -> str:
        """Return the name of the active camera backend."""
        if self._camera is None:
            return "none"
        return self._camera.get_backend_name()
