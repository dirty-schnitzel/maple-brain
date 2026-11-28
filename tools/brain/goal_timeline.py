"""Brain plan (utility), measurement G: THE USER'S GOALS OVER TIME - their play cut into episodes of what they were
doing, read from the keys (and the state where a kept replay exists). It answers what the brain's upper tier has to
reproduce: which goals follow one another, which run at the same time, how long each lasts, and what a pause looks
like. Nothing decoded: no video, no GPU.

    python tools/brain/goal_timeline.py CAP [CAP ...] [--roles assassin|spearman] [--out FILE.json]

Episodes, from the keys alone:
  shoot    a run of attack presses with gaps under SHOOT_GAP_S (its end = the last press + one swing)
  loot     a run of loot presses with gaps under LOOT_GAP_S
  buff     buff-key presses within BUFF_GAP_S of one another
  potion   one press (an instant)
  idle     no key down for IDLE_S or more
  move     everything else (walk keys, jumps, ropes with no attack and no loot press)
What it prints:
  shares    each episode kind: how many a minute, its length, its share of the time (shoot and loot may overlap)
  together  potion presses inside a shoot run / a loot run / a move / an idle; loot presses inside a shoot run; the
            attack presses lost around a potion (the gap that holds a potion against the gaps that hold none)
  order     what follows what (shoot -> loot -> move ...), with the gap between them
  loot      (state) at a loot run's first press: the nearest resting drop; from the EXP step before it: seconds, and
            how far we were from that drop when the mob died; drops left lying when we walked off
  buffs     the gaps between buff episodes, presses in one, the shooting pause around it, what was near (state)
  idle      each pause of 2 s or more: its length, where (stand / rope, node), HP and MP shares, the nearest live
            mob, what ended it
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
from keys_anatomy import ROLES, dec  # noqa: E402

SHOOT_GAP_S, LOOT_GAP_S, BUFF_GAP_S, IDLE_S, SWING_S = 1.0, 0.4, 3.0, 1.0, 0.7


def runs(ts, gap, tail=0.0):
    out = []
    for t in ts:
        if out and t - out[-1][1] < gap:
            out[-1][1] = t
            out[-1][2] += 1
        else:
            out.append([t, t, 1])
    return [(a, b + tail, n) for a, b, n in out]


def inside(eps, t):
    i = bisect.bisect_right([e[0] for e in eps], t) - 1
    return i >= 0 and eps[i][0] <= t <= eps[i][1]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--roles", default="assassin", choices=sorted(ROLES))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    roles = ROLES[a.roles]
    res = {}
    for cap in a.caps:
        cp = Cap(cap)
        dur = cp.dur
        by = collections.defaultdict(list)
        for k, r in roles.items():
            by[r] += [t0 for t0, _ in cp.pr.get(k, [])]
        for r in by:
            by[r].sort()
        shoot = runs(by["attack"], SHOOT_GAP_S, SWING_S)
        loot = runs(by["loot"], LOOT_GAP_S, 0.1)
        buff = runs(by["buff"], BUFF_GAP_S, 0.3)
        pots = sorted(by["hp"] + by["mp"])
        # idle: no key down
        idle, seen, t_prev = [], set(), None
        for e in cp.keys:
            if e["down"]:
                if not seen and t_prev is not None and e["t"] - t_prev >= IDLE_S:
                    idle.append((t_prev, e["t"], e["key"]))
                seen.add(e["key"])
            else:
                seen.discard(e["key"])
                if not seen:
                    t_prev = e["t"]
        print(f"\n=== {cap} ({cp.stay['name']}, {dur / 60:.1f} min)")
        # ------------------------------------------------------------ shares
        grid = np.arange(0, dur, 0.05)
        lab = np.full(len(grid), "move", dtype=object)

        def paint(eps, name):
            for e in eps:
                lab[int(e[0] / 0.05):int(e[1] / 0.05) + 1] = name
        paint([(x[0], x[1]) for x in idle], "idle")
        paint(loot, "loot")
        paint(shoot, "shoot")
        paint(buff, "buff")
        both = np.zeros(len(grid), bool)
        for e in loot:
            for s in shoot:
                lo, hi = max(e[0], s[0]), min(e[1], s[1])
                if hi > lo:
                    both[int(lo / 0.05):int(hi / 0.05) + 1] = True
        sh = collections.Counter(lab)
        print("[shares] of the time: " + ", ".join(f"{k} {v / len(grid):.1%}" for k, v in sh.most_common())
              + f"; shoot and loot at once {both.mean():.1%}")
        for name, eps in (("shoot", shoot), ("loot", loot), ("buff", buff), ("idle", idle)):
            L = [e[1] - e[0] for e in eps]
            N = [e[2] for e in eps] if name != "idle" else []
            print(f"  {name:5s}: {len(eps)} = {len(eps) / dur * 60:.1f} a minute; length {dec(L, 2)[1::2]} s"
                  + (f"; presses in one {dec(N, 0)[1::2]}" if N else ""))
        print(f"  potion presses {len(pots)} = {len(pots) / dur * 60:.1f} a minute")
        res[cap] = {"shares": {k: v / len(grid) for k, v in sh.items()}, "both": float(both.mean()),
                    "n": {"shoot": len(shoot), "loot": len(loot), "buff": len(buff), "idle": len(idle), "potion": len(pots)}}
        # ------------------------------------------------------------ together
        where = collections.Counter()
        for t in pots:
            where["shoot" if inside(shoot, t) else "loot" if inside(loot, t) else
                  "idle" if any(i0 <= t <= i1 for i0, i1, _ in idle) else "move"] += 1
        at = by["attack"]
        gaps_with, gaps_without = [], []
        for t0, t1 in zip(at, at[1:]):
            if t1 - t0 < 1.5:
                (gaps_with if any(t0 < p < t1 for p in pots) else gaps_without).append(t1 - t0)
        lz = sum(1 for t in by["loot"] if inside(shoot, t))
        print(f"[together] potion presses inside: {dict(where)}; attack-press gaps (under 1.5 s) holding a potion "
              f"press: n {len(gaps_with)} median {np.median(gaps_with) if gaps_with else float('nan'):.3f} s, holding "
              f"none: n {len(gaps_without)} median {np.median(gaps_without):.3f} s")
        print(f"  loot presses inside a shoot run: {lz} of {len(by['loot'])}; shoot runs with a loot press inside: "
              f"{sum(1 for s in shoot if any(s[0] <= t <= s[1] for t in by['loot']))} of {len(shoot)}")
        # where in the chord cycle a potion press falls: seconds after the last attack press
        ph = [t - at[bisect.bisect_right(at, t) - 1] for t in pots if bisect.bisect_right(at, t) > 0
              and t - at[bisect.bisect_right(at, t) - 1] < 1.0]
        print(f"  a potion press, seconds after the last attack press (under 1 s): {dec(ph, 2)}")
        res[cap]["together"] = {"potion_where": dict(where), "gap_with": float(np.median(gaps_with)) if gaps_with else None,
                                "gap_without": float(np.median(gaps_without)), "loot_in_shoot": lz}
        # ------------------------------------------------------------ order
        seq = sorted([(e[0], e[1], "shoot") for e in shoot] + [(e[0], e[1], "loot") for e in loot]
                     + [(e[0], e[1], "buff") for e in buff] + [(e[0], e[1], "idle") for e in idle])
        tr, gp = collections.Counter(), collections.defaultdict(list)
        for (a0, b0, k0), (a1, b1, k1) in zip(seq, seq[1:]):
            tr[(k0, k1)] += 1
            gp[(k0, k1)].append(a1 - b0)
        print("[order] what follows what (n, the gap's median s; negative = they overlap): " + ", ".join(
            f"{k0}->{k1}: {n} ({np.median(gp[(k0, k1)]):+.2f})" for (k0, k1), n in tr.most_common(9)))
        res[cap]["order"] = {f"{k0}->{k1}": n for (k0, k1), n in tr.items()}
        if not cp.has_state:
            continue
        # ------------------------------------------------------------ loot against the state
        kills = [cp.T[i] for i in range(1, cp.n) if cp.exp[i] is not None and cp.exp[i - 1] is not None
                 and cp.exp[i] > cp.exp[i - 1]]
        near0, since_kill = [], []
        for e in loot:
            i = cp.at(e[0])
            if np.isnan(cp.me[i, 0]):
                continue
            d = [np.hypot(x - cp.me[i, 0], y - cp.me[i, 1]) for x, y, _ in cp.drops[i]]
            near0.append(min(d) if d else np.nan)
            k = bisect.bisect_right(kills, e[0]) - 1
            if k >= 0:
                since_kill.append(e[0] - kills[k])
        nn = [x for x in near0 if not np.isnan(x)]
        print(f"[loot] at a loot run's first press: the nearest resting drop {dec(nn, 0)} px (none on screen: "
              f"{sum(1 for x in near0 if np.isnan(x))} of {len(near0)}); seconds since the EXP step before it "
              f"{dec(since_kill, 2)}")
        # drops on screen over time, and drops within reach that were NOT being looted
        nd = [len(d) for d in cp.drops]
        print(f"  resting drops on screen: mean {np.mean(nd):.2f}, p90 {np.percentile(nd, 90):.0f}, max {max(nd)}")
        # presses per drop: loot presses against the falls of the on-screen drop count near us
        res[cap]["loot"] = {"near_first": dec(nn, 0), "since_kill": dec(since_kill, 2)}
        # ------------------------------------------------------------ buffs
        if buff:
            bg = [b1[0] - b0[0] for b0, b1 in zip(buff, buff[1:])]
            ctx = []
            for e in buff:
                i = cp.at(e[0])
                near = sorted(np.hypot(m[2] - cp.me[i, 0], m[3] - cp.me[i, 1]) for m in cp.mobs[i] if m[5] in LIVE) \
                    if not np.isnan(cp.me[i, 0]) else []
                j0 = bisect.bisect_right(at, e[0]) - 1
                j1 = bisect.bisect_right(at, e[1])
                pause = (at[j1] - at[j0]) if 0 <= j0 and j1 < len(at) else None
                ctx.append((round(e[0], 1), e[2], round(near[0]) if near else None,
                            cp.PLACES[cp.place[i]] if cp.place[i] >= 0 else "?", round(pause, 2) if pause else None))
            print(f"[buffs] episodes {len(buff)}; gaps between them {[round(x, 1) for x in bg]} s; each (t, presses, "
                  f"nearest live mob px, place, the attack pause around it s): {ctx}")
            res[cap]["buffs"] = {"gaps": bg, "ctx": ctx}
        # ------------------------------------------------------------ idle against the state
        rows = []
        for i0, i1, key in idle:
            if i1 - i0 < 2.0:
                continue
            i = cp.at(i0 + 0.2)
            hp_s = cp.hp[i] / cp.hp_max[i] if cp.hp[i] is not None and cp.hp_max[i] else None
            mp_s = cp.mp[i] / cp.mp_max[i] if cp.mp[i] is not None and cp.mp_max[i] else None
            j = cp.at(i1)
            hp_e = cp.hp[j] / cp.hp_max[j] if cp.hp[j] is not None and cp.hp_max[j] else None
            near = sorted(np.hypot(m[2] - cp.me[i, 0], m[3] - cp.me[i, 1]) for m in cp.mobs[i] if m[5] in LIVE) \
                if not np.isnan(cp.me[i, 0]) else []
            on_node = sum(1 for m in cp.mobs[i] if m[5] in LIVE and m[4] == cp.node[i])
            lost = sum(max(0, (cp.hp[k - 1] or 0) - (cp.hp[k] or 0)) for k in range(i + 1, j + 1)
                       if cp.hp[k] is not None and cp.hp[k - 1] is not None)
            rows.append((round(i0, 1), round(i1 - i0, 1), cp.PLACES[cp.place[i]] if cp.place[i] >= 0 else "?",
                         int(cp.node[i]), hp_s and round(hp_s, 2), mp_s and round(mp_s, 2),
                         round(near[0]) if near else None, on_node, int(lost), hp_e and round(hp_e, 2), key))
        print(f"[idle] pauses of 2 s or more: {len(rows)} (t, length s, place, node, HP share, MP share, nearest live "
              f"mob px, live mobs on our node, HP lost in it, HP share at its end, the key that ended it):")
        for r in rows:
            print(f"    {r}")
        res[cap]["idle"] = rows
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
