"""Motor plan, prototype C: A KEY CLOCK THAT KEEPS TIME - events sent at their due time to a fraction of a
millisecond, on a keyboard-like report grid, as a thread of the bot's process or as a process of its own.
NOTHING IS PRESSED: the "send" only notes the time.

    python tools/brain/proto_motor_clock.py [--n 300] [--period-ms 7.5] [--where thread|process] [--load]

Each event has a due time; the clock moves it to the next tick of its report grid (period, a fixed phase: what a
keyboard does with a finger's contact), sleeps until ~1.5 ms before it (time.sleep: Python 3.11+ uses Windows'
high-resolution timer) and spins the rest. Printed: how late each send was after its grid tick, and the grid the
sent times sit on (compare tools/brain/keys_anatomy.py on the user's keys: R 0.98 at 7.5 ms).
  --load   the bot's main thread does Python work in bursts meanwhile (10 ms of every 16, holding the GIL): a thread
           of the same process must wait for the GIL; a process of its own does not
"""
import argparse
import multiprocessing as mp
import random
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def wait_until(t, spin_s=0.0015):
    while True:
        left = t - time.perf_counter()
        if left <= 0:
            return
        if left > spin_s:
            time.sleep(left - spin_s)


def clock(dues, period, out):
    """Send each due event at the next tick of the grid; `out` gets (tick, sent)."""
    phase = time.perf_counter() % period
    for due in dues:
        k = np.ceil((due - phase) / period)
        tick = phase + k * period
        wait_until(tick)
        out.append((tick, time.perf_counter()))


def child(dues, period, q):
    out = []
    clock(dues, period, out)
    q.put(out)


def burn(stop):
    while not stop.is_set():
        t0 = time.perf_counter()
        x = 0
        while time.perf_counter() - t0 < 0.010:
            x += 1
        time.sleep(0.006)


def main():
    from keys_anatomy import dec, grid
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--period-ms", type=float, default=7.5)
    ap.add_argument("--where", default="thread", choices=("thread", "process"))
    ap.add_argument("--load", action="store_true")
    a = ap.parse_args()
    period = a.period_ms / 1000
    rng = random.Random(3)
    t0 = time.perf_counter() + 0.5
    dues, t = [], t0
    for _ in range(a.n):
        t += rng.uniform(0.02, 0.12)
        dues.append(t)
    stop = threading.Event()
    if a.load:
        threading.Thread(target=burn, args=(stop,), daemon=True).start()
    if a.where == "thread":
        out = []
        th = threading.Thread(target=clock, args=(dues, period, out))
        th.start()
        th.join()
    else:
        q = mp.Queue()
        p = mp.Process(target=child, args=(dues, period, q))
        p.start()
        out = q.get()
        p.join()
    stop.set()
    late = [1000 * (s - k) for k, s in out]
    print(f"{a.where}{' under load' if a.load else ''}: {len(out)} events, grid {a.period_ms} ms")
    print(f"  sent late after its tick (ms): p50 {np.percentile(late, 50):.3f}, p90 {np.percentile(late, 90):.3f}, "
          f"p99 {np.percentile(late, 99):.3f}, max {max(late):.3f}")
    print(f"  the grid of the sent times (R, period ms): {grid([s for _, s in out])[:2]}")


if __name__ == "__main__":
    main()
