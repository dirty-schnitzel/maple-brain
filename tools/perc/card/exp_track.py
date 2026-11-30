"""Measurement 4 (PLAN-card-perception.md): the scene camera on CONSECUTIVE card frames, as the bot would run it, with
the ms of each part.

    exp_track.py card.mkv INDEX.npy grey_fit.json out_dir START N [tol] [min_share]

Per frame: decode (the window's Y plane), upload, the shared SceneCamera on the grey scene (unchanged code, tolerance
`tol`, found = `min_share` of the landmarks; a whole-map search only when it has no camera), the expected scene, the
difference. Every 10th frame: the share at every offset within 12 px (is the camera's offset the best one, by how
much). Writes cams_START.json: [frame, map, Cx, Cy, share] per frame (None when not found).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardjpeg as cj  # noqa: E402
from cardscene import brute, grey_scene  # noqa: E402
from footage import Footage  # noqa: E402
from maplebrain.scene import PLAY_H, SceneCamera  # noqa: E402

video, index, fit_json, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
START, N = int(sys.argv[5]), int(sys.argv[6])
TOL = int(sys.argv[7]) if len(sys.argv) > 7 else 16
MIN_SHARE = float(sys.argv[8]) if len(sys.argv) > 8 else 0.45
out.mkdir(parents=True, exist_ok=True)
fit = json.load(open(fit_json, encoding="utf-8"))
wv, d0 = np.array(fit["w_bgr"], np.float32), fit["d"]
X0, Y0, W = fit["x0"], fit["y0"], 1366
MAPS = (50, 1000)
foot = Footage(video, index)
crop = cj.Cropper(cj.Layout(foot[0]), X0, Y0, W, 768, bands=6)
gs = {m: grey_scene(m, wv, d0) for m in MAPS}
dev = gs[MAPS[0]].dev
ui = np.ones((768, W), np.uint8)
ui[0:235, 0:275] = 0
ui[45:72, 1138:1366] = 0
ui[618:700, 930:1090] = 0
ui[:, 1364:] = 0
ui_t = torch.from_numpy(ui[:PLAY_H] > 0).to(dev)


def okmap(sc, f, C, tol, radius=12):
    pts, col = sc.marks(C, W, PLAY_H)
    sx, sy = pts[:, 0] - C[0], pts[:, 1] - C[1]
    inside = (sx >= radius) & (sx < W - radius) & (sy >= radius) & (sy < PLAY_H - radius)
    inside &= ui_t[sy.clamp(0, PLAY_H - 1), sx.clamp(0, W - 1)]
    sx, sy, col = sx[inside], sy[inside], col[inside]
    dd = torch.arange(-radius, radius + 1, device=dev)
    yy = (sy[:, None, None] - dd[None, :, None]).expand(-1, -1, len(dd))
    xx = (sx[:, None, None] - dd[None, None, :]).expand(-1, len(dd), -1)
    return ((f[yy, xx].float() - col[:, None, None, :]).abs().amax(dim=3) <= tol).float().mean(dim=0)


cams = {}
cur = None                        # (map, SceneCamera)
rows, parts, checks = [], {k: [] for k in ("decode", "upload", "camera", "expected", "diff")}, []
lost_runs, brutes, steps = [], 0, []
sync = torch.cuda.synchronize
prev_C = None
for n in range(N):
    i = START + n
    jp = foot[i]
    t0 = time.perf_counter()
    y = crop.grey(jp)
    t1 = time.perf_counter()
    f = torch.from_numpy(np.ascontiguousarray(y[:PLAY_H])).to(dev)[..., None].expand(-1, -1, 3)
    sync()
    t2 = time.perf_counter()
    C = cur[1].update(f, mask=ui) if cur is not None else None
    sync()
    t3 = time.perf_counter()
    if C is None:                                     # no camera: every map searched whole (not in the tick's timing)
        brutes += 1
        best = None
        for m in MAPS:
            r = brute(gs[m], f, ui_t, TOL)
            if r is not None and r[1] >= MIN_SHARE and (best is None or r[1] > best[1][1]):
                best = (m, r)
        if best is not None:
            cam = SceneCamera(gs[best[0]], tol=TOL, min_share=MIN_SHARE)
            cam.C = best[1][0]
            C = cam.update(f, mask=ui)
            cur = (best[0], cam) if C is not None else None
        t3 = time.perf_counter()
    if C is None:
        rows.append([i, None, None, None, None])
        prev_C = None
        continue
    sc = cur[1].scene
    t4 = time.perf_counter()
    ek = sc.expected(C)
    sync()
    t5 = time.perf_counter()
    blob = sc.diff(f, C, tol=TOL, mask=ui_t, ek=ek)
    t6 = time.perf_counter()
    if n > 20:
        for k, v in zip(parts, (t1 - t0, t2 - t1, t3 - t2, t5 - t4, t6 - t5)):
            parts[k].append(1000 * v)
    rows.append([i, cur[0], C[0], C[1], round(cur[1].share, 3)])
    if prev_C is not None:
        steps.append(max(abs(C[0] - prev_C[0]), abs(C[1] - prev_C[1])))
    prev_C = C
    if n % 10 == 0:
        om = okmap(sc, f, C, TOL)
        r = 12
        o2 = om.clone()
        o2[r - 1:r + 2, r - 1:r + 2] = 0
        iy, ix = divmod(int(om.argmax()), 25)
        checks.append((float(om[r, r]), float(o2.max()), ix - r, iy - r))

json.dump(rows, open(out / f"cams_{START}.json", "w", encoding="utf-8"))
found = [r for r in rows if r[1] is not None]
print(f"frames {START}..{START + N}: camera found on {len(found)} of {len(rows)} ({100 * len(found) / len(rows):.2f} %), whole-map searches {brutes}, "
      f"maps {sorted({r[1] for r in found})}")
miss = [r[0] for r in rows if r[1] is None]
if miss:
    runs, a = [], miss[0]
    for p, q in zip(miss, miss[1:] + [None]):
        if q != p + 1:
            runs.append((a, p - a + 1))
            a = q
    print("  not found (first frame, frames in a row):", runs[:20])
sh = np.array([r[4] for r in found])
print(f"  share of landmarks at the camera: min {sh.min():.3f} p1 {np.percentile(sh, 1):.3f} p5 {np.percentile(sh, 5):.3f} median {np.median(sh):.3f}")
st = np.array(steps)
print(f"  camera step per frame: moving in {int((st > 0).sum())} frames, p99 {np.percentile(st, 99):.0f} px, max {st.max():.0f} px; steps over 12 px: {int((st > 12).sum())}")
ck = np.array(checks)
off = np.abs(ck[:, 2:]).max(axis=1)
print(f"  checked {len(ck)} frames: the camera's offset is the best within 12 px in {int((off == 0).sum())}, 1 px off in {int((off == 1).sum())}, "
      f"further in {int((off > 1).sum())}; share right: min {ck[:, 0].min():.3f} p5 {np.percentile(ck[:, 0], 5):.3f}; best offset 2+ px away: "
      f"median {np.median(ck[:, 1]):.3f} p95 {np.percentile(ck[:, 1], 95):.3f} max {ck[:, 1].max():.3f}; smallest margin {np.min(ck[:, 0] - ck[:, 1]):.3f}")
tot = np.zeros(len(parts["decode"]))
for k, v in parts.items():
    v = np.array(v)
    tot += v
    print(f"  {k:9s} median {np.median(v):5.2f}  p95 {np.percentile(v, 95):5.2f}  max {v.max():6.2f} ms")
print(f"  {'sum':9s} median {np.median(tot):5.2f}  p95 {np.percentile(tot, 95):5.2f}  max {tot.max():6.2f} ms")
