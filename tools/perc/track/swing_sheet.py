"""PLAN-tracker step 6b: a picture sheet of OUR POSE in each cast of the held-key recording (label `swing`): which
stance the game plays for each skill (Power Strike, Slash Blast: a stab or a swing?). Each cast's start = the hold's
key-down + k x the hold's mean gap (replay_swing.py); a column per moment into the cast (default 0.15 / 0.45 / 0.70 s),
a row per cast, the crop around our name tag.

    python tools/perc/track/swing_sheet.py CAP --json STEP6B_JSON [--key q] [--out PNG]
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2]))
import dump  # noqa: E402
from load import clip  # noqa: E402

W, H = 240, 150                 # the crop: our feet near the bottom middle (the tag is under the feet)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--key", default="q")
    ap.add_argument("--at", default="0.15,0.45,0.70")
    ap.add_argument("--kept", default="s6b")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    import frames as rec
    res = next(r for r in json.loads(a.json.read_text(encoding="utf-8")) if r["cap"] == a.cap)
    h = next(x for x in res["holds"] if x["key"] == a.key and x.get("measured"))
    dump.KEPT = a.kept
    rows = dump.rows(a.cap)
    ts = np.array([r["t"] for r in rows])
    at = [float(x) for x in a.at.split(",")]
    c = clip(a.cap)
    t0, mean = h["hold"][0], h["mean"]
    tiles = []
    for k in range(h["casts"]):
        line = []
        for dt in at:
            n = int(np.argmin(np.abs(ts - (t0 + k * mean + dt))))
            r = rows[n]
            img = rec.read(c.run, r["frame"])
            tag = r["facts"].get("tag")
            x, y = (tag[0], tag[1]) if tag else (683, 500)
            x0, y0 = int(max(0, min(1366 - W, x - W // 2))), int(max(0, min(768 - H, y - H + 10)))
            tile = np.ascontiguousarray(img[y0:y0 + H, x0:x0 + W, :3])
            cv2.putText(tile, f"#{k} +{dt:.2f}s f{n}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
            line.append(tile)
        tiles.append(np.hstack(line))
    sheet = np.vstack(tiles)
    out = a.out or (dump.out_dir(a.cap).parent / f"swing_sheet_{a.key}.png")
    cv2.imwrite(str(out), sheet)
    print(f"{out}: {h['skill']} ({a.key}), {h['casts']} casts x {len(at)} moments, the mean gap {mean} s")


if __name__ == "__main__":
    main()
