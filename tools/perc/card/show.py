"""A card frame's game window as a PNG (grey, or colour with --bgr), optionally a zoomed crop: for looking by eye.

    show.py card.mkv INDEX.npy out.png FRAME [--bgr] [--crop x y w h] [--zoom N]     (crop in window px)
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardjpeg as cj  # noqa: E402
from footage import Footage  # noqa: E402

a = sys.argv[1:]
video, index, out, frame = a[0], a[1], a[2], int(a[3])
X0, Y0 = 271, 134
foot = Footage(video, index)
jp = foot[frame]
if "--bgr" in a:
    im = cv2.imdecode(np.frombuffer(jp, np.uint8), cv2.IMREAD_COLOR)[Y0:Y0 + 768, X0:X0 + 1366]
else:
    im = cj.Cropper(cj.Layout(jp), X0, Y0, 1366, 768, bands=1).grey(jp)
if "--crop" in a:
    k = a.index("--crop")
    x, y, w, h = (int(v) for v in a[k + 1:k + 5])
    im = im[y:y + h, x:x + w]
if "--zoom" in a:
    z = int(a[a.index("--zoom") + 1])
    im = cv2.resize(im, None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST)
Path(out).parent.mkdir(parents=True, exist_ok=True)
cv2.imwrite(out, im)
print(out, im.shape)
