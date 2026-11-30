"""Measurement 3 (PLAN-card-perception.md): the scene camera on the card's brightness plane, and the scene error with
that camera.

    exp_cam.py card.mkv INDEX.npy grey_fit.json out_dir [every] [tol]

Every `every`-th frame: the camera (the grey scene, cardscene.py; the last camera as the guess, a whole-map search
when there is none), the share of landmarks matching at the right offset and at the best wrong one for several
tolerances, then the per-pixel error |Y - expected| on known scenery outside what the frame's own unexplained blobs
cover (so mobs, players and effects are not counted as "scenery error"), by the expected picture's range inside the
pixel's 8x8 block. Refits the brightness weights on these cameras (grey_fit2.json) and writes cams.json.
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
from cardscene import brute, grey_scene, y3  # noqa: E402
from footage import Footage  # noqa: E402
from maplebrain.scene import PLAY_H, Scene  # noqa: E402

video, index, fit_json, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
EVERY = int(sys.argv[5]) if len(sys.argv) > 5 else 40
TOL = int(sys.argv[6]) if len(sys.argv) > 6 else 16
out.mkdir(parents=True, exist_ok=True)
fit = json.load(open(fit_json, encoding="utf-8"))
wv, d0 = np.array(fit["w_bgr"], np.float32), fit["d"]
X0, Y0, W = fit["x0"], fit["y0"], 1366
MAPS = (50, 1000)
foot = Footage(video, index)
crop = cj.Cropper(cj.Layout(foot[0]), X0, Y0, W, 768, bands=6)
gs = {m: grey_scene(m, wv, d0) for m in MAPS}
cs = {m: Scene.load(m) for m in MAPS}                 # the colour scenes: only for the refit
dev = gs[MAPS[0]].dev
ui = np.ones((PLAY_H, W), bool)
ui[0:235, 0:275] = False
ui[45:72, 1138:1366] = False
ui[618:700, 930:1090] = False
ui[:, 1364:] = False
ui_t = torch.from_numpy(ui).to(dev)
TOLS = (6, 8, 12, 16, 24, 32)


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


rows, state = [], {"map": None, "C": None}
T = (4, 8, 12, 16, 20, 24, 32, 48)
BINS = (0, 4, 16, 48, 96, 256)
H_all, H_bin = np.zeros(256, np.int64), np.zeros((len(BINS) - 1, 256), np.int64)
H_near = np.zeros(256, np.int64)
oy8, ox8 = (-Y0) % 8, (-X0) % 8
h8, w8 = (PLAY_H - oy8) // 8, (W - ox8) // 8
oy, ox = (-Y0) % 8, (-X0) % 16
hh, ww = (PLAY_H - oy) // 8, (W - ox) // 16
P, Q = [], []
t_start = time.perf_counter()
for i in range(60, len(foot), EVERY):
    y = crop.grey(foot[i])[:PLAY_H]
    f = y3(y, torch, dev)
    reg = None
    if state["map"] is not None:
        reg = gs[state["map"]].locate(f, C_guess=state["C"], tol=TOL, mask=ui_t, wide=48, min_share=0.3)
    if reg is None:
        cands = [(m, brute(gs[m], f, ui_t, TOL)) for m in MAPS]
        cands = [(m, r) for m, r in cands if r is not None]
        if cands:
            m, r = max(cands, key=lambda c: c[1][1])
            if r[1] >= 0.3:
                state["map"], reg = m, r
    if reg is None:
        rows.append({"frame": i, "map": None})
        state["C"] = None
        continue
    m = state["map"]
    reg = gs[m].register(f, reg[0], 12, TOL, mask=ui_t) or reg      # a wide look's camera (400 landmarks) looked at again
    C = reg[0]
    state["C"] = C
    row = {"frame": i, "map": m, "C": list(C), "share": round(reg[1], 3), "marks": reg[2]}
    for tol in TOLS:
        om = okmap(gs[m], f, C, tol)
        r = 12
        right = float(om[r, r])
        o2 = om.clone()
        o2[r - 1:r + 2, r - 1:r + 2] = 0
        row[f"lock{tol}"] = [round(right, 3), round(float(o2.max()), 3), bool(int(om.argmax()) == r * 25 + r)]
    rows.append(row)
    # the scene error: known scenery, away from the frame's unexplained blobs (tol 40, grown 25 px: mobs and players)
    exp3, known = gs[m].expected(C, w=W, h=PLAY_H)
    e = exp3[..., 0]
    yt = f[..., 0].float()
    err = (yt - e).abs()
    k = known & ui_t
    far = ((err > 40) & k).float()[None, None]
    core = 1 - torch.nn.functional.max_pool2d(1 - far, 3, 1, 1)
    blob = torch.nn.functional.max_pool2d(core, 25, 1, 12)[0, 0] > 0
    clean = k & ~blob
    en = err.round().clamp(0, 255).long()
    H_all += torch.bincount(en[clean], minlength=256).cpu().numpy()
    near = k & blob & ~(torch.nn.functional.max_pool2d(core, 9, 1, 4)[0, 0] > 0)    # the ring 5-12 px around a blob
    H_near += torch.bincount(en[near], minlength=256).cpu().numpy()
    eb = e[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8].reshape(h8, 8, w8, 8)
    rng = (eb.amax(dim=(1, 3)) - eb.amin(dim=(1, 3))).repeat_interleave(8, 0).repeat_interleave(8, 1)
    cl = clean[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8]
    allc = cl.reshape(h8, 8, w8, 8).all(dim=3).all(dim=1).repeat_interleave(8, 0).repeat_interleave(8, 1)
    er = en[oy8:oy8 + h8 * 8, ox8:ox8 + w8 * 8]
    for b in range(len(BINS) - 1):
        s = allc & (rng >= BINS[b]) & (rng < BINS[b + 1])
        H_bin[b] += torch.bincount(er[s], minlength=256).cpu().numpy()
    # the refit's samples: 16x8 block means of blocks all clean
    if len(rows) % 4 == 0:
        ce, _ = cs[m].expected(C, w=W, h=PLAY_H)
        bm = ce[oy:oy + hh * 8, ox:ox + ww * 16].reshape(hh, 8, ww, 16, 3).mean(dim=(1, 3))
        ym = yt[oy:oy + hh * 8, ox:ox + ww * 16].reshape(hh, 8, ww, 16).mean(dim=(1, 3))
        ok = clean[oy:oy + hh * 8, ox:ox + ww * 16].reshape(hh, 8, ww, 16).all(dim=3).all(dim=1)
        P.append(bm[ok].cpu().numpy())
        Q.append(ym[ok].cpu().numpy())
    if len(rows) % 100 == 0:
        print(i, m, C, row["share"], row["lock8"], row["lock16"], f"{time.perf_counter() - t_start:.0f}s", flush=True)

json.dump(rows, open(out / "cams.json", "w", encoding="utf-8"))
found = [r for r in rows if r["map"]]
print(f"\nframes {len(rows)}, camera found {len(found)} ({ {m: sum(1 for r in found if r['map'] == m) for m in MAPS} }), "
      f"not found: {[r['frame'] for r in rows if not r['map']][:30]}")
for tol in TOLS:
    a = np.array([r[f"lock{tol}"][:2] for r in found])
    agree = np.mean([r[f"lock{tol}"][2] for r in found])
    print(f"tolerance {tol:2d}: right offset share p5 {np.percentile(a[:, 0], 5):.3f} median {np.median(a[:, 0]):.3f} min {a[:, 0].min():.3f} | "
          f"best wrong offset median {np.median(a[:, 1]):.3f} p95 {np.percentile(a[:, 1], 95):.3f} max {a[:, 1].max():.3f} | "
          f"right offset wins {100 * agree:.1f}% | smallest margin {np.min(a[:, 0] - a[:, 1]):.3f}")


def line(name, h):
    c = np.cumsum(h) / max(1, h.sum())
    p = [int(np.searchsorted(c, q)) for q in (0.99, 0.995, 0.999)]
    print(f"{name:44s} n {h.sum():>13,d}  within " + "  ".join(f"{t}: {100 * c[t]:.1f}%" for t in T) + f"   | 99 / 99.5 / 99.9 % within {p}")


print()
line("known scenery away from unexplained blobs", H_all)
line("the ring 5-12 px around an unexplained blob", H_near)
for b in range(len(BINS) - 1):
    line(f"  block all scenery, range {BINS[b]}-{BINS[b + 1] - 1}", H_bin[b])
P, Q = np.concatenate(P), np.concatenate(Q)
A = np.hstack([P, np.ones((len(P), 1), np.float32)])
coef, *_ = np.linalg.lstsq(A, Q, rcond=None)
print(f"\nrefit on {len(P):,} blocks: Y = {coef[0]:.4f} B + {coef[1]:.4f} G + {coef[2]:.4f} R + {coef[3]:.2f}; block-mean residual RMS "
      f"{np.sqrt(((Q - A @ coef) ** 2).mean()):.2f} (the first fit on the same blocks: {np.sqrt(((Q - P @ wv - d0) ** 2).mean()):.2f})")
json.dump({"w_bgr": [float(v) for v in coef[:3]], "d": float(coef[3]), "x0": X0, "y0": Y0}, open(out / "grey_fit2.json", "w", encoding="utf-8"))
np.savez(out / "cam_hist.npz", all=H_all, near=H_near, bins=H_bin, edges=np.array(BINS))
