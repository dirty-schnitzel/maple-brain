"""Draw one frame of exp_mobs_sim.py's rows.json on the native frame: the card finder's mobs (red dot + kind, pose,
SEEN share), today's fit (green ring), the by-eye labels (white cross).

    draw_rows.py CLIP rows.json FRAME out.png [x y w h]
"""
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT))
import frames as fr  # noqa: E402

clip = fr.clip(sys.argv[1])
rows = {r["n"]: r for r in json.load(open(sys.argv[2], encoding="utf-8"))}
n, out = sys.argv[3], sys.argv[4]
v = clip.read(fr.name_of(int(n))).copy()
lab = json.loads(clip.find("labels.json").read_text(encoding="utf-8"))["frames"].get(n, {"mobs": []})
for m in lab["mobs"]:
    x, y = m["feet"]
    cv2.drawMarker(v, (x, y), (255, 255, 255), cv2.MARKER_CROSS, 14, 1)
    cv2.putText(v, m.get("cls") or "", (x + 8, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
for m in rows[n]["fit"]:
    cv2.circle(v, tuple(m["feet"]), 9, (0, 255, 0), 1)
for m in rows[n]["card"]:
    x, y = m["feet"]
    cv2.circle(v, (x, y), 4, (0, 0, 255), -1)
    cv2.putText(v, f"{m['type']} {m['pose']} {m['seen']:.2f}", (x - 40, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
if len(sys.argv) > 8:
    x, y, w, h = (int(a) for a in sys.argv[5:9])
    v = v[y:y + h, x:x + w]
Path(out).parent.mkdir(parents=True, exist_ok=True)
cv2.imwrite(out, v)
print(out, "card", len(rows[n]["card"]), "fit", len(rows[n]["fit"]), "labels", len(lab["mobs"]))
