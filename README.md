# VisionGuard AI 🚗🔍

**Real-Time Smart Traffic Enforcement Platform**

A lightweight, CPU-optimized AI system that detects vehicles, illegal dark window tints, license plates, and verifies vehicle registration in real-time — powered by YOLOv8 Nano, PaddleOCR, Flask, and OpenCV.

---

## Project Status

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Architecture + Project Initialization | ✅ Complete |
| Phase 2 | AI Detection Engine (YOLO + OCR) | 🔜 Next |
| Phase 3 | Reports, Settings, Detail Views | 🔜 Planned |
| Phase 4 | Optimization + Deployment | 🔜 Planned |

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python 3.11 + Flask |
| Computer Vision | OpenCV |
| Object Detection | YOLOv8 Nano (Ultralytics) |
| OCR Engine | PaddleOCR (CPU) |
| Database | SQLite3 |
| Frontend | HTML5 / CSS3 / JavaScript |
| Charts | Chart.js |
| Logging | Loguru |

---

## Hardware Requirements

- CPU: AMD Ryzen 3 or equivalent (no GPU needed)
- RAM: 8 GB minimum
- OS: Windows 10/11 or Ubuntu 20.04+
- Python: 3.9 or higher

---

## Project Structure

```
VisionGuardAI/
│
├── app.py                          # Flask app entry point
├── requirements.txt                # Python dependencies
├── .gitignore
├── README.md
│
├── config/
│   ├── __init__.py
│   └── settings.py                 # All configuration constants
│
├── backend/
│   ├── __init__.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── dashboard_routes.py     # Web page routes
│   │   ├── detection_routes.py     # Camera/detection routes
│   │   └── api_routes.py           # REST API endpoints
│   │
│   ├── detection/
│   │   ├── __init__.py
│   │   └── detector.py             # AI model stubs (Phase 2)
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── db_init.py              # Table creation
│   │   └── db_queries.py           # SQL query helpers
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py               # Loguru logging setup
│       └── helpers.py              # General utilities
│
├── frontend/
│   ├── templates/
│   │   ├── base.html               # Master layout template
│   │   ├── dashboard.html          # Main monitoring dashboard
│   │   ├── detections.html         # Detection history
│   │   ├── reports.html            # Analytics
│   │   └── settings.html           # System configuration
│   │
│   └── static/
│       ├── css/
│       │   └── main.css            # Dark futuristic UI styles
│       ├── js/
│       │   ├── main.js             # Global utilities (clock, health)
│       │   └── dashboard.js        # Dashboard chart + table logic
│       ├── images/                 # UI image assets
│       └── fonts/                  # Local font files (optional)
│
├── ai_models/                      # YOLO/OCR model weights (Phase 2)
├── data/
│   └── database/
│       └── visionguard.db          # SQLite database (auto-created)
├── logs/                           # Rotating log files
├── screenshots/                    # Captured violation screenshots
└── tests/                          # Unit tests (Phase 3)
```

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/VisionGuardAI.git
cd VisionGuardAI
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** PaddlePaddle and Ultralytics are large packages.
> Installation may take 5–10 minutes. CPU-only versions are used.

### 4. Run the application

```bash
python app.py
```

### 5. Open in browser

```
http://localhost:5000
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Dashboard page |
| GET | `/detections` | Detection history page |
| GET | `/reports` | Analytics page |
| GET | `/settings` | Settings page |
| GET | `/api/health` | System health check |
| GET | `/api/stats` | Detection statistics |
| GET | `/api/detections/recent` | Last 20 detections |
| GET | `/api/system/status` | Component status |
| POST | `/start_detection` | Start detection session |
| POST | `/stop_detection` | Stop detection session |
| GET | `/video_feed` | Live MJPEG stream (Phase 2) |

---

## Phase 2 Preview

Phase 2 will implement:
- Live webcam capture with OpenCV
- YOLOv8 Nano vehicle detection
- Window tint brightness analysis
- License plate region detection
- PaddleOCR plate text reading
- Registration database lookup
- Real-time MJPEG video streaming to dashboard
- Screenshot capture on violation

---

## Configuration

Edit `config/settings.py` to adjust:

```python
CAMERA_INDEX = 0          # Webcam index
FRAME_WIDTH = 640         # Resolution width
FRAME_HEIGHT = 480        # Resolution height
FRAME_FPS = 15            # Frame rate (reduced for CPU)
VEHICLE_CONFIDENCE = 0.5  # YOLO confidence threshold
TINT_THRESHOLD = 50       # Pixel brightness threshold
```

---

## License

MIT License — VisionGuard AI Project

---

*Built step-by-step with clean architecture. Phase 1 complete.*
