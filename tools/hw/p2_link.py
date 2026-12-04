"""PLAN-second-pc.md, test P2 (the link), the part that needs nothing in front: every key it sends is F15.

    .venv\\Scripts\\python tools\\hw\\p2_link.py COM7 [--baud 115200] [--drift 600] [--out NAME]

It runs, in this order: the dead-man and release-all (first, as the plan asks), command -> answer times,
the firmware's 7.5 ms tick mode, and with --drift SECONDS the drift between the two clocks.
F15 is read back with GetAsyncKeyState, so the Leonardo's USB plug must be in THIS PC (the bench set-up).
Output: F:\\dev\\maple-corpus\\work\\second-pc\\<NAME>.json and the same numbers printed.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from link import DEADMAN, KEY_F15, VK_F15, Link  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\second-pc")
user32 = ctypes.windll.user32


def f15_down() -> bool:
    return bool(user32.GetAsyncKeyState(VK_F15) & 0x8000)


def wait_f15(want: bool, timeout: float) -> float | None:
    """Seconds (perf_counter) at which F15 was first seen in the wanted state, or None."""
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if f15_down() == want:
            return time.perf_counter()
    return None


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def summary(xs, scale=1000.0):
    return {"n": len(xs), "p50": round(q(xs, .5) * scale, 3), "p90": round(q(xs, .9) * scale, 3),
            "p99": round(q(xs, .99) * scale, 3), "max": round(max(xs) * scale, 3), "min": round(min(xs) * scale, 3)}


def spin_until(t):
    while time.perf_counter() < t:
        pass


def test_deadman(link: Link, n: int = 5) -> dict:
    out = {"deadman_s": [], "frame_seen": 0, "release_all_ms": [], "down_seen_ms": []}
    for _ in range(n):
        a = link.cmd("D", KEY_F15)
        t_down = wait_f15(True, 0.5)
        if t_down is None:
            raise RuntimeError("F15 never seen down: is the Leonardo's USB plug in this PC?")
        out["down_seen_ms"].append((t_down - a.t_send) * 1000)
        t_up = wait_f15(False, 3.0)                     # nothing is sent: the dead-man must let go
        if t_up is None:
            link.cmd("R")
            raise RuntimeError("STOP RULE 3: F15 still down 3 s after the last command")
        out["deadman_s"].append(t_up - a.t_send)
        fr = link.read()
        if fr is not None and fr.status == DEADMAN:
            out["frame_seen"] += 1
        time.sleep(0.2)
    for _ in range(n):
        link.cmd("D", KEY_F15)
        wait_f15(True, 0.5)
        r = link.cmd("R")
        t_up = wait_f15(False, 0.5)
        if t_up is None:
            raise RuntimeError("STOP RULE 3: F15 still down after release-all")
        out["release_all_ms"].append((t_up - r.t_send) * 1000)
        time.sleep(0.05)
    out["deadman_s"] = [round(x, 4) for x in out["deadman_s"]]
    out["release_all_ms"] = [round(x, 2) for x in out["release_all_ms"]]
    out["down_seen_ms"] = [round(x, 2) for x in out["down_seen_ms"]]
    return out


def test_latency(link: Link, pings: int = 2000, pairs: int = 1000) -> dict:
    lat = []
    for _ in range(pings):
        a = link.cmd("H")
        lat.append(a.t_recv - a.t_send)
        spin_until(a.t_recv + random.uniform(0.001, 0.004))
    key, seen_down, lost = [], [], 0
    for _ in range(pairs):
        a = link.cmd("D", KEY_F15)
        key.append(a.t_recv - a.t_send)
        t = wait_f15(True, 0.2)
        if t is None:
            lost += 1
        else:
            seen_down.append(t - a.t_send)
        spin_until(time.perf_counter() + random.uniform(0.02, 0.05))
        a = link.cmd("U", KEY_F15)
        key.append(a.t_recv - a.t_send)
        if wait_f15(False, 0.2) is None:
            lost += 1
        spin_until(time.perf_counter() + random.uniform(0.005, 0.02))
    link.cmd("R")
    return {"ping_ms": summary(lat), "key_cmd_ms": summary(key),
            "cmd_to_key_state_ms": summary(seen_down), "presses_not_seen": lost, "pairs": pairs}


def grid_r(times_us, period_us):
    """How well the times sit on a clock of this period: 1 = all on one phase (as keys_anatomy.py's R)."""
    c = sum(math.cos(2 * math.pi * (t % period_us) / period_us) for t in times_us)
    s = sum(math.sin(2 * math.pi * (t % period_us) / period_us) for t in times_us)
    return math.hypot(c, s) / len(times_us)


def test_tick(link: Link, events: int = 600) -> dict:
    out = {}
    for mode, name in ((0, "at_once"), (1, "tick_7.5ms")):
        link.cmd("T", mode, 15)
        sent, wait = [], []
        down = False
        for _ in range(events):
            a = link.cmd("U" if down else "D", KEY_F15)
            down = not down
            sent.append(a.micros)
            wait.append(a.t_recv - a.t_send)
            spin_until(time.perf_counter() + random.uniform(0.011, 0.043))
        link.cmd("R")
        out[name] = {"R_at_7.5ms": round(grid_r(sent, 7500), 4), "cmd_to_answer_ms": summary(wait)}
    link.cmd("T", 0, 15)
    return out


def test_drift(link: Link, seconds: float) -> dict:
    pts = []
    t0 = time.perf_counter()
    wraps, last = 0, None
    while time.perf_counter() - t0 < seconds:
        a = link.cmd("H")
        if a.t_recv - a.t_send < 0.002:                      # only tight round trips
            m = a.micros
            if last is not None and m < last:
                wraps += 1
            last = m
            pts.append(((a.t_send + a.t_recv) / 2 - t0, (m + wraps * 2 ** 32) / 1e6))
        time.sleep(0.1)
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    slope = sum((p[0] - mx) * (p[1] - my) for p in pts) / sum((p[0] - mx) ** 2 for p in pts)
    res = [(p[1] - my) - slope * (p[0] - mx) for p in pts]
    return {"seconds": seconds, "points": n, "drift_ppm": round((slope - 1) * 1e6, 2),
            "drift_ms_per_minute": round((slope - 1) * 60000, 4),
            "residual_ms": {"p50_abs": round(q([abs(r) for r in res], .5) * 1000, 3),
                            "max_abs": round(max(abs(r) for r in res) * 1000, 3)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--drift", type=float, default=0.0)
    ap.add_argument("--only-drift", action="store_true")
    ap.add_argument("--out", default="p2_link")
    a = ap.parse_args()
    link = Link(a.port, a.baud)
    res = {"port": a.port, "baud": a.baud, "when": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        link.cmd("R")
        if not a.only_drift:
            res["deadman"] = test_deadman(link)
            print("deadman", json.dumps(res["deadman"]), flush=True)
            res["latency"] = test_latency(link)
            print("latency", json.dumps(res["latency"]), flush=True)
            res["tick"] = test_tick(link)
            print("tick", json.dumps(res["tick"]), flush=True)
        if a.drift:
            res["drift"] = test_drift(link, a.drift)
            print("drift", json.dumps(res["drift"]), flush=True)
    finally:
        try:
            link.cmd("R")
        finally:
            link.close()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.out}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
