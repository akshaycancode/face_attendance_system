"""
core/runtime_manager.py
=======================
Thread lifecycle controller for the recognition pipeline.

Manages:
- Camera thread (frame acquisition)
- Recognition thread (inference)
- Attendance thread (DB writes)

Uses bounded thread-safe queues between stages.
Handles graceful shutdown via threading.Event.
"""

import threading
import queue
import time
import signal
import cv2
import numpy as np

from logger_config import get_runtime_logger
from config import (
    FRAME_QUEUE_SIZE, RESULT_QUEUE_SIZE, FRAME_SKIP,
    THREAD_JOIN_TIMEOUT, KIOSK_WINDOW_NAME, KIOSK_SHOW_FPS,
    KIOSK_SHOW_CLOCK,
)
from state_manager import StateManager
from core.event_bus import EventBus, Events
from core.camera_manager import CameraManager
from core.recognition_engine import RecognitionEngine, RecognitionResult
from core.attendance_engine import process_recognition, reset_cooldowns

logger = get_runtime_logger()


class RuntimeManager:
    """
    Controls the threaded recognition pipeline.

    Pipeline:
        Camera Thread → frame_queue → Recognition Thread → result_queue →
        Attendance Thread → event_bus → (UI)
    """

    def __init__(self):
        self._state = StateManager()
        self._bus = EventBus()
        self._camera_mgr = CameraManager()
        self._rec_engine = RecognitionEngine()

        # Queues
        self._frame_queue: queue.Queue = queue.Queue(maxsize=FRAME_QUEUE_SIZE)
        self._result_queue: queue.Queue = queue.Queue(maxsize=RESULT_QUEUE_SIZE)

        # Shutdown signal
        self._stop_event = threading.Event()

        # Threads
        self._camera_thread: threading.Thread | None = None
        self._recognition_thread: threading.Thread | None = None
        self._attendance_thread: threading.Thread | None = None

        # Display state (for main-thread rendering)
        self._latest_display_frame: np.ndarray | None = None
        self._display_lock = threading.Lock()

        # FPS tracking
        self._fps = 0.0
        self._frame_count = 0

    # ── Public API ──────────────────────────────────────────────────────

    def start(self, mode: str, fullscreen: bool = False) -> bool:
        """
        Start the threaded recognition pipeline.

        Parameters
        ----------
        mode : str
            ENTRY, EXIT, AUTO, or IDLE.
        fullscreen : bool
            If True, open the display window in fullscreen.
        """
        from core.face_model import initialize
        try:
            initialize()
        except Exception:
            return False

        # Load embeddings
        count = self._rec_engine.reload_embeddings_from_db()
        if count == 0:
            logger.warning("No embeddings loaded — recognition will match nothing")
            print("[WARN] No embeddings in DB. Enroll students first.")

        # Start camera
        if not self._camera_mgr.start():
            logger.error("Cannot start camera")
            return False

        # Set state
        self._state.set_mode(mode)
        self._state.set_recognition_active(True)
        self._stop_event.clear()
        reset_cooldowns()

        # Start threads
        self._camera_thread = threading.Thread(
            target=self._camera_loop, name="CameraThread", daemon=True
        )
        self._recognition_thread = threading.Thread(
            target=self._recognition_loop, name="RecognitionThread", daemon=True
        )
        self._attendance_thread = threading.Thread(
            target=self._attendance_loop, name="AttendanceThread", daemon=True
        )

        self._camera_thread.start()
        self._recognition_thread.start()
        self._attendance_thread.start()

        self._bus.publish(Events.RECOGNITION_STARTED, {"mode": mode})
        logger.info("Runtime started: mode=%s, fullscreen=%s", mode, fullscreen)
        print(f"\n  Recognition started — mode: {mode}")
        print(f"  Embeddings loaded: {count} ({self._rec_engine.student_count} students)")
        print("  Press 'q' to stop\n")

        return True

    def stop(self) -> None:
        """Signal all threads to stop and wait for them to join."""
        logger.info("Stopping runtime ...")
        self._stop_event.set()
        self._state.set_recognition_active(False)

        for t, name in [
            (self._camera_thread, "Camera"),
            (self._recognition_thread, "Recognition"),
            (self._attendance_thread, "Attendance"),
        ]:
            if t is not None and t.is_alive():
                t.join(timeout=THREAD_JOIN_TIMEOUT)
                if t.is_alive():
                    logger.warning("%s thread did not stop in time", name)

        self._camera_mgr.stop()
        cv2.destroyAllWindows()
        self._bus.publish(Events.RECOGNITION_STOPPED, {})
        logger.info("Runtime stopped")
        print("\n  Recognition stopped.\n")

    def set_mode(self, mode: str) -> None:
        """Change the attendance mode while running."""
        old = self._state.get_mode()
        self._state.set_mode(mode)
        self._bus.publish(Events.MODE_CHANGED, {"old": old, "new": mode})
        logger.info("Mode changed: %s -> %s", old, mode)

    def reload_embeddings(self) -> int:
        """Reload embeddings from DB (e.g. after new enrollment)."""
        return self._rec_engine.reload_embeddings_from_db()

    def get_latest_frame(self) -> np.ndarray | None:
        """Return the latest annotated display frame (thread-safe)."""
        with self._display_lock:
            return self._latest_display_frame

    def is_running(self) -> bool:
        """Return True if the pipeline is active."""
        return not self._stop_event.is_set()

    def is_camera_alive(self) -> bool:
        return self._camera_thread is not None and self._camera_thread.is_alive()

    def is_recognition_alive(self) -> bool:
        return self._recognition_thread is not None and self._recognition_thread.is_alive()

    def is_attendance_alive(self) -> bool:
        return self._attendance_thread is not None and self._attendance_thread.is_alive()

    # ── Display loop (must run on main thread for OpenCV) ───────────────

    def run_display_loop(self, fullscreen: bool = False) -> None:
        """
        Main-thread display loop. Reads latest annotated frames and
        shows them in an OpenCV window. Exits on 'q' key.
        """
        window = KIOSK_WINDOW_NAME
        if fullscreen:
            cv2.namedWindow(window, cv2.WINDOW_NORMAL)
            cv2.setWindowProperty(window, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN)
        else:
            cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)

        fps_start = time.time()
        fps_count = 0

        while not self._stop_event.is_set():
            frame = self.get_latest_frame()
            if frame is not None:
                display = frame.copy()

                # FPS counter
                fps_count += 1
                elapsed = time.time() - fps_start
                if elapsed >= 1.0:
                    self._fps = fps_count / elapsed
                    fps_count = 0
                    fps_start = time.time()
                    self._state.update_fps(self._fps)

                mode = self._state.get_mode()
                h, w = display.shape[:2]

                if KIOSK_SHOW_FPS:
                    cv2.putText(display, f"FPS: {self._fps:.1f} | Mode: {mode}",
                                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                                (0, 255, 255), 2)

                if KIOSK_SHOW_CLOCK:
                    from datetime import datetime
                    clock = datetime.now().strftime("%H:%M:%S")
                    cv2.putText(display, clock, (w - 160, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                                (255, 255, 255), 2)

                # Daily stats bar
                snap = self._state.snapshot()
                stats = f"Entries: {snap.entries_today}  Exits: {snap.exits_today}"
                cv2.putText(display, stats, (10, h - 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

                cv2.imshow(window, display)

            key = cv2.waitKey(30) & 0xFF
            if key == ord("q"):
                self.stop()
                break

        cv2.destroyAllWindows()

    # ── Thread loops ────────────────────────────────────────────────────

    def _camera_loop(self) -> None:
        """Continuously read frames and push to frame_queue."""
        logger.debug("Camera thread started")
        consecutive_failures = 0

        while not self._stop_event.is_set():
            ret, frame = self._camera_mgr.read()
            if not ret or frame is None:
                consecutive_failures += 1
                if consecutive_failures > 30:
                    logger.warning("Camera feed lost — attempting reconnect")
                    if self._camera_mgr.reconnect():
                        consecutive_failures = 0
                    else:
                        time.sleep(1)
                continue

            consecutive_failures = 0
            try:
                self._frame_queue.put(frame, block=False)
            except queue.Full:
                # Drop oldest frame to prevent buildup
                try:
                    self._frame_queue.get_nowait()
                except queue.Empty:
                    pass
                try:
                    self._frame_queue.put_nowait(frame)
                except queue.Full:
                    pass

        logger.debug("Camera thread stopped")

    def _recognition_loop(self) -> None:
        """Pull frames, run inference, push results."""
        logger.debug("Recognition thread started")
        frame_counter = 0

        while not self._stop_event.is_set():
            try:
                frame = self._frame_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            frame_counter += 1
            self._state.increment_frames()

            # Frame skipping
            if frame_counter % FRAME_SKIP != 0:
                # Still update display with raw frame
                with self._display_lock:
                    self._latest_display_frame = frame.copy()
                continue

            # Run recognition
            results = self._rec_engine.process_frame(frame)

            # Annotate frame for display
            annotated = self._rec_engine.annotate_frame(frame.copy(), results)
            with self._display_lock:
                self._latest_display_frame = annotated

            # Push results to attendance thread
            if results:
                self._state.increment_faces(len(results))
                for r in results:
                    try:
                        self._result_queue.put(r, block=False)
                    except queue.Full:
                        try:
                            self._result_queue.get_nowait()
                        except queue.Empty:
                            pass
                        try:
                            self._result_queue.put_nowait(r)
                        except queue.Full:
                            pass

        logger.debug("Recognition thread stopped")

    def _attendance_loop(self) -> None:
        """Pull recognition results and process attendance."""
        logger.debug("Attendance thread started")

        while not self._stop_event.is_set():
            try:
                result: RecognitionResult = self._result_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            mode = self._state.get_mode()

            if result.is_known:
                process_recognition(result, mode)
                self._state.set_last_recognition(
                    result.name, result.roll_no, result.confidence
                )
            else:
                self._state.increment_unknowns()
                self._bus.publish(Events.UNKNOWN_FACE, {
                    "confidence": result.confidence,
                })

        logger.debug("Attendance thread stopped")
