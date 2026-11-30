"""One picture of everything exp_mobs_card.py found: a crop around each mob (colour, from the card frame), with its
kind's first letters, pose and SEEN share - for judging by eye which are mobs.

    sheet_found.py card.mkv INDEX.npy calib.json found.json out.png
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from footage import Footage  # noqa: E402

video, index, cal_json, found, out = sys.argv[1:6]
cal = json.load(open(cal_json, encoding="utf-8"))
X0, Y0 = cal["x0"], cal["y0"]
foot = Footage(video, index)
tiles = []
CW, CH = 110, 84
for r in json.load(open(found, encoding="utf-8")):
    if not r["mobs"]:
        continue
    im = cv2.imdecode(np.frombuffer(foot[r["frame"]], np.uint8), cv2.IMREAD_COLOR)[Y0:Y0 + 700, X0:X0 + 1366]
    im = cv2.copyMakeBorder(im, CH, CH, CW, CW, cv2.BORDER_CONSTANT)
    for k, m in enumerate(r["mobs"]):
        x, y = m["feet"][0] + CW, m["feet"][1] + CH
        t = im[y - 62:y + 22, x - 55:x + 55].copy()
        cv2.putText(t, f"{r['frame']}.{k} t{m['type']} {m['pose'][:6]} {m['seen']:.2f}", (2, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 255, 255), 1)
        tiles.append(t)
cols = 11
rows = -(-len(tiles) // cols)
sheet = np.zeros((rows * CH, cols * CW, 3), np.uint8)
for i, t in enumerate(tiles):
    sheet[(i // cols) * CH:(i // cols + 1) * CH, (i % cols) * CW:(i % cols + 1) * CW] = t
cv2.imwrite(out, sheet)
print(out, len(tiles), "mobs")
