"""Measurement 5b (PLAN-card-perception.md): a NATIVE capture put through the simulated card (sim.py), its scenery
error measured exactly as exp_sim.py measures the real card's - the fair comparison (both carry the scene model's own
mismatch to the true picture).

    exp_sim_native.py CLIP grey_fit.json one_card_frame.jpg [--every N] [--scale K ...]

--scale: the card's brightness table multiplied by K before coding (K > 1 = a coarser codec): which K makes the
simulation as bad as the real card.
"""
import io
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as fr  # noqa: E402
from cardscene import brute  # noqa: E402
from sim import CardSim  # noqa: E402
from maplebrain.scene import PLAY_H, Scene  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 240
SCALES = [float(x) for x in a[a.index("--scale") + 1:]] if "--scale" in a else [1.0]
clip = fr.clip(a[0])
sim = CardSim(a[1], open(a[2], "rb").read())
X0, Y0, W = sim.x0, sim.y0, 1366
sc = Scene.load(clip.map_id)
dev = sc.dev
ui = np.ones((PLAY_H, W), bool)
ui[0:235, 0:275] = False
ui[45:72, 1138:1366] = False
ui[618:700, 930:1090] = False
ui[:, 1364:] = False
ui_t = torch.from_numpy(ui).to(dev)
T = (2, 4, 8, 12, 16, 20, 24, 32, 48)
BINS = (0, 4, 16, 48, 96, 256)
H = {k: np.zeros((len(BINS) - 1, 256), np.int64) for k in ["native"] + [f"sim x{s:g}" for s in SCALES]}
oy8, ox8 = (-Y0) % 8, (-X0) % 8
h8, w8 = (PLAY_H - oy8) // 8, (W - ox8) // 8
base_qt = list(sim.qt)
C, n = None, 0
for num, name, t in clip.frames(every=EVERY):
    im = clip.read(name)
    if im is None or im.shape[:2] != (768, W):
        continue
    f = torch.from_numpy(np.ascontiguousarray(im[:PLAY_H])).to(dev)
    reg = sc.locate(f, C_guess=C, tol=4, mask=ui_t, wide=48, min_share=0.3) if C is not None else None
    if reg is None:
        reg = brute(sc, f, ui_t, 4)
        if reg is None or reg[1] < 0.3:
            C = None
            continue
        reg = sc.register(f, reg[0], 12, 4, mask=ui_t) or reg
    C = reg[0]
    exp, known = sc.expected(C, w=W, h=PLAY_H)
    exp, known = exp.cpu().numpy(), known.cpu().numpy() & ui
    e = np.clip(exp @ sim.w + sim.d, 0, 255)
    y_in = sim.brightness(im)
    yn = y_in[:PLAY_H].astype(np.float32)
    far = (np.abs(yn - e) > 40) & known
    far_t = torch.from_numpy(far)[None, None].float()
    grown = torch.nn.functional.max_pool2d(1 - torch.nn.functional.max_pool2d(1 - far_t, 3, 1, 1), 25, 1, 12)[0, 0].numpy() > 0
    clean = known & ~grown
    eb = e[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8)
    rng = np.repeat(np.repeat(eb.max(axis=(1, 3)) - eb.min(axis=(1, 3)), 8, 0), 8, 1)
    allc = np.repeat(np.repeat(clean[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8).all(axis=(1, 3)), 8, 0), 8, 1)
    imgs = [("native", yn)]
    for s in SCALES:
        sim.qt = [int(min(255, max(1, round(q * s)))) for q in base_qt]
        imgs.append((f"sim x{s:g}", sim.through(y_in)[:PLAY_H].astype(np.float32)))
    for nm, img in imgs:
        er = np.clip(np.round(np.abs(img - e)), 0, 255).astype(int)[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8]
        for b in range(len(BINS) - 1):
            s_ = allc & (rng >= BINS[b]) & (rng < BINS[b + 1])
            H[nm][b] += np.bincount(er[s_], minlength=256)
    n += 1
print("clip", clip.name, "map", clip.map_id, "frames", n)
for b in list(range(len(BINS) - 1)) + [None]:
    for nm in H:
        h = H[nm][b] if b is not None else H[nm].sum(0)
        c = np.cumsum(h) / max(1, h.sum())
        lab = f"range {BINS[b]}-{BINS[b + 1] - 1}" if b is not None else "all blocks"
        mean = (h * np.arange(256)).sum() / max(1, h.sum())
        print(f"{lab:14s} {nm:9s} n {h.sum():>11,d}  mean {mean:5.2f}  within " + "  ".join(f"{t}: {100 * c[t]:.1f}%" for t in T)
              + f"  | 99 % within {int(np.searchsorted(c, 0.99))}")
