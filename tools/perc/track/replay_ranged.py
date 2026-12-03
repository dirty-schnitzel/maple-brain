"""PLAN-tracker step 5b: THE ASSASSIN'S EVENTS MEASURED - Lucky Seven's star against the real tracker's records, from
the step-5 cache (replay_events.py `cache`) and an events run over it (replay_events.py `run`). Nothing in maplebrain/ is
changed by it; it reads events.py's casts and witnesses and the mob records.

    python tools/perc/track/replay_ranged.py measure CAP [CAP ...]     the numbers (below) -> OUT/<cap>_ranged.json
    python tools/perc/track/replay_ranged.py flight CAP [CAP ...]      the star's flight lines (pooled) -> OUT/<caps>_flight.json
    python tools/perc/track/replay_ranged.py scatter CAP               delay against distance, a picture (OUT/sheets/)

OUT = CORPUS/work/track-plan/step5b. What `measure` prints:
  delay    each witness of a hit on a mob (a NEW meter, a meter FALLING, a HIT pose beginning, a DIE pose beginning)
           against our Lucky Seven cast, on the CLEAN cases: exactly one Lucky Seven cast (any how) in the 1.6 s before
           the witness, its key-down known (how = key), no plain-attack key-down in that span, our feet and the mob's
           place at the key-down known. The delay = the witness's time - the key-down (`t_lo`: the last frame it was
           not yet seen, when the begin was not seen on the frame before), against dx = how far in FRONT of us the mob
           stood at the key-down (the facing belief: the last left / right key-down) - a line fitted (least squares on
           the new meters: only a mob we hit shows one, step 5a) and the residuals per witness kind.
  box      where the mobs stood at the key-down (dx in front, dy = its feet - ours, map px, y down) for the clean new
           meters and the hit / die poses whose delay fits the line, per facing (left / right); against the default
           ranged_reach (0..360 px, -110..60) and Skill.img + Keen Eyes (200 + 200).
  nearest  Lucky Seven hits ONE mob: of the confirmed mobs in front within the box at the key-down, was the one hit
           the nearest?
  oneshot  deaths whose first witness is the die pose (no meter, no hit pose before): how many, their delay.
  held     the casts by how; holds (a key down longer than one swing) and the casts inside them.
  buffs    every buff key-down (Haste, Claw Booster): the MP / HP steps within 1.5 s and their lag; the cause events.py
           gave them.
  other    every HUD step events.py left "other": the keys and the casts around it.
  gaps     cast -> cast key-down gaps (both confirmed, how = key, under 1.2 s) per stretch with and without a Claw Booster
           running (its Skill.img time from each confirmed cast; a cast found here by its -30 MP / -30 HP step).
"""
import argparse
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import replay_events as RE  # noqa: E402

from maplebrain.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "track-plan" / "step5b"
CLEAN_S = 1.6
ATTACK = "Lucky Seven"


def pct(v, ps=(0, 5, 25, 50, 75, 95, 100), nd=3):
    v = np.asarray([x for x in v if x is not None], float)
    return [round(float(np.percentile(v, p)), nd) for p in ps] if len(v) else None


def table(c) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda kv: -kv[1]))


class Data:
    """One capture: the cache's frames, the events run's casts / witnesses / events, the mobs' places over time."""

    def __init__(self, cap, res=None):
        self.cap = cap
        self.d = pickle.loads(RE.path(cap, "frames").read_bytes())
        self.res = res if res is not None else RE.run(cap, verbose=False)
        self.keys = self.d["keys"]
        self.pos = {}                                # track id -> arrays t, x, y, seen, pose, kind, state, conf
        P = {}
        for n, t, hp, mp, exp, me, place, recs, evs, cam in self.d["frames"]:
            for v in recs:
                r = dict(zip(RE.REC, v))
                P.setdefault(r["id"], []).append((t, r["x"], r["y"], r["seen"], r["pose"], r["kind"], r["state"],
                                                  r["confirmed"]))
        for tid, rows in P.items():
            self.pos[tid] = rows
        self.T = np.array([f[1] for f in self.d["frames"]])
        self.me = [f[5] for f in self.d["frames"]]
        self.rules = self.res["rules"]
        self.attack_key = next(k for k, s in self.rules.items() if s.name == ATTACK)
        prof = RE.build(cap)[0].profile
        self.plain = prof.roles().get("basic_attack")

    def mob_at(self, tid, t, slack=0.25):
        """The mob's feet at t from its SEEN sightings: between two within `slack`, else the nearest within 0.05 s."""
        rows = [p for p in self.pos.get(tid) or [] if p[3]]
        if not rows:
            return None
        ts = np.array([p[0] for p in rows])
        k = int(np.searchsorted(ts, t))
        a = k - 1 if k - 1 >= 0 else None
        b = k if k < len(rows) else None
        if b is not None and abs(ts[b] - t) < 1e-6:
            return rows[b][1], rows[b][2]
        if a is not None and b is not None and t - ts[a] <= slack and ts[b] - t <= slack:
            w = (t - ts[a]) / (ts[b] - ts[a])
            return rows[a][1] + w * (rows[b][1] - rows[a][1]), rows[a][2] + w * (rows[b][2] - rows[a][2])
        for j in (a, b):
            if j is not None and abs(ts[j] - t) <= 0.05:
                return rows[j][1], rows[j][2]
        return None

    def mobs_at(self, t):
        """(id, x, y, kind) of every confirmed, living track seen within 0.05 s of t."""
        out = []
        for tid, rows in self.pos.items():
            if rows[0][0] > t + 0.05 or rows[-1][0] < t - 0.05:
                continue
            for p in rows:
                if abs(p[0] - t) <= 0.05 and p[3] and p[7] and p[6] != "dying":
                    out.append((tid, p[1], p[2], p[5]))
                    break
        return out


def clean_pairs(D: Data):
    """(witness, cast, delay, delay_lo, dx, dy) on the clean cases."""
    casts = D.res["casts"]
    L7 = [c for c in casts if c.key == D.attack_key]
    plain_t = [k["t"] for k in D.keys if k["down"] and k["key"] == D.plain]
    out = []
    for r, by, c in D.res["witnesses"]:
        near = [x for x in L7 if r.t - CLEAN_S <= x.t <= r.t]
        if len(near) != 1 or near[0].how != "key":
            continue
        if any(x for x in casts if x.key != D.attack_key and r.t - CLEAN_S <= x.t <= r.t):
            continue
        if any(r.t - CLEAN_S <= t <= r.t for t in plain_t):
            continue
        c0 = near[0]
        if c0.me is None or not c0.facing:
            continue
        p = D.mob_at(r.id, c0.t)
        if p is None:
            continue
        dx = (p[0] - c0.me[0]) * c0.facing
        dy = p[1] - c0.me[1]
        out.append((r, c0, r.t - c0.t, r.t_lo - c0.t, dx, dy, by))
    return out


def fit_line(x, y):
    A = np.vstack([np.ones(len(x)), x]).T
    a, b = np.linalg.lstsq(A, y, rcond=None)[0]
    return float(a), float(b)


def measure(cap):
    D = Data(cap)
    res = D.res
    print(f"== {cap}: {res['frames_n']} frames; Lucky Seven = {D.attack_key}; plain attack = {D.plain}")
    rep = {"cap": cap}
    pairs = clean_pairs(D)
    by_kind = {k: [p for p in pairs if p[0].kind == k] for k in ("mnew", "mfall", "hit", "die")}
    print(f"\n-- DELAY (clean: one Lucky Seven cast, its key-down, in the {CLEAN_S} s before the witness): "
          + ", ".join(f"{k} {len(v)}" for k, v in by_kind.items()))
    mn = [p for p in by_kind["mnew"] if p[4] > -50]
    a, b = fit_line(np.array([p[4] for p in mn]), np.array([p[2] for p in mn])) if len(mn) >= 5 else (None, None)
    rep["line_mnew"] = (a, b)
    if a is not None:
        print(f"  the line on the new meters (n {len(mn)}): delay = {a:.3f} s + {b * 1000:.3f} ms a px "
              f"(-> {1 / b:.0f} px/s)" if b > 0 else f"  the line on the new meters (n {len(mn)}): {a:.3f} + {b * 1000:.3f} ms/px")
    lines = {}
    for k, v in by_kind.items():
        if not v:
            continue
        dl = np.array([p[2] for p in v])
        dx = np.array([p[4] for p in v])
        print(f"  {k}: delay p0/5/25/50/75/95/100 {pct(dl)}; dx {pct(dx, nd=0)}")
        if len(v) >= 5:
            # the line on this kind's cases near the main peak (0.15-1.2 s, in front)
            m = (dl > 0.15) & (dl < 1.2) & (dx > -30)
            if m.sum() >= 5:
                ak, bk = fit_line(dx[m], dl[m])
                lines[k] = (ak, bk)
                r = dl[m] - (ak + bk * dx[m])
                print(f"     its own line (0.15-1.2 s, in front, n {int(m.sum())}): {ak:.3f} s + {bk * 1000:.3f} ms a px; "
                      f"residuals p0/5/25/50/75/95/100 {pct(r)}")
            if a is not None:
                r = dl - (a + b * dx)
                print(f"     against the meters' line: residual p0/5/25/50/75/95/100 {pct(r)}; by events.py "
                      f"{table(Counter(p[6] for p in v))}")
        # in bins of distance
        bins = [(-400, 0), (0, 100), (100, 200), (200, 300), (300, 450)]
        print("     by dx: " + "; ".join(f"{lo}..{hi}: n {int(((dx >= lo) & (dx < hi)).sum())} "
                                         f"{pct(dl[(dx >= lo) & (dx < hi)], (0, 50, 100))}" for lo, hi in bins))
    rep["lines"] = lines
    rep["delay"] = {k: [(round(p[2], 4), round(p[3], 4), round(p[4], 1), round(p[5], 1), p[0].id, p[6]) for p in v]
                    for k, v in by_kind.items()}
    # box: the clean witnesses whose delay sits within 0.25 s of the meters' line (ours, not another's by chance)
    print("\n-- BOX (where the mob stood at the key-down; the clean witnesses within 0.25 s of the meters' line)")
    if a is not None:
        for k in ("mnew", "hit", "die", "mfall"):
            v = [p for p in by_kind[k] if abs(p[2] - (a + b * max(0.0, p[4]))) <= 0.25]
            for face in (-1, 1):
                w = [p for p in v if p[1].facing == face]
                if not w:
                    continue
                print(f"  {k} facing {'left' if face < 0 else 'right'} (n {len(w)}): dx {pct([p[4] for p in w], nd=0)}; "
                      f"dy {pct([p[5] for p in w], nd=0)}")
        allv = [p for k in ("mnew", "hit", "die") for p in by_kind[k] if abs(p[2] - (a + b * max(0.0, p[4]))) <= 0.25]
        rep["box"] = [(round(p[4], 1), round(p[5], 1), p[1].facing, p[0].kind) for p in allv]
        dxs = np.array([p[4] for p in allv])
        dys = np.array([p[5] for p in allv])
        print(f"  all (n {len(allv)}): dx {pct(dxs, nd=0)}; dy {pct(dys, nd=0)}; behind us (dx < 0) {int((dxs < 0).sum())}; "
              f"beyond 360 {int((dxs > 360).sum())}, beyond 400 {int((dxs > 400).sum())}; dy outside -110..60 "
              f"{int(((dys < -110) | (dys > 60)).sum())}")
    # nearest
    print("\n-- NEAREST (Lucky Seven hits one mob: was it the nearest confirmed living mob in front at the key-down?)")
    cnt = Counter()
    far = []
    for p in by_kind["mnew"] + by_kind["hit"]:
        if a is None or abs(p[2] - (a + b * max(0.0, p[4]))) > 0.25:
            continue
        c0 = p[1]
        others = []
        for tid, x, y, kind in D.mobs_at(c0.t):
            dx = (x - c0.me[0]) * c0.facing
            dy = y - c0.me[1]
            if tid != p[0].id and -10 <= dx <= 420 and -150 <= dy <= 100:
                others.append((dx, dy, tid))
        nearer = [o for o in others if o[0] < p[4] - 5]
        cnt["the nearest" if not nearer else f"{len(nearer)} nearer"] += 1
        if nearer:
            far.append((p[0].kind, round(p[4]), round(p[5]), [(round(o[0]), round(o[1])) for o in nearer], p[0].id,
                        round(c0.t, 3)))
    print(f"  {table(cnt)}")
    for f in far[:15]:
        print(f"    {f}")
    rep["nearest"] = dict(cnt)
    # one-shot kills
    print("\n-- ONE-SHOT KILLS (a death whose first witness is the die pose: no meter, no hit pose before it)")
    E = res["events"]
    deaths = [e for e in E if e["ev"] == "mob_died"]
    one = [e for e in deaths if not e["meter"] and sum(e["hits"].values()) == 1]
    print(f"  deaths {len(deaths)}; one blow only and no meter: {len(one)} ({table(Counter(e['by'] for e in one))}); "
          f"with a meter: {sum(1 for e in deaths if e['meter'])}")
    dd = [p for p in by_kind["die"]]
    oneid = {e["id"] for e in one}
    d1 = [p for p in dd if p[0].id in oneid]
    if d1:
        print(f"  their clean die delays (n {len(d1)}): {pct([p[2] for p in d1])}; dx {pct([p[4] for p in d1], nd=0)}")
    rep["oneshot"] = {"deaths": len(deaths), "one": len(one), "by": dict(Counter(e['by'] for e in one))}
    # held casts
    print("\n-- HELD")
    cs = res["casts"]
    print(f"  casts by how: {table(Counter(f'{c.skill} {c.how}' for c in cs))}")
    holds = []
    down = {}
    for k in D.keys:
        if k["key"] != D.attack_key:
            continue
        if k["down"]:
            down.setdefault(k["key"], k["t"])
        elif k["key"] in down:
            t0 = down.pop(k["key"])
            if k["t"] - t0 > 0.6:
                holds.append((t0, k["t"]))
    for t0, t1 in holds:
        inside = [c for c in cs if c.key == D.attack_key and t0 - 0.01 <= c.t <= t1 + 0.01]
        mps = [c.t_mp for c in inside]
        print(f"  hold {t0:.2f}-{t1:.2f} ({t1 - t0:.2f} s): casts {len(inside)} ({table(Counter(c.how for c in inside))}); "
              f"MP-step gaps {np.round(np.diff(mps), 3).tolist() if len(mps) > 1 else []}")
    rep["holds"] = [(t0, t1, sum(1 for c in cs if c.key == D.attack_key and t0 - 0.01 <= c.t <= t1 + 0.01))
                    for t0, t1 in holds]
    # buffs
    print("\n-- BUFFS (each key-down; the HUD steps within 1.5 s after it and their causes)")
    hud = [e for e in E if e["ev"] in ("hp", "mp")]
    buff_keys = {k: s.name for k, s in D.rules.items() if s.use == "buff"}
    prev = None
    for k in D.keys:
        if not k["down"] or k["key"] not in buff_keys:
            continue
        st = [e for e in hud if k["t"] <= e["t"] <= k["t"] + 1.5]
        tag = "  (again)" if prev is not None and prev[0] == k["key"] and k["t"] - prev[1] < 0.6 else ""
        prev = (k["key"], k["t"])
        print(f"  {k['t']:8.3f} {k['key']} {buff_keys[k['key']]}{tag}: " +
              "; ".join(f"{e['ev']} {e['d']:+d} at +{e['t'] - k['t']:.3f} ({e['cause']})" for e in st))
    # other
    print("\n-- OTHER (every HUD step left 'other' or 'hurt' with a buff key-down in the 1.5 s before)")
    for e in hud:
        bk = [k for k in D.keys if k["down"] and k["key"] in buff_keys and e["t"] - 1.5 <= k["t"] <= e["t"]]
        if e["cause"] == "other" or (e["cause"].startswith("hurt") and bk):
            kd = [(round(k["t"] - e["t"], 3), k["key"]) for k in D.keys if k["down"] and e["t"] - 1.5 <= k["t"] <= e["t"]
                  and k["key"] in D.rules]
            cc = [(round(c.t - e["t"], 3), c.key, c.how) for c in cs if e["t"] - 1.5 <= c.t <= e["t"] + 0.1]
            print(f"  {e['ev']} {e['d']:+d} frame {e['n']} t {e['t']:.3f} ({e['cause']}): key-downs {kd}; casts {cc}")
    # gaps against the Booster
    print("\n-- GAPS (cast -> cast key-downs, both how = key, the second inside 1.2 s) against Claw Booster")
    bst = [e["t"] for e in hud if e["ev"] == "mp" and e["d"] == -30]
    for x in bst:
        print(f"  a -30 MP step at {x:.3f}")
    kc = sorted([c for c in cs if c.key == D.attack_key and c.how == "key"], key=lambda c: c.t)
    g = [(b2.t, b2.t - a2.t) for a2, b2 in zip(kc, kc[1:]) if b2.t - a2.t < 1.2]
    for lo, hi in zip([0.0] + bst, bst + [1e9]):
        v = [x[1] for x in g if lo <= x[0] < hi]
        w = [x[1] for x in g if lo <= x[0] < min(hi, lo + 100.0)] if lo else []
        print(f"  {lo:7.1f}..{min(hi, 1e4):7.1f}: n {len(v)}, gaps {pct(v)}" +
              (f"; the first 100 s after it: n {len(w)}, under 0.645 {sum(1 for x in w if x < 0.645)}, "
               f"{pct(w)}" if lo else ""))
    rep["gaps"] = g
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{cap.replace('#', '_')}_ranged.json").write_text(json.dumps(rep, default=str), encoding="utf-8")
    return rep


def pairs_all(D: Data, kinds=("mnew", "hit", "die", "mfall"), back=1.6):
    """(witness, cast, delay, dx, dy, rank, by) for EVERY Lucky Seven cast with its key-down known in the `back` s before
    a witness (rank 0 = the latest cast before it), the mob's place at the key-down known."""
    L7 = [c for c in D.res["casts"] if c.key == D.attack_key]
    out = []
    for r, by, c in D.res["witnesses"]:
        if r.kind not in kinds:
            continue
        near = sorted([x for x in L7 if r.t - back <= x.t <= r.t], key=lambda x: -x.t)
        for rank, c0 in enumerate(near):
            if c0.how != "key" or c0.me is None or not c0.facing:
                continue
            p = D.mob_at(r.id, c0.t)
            if p is None:
                continue
            out.append((r, c0, r.t - c0.t, (p[0] - c0.me[0]) * c0.facing, p[1] - c0.me[1], rank, by))
    return out


def robust_line(P, tol=0.12, it=6):
    """A line delay = a + b dx through (dx, delay) pairs, refitted on the pairs within `tol` of the last one (start:
    the medians of two halves). -> a, b, the kept mask."""
    x = np.array([p[3] for p in P], float)
    y = np.array([p[2] for p in P], float)
    lo, hi = x < np.median(x), x >= np.median(x)
    b = (np.median(y[hi]) - np.median(y[lo])) / max(1.0, np.median(x[hi]) - np.median(x[lo]))
    a = np.median(y - b * x)
    keep = np.ones(len(x), bool)
    for _ in range(it):
        keep = np.abs(y - (a + b * x)) <= tol
        if keep.sum() < 5:
            break
        a, b = fit_line(x[keep], y[keep])
    return float(a), float(b), keep


def flight(caps, dy_lo=-150, dy_hi=100, dx_lo=-30, dx_hi=600):
    """The star's flight: per pose witness (hit, die), a robust line through the latest cast's pairs; the meter (new,
    fall): the delay's spread on the pairs near its median. Then the box of the pairs on the lines. Several captures:
    pooled."""
    Ds = [Data(c) for c in caps]
    cap = "+".join(caps)
    ALL = [p for D in Ds for p in pairs_all(D)]
    P = [p for p in ALL if p[5] == 0 and dy_lo <= p[4] <= dy_hi and dx_lo <= p[3] <= dx_hi]
    print(f"== {cap}: the FLIGHT (the latest Lucky Seven key-down before each witness; dy {dy_lo}..{dy_hi}, dx "
          f"{dx_lo}..{dx_hi} at the key-down)")
    rep = {}
    on = []
    for kind in ("hit", "die"):
        Q = [p for p in P if p[0].kind == kind and 0.25 <= p[2] <= 1.3]
        if len(Q) < 8:
            continue
        a, b, keep = robust_line([(None, None, q[2], q[3]) for q in Q])
        r = np.array([q[2] - (a + b * q[3]) for q in Q])
        k = np.abs(r) <= 0.12
        print(f"  {kind}: {a:.3f} s + {b * 1000:.3f} ms a px ({1 / b:.0f} px/s); on the line (+-0.12 s) {int(k.sum())} of "
              f"{len(Q)}; their residuals p0/0.5/1/5/50/95/99/99.5/100 {pct(r[k], (0, 0.5, 1, 5, 50, 95, 99, 99.5, 100))}")
        kept = [q for q, kk in zip(Q, k) if kk]
        print(f"     events.py today on them: {table(Counter(q[6] for q in kept))}; dx {pct([q[3] for q in kept], nd=0)}")
        rep[kind] = {"a": a, "b": b, "n": int(k.sum()), "res": pct(r[k], (0, 0.5, 1, 5, 50, 95, 99, 99.5, 100))}
        on += [(q, kind) for q in kept]
    for kind in ("mnew", "mfall"):
        Q = [p for p in P if p[0].kind == kind and 0.15 <= p[2] <= 1.0]
        if not Q:
            continue
        d = np.array([q[2] for q in Q])
        print(f"  {kind}: n {len(Q)}, delay p0/1/5/50/95/99/100 {pct(d, (0, 1, 5, 50, 95, 99, 100))}; against dx: "
              f"{fit_line(np.array([q[3] for q in Q]), d)[1] * 1000:.3f} ms a px" if len(Q) > 2 else f"  {kind}: {d}")
        rep[kind] = pct(d, (0, 1, 5, 50, 95, 99, 100))
        on += [(q, kind) for q in Q]
    print("  THE BOX of the pairs on the lines (and the meters'): where the mob stood at the key-down")
    for face in (-1, 1):
        w = [q for q, k in on if q[1].facing == face]
        print(f"    facing {'left ' if face < 0 else 'right'} (n {len(w)}): dx p0/1/5/50/95/99/100 "
              f"{pct([q[3] for q in w], (0, 1, 5, 50, 95, 99, 100), 0)}; dy {pct([q[4] for q in w], (0, 1, 5, 50, 95, 99, 100), 0)}")
    rep["box"] = [(round(q[3], 1), round(q[4], 1), q[1].facing, k) for q, k in on]
    # how far the dy band reaches: the same lines over a wide dy band, the on-line pairs' dy
    P2 = [p for p in ALL if p[5] == 0 and dx_lo <= p[3] <= dx_hi and p[0].kind in rep and p[0].kind in ("hit", "die")]
    dys = [p[4] for p in P2 if abs(p[2] - (rep[p[0].kind]["a"] + rep[p[0].kind]["b"] * p[3])) <= 0.06]
    print(f"  on the lines within 0.06 s, any dy (n {len(dys)}): dy p0/1/5/50/95/99/100 {pct(dys, (0, 1, 5, 50, 95, 99, 100), 0)}; "
          f"by 50 px: {sorted(Counter(int(np.floor(v / 50) * 50) for v in dys).items())}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{cap.replace('#', '_')}_flight.json").write_text(json.dumps(rep, default=str), encoding="utf-8")
    return rep


def scatter(cap, dy_lo=-150, dy_hi=100):
    """OUT/sheets/<cap>_scatter.png: the delay (key-down -> witness) against dx for every (witness, cast) pair with the
    mob within dy_lo..dy_hi at the key-down; one panel per witness kind; bright = the latest cast before the witness,
    dim = an earlier one. The true band is a line; another's hits and older casts scatter."""
    import cv2
    D = Data(cap)
    P = [p for p in pairs_all(D) if dy_lo <= p[4] <= dy_hi]
    W, H, M = 520, 340, 40
    x0, x1, y0, y1 = -200.0, 600.0, 0.0, 1.6
    panels = []
    for kind in ("mnew", "hit", "die", "mfall"):
        img = np.full((H + 2 * M, W + 2 * M, 3), 255, np.uint8)
        for xv in range(-200, 601, 100):
            X = int(M + (xv - x0) / (x1 - x0) * W)
            cv2.line(img, (X, M), (X, M + H), (225, 225, 225) if xv else (150, 150, 150), 1)
            cv2.putText(img, str(xv), (X - 12, M + H + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (60, 60, 60), 1)
        for yv in np.arange(0.0, 1.61, 0.2):
            Y = int(M + H - (yv - y0) / (y1 - y0) * H)
            cv2.line(img, (M, Y), (M + W, Y), (225, 225, 225), 1)
            cv2.putText(img, f"{yv:.1f}", (4, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (60, 60, 60), 1)
        n = 0
        for r, c0, dl, dx, dy, rank, by in sorted([p for p in P if p[0].kind == kind], key=lambda p: -p[5]):
            if not (x0 <= dx <= x1 and y0 <= dl <= y1):
                continue
            X = int(M + (dx - x0) / (x1 - x0) * W)
            Y = int(M + H - (dl - y0) / (y1 - y0) * H)
            col = {"us": (40, 140, 40), "another": (40, 40, 220), "unknown": (200, 120, 0)}.get(by, (0, 0, 0))
            if rank:
                col = tuple(int(255 - (255 - v) * 0.3) for v in col)
            cv2.circle(img, (X, Y), 3 if not rank else 2, col, -1)
            n += int(rank == 0)
        cv2.putText(img, f"{kind}: n {n} (latest cast); green us / red another / orange unknown (events.py today)",
                    (M, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1)
        cv2.putText(img, "dx in front at the key-down (px) ->", (M + W - 230, M + H + 34), cv2.FONT_HERSHEY_SIMPLEX,
                    0.38, (0, 0, 0), 1)
        panels.append(img)
    out = np.vstack([np.hstack(panels[:2]), np.hstack(panels[2:])])
    p = OUT / "sheets" / f"{cap.replace('#', '_')}_scatter.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(p), out)
    print(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("caps", nargs="*")
    a = ap.parse_args()
    if a.cmd == "measure":
        for c in a.caps:
            measure(c)
    elif a.cmd == "scatter":
        for c in a.caps:
            scatter(c)
    elif a.cmd == "flight":
        flight(a.caps)


if __name__ == "__main__":
    main()
