"""Survey hunt folders: for each, what the ticks say about the game state over the run and in its last 10 s.

Usage: python survey_hunts.py OUT_DIR FOLDER [FOLDER ...]
Writes OUT_DIR/survey.json and prints a table. Read-only on the folders.

Per tick it counts as "known": hp (obs.hp_now), mp (obs.mp_now), exp (facts.exp_points), tag (facts.tag = our name
tag found), me (obs.me_map), dot (obs.dot = our minimap dot), cam (obs.scene_cam), and the number of mobs.
It compares the share known over the middle of the run (25-75 % of its ticks) with the last 10 s of ticks,
lists gaps between ticks > 1 s (pauses: no tick is written while the game is unfocused), and the last tick.
"""
import json
import re
import sys
from pathlib import Path

FIELDS = ("hp", "mp", "exp", "tag", "me", "dot", "cam")


def look(r):
    o, f = r.get("obs") or {}, r.get("facts") or {}
    return {"hp": o.get("hp_now") is not None, "mp": o.get("mp_now") is not None,
            "exp": f.get("exp_points") is not None, "tag": f.get("tag") is not None,
            "me": o.get("me_map") is not None, "dot": o.get("dot") is not None,
            "cam": o.get("scene_cam") is not None}


def share(rows):
    if not rows:
        return None
    return {k: round(sum(r[k] for r in rows) / len(rows), 3) for k in FIELDS} | {"n": len(rows)}


def survey(folder: Path) -> dict:
    rows, gaps, prev, last = [], [], None, None
    with open(folder / "ticks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                gaps.append(("bad line", None))
                continue
            t = (r.get("obs") or {}).get("t")
            k = look(r)
            k["t"] = t
            k["mobs"] = len((r.get("obs") or {}).get("mobs") or [])
            k["held"] = (r.get("timings") or {}).get("held")
            k["paused"] = (r.get("timings") or {}).get("paused")
            k["lie"] = (r.get("obs") or {}).get("lie_detector")
            k["hpv"] = (r.get("obs") or {}).get("hp_now")
            k["mpv"] = (r.get("obs") or {}).get("mp_now")
            k["share"] = (r.get("facts") or {}).get("scene_share")
            k["total_ms"] = (r.get("timings") or {}).get("total_ms")
            if prev is not None and t is not None and t - prev > 1.0:
                gaps.append((round(prev, 2), round(t, 2)))
            prev = t if t is not None else prev
            rows.append(k)
            last = r
    log = (folder / "log.txt").read_text(encoding="utf-8").splitlines()
    tl = [float(m.group(1)) for x in log if (m := re.match(r"\s*(\d+\.\d+)s ", x))]
    n = len(rows)
    end_t = rows[-1]["t"] if rows else None
    mid = rows[n // 4: 3 * n // 4]
    tail = [r for r in rows if end_t is not None and r["t"] >= end_t - 10]
    tail3 = rows[-3:]
    return {"folder": folder.name, "ticks": n, "first_t": rows[0]["t"] if rows else None, "last_t": end_t,
            "log_end_t": tl[-1] if tl else None, "gaps_over_1s": gaps, "mid": share(mid), "last10s": share(tail),
            "last3": [{k: r[k] for k in ("t", *FIELDS, "mobs", "held", "paused", "lie", "hpv", "mpv", "share",
                                         "total_ms")} for r in tail3],
            "max_total_ms_last10s": max((r["total_ms"] or 0) for r in tail) if tail else None}


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    res = [survey(Path(p)) for p in sys.argv[2:]]
    (out / "survey.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for r in res:
        def fmt(s):
            return "-" if not s else " ".join(f"{k}{s[k]:.2f}" for k in FIELDS) + f" n{s['n']}"
        print(f"{r['folder']}: ticks {r['ticks']}, t {r['first_t']:.2f}..{r['last_t']:.2f}, log end {r['log_end_t']}, "
              f"gaps {r['gaps_over_1s']}")
        print(f"   mid   {fmt(r['mid'])}")
        print(f"   last10 {fmt(r['last10s'])}  max tick {r['max_total_ms_last10s']} ms")
        for x in r["last3"]:
            print("   last", json.dumps(x))


if __name__ == "__main__":
    main()
