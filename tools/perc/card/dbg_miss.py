"""Why the card's mob search missed labelled mobs (exp_mobs_sim.py's rows.json): for every missed label, stage 2 is
asked directly at the pose and feet today's fit found on the native frame (+-1 px) - would the accept rule have
taken it, and how much of the mob does the card see there against the fit's own SEEN share?

    dbg_miss.py CLIP calib.json one_card_frame.jpg rows.json [key=value ...]

Per label class: missed, of them "stage 2 accepts there" (so stage 1 never proposed it) against "the rule refuses
it", with the refused ones' SEEN / ABSENT shares beside the native fit's.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames as fr  # noqa: E402
from cardperc import CardMobs, MobCfg  # noqa: E402
from cardscene import Calib, card_expected, grey_scene  # noqa: E402
from sim import CardSim  # noqa: E402
from maplebrain.perception import hud  # noqa: E402
from maplebrain.perception.fit import Fitter  # noqa: E402
from maplebrain.scene import PLAY_H, Scene  # noqa: E402

a = sys.argv[1:]
clip = fr.clip(a[0])
cal = Calib(a[1])
sim = CardSim(a[1], open(a[2], "rb").read(), cal=cal)
rows = json.load(open(a[3], encoding="utf-8"))
cfg = MobCfg()
for kv in a[4:]:
    k_, v_ = kv.split("=")
    setattr(cfg, k_, type(getattr(cfg, k_))(v_))
ASSETS = ROOT / "assets" / "mcw"
lab = json.loads(clip.find("labels.json").read_text(encoding="utf-8"))["frames"]
sc = Scene.load(clip.map_id)
dev = sc.dev
gs = grey_scene(clip.map_id, cal)
cm = CardMobs(cal, clip.map_id, ASSETS, dev, torch, fitter=Fitter(sc, clip.map_id, ASSETS), cfg=cfg)
ui = hud.ui_mask((768, 1366), (0, 0, 230, 198))
world = ui[:PLAY_H] > 0
x0, y0, x1, y1 = hud.CHAT_WORLD
world[y0:y1, x0:x1] = True
world_t = torch.from_numpy(world).to(dev)
d = np.arange(-6, 7)
dx, dy = (z.ravel() for z in np.meshgrid(d, d))
by = defaultdict(list)
c = cfg
pose_at = {(p.type, p.pose, p.facing): k for k, p in enumerate(cm.poses)}
d1 = np.arange(-1, 2)
ex, ey = (z.ravel() for z in np.meshgrid(d1, d1))
for r in rows:
    L = lab[r["n"]]["mobs"]
    # what today's fit found on the native frame (the exact pose and feet) and the card did not
    miss = [m for m in r["fit"] if not m["pose"].startswith("die")
            and not any(abs(f["feet"][0] - m["feet"][0]) <= 25 and abs(f["feet"][1] - m["feet"][1]) <= 25 for f in r["card"])]
    if not miss or r["C"] is None:
        continue
    C = tuple(r["C"])
    Y = torch.from_numpy(np.ascontiguousarray(sim.frame(clip.read(fr.name_of(int(r["n"]))))[:PLAY_H])).to(dev).float()
    E, known = card_expected(gs, cal, C)
    valid = known & world_t
    for m in miss:
        fx, fy = m["feet"]
        k = pose_at[(m["type"], m["pose"], m["facing"])]
        inf, seen, absent, _, _ = cm.labels(Y, E, valid, C, np.full(len(ex), k), fx + ex, fy + ey)
        f = lambda v: v.flatten(1).sum(1)                                        # noqa: E731
        cnt = torch.stack([f(inf), f(seen), f(absent)], 1).cpu().numpy()
        ni, nsn, nab = cnt[int((cnt[:, 1] - cnt[:, 2]).argmax())]
        hshare = 0.0
        ok = nsn >= c.min_seen and nsn >= c.seen_min * ni and nab <= c.absent_max * ni
        near = [l for l in L if abs(l["feet"][0] - fx) <= 25 and abs(l["feet"][1] - fy) <= 25]
        cls = (near[0].get("cls") or "clear") if near else "nolabel"
        for cc in ({cls} if cls in ("clear", "nolabel") else set(cls)):
            by[cc].append((ok, nsn / max(1, ni), nab / max(1, ni), hshare, int(nsn), m["seen"]))
NAMES = {"clear": "clear", "p": "player over it", "e": "effect over it", "s": "scenery over it", "u": "under the UI", "d": "dying",
         "x": "at the screen's edge", "h": "hit pose", "f": "fading", "nolabel": "no label near"}
print(f"{'class':22s} missed | stage 2 accepts at the label (stage 1's miss) | refused: median SEEN, ABSENT, -, SEEN px")
for cc, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
    v = np.array(v, float)
    acc, ref = v[v[:, 0] == 1], v[v[:, 0] == 0]
    med = np.median(ref[:, 1:5], axis=0) if len(ref) else [0, 0, 0, 0]
    print(f"{NAMES.get(cc, cc):22s} {len(v):6d} | {len(acc):5d} | {len(ref):5d}: {med[0]:.2f}, {med[1]:.2f}, {med[2]:.2f}, {med[3]:.0f}"
          + (f"; SEEN share quartiles {np.round(np.percentile(ref[:, 1], [25, 50, 75]), 2).tolist()}, the native fit's own {np.round(np.percentile(ref[:, 5], [25, 50, 75]), 2).tolist()}" if len(ref) else "")
          + (f"   (refused with ABSENT over the limit: {int((ref[:, 2] > c.absent_max).sum())}, SEEN under 60 px: {int((ref[:, 4] < c.min_seen).sum())})" if len(ref) else ""))
