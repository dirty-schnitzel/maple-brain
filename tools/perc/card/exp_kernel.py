"""Measurement 6 (PLAN-card-perception.md): does the card filter the picture before coding it?

    exp_kernel.py card.mkv INDEX.npy grey_fit.json out_dir cams_START.json [cams ...] [--every N]

Least squares: the card's Y at a pixel from the expected brightness in the 5x5 pixels around it (+ a constant), on
clean scenery (as exp_sim.py). Reports the kernel and the error of the frame against (a) the expected brightness,
(b) the expected brightness through the kernel, (c) through a 1x3 / 3x1 kernel only. Writes kernel.npy.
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
from maplebrain.scene import PLAY_H, Scene  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 150
if "--every" in a:
    del a[a.index("--every"):a.index("--every") + 2]
video, index, fit_json, out, cam_files = a[0], a[1], a[2], Path(a[3]), a[4:]
out.mkdir(parents=True, exist_ok=True)
fit = json.load(open(fit_json, encoding="utf-8"))
wv, d0 = np.array(fit["w_bgr"], np.float32), fit["d"]
X0, Y0, W = fit["x0"], fit["y0"], 1366
foot = Footage(video, index)
crop = cj.Cropper(cj.Layout(foot[0]), X0, Y0, W, 768, bands=6)
scenes = {}
ui = np.ones((PLAY_H, W), bool)
ui[0:235, 0:275] = False
ui[45:72, 1138:1366] = False
ui[618:700, 930:1090] = False
ui[:, 1364:] = False
R = 2
K = 2 * R + 1
AtA = np.zeros((K * K + 1, K * K + 1))
Atb = np.zeros(K * K + 1)
keep = []
for cf in cam_files:
    for i, m, cx, cy, _ in json.load(open(cf, encoding="utf-8"))[::EVERY]:
        if m is None:
            continue
        sc = scenes.setdefault(m, Scene.load(m))
        exp, known = sc.expected((cx, cy), w=W, h=PLAY_H)
        e = np.clip(exp.cpu().numpy() @ wv + d0, 0, 255).astype(np.float64)
        known = known.cpu().numpy() & ui
        y = crop.grey(foot[i])[:PLAY_H].astype(np.float64)
        far = (np.abs(y - e) > 40) & known
        ft = torch.from_numpy(far)[None, None].float()
        grown = torch.nn.functional.max_pool2d(1 - torch.nn.functional.max_pool2d(1 - ft, 3, 1, 1), 25, 1, 12)[0, 0].numpy() > 0
        clean = known & ~grown
        ct = torch.from_numpy(clean)[None, None].float()
        inner = (1 - torch.nn.functional.max_pool2d(1 - ct, K, 1, R))[0, 0].numpy() > 0   # the whole 5x5 is clean
        inner[:R] = inner[-R:] = False
        inner[:, :R] = inner[:, -R:] = False
        ys, xs = np.nonzero(inner)
        pick = np.random.default_rng(i).choice(len(ys), min(len(ys), 120_000), replace=False)
        ys, xs = ys[pick], xs[pick]
        A = np.stack([e[ys + dy, xs + dx] for dy in range(-R, R + 1) for dx in range(-R, R + 1)] + [np.ones(len(ys))], axis=1)
        b = y[ys, xs]
        AtA += A.T @ A
        Atb += A.T @ b
        keep.append((A, b))
coef = np.linalg.solve(AtA, Atb)
ker = coef[:-1].reshape(K, K)
np.set_printoptions(precision=4, suppress=True, linewidth=150)
print("frames", len(keep), "samples", sum(len(b) for _, b in keep))
print("kernel (rows = dy -2..2, columns = dx -2..2), sum", round(float(ker.sum()), 4), "constant", round(float(coef[-1]), 3))
print(ker)
np.save(out / "kernel.npy", coef)
A = np.concatenate([k[0] for k in keep])
b = np.concatenate([k[1] for k in keep])
c0 = K * K // 2


def report(name, pred):
    err = np.abs(b - pred)
    print(f"{name:46s} mean {err.mean():5.2f}  RMS {np.sqrt((err ** 2).mean()):5.2f}  within 8: {100 * (err <= 8).mean():.1f}%  16: {100 * (err <= 16).mean():.1f}%  "
          f"24: {100 * (err <= 24).mean():.1f}%  99 % within {np.percentile(err, 99):.0f}")


report("the expected brightness as it is", A[:, c0])
report("through the 5x5 kernel", A @ coef)
for nm, idx in (("1x3 (horizontal)", [c0 - 1, c0, c0 + 1]), ("3x1 (vertical)", [c0 - K, c0, c0 + K]),
                ("3x3", [c0 + dy * K + dx for dy in (-1, 0, 1) for dx in (-1, 0, 1)]),
                ("1x5 (horizontal)", [c0 - 2, c0 - 1, c0, c0 + 1, c0 + 2])):
    As = np.hstack([A[:, idx], np.ones((len(A), 1))])
    cs, *_ = np.linalg.lstsq(As, b, rcond=None)
    report(f"through a {nm} kernel {np.round(cs[:-1], 3).tolist()}", As @ cs)
    if nm == "3x3":                                   # the calibration the next measurements use
        json.dump({"w_bgr": [float(v) for v in wv], "d": float(d0), "x0": X0, "y0": Y0,
                   "k3": cs[:-1].reshape(3, 3).tolist(), "k0": float(cs[-1])}, open(out / "calib.json", "w", encoding="utf-8"), indent=1)
