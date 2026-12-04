"""Portable vehicle pipeline: YOLOv8 + ByteTrack + HSV colour + line counting.
This is the ALTERNATIVE to deepstream/ (which needs an NVIDIA GPU) and powers uploads."""
import os, cv2, threading

from logic import classify_color, LineCounter
import db

NAMES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
state = {"status": "idle", "frame": None, "frames": 0, "total": 0, "error": None}
_model = None

def process_video(path, on_event=db.insert_event, line_ratio=0.6, stride=1):
    global _model
    from ultralytics import YOLO  # lazy: heavy import
    _model = _model or YOLO("yolov8n.pt")
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError("Cannot open video")
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); line_y = int(H * line_ratio)
    counter = LineCounter(line_y); labels = {}
    state.update(status="processing", frames=0, total=0, error=None)
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok: break
        i += 1
        if i % stride: continue
        r = _model.track(frame, persist=True, classes=list(NAMES), tracker="bytetrack.yaml", verbose=False)[0]
        cv2.line(frame, (0, line_y), (frame.shape[1], line_y), (0, 200, 255), 2)
        for b in (r.boxes if r.boxes.id is not None else []):
            x1, y1, x2, y2 = map(int, b.xyxy[0]); tid = int(b.id[0]); conf = float(b.conf[0])
            vtype = NAMES[int(b.cls[0])]
            if tid not in labels:
                labels[tid] = classify_color(frame[max(y1,0):y2, max(x1,0):x2])
            d = counter.update(tid, (y1 + y2) // 2)
            if d:
                on_event(tid, vtype, labels[tid], d, os.path.basename(path)); state["total"] += 1
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 140, 40), 2)
            cv2.putText(frame, f"#{tid} {vtype} {conf:.2f} {labels[tid]}", (x1, max(y1-6, 12)),
                        cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1)
        state["frame"] = cv2.imencode(".jpg", frame)[1].tobytes(); state["frames"] = i
    cap.release(); state["status"] = "done"

def run_async(path):
    def go():
        try: process_video(path)
        except Exception as e: state.update(status="error", error=str(e))
    threading.Thread(target=go, daemon=True).start()
