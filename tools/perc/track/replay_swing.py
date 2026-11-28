"""PLAN-tracker step 6b: THE ONE CHECK of the swing rule on the user's held-key recordings (label `swing`). A held
attack key casts back to back, so the gap between two casts IS the skill's stance length. A cast = an MP step of
exactly the skill's cost during the hold (a recovery tick in the same repaint: the cost less a recovery step seen on
the capture); the plain attack costs no MP and perception reads no pose of ours: not measured.

    python tools/perc/track/replay_swing.py CAP [--character NAME] [--kept s6b]

Per hold: the casts, the gaps' p10 / p50 / p90, and two steadier numbers the gate does not use - the mean over the
whole hold ((last - first) / (n - 1): each MP step's server delay counts only at the two ends) and the least-squares
slope of step time on cast number. Against the rule (maplebrain/brain/reach.py stance_ms) per stance of the weapon at
the tier now (profile.attack_speed_now: the weapon's attackSpeed + a running Booster's change), FRAME-EXACT and
ROUNDED UP TO 30 ms. The gate (PLAN-tracker step 6b): each MP skill's median within 17 ms (one frame) of one of the
two, the same for every skill; the Booster's change = 2 tiers. A buff counts as running from its cast (its MP step
after its key) for its `time` s (Skill.img at the profile's level).
"""
import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import dump  # noqa: E402
from load import keys as key_log, name_of  # noqa: E402

FRAME_S = 1 / 60
TOL_MS = 17                     # the gate: one frame
CAST_STEP_S = 0.35              # an MP step this long after the key-down belongs to it (seen 0.15-0.24 s)


def holds(keys: list, wanted: set) -> list:
    """[(key, t down, t up)] of the wanted keys, in order."""
    out, down = [], {}
    for k in sorted(keys, key=lambda k: k["t"]):
        if k["key"] not in wanted:
            continue
        if k["down"]:
            down.setdefault(k["key"], k["t"])
        elif k["key"] in down:
            out.append((k["key"], down.pop(k["key"]), k["t"]))
    return out


def mp_steps(rows: list) -> list:
    """[(t, MP step, HP step on the same frame)] - every frame whose MP differs from the frame before."""
    out, prev = [], None
    for r in rows:
        f = r["facts"]
        if f.get("mp") is None or f.get("hp") is None:
            continue
        if prev is not None and f["mp"][0] != prev[0]:
            out.append((r["t"], f["mp"][0] - prev[0], f["hp"][0] - prev[1]))
        prev = (f["mp"][0], f["hp"][0])
    return out


def stats(gaps):
    g = np.asarray(gaps, float)
    return [round(float(x), 3) for x in np.percentile(g, [10, 50, 90])] if len(g) else [None] * 3


def fit(value_s, rule: dict) -> tuple:
    """(the nearest stance, its [exact, rounded] ms, |value - exact|, |value - rounded|) in ms."""
    v = 1000 * value_s
    st = min(rule, key=lambda s: min(abs(v - rule[s][0]), abs(v - rule[s][1])))
    return st, rule[st], round(abs(v - rule[st][0])), round(abs(v - rule[st][1]))


def tier_of(value_s, frames, rounded) -> tuple:
    """The tier 0..10 whose stance length is nearest the value, and that length (ms)."""
    from maplebrain.brain.reach import stance_ms
    best = min(range(11), key=lambda t: abs(1000 * value_s - stance_ms(frames, t, rounded)))
    return best, stance_ms(frames, best, rounded)


def run(cap: str, character: str, kept: str) -> dict:
    from maplebrain import profile
    from maplebrain.gamedata import ROOT as MCW, load_skills
    from maplebrain.track.facts import stance_rule
    dump.KEPT = kept
    rows = dump.rows(cap)
    keys = key_log(cap)
    prof = profile.load(character)
    skills = load_skills()
    attacks = json.loads((MCW / "attacks.json").read_text(encoding="utf-8"))
    steps = mp_steps(rows)
    rec = sorted({d for _, d, _ in steps if d > 0})             # recovery ticks seen on the capture
    cost, stime = {}, {}
    for s in prof.skills:
        d = prof.skill_data(s.name, skills) if s.key else None
        row = None if d is None or s.level is None else d["levels"].get(str(s.level))
        if row and row.get("mpCon"):
            cost[s.key] = (s, int(row["mpCon"]))
            stime[s.name] = row.get("time")
    plain = prof.roles().get("basic_attack")
    print(f"{name_of(cap)} ({cap}): {len(rows)} frames, character {prof.name}, weapon {prof.weapon!r} = "
          f"{prof.weapon_id} ({prof.weapon_class}, {prof.weapon_type}, attackSpeed {prof.attack_speed}); "
          f"MP steps {len(steps)}, recovery ticks seen {rec}")
    # buffs: a buff key's key-down followed by its MP step -> running from that step for its time
    buffs = []
    for key, (s, c) in cost.items():
        if s.use != "buff":
            continue
        for k in keys:
            if k["key"] == key and k["down"]:
                hit = next((t for t, d, _ in steps if k["t"] < t <= k["t"] + CAST_STEP_S and -d in (c, *(c - r for r in rec))),
                           None)
                if hit is not None and not any(b[0] == s.name and abs(b[1] - hit) < 0.01 for b in buffs):
                    buffs.append((s.name, hit, hit + (stime.get(s.name) or 0)))
    for b in buffs:
        print(f"  buff {b[0]}: cast at {b[1]:.3f} s, running to {b[2]:.1f} s")
    out = []
    for key, t0, t1 in holds(keys, set(cost) | {plain}):
        if key == plain and key not in cost:
            print(f"  HOLD {key} (the plain attack) {t0:.3f}-{t1:.3f} s ({t1 - t0:.2f} s): NOT MEASURED - it costs no "
                  f"MP and perception reads no pose of ours")
            out.append({"key": key, "skill": "plain attack", "hold": (t0, t1), "measured": False})
            continue
        s, c = cost[key]
        if s.use == "buff":
            continue
        ok = (c, *(c - r for r in rec))
        cast = [t for t, d, _ in steps if t0 < t <= t1 + CAST_STEP_S and -d in ok]
        active = tuple(n for n, a, b in buffs if a <= t0 and t1 <= b)
        tier, boost, _ = prof.attack_speed_now(skills, active)
        rule = stance_rule(attacks, prof.weapon_type, tier)
        gaps = np.diff(cast)
        p = stats(gaps)
        mean = (cast[-1] - cast[0]) / (len(cast) - 1) if len(cast) > 1 else None
        slope = float(np.polyfit(np.arange(len(cast)), cast, 1)[0]) if len(cast) > 2 else None
        e = {"key": key, "skill": s.name, "hold": (round(t0, 3), round(t1, 3)), "casts": len(cast), "gaps": p,
             "mean": None if mean is None else round(mean, 4), "slope": None if slope is None else round(slope, 4),
             "tier": tier, "boost": boost, "active": active, "rule": rule,
             "first_step_s": round(cast[0] - t0, 3) if cast else None, "measured": True,
             "gap_list": [round(float(g), 3) for g in gaps]}
        out.append(e)
        print(f"  HOLD {key} = {s.name} (MP {c}) {t0:.3f}-{t1:.3f} s ({t1 - t0:.2f} s), buffs {list(active) or 'none'}: "
              f"{len(cast)} casts (the first MP step {e['first_step_s']} s after the key-down)")
        print(f"     gaps p10 / p50 / p90 {p[0]} / {p[1]} / {p[2]} s (n {len(gaps)}: {e['gap_list']})")
        print(f"     the whole hold: mean {e['mean']} s, slope {e['slope']} s")
        print(f"     the rule at tier {tier} ({prof.attack_speed}{''.join(f' {x:+d} {n}' for n, _, x in boost)}), "
              f"ms [frame-exact, rounded up to 30]: " + ", ".join(f"{st} {v}" for st, v in sorted(rule.items())))
        for what, v in (("median", p[1]), ("mean", mean), ("slope", slope)):
            if v is None:
                continue
            st, (ex, ro), dex, dro = fit(v, rule)
            verdict = " / ".join(w for w, d in (("frame-exact", dex), ("rounded", dro)) if d <= TOL_MS) or "NEITHER"
            print(f"     {what:<6} {1000 * v:6.1f} ms: nearest {st} {ex} / {ro}: off {dex} / {dro} ms -> {verdict}")
    return {"cap": cap, "holds": out, "buffs": buffs, "weapon": (prof.weapon, prof.weapon_id, prof.attack_speed)}


def booster(results: list) -> None:
    """The Booster's change in tiers, from the same skill's holds with and without it (each hold's tier = the one
    whose rule is nearest its median / mean)."""
    from maplebrain.gamedata import ROOT as MCW
    attacks = json.loads((MCW / "attacks.json").read_text(encoding="utf-8"))
    for res in results:
        hs = [h for h in res["holds"] if h.get("measured")]
        for a in hs:
            for b in hs:
                if a["skill"] != b["skill"] or a["active"] or not b["active"]:
                    continue
                st = sorted(a["rule"])[0]
                frames = attacks["stance_frames"][st]
                for what in ("gaps", "mean"):
                    va = a["gaps"][1] if what == "gaps" else a["mean"]
                    vb = b["gaps"][1] if what == "gaps" else b["mean"]
                    for rounded in (False, True):
                        ta, la = tier_of(va, frames, rounded)
                        tb, lb = tier_of(vb, frames, rounded)
                        print(f"BOOSTER {a['skill']} ({st}), by the {'median' if what == 'gaps' else 'mean'}, "
                              f"{'rounded' if rounded else 'frame-exact'}: without {1000 * va:.0f} ms = tier {ta} "
                              f"({la}), with {list(b['active'])} {1000 * vb:.0f} ms = tier {tb} ({lb}): "
                              f"{ta - tb} tier(s) faster (the files: {-sum(x for _, _, x in b['boost'])})")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--character", action="append", help="one per capture, in order (default JenkinsJob)")
    ap.add_argument("--kept", default="s6b", help="the kept replay's folder (dump.py --out)")
    ap.add_argument("--json", type=Path, default=None, help="write the numbers here")
    a = ap.parse_args()
    chars = a.character or []
    res = [run(c, chars[i] if i < len(chars) else "JenkinsJob", a.kept) for i, c in enumerate(a.caps)]
    booster(res)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
