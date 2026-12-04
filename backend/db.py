import os, psycopg2
URL = os.getenv("DATABASE_URL", "postgresql://vehicle:vehicle@localhost:5432/vehicles")

def conn():
    return psycopg2.connect(URL)

def insert_event(vid, vtype, color, direction, source=""):
    with conn() as c, c.cursor() as cur:
        cur.execute("INSERT INTO detections(vehicle_id,vehicle_type,color,direction,source) VALUES(%s,%s,%s,%s,%s)",
                    (vid, vtype, color, direction, source))

def query(sql, args=()):
    with conn() as c, c.cursor() as cur:
        cur.execute(sql, args)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
