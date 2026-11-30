"""Measurement 12 (PLAN-card-perception.md): do resting drops stand out on the card's picture without knowing the item?

    exp_drops.py card.mkv INDEX.npy calib.json out_dir cams_START.json [cams ...] [--every N]

A candidate = a blob of pixels the scene does not explain (|Y - E| > d_tol, 3x3 cores grown 5x5), 12-46 px wide and
high, at least 100 px, not on a mob the card's finder found, and at the same place ON THE MAP (within 4 px sideways,
8 px up / down: a resting drop bobs) half a second later. One sheet of crops for a look by eye; counts per frame.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardjpeg as cj  # noqa: E402
from cardperc import CardMobs  # noqa: E402
from cardscene import Calib, card_expected, grey_scene  # noqa: E402
from footage import Footage  # noqa: E402
from maplebrain.perception.fit import Fitter  # noqa: E402
from maplebrain.scene import PLAY_H, Scene  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 240
if "--every" in a:
    del a[a.index("--every"):a.index("--every") + 2]
video, index, cal_json, out, cam_files = a[0], a[1], a[2], Path(a[3]), a[4:]
out.mkdir(parents=True, exist_ok=True)
cal = Calib(cal_json)
X0, Y0, W = cal.x0, cal.y0, 1366
ASSETS = ROOT / "assets" / "mcw"
foot = Footage(video, index)
crop = cj.Cropper(cj.Layout(foot[0]), X0, Y0, W, 768, bands=6)
ui = np.ones((PLAY_H, W), bool)
ui[0:235, 0:275] = False
ui[45:72, 1138:1366] = False
ui[618:700, 930:1090] = False
ui[:, 1364:] = False
F = torch.nn.functional
kits = {}


def blobs(i, m, C):
    gs, cm = kits[m]
    Y = torch.from_numpy(np.ascontiguousarray(crop.grey(foot[i])[:PLAY_H])).to(gs.dev).float()
    E, known = card_expected(gs, cal, C)
    valid = known & torch.from_numpy(ui).to(gs.dev)
    bad = (valid & ((Y - E).abs() > 20)).float()[None, None]
    core = 1 - F.max_pool2d(1 - bad, 3, 1, 1)
    blob = (F.max_pool2d(core, 5, 1, 2)[0, 0] > 0).to(torch.uint8).cpu().numpy()
    n, _, st, _ = cv2.connectedComponentsWithStats(blob, connectivity=8)
    mobs = cm.find(Y, E, valid, C)
    out_ = []
    for x, y, w, h, area in st[1:]:
        if 12 <= w <= 46 and 12 <= h <= 46 and area >= 100 and not any(abs(mb["feet"][0] - (x + w / 2)) < 30 and -50 < mb["feet"][1] - (y + h) < 20 for mb in mobs):
            out_.append((int(x), int(y), int(w), int(h), int(area)))
    return out_, len(st) - 1


tiles, per_frame, n_blobs = [], [], []
for cf in cam_files:
    cams = json.load(open(cf, encoding="utf-8"))
    for k in range(0, len(cams) - 31, EVERY):
        i, m, cx, cy, _ = cams[k]
        i2, m2, cx2, cy2, _ = cams[k + 30]
        if m is None or m2 != m:
            continue
        if m not in kits:
            sc = Scene.load(m)
            kits[m] = (grey_scene(m, cal), CardMobs(cal, m, ASSETS, sc.dev, torch, fitter=Fitter(sc, m, ASSETS)))
        b1, nb = blobs(i, m, (cx, cy))
        b2, _ = blobs(i2, m, (cx2, cy2))
        n_blobs.append(nb)
        keep = [b for b in b1 if any(abs((b[0] + b[2] / 2 + cx) - (c[0] + c[2] / 2 + cx2)) <= 4 and abs((b[1] + b[3] + cy) - (c[1] + c[3] + cy2)) <= 8 for c in b2)]
        per_frame.append(len(keep))
        if keep:
            im = cv2.imdecode(np.frombuffer(foot[i], np.uint8), cv2.IMREAD_COLOR)[Y0:Y0 + PLAY_H, X0:X0 + W]
            im = cv2.copyMakeBorder(im, 60, 60, 60, 60, cv2.BORDER_CONSTANT)
            for x, y, w, h, area in keep:
                t = im[y + h // 2 + 60 - 40:y + h // 2 + 60 + 40, x + w // 2 + 60 - 50:x + w // 2 + 60 + 50].copy()
                cv2.rectangle(t, (50 - w // 2, 40 - h // 2), (50 + w // 2, 40 + h // 2), (0, 255, 255), 1)
                cv2.putText(t, f"{i} {w}x{h}", (2, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 255, 255), 1)
                tiles.append(t)
cols = 12
rows = max(1, -(-len(tiles) // cols))
sheet = np.zeros((rows * 80, cols * 100, 3), np.uint8)
for j, t in enumerate(tiles):
    sheet[(j // cols) * 80:(j // cols + 1) * 80, (j % cols) * 100:(j % cols + 1) * 100] = t
cv2.imwrite(str(out / "drops_sheet.png"), sheet)
pf = np.array(per_frame)
print(f"frame pairs {len(pf)}; unexplained blobs a frame (all sizes): median {np.median(n_blobs):.0f}; drop candidates a frame: median {np.median(pf):.0f}, "
      f"max {pf.max()}, total {pf.sum()}; frames with none: {int((pf == 0).sum())}; sheet: {out / 'drops_sheet.png'} ({len(tiles)} crops)")
