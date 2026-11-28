"""Brain plan (utility), measurement K: THE USER'S HANDS - what a key stream of theirs looks like, key by key and
across keys, so the motor (PLAN-motor.md) is built and graded against it. Keys only: no video, no GPU, no state.

    python tools/brain/keys_anatomy.py CAP [CAP ...] [--roles assassin|spearman] [--out FILE.json]

CAP = a stay of the bank (SESSION#K); its keys.jsonl is read. What it prints:
  grid      the clock the key events sit on: every event time modulo a candidate period, the period whose phases
            cluster most (a keyboard reports on its own clock: USB 1 / 8 ms, Bluetooth LE 7.5 ms ...)
  holds     per key: n, the hold's deciles, the fit of a log-normal (mu, sigma, KS distance), the correlation of one
            hold with the next of the same key (tempo carried from press to press)
  chord     jump -> attack: the offset between the two key-downs, which key comes up first, the correlation of the
            two holds; attack presses with no jump near them
  walk      the walk keys: taps (under 0.2 s) against holds; a change of direction: the gap (+) or overlap (-)
            between the old key's up and the new key's down
  rhythm    the attack key: gaps between key-downs; presses inside a swing (a gap under 0.45 s)
  bursts    the loot key: presses in a burst (gaps under 0.4 s), the gaps inside a burst
  ngrams    the commonest runs of 2-4 key-downs with their median gaps (the gesture vocabulary)
  idle      stretches with no key down at all: how many of 1 / 2 / 5 / 10 s or more a minute, their lengths
  events    key events a second; the share of seconds with 0, 1-3, 4-8, more
"""
import argparse
import collections
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from maplebrain.config import CORPUS  # noqa: E402

ROLES = {
    "assassin": {"space": "attack", "shift": "jump", "z": "loot", "1": "buff", "2": "buff", "delete": "hp",
                 "end": "mp", "home": "mp", "left": "walk", "right": "walk", "up": "up", "down": "down"},
    "spearman": {"q": "attack", "c": "attack", "w": "attack", "e": "rush", "shift": "jump", "z": "loot",
                 "delete": "hp", "pagedown": "hp", "end": "mp", "left": "walk", "right": "walk", "up": "up",
                 "down": "down"},
}


def dec(v, nd=3):
    if len(v) == 0:
        return []
    return [round(float(x), nd) for x in np.percentile(np.asarray(v, float), np.arange(0, 101, 10))]


def stay_dir(cap):
    for p in glob.glob(str(Path(CORPUS) / "*" / "*" / "*" / "stay.json")):
        j = json.loads(Path(p).read_text(encoding="utf-8"))
        if j.get("seg") == cap:
            return Path(p).parent, j
    raise SystemExit(f"{cap}: no stay with that id in {CORPUS}")


def load_keys(d):
    ev = [json.loads(line) for line in (d / "keys.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    return sorted(ev, key=lambda e: e["t"])


def presses(keys):
    """key -> [[t_down, t_up or None]]"""
    down, out = {}, collections.defaultdict(list)
    for e in keys:
        k = e["key"]
        if e["down"]:
            if k in down:
                continue
            down[k] = len(out[k])
            out[k].append([e["t"], None])
        elif k in down:
            out[k][down.pop(k)][1] = e["t"]
    return out


def grid(ts):
    """The period (ms) whose phases cluster most: the mean resultant length R of exp(2 pi i t / T) over the event
    times, for T in 1..20 ms by 0.05 (R = 1: every event on one phase; ~1/sqrt(n): none)."""
    t = np.asarray(ts) * 1000.0
    best = []
    for T in np.arange(1.0, 20.0001, 0.05):
        ph = 2 * np.pi * (t % T) / T
        best.append((float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())), round(float(T), 2)))
    best.sort(reverse=True)
    return best[:6]


def grid_diffs(ts):
    """The same question on the gaps between neighbouring events (no drift over the capture): R of the gaps."""
    d = np.diff(np.asarray(ts)) * 1000.0
    d = d[(d > 0) & (d < 2000)]
    out = []
    for T in np.arange(1.0, 20.0001, 0.05):
        ph = 2 * np.pi * (d % T) / T
        out.append((float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())), round(float(T), 2)))
    out.sort(reverse=True)
    return out[:6]


def lognorm_fit(v):
    v = np.asarray([x for x in v if x and x > 0], float)
    if len(v) < 20:
        return None
    lv = np.log(v)
    mu, sg = float(lv.mean()), float(lv.std())
    xs = np.sort(lv)
    cdf = 0.5 * (1 + np.vectorize(math.erf)((xs - mu) / (sg * math.sqrt(2) + 1e-12)))
    emp = np.arange(1, len(xs) + 1) / len(xs)
    return round(mu, 3), round(sg, 3), round(float(np.abs(cdf - emp).max()), 3)


def lag1(v):
    v = np.asarray(v, float)
    if len(v) < 30:
        return None
    lv = np.log(np.clip(v, 1e-4, None))
    a, b = lv[:-1] - lv[:-1].mean(), lv[1:] - lv[1:].mean()
    return round(float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-12)), 3)


def report(caps, roles):
    res = {}
    all_t, minutes = [], 0.0
    pr_all = collections.defaultdict(list)          # key -> [(cap index, t_down, t_up)]
    downs_all = []                                  # (cap index, t, key) of key-downs
    idle_all = []
    for ci, cap in enumerate(caps):
        d, stay = stay_dir(cap)
        keys = [e for e in load_keys(d) if e["key"] not in ("f7", "f8")]
        dur = stay["t"][1] - stay["t"][0]
        minutes += dur / 60
        all_t.append(np.array([e["t"] for e in keys]))
        pr = presses(keys)
        for k, v in pr.items():
            pr_all[k] += [(ci, a, b) for a, b in v]
        downs_all += [(ci, a, k) for k, v in pr.items() for a, _ in v]
        # idle: no key down at all
        n_down, last_up, t_prev = 0, stay["t"][0] * 0.0, None
        seen = set()
        for e in keys:
            if e["down"]:
                if e["key"] in seen:
                    continue
                if not seen and t_prev is not None:
                    idle_all.append((ci, t_prev, e["t"] - t_prev))
                seen.add(e["key"])
            else:
                seen.discard(e["key"])
                if not seen:
                    t_prev = e["t"]
    downs_all.sort()
    print(f"captures {len(caps)}, {minutes:.1f} minutes, {sum(len(t) for t in all_t)} key events")

    # ---------------------------------------------------------------- grid
    print("\n[grid] the clock the events sit on (R, period ms), best six")
    for ci, t in enumerate(all_t):
        print(f"  {caps[ci]}: times {grid(t)[:3]}  gaps {grid_diffs(t)[:3]}")
    gaps_ms = np.concatenate([np.diff(t) for t in all_t]) * 1000
    gaps_ms = gaps_ms[(gaps_ms > 0) & (gaps_ms < 300)]
    res["grid"] = {"gaps_best": grid_diffs(np.concatenate([t + 10000 * i for i, t in enumerate(all_t)]))[:3]}
    print(f"  all captures, gaps: {res['grid']['gaps_best']}")
    h = collections.Counter(np.round(gaps_ms / 0.5) * 0.5)
    print("  the commonest gaps under 300 ms (ms: n): " +
          ", ".join(f"{k:g}: {v}" for k, v in sorted(h.most_common(24))))

    # ---------------------------------------------------------------- holds
    print("\n[holds] key role n /min deciles(s) lognormal(mu, sigma, KS) lag-1")
    res["holds"] = {}
    for k, v in sorted(pr_all.items(), key=lambda kv: -len(kv[1])):
        holds = [b - a for _, a, b in v if b is not None]
        if len(holds) < 5:
            continue
        fit = lognorm_fit(holds)
        res["holds"][k] = {"n": len(v), "dec": dec(holds), "lognorm": fit, "lag1": lag1(holds)}
        print(f"  {k:8s} {roles.get(k, '?'):7s} {len(v):5d} {len(v) / minutes:6.1f}  {dec(holds, 2)}  {fit}  {lag1(holds)}")

    # ---------------------------------------------------------------- chord (jump -> attack)
    jk = [k for k, r in roles.items() if r == "jump"]
    ak = [k for k, r in roles.items() if r == "attack"]
    J = sorted((ci, a, b) for k in jk for ci, a, b in pr_all.get(k, []))
    A = sorted((ci, a, b) for k in ak for ci, a, b in pr_all.get(k, []))
    off, first_up, hj, ha, lone_a, a_before_j = [], collections.Counter(), [], [], 0, 0
    used = set()
    for ci, a, b in A:
        cand = [(abs(a - ja), i) for i, (cj, ja, jb) in enumerate(J) if cj == ci and abs(a - ja) <= 0.25]
        if not cand:
            lone_a += 1
            continue
        _, i = min(cand)
        _, ja, jb = J[i]
        used.add(i)
        off.append(a - ja)
        if a < ja:
            a_before_j += 1
        if b is not None and jb is not None:
            first_up["attack" if b < jb else "jump"] += 1
            hj.append(jb - ja)
            ha.append(b - a)
    corr = float(np.corrcoef(np.log(hj), np.log(ha))[0, 1]) if len(hj) > 10 else None
    print(f"\n[chord] attack presses {len(A)}: within 0.25 s of a jump press {len(off)}, alone {lone_a}; "
          f"jump presses {len(J)}, with a shot {len(used)}")
    print(f"  attack-down minus jump-down (s): {dec(off, 3)}; the attack first: {a_before_j}")
    print(f"  which comes up first: {dict(first_up)}; holds jump {dec(hj, 2)[1::2]} attack {dec(ha, 2)[1::2]}; "
          f"corr(log holds) {corr and round(corr, 2)}")
    res["chord"] = {"n": len(off), "alone": lone_a, "offset": dec(off, 3), "attack_first": a_before_j,
                    "first_up": dict(first_up), "corr_holds": corr, "jumps": len(J), "jumps_shot": len(used)}
    # what is held at a jump press, and the attack offset by it
    W = {k: sorted((ci, a, b) for ci, a, b in pr_all.get(k, [])) for k in ("left", "right", "up", "down")}

    def held_at(ci, t):
        return tuple(sorted(k for k, v in W.items() if any(c == ci and a <= t and (b is None or b >= t)
                                                           for c, a, b in v)))
    ctx = collections.Counter()
    for i, (ci, ja, jb) in enumerate(J):
        ctx[(held_at(ci, ja), i in used)] += 1
    print("  what is held at a jump press (keys, with a shot): " +
          ", ".join(f"{'+'.join(k) or 'none'}{'/shot' if s else ''}: {n}" for (k, s), n in ctx.most_common(10)))
    res["chord"]["held_at_jump"] = {f"{'+'.join(k) or 'none'}|{int(s)}": n for (k, s), n in ctx.items()}

    # ---------------------------------------------------------------- walk keys
    taps = {k: sum(1 for _, a, b in W[k] if b is not None and b - a < 0.2) for k in ("left", "right")}
    tot = {k: len(W[k]) for k in ("left", "right")}
    sw = []
    L = sorted([(ci, a, b, "left") for ci, a, b in W["left"]] + [(ci, a, b, "right") for ci, a, b in W["right"]])
    for (c0, a0, b0, k0), (c1, a1, b1, k1) in zip(L, L[1:]):
        if c0 == c1 and k0 != k1 and b0 is not None and abs(a1 - b0) < 0.5:
            sw.append(a1 - b0)
    print(f"\n[walk] presses left {tot['left']} right {tot['right']}; under 0.2 s (a tap): {taps}")
    print(f"  a change of direction, new-down minus old-up (s; negative = both down): n {len(sw)} {dec(sw, 3)}; "
          f"overlapping {sum(1 for x in sw if x < 0)}")
    res["walk"] = {"taps": taps, "total": tot, "switch": dec(sw, 3), "switch_n": len(sw),
                   "switch_overlap": sum(1 for x in sw if x < 0)}

    # ---------------------------------------------------------------- attack rhythm
    gaps = [a1 - a0 for (c0, a0, _), (c1, a1, _) in zip(A, A[1:]) if c0 == c1]
    g3 = [g for g in gaps if g < 3]
    print(f"\n[rhythm] attack key-down gaps under 3 s: n {len(g3)} {dec(g3, 3)}; under 0.45 s (inside a swing): "
          f"{sum(1 for g in gaps if g < 0.45)}")
    res["rhythm"] = {"gaps": dec(g3, 3), "inside_swing": sum(1 for g in gaps if g < 0.45)}

    # ---------------------------------------------------------------- loot bursts
    lk = [k for k, r in roles.items() if r == "loot"]
    Z = sorted((ci, a, b) for k in lk for ci, a, b in pr_all.get(k, []))
    bursts, cur, inner = [], 1, []
    for (c0, a0, _), (c1, a1, _) in zip(Z, Z[1:]):
        if c0 == c1 and a1 - a0 < 0.4:
            cur += 1
            inner.append(a1 - a0)
        else:
            bursts.append(cur)
            cur = 1
    if Z:
        bursts.append(cur)
    print(f"\n[bursts] loot presses {len(Z)} in {len(bursts)} bursts; presses a burst: "
          f"{sorted(collections.Counter(bursts).items())}; gaps inside a burst (s): {dec(inner, 3)}")
    res["bursts"] = {"n": len(Z), "bursts": len(bursts), "sizes": sorted(collections.Counter(bursts).items()),
                     "inner": dec(inner, 3)}

    # ---------------------------------------------------------------- n-grams of key-downs
    print("\n[ngrams] runs of key-downs with every gap under 0.35 s (keys: n, median gaps ms)")
    res["ngrams"] = {}
    for n in (2, 3, 4):
        cnt, gapsn = collections.Counter(), collections.defaultdict(list)
        for i in range(len(downs_all) - n + 1):
            w = downs_all[i:i + n]
            if any(x[0] != w[0][0] for x in w):
                continue
            g = [w[j + 1][1] - w[j][1] for j in range(n - 1)]
            if max(g) >= 0.35:
                continue
            key = tuple(x[2] for x in w)
            cnt[key] += 1
            gapsn[key].append(g)
        top = cnt.most_common(8)
        res["ngrams"][n] = [(list(k), c) for k, c in top]
        print(f"  {n}: " + "; ".join(
            f"{' '.join(k)}: {c} ({'/'.join(str(int(1000 * np.median([g[j] for g in gapsn[k]]))) for j in range(n - 1))})"
            for k, c in top))

    # ---------------------------------------------------------------- idle
    L_ = [x[2] for x in idle_all]
    print(f"\n[idle] stretches with no key down: n {len(L_)}; of 0.5 / 1 / 2 / 5 / 10 s or more: "
          + " / ".join(str(sum(1 for x in L_ if x >= s)) for s in (0.5, 1, 2, 5, 10))
          + f"; a minute of 1 s or more: {sum(1 for x in L_ if x >= 1) / minutes:.2f}")
    long_ = sorted((round(x[2], 1), caps[x[0]], round(x[1], 1)) for x in idle_all if x[2] >= 2)
    print(f"  the share of all time with no key down: {sum(L_) / (minutes * 60):.1%}; "
          f"lengths of those of 0.3 s or more: {dec([x for x in L_ if x >= 0.3], 2)}")
    print(f"  those of 2 s or more (s, capture, at): {long_[-25:]}")
    res["idle"] = {"n": len(L_), "ge": {str(s): sum(1 for x in L_ if x >= s) for s in (0.5, 1, 2, 5, 10)},
                   "share": sum(L_) / (minutes * 60), "long": long_}

    # ---------------------------------------------------------------- events a second
    per = collections.Counter()
    for ci, t in enumerate(all_t):
        c = collections.Counter(int(x) for x in t)
        for s in range(int(t.min()), int(t.max()) + 1):
            n = c.get(s, 0)
            per["0" if n == 0 else "1-3" if n <= 3 else "4-8" if n <= 8 else "9+"] += 1
    tot_s = sum(per.values())
    print(f"\n[events] key events a second: mean {sum(len(t) for t in all_t) / (minutes * 60):.2f}; seconds with "
          + ", ".join(f"{k}: {v / tot_s:.0%}" for k, v in sorted(per.items())))
    res["events"] = {k: v / tot_s for k, v in per.items()}
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--roles", default="assassin", choices=sorted(ROLES))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    res = report(a.caps, ROLES[a.roles])
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
