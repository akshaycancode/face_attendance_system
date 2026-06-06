"""
config.py
=========
Central configuration for the Face Recognition Attendance System.
Production-grade settings for 24/7 kiosk operation, threading,
camera abstraction, scheduler, watchdog, and edge-device deployment.

All tunable parameters live here — nothing is hardcoded elsewhere.
"""

import os

# ---------------------------------------------------------------------------
# Base directory — resolved relative to THIS file for portability
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
DATABASE_PATH = os.path.join(BASE_DIR, "data", "attendance.db")
STUDENT_IMAGES_DIR = os.path.join(BASE_DIR, "data", "student_images")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
LOGS_DIR = os.path.join(BASE_DIR, "logs")

# ---------------------------------------------------------------------------
# InsightFace Model Settings
# ---------------------------------------------------------------------------
MODEL_NAME = "buffalo_s"                        # Lighter model for Pi compat
DET_SIZE = (640, 640)                           # Detection input resolution
PROVIDERS = ["CPUExecutionProvider"]            # ONNX Runtime providers
EMBEDDING_DIM = 512                             # Output embedding dimension

# ---------------------------------------------------------------------------
# Enrollment Settings
# ---------------------------------------------------------------------------
DEFAULT_SAMPLE_COUNT = 5
MIN_FACE_DETECTION_CONFIDENCE = 0.5
MIN_FACE_BBOX_AREA = 4000                      # Reject tiny face boxes (px²)

# ---------------------------------------------------------------------------
# Recognition Settings
# ---------------------------------------------------------------------------
RECOGNITION_THRESHOLD = 0.42                    # Tuned for buffalo_s
DUPLICATE_COOLDOWN_SECONDS = 60                 # Per-student cooldown
FRAME_SKIP = 2                                  # Inference every Nth frame
RECOGNITION_INTERVAL_MS = 100                   # Min ms between inferences
TRACKING_RE_ID_FRAMES = 15                      # Re-embed a tracked face every N frames
DOWNSCALE_FACTOR = 1.0                          # 1.0 = no downscale; 0.5 = half

# ---------------------------------------------------------------------------
# Camera Settings
# ---------------------------------------------------------------------------
CAMERA_BACKEND = "auto"                         # "auto", "webcam", "picamera2"
CAMERA_INDEX = 0                                # OpenCV device index (webcam)
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
CAMERA_RECONNECT_DELAY = 3.0                    # Seconds between reconnect attempts
CAMERA_MAX_RECONNECT = 10                       # Max consecutive reconnect tries

# PiCamera2-specific
PICAMERA2_RESOLUTION = (1280, 720)
PICAMERA2_FORMAT = "RGB888"

# ---------------------------------------------------------------------------
# Attendance Mode Labels
# ---------------------------------------------------------------------------
ENTRY_MODE = "ENTRY"
EXIT_MODE = "EXIT"
AUTO_MODE = "AUTO"                              # Auto-route: entry if none, else exit
IDLE_MODE = "IDLE"

# ---------------------------------------------------------------------------
# AUTO Mode Settings
# ---------------------------------------------------------------------------
AUTO_EXIT_COOLDOWN_SECONDS = 300                # 5 min before auto-marking exit

# ---------------------------------------------------------------------------
# Threading / Queue Settings
# ---------------------------------------------------------------------------
FRAME_QUEUE_SIZE = 4                            # Bounded frame queue
RESULT_QUEUE_SIZE = 16                          # Bounded result queue
THREAD_JOIN_TIMEOUT = 5.0                       # Seconds to wait for thread join

# ---------------------------------------------------------------------------
# Kiosk Settings
# ---------------------------------------------------------------------------
KIOSK_FULLSCREEN = True
KIOSK_WINDOW_NAME = "Attendance System"
KIOSK_SHOW_FPS = True
KIOSK_SHOW_CLOCK = True
KIOSK_AUTO_START_MODE = AUTO_MODE               # Mode on kiosk boot

# ---------------------------------------------------------------------------
# Scheduler Settings
# ---------------------------------------------------------------------------
SCHEDULER_ENABLED = False                       # Enable time-based mode switching
SCHEDULER_ENTRY_TIME = "08:00"                  # HH:MM — switch to ENTRY
SCHEDULER_EXIT_TIME = "15:00"                   # HH:MM — switch to EXIT
SCHEDULER_IDLE_TIME = "17:00"                   # HH:MM — switch to IDLE
SCHEDULER_CHECK_INTERVAL = 30                   # Seconds between schedule checks

# ---------------------------------------------------------------------------
# Watchdog Settings
# ---------------------------------------------------------------------------
WATCHDOG_ENABLED = True
WATCHDOG_CHECK_INTERVAL = 10                    # Seconds between health checks
WATCHDOG_MAX_RESTARTS = 5                       # Max thread restarts before alert
WATCHDOG_MEMORY_LIMIT_MB = 800                  # Warn if RSS exceeds this

# ---------------------------------------------------------------------------
# Date / Time Formats
# ---------------------------------------------------------------------------
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M:%S"
DATETIME_FORMAT = "%Y-%m-%dT%H:%M:%S"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_MAX_BYTES = 5 * 1024 * 1024                 # 5 MB per log file
LOG_BACKUP_COUNT = 3                            # Rotated backups to keep
