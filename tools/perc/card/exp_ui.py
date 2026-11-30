"""Measurement 10 (PLAN-card-perception.md): today's own-tag finder and HUD reader CALLED on the card's picture.

    exp_ui.py card.mkv INDEX.npy calib.json M.npy out_dir [--every N]

Our tag: a template cut from the card's brightness plane (the median of the tags found with a first crop of frame
6400), then perception/selfpos.find_self (unchanged, whole-frame look) on every N-th frame's Y plane: the score, and
how far the tag is from where the frame before had it.
The HUD: perception/hud.HudText.read (unchanged) on the card's colour picture as decoded, and with the probe's colour
fix undone (M.npy) - how many frames give HP, MP and EXP, and whether a reading ever jumps and comes back (a misread).
"""
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardjpeg as cj  # noqa: E402
from cardscene import Calib  # noqa: E402
from footage import Footage  # noqa: E402
from maplebrain.perception import hud  # noqa: E402
from maplebrain.perception.selfpos import find_self  # noqa: E402

a = sys.argv[1:]
EVERY = int(a[a.index("--every") + 1]) if "--every" in a else 30
video, index, cal_json, m_npy, out = a[0], a[1], a[2], a[3], Path(a[4])
out.mkdir(parents=True, exist_ok=True)
cal = Calib(cal_json)
X0, Y0 = cal.x0, cal.y0
foot = Footage(video, index)
crop = cj.Cropper(cj.Layout(foot[0]), X0, Y0, 1366, 768, bands=6)
M = np.load(m_npy).astype(np.float64)
Minv, b = np.linalg.inv(M[:3]), M[3]
MM = (0, 0, 265, 240)

# ---- our tag
seed = crop.grey(foot[6400])[580:597, 609:691].copy()         # "Challenger01" under our feet on frame 6400 (by eye)
cv2.imwrite(str(out / "seed.png"), cv2.resize(seed, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST))
stack = []
for i in range(60, 6000, 40):
    y = crop.grey(foot[i])
    r = find_self(y, seed, min_score=0.5, edges=False, gray=y, minimap=MM)
    if r is not None and r[4] >= 0.6:
        stack.append(y[r[1]:r[1] + r[3], r[0]:r[0] + r[2]])
tpl = np.median(np.stack(stack), axis=0).astype(np.uint8)
np.save(out / "self_tag_card.npy", tpl)
cv2.imwrite(str(out / "self_tag_card.png"), cv2.resize(tpl, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST))
print(f"our tag's template: the median of {len(stack)} tags, {tpl.shape[1]}x{tpl.shape[0]}")
scores, jumps, prev, n = [], [], None, 0
second = []
for i in range(6000, len(foot), EVERY):
    y = crop.grey(foot[i])
    n += 1
    r = find_self(y, tpl, min_score=0.0, edges=False, gray=y, minimap=MM)
    if r is None:
        continue
    scores.append(r[4])
    if prev is not None and r[4] >= 0.66 and prev[4] >= 0.66:
        jumps.append(max(abs(r[0] - prev[0]), abs(r[1] - prev[1])))
    prev = r
    if n % 10 == 0:                                   # the best score anywhere else on the screen
        y2 = y.copy()
        y2[max(0, r[1] - 12):r[1] + r[3] + 12, max(0, r[0] - 30):r[0] + r[2] + 30] = 0
        r2 = find_self(y2, tpl, min_score=0.0, edges=False, gray=y2, minimap=MM)
        if r2 is not None:
            second.append(r2[4])
sc = np.array(scores)
print(f"our tag on {n} frames (every {EVERY}th from 6000): score p1 {np.percentile(sc, 1):.2f} p5 {np.percentile(sc, 5):.2f} median {np.median(sc):.2f}; "
      f"found at 0.66: {100 * (sc >= 0.66).mean():.1f} %; the best score elsewhere on the screen: median {np.median(second):.2f} max {max(second):.2f}; "
      f"moved more than 120 px between samples: {int((np.array(jumps) > 120).sum())} of {len(jumps)}")

if '--tag-only' in sys.argv:
    raise SystemExit
# ---- the HUD
ht = {"as decoded": hud.HudText(), "colour fix undone": hud.HudText()}
got = {k: Counter() for k in ht}
series = {k: [] for k in ht}
for i in range(60, len(foot), EVERY * 2):
    full = cv2.imdecode(np.frombuffer(foot[i], np.uint8), cv2.IMREAD_COLOR)[Y0:Y0 + 768, X0:X0 + 1366]
    fixed = np.clip((full.astype(np.float64) - b) @ Minv, 0, 255).astype(np.uint8)
    for k, im in (("as decoded", full), ("colour fix undone", fixed)):
        hp, mp, pts = ht[k].read(np.ascontiguousarray(im))
        got[k]["frames"] += 1
        got[k]["hp"] += hp is not None
        got[k]["mp"] += mp is not None
        got[k]["exp"] += pts is not None
        series[k].append((i, hp, mp, pts))
for k in ht:
    g = got[k]
    s = series[k]
    back = sum(1 for j in range(1, len(s) - 1) if s[j][1] is not None and s[j - 1][1] is not None and s[j + 1][1] is not None
               and s[j][1][1] != s[j - 1][1][1] and s[j + 1][1][1] == s[j - 1][1][1])
    at = {i: (hp, mp, pts) for i, hp, mp, pts in s}
    near = lambda f: min(at, key=lambda q: abs(q - f))                                     # noqa: E731
    print(f"HUD, {k}: of {g['frames']} frames HP read on {g['hp']}, MP {g['mp']}, EXP {g['exp']}; a max HP that changed for one sample and came back: {back}; "
          f"near frame 120 {at[near(120)]} (by eye: HP 62/114, MP 53/53, EXP 92), near 19200 {at[near(19200)]} (by eye: 97/130, 65/65, 126)")
