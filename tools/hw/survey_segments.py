"""One hunt's ticks in time segments: what was read (HUD values, our tag, scene camera, minimap place, mobs).

Usage: python survey_segments.py RUN_DIR [SEGMENT_S]
Prints, per segment of SEGMENT_S seconds (default 30), the tick count, the HP / MP / EXP values seen (min..max),
the share of ticks with our tag, the scene camera, me_map, map_pos (minimap), the mobs' max, and the paused flag.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path


def rng(v):
    v = [x for x in v if x is not None]
    return f"{min(v)}..{max(v)}" if v else "none"


def main():
    run, seg = Path(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
    b = defaultdict(list)
    with open(run / "ticks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            o, f, tm = r.get("obs") or {}, r.get("facts") or {}, r.get("timings") or {}
            b[int(o["t"] // seg)].append((o, f, tm))
    for k in sorted(b):
        rows = b[k]
        n = len(rows)
        sh = lambda fn: f"{sum(1 for x in rows if fn(x)) / n:.2f}"
        print(f"{k * seg:7.0f}s n{n:5d} hp {rng([o.get('hp_now') for o, _, _ in rows])}/"
              f"{rng([o.get('hp_max') for o, _, _ in rows])} mp {rng([o.get('mp_now') for o, _, _ in rows])} "
              f"exp {rng([f.get('exp_points') for _, f, _ in rows])} tag {sh(lambda x: x[1].get('tag'))} "
              f"cam {sh(lambda x: x[0].get('scene_cam'))} me {sh(lambda x: x[0].get('me_map'))} "
              f"mappos {sh(lambda x: x[0].get('map_pos'))} dot {sh(lambda x: x[0].get('dot'))} "
              f"mobs<= {max(len(o.get('mobs') or []) for o, _, _ in rows)} "
              f"paused {sh(lambda x: x[2].get('paused'))} share {rng([f.get('scene_share') for _, f, _ in rows])}")


if __name__ == "__main__":
    main()
