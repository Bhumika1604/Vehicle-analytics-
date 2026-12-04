import sys, os, numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from logic import classify_color, LineCounter

def solid(bgr): return np.full((100, 100, 3), bgr, np.uint8)

def test_colours():
    assert classify_color(solid((0, 0, 220))) == "Red"
    assert classify_color(solid((220, 40, 20))) == "Blue"
    assert classify_color(solid((250, 250, 250))) == "White"
    assert classify_color(solid((10, 10, 10))) == "Black"
    assert classify_color(solid((120, 120, 120))) == "Grey"
    assert classify_color(solid((0, 220, 0))) == "Other"

def test_line_crossing_counts_once_and_direction():
    c = LineCounter(100)
    assert c.update(1, 90) is None
    assert c.update(1, 110) == "down"
    assert c.update(1, 90) is None and c.update(1, 120) is None
    c.update(2, 120); assert c.update(2, 80) == "up"

def test_api_and_db():
    from fastapi.testclient import TestClient
    import db, app as a
    try: db.query("SELECT 1")
    except Exception: pytest.skip("PostgreSQL not available")
    db.insert_event(9999, "car", "Red", "down", "test")
    cl = TestClient(a.app)
    assert cl.get("/api/stats").json()["total"] >= 1
    assert cl.get("/api/events").json()[0]["vehicle_id"] == 9999
    with db.conn() as c, c.cursor() as cur: cur.execute("DELETE FROM detections WHERE vehicle_id=9999")
