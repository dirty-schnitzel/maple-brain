"""Brain plan (utility), measurement J: THE JUMP-SHOT - what the user's signature move is made of, from their keys and
the tracker's state of the same frames (the kept replay). Nothing decoded: no video, no GPU.

    python tools/brain/jumpshot.py CAP [--out FILE.json] [--R 400]

Per jump press (the jump key down): the take-off (the first air frame within 0.2 s), the landing (the first standing
or rope frame after it), air time, sideways travel, apex, the node left and the node landed on. Per attack press: is
it a cast (an MP step within 0.35 s), where it falls in the jump (seconds after the take-off, height above the
take-off at that frame), what was in the hit box (R px in front, a band in y) - of the ground we left and of our feet
at that frame - and which mob reacted (its state turned hit / dying 0.05-0.9 s later).

What it prints:
  jumps     how many, with a shot or without; air time, travel, apex; by what was held; same node or another
  phase     the attack press against the take-off: seconds, height; the cast's MP step after the press
  cadence   landing -> the next jump press; cast -> the next cast inside a run of jump-shots; run lengths
  heading   at a jump-shot: are we moving toward the mob that reacted, away from it, or straight up
  box       the mob that reacted at the press: dx in front, dy from our feet and from the floor we left; the punch
            zone (a mob within 65 px in front): jump-shots against ground shots; ground shots' context
  facing    the walk key before a shot: how long before, tap or hold; shots right after a change of direction
  choice    at a cast: the nearest live mob in front in the band - was it the one that reacted (the game's own pick)
  kills     casts a kill by kind; seconds between our kills; the cast after a kill (how soon, at what)
"""
import argparse
import bisect
import collections
import json
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from maplebrain.config import CORPUS  # noqa: E402
from keys_anatomy import dec, load_keys, presses, stay_dir  # noqa: E402

LIVE = ("live", "hit", "tentative")
CAST_WIN_S = 0.35


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cap")
    ap.add_argument("--R", type=float, default=400.0, help="the hit box's length in front, px")
    ap.add_argument("--band", type=float, default=80.0, help="the hit box's half height, px")
    ap.add_argument("--out", default=None)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    from capload import Cap
    cp = Cap(a.cap)
    stay, pr = cp.stay, cp.pr
    T, me, hp, mp, ex, mobs = cp.T, cp.me, cp.hp, cp.mp, cp.exp, cp.mobs
    n = cp.n
    dur = T[-1] - T[0]
    PLACES, place, node = cp.PLACES, cp.place, cp.node
    STAND, AIR, ROPE = cp.STAND, cp.AIR, cp.ROPE

    def at(t):
        return max(0, min(n - 1, bisect.bisect_right(T, t) - 1))

    def mp_step(t):
        i0 = at(t - 0.02)
        v0 = mp[i0]
        if v0 is None:
            return None
        j = i0
        while j + 1 < n and T[j + 1] <= t + CAST_WIN_S:
            j += 1
            if mp[j] is not None and mp[j] < v0:
                return v0 - mp[j], T[j] - t
        return None

    walk = sorted((t0, t1, k) for k in ("left", "right") for t0, t1 in pr.get(k, []))
    wt = [w[0] for w in walk]

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if walk[j][2] == "right" else -1, t - walk[j][0], walk[j]) if j >= 0 else (0, None, None)

    def held(t, k):
        return any(t0 <= t and (t1 is None or t1 >= t) for t0, t1 in pr.get(k, []))

    J = sorted(pr.get("shift", []))
    A = sorted(pr.get("space", []))
    jt = [x[0] for x in J]
    res = {"cap": a.cap, "minutes": round(dur / 60, 2)}

    # ---------------------------------------------------------------- jumps
    jumps = []
    for t0, t1 in J:
        i = at(t0)
        if place[i] == ROPE:
            jumps.append(dict(t=t0, kind="from rope"))
            continue
        k = i
        while k < n and T[k] <= t0 + 0.2 and place[k] != AIR:
            k += 1
        if k >= n or T[k] > t0 + 0.2 or place[k] != AIR:
            jumps.append(dict(t=t0, kind="no take-off" if place[i] == STAND else "in the air already"))
            continue
        land = k
        while land < n and place[land] in (AIR, -1) and T[land] < T[k] + 2.5:    # -1: our feet not known
            land += 1
        if land >= n or place[land] in (AIR, -1):
            jumps.append(dict(t=t0, kind="lost"))
            continue
        seg = me[k:land + 1]
        seg = seg[~np.isnan(seg[:, 0])]
        y0 = me[k - 1, 1] if k > 0 and not np.isnan(me[k - 1, 1]) else seg[0, 1]
        x0 = me[k - 1, 0] if k > 0 and not np.isnan(me[k - 1, 0]) else seg[0, 0]
        jumps.append(dict(t=t0, kind="jump", takeoff=T[k], land=T[land], air=T[land] - T[k], react=T[k] - t0,
                          dx=float(seg[-1, 0] - x0), apex=float(y0 - np.nanmin(seg[:, 1])),
                          n0=int(node[k - 1]) if k > 0 else 0, n1=int(node[land]), to=PLACES[place[land]],
                          y0=float(y0), x0=float(x0), ik=k, il=land,
                          held="+".join(kk for kk in ("left", "right", "up", "down") if held(t0, kk)) or "none"))
    kinds = collections.Counter(j["kind"] for j in jumps)
    real = [j for j in jumps if j["kind"] == "jump"]
    print(f"{a.cap}: {dur / 60:.1f} min; jump presses {len(J)} = {len(J) / dur * 60:.1f} a minute: {dict(kinds)}")
    same = [j for j in real if j["to"] == "stand" and j["n0"] == j["n1"]]
    other = [j for j in real if j["to"] == "stand" and j["n0"] != j["n1"]]
    rope = [j for j in real if j["to"] == "rope"]
    print(f"[jumps] landed on the same node {len(same)}, another node {len(other)}, a rope {len(rope)}")
    for name, grp in (("same node", same), ("another node", other)):
        if grp:
            print(f"  {name}: air {dec([j['air'] for j in grp], 2)[1::2]} s, |dx| {dec([abs(j['dx']) for j in grp], 0)[1::2]} px, "
                  f"apex {dec([j['apex'] for j in grp], 0)[1::2]} px, press -> take-off {dec([j['react'] for j in grp], 3)[1::2]} s")
    flat = [j for j in same if abs(j["dx"]) >= 20]
    still = [j for j in same if abs(j["dx"]) < 20]
    print(f"  same node: moving {len(flat)} (|dx| p50 {np.median([abs(j['dx']) for j in flat]):.0f} px, "
          f"{np.median([abs(j['dx']) / j['air'] for j in flat]):.0f} px/s), straight up {len(still)}")
    res["jumps"] = {"kinds": dict(kinds), "same": len(same), "other": len(other), "rope": len(rope),
                    "air": dec([j["air"] for j in same], 3), "dx": dec([abs(j["dx"]) for j in same], 0),
                    "apex": dec([j["apex"] for j in same], 0), "moving": len(flat), "up": len(still)}

    # ---------------------------------------------------------------- casts and their phase in the jump
    casts = []
    for t0, t1 in A:
        st = mp_step(t0)
        i = at(t0)
        ji = bisect.bisect_right(jt, t0 + 0.25) - 1
        jmp = None
        if ji >= 0 and abs(t0 - jt[ji]) <= 0.25:
            jmp = next((j for j in jumps if j["t"] == jt[ji]), None)
        elif ji >= 0:
            # an attack later in a jump still counts as in the air: the last real jump whose flight holds t0
            for j in reversed(real):
                if j["takeoff"] <= t0 <= j["land"]:
                    jmp = j
                    break
                if j["land"] < t0 - 3:
                    break
        casts.append(dict(t=t0, up=t1, cast=st is not None, mp=st[0] if st else None, mp_lag=st[1] if st else None,
                          i=i, jump=jmp, chord=ji >= 0 and abs(t0 - jt[ji]) <= 0.25,
                          place=PLACES[place[i]] if place[i] >= 0 else "unknown"))
    conf = [c for c in casts if c["cast"]]
    print(f"\n[phase] attack presses {len(casts)}: casts (an MP step) {len(conf)}; pressed with a jump (chord, 0.25 s) "
          f"{sum(c['chord'] for c in casts)}; casts with a jump {sum(1 for c in conf if c['chord'])}, "
          f"in a flight without a chord {sum(1 for c in conf if not c['chord'] and c['jump'])}, "
          f"on the ground {sum(1 for c in conf if not c['jump'])}")
    ph = [c["t"] - c["jump"]["takeoff"] for c in conf if c["jump"] and c["jump"]["kind"] == "jump"]
    hgt = [c["jump"]["y0"] - me[c["i"], 1] for c in conf if c["jump"] and c["jump"]["kind"] == "jump"
           and not np.isnan(me[c["i"], 1])]
    print(f"  attack press minus take-off (s): {dec(ph, 3)}")
    print(f"  our height above the take-off at the press (px): {dec(hgt, 0)}")
    print(f"  the MP step after the press (s): {dec([c['mp_lag'] for c in conf], 3)}")
    # where in the flight the cast's MP step shows = when the swing begins for the server
    ph2 = [(c["t"] + c["mp_lag"] - c["jump"]["takeoff"]) / max(c["jump"]["air"], 1e-3) for c in conf
           if c["jump"] and c["jump"]["kind"] == "jump"]
    print(f"  the MP step's place in the flight (0 = take-off, 1 = landing): {dec(ph2, 2)}")
    res["phase"] = {"press_minus_takeoff": dec(ph, 3), "height": dec(hgt, 0),
                    "mp_lag": dec([c["mp_lag"] for c in conf], 3), "n_cast": len(conf),
                    "cast_chord": sum(1 for c in conf if c["chord"]), "cast_ground": sum(1 for c in conf if not c["jump"])}

    # ---------------------------------------------------------------- cadence
    lt = sorted(j["land"] for j in real)
    nxt = []
    for j in real:
        k = bisect.bisect_right(jt, j["land"] - 0.15)
        if k < len(jt) and jt[k] - j["land"] < 3:
            nxt.append(jt[k] - j["land"])
    print(f"\n[cadence] landing -> the next jump press (s; negative = pressed before landing): {dec(nxt, 3)}; "
          f"within 0.1 s: {sum(1 for x in nxt if x < 0.1)} of {len(nxt)}")
    ct = [c["t"] for c in conf]
    cg = np.diff(ct)
    runs, cur = [], 1
    for gp in cg:
        if gp < 1.0:
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    runs.append(cur)
    print(f"  cast -> cast (s): {dec([x for x in cg if x < 3], 3)}; runs of casts with gaps under 1 s: "
          f"n {len(runs)}, casts a run {dec(runs, 0)[1::2]} (longest {max(runs)})")
    print(f"  the fastest steady rhythm: gaps of 0.55-0.80 s: {sum(1 for x in cg if 0.55 <= x <= 0.8)} of {len(cg)}, "
          f"median {np.median([x for x in cg if 0.55 <= x <= 0.8]):.3f} s; jump air time median "
          f"{np.median([j['air'] for j in same]):.3f} s")
    res["cadence"] = {"land_to_jump": dec(nxt, 3), "cast_gap": dec([x for x in cg if x < 3], 3),
                      "runs": dec(runs, 0), "n_runs": len(runs)}

    # ---------------------------------------------------------------- the mob that reacted, the box, the heading
    def reacted(c):
        """The mob whose state turns hit / dying 0.05-0.9 s after the press, live before: nearest in front first."""
        i0 = c["i"]
        before = {m[0]: m for m in mobs[i0]}
        i = i0 + 1
        found = []
        seen_ids = set()
        while i < n and T[i] <= c["t"] + 0.9:
            if T[i] >= c["t"] + 0.05:
                for m in mobs[i]:
                    b = before.get(m[0])
                    if b is not None and m[0] not in seen_ids and m[5] in ("hit", "dying") and b[5] in ("live", "tentative"):
                        found.append((b, T[i] - c["t"], m[5]))
                        seen_ids.add(m[0])
            i += 1
        return found

    rows = []
    for c in conf:
        if np.isnan(me[c["i"], 0]):
            continue
        f, since, w = facing(c["t"])
        mx, my = me[c["i"]]
        gy = c["jump"]["y0"] if c["jump"] and c["jump"]["kind"] == "jump" and c["jump"]["takeoff"] <= c["t"] + 0.3 \
            else my
        live = [m for m in mobs[c["i"]] if m[5] in LIVE]
        front = sorted(((m[2] - mx) * f, m) for m in live if f and (m[2] - mx) * f > 0 and abs(m[3] - gy) <= a.band
                       and (m[2] - mx) * f <= a.R)
        back = sorted((-(m[2] - mx) * f, m) for m in live if f and (m[2] - mx) * f < 0 and abs(m[3] - gy) <= a.band
                      and -(m[2] - mx) * f <= a.R)
        rc = reacted(c)
        # the reaction that fits a shot: in front, in the band (of the ground we left)
        fit = [(b, lag, st) for b, lag, st in rc if f and 0 < (b[2] - mx) * f <= a.R + 60 and abs(b[3] - gy) <= a.band + 40]
        rows.append(dict(c=c, f=f, since=since, w=w, mx=mx, my=my, gy=gy, front=front, back=back, rc=rc, fit=fit))
    hit = [r for r in rows if r["fit"]]
    print(f"\n[box] casts with our feet known {len(rows)}: a mob in front in the box reacted {len(hit)}; "
          f"none did {len(rows) - len(hit)} (of those a mob was in the box in front: "
          f"{sum(1 for r in rows if not r['fit'] and r['front'])}, none in the box: "
          f"{sum(1 for r in rows if not r['fit'] and not r['front'])})")
    dxh = [(r["fit"][0][0][2] - r["mx"]) * r["f"] for r in hit]
    dyf = [r["fit"][0][0][3] - r["my"] for r in hit]
    dyg = [r["fit"][0][0][3] - r["gy"] for r in hit]
    print(f"  the mob that reacted: dx in front {dec(dxh, 0)}")
    print(f"    dy from our feet at the press {dec(dyf, 0)}; dy from the floor we left {dec(dyg, 0)}")
    print(f"    press -> its reaction (s): {dec([r['fit'][0][1] for r in hit], 3)}")
    # reaction delay against distance: the star's flight
    if len(hit) > 30:
        xs_, ys_ = np.array(dxh), np.array([r["fit"][0][1] for r in hit])
        A_ = np.vstack([xs_, np.ones(len(xs_))]).T
        sl, ic = np.linalg.lstsq(A_, ys_, rcond=None)[0]
        print(f"    reaction = {ic:.3f} s + {1000 * sl:.2f} ms per px (a star at ~{1 / max(sl, 1e-6):.0f} px/s)")
    # the nearest in front: is it the one that reacted
    same_first = sum(1 for r in hit if r["front"] and r["front"][0][1][0] == r["fit"][0][0][0])
    rank = collections.Counter()
    for r in hit:
        ids = [m[0] for _, m in r["front"]]
        rank[ids.index(r["fit"][0][0][0]) + 1 if r["fit"][0][0][0] in ids else 0] += 1
    print(f"[choice] the mob that reacted was the nearest in the box in front on {same_first} of {len(hit)}; its rank "
          f"by distance: {sorted(rank.items())} (0 = not in the box as drawn)")
    nfront = collections.Counter(min(len(r["front"]), 4) for r in rows)
    print(f"  live mobs in the box in front at a cast: {sorted(nfront.items())} (4 = 4 or more); "
          f"behind: {sorted(collections.Counter(min(len(r['back']), 4) for r in rows).items())}")
    res["box"] = {"n": len(rows), "hit": len(hit), "dx": dec(dxh, 0), "dy_feet": dec(dyf, 0), "dy_ground": dec(dyg, 0),
                  "nearest_first": same_first, "rank": sorted(rank.items())}
    # the punch zone
    pz = [r for r in rows if r["front"] and r["front"][0][0] < 65]
    npz = [r for r in rows if not (r["front"] and r["front"][0][0] < 65)]
    print(f"[punch] casts with a live mob within 65 px in front: {len(pz)}, of them with a jump "
          f"{sum(1 for r in pz if r['c']['jump'])}; the others {len(npz)}, with a jump {sum(1 for r in npz if r['c']['jump'])}")
    gr = [r for r in rows if not r["c"]["jump"]]
    print(f"  ground casts {len(gr)}: nearest in front {dec([r['front'][0][0] for r in gr if r['front']], 0)[1::2]}; "
          f"none in the box in front {sum(1 for r in gr if not r['front'])}; a walk key held "
          f"{sum(1 for r in gr if held(r['c']['t'], 'left') or held(r['c']['t'], 'right'))}; on a rope "
          f"{sum(1 for r in gr if r['c']['place'] == 'rope')}")
    res["punch"] = {"close": len(pz), "close_jump": sum(1 for r in pz if r["c"]["jump"]), "far": len(npz),
                    "far_jump": sum(1 for r in npz if r["c"]["jump"]), "ground": len(gr)}
    # heading: at a jump-shot that hit, the jump's dx against the mob's side
    head = collections.Counter()
    close_d = []
    for r in hit:
        j = r["c"]["jump"]
        if not j or j["kind"] != "jump":
            continue
        tdx = r["fit"][0][0][2] - r["mx"]
        if abs(j["dx"]) < 20:
            head["straight up"] += 1
        elif j["dx"] * tdx > 0:
            head["toward"] += 1
            close_d.append(abs(tdx))
        else:
            head["away"] += 1
    print(f"[heading] jump-shots that hit, the jump against the mob: {dict(head)}")
    if a.debug:
        for r in hit[:40]:
            j = r['c']['jump']
            if j and j['kind'] == 'jump':
                print('   dbg', round(r['c']['t'], 2), 'f', r['f'], 'jump t', round(j['t'], 2), 'dx', round(j['dx']), 'air', round(j['air'], 2), 'tdx', round(r['fit'][0][0][2] - r['mx']), 'x0', round(j['x0']), 'mx', round(r['mx']))
    away_d = [abs(r["fit"][0][0][2] - r["mx"]) for r in hit if r["c"]["jump"] and r["c"]["jump"]["kind"] == "jump"
              and abs(r["c"]["jump"]["dx"]) >= 20 and r["c"]["jump"]["dx"] * (r["fit"][0][0][2] - r["mx"]) < 0]
    print(f"  the mob's distance when jumping toward it {dec(close_d, 0)[1::2]}, away from it {dec(away_d, 0)[1::2]}")
    res["heading"] = dict(head)

    # ---------------------------------------------------------------- facing
    since = [r["since"] for r in rows if r["since"] is not None]
    tapb = sum(1 for r in rows if r["w"] and r["w"][1] is not None and r["w"][1] - r["w"][0] < 0.2
               and r["since"] is not None and r["since"] < 0.6)
    turn = 0
    for r in rows:
        j = bisect.bisect_right(wt, r["c"]["t"]) - 1
        if j >= 1 and walk[j][2] != walk[j - 1][2] and r["since"] < 0.5:
            turn += 1
    print(f"\n[facing] the last walk key-down before a cast: {dec(since, 2)} s before; a tap (under 0.2 s) in the 0.6 s "
          f"before: {tapb}; a change of direction in the 0.5 s before: {turn} of {len(rows)}")
    wheld = sum(1 for r in rows if held(r["c"]["t"], "left") or held(r["c"]["t"], "right"))
    print(f"  a walk key held at the cast: {wheld} of {len(rows)}")
    res["facing"] = {"since": dec(since, 2), "tap_before": tapb, "turn_before": turn, "walk_held": wheld}

    # ---------------------------------------------------------------- kills
    kills = []
    for i in range(1, n):
        if ex[i] is not None and ex[i - 1] is not None and ex[i] > ex[i - 1]:
            kills.append((T[i], ex[i] - ex[i - 1]))
    kt = [k[0] for k in kills]
    kg = np.diff(kt)
    print(f"\n[kills] EXP steps {len(kills)} = {len(kills) / dur * 60:.1f} a minute; casts {len(conf)} = "
          f"{len(conf) / max(len(kills), 1):.2f} a step; seconds between EXP steps {dec(kg, 2)}")
    # how many casts ended in an EXP step (the kill shot), and the cast after a kill
    after = []
    for t in kt:
        k = bisect.bisect_right(ct, t)
        if k < len(ct):
            after.append(ct[k] - t)
    print(f"  an EXP step -> our next cast (s): {dec([x for x in after if x < 5], 2)}")
    busy = sum(min(x, 0.75) for x in cg) + 0.75
    print(f"  time inside a swing (0.75 s a cast, overlaps cut): {busy / dur:.1%} of the capture")
    res["kills"] = {"steps": len(kills), "per_min": len(kills) / dur * 60, "gap": dec(kg, 2),
                    "after_kill": dec([x for x in after if x < 5], 2), "swing_share": busy / dur}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
