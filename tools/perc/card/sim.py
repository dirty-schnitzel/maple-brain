"""A native Classic World frame as the card would deliver it: its brightness plane only (prototype tooling of
PLAN-card-perception.md - for measuring on the bank's labelled captures; never a gate's footage).

The card's JPEG codes brightness and colour apart, so the brightness plane of a card frame = a grey JPEG of the
picture's brightness with the card's brightness table:
    Y = wB B + wG G + wR R + d    (exp_cam.py's fit on the card footage), then the card's 3x3 filter (exp_kernel.py)
    put at the window's place (x0, y0) in a 1920x1080 picture (the same 8x8 block grid as on the card; around it a
    real card frame's desktop), coded with the card's table 0, decoded with the same decoder as the card path.
How close this is to the real card is measured by exp_sim.py / exp_sim_native.py (the same scenery, real against
simulated).
"""
import io
import json

import cv2
import numpy as np
from PIL import Image


class CardSim:
    def __init__(self, fit_json: str, card_jpeg: bytes, cal=None):
        """`cal`: a cardscene.Calib (its 3x3 filter is applied); None: the weights of `fit_json` alone, no filter."""
        fit = json.load(open(fit_json, encoding="utf-8"))
        self.w = np.array(fit["w_bgr"], np.float32)
        self.d = float(fit["d"])
        self.x0, self.y0 = fit["x0"], fit["y0"]
        self.cal = cal
        self.qt = Image.open(io.BytesIO(card_jpeg)).quantization[0]
        self.desk = cv2.imdecode(np.frombuffer(card_jpeg, np.uint8), cv2.IMREAD_GRAYSCALE)

    def brightness(self, bgr: np.ndarray) -> np.ndarray:
        """(h, w, 3) BGR -> what the card codes for it (its brightness, through its filter when known), uint8."""
        y = bgr.astype(np.float32) @ self.w + self.d
        if self.cal is not None:
            y = self.cal.filt(y)
        return np.clip(np.round(y), 0, 255).astype(np.uint8)

    def through(self, y_window: np.ndarray) -> np.ndarray:
        """A window's brightness plane (h, w) uint8 -> the same after the card's codec."""
        h, w = y_window.shape
        canvas = self.desk.copy()
        canvas[self.y0:self.y0 + h, self.x0:self.x0 + w] = y_window
        buf = io.BytesIO()
        Image.fromarray(canvas, "L").save(buf, "JPEG", qtables=[self.qt])
        out = cv2.imdecode(np.frombuffer(buf.getvalue(), np.uint8), cv2.IMREAD_GRAYSCALE)
        return out[self.y0:self.y0 + h, self.x0:self.x0 + w]

    def frame(self, bgr: np.ndarray) -> np.ndarray:
        """A native frame (768, 1366, 3) BGR -> the card's Y plane of the window."""
        return self.through(self.brightness(bgr))
