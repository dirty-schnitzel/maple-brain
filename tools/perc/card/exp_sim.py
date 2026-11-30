"""Measurement 5 (PLAN-card-perception.md): is the simulated card (sim.py) as bad as the real one?

    exp_sim.py card.mkv INDEX.npy grey_fit.json cams_START.json [cams ...] [--every N]

The same scenery twice: the real card frame, and the scene model's own picture of that view put through sim.py (where
the model knows nothing, or the frame shows something else, the real frame's pixels fill in). Error of each against
the expected brightness, on 8x8 blocks that are all scenery, by the expected picture's range inside the block.
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardjpeg as cj  # noqa: E402
from footage import Footage  # noqa: E402
from sim import CardSim  # noqa: E402
from maplebrain.scene import PLAY_H, Scene  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 60
if "--every" in a:
    del a[a.index("--every"):a.index("--every") + 2]
video, index, fit_json, cam_files = a[0], a[1], a[2], a[3:]
foot = Footage(video, index)
sim = CardSim(fit_json, foot[60])
X0, Y0, W = sim.x0, sim.y0, 1366
crop = cj.Cropper(cj.Layout(foot[0]), X0, Y0, W, 768, bands=6)
scenes = {}
ui = np.ones((PLAY_H, W), bool)
ui[0:235, 0:275] = False
ui[45:72, 1138:1366] = False
ui[618:700, 930:1090] = False
ui[:, 1364:] = False
T = (2, 4, 8, 12, 16, 20, 24, 32, 48)
BINS = (0, 4, 16, 48, 96, 256)
H = {k: np.zeros((len(BINS) - 1, 256), np.int64) for k in ("real", "sim")}
oy8, ox8 = (-Y0) % 8, (-X0) % 8
h8, w8 = (PLAY_H - oy8) // 8, (W - ox8) // 8
n = 0
for cf in cam_files:
    for i, m, cx, cy, _ in json.load(open(cf, encoding="utf-8"))[::EVERY]:
        if m is None:
            continue
        sc = scenes.setdefault(m, Scene.load(m))
        exp, known = sc.expected((cx, cy), w=W, h=PLAY_H)
        exp, known = exp.cpu().numpy(), known.cpu().numpy() & ui
        y = crop.grey(foot[i])
        e = np.clip(exp @ sim.w + sim.d, 0, 255)
        yr = y[:PLAY_H].astype(np.float32)
        far = (np.abs(yr - e) > 40) & known                                     # something else is drawn there
        far_t = torch.from_numpy(far)[None, None].float()
        grown = torch.nn.functional.max_pool2d(1 - torch.nn.functional.max_pool2d(1 - far_t, 3, 1, 1), 25, 1, 12)[0, 0].numpy() > 0
        clean = known & ~grown
        src = y.copy()                                                           # the simulated input: the model where
        src[:PLAY_H][clean] = np.round(e[clean]).astype(np.uint8)                # it is clean, the real frame elsewhere
        ys = sim.through(src)[:PLAY_H].astype(np.float32)
        eb = e[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8)
        rng = np.repeat(np.repeat(eb.max(axis=(1, 3)) - eb.min(axis=(1, 3)), 8, 0), 8, 1)
        allc = np.repeat(np.repeat(clean[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8).all(axis=(1, 3)), 8, 0), 8, 1)
        for name, img in (("real", yr), ("sim", ys)):
            er = np.clip(np.round(np.abs(img - e)), 0, 255).astype(int)[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8]
            for b in range(len(BINS) - 1):
                s = allc & (rng >= BINS[b]) & (rng < BINS[b + 1])
                H[name][b] += np.bincount(er[s], minlength=256)
        n += 1
print("frames", n)
for b in list(range(len(BINS) - 1)) + [None]:
    for name in ("real", "sim"):
        h = H[name][b] if b is not None else H[name].sum(0)
        c = np.cumsum(h) / max(1, h.sum())
        lab = f"range {BINS[b]}-{BINS[b + 1] - 1}" if b is not None else "all blocks"
        mean = (h * np.arange(256)).sum() / max(1, h.sum())
        print(f"{lab:14s} {name:5s} n {h.sum():>11,d}  mean {mean:5.2f}  within " + "  ".join(f"{t}: {100 * c[t]:.1f}%" for t in T)
              + f"  | 99 % within {int(np.searchsorted(c, 0.99))}")
