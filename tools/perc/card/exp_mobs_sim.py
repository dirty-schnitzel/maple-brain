"""Measurement 8 (PLAN-card-perception.md): the card's mob search (cardperc.py) on a labelled NATIVE capture put
through the simulated card (sim.py + the card's 3x3 filter), against the by-eye labels - beside today's fit on the
same frames as captured.

    exp_mobs_sim.py CLIP calib.json one_card_frame.jpg out_dir [--n N] [--dump]

Per labelled frame: the native frame -> the card's brightness plane -> the camera on the grey scene (near the labels'
camera) -> mobs. A found mob matches a labelled one within 25 px (x and y), each once, closest first (label_eval.py's
rule); an unmatched one near an "unsure" spot is not counted. Reported per label class: found, found with the right
kind; false mobs; the camera against the native one. Writes rows.json (every frame's mobs, both finders).
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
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
N = int(a[a.index("--n") + 1]) if "--n" in a else 10 ** 9
clip = fr.clip(a[0])
cal = Calib(a[1])
sim = CardSim(a[1], open(a[2], "rb").read(), cal=cal)
out = Path(a[3])
out.mkdir(parents=True, exist_ok=True)
ASSETS = ROOT / "assets" / "mcw"
W = 1366
lab = json.loads(clip.find("labels.json").read_text(encoding="utf-8"))["frames"]
cams = json.loads(clip.find("labels/cams.json").read_text(encoding="utf-8"))
sc = Scene.load(clip.map_id)
dev = sc.dev
gs, gp = grey_scene(clip.map_id, cal), grey_scene(clip.map_id, cal, filtered=True)
fz = Fitter(sc, clip.map_id, ASSETS)
cfg = MobCfg()
for kv in a[4:]:
    if "=" in kv and not kv.startswith("--"):
        k_, v_ = kv.split("=")
        setattr(cfg, k_, type(getattr(cfg, k_))(v_))
cm = CardMobs(cal, clip.map_id, ASSETS, dev, torch, fitter=fz, cfg=cfg)
print("config:", cfg)
MINIMAP = (0, 0, 230, 198)                                  # Ant Tunnel IV's window (perception/hud.py)
ui = hud.ui_mask((768, W), MINIMAP)
world = ui[:PLAY_H] > 0
x0, y0, x1, y1 = hud.CHAT_WORLD
world[y0:y1, x0:x1] = True
world_t = torch.from_numpy(world).to(dev)
ui_t = torch.from_numpy(ui[:PLAY_H] > 0).to(dev)


def match(found, labels, unsure):
    """-> (per label: index of the found mob or None, false found mobs)"""
    pairs = sorted((abs(f["feet"][0] - m["feet"][0]) + abs(f["feet"][1] - m["feet"][1]), i, j)
                   for i, m in enumerate(labels) for j, f in enumerate(found)
                   if abs(f["feet"][0] - m["feet"][0]) <= 25 and abs(f["feet"][1] - m["feet"][1]) <= 25)
    hit, used = {}, set()
    for _, i, j in pairs:
        if i not in hit and j not in used:
            hit[i] = j
            used.add(j)
    false = [f for j, f in enumerate(found) if j not in used and not f["pose"].startswith("die")      # a corpse: not a mob to fight
             and not (x0 - 20 <= f["feet"][0] <= x1 + 20 and f["feet"][1] >= y0)                      # this capture's chat is open
             and not any(abs(f["feet"][0] - u[0]) <= 25 and abs(f["feet"][1] - u[1]) <= 25 for u in unsure)]
    return hit, false


tot = {k: Counter() for k in ("card", "fit")}
okk = {k: Counter() for k in ("card", "fit")}
kind = {k: Counter() for k in ("card", "fit")}
false = {k: [] for k in ("card", "fit")}
cam_off, rows, ms, missed = Counter(), [], [], []
names = sorted(lab, key=int)[:N]
for n in names:
    name = fr.name_of(int(n))
    im = clip.read(name)
    L = lab[n]
    C0 = tuple(cams[name])
    # today's fit, on the frame as captured
    f8 = torch.from_numpy(np.ascontiguousarray(im)).to(dev)
    ek = sc.expected(C0)
    fit = [m.to_dict() for m in fz.fit(f8, C0, ek[0], ek[1], world_t, None)]
    # the card
    y = sim.frame(im)[:PLAY_H]
    yt = torch.from_numpy(np.ascontiguousarray(y)).to(dev)
    reg = gp.register(yt[..., None].expand(-1, -1, 3), C0, 12, 16, mask=ui_t)
    C = reg[0] if reg is not None and reg[1] >= 0.45 else None
    cam_off[None if C is None else (C[0] - C0[0], C[1] - C0[1])] += 1
    card = []
    if C is not None:
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        E, known = card_expected(gs, cal, C)
        valid = known & world_t
        card = cm.find(yt.float(), E, valid, C)
        torch.cuda.synchronize()
        ms.append([1000 * (time.perf_counter() - t0)] + [cm.ms[k] for k in ("stage1", "place", "stage2", "pick")]
                  + [cm.n.get("places", 0), cm.n.get("cands", 0)])
    for key, found in (("card", card), ("fit", fit)):
        hit, fl = match(found, L["mobs"], L.get("unsure") or [])
        for i, m in enumerate(L["mobs"]):
            cls = m.get("cls") or "clear"
            for cc in ({"clear"} if cls == "clear" else set(cls)) | {"all"}:
                tot[key][cc] += 1
                if i in hit:
                    okk[key][cc] += 1
                    kind[key][cc] += found[hit[i]]["type"] == m["type"]
        false[key] += [(n, f) for f in fl]
        if key == "card":
            missed += [(n, m["type"], m["feet"]) for i, m in enumerate(L["mobs"]) if i not in hit and not m.get("cls")]
    rows.append({"n": n, "C": C, "card": card, "fit": [{k: m[k] for k in ("type", "pose", "facing", "feet", "n_seen", "seen", "absent")} for m in fit]})
json.dump(rows, open(out / "rows.json", "w", encoding="utf-8"))
NAMES = {"all": "all labelled mobs", "clear": "clear", "p": "player over it", "e": "effect over it", "s": "scenery over it", "u": "under the UI",
         "f": "fading", "d": "dying", "x": "at the screen's edge", "h": "hit pose"}
print(f"clip {clip.name}, map {clip.map_id}, labelled frames {len(names)}; the card's camera against the native one: {dict(cam_off)}")
print(f"{'class':24s} {'n':>5s} | {'card: found':>12s} {'right kind':>10s} | {'fit (native): found':>19s} {'right kind':>10s}")
for cc in ("all", "clear", "h", "p", "e", "s", "u", "x", "f", "d"):
    n_ = tot["card"][cc]
    if n_:
        print(f"{NAMES[cc]:24s} {n_:5d} | {100 * okk['card'][cc] / n_:11.1f}% {100 * kind['card'][cc] / max(1, okk['card'][cc]):9.1f}% | "
              f"{100 * okk['fit'][cc] / n_:18.1f}% {100 * kind['fit'][cc] / max(1, okk['fit'][cc]):9.1f}%")
for key in ("card", "fit"):
    print(f"false mobs, {key}: {len(false[key])} on {len(names)} frames; kinds {dict(Counter(f['type'] for _, f in false[key]))}; "
          f"poses {Counter(f['pose'].split('_')[0] for _, f in false[key]).most_common(5)}")
print("card false (frame, pose, feet, seen share, absent share, lo, hi, pixels):",
      [(n, f["pose"], f["feet"], f["seen"], f["absent"], f["lo"], f["hi"], f["n_seen"]) for n, f in false["card"][:16]])
print("clear mobs the card missed (frame, kind, feet):", missed[:30])
if ms:
    m_ = np.array(ms)
    for j, nm in enumerate(("expected + mob search", "  stage 1", "  the exact place", "  stage 2", "  the pick")):
        print(f"{nm:24s} median {np.median(m_[:, j]):6.2f} ms  p95 {np.percentile(m_[:, j], 95):6.2f}")
    print(f"places tried: median {np.median(m_[:, 5]):.0f}, p95 {np.percentile(m_[:, 5], 95):.0f}, max {m_[:, 5].max():.0f}; candidates: median "
          f"{np.median(m_[:, 6]):.0f}, max {m_[:, 6].max():.0f}")
