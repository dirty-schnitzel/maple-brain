"""PLAN-tracker step 6: THE DYNAMIC VALUES MEASURED ON A CAPTURE - maplebrain/track/measure.py (SelfMeasure,
MobSpeed, Hits) and the facts registry (track/facts.py) over every frame of a capture's kept replay (dump.py), our
keys from the capture's keys.jsonl, the character from its profile.

    python tools/perc/track/replay_facts.py run CAP [--character NAME] [--mobs-from TAG] [--fresh]
    python tools/perc/track/replay_facts.py registry [--character NAME] [--map ID]     every fact with its source

`run` prints step 6's gate numbers: our walk / climb / jump, the swing length, what each potion gives, each mob
kind's speed factor, hits per kill, and the `fact` events the run gave. Us (track/us.py) runs here from the kept
replay's rows; the mobs are the real tracker's (replay_mobs.run, ~10 min for 30 minutes of play; kept in
OUT/<cap>_mobs.pkl and read back unless --fresh; `--mobs-from TAG`: a step-3 run's file OUT3/<cap>_TAG.pkl instead).

HITS PER KILL here is a STAND-IN for step 5's events (not built yet): a mob's hit or die pose that begins
HIT_S after a cast's key-down (PLAN-tracker measurement 6: 0.45-0.72 s for `q`) within NEAR px of us is "by us";
only mobs born faded in (seen from their start) with no other hit count. Step 5 feeds measure.Hits its events.
"""
import argparse
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import dump  # noqa: E402
from load import ASSETS, keys as key_log, map_of, name_of  # noqa: E402

from maplebrain.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "track-plan" / "step6"
OUT3 = corpus_root() / "work" / "track-plan" / "step3"
HIT_S = {"q": (0.45, 0.72), "w": (0.45, 0.95), "e": (0.03, 0.90)}       # measurement 6
NEAR = (220.0, 80.0)


def mob_rows(cap, fresh=False, tag=None):
    """Per frame the real tracker's seen mobs: [(n, t, [(id, kind, x, y, pose, node or None, born_how)])]."""
    if tag:
        p = OUT3 / f"{cap.replace('#', '_')}_{tag}.pkl"
        res = pickle.loads(p.read_bytes())
    else:
        p = OUT / f"{cap.replace('#', '_')}_mobs.pkl"
        if p.exists() and not fresh:
            return pickle.loads(p.read_bytes())
        import replay_mobs
        res = replay_mobs.run(cap)
    pose = {(n, i): ps for i, _, n, _, _, _, ps, _ in res["feet"]}
    out = []
    for r in res["rows"]:
        out.append((r["n"], r["t"], [(m["id"], m["mob"], m["x"], m["y"], pose[(r["n"], m["id"])],
                                      None if m["air"] else m["node"], m["born_how"])
                                     for m in r["mobs"] if (r["n"], m["id"]) in pose]))
    if not tag:
        OUT.mkdir(parents=True, exist_ok=True)
        p.write_bytes(pickle.dumps(out, protocol=pickle.HIGHEST_PROTOCOL))
    return out


def build(cap, character):
    import json
    from maplebrain import profile
    from maplebrain.config import Config
    from maplebrain.gamedata import load_skills
    from maplebrain.perception.vote import load_poses
    from maplebrain.track import facts as F
    from maplebrain.track.graph import Graph
    from maplebrain.track.kinds import kinds
    cfg = Config()
    prof = profile.load(character)
    mid = map_of(cap)
    mj = json.loads((ASSETS / "maps" / str(mid) / "map.json").read_text(encoding="utf-8"))
    g = Graph(mj, cfg.nav, cfg.track, edges=True)
    f = F.base(cfg)
    skills = load_skills()
    missing = F.add_profile(f, prof, skills)
    F.add_map(f, g.map_facts)
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in mj.get("mobs") or []}
    kd = kinds(mobs, load_poses(mid, ASSETS), f)
    F.bind_graph(f, g, cfg.nav)
    return cfg, prof, skills, g, f, kd, missing


def cmd_registry(character, mid):
    cap_like = None
    import json
    from maplebrain import profile
    from maplebrain.config import Config
    from maplebrain.gamedata import load_skills
    from maplebrain.perception.vote import load_poses
    from maplebrain.track import facts as F
    from maplebrain.track.graph import Graph
    from maplebrain.track.kinds import kinds
    cfg = Config()
    f = F.base(cfg)
    prof = profile.load(character)
    missing = F.add_profile(f, prof, load_skills())
    mj = json.loads((ASSETS / "maps" / str(mid) / "map.json").read_text(encoding="utf-8"))
    F.add_map(f, Graph(mj, cfg.nav, cfg.track, edges=False).map_facts)
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in mj.get("mobs") or []}
    kinds(mobs, load_poses(mid, ASSETS), f)
    rows = f.table()
    for r in rows:
        v = str(r["value"])
        print(f"{r['name']:<38} {v[:44]:<44} {r['unit'][:18]:<18} <- {r['source']}"
              + (f"  [the rule: {r['rule']} - {r['rule_source']}]" if r["rule"] is not None else ""))
    print(f"\n{len(rows)} facts, {sum(1 for r in rows if not r['source'])} without a source; {prof.name}'s skills the "
          f"client files lack: {missing or 'none'}")
    return cap_like


def cmd_run(cap, character, fresh, tag):
    from maplebrain.track.measure import Hits, MobSpeed, SelfMeasure
    from maplebrain.track.us import Us
    from replay_players import Facts
    a = time.perf_counter()
    cfg, prof, skills, g, f, kd, missing = build(cap, character)
    us = Us(g, cfg.track)
    sm = SelfMeasure(f, prof, skills)
    ms = MobSpeed(f, kd)
    hits = Hits(f)
    ks = sorted(key_log(cap), key=lambda k: k["t"])
    ki = 0
    d = dump.out_dir(cap)
    events, me, n_frames, cost = [], {}, 0, []
    edges0 = g.edges
    for kch in range(dump.meta(cap)["chunks"]):
        for r in pickle.loads((d / f"rows_{kch:03d}.pkl").read_bytes()):
            t = r["t"]
            evs = []
            while ki < len(ks) and ks[ki]["t"] <= t:
                evs.append(ks[ki])
                ki += 1
            us.update(Facts(r), evs)
            c0 = time.perf_counter()
            sm.update(t, us, evs)
            cost.append(time.perf_counter() - c0)
            if us.place.x is not None:
                me[r["n"]] = (us.place.x, us.place.y)
            events += f.drain()
            n_frames += 1
    b = time.perf_counter()
    print(f"{name_of(cap)} ({cap}): {n_frames} frames, {len(ks)} key events, character {prof.name}; us + measure "
          f"{b - a:.0f} s; SelfMeasure {1000 * np.mean(cost):.4f} ms a frame (p99 {1000 * np.percentile(cost, 99):.4f})")
    rep = sm.report()

    def dist(v, ps=(5, 25, 50, 75, 95)):
        return [round(float(np.percentile(v, p)), 1) for p in ps] if len(v) else None

    w = np.array(sm.walk.v)
    top = w[w >= 0.9 * np.percentile(w, 90)]
    print(f"WALK   {rep['us.walk_speed'][0]} px/s = the median of the {len(top)} windows at least 0.9 x the 90th "
          f"percentile ({np.percentile(w, 90):.1f}) of {len(w)} windows of 0.25 s (one walk key held throughout, "
          f"standing on one node, our tag seen on every frame); the plateau's p5/p25/p50/p75/p95 {dist(top)}; every "
          f"window: {dist(w)}")
    c = np.array(sm.climb.v)
    print(f"CLIMB  {rep['us.climb_speed'][0]} px/s (the plateau of {len(c)} windows on a rope, up / down held); "
          f"every window p5/p25/p50/p75/p95 {dist(c)}")
    print(f"JUMP   apex {rep['us.jump_apex'][0]} px (the median of {rep['us.jump_apex'][1]} level hops: "
          f"{dist(sm.apex.v)}); sideways {rep['us.jump_vx'][0]} px/s (the plateau of {rep['us.jump_vx'][1]}: "
          f"{dist(sm.jump_vx.v)})")
    sw = np.sort(np.array(sm.gaps))
    n_cast = Counter(k for _, k in sm.casts)
    print(f"SWING  the rule's {f['us.swing_s']} s (not measured since step 6b: replay_swing.py checks it); "
          f"{len(sw)} gaps <= 1.3 s between two '{sm.attack_key}' "
          f"casts' key-downs, the shortest {np.round(sw[:8], 3).tolist()}; casts found {dict(n_cast)} (the plan's: "
          f"q 500, e 78, w 10 - this module's cast finder is the stand-in for step 5's). In-swing presses left out by "
          f"the RULE's shortest stance x 0.995 = {sm.busy}; with nothing from the rule (two casts of one key-down "
          f"each): {len(sm.swing_sure)} gaps, the shortest {np.round(np.sort(sm.swing_sure)[:6], 3).tolist()}")
    for k, v in sm.potion.items():
        it = sm.items[k]
        print(f"POTION {k} ({it.name or '?'}, {it.use}): +{v.value()} on {dict(Counter(v.v).most_common(4))}")
    # ---- the mobs: the real tracker's records
    rows = mob_rows(cap, fresh, tag)
    born, seq = {}, {}
    for n, t, mobs in rows:
        for mid_, kind, x, y, pose, node, how in mobs:
            ms.sample(t, mid_, kind, x, y, pose, node)
            born.setdefault(mid_, how)
            anim = pose.rsplit("_", 1)[0]
            s = seq.setdefault(mid_, [kind, None, []])
            if anim != s[1] and anim in ("hit1", "die1") and not (s[1] == "hit1" and anim == "hit1"):
                s[2].append((t, anim, x, y, n))
            s[1] = anim
        events += f.drain()
    print(f"MOBS   from {'the step-3 run ' + tag if tag else 'track/mobs.py (replay_mobs.run)'}: {len(seq)} tracks seen")
    for i, (v, n) in ms.report().items():
        a_ = np.array(ms.val[i].v)
        print(f"   {kd[i].name} ({i}): the files' rule {kd[i].v_file:.1f} px/s, seen x {v} (the median of {n} "
              f"windows of 0.25 s in a move pose; p5/p25/p50/p75/p95 {[round(float(np.percentile(a_, p)), 2) for p in (5, 25, 50, 75, 95)]}) "
              f"= {v * kd[i].v_file:.1f} px/s; the registry's factor {f['mob.speed_x']}")
    # ---- hits per kill (the stand-in: see the docstring)
    casts = sorted(sm.casts)
    ct = np.array([c_[0] for c_ in casts])
    frames_me = me
    n_other = n_unseen = 0
    for mid_, (kind, _, evs) in seq.items():
        if born.get(mid_) != "faded in" or not evs or evs[-1][1] != "die1":
            n_unseen += bool(evs) and evs[-1][1] == "die1"
            continue
        mine, other = [], False
        for t, anim, x, y, n in evs:
            who = None
            for j in range(np.searchsorted(ct, t - 1.0), np.searchsorted(ct, t)):
                lo, hi = HIT_S.get(casts[j][1], (0.45, 0.72))
                p = frames_me.get(n)
                if lo <= t - casts[j][0] <= hi and p is not None and abs(x - p[0]) <= NEAR[0] and abs(y - p[1]) <= NEAR[1]:
                    who = casts[j]
            if who is None:
                other = True
                break
            mine.append((t, anim, who))
        if other:
            n_other += 1
            continue
        blows = []                                      # one hit = one cast (its hit pose, then maybe its die pose)
        for t, anim, who in mine:
            if not blows or blows[-1][1] != who:
                blows.append((t, who))
        for t, who in blows[:-1]:
            hits.on_hit(t, mid_, kind, who[1])
        hits.on_died(blows[-1][0], mid_, kind, blows[-1][1][1])
        events += f.drain()
    print(f"HITS PER KILL (stand-in for step 5's events): mobs seen from their fade-in to their death with every hit "
          f"in one of our casts' windows; left out: {n_other} with a hit outside our windows, {n_unseen} not born "
          f"faded in")
    for (kind, sk), cnt in hits.report().items():
        tot = sum(cnt.values())
        print(f"   {kd[kind].name} with '{sk}': {tot} kills, by hits {cnt}, mean {sum(k * v for k, v in cnt.items()) / tot:.2f}"
              f" -> the fact hits.{kind}.{sk} = {f.get(f'hits.{kind}.{sk}')}")
    # ---- the registry after the run
    th = g._thread
    if th is not None:
        th.join()
    print(f"FACT EVENTS: {len(events)}")
    for e in events:
        print(f"   t {e['t']:8.2f}  {e['name']}: {e['old']} -> {e['new']}   ({e['source']})")
    print(f"THE GRAPH: edges rebuilt on the worker {'yes' if g.edges is not edges0 else 'NO'}; built from walk "
          f"{g.edges.cfg.walk_speed}, climb {g.edges.cfg.climb_speed}, jump_vx {g.edges.cfg.jump_vx} "
          f"(the registry: {f['us.walk_speed']}, {f['us.climb_speed']}, {f['us.jump_vx']})")
    sp, parts, unknown = prof.speed_now(skills)
    walk = f["us.walk_speed"]
    print(f"SPEED  the profile's Speed {sp} ({'base' if not parts else parts}{'; level unknown: ' + ', '.join(unknown) if unknown else ''})"
          f" -> the rule 150 px/s x Speed / 100 = {1.5 * sp:.1f}; measured {walk} = Speed {walk / 1.5:.1f}")
    print(f"skills the profile names that the client files lack: {missing or 'none'}; total {time.perf_counter() - a:.0f} s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "registry"])
    ap.add_argument("cap", nargs="?")
    ap.add_argument("--character", default="JenkinsJob")
    ap.add_argument("--map", type=int, default=None)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--mobs-from", default=None, metavar="TAG")
    a = ap.parse_args()
    if a.cmd == "registry":
        cmd_registry(a.character, a.map or 42)
    else:
        cmd_run(a.cap, a.character, a.fresh, a.mobs_from)


if __name__ == "__main__":
    main()
