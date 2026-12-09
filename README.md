# CCTV Human Movement Detection and Video Summarization System

An enterprise-grade, end-to-end web application for surveillance intelligence. The system ingests prerecorded CCTV footage (1 to 24+ hours), detects and tracks human subjects using **YOLO11** and **ByteTrack**, filters out stationary people and bounding-box jitter, extracts active movement clips with 2-second contextual buffers, merges events separated by &le; 3 seconds, and synthesizes a single chronological **MP4** summary with the **original CCTV recording timestamp** burned onto the screen.

---

## 1. System Architecture

```mermaid
flowchart TD
    A["Prerecorded CCTV Video (.mp4, .avi, .mov)"] --> B["Upload & File Storage Engine"]
    B --> C["Metadata Probe (FFprobe / OpenCV)"]
    C --> D["Sequential Chunk / Frame Streamer"]
    
    subgraph AI Pipeline
        D --> E["YOLO11 Person Detector (Class ID 0)"]
        E --> F["ByteTrack Multi-Object Tracking"]
        F --> G["Scale-Invariant Motion Analyzer & Jitter Filter"]
        G --> H["Temporal Event Grouping & Hysteresis"]
    end
    
    subgraph Summarization Engine
        H --> I["Buffer Expansion (+2s before, +2s after)"]
        I --> J["Nearby Event Merging (Gap <= 3s)"]
        J --> K["FFmpeg Clip Extraction with Original CCTV Timestamp OSD"]
        K --> L["FFmpeg Chronological MP4 Concat Demuxer"]
    end
    
    L --> M["Single Summarized MP4 Video"]
    M --> N["PostgreSQL / SQLite Database Persistence"]
    N --> O["React Surveillance Dashboard & Video Player"]
```

---

## 2. Key Technical Capabilities

1. **Strict Human Class Isolation**:
   - Isolates COCO class ID 0 (`person`). Bypasses vehicle motion, tree swaying, animals, and background shadows.

2. **Stationary Person vs. Active Movement Discrimination**:
   - Tracks each detected person using ByteTrack with persistent track IDs.
   - Computes scale-invariant displacement `norm_dist = net_displacement / person_height` and net trajectory vectors over a sliding temporal window (1.5 seconds).
   - Differentiates true progressive movement from bounding-box oscillation and jitter.
   - Detects posture changes (bending, sitting, collapsing) through bounding box aspect ratio and area variance.

3. **Contextual Buffers and Gap Merging**:
   - Adds 2 seconds before movement begins and 2 seconds after movement concludes.
   - Merges adjacent movement events separated by 3 seconds or less.
   - Retains 100% chronological order of clips.

4. **Original CCTV Timestamp Preservation**:
   - Generates an accurate On-Screen Display (OSD) showing the original recording time (e.g., `00:45:23` when a clip originally occurred at 45 minutes, even if it plays at `00:00:10` in the summary).
   - Uses FFmpeg filter chains with system font configuration and PTS remapping.

5. **Memory-Safe Long Video Processing**:
   - Employs sequential frame streaming via OpenCV and FFmpeg clip slicing.
   - Never loads the entire video into RAM, making 24-hour recordings safe to process.
   - Automatic cleanup of temporary slice files upon final MP4 compilation.

6. **Dual Execution Mode (Celery + Background Thread Fallback)**:
   - Dispatches tasks to Celery workers via Redis broker when available.
   - Seamlessly falls back to dedicated asynchronous background threads if Redis is not running.

---

## 3. Technology Stack

- **Frontend**: React 19, Tailwind CSS v4, Lucide Icons, React Router DOM, Vite
- **Backend**: Python 3.10+, Django 5, Django REST Framework, Django CORS Headers
- **AI / Computer Vision**: Ultralytics YOLO11 (`yolo11n.pt`), PyTorch, ByteTrack (`lapx`), OpenCV
- **Media Engine**: FFmpeg 8.x (cut, drawtext, setpts, concat demuxer)
- **Database**: PostgreSQL (with automatic SQLite fallback)
- **Task Queue**: Celery with Redis broker

---

## 4. Directory Structure

```
├── backend/
│   ├── api/
│   │   ├── __init__.py
│   │   └── urls.py                  # API routes
│   ├── config/
│   │   ├── settings.py              # Django settings (DB, Media, Upload limits)
│   │   ├── urls.py                  # Root URLs & SPA catch-all
│   │   ├── celery.py                # Celery application setup
│   │   └── wsgi.py
│   ├── detection/
│   │   └── yolo_detector.py         # YOLO11 person detection (class 0)
│   ├── tracking/
│   │   ├── motion_analyzer.py       # Scale-invariant movement & jitter filter
│   │   └── tracker.py               # ByteTrack & IoU association
│   ├── summarization/
│   │   ├── event_merger.py          # 2s buffers & 3s gap merging
│   │   ├── clip_extractor.py        # FFmpeg clip extraction & timestamp burn-in
│   │   ├── timestamp_generator.py   # Timestamp formatting & OSD filter generator
│   │   └── video_generator.py       # Concat demuxer & metadata probing
│   ├── processing/
│   │   ├── orchestrator.py          # Sequential chunk pipeline orchestration
│   │   └── tasks.py                 # Celery task & thread fallback
│   ├── storage/
│   │   └── file_manager.py          # Temporary file management & disk space checks
│   ├── videos/
│   │   ├── models.py                # Video & MovementEvent models
│   │   ├── serializers.py           # DRF serializers
│   │   └── views.py                 # REST API viewsets
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Header.jsx           # Live system clock & device indicator
│   │   │   ├── Sidebar.jsx          # Surveillance navigation
│   │   │   └── StatusBadge.jsx      # Clean status badges
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx        # Surveillance intelligence metrics & job table
│   │   │   ├── Upload.jsx           # Drag-and-drop video upload with progress
│   │   │   ├── Processing.jsx       # 10-stage live progress & events timeline
│   │   │   ├── Results.jsx          # Video player with timestamp OSD & jump-to-clip
│   │   │   └── History.jsx          # CCTV video archive & management
│   │   ├── services/
│   │   │   └── api.js               # Centralized REST client
│   │   ├── App.jsx
│   │   └── index.css
│   ├── dist/                        # Production compiled React SPA
│   ├── package.json
│   └── vite.config.js
├── media/
│   ├── originals/                   # Preserved original CCTV footage
│   ├── summaries/                   # Generated summarized MP4s
│   ├── temp/                        # Temporary chunk workspaces
│   └── clips/                       # Intermediate movement slices
├── tests/
│   ├── generate_test_cctv_suite.py  # Generates test footage (movement, stationary, vehicles)
│   ├── run_end_to_end_tests.py      # Automated verification test suite
│   └── test_api_endpoints.py        # DRF endpoint validation
├── requirements.txt
├── start_system.bat
└── yolo11n.pt                       # YOLO11 model weights
```

---

## 5. Installation and Setup

### Prerequisites
- Python 3.10 or higher
- Node.js 18+ and npm
- FFmpeg installed in system PATH

### Step 1: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Model Weights
The system uses YOLO11 weights (`yolo11n.pt`). The model automatically downloads on first run, or you can place custom weights in the project root:
- Location: `./yolo11n.pt` or `./yolo11s.pt`
- Environment variable override: `CCTV_YOLO_MODEL=yolo11n.pt`

### Step 3: Database Configuration (PostgreSQL)
By default, the application runs out-of-the-box using SQLite (`cctv_surveillance.sqlite3`).
To connect PostgreSQL, set the following environment variables:
```bash
export DB_NAME="cctv_db"
export DB_USER="postgres"
export DB_PASSWORD="your_password"
export DB_HOST="localhost"
export DB_PORT="5432"
```

Apply migrations:
```bash
python backend/manage.py migrate
```

### Step 4: Build Frontend
```bash
cd frontend
npm install
npm run build
cd ..
```

---

## 6. Starting the Application

### Option A: All-In-One Unified Server (Windows Batch File)
Double click `start_system.bat` or run:
```cmd
start_system.bat
```
This serves the complete web application (REST API and compiled React SPA) at:
**`http://127.0.0.1:8000`**

### Option B: Running Development Services Separately

**1. Django Backend Server:**
```bash
python backend/manage.py runserver 0.0.0.0:8000
```

**2. React Frontend Dev Server (Optional for Live Reloading):**
```bash
cd frontend
npm run dev
```
Access at `http://localhost:5173` (proxies `/api` and `/media` to Django on port 8000).

**3. Celery Background Worker (Optional when Redis is running):**
```bash
celery -A config worker -l info
```
*(Note: If Celery/Redis is not running, the application automatically executes jobs in background threads without any errors).*

---

## 7. Running the Test Suite

Run the end-to-end automated verification suite:
```bash
python tests/generate_test_cctv_suite.py
python tests/run_end_to_end_tests.py
python tests/test_api_endpoints.py
```

### Verified Test Cases:
1. **Movement & Stationary Discrimination**: Verifies that human movement is detected, while stationary intervals and bounding-box jitter are stripped.
2. **Zero-Movement Detection**: Verifies that non-human videos (e.g. vehicles or empty corridors) transition cleanly to `NO_MOVEMENT` without generating a fake summarized video.
3. **Event Merging**: Verifies that movement bursts separated by &le; 3 seconds merge into a single continuous clip with 2-second buffers.
4. **Timestamp OSD**: Confirms original CCTV timestamps are burned directly onto output frames.
5. **REST API Endpoints**: Confirms all upload, status polling, event listing, download, and dashboard stats endpoints return HTTP 200/201.

---

## 8. Known Limitations

- **Nighttime Low-Light / Severe Grain**: Blurry or low-infrared footage can reduce YOLO detection confidence. If detection drops, consider lowering `CCTV_CONFIDENCE_THRESHOLD` to `0.25`.
- **Heavy Crowd Occlusion**: When multiple individuals merge in distant wide-angle views, ByteTrack groups tracks; the system maintains the movement status of the group.
- **Extreme Camera Shake**: In high-wind pole mounts, camera movement causes global pixel displacement; scale-invariant normalization mitigates this, but stationary objects may momentarily register as moving during violent camera vibrations.
