import os, shutil
from fastapi import FastAPI, UploadFile, File, Response
from fastapi.middleware.cors import CORSMiddleware
import db, vision

app = FastAPI(title="Vehicle Analytics API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
UP = os.path.join(os.path.dirname(__file__), "uploads"); os.makedirs(UP, exist_ok=True)

@app.get("/api/stats")
def stats():
    by = lambda col: db.query(f"SELECT {col} AS name, COUNT(*)::int AS value FROM detections GROUP BY {col} ORDER BY 2 DESC")
    timeline = db.query("SELECT to_char(date_trunc('minute',created_at),'HH24:MI') AS t, COUNT(*)::int AS count "
                        "FROM detections GROUP BY 1 ORDER BY 1 DESC LIMIT 30")[::-1]
    total = db.query("SELECT COUNT(*)::int AS n FROM detections")[0]["n"]
    return {"total": total, "types": by("vehicle_type"), "colors": by("color"), "directions": by("direction"), "timeline": timeline}

@app.get("/api/events")
def events(limit: int = 25):
    rows = db.query("SELECT id,vehicle_id,vehicle_type,color,direction,created_at FROM detections ORDER BY id DESC LIMIT %s", (min(limit, 200),))
    for r in rows: r["created_at"] = r["created_at"].isoformat()
    return rows

@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    if vision.state["status"] == "processing":
        return Response('{"error":"A video is already processing"}', 409, media_type="application/json")
    path = os.path.join(UP, os.path.basename(file.filename))
    with open(path, "wb") as f: shutil.copyfileobj(file.file, f)
    vision.run_async(path); return {"status": "processing"}

@app.get("/api/status")
def status():
    s = vision.state; return {k: s[k] for k in ("status", "frames", "total", "error")}

@app.get("/api/frame")
def frame():
    return Response(vision.state["frame"] or b"", media_type="image/jpeg", headers={"Cache-Control": "no-store"})
