"""Brain plan (utility), prototype T: THE TWO TIERS IN OPEN LOOP - a first, hand-written version of the upper tier
(which goal) and of Combat's lower tier (which way to face, when to shoot), run over the user's own capture and
compared with what the user did at the same moments. Nothing it decides changes the footage; the numbers are the
baselines the plan's gates are set from. No video, no GPU.

    python tools/brain/proto_tiers.py CAP [--R 400] [--band 80] [--out FILE.json]

  labels    the user's goal at 10 Hz, from their keys: shoot runs and loot runs (tools/brain/goal_timeline.py), each
            with the move that led to it (the stretch between the last episode's end and its first press); buff; rest
  tier 1    a goal by scores, per sample: Combat = a live seen mob in the hit box on either side; Loot = a resting drop
            within reach of our floor, more when it is fresh and near and nothing is in the box; Buff / Rest are not
            scored (too few). Agreement with the user's label, the confusion table, and the same with a commitment
            (the winner changes only when another leads by a margin)
  facing    at each of the user's casts: the side they faced against (a) the side of the nearest live mob in the band,
            (b) the side with more mobs in the box, (c) the side they already faced when a mob is in the box there
  ready     when the swing is over and a mob stands in the box in front: seconds until the user's next cast; the share
            of the capture in which a mob was in the box on some side and no swing was running (headroom)
  loot      drops picked (a drop near us gone at a loot press) a minute, by class; how old and how far each was when
            we began to go for it; the drops we left: their classes and how near we passed
"""
import argparse
import bisect
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap, LIVE  # noqa: E402
from goal_timeline import LOOT_GAP_S, SHOOT_GAP_S, SWING_S, runs  # noqa: E402
from keys_anatomy import ROLES, dec  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cap")
    ap.add_argument("--R", type=float, default=400.0)
    ap.add_argument("--band", type=float, default=80.0)
    ap.add_argument("--reach", type=float, default=45.0, help="a drop within this of our feet (x) can be picked")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cp = Cap(a.cap)
    roles = ROLES["assassin"]
    by = collections.defaultdict(list)
    for k, r in roles.items():
        by[r] += [t0 for t0, _ in cp.pr.get(k, [])]
    for r in by:
        by[r].sort()
    at = by["attack"]
    shoot = runs(at, SHOOT_GAP_S, SWING_S)
    loot = runs(by["loot"], LOOT_GAP_S, 0.1)
    buff = runs(by["buff"], 3.0, 0.3)
    W = cp.walk_presses()
    wt = [w[0] for w in W]

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][2] == "right" else -1) if j >= 0 else 0

    # ---------------------------------------------------------------- the user's goal at 10 Hz
    step = 0.1
    grid = np.arange(cp.T[0], cp.T[-1], step)
    lab = np.full(len(grid), "", dtype=object)
    eps = sorted([(e[0], e[1], "combat") for e in shoot] + [(e[0], e[1], "loot") for e in loot]
                 + [(e[0], e[1], "buff") for e in buff])
    prev_end = cp.T[0]
    for s, e, name in eps:
        i0, i1 = int((prev_end - cp.T[0]) / step), int((s - cp.T[0]) / step)
        lab[i0:i1] = name                       # the move that led to it
        lab[i1:int((e - cp.T[0]) / step) + 1] = name
        prev_end = max(prev_end, e)
    lab[lab == ""] = "combat"
    share = collections.Counter(lab)
    print(f"{a.cap}: the user's goal at 10 Hz (an episode + the move that led to it): " +
          ", ".join(f"{k} {v / len(lab):.1%}" for k, v in share.most_common()))

    # ---------------------------------------------------------------- per-sample features
    def feats(t):
        i = cp.at(t)
        if np.isnan(cp.me[i, 0]):
            return None
        mx, my = cp.me[i]
        gy = my
        if cp.place[i] == cp.AIR:               # the floor under us: the last standing frame within 1 s
            k = i
            while k > 0 and cp.T[i] - cp.T[k] < 1.0 and cp.place[k] != cp.STAND:
                k -= 1
            if cp.place[k] == cp.STAND:
                gy = cp.me[k, 1]
        live = [(m[2] - mx, m[3] - gy, m) for m in cp.mobs[i] if m[5] in LIVE]
        inb = [(dx, dy, m) for dx, dy, m in live if abs(dx) <= a.R and abs(dy) <= a.band]
        dr = [(x - mx, y - gy, c) for x, y, c in cp.drops[i] if abs(y - gy) <= 40]
        return dict(i=i, mx=mx, gy=gy, inb=inb, drops=dr, live=live)

    def u_combat(f):
        if not f["inb"]:
            return 0.0
        d = min(abs(dx) for dx, _, _ in f["inb"])
        return 0.55 + 0.45 * (1 - d / a.R)

    def u_loot(f, w_near=1.0):
        if not f["drops"]:
            return 0.0
        d = min(abs(dx) for dx, _, _ in f["drops"])
        near = max(0.0, 1 - d / 250.0)
        n_reach = sum(1 for dx, _, _ in f["drops"] if abs(dx) <= a.reach)
        threat = 1.0 if not f["inb"] else 0.45 if min(abs(dx) for dx, _, _ in f["inb"]) > 150 else 0.25
        return min(1.0, w_near * (0.35 + 0.5 * near + 0.08 * min(n_reach, 3)) * threat)

    pred, pred_c = [], []
    cur = "combat"
    F = []
    for t in grid:
        f = feats(t)
        F.append(f)
        if f is None:
            pred.append(None)
            pred_c.append(None)
            continue
        uc, ul = u_combat(f), u_loot(f)
        best = "combat" if uc >= ul else "loot"
        pred.append(best)
        other = ul if cur == "combat" else uc
        mine = uc if cur == "combat" else ul
        if other > mine + 0.15:
            cur = "loot" if cur == "combat" else "combat"
        pred_c.append(cur)
    for name, P in (("scores alone", pred), ("with a 0.15 margin to change", pred_c)):
        ok = [(u, p) for u, p in zip(lab, P) if p is not None and u in ("combat", "loot")]
        agree = sum(1 for u, p in ok if u == p) / len(ok)
        conf = collections.Counter(ok)
        sw = sum(1 for p0, p1 in zip(P, P[1:]) if p0 and p1 and p0 != p1)
        usw = sum(1 for u0, u1 in zip(lab, lab[1:]) if u0 != u1 and {u0, u1} <= {"combat", "loot"})
        print(f"[tier 1] {name}: the same goal as the user on {agree:.1%} of {len(ok)} samples; "
              f"(user, ours): {dict(conf)}; changes of goal: ours {sw}, the user's {usw}")
    base = share["combat"] / (share["combat"] + share["loot"])
    print(f"  always Combat would agree on {base:.1%}")

    # ---------------------------------------------------------------- facing at the user's casts
    casts = [t for t in at if cp.step(cp.mp, t, 0.35, -1) is not None]
    n = collections.Counter()
    for t in casts:
        f = feats(t)
        fc = facing(t)
        if f is None or not fc or not f["inb"]:
            n["no mob in the box on either side" if f is not None and fc else "unknown"] += 1
            continue
        n["cases"] += 1
        near = min(f["inb"], key=lambda z: abs(z[0]))
        side_near = 1 if near[0] > 0 else -1
        cnt = {s: sum(1 for dx, _, _ in f["inb"] if dx * s > 0) for s in (1, -1)}
        side_more = 1 if cnt[1] > cnt[-1] else -1 if cnt[-1] > cnt[1] else side_near
        # the facing we had 0.3 s before the press (before a turn made for this shot)
        f0 = facing(t - 0.3)
        keep = f0 if f0 and cnt[f0] > 0 else side_near
        n["nearest"] += fc == side_near
        n["more"] += fc == side_more
        n["keep"] += fc == keep
        n["both sides"] += cnt[1] > 0 and cnt[-1] > 0
        if cnt[1] > 0 and cnt[-1] > 0:
            n["both: nearest"] += fc == side_near
            n["both: keep"] += fc == keep
    c = max(n["cases"], 1)
    print(f"[facing] the user's casts {len(casts)}: with a live mob in the box on some side {n['cases']} "
          f"(none: {n['no mob in the box on either side']}, unknown {n['unknown']}); the side they faced = the nearest "
          f"mob's {n['nearest'] / c:.1%}, the side with more {n['more'] / c:.1%}, the side already faced when it has "
          f"one, else the nearest {n['keep'] / c:.1%}")
    b = max(n["both sides"], 1)
    print(f"  with mobs on both sides ({n['both sides']}): the nearest {n['both: nearest'] / b:.1%}, keep the side "
          f"{n['both: keep'] / b:.1%}")

    # ---------------------------------------------------------------- ready -> shot, and the headroom
    ct = casts
    waits = []
    ready_no_swing = 0
    tot = 0
    armed = None
    for gi, t in enumerate(grid):
        f = F[gi]
        if f is None:
            armed = None
            continue
        tot += 1
        k = bisect.bisect_right(ct, t) - 1
        in_swing = k >= 0 and t - ct[k] < SWING_S
        fc = facing(t)
        front = any(dx * fc > 0 for dx, _, _ in f["inb"]) if fc else False
        if f["inb"] and not in_swing:
            ready_no_swing += 1
        if front and not in_swing:
            if armed is None:
                armed = t
        else:
            if armed is not None and in_swing:
                waits.append(ct[k] - armed)
            armed = None
    print(f"[ready] a mob in the box in front and no swing running -> the user's next cast (s): "
          f"{dec([w for w in waits if w >= -0.1], 2)} (n {len(waits)})")
    print(f"  the share of the capture with a live mob in the box on some side and no swing running: "
          f"{ready_no_swing / tot:.1%} (in a swing: "
          f"{sum(min(b_ - a_, SWING_S) for a_, b_ in zip(ct, ct[1:])) / (cp.T[-1] - cp.T[0]):.1%})")

    # ---------------------------------------------------------------- loot accounting
    seen = {}                                 # (x, y, cls) rounded -> [first_t, last_t, min |dx| to us, min dist t]
    for i in range(0, cp.n, 3):
        if np.isnan(cp.me[i, 0]):
            continue
        for x, y, c in cp.drops[i]:
            key = (int(round(x / 3)), int(round(y / 6)), c)
            d = float(np.hypot(x - cp.me[i, 0], y - cp.me[i, 1]))
            s = seen.get(key)
            if s is None:
                seen[key] = [cp.T[i], cp.T[i], d, cp.T[i], x, y]
            else:
                s[1] = cp.T[i]
                if d < s[2]:
                    s[2], s[3] = d, cp.T[i]
    lz = by["loot"]
    picked, left = [], []
    for key, (t0, t1, dmin, tmin, x, y) in seen.items():
        if t1 - t0 < 0.4:
            continue
        k = bisect.bisect_left(lz, t1 - 0.35)
        was_pick = k < len(lz) and lz[k] <= t1 + 0.35 and dmin <= 60 and abs(tmin - t1) < 1.0
        (picked if was_pick else left).append((key[2], t1 - t0, dmin, t0, t1))
    dur = cp.T[-1] - cp.T[0]
    pc, lc = collections.Counter(p[0] for p in picked), collections.Counter(p[0] for p in left)
    print(f"[loot] drops seen at rest {len(picked) + len(left)} = {(len(picked) + len(left)) / dur * 60:.1f} a minute; "
          f"picked {len(picked)} = {len(picked) / dur * 60:.1f} a minute; loot presses a pick "
          f"{len(lz) / max(len(picked), 1):.1f}")
    print(f"  picked by class {dict(pc)}; not picked by class {dict(lc)}")
    print(f"  a picked drop's time on screen before the pick (s): {dec([p[1] for p in picked], 1)[1::2]}; "
          f"a drop not picked: on screen {dec([p[1] for p in left], 1)[1::2]} s, our nearest pass "
          f"{dec([p[2] for p in left], 0)[1::2]} px")
    res = {"labels": {k: v / len(lab) for k, v in share.items()}, "facing": dict(n),
           "ready_wait": dec([w for w in waits if w >= -0.1], 2), "headroom": ready_no_swing / tot,
           "picked": len(picked), "left": len(left), "picked_cls": dict(pc), "left_cls": dict(lc)}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
