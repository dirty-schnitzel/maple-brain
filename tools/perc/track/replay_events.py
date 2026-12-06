"""PLAN-tracker step 5: THE EVENTS FROM A KEPT REPLAY - neuro/track/events.py over a capture, fed what it reads live:
our keys (keys.jsonl), the HUD's numbers, our feet and place (track/us.py), the REAL mob tracker's records (track/mobs.py
with the HP meters, step 5a) and the other trackers' events (us, the players, the spawn points, the drops) - graded.

    python tools/perc/track/replay_events.py cache CAP [CAP ...] [--jobs N]   the trackers over the kept replay -> a cache
    python tools/perc/track/replay_events.py run CAP [--character NAME]       events.py over the cache: the gate's numbers
    python tools/perc/track/replay_events.py l4                               L4 (by eye): the verdicts against the labels
    python tools/perc/track/replay_events.py sheet CAP corpse                 the loose corpse count's cases, a picture

`cache` runs replay_mobs.run (the tracker, us, the players, the spawn points; the meters: the real reader's
(replay_meters.py `read`) on an old kept replay, FrameFacts.meters on a new one) + track/drops.py, and keeps per frame
what events.py reads: OUT/<cap>_frames.pkl (OUT = CORPUS/work/track-plan/step5). The mob tracker's rows are compared
with step 5a's (t5a3) on the way when that file exists (step 3's rows unchanged). `run` feeds events.py from it, writes
OUT/<cap>_events.pkl and prints:
  casts      per key: key-downs -> cast / in swing / no mp / rope / cooldown / none; the casts by how (key / held /
             server); the gate: 500 / 78 / 10 (q / e / w) within 1 % on the 30-minute capture
  hud        every step's cause; "other" listed
  chance     the windows moved by -7, -5, -3, +3, +5, +7 s: the witnesses judged "another" that a moved window with
             the mob in reach would call ours -> the share of "by us" that is chance (<= 1 %)
  credit     the deaths' credit; against the EXP steps (solo: the offline grader, question 8 = (a)): an EXP step's
             candidates = deaths whose die pose began exp_die around it (proto_events `match_exp`); it pays them WHOLE
             when it equals the sum of their kinds' EXP (any subset); an `ours` death with no whole EXP step (<= 1 %),
             whole-EXP kills not `ours` (<= 2 %), partial steps against `shared` deaths (reported)
  hits       hits per kill by kind and skill (track/measure.Hits fed by the events), the meter as a hit's witness
  corpse     a dead body read as a live pose: a track born on a dying body (never on one frame with it) that dies
             again or is a new mob; step 5's loose count beside it (step 5b: its cases were two mobs, the sheet)
  overlap    hits and deaths while another track's body box overlaps the mob's (design 1), by verdict
"""
import argparse
import json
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
import load  # noqa: E402
import oldpickle  # noqa: E402   (step 5's saved events name maplebrain.*)

from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "track-plan" / "step5"
CHAR = {"20261126_200826_2#0": "Beeperz", "20261126_202434_4#0": "Beeperz"}   # the rest: JenkinsJob
REC = ("id", "kind", "confirmed", "state", "x", "y", "seen", "pose", "facing", "hp", "hp_t", "vis", "life")


class Rec:
    """A mob record as events.py reads it (track/state.Mob's fields), from the cache."""
    __slots__ = REC + ("hits", "last_hit_t", "last_hit_by")

    def __init__(self, v):
        for k, x in zip(REC, v):
            setattr(self, k, x)
        self.hits, self.last_hit_t, self.last_hit_by = 0, None, None


def path(cap, what) -> Path:
    return OUT / f"{cap.replace('#', '_')}_{what}.pkl"


# ------------------------------------------------------------------ cache: the trackers over the kept replay
def cache(cap):
    import replay_mobs
    from neuro.config import Config
    from neuro.track.drops import DropTracker, Fronts, Pictures
    cfg = Config()
    mp = load.Map(load.map_of(cap))
    kept_meters = None
    mt = None
    rp = Path(corpus_root()) / "work" / "track-plan" / "meter" / f"read_{cap}.pkl"
    if rp.exists():
        import replay_meters
        mt = replay_meters.read_back(cap)
    else:                                       # a new kept replay: the Perceiver's own meters
        kept_meters = {}
        for r in dump.rows(cap):
            kept_meters[r["n"]] = r["facts"].get("meters")
        mt = kept_meters
    keys = sorted(load.keys(cap), key=lambda k: k["t"])
    from neuro import profile
    pick = profile.load(CHAR.get(cap) or "JenkinsJob").roles().get("pickup")
    drops, me_us = [None], [None]
    frames, ki = [], [0]
    from neuro.track.graph import PLACES, Graph
    from neuro.track.us import Us
    from replay_players import Facts as PFacts

    def hook(r, f, ev, recs, evs, us):
        if drops[0] is None:
            g = Graph(mp.json, track=cfg.track, edges=False)
            drops[0] = DropTracker(Pictures.load(), Fronts.load(mp.id), g, pick, cfg.track)
            me_us[0] = Us(g, cfg.track)             # our place WITH our keys (a rope needs a grab key: live from
        t = r["t"]                                  # step 9 on); the tracker's Us (no keys) only sorts the tags
        k0 = ki[0]
        while ki[0] < len(keys) and keys[ki[0]]["t"] <= t:
            ki[0] += 1
        kk = keys[k0:ki[0]]
        dev = drops[0].update(f, ev, me=r["me_map"], keys=kk, mobs=recs, n=r["n"])
        fa = r["facts"]
        u = me_us[0]
        u.update(PFacts(r), kk)
        p = u.place
        me = (p.x, p.y) if u.seen and p is not None and p.x is not None else None
        place = PLACES[p.place] if me is not None else None
        frames.append((r["n"], t, fa.get("hp"), fa.get("mp"), fa.get("exp_points"), me, place,
                       [tuple(getattr(m, k) for k in REC) for m in recs], evs + dev, r["C"] is not None))
    a = time.perf_counter()
    res = replay_mobs.run(cap, meters=mt, hook=hook)
    same = None
    p3 = replay_mobs.out_path(cap, None, "t5a3")
    if p3.exists():                             # step 3's rows unchanged (the tracker untouched by step 5)
        old = oldpickle.loads(p3.read_bytes())["rows"]
        same = (len(old), sum(1 for x, y in zip(old, res["rows"]) if x["mobs"] == y["mobs"]))
    OUT.mkdir(parents=True, exist_ok=True)
    path(cap, "frames").write_bytes(pickle.dumps({"cap": cap, "map": mp.id, "frames": frames, "keys": keys,
                                                  "rows_same_t5a3": same, "stats": dict(res["stats"])},
                                                 protocol=pickle.HIGHEST_PROTOCOL))
    print(f"{cap}: {len(frames)} frames in {time.perf_counter() - a:.0f} s; the mob tracker's rows equal to t5a3's: "
          f"{same}", flush=True)


# ------------------------------------------------------------------ run: events.py over the cache
WHAT_IF = {}                                     # --meter-win "Rush=0.15,0.90;Slash Blast=0.20,1.00": a what-if only


def build(cap, character=None):
    from neuro import profile as P
    from neuro.config import Config
    from neuro.gamedata import load_skills
    from neuro.track import facts as registry
    from neuro.track.events import Events
    from neuro.track.measure import Hits
    prof = P.load(character or CHAR.get(cap) or "JenkinsJob")
    cfg = Config()
    cfg.events.meter_win.update(WHAT_IF)
    reg = registry.base(cfg)
    skills = load_skills()
    registry.add_profile(reg, prof, skills)
    mp = load.Map(load.map_of(cap))
    hits = Hits(reg)
    return Events(prof, skills, mp.mobs, reg.get("us.stance_ms"), cfg.events, hits=hits), hits, mp


def run(cap, character=None, verbose=True):
    d = oldpickle.loads(path(cap, "frames").read_bytes())
    ev, hits, mp = build(cap, character)
    keys = d["keys"]
    out, ki, recs_all = [], 0, {}
    pos = {}                                     # track id -> [(t, x, y, seen, pose, facing, kind, state)]
    me_all, a = [], time.perf_counter()
    for n, t, hp, mpv, exp, me, place, recs, evs, cam in d["frames"]:
        k0 = ki
        while ki < len(keys) and keys[ki]["t"] <= t:
            ki += 1
        rs = [Rec(v) for v in recs]
        for m in rs:
            pos.setdefault(m.id, []).append((t, m.x, m.y, m.seen, m.pose, m.facing, m.kind, m.state))
        me_all.append((t, me))
        e = ev.update(t, keys[k0:ki], {"hp": hp, "mp": mpv, "exp": exp} if cam or hp else
                      {"hp": hp, "mp": mpv, "exp": exp}, me, place, rs, evs)
        out += e
    out += ev.finish()
    T = np.array([f[1] for f in d["frames"]])
    N = [f[0] for f in d["frames"]]
    for x in out:                                # the frame the event happened on (not the one it was settled on)
        x["n"] = N[min(len(N) - 1, int(np.searchsorted(T, x["t"] - 1e-6)))]
    ms = (time.perf_counter() - a) / max(1, len(d["frames"])) * 1000
    res = {"cap": cap, "events": out, "casts": ev.all_casts, "presses": ev.casts.presses, "rules": ev.rules,
           "witnesses": ev.witnesses, "stats": dict(ev.stats), "ms": ms, "hits": hits.report(), "map": mp.id,
           "frames_n": len(d["frames"]), "t": [d["frames"][0][1], d["frames"][-1][1]], "rows_same": d["rows_same_t5a3"]}
    if verbose:
        report(cap, res, ev, pos, me_all, mp)   # (adds the chance, the grade, the corpse lists to res)
    path(cap, "events" + ("_whatif" if WHAT_IF else "")).write_bytes(pickle.dumps(res, protocol=pickle.HIGHEST_PROTOCOL))
    return res


def pct(v, ps=(5, 50, 95), nd=3):
    v = np.asarray([x for x in v if x is not None], float)
    return [round(float(np.percentile(v, p)), nd) for p in ps] if len(v) else None


def table(c) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda kv: -kv[1]))


# ------------------------------------------------------------------ the report
def report(cap, res, ev, pos, me_all, mp):
    E = res["events"]
    print(f"== {cap} ({load.name_of(cap)}): {res['frames_n']} frames, {res['t'][1] - res['t'][0]:.0f} s; events.py "
          f"{res['ms']:.3f} ms a frame (Python, the replay); the tracker's rows = t5a3's: {res['rows_same']}")
    print("   skills: " + "; ".join(f"{k} = {s.name} MP {s.mp}" + (f" HP {s.hp}" if s.hp else "") +
                                     f", busy {s.busy_s:.3f} s, swing {s.swing[0]:.3f}-{s.swing[1]:.3f}, land {s.land}, meter {s.mwin}"
                                     for k, s in res["rules"].items()))
    # casts
    print("\n-- CASTS")
    for key, s in res["rules"].items():
        c = Counter(p[2] for p in res["presses"] if p[1] == key)
        print(f"  {key} {s.name}: {sum(c.values())} key-downs -> {table(c)}")
    cs = res["casts"]
    print(f"  casts: {table(Counter(c.key for c in cs))}; by how: {table(Counter(f'{c.key} {c.how}' for c in cs))}")
    lag = {k: pct([c.t_mp - c.t for c in cs if c.key == k and c.how == 'key']) for k in res["rules"]}
    print(f"  key-down -> the MP step p5/50/95: {lag}")
    # hud
    print("\n-- THE HUD's STEPS")
    for stat in ("mp", "hp", "exp"):
        c = Counter(e["cause"] for e in E if e["ev"] == stat)
        print(f"  {stat}: {sum(c.values())} steps: {table(c)}")
    oth = [e for e in E if e["ev"] in ("hp", "mp", "exp") and e["cause"] == "other"]
    print(f"  'other' ({len(oth)}): " + "; ".join(f"{e['ev']} {e['d']:+d} frame {e['n']}" for e in oth[:12]))
    # hits
    hitsE = [e for e in E if e["ev"] == "mob_hit"]
    print(f"\n-- MOB_HIT: {len(hitsE)} blows: {table(Counter(e['by'] for e in hitsE))}; the killing blows "
          f"{table(Counter(e['by'] for e in hitsE if e['kill']))}")
    wit = Counter("+".join(sorted(e["how"])) for e in hitsE if e["by"] == "us")
    print(f"  our blows by their witnesses: {table(wit)}")
    print(f"  witnesses judged: {table(Counter((r.kind, by) for r, by, c in res['witnesses']))}")
    print(f"  stats: {res['stats']}")
    chance(res, ev, pos, me_all)
    credit(res, mp)
    print(f"\n-- HITS PER KILL (track/measure.Hits: our kills with one skill alone, from their first hit): {res['hits']}")
    meter_witness(res)
    corpse(res, pos)
    overlap(res, pos, ev)


def chance(res, ev, pos, me_all):
    """The control: every cast moved by -7 .. +7 s (our place and facing then): the witnesses judged 'another' that a
    moved window with the mob in reach would take."""
    from neuro.track.events import Cast
    W = [(r, by) for r, by, c in res["witnesses"] if by == "another"]
    us_n = sum(1 for r, by, c in res["witnesses"] if by == "us")
    T = np.array([t for t, _ in me_all])
    face = []
    for k in sorted(res.get("_keys", []), key=lambda k: k["t"]):
        pass
    cs = res["casts"]
    caught = []
    kinds = Counter()
    for shift in (-7.0, -5.0, -3.0, 3.0, 5.0, 7.0):
        n = 0
        for r, _ in W:
            P = pos.get(r.id)
            if not P:
                continue
            pt = np.array([p[0] for p in P])
            for c in cs:
                ct = c.t + shift
                if ct > r.t or ct < r.t_lo - 1.5:
                    continue
                i = int(np.searchsorted(T, ct))
                if i >= len(T):
                    continue
                me = me_all[i][1]
                j = int(np.searchsorted(pt, ct))
                if j >= len(P) or abs(P[j][0] - ct) > 0.05 or not P[j][3]:
                    continue
                if me is None:
                    continue
                # the judge's own box and window (events.py where / window: a throw's window follows the distance)
                rr, dist = ev.where(c.key, P[j][6], P[j][1] - me[0], P[j][2] - me[1], c.facing)
                if rr != "front":
                    continue
                lo, hi = ev.window(c.key, r.kind, dist)
                if r.t_lo <= c.t_hi + shift + hi and r.t >= ct + lo:
                    n += 1
                    kinds[r.kind] += 1
                    break
        caught.append(n)
    print(f"\n-- CHANCE (windows moved in time): of the {len(W)} witnesses judged 'another', {caught} fall in a moved "
          f"window with the mob in reach -> about {np.mean(caught):.1f} of the {us_n} 'by us' witnesses are chance "
          f"= {np.mean(caught) / max(1, us_n):.2%}; caught by witness kind (6 shifts): {table(kinds)}; 'another' by kind: "
          f"{table(Counter(r.kind for r, _ in W))}")
    res["chance"] = (caught, us_n)


def subsets(vals):
    out = {}
    n = len(vals)
    for m in range(1, 1 << n):
        s = sum(vals[i] for i in range(n) if m >> i & 1)
        out.setdefault(s, []).append([i for i in range(n) if m >> i & 1])
    return out


def credit(res, mp):
    """The deaths' credit against the EXP steps (solo captures only: the offline grader)."""
    from neuro.config import Events as C
    lo, hi = C().exp_die
    E = res["events"]
    deaths = [e for e in E if e["ev"] == "mob_died"]
    full = {k: int(((mp.mobs.get(k) or {}).get("info") or {}).get("exp") or 0) for k in mp.mobs}
    print(f"\n-- MOB_DIED: {len(deaths)} deaths; credit {table(Counter(e['credit'] for e in deaths))}; the killing blow "
          f"{table(Counter(e['by'] for e in deaths))}; the begin {table(Counter(e['how'] for e in deaths))}; "
          f"with a meter {sum(1 for e in deaths if e['meter'])}; kinds {table(Counter(e['kind'] for e in deaths))} "
          f"(EXP {full})")
    steps = [e for e in E if e["ev"] == "exp" and e["d"] > 0]
    dt = np.array([e["t"] for e in deaths])
    paid = {}                                    # death index -> (step, whole?)
    rows = Counter()
    kinds_exp = sorted({v for v in full.values() if v})

    def sums_of_kinds(r):                        # r = a sum of whole kills of the map's kinds (kills not seen)?
        ok = [True] + [False] * r
        for i in range(1, r + 1):
            ok[i] = any(i >= v and ok[i - v] for v in kinds_exp)
        return r >= 0 and ok[r]
    for st in steps:
        te = st["t"]
        cand = [k for k in range(len(deaths)) if deaths[k]["t"] >= te - hi and deaths[k]["t_lo"] <= te - lo]
        vals = [full.get(deaths[k]["kind"], 0) for k in cand]
        ss = subsets(vals) if len(cand) <= 8 else {}
        if st["d"] not in ss:                    # a mass kill: its last die poses begin later (measured: 0.3-0.45 s)
            c2 = [k for k in range(len(deaths)) if deaths[k]["t"] >= te - hi and deaths[k]["t_lo"] <= te + 0.6]
            v2 = [full.get(deaths[k]["kind"], 0) for k in c2]
            s2 = subsets(v2) if len(c2) <= 8 else {}
            if st["d"] in s2 and len(c2) > len(cand):
                cand, vals, ss = c2, v2, s2
                rows["(a mass kill: candidates up to 0.6 s after the step)"] += 1
        if st["d"] not in ss and cand and st["d"] > sum(vals) and sums_of_kinds(st["d"] - sum(vals)):
            for k in cand:                       # more kills than deaths seen: the seen ones are paid whole
                paid[k] = (st, True)
            rows["whole + kills not seen"] += 1
            continue
        if st["d"] in ss:
            use = ss[st["d"]]
            if len(use) == 1:
                for i in use[0]:
                    paid[cand[i]] = (st, True)
                rows["whole, one way"] += 1
            else:                                # several ways (proto_events `match_exp`): when the step needs no
                need = min(len(u) for u in use)  # more deaths than the `ours` candidates, those take it; fewer:
                ours_c = [i for i in range(len(cand)) if deaths[cand[i]]["credit"] == "ours"]   # every candidate
                take = ours_c if len(ours_c) >= need else sorted({i for u in use for i in u})   # keeps it (unsure)
                for i in take:
                    paid[cand[i]] = (st, True)
                rows["whole, several ways" + (" (ours take it)" if len(ours_c) >= need else " (unsure)")] += 1
        elif cand:
            for k in cand:
                paid.setdefault(k, (st, False))
            rows["a part" if st["d"] < max(vals + [0]) or len(cand) == 1 else "more than the candidates' sum"] += 1
        else:
            rows["no death seen"] += 1
    print(f"  EXP steps: {len(steps)}: {table(rows)}")
    ours = [k for k, e in enumerate(deaths) if e["credit"] == "ours"]
    no_whole = [k for k in ours if not (k in paid and paid[k][1])]
    print(f"  an `ours` death with no whole EXP step: {len(no_whole)} of {len(ours)} = {len(no_whole) / max(1, len(ours)):.2%} "
          f"(<= 1 %): " + "; ".join(f"frame {deaths[k].get('n')} ({deaths[k]['how']}, EXP "
                                     f"{'part ' + str(paid[k][0]['d']) if k in paid else 'none'})" for k in no_whole[:10]))
    whole = [k for k, v in paid.items() if v[1]]
    missed = [k for k in whole if deaths[k]["credit"] != "ours"]
    print(f"  whole-EXP kills not `ours`: {len(missed)} of {len(whole)} = {len(missed) / max(1, len(whole)):.2%} (<= 2 %): "
          f"{table(Counter(deaths[k]['credit'] + ' / ' + deaths[k]['by'] for k in missed))}; " +
          "; ".join(f"frame {deaths[k].get('n')} ({deaths[k]['credit']}, blow {deaths[k]['by']}, {deaths[k]['how']}, "
                    f"hits {deaths[k]['hits']})" for k in missed[:10]))
    part = [k for k, v in paid.items() if not v[1]]
    print(f"  deaths of a PARTIAL EXP step ({len(part)}): credit {table(Counter(deaths[k]['credit'] for k in part))}; "
          f"our share {[deaths[k]['share'] for k in part][:12]} against the step / the kind's EXP "
          f"{[round(paid[k][0]['d'] / max(1, full.get(deaths[k]['kind'], 1)), 2) for k in part][:12]}")
    sh = [k for k, e in enumerate(deaths) if e["credit"] == "shared"]
    print(f"  `shared` deaths ({len(sh)}): EXP {table(Counter('whole' if k in paid and paid[k][1] else 'a part' if k in paid else 'none' for k in sh))}")
    th = [k for k, e in enumerate(deaths) if e["credit"] == "theirs"]
    print(f"  `theirs` deaths ({len(th)}): EXP {table(Counter('whole' if k in paid and paid[k][1] else 'a part' if k in paid else 'none' for k in th))}")
    un = [k for k, e in enumerate(deaths) if e["credit"] == "unknown"]
    print(f"  `unknown` deaths ({len(un)}): EXP {table(Counter('whole' if k in paid and paid[k][1] else 'a part' if k in paid else 'none' for k in un))}")
    res["grade"] = {"ours": len(ours), "ours_no_whole": len(no_whole), "whole": len(whole), "missed": len(missed),
                    "part": len(part)}


def meter_witness(res):
    E = res["events"]
    us = [e for e in E if e["ev"] == "mob_hit" and e["by"] == "us"]
    m = sum(1 for e in us if any(h in ("mnew", "mfall") for h in e["how"]))
    p = sum(1 for e in us if any(h in ("hit", "die") for h in e["how"]))
    both = sum(1 for e in us if any(h in ("mnew", "mfall") for h in e["how"]) and any(h in ("hit", "die") for h in e["how"]))
    print(f"  the meter as a hit's witness: of our {len(us)} blows, the meter saw {m}, a pose {p}, both {both}; "
          f"another's blows seen by the meter falling: {sum(1 for e in E if e['ev'] == 'mob_hit' and e['by'] == 'another' and 'mfall' in e['how'])}")


def corpse(res, pos):
    """A dead body read as a live pose (step 5's check, made exact in step 5b): a track BORN ON a dying mob's body - its
    first sighting within 30 / 20 px of the place the dying mob was last seen, from 0.1 s before its die pose began to
    1.6 s after, and never seen on one frame together with the dying track (two bodies on one frame are two mobs) - that
    dies again within 1.6 s (a second death) or is a new mob (not faded in). The LOOSE count (step 5's: the second
    track's last place near the death, born after it; no two-bodies test) is printed beside it, every case listed: the
    sheet (`sheet CAP corpse`) shows them."""
    E = res["events"]
    deaths = [e for e in E if e["ev"] == "mob_died"]
    born = [e for e in E if e["ev"] == "mob_new"]
    second, new, loose2, loosen = [], [], [], []

    def on_body(d, q, x, y):
        seen_d = {round(p[0], 4) for p in pos.get(d["id"]) or [] if p[3]}
        return (abs(q[0][1] - x) <= 30 and abs(q[0][2] - y) <= 20 and d["t"] - 0.1 <= q[0][0] <= d["t"] + 1.6 and
                not any(round(p[0], 4) in seen_d for p in q))
    for d in deaths:
        P = pos.get(d["id"]) or []
        last = [p for p in P if p[3]]
        if not last:
            continue
        x, y = last[-1][1], last[-1][2]
        for d2 in deaths:
            if d2["id"] != d["id"] and 0 < d2["t"] - d["t"] <= 1.6:
                q = [p for p in pos.get(d2["id"]) or [] if p[3]]
                if q and abs(q[-1][1] - x) <= 30 and abs(q[-1][2] - y) <= 20 and q[0][0] >= d["t"] - 0.1:
                    loose2.append((d, d2))
                if q and on_body(d, q, x, y):
                    second.append((d, d2))
        for b in born:
            if b["id"] != d["id"] and 0 < b["t"] - d["t"] <= 1.6 and b.get("how") != "faded in":
                q = [p for p in pos.get(b["id"]) or [] if p[3]]
                if q and abs(q[0][1] - x) <= 30 and abs(q[0][2] - y) <= 20:
                    loosen.append((d, b))
                if q and on_body(d, q, x, y):
                    new.append((d, b))
    print(f"\n-- CORPSE TRACKS (born on a dying body, never on one frame with it): a second death {len(second)}"
          + "".join(f"; frame {a.get('n')} id {a['id']} -> {b['id']}" for a, b in second[:8]) +
          f"; a new mob (not faded in) {len(new)}" + "".join(f"; frame {a.get('n')} id {a['id']} -> {b['id']} ({b.get('how')})" for a, b in new[:8]))
    print(f"   the loose count (step 5's): second deaths {len(loose2)}"
          + "".join(f"; frame {a.get('n')} id {a['id']} -> {b['id']}" for a, b in loose2[:8]) +
          f"; new mobs {len(loosen)}" + "".join(f"; frame {a.get('n')} id {a['id']} -> {b['id']}" for a, b in loosen[:8]))
    res["corpse"] = (len(second), len(new), [(a.get("n"), a["id"], b["id"]) for a, b in second],
                     [(a.get("n"), a["id"], b["id"], b.get("how")) for a, b in new])
    res["corpse_loose"] = ([(a.get("n"), a["id"], b["id"], a["t"]) for a, b in loose2],
                           [(a.get("n"), a["id"], b["id"], a["t"]) for a, b in loosen])


def sheet_corpse(cap):
    """OUT/sheets/<cap>_corpse.png: every pair the loose corpse count lists, one row each - crops at the dying track's
    die pose, the other track's first sighting, +0.3 s and +0.6 s after it; the dying one boxed red, the other green."""
    import cv2
    res = oldpickle.loads(path(cap, "events").read_bytes())
    pairs = {(a, b): t for n, a, b, t in res["corpse_loose"][0] + res["corpse_loose"][1]}
    if not pairs:
        print("no pairs")
        return
    d = oldpickle.loads(path(cap, "frames").read_bytes())
    T = np.array([f[1] for f in d["frames"]])
    where = {}                                   # (id, n) -> (x, y, pose)
    for f in d["frames"]:
        for v in f[7]:
            r = dict(zip(REC, v))
            if r["id"] in {i for ab in pairs for i in ab} and r["seen"]:
                where[(r["id"], f[0])] = (r["x"], r["y"], r["pose"])
    first = {}
    for (i, n), v in sorted(where.items(), key=lambda kv: kv[0][1]):
        first.setdefault(i, n)
    want = {}
    for (a, b), t in pairs.items():
        nb = first.get(b)
        tb = T[[f[0] for f in d["frames"]].index(nb)] if nb is not None else t
        ns = [d["frames"][min(len(T) - 1, int(np.searchsorted(T, tt)))][0] for tt in (t, tb, tb + 0.3, tb + 0.6)]
        want[(a, b)] = ns
    rows_by_n = {r["n"]: r for r in dump.rows(cap) if any(r["n"] in ns for ns in want.values())}
    cl = load.clip(cap)
    W, H = 260, 200
    out = []
    for (a, b), ns in want.items():
        tiles = []
        for k, n in enumerate(ns):
            r = rows_by_n.get(n)
            img = cl.read(r["frame"]) if r else None
            t = np.zeros((H, W, 3), np.uint8)
            C = r["C"] if r else None
            ref = where.get((a, n)) or where.get((b, n)) or where.get((a, first.get(a))) or (0, 0, "")
            if img is not None and C is not None:
                cx, cy = int(ref[0] - C[0]), int(ref[1] - C[1]) - 40
                x0, y0 = cx - W // 2, cy - H // 2
                a0, a1, b0, b1 = max(0, x0), min(img.shape[1], x0 + W), max(0, y0), min(700, y0 + H)
                if a1 > a0 and b1 > b0:
                    t[b0 - y0:b1 - y0, a0 - x0:a1 - x0] = img[b0:b1, a0:a1]
                for i, col in ((a, (0, 0, 255)), (b, (0, 255, 0))):
                    p = where.get((i, n))
                    if p:
                        px, py = int(p[0] - C[0]) - x0, int(p[1] - C[1]) - y0
                        cv2.rectangle(t, (px - 28, py - 60), (px + 28, py + 3), col, 1)
                        cv2.putText(t, f"{i} {p[2]}", (px - 28, py + 16), 0, 0.38, col, 1)
            lab = ("the die pose", "2nd's first sighting", "+0.3 s", "+0.6 s")[k]
            cv2.putText(t, f"{lab}  frame {n}", (4, 14), 0, 0.42, (255, 255, 255), 1)
            tiles.append(t)
        out.append(np.hstack(tiles))
    p = OUT.parent / "step5b" / "sheets" / f"{cap.replace('#', '_')}_corpse.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(p), np.vstack(out))
    print(p)


def overlap(res, pos, ev):
    """Hits and deaths while another track's body box overlaps the mob's (design 1), by verdict."""
    E = res["events"]
    at = {}
    for tid, P in pos.items():
        for p in P:
            if p[3] and p[7] != "tentative":
                at.setdefault(round(p[0], 4), []).append((tid, p[1], p[2], p[6]))
    c = Counter()
    for e in E:
        if e["ev"] not in ("mob_hit", "mob_died"):
            continue
        here = at.get(round(e["t"], 4)) or []
        me = [h for h in here if h[0] == e["id"]]
        if not me:
            c[(e["ev"], "not seen then", e["by"])] += 1
            continue
        _, x, y, k = me[0]
        lt, rb = ev._body(k)
        hw = (rb[0] - lt[0]) / 2
        ov = any(h[0] != e["id"] and abs(h[1] - x) <= hw + (ev._body(h[3])[1][0] - ev._body(h[3])[0][0]) / 2
                 and abs(h[2] - y) <= 40 for h in here)
        c[(e["ev"], "overlapped" if ov else "alone", e["by"])] += 1
    print("\n-- OVERLAPS (another track's body over the mob's when the event began): " +
          "; ".join(f"{a} {b}: {table(Counter({w: v for (a2, b2, w), v in c.items() if a2 == a and b2 == b}))}"
                    for a in ("mob_hit", "mob_died") for b in ("alone", "overlapped", "not seen then")))
    res["overlap"] = dict(c)


# ------------------------------------------------------------------ L4
def cmd_l4():
    import json as J
    from neuro.config import CORPUS
    tot, agree, rows = 0, 0, Counter()
    bad = []
    for cap in ("20261121_000219_2#0", "20261120_235747_1#0"):
        p = Path(CORPUS) / "labels" / cap / "labels" / "L4.json"
        lab = J.loads(p.read_text(encoding="utf-8"))["frames"]
        res = oldpickle.loads(path(cap, "events" + ("_whatif" if WHAT_IF else "")).read_bytes())
        W = res["witnesses"]
        kept = {r["n"]: r for r in dump.rows(cap) if str(r["n"]) in lab}
        for n, v in lab.items():
            hb = v["hit_begin"]
            who = hb["who"]
            if who not in ("us", "other"):
                rows["? (not graded)"] += 1
                continue
            C = kept[int(n)]["C"]
            m = v["mobs"][0]
            fx, fy = m["feet"][0] + C[0], m["feet"][1] + C[1]
            kind = "die" if hb["pose"] == "die" else "hit"
            cand = [(abs(r.t - hb["t"]), r, by) for r, by, c in W
                    if r.kind in ("hit", "die") and abs(r.t - hb["t"]) <= 0.12]
            best = None
            for dtt, r, by in sorted(cand, key=lambda x: x[0]):
                if abs(r.x - fx) <= 40 or r.kind == "die":
                    best = (r, by)
                    break
            tot += 1
            if best is None:
                rows["no witness found"] += 1
                bad.append((cap, n, who, None))
                continue
            got = "us" if best[1] == "us" else "other" if best[1] == "another" else "?"
            if got == who:
                agree += 1
                rows["agree"] += 1
            else:
                rows[f"label {who}, events {got}"] += 1
                bad.append((cap, n, who, best[1]))
    print(f"L4 (answered cases): {agree} of {tot} = {agree / max(1, tot):.1%} (>= 95 %); {table(rows)}")
    for b in bad:
        print("   ", b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("caps", nargs="*")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--character", default=None)
    ap.add_argument("--meter-win", default=None, help='a what-if: "Rush=0.15,0.90;Slash Blast=0.20,1.00"')
    a = ap.parse_args()
    if a.meter_win:
        for part in a.meter_win.split(";"):
            k, v = part.split("=")
            WHAT_IF[k.strip()] = tuple(float(x) for x in v.split(","))
    if a.cmd == "cache":
        if a.jobs > 1 and len(a.caps) > 1:
            import subprocess
            ps = [subprocess.Popen([sys.executable, __file__, "cache", c]) for c in a.caps]
            for p in ps:
                p.wait()
        else:
            for c in a.caps:
                cache(c)
    elif a.cmd == "run":
        for c in a.caps:
            run(c, a.character)
    elif a.cmd == "l4":
        cmd_l4()
    elif a.cmd == "sheet" and len(a.caps) == 2 and a.caps[1] == "corpse":
        sheet_corpse(a.caps[0])


if __name__ == "__main__":
    main()
