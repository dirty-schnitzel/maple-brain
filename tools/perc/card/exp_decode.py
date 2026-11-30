"""Measurement 1 (PLAN-card-perception.md): what the decode of a card frame costs, by how much of it is decoded.

    exp_decode.py card.mkv [start_s] [n]

Reads n frames' bytes into memory first (no disk in the timing), then per method the ms a frame (median, p95, max):
the whole frame colour / grey; the window's MCUs only, grey, in 1 / 2 / 4 / 6 / 8 bands; + the marker scan alone, +
the upload to the GPU. Checks that the cropped decode equals the same rect of the whole grey decode, byte for byte.
"""
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardjpeg as cj  # noqa: E402

video = sys.argv[1]
start = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
n = int(sys.argv[3]) if len(sys.argv) > 3 else 300
X0, Y0, W, H = 271, 134, 1366, 768

frames = list(cj.packets(video, start, n))
print(f"{len(frames)} frames, {np.mean([len(f) for f in frames]) / 1000:.0f} KB a frame (min {min(map(len, frames)) / 1000:.0f}, "
      f"max {max(map(len, frames)) / 1000:.0f})")
lay = cj.Layout(frames[0])
print(f"layout: {lay.w}x{lay.h}, components {lay.comps}, DRI {lay.dri}, MCU {lay.mw}x{lay.mh}, {lay.cols}x{lay.rows} MCUs, "
      f"scan at {lay.scan_at}")
cv2.setNumThreads(1)


def bench(name, fn, reps=1):
    ts = []
    for _ in range(reps):
        for f in frames:
            t = time.perf_counter()
            fn(f)
            ts.append(1000 * (time.perf_counter() - t))
    ts = np.array(ts[5:])
    print(f"{name:58s} median {np.median(ts):6.2f}  p95 {np.percentile(ts, 95):6.2f}  max {ts.max():6.2f} ms")
    return float(np.median(ts))


bench("whole frame, colour (cv2.imdecode)", lambda f: cv2.imdecode(np.frombuffer(f, np.uint8), cv2.IMREAD_COLOR))
bench("whole frame, grey", lambda f: cv2.imdecode(np.frombuffer(f, np.uint8), cv2.IMREAD_GRAYSCALE))
bench("the marker scan alone", lambda f: cj.markers(np.frombuffer(f, np.uint8), lay.scan_at))
crops = {}
for bands in (1, 2, 3, 4, 6, 8, 12):
    c = crops[bands] = cj.Cropper(lay, X0, Y0, W, H, bands=bands)
    bench(f"the window's MCUs ({c.nc}x{c.nr}), grey, {bands} band(s)", c.grey)

# the same pixels as the whole decode
bad = 0
for f in frames[::10]:
    ref = cv2.imdecode(np.frombuffer(f, np.uint8), cv2.IMREAD_GRAYSCALE)[Y0:Y0 + H, X0:X0 + W]
    for bands, c in crops.items():
        if not np.array_equal(c.grey(f), ref):
            bad += 1
print("cropped decode differs from the whole decode's rect in", bad, "of", len(frames[::10]) * len(crops), "checks")
# small colour crops: the HUD strip and the minimap
c = crops[4]
hud = (X0 + 285, Y0 + 700, 1081, 68)
mm = (X0, Y0, 300, 240)
ref = cv2.imdecode(np.frombuffer(frames[0], np.uint8), cv2.IMREAD_COLOR)
for nm, r in (("HUD strip", hud), ("minimap", mm)):
    got = c.bgr(frames[0], r)
    same = np.array_equal(got, ref[r[1]:r[1] + r[3], r[0]:r[0] + r[2]])
    d = np.abs(got.astype(int) - ref[r[1]:r[1] + r[3], r[0]:r[0] + r[2]]).max()
    bench(f"colour crop, {nm} {r[2]}x{r[3]} (equal to the whole decode: {same}, max diff {d})", lambda f, r=r: c.bgr(f, r))

try:
    import torch
    if torch.cuda.is_available():
        g = crops[4].grey(frames[0])
        t = torch.from_numpy(np.ascontiguousarray(g)).cuda()
        torch.cuda.synchronize()
        ts = []
        for f in frames[:120]:
            g = np.ascontiguousarray(crops[4].grey(f))
            t0 = time.perf_counter()
            t = torch.from_numpy(g).cuda()
            torch.cuda.synchronize()
            ts.append(1000 * (time.perf_counter() - t0))
        print(f"upload of the grey window to the GPU: median {np.median(ts):.2f} ms, p95 {np.percentile(ts, 95):.2f}")
except ImportError:
    pass
