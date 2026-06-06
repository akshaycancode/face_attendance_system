# 🎓 Face Recognition Attendance System

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![InsightFace](https://img.shields.io/badge/InsightFace-Buffalo__S-orange)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green?logo=opencv)
![SQLite](https://img.shields.io/badge/Database-SQLite-lightblue?logo=sqlite)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20Raspberry%20Pi-informational)
![License](https://img.shields.io/badge/License-MIT-brightgreen)

**A production-grade, threaded, offline-first face recognition attendance system.**  
Designed for 24/7 kiosk deployment on edge devices including Raspberry Pi.

</div>

---

## ✨ Features

- 🔍 **Real-time face recognition** using InsightFace Buffalo_S (512-d embeddings)
- 🧵 **Multi-threaded pipeline** — Camera → Recognition → Attendance (no dropped frames)
- 🖥️ **Three interfaces** — Desktop GUI (Tkinter), CLI Menu, and Headless service
- 📷 **Camera abstraction** — USB webcam and Raspberry Pi Camera Module (PiCamera2)
- 🗄️ **SQLite database** with WAL journal, thread-safe per-connection model
- 📊 **Rich analytics** — daily stats, entry/exit tracking, CSV export
- ⏰ **Smart attendance modes** — Entry, Exit, and Auto-routing
- 🔁 **Watchdog** — auto-recovers from camera disconnects and thread crashes
- 🕐 **Scheduler** — auto-switch modes by time of day (e.g., Entry at 08:00, Exit at 15:00)
- 🥧 **Raspberry Pi 5 ready** — systemd autostart, PiCamera2 support, 4-inch LCD support
- 📝 **Rotating structured logs** — separate log files for runtime, recognition, attendance, errors

---

## 🏗️ Architecture

```
Camera Thread
     │
     ▼  (bounded frame queue)
Recognition Thread  ←── InsightFace Buffalo_S + Centroid Tracker
     │
     ▼  (bounded result queue)
Attendance Thread   ←── Entry/Exit/Auto logic + Cooldown management
     │
     ▼
Event Bus ──────────────────► UI (Tkinter / Kiosk / Headless)
     │
     ▼
SQLite Database
```

**Key design principles:**
- Bounded queues prevent memory leaks under load
- Each DB operation opens its own connection (thread-safe, no sharing)
- Pub/sub event bus decouples backend from UI
- Singleton `StateManager` provides thread-safe global state via `RLock`
- Centroid tracker avoids re-running embedding extraction every frame

---

## 🗂️ Project Structure

```
face_attendance_system/
│
├── app.py                        # 🚀 Entry point — CLI / GUI / Kiosk / Headless
├── config.py                     # ⚙️  All tunable settings (single source of truth)
├── state_manager.py              # 🔒 Thread-safe singleton application state
├── logger_config.py              # 📝 Rotating log handlers
├── requirements.txt              # 📦 Python dependencies
│
├── core/                         # 🧠 Core recognition & attendance logic
│   ├── face_model.py             #    InsightFace Buffalo_S wrapper (thread-safe, lazy init)
│   ├── recognition_engine.py     #    Inference + cosine similarity + centroid tracker
│   ├── attendance_engine.py      #    Entry / Exit / Auto routing + cooldown management
│   ├── enrollment_engine.py      #    Session-based student enrollment
│   ├── camera_manager.py         #    Camera lifecycle, auto-reconnect
│   ├── runtime_manager.py        #    Threaded pipeline controller
│   ├── event_bus.py              #    Pub-sub event system
│   └── sync_engine.py            #    Cloud sync placeholder (future)
│
├── database/                     # 🗄️  Data persistence layer
│   ├── db_manager.py             #    SQLite connection + WAL + schema init
│   ├── student_repository.py     #    Student CRUD operations
│   ├── embedding_repository.py   #    Face embedding storage (BLOB)
│   └── attendance_repository.py  #    Attendance records + event log
│
├── hardware/                     # 🔧 Hardware abstraction
│   ├── hardware_detector.py      #    Raspberry Pi / PiCamera2 / GPIO detection
│   ├── camera_factory.py         #    Auto-select webcam vs PiCamera2
│   ├── webcam_camera.py          #    USB webcam implementation (BaseCamera ABC)
│   └── picamera2_camera.py       #    Pi Camera Module implementation
│
├── services/                     # 🔌 High-level service layer
│   ├── recognition_service.py    #    Recognition pipeline API
│   ├── attendance_service.py     #    Attendance query helpers
│   ├── export_service.py         #    CSV export for attendance & students
│   └── scheduler_service.py      #    Time-based automatic mode switching
│
├── kiosk/                        # 🖥️  24/7 kiosk operation
│   ├── kiosk_controller.py       #    Kiosk orchestrator (recognition + watchdog + scheduler)
│   ├── boot_manager.py           #    systemd service file generator
│   ├── fullscreen_manager.py     #    OpenCV fullscreen management
│   └── watchdog.py               #    Thread health monitor + auto-restart
│
├── ui/                           # 🎨 Tkinter desktop GUI
│   ├── app_window.py             #    Main Tk window (dashboard + kiosk toggle)
│   ├── theme.py                  #    Dark/light theme manager
│   ├── styles.py                 #    ttk style definitions
│   ├── ui_router.py              #    Page navigation router
│   ├── layouts/                  #    Dashboard & Kiosk layout frames
│   ├── pages/                    #    Dashboard, Students, Attendance, Analytics,
│   │                             #    Reports, Enrollment, Settings, Kiosk pages
│   └── widgets/                  #    Reusable widgets (camera feed, charts, tables)
│
├── tests/
│   └── stress_test.py            # 🧪 Stability & concurrency tests
│
├── data/                         # 📁 Runtime data (auto-created)
│   ├── attendance.db             #    SQLite database
│   └── student_images/           #    Captured enrollment face samples
│
├── exports/                      # 📤 CSV exports (auto-created)
└── logs/                         # 📋 Log files (auto-created)
```

---

## ⚡ Quick Start

### Prerequisites

- **Python 3.10+**
- **Webcam** (USB or Raspberry Pi Camera Module)
- Internet connection on first run (InsightFace downloads the model ~100 MB)

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/face_attendance_system.git
cd face_attendance_system
```

### 2. Create a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS / Raspberry Pi
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** On first run, InsightFace will automatically download the `buffalo_s` model (~100 MB) to `~/.insightface/models/`.

### 4. Run the Application

```bash
# Interactive CLI menu (default)
python app.py

# Desktop GUI (Tkinter)
python app.py --gui

# 24/7 Kiosk mode
python app.py --kiosk --mode auto

# Headless background service
python app.py --headless --mode entry
```

---

## 🖥️ Launch Modes

| Mode | Command | Description |
|------|---------|-------------|
| **CLI Menu** | `python app.py` | Interactive terminal menu for all operations |
| **GUI** | `python app.py --gui` | Full Tkinter desktop application with dashboard |
| **Kiosk** | `python app.py --kiosk` | 24/7 fullscreen OpenCV display with watchdog |
| **Headless** | `python app.py --headless` | No display — runs as a background service |
| **System Info** | `python app.py --system-info` | Print hardware/config summary and exit |
| **Generate Service** | `python app.py --generate-service` | Create systemd service file for Pi autostart |

### CLI Menu Options

```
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
```

---

## 📸 Attendance Modes

| Mode | Behaviour |
|------|-----------|
| `entry` | Marks **IN** time for recognized students |
| `exit` | Marks **OUT** time (requires a prior entry today) |
| `auto` | Smart routing — first recognition → Entry, then after cooldown → Exit |
| `idle` | Recognition runs but no attendance is recorded |

---

## 🎓 Enrolling a Student

**Via CLI:**

```bash
python app.py
# Select option 2 (Enroll Student)
# Enter: Roll Number, Full Name, Class, Section
# Capture 5 face samples (press 'c' to capture, 'q' to quit)
```

**What happens during enrollment:**
1. The face model detects a single face in the frame
2. Quality checks: detection confidence ≥ 0.5, bounding box area ≥ 4000 px²
3. A 512-dimensional embedding is extracted and L2-normalized
4. The embedding is saved to the `face_embeddings` table (BLOB)
5. The raw frame is saved to `data/student_images/<roll_no>/sample_NNN.jpg`

**Via GUI:**
- Navigate to the **Enrollment** page in the sidebar
- Fill in student details and capture samples with the on-screen camera feed

---

## ⚙️ Configuration

All settings are in [`config.py`](config.py). No hardcoded values elsewhere.

### Key Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `MODEL_NAME` | `buffalo_s` | InsightFace model name |
| `RECOGNITION_THRESHOLD` | `0.42` | Cosine similarity cutoff for a match |
| `DUPLICATE_COOLDOWN_SECONDS` | `60` | Minimum seconds between attendance marks |
| `FRAME_SKIP` | `2` | Run inference every Nth frame (performance) |
| `DOWNSCALE_FACTOR` | `1.0` | Resize frames before inference (0.5 = half size) |
| `CAMERA_BACKEND` | `auto` | `"auto"`, `"webcam"`, or `"picamera2"` |
| `CAMERA_INDEX` | `0` | OpenCV device index for USB webcam |
| `FRAME_WIDTH` / `FRAME_HEIGHT` | `1280×720` | Camera capture resolution |
| `SCHEDULER_ENABLED` | `False` | Enable time-based mode switching |
| `WATCHDOG_ENABLED` | `True` | Monitor thread health |
| `WATCHDOG_MEMORY_LIMIT_MB` | `800` | Warn if RSS exceeds this |

### Scheduler Configuration

```python
# config.py
SCHEDULER_ENABLED = True
SCHEDULER_ENTRY_TIME = "08:00"   # Switch to ENTRY mode
SCHEDULER_EXIT_TIME  = "15:00"   # Switch to EXIT mode
SCHEDULER_IDLE_TIME  = "17:00"   # Switch to IDLE mode
```

### Camera Backend

```python
# config.py
CAMERA_BACKEND = "auto"       # Auto-detect (PiCamera2 on Pi, webcam elsewhere)
CAMERA_BACKEND = "webcam"     # Force USB webcam
CAMERA_BACKEND = "picamera2"  # Force Raspberry Pi Camera Module
```

---

## 🗄️ Database Schema

SQLite database at `data/attendance.db`:

```sql
-- Students
students (id, roll_no UNIQUE, name, class_name, section, status, created_at, updated_at)

-- Face embeddings (stored as BLOB, one student can have multiple)
face_embeddings (id, student_id → students, embedding BLOB, image_path, created_at)

-- Daily attendance (one row per student per day)
attendance (id, student_id → students, attendance_date, in_time, out_time,
            status, sync_status, created_at, updated_at)

-- Detailed event log
attendance_events (id, student_id, event_type, event_time, confidence, message, created_at)

-- Device info
device_info (id, device_name, device_location, created_at)
```

**Indexes:** `UNIQUE (student_id, attendance_date)` prevents duplicate daily records.  
**Journal mode:** WAL (Write-Ahead Logging) for concurrent reader/writer access.

---

## 📊 Logging

Four rotating log files in `logs/` (5 MB max, 3 backups each):

| Log File | Content |
|----------|---------|
| `runtime.log` | General startup, shutdown, state changes |
| `recognition.log` | Face detections, match scores, tracker updates |
| `attendance.log` | Every entry/exit/cooldown/duplicate event |
| `errors.log` | Exceptions and error-level messages |

---

## 📤 CSV Export

Export via CLI (options 10 & 11) or `services/export_service.py`:

```python
from services.export_service import export_attendance_by_date, export_students

export_attendance_by_date("2025-06-06")   # → exports/attendance_2025-06-06.csv
export_students()                          # → exports/students.csv
```

**Attendance CSV columns:**  
`attendance_date, roll_no, name, class_name, section, in_time, out_time, total_duration, status, sync_status`

---

## 🥧 Raspberry Pi Deployment

### Requirements

```bash
# On Raspberry Pi OS
sudo apt update
sudo apt install python3-pip python3-venv libcamera-dev -y

# PiCamera2
pip install picamera2

# This project
pip install -r requirements.txt
```

### Autostart with systemd

```bash
# Generate the service file
python app.py --generate-service

# Install and enable
sudo cp face-attendance.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable face-attendance
sudo systemctl start face-attendance

# Check status
sudo systemctl status face-attendance
journalctl -u face-attendance -f
```

### 4-inch LCD (800×480)

```bash
python app.py --kiosk --fullscreen --mode auto
```

The kiosk window auto-opens fullscreen. For Pi's 4-inch LCD set `FRAME_WIDTH = 800` and `FRAME_HEIGHT = 480` in `config.py`.

### Performance on Raspberry Pi 5

| Metric | Buffalo_L | Buffalo_S (this project) |
|--------|-----------|--------------------------|
| Model download | ~300 MB | ~100 MB |
| RAM usage | ~500 MB | ~200 MB |
| Pi 5 FPS | 1–3 | **5–10** |
| Laptop FPS | 10–15 | **25–40** |
| Embedding dim | 512 | 512 |

---

## 🧪 Testing

Run the built-in stress tests:

```bash
python -m tests.stress_test
```

**Tests cover:**
- Event bus throughput and thread safety
- Bounded queue overflow handling
- Recognition matching and cosine similarity
- Centroid tracker ID assignment
- DB operations (insert, read, unique constraints)
- Scheduler time-switching logic

---

## 🔌 Event Bus Integration

Subscribe to system events from any module:

```python
from core.event_bus import EventBus, Events

bus = EventBus()

# Listen for attendance events
bus.subscribe(Events.ENTRY_MARKED, lambda data: print(f"Entry: {data['name']}"))
bus.subscribe(Events.EXIT_MARKED,  lambda data: print(f"Exit:  {data['name']}"))
bus.subscribe(Events.UNKNOWN_FACE, lambda data: print("Unknown face detected"))

# Other available events
# Events.ENROLLMENT_STARTED     Events.ENROLLMENT_COMPLETED
# Events.RECOGNITION_STARTED    Events.RECOGNITION_STOPPED
# Events.CAMERA_DISCONNECTED    Events.MODE_CHANGED
# Events.DUPLICATE_IGNORED      Events.NO_ENTRY_FOUND
```

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---------|----------|
| `Could not load face model` | Run `pip install insightface onnxruntime` |
| `Cannot open camera` | Check `CAMERA_INDEX` in `config.py`; try `0`, `1`, `2` |
| `No embeddings in DB` | Enroll at least one student first (CLI option 2) |
| Low recognition accuracy | Lower `RECOGNITION_THRESHOLD` (e.g., `0.38`) or add more face samples |
| High CPU on Pi | Increase `FRAME_SKIP` to `4` or set `DOWNSCALE_FACTOR = 0.5` |
| DB locked error | Ensure no other process has the DB open; WAL mode handles concurrent reads |
| PiCamera2 not found | `sudo apt install python3-picamera2` or set `CAMERA_BACKEND = "webcam"` |

---

## 📁 Data Management

### Backup Database

```bash
python app.py
# Select option 13 — creates data/attendance_backup_YYYYMMDD_HHMMSS.db
```

### Deactivate a Student

```bash
python app.py
# Select option 12 — marks student as inactive (retains all history)
```

### Reset Cooldowns (programmatic)

```python
from core.attendance_engine import reset_cooldowns
reset_cooldowns()
```

---

## 🔮 Future Roadmap

- [ ] Cloud sync via REST API (`core/sync_engine.py` stub ready)
- [ ] Multi-camera support
- [ ] Face anti-spoofing (liveness detection)
- [ ] Web dashboard (FastAPI + React)
- [ ] Mobile app push notifications
- [ ] RFID / barcode hybrid enrollment

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "feat: add your feature"`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgements

- [InsightFace](https://github.com/deepinsight/insightface) — state-of-the-art face analysis library
- [OpenCV](https://opencv.org/) — computer vision framework
- [ONNX Runtime](https://onnxruntime.ai/) — cross-platform inference engine
- [PiCamera2](https://github.com/raspberrypi/picamera2) — Raspberry Pi camera library
