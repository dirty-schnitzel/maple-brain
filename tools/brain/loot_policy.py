"""Brain plan (utility), measurement L: WHAT THE USER LOOTS - the real drop tracker (maplebrain/track/drops.py, run
over the kept replay by tools/perc/track/replay_drops.run: no GPU) gives every drop's life and how it ended; this
reads the user's policy off it: which drops they take, how soon, how far they go for one, which they leave.

    python tools/brain/loot_policy.py CAP [--repo DIR] [--again]

--repo: the folder whose tools/perc/track and assets are used (default: the main folder - a worktree has no
assets/scene, which the drop tracker's front scenery needs). The tracker's result is kept in
CORPUS/work/utility-plan/drops_<cap>.pkl (--again: run it anew).
"""
import argparse
import bisect
import collections
import pickle
import sys
from pathlib import Path

import numpy as np

MAIN = Path(r"C:\Users\Yoav\dev\maple-work")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cap")
    ap.add_argument("--repo", default=str(MAIN))
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo)
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / "tools" / "perc" / "track"))
    from maplebrain.config import CORPUS
    keep = Path(CORPUS) / "work" / "utility-plan" / f"drops_{a.cap.replace('#', '_')}.pkl"
    if keep.exists() and not a.again:
        res = pickle.loads(keep.read_bytes())
    else:
        import replay_drops
        res = replay_drops.run(a.cap, truth=False)
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_bytes(pickle.dumps(res))
    lives = res["lives"]
    T = np.asarray(res["T"])
    dur = T[-1] - T[0]
    me = res["me"]

    def me_at(t):
        i = max(0, min(len(T) - 1, bisect.bisect_right(T, t) - 1))
        return me[i]
    def dec(v, nd=1):
        return [round(float(x), nd) for x in np.percentile(np.asarray(v, float), [10, 30, 50, 70, 90])] if len(v) else []
    ends = collections.Counter(l["end"]["how"] for l in lives)
    print(f"{a.cap}: {len(lives)} drops in {dur / 60:.1f} min = {len(lives) / dur * 60:.1f} a minute; how they ended: "
          f"{dict(ends.most_common())}")
    by_cls = collections.defaultdict(lambda: collections.Counter())
    took, left = [], []
    for l in lives:
        e = l["end"]
        how = e["how"]
        if how == "capture ended":
            continue
        mine = how == "we took it"
        by_cls[l["class"]]["taken" if mine else "not taken"] += 1
        m0 = me_at(l["born_t"])
        d0 = abs(l["x"] - m0[0]) if m0 is not None else None
        (took if mine else left).append(dict(cls=l["class"], age=e.get("age"), d0=d0, how=how,
                                             from_mob=l["from_mob"], born=l["born_t"], x=l["x"], node=l["node"],
                                             name=l["name"]))
    print("  by class (taken / not taken): " + ", ".join(
        f"{c}: {v['taken']} / {v['not taken']}" for c, v in sorted(by_cls.items(), key=lambda kv: -sum(kv[1].values()))))
    print(f"  taken {len(took)} = {len(took) / dur * 60:.1f} a minute ({len(took) / max(len(lives), 1):.0%}); "
          f"its age at the pick (s): {dec([x['age'] for x in took if x['age'] is not None])}; "
          f"its distance from us when it landed (px): {dec([x['d0'] for x in took if x['d0'] is not None], 0)}")
    print(f"  not taken {len(left)}: its distance from us when it landed (px): "
          f"{dec([x['d0'] for x in left if x['d0'] is not None], 0)}")
    names = collections.Counter(x["name"] for x in took)
    names_l = collections.Counter(x["name"] for x in left)
    print("  taken, by item: " + ", ".join(f"{k}: {v}" for k, v in names.most_common(12)))
    print("  not taken, by item: " + ", ".join(f"{k}: {v}" for k, v in names_l.most_common(12)))
    # the nodes: where taken and where left
    nt, nl = collections.Counter(x["node"] for x in took), collections.Counter(x["node"] for x in left)
    print("  by node (taken / not taken): " + ", ".join(
        f"{n}: {nt.get(n, 0)} / {nl.get(n, 0)}" for n in sorted(set(nt) | set(nl), key=lambda n: -(nt.get(n, 0) + nl.get(n, 0)))[:14]))
    z = res["z"]
    print(f"  loot presses {len(z)}; presses a taken drop {len(z) / max(len(took), 1):.1f}")


if __name__ == "__main__":
    main()
