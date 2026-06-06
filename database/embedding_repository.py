"""
embedding_repository.py
=======================
Data-access layer for the ``face_embeddings`` table.

Embeddings are stored as raw BLOBs (``numpy.float32`` byte buffers) and
reconstituted via ``numpy.frombuffer`` on read.  Every function opens its
own connection and closes it before returning.
"""

import os
import sys
import sqlite3
from datetime import datetime

# ---------------------------------------------------------------------------
# Resolve imports from project root
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np

from config import DATETIME_FORMAT
from logger_config import get_runtime_logger

from database.db_manager import get_connection

logger = get_runtime_logger()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def add_embedding(
    student_id: int,
    embedding_ndarray: np.ndarray,
    image_path: str | None = None,
) -> int:
    """Store a face embedding for the given student.

    The numpy array is cast to ``float32`` and serialised to raw bytes
    before being written as a BLOB.

    Args:
        student_id:       FK referencing ``students.id``.
        embedding_ndarray: 1-D numpy array (typically 512-d float32).
        image_path:       Optional filesystem path to the source image.

    Returns:
        int: The primary key of the new ``face_embeddings`` row.
    """
    now = datetime.now().strftime(DATETIME_FORMAT)
    blob = embedding_ndarray.astype(np.float32).tobytes()

    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO face_embeddings (student_id, embedding, image_path, created_at) "
            "VALUES (?, ?, ?, ?)",
            (student_id, blob, image_path, now),
        )
        conn.commit()
        emb_id = cursor.lastrowid
        logger.info(
            "Stored embedding id=%d for student_id=%d (%d bytes)",
            emb_id, student_id, len(blob),
        )
        return emb_id
    finally:
        conn.close()


def get_all_embeddings() -> list[dict]:
    """Retrieve every embedding that belongs to an **active** student.

    Each returned dict contains:

    * ``student_id`` — FK to ``students.id``
    * ``roll_no``    — student roll number
    * ``name``       — student name
    * ``embedding``  — reconstituted ``numpy.ndarray`` (float32, writable copy)

    Returns:
        list[dict]: One entry per stored embedding.
    """
    sql = (
        "SELECT e.student_id, s.roll_no, s.name, e.embedding "
        "FROM face_embeddings e "
        "JOIN students s ON e.student_id = s.id "
        "WHERE s.status = 'active'"
    )

    conn = get_connection()
    try:
        rows = conn.execute(sql).fetchall()
        results: list[dict] = []
        for row in rows:
            emb_array = np.frombuffer(row["embedding"], dtype=np.float32).copy()
            results.append(
                {
                    "student_id": row["student_id"],
                    "roll_no": row["roll_no"],
                    "name": row["name"],
                    "embedding": emb_array,
                }
            )
        logger.debug("Loaded %d active embeddings from database", len(results))
        return results
    finally:
        conn.close()


def get_embeddings_by_student(student_id: int) -> list[dict]:
    """Return all embeddings for a specific student.

    Each dict contains ``id``, ``student_id``, ``embedding`` (ndarray),
    ``image_path``, and ``created_at``.

    Args:
        student_id: Primary key of the student.

    Returns:
        list[dict]: Embedding records for the student.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, student_id, embedding, image_path, created_at "
            "FROM face_embeddings WHERE student_id = ?",
            (student_id,),
        ).fetchall()

        results: list[dict] = []
        for row in rows:
            emb_array = np.frombuffer(row["embedding"], dtype=np.float32).copy()
            results.append(
                {
                    "id": row["id"],
                    "student_id": row["student_id"],
                    "embedding": emb_array,
                    "image_path": row["image_path"],
                    "created_at": row["created_at"],
                }
            )
        return results
    finally:
        conn.close()


def get_embedding_count(student_id: int) -> int:
    """Return the number of stored embeddings for a student.

    Args:
        student_id: Primary key of the student.

    Returns:
        int: Count of embedding rows.
    """
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM face_embeddings WHERE student_id = ?",
            (student_id,),
        ).fetchone()
        return row["cnt"]
    finally:
        conn.close()
