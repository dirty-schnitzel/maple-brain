"""Measurement 9 (PLAN-card-perception.md): the card's mob search (cardperc.py) on REAL card frames, drawn for a look by
eye (and for by-eye labels), with its ms.

    exp_mobs_card.py card.mkv INDEX.npy calib.json out_dir cams_START.json [cams ...] [--every N] [key=value ...]

Per sampled frame (cameras of exp_track.py): the window's Y plane -> expected brightness -> mobs; a PNG of the colour
frame with every mob found (box, kind, pose, SEEN share) and found.json. Prints the ms per stage.
"""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardjpeg as cj  # noqa: E402
from cardperc import CardMobs, MobCfg  # noqa: E402
from cardscene import Calib, card_expected, grey_scene  # noqa: E402
from footage import Footage  # noqa: E402
from maplebrain.perception.fit import Fitter  # noqa: E402
from maplebrain.scene import PLAY_H, Scene  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 300
if "--every" in a:
    del a[a.index("--every"):a.index("--every") + 2]
cfg = MobCfg()
for kv in [x for x in a if "=" in x]:
    k_, v_ = kv.split("=")
    setattr(cfg, k_, type(getattr(cfg, k_))(v_))
a = [x for x in a if "=" not in x]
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
kits, rows, ms = {}, [], []
names = {}
for cf in cam_files:
    for i, m, cx, cy, _ in json.load(open(cf, encoding="utf-8"))[::EVERY]:
        if m is None:
            continue
        if m not in kits:
            sc = Scene.load(m)
            kits[m] = (grey_scene(m, cal), CardMobs(cal, m, ASSETS, sc.dev, torch, fitter=Fitter(sc, m, ASSETS), cfg=cfg))
            for p in kits[m][1].poses:
                names.setdefault(p.type, json.loads((ASSETS / "mobs" / str(p.type) / "mob.json").read_text(encoding="utf-8"))["name"])
        gs, cm = kits[m]
        dev = gs.dev
        jp = foot[i]
        Y = torch.from_numpy(np.ascontiguousarray(crop.grey(jp)[:PLAY_H])).to(dev).float()
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        E, known = card_expected(gs, cal, (cx, cy))
        valid = known & torch.from_numpy(ui).to(dev)
        torch.cuda.synchronize()
        t1 = time.perf_counter()
        mobs = cm.find(Y, E, valid, (cx, cy))
        torch.cuda.synchronize()
        ms.append([1000 * (t1 - t0), 1000 * (time.perf_counter() - t1)] + [cm.ms[k] for k in ("stage1", "place", "stage2", "pick")]
                  + [cm.n.get("places", 0), cm.n.get("cands", 0), cm.G])
        rows.append({"frame": i, "map": m, "C": [cx, cy], "mobs": mobs})
        v = cv2.imdecode(np.frombuffer(jp, np.uint8), cv2.IMREAD_COLOR)[Y0:Y0 + PLAY_H, X0:X0 + W].copy()
        for mb in mobs:
            x, y = mb["feet"]
            col = (0, 255, 0) if mb["seen"] >= 0.8 else (0, 200, 255)
            cv2.rectangle(v, (x - 22, y - 34), (x + 22, y), col, 1)
            cv2.putText(v, f"{names[mb['type']]} {mb['pose']} {mb['seen']:.2f}", (x - 40, y + 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, 1)
        cv2.putText(v, f"frame {i}  map {m}  mobs {len(mobs)}", (300, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.imwrite(str(out / f"mobs_{i}.png"), v)
json.dump(rows, open(out / "found.json", "w", encoding="utf-8"))
m_ = np.array(ms)
print("frames", len(rows), "mobs found", sum(len(r["mobs"]) for r in rows), "SEEN share of the found: min",
      min((mb["seen"] for r in rows for mb in r["mobs"]), default=0), "median", float(np.median([mb["seen"] for r in rows for mb in r["mobs"]] or [0])))
for mp in sorted(kits):
    s_ = m_[[r["map"] == mp for r in rows]]
    print(f"map {mp} ({int(s_[0, 8])} poses, {len(s_)} frames): " + ", ".join(
        f"{nm} {np.median(s_[:, j]):.2f} (p95 {np.percentile(s_[:, j], 95):.2f})" for j, nm in enumerate(("expected", "mob search", "stage 1", "place", "stage 2", "pick")))
        + f" ms; places median {np.median(s_[:, 6]):.0f} max {s_[:, 6].max():.0f}; candidates median {np.median(s_[:, 7]):.0f}")
