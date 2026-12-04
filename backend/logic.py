"""Pure logic (no heavy deps): colour classification and line crossing."""
import numpy as np, cv2

COLOURS = ["Red", "Blue", "White", "Black", "Grey", "Other"]

def classify_color(crop_bgr):
    """HSV rules on the central part of a vehicle crop (avoids road/windows)."""
    h, w = crop_bgr.shape[:2]
    c = crop_bgr[int(h*.35):int(h*.85), int(w*.2):int(w*.8)]
    if c.size == 0:
        return "Other"
    hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(int)
    H, S, V = hsv[:, 0], hsv[:, 1], hsv[:, 2]
    n = len(hsv)
    votes = {
        "Black": np.sum(V < 50),
        "White": np.sum((S < 40) & (V > 180)),
        "Grey": np.sum((S < 50) & (V >= 50) & (V <= 180)),
        "Red": np.sum((S > 80) & (V > 60) & ((H < 8) | (H > 170))),
        "Blue": np.sum((S > 80) & (V > 50) & (H > 95) & (H < 130)),
    }
    best = max(votes, key=votes.get)
    return best if votes[best] > 0.30 * n else "Other"

class LineCounter:
    """Counts each track id once when its centre crosses a horizontal line."""
    def __init__(self, line_y):
        self.line_y, self.last, self.counted = line_y, {}, set()

    def update(self, track_id, cy):
        prev, self.last[track_id] = self.last.get(track_id), cy
        if prev is None or track_id in self.counted:
            return None
        if prev < self.line_y <= cy:
            self.counted.add(track_id); return "down"
        if prev >= self.line_y > cy:
            self.counted.add(track_id); return "up"
        return None
