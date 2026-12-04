"""PLAN-second-pc.md, test P3: the key grid as a PC sees it. The Leonardo types a recorded key stream; the
recorder's own key hook (maplebrain/runtime/keylog.py, in its own process as when recording) logs what arrives.

    .venv\\Scripts\\python tools\\hw\\p3_grid.py COM7 "20261126_202434_4#0" [--seconds 300] [--mode 0|1] [--out NAME]

Bench set-up: the Leonardo's USB plug is in THIS PC. Every recorded key is typed as one of F13..F24 (keys no
program reacts to), so nothing needs to be in front; the timing is the recording's. --mode 0 = the firmware
sends at once, 1 = on its own 7.5 ms tick. Output: F:\\dev\\maple-corpus\\work\\second-pc\\<NAME>\\ (the hook's
keys.jsonl, sent.jsonl, report.json) and the report printed.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent.parent))
from link import Link  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\second-pc")
FKEYS = [0xF0 + i for i in range(12)]            # Arduino codes of F13..F24


def run_logger(path: str, t0: float):
    from maplebrain.runtime.keylog import KeyLogger
    log = KeyLogger(path, t0).start()
    print("ready", flush=True)
    sys.stdin.readline()
    log.stop()


def stay_keys(cap: str):
    from maplebrain import config
    corpus = Path(config.CORPUS)
    for p in glob.glob(str(corpus / "*" / "*" / "*" / "stay.json")):
        if json.loads(Path(p).read_text(encoding="utf-8")).get("seg") == cap:
            f = Path(p).parent / "keys.jsonl"
            ev = [json.loads(s) for s in f.read_text(encoding="utf-8").splitlines() if s.strip()]
            return sorted((e for e in ev if not e.get("inj")), key=lambda e: e["t"])
    raise SystemExit(f"{cap}: no stay with that id")


def r_at(ts, period_ms):
    t = np.asarray(ts) * 1000.0
    ph = 2 * np.pi * (t % period_ms) / period_ms
    return float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean()))


def best_grid(v_ms):
    best = (0.0, 0.0)
    for T in np.arange(1.0, 20.0001, 0.05):
        ph = 2 * np.pi * (v_ms % T) / T
        best = max(best, (float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())), round(float(T), 2)))
    return {"period_ms": best[1], "R": round(best[0], 3)}


def grids(ts):
    """keys_anatomy.py's two questions: the best period on the times, and on the gaps between neighbours."""
    t = np.asarray(ts) * 1000.0
    d = np.diff(t)
    d = d[(d > 0) & (d < 2000)]
    gaps = lambda T: float(np.hypot(np.cos(2 * np.pi * (d % T) / T).mean(), np.sin(2 * np.pi * (d % T) / T).mean()))
    return {"times": best_grid(t), "gaps": best_grid(d), "gaps_R_at_7.5": round(gaps(7.5), 3),
            "gaps_R_at_1.0": round(gaps(1.0), 3), "gaps_R_at_8.0": round(gaps(8.0), 3)}


def holds(events):
    down, out = {}, []
    for i, e in enumerate(events):
        if e["down"]:
            down[e["key"]] = e["t"]
        elif e["key"] in down:
            out.append(e["t"] - down.pop(e["key"]))
    return out


def pct(v, scale=1000.0):
    v = np.asarray(v, float) * scale
    return {"n": int(len(v)), "min": round(float(v.min()), 3), "p50": round(float(np.percentile(v, 50)), 3),
            "p90": round(float(np.percentile(v, 90)), 3), "p99": round(float(np.percentile(v, 99)), 3),
            "max": round(float(v.max()), 3)}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--logger":
        return run_logger(sys.argv[2], float(sys.argv[3]))
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("cap")
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--mode", type=int, default=0)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out = OUT / (a.out or f"p3_mode{a.mode}")
    out.mkdir(parents=True, exist_ok=True)

    # the stream: the recording's first seconds, its 12 busiest keys, only whole presses
    rec = stay_keys(a.cap)
    start = rec[0]["t"]
    rec = [e for e in rec if e["t"] - start <= a.seconds]
    counts = collections.Counter(e["key"] for e in rec if e["down"])
    keymap = {k: FKEYS[i] for i, (k, _) in enumerate(counts.most_common(12))}
    stream, isdown = [], set()
    for e in rec:
        k = e["key"]
        if k not in keymap or e["down"] == (k in isdown):
            continue
        (isdown.add if e["down"] else isdown.discard)(k)
        stream.append({"t": e["t"] - start, "key": k, "down": e["down"]})
    for k in isdown:                                           # a press with no up in the slice: drop its down
        stream.remove(last_down(stream, k))
    dropped = sorted(set(counts) - set(keymap))

    link = Link(a.port, a.baud, timeout=0.05)
    link.cmd("R")
    link.cmd("T", a.mode, 15)
    t0 = time.perf_counter()
    logger = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--logger", str(out / "keys.jsonl"), repr(t0)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=str(HERE.parent.parent))
    logger.stdout.readline()

    answers, stop = [], threading.Event()

    def reader():
        while not stop.is_set():
            ans = link.read()
            if ans is not None:
                answers.append((ans.seq, ans.status, ans.micros, time.perf_counter() - t0))

    th = threading.Thread(target=reader, daemon=True)
    th.start()
    sent = []
    try:
        order = list(keymap)                                   # calibration: each key once, in the map's order
        for k in order:
            link.send("D", keymap[k]); time.sleep(0.03)
            link.send("U", keymap[k]); time.sleep(0.03)
        time.sleep(0.3)
        base = time.perf_counter() + 0.2
        last_hb = time.perf_counter()
        for e in stream:
            due = base + e["t"]
            while True:
                now = time.perf_counter()
                if now >= due:
                    break
                if now - last_hb > 0.25 and due - now > 0.003:
                    link.send("H"); last_hb = now
                if due - now > 0.003:
                    time.sleep(0.001)
            seq, ts = link.send("D" if e["down"] else "U", keymap[e["key"]])
            last_hb = ts
            sent.append({"t": round(ts - t0, 6), "due": round(due - t0, 6), "key": e["key"], "down": e["down"], "seq": seq})
        time.sleep(0.3)
    finally:
        link.send("R")
        time.sleep(0.2)
        stop.set(); th.join(1.0)
        link.close()
        logger.stdin.write("\n"); logger.stdin.flush(); logger.wait(5)

    (out / "sent.jsonl").write_text("\n".join(json.dumps(s) for s in sent), encoding="utf-8")
    seen = [json.loads(s) for s in (out / "keys.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
    names = [e["key"] for e in seen if e["down"]][:len(order)]
    back = dict(zip(names, order))
    typed = [e for e in seen if e["key"] in back]              # other keys (the user's, a bot's) are not ours
    other = [e for e in seen if e["key"] not in back]
    seen = [dict(e, key=back[e["key"]]) for e in typed[2 * len(order):] if not e.get("end")]

    same_order = [(s["key"], s["down"]) for s in sent] == [(e["key"], e["down"]) for e in seen]
    rep = {"cap": a.cap, "mode": "tick 7.5 ms" if a.mode else "at once", "baud": a.baud, "seconds": a.seconds,
           "keys_typed_as": {k: f"F{13 + FKEYS.index(v)}" for k, v in keymap.items()}, "keys_left_out": dropped,
           "events_sent": len(sent), "events_seen": len(seen), "same_order": same_order,
           "marked_injected": sum(1 for e in seen if e.get("inj")),
           "other_keys_logged": len(other), "other_keys_injected": sum(1 for e in other if e.get("inj")),
           "hook_lag_5ms_or_more": sum(1 for e in seen if e.get("lag")),
           "sent_late_after_due_ms": pct([s["t"] - s["due"] for s in sent]),
           "grid_recorded": grids([e["t"] for e in stream]),
           "grid_seen": grids([e["t"] for e in seen])}
    if len(sent) == len(seen) and same_order:
        rep["send_to_hook_ms"] = pct([e["t"] - s["t"] for s, e in zip(sent, seen)])
        hr, hs = holds(stream), holds(seen)
        rep["hold_seen_minus_recorded_ms"] = pct([x - y for x, y in zip(hs, hr)])
        rep["hold_abs_error_ms"] = pct([abs(x - y) for x, y in zip(hs, hr)])
    ans_ok = [x for x in answers if x[1] == 0]
    rep["answers"] = len(ans_ok)
    rep["answers_not_ok"] = collections.Counter(x[1] for x in answers if x[1] != 0)
    (out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


def last_down(stream, k):
    for s in reversed(stream):
        if s["key"] == k and s["down"]:
            return s
    return None


if __name__ == "__main__":
    main()
