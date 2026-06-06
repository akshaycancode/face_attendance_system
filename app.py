"""
app.py
======
Entry point for the Face Recognition Attendance System.

Supports three launch modes:
  1. CLI menu (default)           : python app.py
  2. Kiosk mode (24/7 display)    : python app.py --kiosk --mode auto
  3. Headless mode (no display)   : python app.py --headless --mode entry

Additional flags:
  --generate-service  : Generate systemd service file for Pi autostart
  --system-info       : Print system and hardware info
"""

import sys
import os
import argparse

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (
    BASE_DIR, DATABASE_PATH, MODEL_NAME, CAMERA_INDEX, CAMERA_BACKEND,
    RECOGNITION_THRESHOLD, ENTRY_MODE, EXIT_MODE, AUTO_MODE, IDLE_MODE,
    DATE_FORMAT, SCHEDULER_ENABLED,
)
from logger_config import logger
from state_manager import StateManager


# ---------------------------------------------------------------------------
# Directory and DB setup
# ---------------------------------------------------------------------------

def _ensure_directories():
    """Create required runtime directories."""
    from config import STUDENT_IMAGES_DIR, EXPORTS_DIR, LOGS_DIR
    for d in [os.path.join(BASE_DIR, "data"), STUDENT_IMAGES_DIR, EXPORTS_DIR, LOGS_DIR]:
        os.makedirs(d, exist_ok=True)


def _init_db():
    """Initialize the SQLite database."""
    from database.db_manager import init_db
    init_db()


# ---------------------------------------------------------------------------
# CLI Menu
# ---------------------------------------------------------------------------

BANNER = r"""
 ===========================================================
  FACE RECOGNITION ATTENDANCE SYSTEM  (v2.0 - Production)
  Model : InsightFace Buffalo_S  |  Architecture : Threaded
 ===========================================================
"""

MENU = """
  1.  Initialize Database
  2.  Enroll Student
  3.  Add More Face Samples
  4.  Start Entry Recognition
  5.  Start Exit Recognition
  6.  Start AUTO Recognition
  7.  View All Students
  8.  View Today's Attendance
  9.  View Attendance by Date
  10. Export Attendance CSV
  11. Export Students CSV
  12. Deactivate Student
  13. Backup Database
  14. System Info
  15. Generate Autostart Service
  0.  Exit
"""


def _handle_init_db():
    _init_db()
    print("[OK] Database initialised.\n")


def _handle_enroll():
    """Enrollment via CLI."""
    from database.student_repository import get_student_by_roll, add_student
    from database.embedding_repository import get_embedding_count
    from core.face_model import initialize
    from core.enrollment_engine import EnrollmentSession
    from core.camera_manager import CameraManager
    import cv2

    print("\n" + "=" * 50)
    print("  STUDENT ENROLLMENT")
    print("=" * 50)

    roll_no = input("  Roll Number : ").strip()
    if not roll_no:
        print("[ERROR] Roll number cannot be empty.")
        return

    existing = get_student_by_roll(roll_no)
    if existing:
        print(f"\n  Student exists: {existing['name']} ({existing['roll_no']})")
        choice = input("  Add more face samples? (y/n): ").strip().lower()
        if choice != "y":
            print("  Cancelled.")
            return
        student_id = existing["id"]
        name = existing["name"]
    else:
        name = input("  Full Name   : ").strip()
        if not name:
            print("[ERROR] Name cannot be empty.")
            return
        class_name = input("  Class       : ").strip() or None
        section = input("  Section     : ").strip() or None
        try:
            student_id = add_student(roll_no, name, class_name, section)
        except Exception as exc:
            print(f"[ERROR] {exc}")
            return
        print(f"\n  Student created: {name} (ID: {student_id})")

    # Sample count
    try:
        sc = input(f"  Samples to capture [5]: ").strip()
        sample_count = int(sc) if sc else 5
    except ValueError:
        sample_count = 5

    # Init model + camera
    try:
        initialize()
    except Exception:
        return

    cam = CameraManager()
    if not cam.start():
        print("[ERROR] Cannot open camera.")
        return

    session = EnrollmentSession(student_id, roll_no, name, sample_count)
    session.start()

    print(f"\n  Capturing {sample_count} samples for {name}")
    print("  Press 'c' to capture  |  Press 'q' to quit\n")

    while not session.is_complete:
        ret, frame = cam.read()
        if not ret:
            print("[ERROR] Lost camera feed.")
            break

        info = session.process_frame(frame)
        cv2.imshow("Enrollment", info["display_frame"])
        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            session.cancel()
            break
        if key == ord("c"):
            result = session.capture(frame)
            if result["success"]:
                print(f"  [OK] {result['message']}")
            else:
                print(f"  [SKIP] {result['message']}")

    cam.stop()
    cv2.destroyAllWindows()

    summary = session.finish()
    print(f"\n  --- Enrollment Summary ---")
    print(f"  Student   : {summary['name']}")
    print(f"  Captured  : {summary['captured']} new sample(s)")
    print(f"  Total     : {summary['total_embeddings']} embeddings")
    print()


def _handle_recognition(mode: str):
    """Start recognition in the given mode."""
    from services.recognition_service import RecognitionService
    svc = RecognitionService()
    if not svc.start(mode):
        return
    svc.run_display()


def _handle_view_students():
    from database.student_repository import get_all_students
    from database.embedding_repository import get_embedding_count
    students = get_all_students(active_only=False)
    if not students:
        print("\n  No students.\n")
        return
    print(f"\n  {'ID':<5} {'Roll':<12} {'Name':<20} {'Class':<8} {'Sec':<5} {'Status':<10} {'Emb':<5}")
    print("  " + "-" * 70)
    for s in students:
        ec = get_embedding_count(s["id"])
        print(f"  {s['id']:<5} {s['roll_no']:<12} {s['name']:<20} "
              f"{(s.get('class_name') or ''):<8} {(s.get('section') or ''):<5} "
              f"{s['status']:<10} {ec:<5}")
    print()


def _handle_view_attendance(date_str: str = None):
    from datetime import datetime
    from services.attendance_service import get_attendance_by_date
    if date_str is None:
        date_str = datetime.now().strftime(DATE_FORMAT)
    records = get_attendance_by_date(date_str)
    if not records:
        print(f"\n  No attendance for {date_str}.\n")
        return
    print(f"\n  Attendance for {date_str}:")
    print(f"  {'Roll':<12} {'Name':<20} {'IN':<10} {'OUT':<10} {'Status':<10}")
    print("  " + "-" * 65)
    for r in records:
        print(f"  {r.get('roll_no',''):<12} {r.get('name',''):<20} "
              f"{(r.get('in_time') or '--'):<10} {(r.get('out_time') or '--'):<10} "
              f"{r.get('status',''):<10}")
    print()


def _handle_deactivate():
    from database.student_repository import get_student_by_roll, deactivate_student
    roll = input("\n  Roll Number to deactivate: ").strip()
    if not roll:
        return
    s = get_student_by_roll(roll)
    if not s:
        print(f"[ERROR] Not found: {roll}")
        return
    if s["status"] == "inactive":
        print(f"  Already inactive.")
        return
    confirm = input(f"  Deactivate {s['name']}? (y/n): ").strip().lower()
    if confirm == "y":
        deactivate_student(s["id"])
        print(f"  [OK] Deactivated.\n")


def _handle_backup():
    import shutil
    from datetime import datetime
    if not os.path.exists(DATABASE_PATH):
        print("[WARN] No DB to back up.")
        return
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = DATABASE_PATH.replace(".db", f"_backup_{ts}.db")
    shutil.copy2(DATABASE_PATH, dst)
    print(f"[OK] Backup: {dst}")


def _handle_system_info():
    from hardware.hardware_detector import get_hardware_info
    hw = get_hardware_info()
    snap = StateManager().snapshot()
    print(f"""
  --- System Info ---
  Database       : {DATABASE_PATH}
  Model          : {MODEL_NAME}
  Camera Backend : {CAMERA_BACKEND}
  Threshold      : {RECOGNITION_THRESHOLD}
  Scheduler      : {'enabled' if SCHEDULER_ENABLED else 'disabled'}
  Python         : {sys.version.split()[0]}
  Platform       : {hw['platform']}
  Raspberry Pi   : {hw['is_pi']}
  PiCamera2      : {hw['has_picamera2']}
  Uptime         : {snap.uptime_start:.0f}s
""")


def _handle_generate_service():
    from kiosk.boot_manager import save_systemd_service, print_install_instructions
    path = save_systemd_service()
    print(f"[OK] Service file: {path}")
    print_install_instructions()


def run_cli():
    """Interactive CLI menu loop."""
    print(BANNER)
    while True:
        print(MENU)
        choice = input("  Select > ").strip()

        if choice == "1":
            _handle_init_db()
        elif choice == "2":
            _handle_enroll()
        elif choice == "3":
            _handle_enroll()  # Same flow handles existing students
        elif choice == "4":
            _handle_recognition(ENTRY_MODE)
        elif choice == "5":
            _handle_recognition(EXIT_MODE)
        elif choice == "6":
            _handle_recognition(AUTO_MODE)
        elif choice == "7":
            _handle_view_students()
        elif choice == "8":
            _handle_view_attendance()
        elif choice == "9":
            d = input("\n  Date (YYYY-MM-DD): ").strip()
            _handle_view_attendance(d)
        elif choice == "10":
            d = input("\n  Date (YYYY-MM-DD): ").strip()
            from services.export_service import export_attendance_by_date
            export_attendance_by_date(d)
        elif choice == "11":
            from services.export_service import export_students
            export_students()
        elif choice == "12":
            _handle_deactivate()
        elif choice == "13":
            _handle_backup()
        elif choice == "14":
            _handle_system_info()
        elif choice == "15":
            _handle_generate_service()
        elif choice == "0":
            print("\n  Goodbye!\n")
            break
        else:
            print("\n  [!] Invalid choice.\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Face Recognition Attendance System")
    parser.add_argument("--gui", action="store_true",
                        help="Launch Tkinter desktop application")
    parser.add_argument("--kiosk", action="store_true", help="Run in 24/7 kiosk mode")
    parser.add_argument("--headless", action="store_true", help="Run headless (no display)")
    parser.add_argument("--mode", choices=["entry", "exit", "auto", "idle"],
                        default="auto", help="Attendance mode")
    parser.add_argument("--fullscreen", action="store_true", help="Fullscreen window")
    parser.add_argument("--generate-service", action="store_true",
                        help="Generate systemd service file")
    parser.add_argument("--system-info", action="store_true", help="Print system info")
    args = parser.parse_args()

    # Setup
    _ensure_directories()
    _init_db()
    logger.info("Application started (args=%s)", vars(args))

    mode_map = {"entry": ENTRY_MODE, "exit": EXIT_MODE,
                "auto": AUTO_MODE, "idle": IDLE_MODE}
    mode = mode_map.get(args.mode, AUTO_MODE)

    if args.generate_service:
        _handle_generate_service()
        return

    if args.system_info:
        _handle_system_info()
        return

    # ── Tkinter GUI mode ─────────────────────────────────────────────
    if args.gui:
        from ui.app_window import AppWindow
        app = AppWindow(
            kiosk_mode=args.kiosk,
            fullscreen=args.fullscreen,
            start_mode=mode
        )
        app.run()
        return

    if args.kiosk:
        from kiosk.kiosk_controller import KioskController
        controller = KioskController()
        controller.run(mode=mode, fullscreen=args.fullscreen or True)
        return

    if args.headless:
        from services.recognition_service import RecognitionService
        import signal
        svc = RecognitionService()
        if not svc.start(mode):
            sys.exit(1)

        print(f"\n  Headless mode: {mode}")
        print("  Press Ctrl+C to stop\n")

        def _sig(s, f):
            svc.stop()
            sys.exit(0)
        signal.signal(signal.SIGINT, _sig)
        signal.signal(signal.SIGTERM, _sig)

        # Block forever
        import threading
        threading.Event().wait()
        return

    # Default: CLI menu
    run_cli()



if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Interrupted. Exiting...\n")
        logger.info("Application interrupted")
    except Exception as exc:
        logger.exception("Unhandled exception")
        print(f"\n[FATAL] {exc}")
        print("  Check logs/ for details.\n")
        sys.exit(1)
