"""
core/face_model.py
==================
InsightFace wrapper for Buffalo_S model.
Thread-safe lazy initialization. Pure inference — no DB calls.
"""

import threading
import numpy as np
from logger_config import get_runtime_logger, get_recognition_logger
from config import MODEL_NAME, DET_SIZE, PROVIDERS

logger = get_runtime_logger()
rec_logger = get_recognition_logger()

_face_app = None
_init_lock = threading.Lock()


def initialize(force: bool = False):
    """
    Load the InsightFace model. Thread-safe, idempotent.

    Parameters
    ----------
    force : bool
        If True, reload even if already loaded.

    Returns
    -------
    FaceAnalysis instance or raises on failure.
    """
    global _face_app

    with _init_lock:
        if _face_app is not None and not force:
            return _face_app

        try:
            from insightface.app import FaceAnalysis

            logger.info("Loading InsightFace model '%s' ...", MODEL_NAME)
            print(f"\n[INFO] Loading face model ({MODEL_NAME}) — please wait ...")

            _face_app = FaceAnalysis(name=MODEL_NAME, providers=PROVIDERS)
            _face_app.prepare(ctx_id=0, det_size=DET_SIZE)

            logger.info("Model loaded successfully")
            print("[INFO] Model loaded.\n")
            return _face_app

        except Exception as exc:
            logger.exception("Failed to load InsightFace model")
            print(f"\n[ERROR] Could not load face model: {exc}")
            print("  -> Ensure 'insightface' and 'onnxruntime' are installed.")
            print(f"  -> Model '{MODEL_NAME}' is downloaded on first run.\n")
            raise


def is_loaded() -> bool:
    """Return True if the model is currently loaded."""
    return _face_app is not None


def detect_faces(frame: np.ndarray) -> list:
    """
    Detect all faces in a BGR frame.

    Returns
    -------
    list
        InsightFace Face objects (may be empty).
    """
    if _face_app is None:
        raise RuntimeError("Face model not loaded — call initialize() first")
    faces = _face_app.get(frame)
    rec_logger.debug("Detected %d face(s)", len(faces))
    return faces


def get_embedding(face) -> np.ndarray | None:
    """
    Extract and L2-normalise the 512-d embedding from a Face object.
    """
    emb = getattr(face, "embedding", None)
    if emb is None:
        return None
    return normalize_embedding(emb)


def extract_single_embedding(frame: np.ndarray):
    """
    Detect faces in a frame and return the embedding of the first face.

    Returns
    -------
    tuple (embedding, face, all_faces)
    """
    faces = detect_faces(frame)
    if not faces:
        return None, None, faces
    face = faces[0]
    emb = get_embedding(face)
    return emb, face, faces


def normalize_embedding(embedding: np.ndarray) -> np.ndarray:
    """L2-normalise an embedding vector to unit length."""
    embedding = np.asarray(embedding, dtype=np.float32)
    norm = np.linalg.norm(embedding)
    if norm == 0:
        return embedding
    return embedding / norm


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two normalised embeddings (= dot product)."""
    a = normalize_embedding(a)
    b = normalize_embedding(b)
    return float(np.dot(a, b))


def draw_face_box(frame: np.ndarray, face, label: str = None,
                  color=(0, 255, 0), thickness: int = 2) -> np.ndarray:
    """Draw bounding box + label on frame (in-place). Returns frame."""
    import cv2

    bbox = face.bbox.astype(int)
    x1, y1, x2, y2 = bbox
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)

    if label:
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale, txt_thick = 0.6, 1
        (tw, th), _ = cv2.getTextSize(label, font, scale, txt_thick)
        cv2.rectangle(frame, (x1, y1 - th - 10), (x1 + tw + 4, y1), color, -1)
        cv2.putText(frame, label, (x1 + 2, y1 - 5), font, scale,
                    (0, 0, 0), txt_thick, cv2.LINE_AA)
    return frame


def get_face_quality(face) -> dict:
    """Return det_score and bbox_area for quality gating."""
    bbox = face.bbox.astype(int)
    x1, y1, x2, y2 = bbox
    area = max(0, (x2 - x1) * (y2 - y1))
    return {
        "det_score": float(getattr(face, "det_score", 0.0)),
        "bbox_area": area,
    }
