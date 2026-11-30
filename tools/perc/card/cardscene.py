"""The scene model in the card's brightness (prototype of PLAN-card-perception.md's step 2).

The card's picture of a pixel whose Classic World colour is (B, G, R)  (measured: exp_cam.py, exp_kernel.py):
    Y = wB B + wG G + wR R + d        the card's brightness of the colour (close to BT.709's weights)
    card = k3 * Y + k0                a fixed 3x3 filter over the picture (sharpens sideways, softens up / down)
    + the JPEG's own error (what a tolerance is for).
`Calib` holds w, d, k3, k0 and where the game window's client area is in the card's picture.

`grey_scene(map_id, cal)` loads a map's scene exactly as `Scene.load` does and converts every picture to that
brightness before it reaches the GPU, written into all three colour channels. The Scene's own code then runs unchanged
on it (expected, marks, register, locate, diff: called, not edited): its "BGR" is three equal brightness planes, and
the frame handed to it is the card's Y plane three times (`y3`). `filtered=True` also puts each stored picture through
k3 (exact inside a picture, approximate on its see-through edge); `card_expected` filters the composed picture instead
(exact everywhere, one small convolution a frame).
"""
import json
from pathlib import Path

import cv2
import numpy as np

from maplebrain.scene import PLAY_H, ROOT, Scene


class Calib:
    def __init__(self, path):
        c = json.load(open(path, encoding="utf-8"))
        self.w = np.array(c["w_bgr"], np.float32)
        self.d = float(c["d"])
        self.x0, self.y0 = int(c["x0"]), int(c["y0"])
        self.k3 = np.array(c.get("k3") or [[0, 0, 0], [0, 1, 0], [0, 0, 0]], np.float32)
        self.k0 = float(c.get("k0", 0.0))

    def brightness(self, bgr: np.ndarray) -> np.ndarray:
        """(..., 3) BGR -> the card's brightness before its filter, float32."""
        return bgr.astype(np.float32) @ self.w + self.d

    def filt(self, y: np.ndarray) -> np.ndarray:
        """A brightness picture (h, w) float32 through the card's 3x3 filter (the border repeated)."""
        return cv2.filter2D(y.astype(np.float32), -1, self.k3, borderType=cv2.BORDER_REPLICATE) + self.k0

    def kernel_t(self, torch, dev):
        return torch.from_numpy(self.k3).to(dev)[None, None]


def _grey(pic: np.ndarray, cal: Calib, premultiplied: bool, filtered: bool) -> np.ndarray:
    """BGRA uint8 -> the same with B = G = R = the card's brightness (a premultiplied picture: the offset x alpha)."""
    if pic is None:
        return None
    a = pic[..., 3].astype(np.float32) / 255.0
    g = pic[..., :3].astype(np.float32) @ cal.w + cal.d * (a if premultiplied else 1.0)
    if filtered:
        g = cv2.filter2D(g, -1, cal.k3, borderType=cv2.BORDER_REPLICATE) + cal.k0 * (a if premultiplied else 1.0)
    out = pic.copy()
    out[..., :3] = np.clip(np.round(g), 0, 255).astype(np.uint8)[..., None]
    return out


def grey_scene(map_id: int, cal: Calib, root: Path = ROOT, device=None, filtered: bool = False) -> Scene:
    dd = Path(root) / str(map_id)
    meta = json.loads((dd / "scene.json").read_text(encoding="utf-8"))
    canvas = _grey(cv2.imread(str(dd / "scene.png"), cv2.IMREAD_UNCHANGED), cal, True, filtered)
    anim = cv2.imread(str(dd / "anim.png"), cv2.IMREAD_GRAYSCALE) if (dd / "anim.png").exists() else None
    pics = [_grey(cv2.imread(str(Path(root) / "backs" / b["file"]), cv2.IMREAD_UNCHANGED), cal, False, filtered)
            for b in meta["backs"]]
    layers = {L: cv2.imread(str(dd / "layers" / f"front_{L}.png"), cv2.IMREAD_UNCHANGED)[..., 3]
              for L in meta.get("layers") or [] if (dd / "layers" / f"front_{L}.png").exists()}
    return Scene(meta, canvas, pics, anim, device, layers)


def card_expected(sc: Scene, cal: Calib, C, w: int = 1366, h: int = PLAY_H):
    """The expected card brightness for camera C from an UNFILTERED grey scene: (E (h, w) float, known (h, w) bool) -
    the composed picture through the card's filter (a pixel next to unknown scenery keeps its unfiltered value)."""
    torch = sc.torch
    e3, known = sc.expected(C, w=w, h=h)
    e = e3[..., 0]
    k = cal.kernel_t(torch, sc.dev)
    ef = torch.nn.functional.conv2d(torch.nn.functional.pad(e[None, None], (1, 1, 1, 1), mode="replicate"), k)[0, 0] + cal.k0
    return ef, known


def y3(y, torch, dev):
    """The Y plane (h, w) uint8 array -> (h, w, 3) uint8 tensor on the device, the plane three times."""
    t = torch.from_numpy(np.ascontiguousarray(y)).to(dev)
    return t[..., None].expand(-1, -1, 3)


def brute(sc: Scene, frame3, mask, tol: int, step: int = 90, wide: int = 48):
    """The camera with no guess at all: looks on a grid over the map's whole rendered area, the best one."""
    best = None
    x0, y0, w, h = sc.meta["x0"], sc.meta["y0"], sc.meta["w"], sc.meta["h"]
    for cy in range(y0 - 100, max(y0 - 99, y0 + h - 600), step):
        for cx in range(x0 - 100, max(x0 - 99, x0 + w - 1200), step):
            r = sc.register(frame3, (cx, cy), wide, tol, mask=mask)
            if r and (best is None or r[1] > best[1]):
                best = r
    return best
