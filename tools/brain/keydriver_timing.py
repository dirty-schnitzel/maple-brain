"""Motor plan, measurement D: HOW EXACTLY THE KEY THREAD KEEPS TIME - today's KeyDriver (runtime/keys.py) on its real
thread and the real clock, with a send that only notes the time. NOTHING IS PRESSED: no game, no SendInput.

    python tools/brain/keydriver_timing.py [--n 400] [--load] [--res-1ms]

Humanizing is switched off (jitter 0, no reaction pause), so each event has one exact due time: a tap asked at t with
`after` goes down at t + after and comes up `secs` later. Printed: how late the key-down was sent, the error of the
hold's length, and the grid the sent times sit on (the period whose phases cluster most, as tools/brain/keys_anatomy.py
finds 7.5 ms in the user's own keys).
  --load      the main thread does Python work in bursts meanwhile (10 ms of every 16: a frame's perception + brain
              holding the GIL), as in a hunt
  --res-1ms   ask Windows for a 1 ms timer (winmm.timeBeginPeriod(1)) for the run - what a waiting thread needs to
              wake on time
"""
import argparse
import ctypes
import random
import sys
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from maplebrain.config import Humanize  # noqa: E402
from maplebrain.humanize import Humanizer  # noqa: E402
from maplebrain.runtime.keys import KeyDriver  # noqa: E402
from keys_anatomy import dec, grid  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--load", action="store_true")
    ap.add_argument("--res-1ms", action="store_true")
    a = ap.parse_args()
    if a.res_1ms:
        ctypes.WinDLL("winmm").timeBeginPeriod(1)
    sent = []                                           # (t, key, up)

    def send(key, up):
        sent.append((time.perf_counter(), key, up))
    hcfg = Humanize()
    for f in ("react_min_s", "react_max_s", "release_min_s", "release_max_s"):
        setattr(hcfg, f, 0.0)
    drv = KeyDriver(send, lambda: True, Humanizer(0.0, 1), hcfg).start()
    stop = threading.Event()
    if a.load:
        def burn():
            while not stop.is_set():
                t0 = time.perf_counter()
                x = 0
                while time.perf_counter() - t0 < 0.010:      # pure Python: holds the GIL
                    x += 1
                time.sleep(0.006)
        threading.Thread(target=burn, daemon=True).start()
    rng = random.Random(7)
    asked = []                                          # (t_due_down, secs)
    for i in range(a.n):
        after, secs = rng.uniform(0.0, 0.25), rng.uniform(0.05, 0.2)
        t = time.perf_counter()
        drv.tap("z", secs, after=after)
        asked.append((t + after, secs))
        time.sleep(after + secs + rng.uniform(0.12, 0.2))   # tap_gap_s passes before the next (no queueing)
    time.sleep(0.3)
    stop.set()
    drv.stop()
    if a.res_1ms:
        ctypes.WinDLL("winmm").timeEndPeriod(1)
    downs = [t for t, k, up in sent if not up]
    ups = [t for t, k, up in sent if up]
    m = min(len(downs), len(ups), len(asked))
    late = [1000 * (downs[i] - asked[i][0]) for i in range(m)]
    hold = [1000 * ((ups[i] - downs[i]) - asked[i][1]) for i in range(m)]
    print(f"taps {m}{' under load' if a.load else ''}{', 1 ms timer' if a.res_1ms else ''}")
    print(f"  key-down sent late by (ms): {dec(late, 2)}")
    print(f"  the hold's length off by (ms): {dec(hold, 2)}")
    print(f"  the grid of all sent times (R, period ms): {grid([t for t, _, _ in sent])[:3]}")
    print(f"  the grid of the holds as sent (R, period ms): "
          f"{grid([ups[i] - downs[i] for i in range(m)])[:3]}")


if __name__ == "__main__":
    main()
