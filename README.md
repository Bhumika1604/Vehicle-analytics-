# Real-Time Vehicle Detection and Analytics System
Elansol Technologies - Computer Vision Intern assignment.

## What is in the box
| Folder | Purpose |
|---|---|
| `deepstream/` | **Primary pipeline** (spec-compliant): nvstreammux -> nvinfer YOLOv8 -> nvtracker NvDCF -> nvinfer colour SGIE -> nvdsanalytics line crossing -> async PostgreSQL insert |
| `backend/` | FastAPI API + a **portable alternative pipeline** (YOLOv8 + ByteTrack + HSV colour + line counting) used for video upload on machines without an NVIDIA GPU |
| `database/schema.sql` | `detections(id, vehicle_id, vehicle_type, color, direction, source, created_at)` |
| `mediamtx/` | MediaMTX config + FFmpeg publish script |
| `frontend/` | React + Vite + Tailwind + Recharts dashboard |
| `tests/` | pytest: colour classifier, line-crossing, API + PostgreSQL |

## Honest status
**Verified in the build environment:** colour classifier and line-crossing unit tests; FastAPI endpoints (`/api/stats`, `/api/events`) against a real PostgreSQL 16; `schema.sql` applies cleanly; frontend `npm run build` succeeds.
**NOT run (needs your machine):** `backend/vision.py` end-to-end (YOLO weights/PyTorch did not fit in the build sandbox), the whole `deepstream/` pipeline (needs an NVIDIA GPU + DeepStream 7.x), MediaMTX/FFmpeg, and the browser UI against live data. The DeepStream code and configs are written against the documented DeepStream Python API but are **untested** and may need small adjustments (model paths, YOLO parser library, tracker YAML).
No sample video is bundled. Download any free traffic MP4 (e.g. from pexels.com) into `sample-videos/`.

## Prerequisites (Windows)
Python 3.10+, Node.js 20 LTS, Docker Desktop (runs PostgreSQL + MediaMTX), FFmpeg on PATH. DeepStream runs only on Linux with an NVIDIA GPU (use WSL2 + CUDA or a Linux box); see https://docs.nvidia.com/metropolis/deepstream/dev-guide/.

## 1. Database + MediaMTX
```
docker compose up -d
```
(creates user/password `vehicle`/`vehicle`, DB `vehicles`, applies schema; local development only). Without Docker: install PostgreSQL, then `psql -U postgres -c "CREATE DATABASE vehicles"` and `psql -d vehicles -f database/schema.sql`.

## 2. Backend
```
cd backend
python -m venv .venv && .venv\Scripts\activate      (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
set DATABASE_URL=postgresql://vehicle:vehicle@localhost:5432/vehicles
uvicorn app:app --port 8000
```
## 3. Frontend
```
cd frontend
npm install
npm run dev        # http://localhost:5173
```
Open **Video processing**, upload an MP4, watch boxes/IDs/colours and the **Overview** page fill from the database. The first run downloads `yolov8n.pt` automatically (Ultralytics).

## 4. RTSP + DeepStream (Linux, NVIDIA GPU)
```
ffmpeg -re -stream_loop -1 -i sample-videos/traffic.mp4 -c:v libx264 -preset veryfast -tune zerolatency -an -f rtsp rtsp://localhost:8554/traffic   # or mediamtx/publish.sh
# verify in VLC: rtsp://localhost:8554/traffic
```
Export the detector: `yolo export model=yolov8n.pt format=onnx`, build the parser from https://github.com/marcoslucianops/DeepStream-Yolo (`libnvdsinfer_custom_impl_Yolo.so`), copy both into `deepstream/`. Then:
```
pip install psycopg2-binary   # plus pyds bindings from NVIDIA
export DATABASE_URL=postgresql://vehicle:vehicle@localhost:5432/vehicles
python deepstream/app.py
```
Config notes: counting line = `deepstream/analytics.txt` (`line-crossing-Entry`, coords in a 1280x720 frame); colour model = NVIDIA sample CarColor (labels mapped to Red/Blue/White/Black/Grey/Other in `app.py`); each tracker ID is inserted once. The dashboard reads the same table, so DeepStream events appear automatically. The optional HLS bounding-box player (bonus) is not implemented.

## Tests
```
pip install -r backend/requirements.txt
python -m pytest tests -q      # DB test auto-skips if PostgreSQL is unreachable
```
## Limitations
Colour classification is HSV rules (rough under strong lighting); direction is up/down for a horizontal line; one upload processes at a time; no auth (out of scope).
