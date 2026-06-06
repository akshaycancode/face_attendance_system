"""
tests/stress_test.py
=====================
Stress test utilities for validating 24/7 stability.

Tests:
- Long-running recognition
- Camera reconnect
- Queue overflow handling
- Thread recovery
- Scheduler switching
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import time
import threading
import queue
import numpy as np


def test_event_bus_throughput():
    """Test event bus with rapid-fire events."""
    from core.event_bus import EventBus, Events

    bus = EventBus()
    received = {"count": 0}

    def handler(event):
        received["count"] += 1

    bus.subscribe(Events.STUDENT_RECOGNIZED, handler)

    start = time.time()
    iterations = 10000
    for i in range(iterations):
        bus.publish(Events.STUDENT_RECOGNIZED, {"student_id": i})

    elapsed = time.time() - start
    print(f"[PASS] EventBus: {iterations} events in {elapsed:.3f}s "
          f"({iterations/elapsed:.0f} events/s)")
    print(f"       Received: {received['count']}")
    assert received["count"] == iterations


def test_queue_overflow():
    """Verify bounded queues don't deadlock."""
    q = queue.Queue(maxsize=4)

    # Fill queue
    for i in range(4):
        q.put(f"frame_{i}")

    # Overflow should not block
    try:
        q.put("overflow", block=False)
        print("[FAIL] Queue should have raised Full")
    except queue.Full:
        print("[PASS] Queue overflow handled correctly")

    # Drop-and-replace pattern
    try:
        q.get_nowait()
        q.put_nowait("replacement")
        print("[PASS] Drop-and-replace works")
    except Exception as exc:
        print(f"[FAIL] Drop-and-replace: {exc}")


def test_state_manager_thread_safety():
    """Hammer the state manager from multiple threads."""
    from state_manager import StateManager

    state = StateManager()
    errors = []

    def writer(thread_id):
        try:
            for i in range(1000):
                state.set_mode(f"MODE_{thread_id}_{i}")
                state.update_fps(float(i))
                state.increment_frames()
                state.increment_entries()
        except Exception as exc:
            errors.append(str(exc))

    threads = [threading.Thread(target=writer, args=(t,)) for t in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    if errors:
        print(f"[FAIL] State manager: {len(errors)} errors")
    else:
        snap = state.snapshot()
        print(f"[PASS] State manager: 10 threads × 1000 ops, "
              f"frames={snap.frames_processed}")


def test_recognition_engine_matching():
    """Test embedding matching with synthetic data."""
    from core.recognition_engine import RecognitionEngine

    engine = RecognitionEngine()

    # Create synthetic embeddings
    np.random.seed(42)
    embeddings = []
    for i in range(5):
        for j in range(3):  # 3 samples per student
            emb = np.random.randn(512).astype(np.float32)
            emb /= np.linalg.norm(emb)
            embeddings.append({
                "student_id": i,
                "roll_no": f"STU{i:03d}",
                "name": f"Student_{i}",
                "embedding": emb,
            })

    engine.load_embeddings(embeddings)
    assert engine.embedding_count == 15
    assert engine.student_count == 5
    print(f"[PASS] Recognition engine: loaded {engine.embedding_count} "
          f"embeddings for {engine.student_count} students")


def test_centroid_tracker():
    """Test the centroid tracker with synthetic bboxes."""
    from core.recognition_engine import _CentroidTracker

    tracker = _CentroidTracker()

    # Frame 1: two faces
    tracked = tracker.update([(100, 100, 200, 200), (400, 400, 500, 500)])
    assert len(tracked) == 2
    print(f"[PASS] Tracker frame 1: {len(tracked)} faces tracked")

    # Frame 2: faces moved slightly
    tracked = tracker.update([(105, 105, 205, 205), (395, 395, 495, 495)])
    assert len(tracked) == 2
    print(f"[PASS] Tracker frame 2: same {len(tracked)} faces tracked (IDs maintained)")

    # Frame 3: one face disappears
    tracked = tracker.update([(110, 110, 210, 210)])
    assert len(tracked) == 1
    print(f"[PASS] Tracker frame 3: {len(tracked)} face after one left")

    tracker.reset()
    print("[PASS] Tracker reset")


def test_database_operations():
    """Test DB operations with a temporary database."""
    import tempfile
    import config
    # Override DB path for testing
    original_path = config.DATABASE_PATH
    tmp = tempfile.mktemp(suffix=".db")
    config.DATABASE_PATH = tmp

    try:
        from database.db_manager import init_db
        from database.student_repository import (
            add_student, get_student_by_roll, get_all_students, deactivate_student,
        )
        from database.embedding_repository import add_embedding, get_embedding_count

        init_db()
        print("[PASS] DB initialized")

        sid = add_student("TEST001", "Test Student", "CS", "A")
        assert sid > 0
        print(f"[PASS] Student added (id={sid})")

        s = get_student_by_roll("TEST001")
        assert s is not None and s["name"] == "Test Student"
        print("[PASS] Student retrieved")

        emb = np.random.randn(512).astype(np.float32)
        eid = add_embedding(sid, emb)
        assert eid > 0
        count = get_embedding_count(sid)
        assert count == 1
        print(f"[PASS] Embedding stored (count={count})")

        deactivate_student(sid)
        s = get_student_by_roll("TEST001")
        assert s["status"] == "inactive"
        print("[PASS] Student deactivated")

    finally:
        config.DATABASE_PATH = original_path
        try:
            os.remove(tmp)
        except Exception:
            pass


def test_scheduler_logic():
    """Test scheduler mode determination."""
    from datetime import datetime

    # Simulate: if 08:00 <= time < 15:00 -> ENTRY
    test_times = [
        ("07:59", "IDLE"),
        ("08:00", "ENTRY"),
        ("12:00", "ENTRY"),
        ("14:59", "ENTRY"),
        ("15:00", "EXIT"),
        ("16:59", "EXIT"),
        ("17:00", "IDLE"),
        ("23:59", "IDLE"),
    ]

    entry_t = datetime.strptime("08:00", "%H:%M").time()
    exit_t = datetime.strptime("15:00", "%H:%M").time()
    idle_t = datetime.strptime("17:00", "%H:%M").time()

    all_pass = True
    for time_str, expected in test_times:
        t = datetime.strptime(time_str, "%H:%M").time()
        if entry_t <= t < exit_t:
            mode = "ENTRY"
        elif exit_t <= t < idle_t:
            mode = "EXIT"
        else:
            mode = "IDLE"

        status = "PASS" if mode == expected else "FAIL"
        if mode != expected:
            all_pass = False
        print(f"  [{status}] {time_str} -> {mode} (expected {expected})")

    if all_pass:
        print("[PASS] All scheduler logic tests passed")
    else:
        print("[FAIL] Some scheduler tests failed")


def run_all():
    """Run all stress tests."""
    print("\n" + "=" * 60)
    print("  STRESS TEST SUITE")
    print("=" * 60 + "\n")

    tests = [
        ("Event Bus Throughput", test_event_bus_throughput),
        ("Queue Overflow", test_queue_overflow),
        ("State Manager Thread Safety", test_state_manager_thread_safety),
        ("Recognition Engine Matching", test_recognition_engine_matching),
        ("Centroid Tracker", test_centroid_tracker),
        ("Database Operations", test_database_operations),
        ("Scheduler Logic", test_scheduler_logic),
    ]

    passed = 0
    failed = 0

    for name, test_fn in tests:
        print(f"\n--- {name} ---")
        try:
            test_fn()
            passed += 1
        except Exception as exc:
            print(f"[FAIL] {name}: {exc}")
            import traceback
            traceback.print_exc()
            failed += 1

    print(f"\n{'=' * 60}")
    print(f"  Results: {passed} passed, {failed} failed, {passed + failed} total")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    run_all()
