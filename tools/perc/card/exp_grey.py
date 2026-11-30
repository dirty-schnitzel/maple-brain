"""Measurement 2 (PLAN-card-perception.md): the scene model against the card's brightness plane, as decoded.

    exp_grey.py card.mkv INDEX.npy probe_rows.json out_dir [every]

Per frame of the probe's list (its map and camera): the window's Y plane (cardjpeg.Cropper, no BGR), the expected scene
(Scene.expected, BGR). Fits  Y = wB B + wG G + wR R + d  on the means of the picture's 16x8 blocks that hold only known
scenery near the model, then reports the per-pixel error |Y - fit| on known scenery: overall, by how much the expected
picture varies inside the pixel's own 8x8 block (the codec's unit), and what tolerance each such class needs.
Writes grey_fit.json (the weights) for the next measurements.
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
from maplebrain.scene import Scene, PLAY_H  # noqa: E402

video, index, rows_json, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
EVERY = int(sys.argv[5]) if len(sys.argv) > 5 else 3
out.mkdir(parents=True, exist_ok=True)
X0, Y0, W = 271, 134, 1366
rows = [r for r in json.load(open(rows_json, encoding="utf-8")) if r["map"]][::EVERY]
foot = Footage(video, index)
lay = cj.Layout(foot[0])
crop = cj.Cropper(lay, X0, Y0, W, 768, bands=6)
scenes = {}
ui = np.ones((PLAY_H, W), bool)                    # this client's UI over the play area (the probe's rough boxes)
ui[0:235, 0:275] = False
ui[45:72, 1138:1366] = False
ui[618:700, 930:1090] = False
ui[:, 1364:] = False

data = []
for r in rows:
    sc = scenes.setdefault(r["map"], Scene.load(r["map"]))
    y = crop.grey(foot[r["frame"]])[:PLAY_H].astype(np.float32)
    exp, known = sc.expected(tuple(r["C"]), w=W, h=PLAY_H)
    data.append((r, y, exp.cpu().numpy(), known.cpu().numpy() & ui))
print("frames", len(data), "maps", {m: sum(1 for d in data if d[0]["map"] == m) for m in scenes})

# 1. the fit, on block means (16x8 on the picture's grid) of blocks fully known and near the model (BT.601 first guess)
W601 = np.array([0.114, 0.587, 0.299], np.float32)
oy, ox = (-Y0) % 8, (-X0) % 16
hh, ww = (PLAY_H - oy) // 8, (W - ox) // 16


def blocks(a):
    a = a[oy:oy + hh * 8, ox:ox + ww * 16]
    return a.reshape(hh, 8, ww, 16, -1).mean(axis=(1, 3))


P, Q = [], []
for r, y, exp, k in data:
    far = (np.abs(y - exp @ W601) > 60) | ~k
    bad = blocks(far[..., None].astype(np.float32))[..., 0] > 0
    P.append(blocks(exp)[~bad])
    Q.append(blocks(y[..., None])[~bad][:, 0])
P, Q = np.concatenate(P), np.concatenate(Q)
A = np.hstack([P, np.ones((len(P), 1), np.float32)])
coef, *_ = np.linalg.lstsq(A, Q, rcond=None)
w, d = coef[:3], float(coef[3])
print(f"blocks used {len(P):,}")
print(f"Y = {w[0]:.4f} B + {w[1]:.4f} G + {w[2]:.4f} R + {d:.2f}   (BT.601: 0.114 B + 0.587 G + 0.299 R; sum of the fit {w.sum():.4f})")
print(f"block-mean residual RMS: BT.601 {np.sqrt(((Q - P @ W601) ** 2).mean()):.2f}, the fit {np.sqrt(((Q - A @ coef) ** 2).mean()):.2f}")
pred = A @ coef
print(f"the fit's prediction: min {pred.min():.1f}, max {pred.max():.1f}; blocks predicted over 255: {(pred > 255).sum()}, Y of those: "
      f"{np.round(Q[pred > 250][:8], 1).tolist()}")
# a curve instead of a line? residual by predicted level
for lo in range(0, 256, 32):
    s = (pred >= lo) & (pred < lo + 32)
    if s.sum() > 200:
        print(f"   predicted {lo:3d}-{lo + 31:3d}: n {s.sum():7,d}  mean residual {np.mean(Q[s] - pred[s]):+.2f}  RMS {np.sqrt(np.mean((Q[s] - pred[s]) ** 2)):.2f}")
json.dump({"w_bgr": [float(v) for v in w], "d": d, "x0": X0, "y0": Y0}, open(out / "grey_fit.json", "w", encoding="utf-8"))

# 2. the per-pixel error on known scenery, and by the expected picture's range inside the pixel's own 8x8 block
T = (4, 8, 12, 16, 20, 24, 32, 48)
H_all = np.zeros(256, np.int64)
H_601 = np.zeros(256, np.int64)
BINS = (0, 4, 16, 48, 96, 256)                      # the expected grey's (max - min) in the block
H_bin = np.zeros((len(BINS) - 1, 256), np.int64)
oy8, ox8 = (-Y0) % 8, (-X0) % 8
h8, w8 = (PLAY_H - oy8) // 8, (W - ox8) // 8
shift_err = {}
for r, y, exp, k in data:
    e = exp @ w + d
    err = np.abs(y - np.clip(e, 0, 255))
    H_all += np.bincount(np.clip(np.round(err[k]), 0, 255).astype(int), minlength=256)
    H_601 += np.bincount(np.clip(np.round(np.abs(y - exp @ W601)[k]), 0, 255).astype(int), minlength=256)
    eb = e[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8)
    rng = np.repeat(np.repeat(eb.max(axis=(1, 3)) - eb.min(axis=(1, 3)), 8, 0), 8, 1)
    kb = k[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8]
    # ... only blocks that are all known scenery (a mob in the block changes the codec's error: counted apart below)
    allk = np.repeat(np.repeat(kb.reshape(h8, 8, w8, 8).all(axis=(1, 3)), 8, 0), 8, 1)
    er = err[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8]
    for b in range(len(BINS) - 1):
        s = allk & (rng >= BINS[b]) & (rng < BINS[b + 1])
        H_bin[b] += np.bincount(np.clip(np.round(er[s]), 0, 255).astype(int), minlength=256)
    if r is data[len(data) // 2][0] or r is data[0][0]:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                sh = np.roll(np.roll(e, dy, 0), dx, 1)
                shift_err.setdefault((dx, dy), []).append(float(np.abs(y - sh)[k].mean()))


def line(name, h):
    c = np.cumsum(h) / max(1, h.sum())
    p = [int(np.searchsorted(c, q)) for q in (0.99, 0.995, 0.999)]
    print(f"{name:44s} n {h.sum():>12,d}  within " + "  ".join(f"{t}: {100 * c[t]:.1f}%" for t in T) + f"   | 99 / 99.5 / 99.9 % within {p}")


print()
line("known scenery, the fit", H_all)
line("known scenery, BT.601 weights (no fit)", H_601)
for b in range(len(BINS) - 1):
    line(f"  block all scenery, range {BINS[b]}-{BINS[b + 1] - 1}", H_bin[b])
print("mean error with the scene shifted (dx, dy):", {k: [round(v, 2) for v in vs] for k, vs in shift_err.items()})
np.savez(out / "grey_hist.npz", all=H_all, bins=H_bin, edges=np.array(BINS))
