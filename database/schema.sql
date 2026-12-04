CREATE TABLE IF NOT EXISTS detections (
  id SERIAL PRIMARY KEY,
  vehicle_id INTEGER NOT NULL,
  vehicle_type VARCHAR(20) NOT NULL,
  color VARCHAR(10) NOT NULL,
  direction VARCHAR(10) NOT NULL,
  source VARCHAR(100),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_det_time ON detections(created_at);
