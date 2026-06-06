"""
core/recognition_engine.py
==========================
Pure recognition logic — no DB writes, no attendance decisions.

Responsibilities:
- Hold known embeddings in memory
- Run inference on frames
- Compute cosine similarity & find best match
- Lightweight centroid-based face tracking
"""

import time
import numpy as np
from dataclasses import dataclass, field
from logger_config import get_recognition_logger
from config import (
    RECOGNITION_THRESHOLD, TRACKING_RE_ID_FRAMES,
    MIN_FACE_DETECTION_CONFIDENCE,
)
from core.face_model import (
    detect_faces, get_embedding, cosine_similarity,
    normalize_embedding, get_face_quality, draw_face_box,
)

rec_logger = get_recognition_logger()


@dataclass
class RecognitionResult:
    """Result of recognising a single face in a frame."""
    student_id: int | None = None
    roll_no: str = ""
    name: str = ""
    confidence: float = 0.0
    is_known: bool = False
    bbox: tuple = ()             # (x1, y1, x2, y2)
    track_id: int = -1


# ---------------------------------------------------------------------------
# Centroid tracker (lightweight, no external dep)
# ---------------------------------------------------------------------------

class _CentroidTracker:
    """
    Simple centroid-based tracker to avoid re-running embedding extraction
    on the same face every single frame.

    Assigns temporary IDs to face bounding boxes. If a centroid stays
    roughly in the same position across frames, it keeps its ID.
    """

    def __init__(self, max_disappeared: int = 10, dist_threshold: float = 80.0):
        self._next_id = 0
        self._objects: dict[int, np.ndarray] = {}        # track_id -> centroid
        self._disappeared: dict[int, int] = {}           # track_id -> miss count
        self._re_id_counter: dict[int, int] = {}         # track_id -> frames since last embed
        self._max_disappeared = max_disappeared
        self._dist_threshold = dist_threshold

    def update(self, bboxes: list[tuple]) -> dict[int, tuple]:
        """
        Update tracker with new bounding boxes.

        Parameters
        ----------
        bboxes : list of (x1, y1, x2, y2) tuples

        Returns
        -------
        dict  {track_id: (x1, y1, x2, y2)}
        """
        # Compute centroids for new boxes
        new_centroids = []
        for (x1, y1, x2, y2) in bboxes:
            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0
            new_centroids.append(np.array([cx, cy]))

        # If no existing objects, register all
        if not self._objects:
            for i, c in enumerate(new_centroids):
                self._register(c)
            return {tid: bboxes[i] for i, tid in enumerate(
                sorted(self._objects.keys())[-len(bboxes):]
            )} if bboxes else {}

        # If no new detections, mark all as disappeared
        if not new_centroids:
            for tid in list(self._disappeared.keys()):
                self._disappeared[tid] += 1
                if self._disappeared[tid] > self._max_disappeared:
                    self._deregister(tid)
            return {}

        # Match existing objects to new centroids (greedy nearest)
        obj_ids = list(self._objects.keys())
        obj_centroids = list(self._objects.values())

        # Distance matrix
        dists = np.zeros((len(obj_centroids), len(new_centroids)))
        for i, oc in enumerate(obj_centroids):
            for j, nc in enumerate(new_centroids):
                dists[i, j] = np.linalg.norm(oc - nc)

        used_rows = set()
        used_cols = set()
        assignments: dict[int, int] = {}  # track_id -> bbox_index

        # Greedy assignment by smallest distance
        flat = list(np.ndindex(dists.shape))
        flat.sort(key=lambda idx: dists[idx])
        for (r, c) in flat:
            if r in used_rows or c in used_cols:
                continue
            if dists[r, c] > self._dist_threshold:
                continue
            tid = obj_ids[r]
            self._objects[tid] = new_centroids[c]
            self._disappeared[tid] = 0
            self._re_id_counter[tid] = self._re_id_counter.get(tid, 0) + 1
            assignments[tid] = c
            used_rows.add(r)
            used_cols.add(c)

        # Handle unmatched existing objects
        for r, tid in enumerate(obj_ids):
            if r not in used_rows:
                self._disappeared[tid] += 1
                if self._disappeared[tid] > self._max_disappeared:
                    self._deregister(tid)

        # Handle unmatched new detections
        for c in range(len(new_centroids)):
            if c not in used_cols:
                tid = self._register(new_centroids[c])
                assignments[tid] = c

        return {tid: bboxes[idx] for tid, idx in assignments.items()}

    def should_re_embed(self, track_id: int) -> bool:
        """Return True if this track needs a fresh embedding."""
        count = self._re_id_counter.get(track_id, 0)
        if count == 0:
            return True  # First time
        return count >= TRACKING_RE_ID_FRAMES

    def reset_re_id(self, track_id: int) -> None:
        """Reset the re-identification counter after embedding."""
        self._re_id_counter[track_id] = 0

    def _register(self, centroid: np.ndarray) -> int:
        tid = self._next_id
        self._objects[tid] = centroid
        self._disappeared[tid] = 0
        self._re_id_counter[tid] = 0
        self._next_id += 1
        return tid

    def _deregister(self, tid: int) -> None:
        self._objects.pop(tid, None)
        self._disappeared.pop(tid, None)
        self._re_id_counter.pop(tid, None)

    def reset(self) -> None:
        """Clear all tracked objects."""
        self._objects.clear()
        self._disappeared.clear()
        self._re_id_counter.clear()
        self._next_id = 0


# ---------------------------------------------------------------------------
# Recognition Engine
# ---------------------------------------------------------------------------

class RecognitionEngine:
    """
    Stateless face recognition engine.
    Call load_embeddings() once, then process_frame() per frame.
    """

    def __init__(self):
        self._known_embeddings: list[dict] = []
        self._tracker = _CentroidTracker()
        self._track_identities: dict[int, RecognitionResult] = {}

    def load_embeddings(self, embeddings: list[dict]) -> None:
        """
        Load known embeddings into memory.

        Parameters
        ----------
        embeddings : list[dict]
            Each dict: {student_id, roll_no, name, embedding (np.ndarray)}.
        """
        self._known_embeddings = embeddings
        self._tracker.reset()
        self._track_identities.clear()
        rec_logger.info("Loaded %d embeddings into recognition engine",
                        len(embeddings))

    def reload_embeddings_from_db(self) -> int:
        """Reload embeddings from the database. Returns count loaded."""
        from database.embedding_repository import get_all_embeddings
        embs = get_all_embeddings()
        self.load_embeddings(embs)
        return len(embs)

    @property
    def embedding_count(self) -> int:
        return len(self._known_embeddings)

    @property
    def student_count(self) -> int:
        return len(set(e["student_id"] for e in self._known_embeddings))

    def process_frame(self, frame: np.ndarray) -> list[RecognitionResult]:
        """
        Run detection + recognition on a single frame.

        Returns
        -------
        list[RecognitionResult]
            One result per detected face.
        """
        faces = detect_faces(frame)
        if not faces:
            self._tracker.update([])
            return []

        # Extract bboxes for tracker
        bboxes = []
        face_map = {}
        for i, face in enumerate(faces):
            quality = get_face_quality(face)
            if quality["det_score"] < MIN_FACE_DETECTION_CONFIDENCE:
                continue
            bbox_int = tuple(face.bbox.astype(int))
            bboxes.append(bbox_int)
            face_map[len(bboxes) - 1] = face

        # Update tracker
        tracked = self._tracker.update(bboxes)

        results = []
        for track_id, bbox in tracked.items():
            # Find the face object for this bbox
            bbox_idx = bboxes.index(bbox) if bbox in bboxes else -1
            if bbox_idx < 0 or bbox_idx not in face_map:
                continue
            face = face_map[bbox_idx]

            # Use cached identity if tracker says no re-embed needed
            if not self._tracker.should_re_embed(track_id) and track_id in self._track_identities:
                cached = self._track_identities[track_id]
                cached.bbox = bbox
                cached.track_id = track_id
                results.append(cached)
                continue

            # Run embedding + matching
            embedding = get_embedding(face)
            if embedding is None:
                continue

            match, score = self._find_best_match(embedding)
            self._tracker.reset_re_id(track_id)

            if match and score >= RECOGNITION_THRESHOLD:
                result = RecognitionResult(
                    student_id=match["student_id"],
                    roll_no=match["roll_no"],
                    name=match["name"],
                    confidence=score,
                    is_known=True,
                    bbox=bbox,
                    track_id=track_id,
                )
            else:
                result = RecognitionResult(
                    confidence=score,
                    is_known=False,
                    bbox=bbox,
                    track_id=track_id,
                )

            self._track_identities[track_id] = result
            results.append(result)

        return results

    def _find_best_match(self, query: np.ndarray) -> tuple[dict | None, float]:
        """
        Brute-force cosine similarity against all stored embeddings.
        Takes the max similarity per student, returns overall best.
        """
        if not self._known_embeddings:
            return None, 0.0

        student_best: dict[int, tuple[float, dict]] = {}
        for entry in self._known_embeddings:
            sim = cosine_similarity(query, entry["embedding"])
            sid = entry["student_id"]
            if sid not in student_best or sim > student_best[sid][0]:
                student_best[sid] = (sim, entry)

        if not student_best:
            return None, 0.0

        best_sid = max(student_best, key=lambda s: student_best[s][0])
        best_score, best_entry = student_best[best_sid]
        return best_entry, best_score

    def annotate_frame(self, frame: np.ndarray,
                       results: list[RecognitionResult]) -> np.ndarray:
        """Draw bounding boxes and labels on the frame."""
        import cv2

        for r in results:
            if not r.bbox:
                continue
            x1, y1, x2, y2 = r.bbox

            if r.is_known:
                label = f"{r.name} ({r.roll_no}) {r.confidence:.2f}"
                color = (0, 255, 0)
            else:
                label = f"UNKNOWN ({r.confidence:.2f})"
                color = (0, 0, 255)

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            font = cv2.FONT_HERSHEY_SIMPLEX
            (tw, th), _ = cv2.getTextSize(label, font, 0.6, 1)
            cv2.rectangle(frame, (x1, y1 - th - 10), (x1 + tw + 4, y1), color, -1)
            cv2.putText(frame, label, (x1 + 2, y1 - 5), font, 0.6,
                        (0, 0, 0), 1, cv2.LINE_AA)

        return frame

    def reset(self) -> None:
        """Clear tracker and cached identities."""
        self._tracker.reset()
        self._track_identities.clear()
