"""
core/enrollment_engine.py
=========================
Enrollment logic separated from CLI I/O.
Can be driven by CLI prompts or a future GUI.
"""

import os
import cv2
import numpy as np

from logger_config import get_runtime_logger
from config import (
    DEFAULT_SAMPLE_COUNT, MIN_FACE_DETECTION_CONFIDENCE,
    MIN_FACE_BBOX_AREA, STUDENT_IMAGES_DIR,
)
from core.face_model import detect_faces, get_embedding, get_face_quality, draw_face_box
from core.event_bus import EventBus, Events

logger = get_runtime_logger()


class EnrollmentSession:
    """
    Manages a single enrollment session for one student.

    Usage (from CLI)
    -----
    >>> session = EnrollmentSession(student_id=1, roll_no="23BCS001",
    ...                             name="Akshay", sample_count=5)
    >>> session.start()
    >>> # For each frame from camera:
    >>> status = session.process_frame(frame)
    >>> if session.is_complete:
    ...     summary = session.finish()
    """

    def __init__(self, student_id: int, roll_no: str, name: str,
                 sample_count: int = DEFAULT_SAMPLE_COUNT):
        self.student_id = student_id
        self.roll_no = roll_no
        self.name = name
        self.sample_count = sample_count
        self.captured = 0
        self.is_complete = False
        self._cancelled = False

        # Image directory
        self._img_dir = os.path.join(STUDENT_IMAGES_DIR, roll_no)
        os.makedirs(self._img_dir, exist_ok=True)

        # Count existing images for numbering
        existing = [f for f in os.listdir(self._img_dir) if f.endswith(".jpg")]
        self._img_counter = len(existing)

        self._bus = EventBus()

    def start(self) -> None:
        """Signal that enrollment has begun."""
        logger.info("Enrollment started: %s (%s), target=%d samples",
                    self.name, self.roll_no, self.sample_count)
        self._bus.publish(Events.ENROLLMENT_STARTED, {
            "student_id": self.student_id,
            "roll_no": self.roll_no,
            "name": self.name,
        })

    def process_frame(self, frame: np.ndarray) -> dict:
        """
        Analyse a frame for enrollment (live preview).

        Returns
        -------
        dict with keys:
            faces_count : int
            status : str  ("ok", "no_face", "multiple_faces", "ready")
            display_frame : np.ndarray (annotated copy)
            det_score : float (if single face)
        """
        display = frame.copy()
        faces = detect_faces(frame)

        info = {
            "faces_count": len(faces),
            "status": "no_face",
            "display_frame": display,
            "det_score": 0.0,
        }

        if len(faces) == 0:
            cv2.putText(display, "No face detected", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            info["status"] = "no_face"
        elif len(faces) > 1:
            cv2.putText(display, "Multiple faces - show only ONE", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            for f in faces:
                draw_face_box(display, f, label="?", color=(0, 0, 255))
            info["status"] = "multiple_faces"
        else:
            face = faces[0]
            quality = get_face_quality(face)
            draw_face_box(display, face,
                          label=f"{self.name} | score: {quality['det_score']:.2f}",
                          color=(0, 255, 0))
            info["status"] = "ready"
            info["det_score"] = quality["det_score"]

        # Status bar
        status_txt = f"Captured: {self.captured}/{self.sample_count}  |  'c' capture  |  'q' quit"
        cv2.putText(display, status_txt, (20, display.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        info["display_frame"] = display
        return info

    def capture(self, frame: np.ndarray) -> dict:
        """
        Attempt to capture a face sample from the current frame.

        Returns
        -------
        dict with keys:
            success : bool
            message : str
            captured_count : int
        """
        faces = detect_faces(frame)

        if len(faces) == 0:
            return {"success": False, "message": "No face detected",
                    "captured_count": self.captured}
        if len(faces) > 1:
            return {"success": False, "message": "Multiple faces — show only ONE",
                    "captured_count": self.captured}

        face = faces[0]
        quality = get_face_quality(face)

        if quality["det_score"] < MIN_FACE_DETECTION_CONFIDENCE:
            return {"success": False,
                    "message": f"Low confidence ({quality['det_score']:.2f})",
                    "captured_count": self.captured}

        if quality["bbox_area"] < MIN_FACE_BBOX_AREA:
            return {"success": False,
                    "message": f"Face too small (area={quality['bbox_area']})",
                    "captured_count": self.captured}

        embedding = get_embedding(face)
        if embedding is None:
            return {"success": False, "message": "Could not extract embedding",
                    "captured_count": self.captured}

        # Save image
        self._img_counter += 1
        img_name = f"sample_{self._img_counter:03d}.jpg"
        img_path = os.path.join(self._img_dir, img_name)
        os.makedirs(os.path.dirname(img_path), exist_ok=True)
        cv2.imwrite(img_path, frame)

        # Store embedding
        from database.embedding_repository import add_embedding
        add_embedding(self.student_id, embedding, image_path=img_path)

        self.captured += 1
        if self.captured >= self.sample_count:
            self.is_complete = True

        logger.info("Captured sample %d/%d for %s", self.captured,
                    self.sample_count, self.roll_no)

        return {"success": True,
                "message": f"Captured {self.captured}/{self.sample_count}",
                "captured_count": self.captured}

    def cancel(self) -> None:
        """Cancel the enrollment session."""
        self._cancelled = True
        logger.info("Enrollment cancelled for %s (%s)", self.name, self.roll_no)

    def finish(self) -> dict:
        """
        Finalize enrollment and return summary.

        Returns
        -------
        dict with student details and total embedding count.
        """
        from database.embedding_repository import get_embedding_count
        total = get_embedding_count(self.student_id)

        self._bus.publish(Events.ENROLLMENT_COMPLETED, {
            "student_id": self.student_id,
            "roll_no": self.roll_no,
            "name": self.name,
            "new_samples": self.captured,
            "total_embeddings": total,
        })

        logger.info("Enrollment complete: %s — %d new, %d total embeddings",
                    self.roll_no, self.captured, total)

        return {
            "student_id": self.student_id,
            "roll_no": self.roll_no,
            "name": self.name,
            "captured": self.captured,
            "total_embeddings": total,
            "image_dir": self._img_dir,
            "cancelled": self._cancelled,
        }
