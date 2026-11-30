"""Measurement 7 (PLAN-card-perception.md): with the card's filter known, what the camera and the difference to the
scene look like - pre-filtered scene pictures against a filter over the composed picture, one tolerance against one per
pixel.

    exp_tol.py card.mkv INDEX.npy calib.json cams_START.json [cams ...] [--every N]

On each sampled frame (cameras of exp_track.py), for the expected brightness (a) unfiltered, (b) from pre-filtered
pictures, (c) composed then filtered:
  - the error on clean scenery (8x8 blocks all scenery, away from the frame's own unexplained blobs);
  - the landmarks' share at the camera and at the best offset 2+ px away (b only: the camera's own scene);
  - for (c): the "scene does not explain it" pixels and their 3x3 cores per frame on clean scenery (false cores =
    what a mob search would have to look at for nothing), for one tolerance T and for a tolerance per pixel
    T(px) = a + b x (range of the expected brightness inside the pixel's 8x8 block).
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
from cardscene import Calib, card_expected, grey_scene  # noqa: E402
from footage import Footage  # noqa: E402
from maplebrain.scene import PLAY_H  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 60
if "--every" in a:
    del a[a.index("--every"):a.index("--every") + 2]
video, index, cal_json, cam_files = a[0], a[1], a[2], a[3:]
cal = Calib(cal_json)
X0, Y0, W = cal.x0, cal.y0, 1366
foot = Footage(video, index)
crop = cj.Cropper(cj.Layout(foot[0]), X0, Y0, W, 768, bands=6)
plain, pre = {}, {}
F = torch.nn.functional
ui = np.ones((PLAY_H, W), bool)
ui[0:235, 0:275] = False
ui[45:72, 1138:1366] = False
ui[618:700, 930:1090] = False
ui[:, 1364:] = False
T = (4, 8, 12, 16, 20, 24, 32)
H = {k: np.zeros(256, np.int64) for k in ("a unfiltered", "b pre-filtered pictures", "c composed, then filtered")}
oy8, ox8 = (-Y0) % 8, (-X0) % 8
h8, w8 = (PLAY_H - oy8) // 8, (W - ox8) // 8
ONE = (12, 16, 20, 24)
PER = ((6, 0.10), (6, 0.15), (8, 0.10), (8, 0.15), (10, 0.10))
stat = {("one", t): [] for t in ONE} | {("per", p): [] for p in PER}
lock = []
n = 0
for cf in cam_files:
    for i, m, cx, cy, _ in json.load(open(cf, encoding="utf-8"))[::EVERY]:
        if m is None:
            continue
        if m not in plain:
            plain[m], pre[m] = grey_scene(m, cal), grey_scene(m, cal, filtered=True)
        dev = plain[m].dev
        ui_t = torch.from_numpy(ui).to(dev)
        C = (cx, cy)
        y = torch.from_numpy(np.ascontiguousarray(crop.grey(foot[i])[:PLAY_H])).to(dev)
        yf = y.float()
        ea3, known = plain[m].expected(C)
        ea = ea3[..., 0]
        eb = pre[m].expected(C)[0][..., 0]
        ec, _ = card_expected(plain[m], cal, C)
        k = known & ui_t
        far = ((yf - ec).abs() > 40) & k
        core = 1 - F.max_pool2d(1 - far.float()[None, None], 3, 1, 1)
        grown = F.max_pool2d(core, 25, 1, 12)[0, 0] > 0
        clean = k & ~grown
        blk = clean[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8).all(dim=3).all(dim=1)
        allc = torch.zeros_like(clean)
        allc[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8] = blk.repeat_interleave(8, 0).repeat_interleave(8, 1)
        for name, e in zip(H, (ea, eb, ec)):
            H[name] += torch.bincount((yf - e).abs().round().clamp(0, 255).long()[allc], minlength=256).cpu().numpy()
        # the camera's landmarks on the pre-filtered scene
        f3 = y[..., None].expand(-1, -1, 3)
        r = 12
        pts, col = pre[m].marks(C, W, PLAY_H)
        sx, sy = pts[:, 0] - C[0], pts[:, 1] - C[1]
        ins = (sx >= r) & (sx < W - r) & (sy >= r) & (sy < PLAY_H - r) & ui_t[sy.clamp(0, PLAY_H - 1), sx.clamp(0, W - 1)]
        sx, sy, col = sx[ins], sy[ins], col[ins]
        dd = torch.arange(-r, r + 1, device=dev)
        yy = (sy[:, None, None] - dd[None, :, None]).expand(-1, -1, len(dd))
        xx = (sx[:, None, None] - dd[None, None, :]).expand(-1, len(dd), -1)
        row = []
        for tol in (8, 12, 16):
            om = ((f3[yy, xx].float() - col[:, None, None, :]).abs().amax(dim=3) <= tol).float().mean(dim=0)
            o2 = om.clone()
            o2[r - 1:r + 2, r - 1:r + 2] = 0
            row += [float(om[r, r]), float(o2.max())]
        lock.append(row)
        # false "unexplained" on clean scenery: one tolerance against one per pixel
        e8 = ec[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8)
        rng = torch.zeros_like(ec)
        rng[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8] = (e8.amax(dim=(1, 3)) - e8.amin(dim=(1, 3))).repeat_interleave(8, 0).repeat_interleave(8, 1)
        err = (yf - ec).abs()
        npx = int(allc.sum())
        for key in stat:
            tolmap = float(key[1]) if key[0] == "one" else key[1][0] + key[1][1] * rng
            bad = (err > tolmap) & allc
            cores = (1 - F.max_pool2d(1 - bad.float()[None, None], 3, 1, 1))[0, 0] > 0
            cores &= allc
            c2 = (1 - F.max_pool2d(1 - bad.float()[None, None], 2, 1, 0))[0, 0] > 0
            stat[key].append((int(bad.sum()) / npx, int(cores.sum()), int(c2.sum())))
        n += 1
print("frames", n)
for name, h in H.items():
    c = np.cumsum(h) / h.sum()
    mean = (h * np.arange(256)).sum() / h.sum()
    print(f"{name:28s} mean {mean:5.2f}  within " + "  ".join(f"{t}: {100 * c[t]:.1f}%" for t in T) + f"  | 99 / 99.9 % within {int(np.searchsorted(c, 0.99))} / {int(np.searchsorted(c, 0.999))}")
lk = np.array(lock)
for j, tol in enumerate((8, 12, 16)):
    print(f"landmarks on the pre-filtered scene, tolerance {tol:2d}: at the camera min {lk[:, 2 * j].min():.3f} median {np.median(lk[:, 2 * j]):.3f} | "
          f"best offset 2+ px away median {np.median(lk[:, 2 * j + 1]):.3f} max {lk[:, 2 * j + 1].max():.3f}")
print("false 'unexplained' on clean scenery (c), per frame: share of pixels | 3x3 cores (pixels) median / p95 / max | 2x2 cores median")
for key, v in stat.items():
    v = np.array(v)
    lab = f"one tolerance {key[1]}" if key[0] == "one" else f"per pixel {key[1][0]} + {key[1][1]} x range"
    print(f"  {lab:30s} {100 * np.median(v[:, 0]):5.2f} %  | {np.median(v[:, 1]):6.0f} / {np.percentile(v[:, 1], 95):6.0f} / {v[:, 1].max():6.0f} | {np.median(v[:, 2]):7.0f}")
