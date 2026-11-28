"""Brain plan (utility), measurement J2: THE KINDS OF JUMP-SHOT - for every cast made with a jump, which way we
travelled, which way we faced when the attack key went down, where the mob that reacted stood, and the walk keys
around the chord. Answers: is "jumping away from the mob we hit" a turn in the air (run, jump, turn, shoot back)?

    python tools/brain/jumpshot_kinds.py CAP [--show N] [--out FILE.json]

Kinds, by the walk keys (no state needed) and checked against the state where it exists:
  advance   the walk key held at the jump press is the side we face at the attack press, and it stays down
  turn      a walk key of the OTHER side goes down between 0.25 s before the jump press and the attack press
            (we travel one way and shoot the other: the flight keeps its direction, the turn changes the facing)
  stand     no walk key held at the jump press and none pressed before the attack press (straight up)
  tap       no walk key held at the jump press, one pressed (a tap or a hold) just before it or in the chord, on the
            side we face: a turn on the spot, or a start
With the state: the flight's dx against the facing, the reacted mob's side and distance per kind, and what follows a
shot of each kind (the next shot's kind: runs).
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
from keys_anatomy import dec  # noqa: E402


def classify(cp, tj, ta):
    """The kind of a jump-shot from the walk keys alone: (kind, travel side, facing side)."""
    W = cp.walk_presses()
    held = [k for k in ("left", "right") if cp.held(tj, k)]
    # walk key-downs in the window before the attack press
    inwin = [(t0, k) for t0, t1, k in W if tj - 0.25 <= t0 <= ta]
    last = [(t0, k) for t0, t1, k in W if t0 <= ta]
    face = (1 if last[-1][1] == "right" else -1) if last else 0
    travel = 0
    if held:
        # the key that was down first is the one we travel on
        first = min(((t0, k) for t0, t1, k in W if t0 <= tj and (t1 is None or t1 >= tj)), default=None)
        travel = 1 if first and first[1] == "right" else -1
    if not held and not inwin:
        return "stand", 0, face
    if travel and face and travel != face:
        return "turn", travel, face
    if inwin and travel == 0:
        return "tap", 0, face
    if inwin and any((1 if k == "right" else -1) != travel for _, k in inwin):
        return "turn", travel, face
    return "advance", travel, face


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--show", type=int, default=0, help="print the key events around the first N 'turn' shots")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    res = {}
    for cap in a.caps:
        cp = Cap(cap)
        J = sorted(cp.pr.get("shift", []))
        A = sorted(cp.pr.get("space", []))
        jt = [x[0] for x in J]
        shots = []
        for ta, tu in A:
            j = bisect.bisect_right(jt, ta + 0.25) - 1
            if j < 0 or abs(ta - jt[j]) > 0.25:
                shots.append(dict(t=ta, kind="ground", travel=0, face=0, tj=None))
                continue
            kind, travel, face = classify(cp, jt[j], ta)
            shots.append(dict(t=ta, kind=kind, travel=travel, face=face, tj=jt[j]))
        cnt = collections.Counter(s["kind"] for s in shots)
        print(f"\n{cap} ({cp.dur / 60:.1f} min): attack presses {len(shots)}: " +
              ", ".join(f"{k} {v} ({v / len(shots):.0%})" for k, v in cnt.most_common()))
        res[cap] = {"kinds": dict(cnt)}
        # runs: the next shot's kind
        trans = collections.Counter((s0["kind"], s1["kind"]) for s0, s1 in zip(shots, shots[1:]) if s1["t"] - s0["t"] < 1.0)
        print("  the next shot within 1 s, by kind (from -> to: n): " +
              ", ".join(f"{a_}->{b_}: {n}" for (a_, b_), n in trans.most_common(12)))
        # the turn's timing: the other-side key-down against the jump press and the attack press
        W = cp.walk_presses()
        tgap_j, tgap_a, thold = [], [], []
        for s in shots:
            if s["kind"] != "turn":
                continue
            other = [(t0, t1, k) for t0, t1, k in W if s["tj"] - 0.25 <= t0 <= s["t"]
                     and (1 if k == "right" else -1) == s["face"]]
            if other:
                t0, t1, k = other[-1]
                tgap_j.append(t0 - s["tj"])
                tgap_a.append(s["t"] - t0)
                if t1 is not None:
                    thold.append(t1 - t0)
        print(f"  turn shots: the turning key-down minus the jump press {dec(tgap_j, 3)} s")
        print(f"    the attack press minus the turning key-down {dec(tgap_a, 3)} s; the turning key's hold {dec(thold, 2)} s")
        res[cap]["turn"] = {"key_minus_jump": dec(tgap_j, 3), "attack_minus_key": dec(tgap_a, 3), "hold": dec(thold, 2)}
        if a.show:
            k = 0
            for s in shots:
                if s["kind"] == "turn" and k < a.show:
                    k += 1
                    ev = [(round(e["t"] - s["tj"], 3), e["key"], "v" if e["down"] else "^") for e in cp.keys
                          if s["tj"] - 0.6 <= e["t"] <= s["tj"] + 0.9]
                    print(f"    t {s['tj']:.2f} travel {s['travel']:+d} face {s['face']:+d}: " +
                          " ".join(f"{t:+.3f}{k_}{d}" for t, k_, d in ev))
        if not cp.has_state:
            continue
        # with the state: the flight's dx, the mob that reacted
        rows = collections.defaultdict(list)
        for s in shots:
            if s["tj"] is None:
                continue
            st = cp.step(cp.mp, s["t"], 0.35, -1)
            if st is None:
                continue
            i = cp.at(s["t"])
            if np.isnan(cp.me[i, 0]):
                continue
            i1 = cp.at(s["tj"] + 0.62)
            if np.isnan(cp.me[i1, 0]):
                continue
            fdx = cp.me[i1, 0] - cp.me[cp.at(s["tj"]), 0] if not np.isnan(cp.me[cp.at(s["tj"]), 0]) else np.nan
            mx, my = cp.me[i]
            before = {m[0]: m for m in cp.mobs[i]}
            hit = None
            k = i + 1
            while k < cp.n and cp.T[k] <= s["t"] + 0.9 and hit is None:
                if cp.T[k] >= s["t"] + 0.05:
                    for m in cp.mobs[k]:
                        b = before.get(m[0])
                        if b is not None and m[5] in ("hit", "dying") and b[5] in ("live", "tentative") \
                                and s["face"] * (b[2] - mx) > 0 and abs(b[3] - my) <= 130 and abs(b[2] - mx) <= 460:
                            hit = b
                            break
                k += 1
            near = sorted(abs(m[2] - mx) for m in cp.mobs[i] if m[5] in LIVE and abs(m[3] - my) <= 100)
            rows[s["kind"]].append(dict(fdx=fdx, face=s["face"], hit=hit, mx=mx, near=near[0] if near else None,
                                        n150=sum(1 for d_ in near if d_ <= 150), t=s["t"]))
        for kind, v in rows.items():
            hits = [r for r in v if r["hit"] is not None]
            d = [abs(r["hit"][2] - r["mx"]) for r in hits]
            fdx_face = [r["fdx"] * r["face"] for r in v if not np.isnan(r["fdx"])]
            print(f"  {kind:8s} casts {len(v):3d}: a mob in front reacted {len(hits)} ({len(hits) / max(len(v), 1):.0%}); "
                  f"its distance {dec(d, 0)[1::2]}; the flight's dx along the facing (+ = toward where we shoot) "
                  f"{dec(fdx_face, 0)[1::2]}; nearest live mob at the press {dec([r['near'] for r in v if r['near'] is not None], 0)[1::2]}; "
                  f"live mobs within 150 px: mean {np.mean([r['n150'] for r in v]):.2f}")
            res[cap][kind] = {"n": len(v), "hit": len(hits), "dist": dec(d, 0), "fdx_face": dec(fdx_face, 0)}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
