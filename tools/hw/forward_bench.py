"""The key forwarder alone, with an audit of which keyboard each key event really came from.

    .venv\\Scripts\\python tools\\hw\\forward_bench.py COM8 [--seconds 60] [--lead 6] [--tick 0] [--out NAME]

Between the two beeps every key typed on the user's keyboard is swallowed and typed by the board
(maplebrain/forward.py), as `serve --arduino COM8 --forward-keys` does; nothing else of the bot runs. Type into
Notepad: text, a key held for its auto-repeat, Shift / Ctrl combinations, the arrows.

The audit: Raw Input names the device of every key event, but only after the hook has decided. Both streams
are kept and paired afterwards (the same scan code and direction, in order, within 0.2 s), and the board's
device is learned from one F15 the board types at the start. The table then says, per decision of the
forwarder, where the events really came from:
    through   + the board          right            swallowed + the user's keyboard   right
    through   + the user's keyboard  a LEAK         swallowed + the board             a key the game lost
Only counts are printed and stored (F:\\dev\\maple-corpus\\work\\second-pc\\<NAME>.json): no key names, no text.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import winsound
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
sys.path.append(str(HERE.parent.parent))
from link import KEY_F15  # noqa: E402
from rawsrc_probe import RawLog, device_name  # noqa: E402
from maplebrain.forward import LLKHF_UP, Forwarder, KeyHook  # noqa: E402
from maplebrain.leonardo import Leonardo  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\second-pc")
F15_MAKE = 0x66


def audit(hook_log: list, raw: list, board) -> tuple[Counter, list]:
    """Pair each hook event with its Raw Input event -> counts of (decision, source), and through-events' delays
    from the user's key to the board's (seconds), per forwarded key-down."""
    used = [False] * len(raw)
    table = Counter()
    start = 0
    for t, vk, scan, flags, swallowed in hook_log:
        up = bool(flags & LLKHF_UP)
        src = "no raw input event"
        while start < len(raw) and raw[start][0] < t - 0.5:
            start += 1
        for i in range(start, len(raw)):
            rt, dev, make, rup = raw[i]
            if rt > t + 0.2:
                break
            if not used[i] and make == scan and rup == up and rt >= t - 0.01:
                used[i] = True
                src = "the board" if dev == board else "injected" if not dev else "the user's keyboard"
                break
        table[("swallowed" if swallowed else "through", src)] += 1
    return table, [r for r, u in zip(raw, used) if not u]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--lead", type=float, default=6.0)
    ap.add_argument("--tick", type=float, default=0.0, help="the firmware's own key clock in ms (7.5), 0 = at once")
    ap.add_argument("--out", default="forward_bench")
    args = ap.parse_args()
    raw = RawLog()
    if raw.error:
        print(raw.error)
        return 1
    leo = Leonardo(args.port, tick_ms=args.tick)
    leo._write("D", KEY_F15)                        # one F15 from the board: its Raw Input device
    time.sleep(0.05)
    leo._write("U", KEY_F15)
    time.sleep(0.15)
    f15 = [r for r in raw.rows if r[2] == F15_MAKE]
    board = f15[0][1] if f15 else None
    if board is None:
        print("the board's F15 did not arrive: is its USB plug in this PC? nothing forwarded")
        leo.close()
        raw.close()
        return 1
    print(f"the board: {device_name(board)}")
    print(f"switch to Notepad: your keyboard is forwarded in {args.lead:g} s, for {args.seconds:g} s", flush=True)
    time.sleep(args.lead)
    n0 = len(raw.rows)
    hook = KeyHook(Forwarder(leo))
    hook.log = []
    hook.start()
    winsound.Beep(1200, 150)
    try:
        time.sleep(args.seconds)
    finally:
        hook.stop()
        winsound.Beep(500, 250)
        time.sleep(0.3)
        leo.close()
        raw.close()
    table, unpaired = audit(hook.log, raw.rows[n0:], board)
    print(hook.fwd.stats())
    print(leo.stats() + f"; hook lag max {hook.lag_max} ms" + (f"; hook error {hook.error}" if hook.error else ""))
    print("the audit (decision, where the event really came from):")
    for (dec, src), n in sorted(table.items()):
        mark = {("through", "the user's keyboard"): "   <- LEAK", ("swallowed", "the board"): "   <- lost"}
        print(f"  {n:6d}  {dec:9s}  {src}{mark.get((dec, src), '')}")
    src = Counter("the board" if d == board else "injected" if not d else "the user's keyboard"
                  for _, d, _, _ in unpaired)
    print(f"Raw Input events with no hook event: {dict(src) or 0}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.out}.json").write_text(json.dumps({
        "port": args.port, "tick_ms": args.tick, "seconds": args.seconds, "forwarder": hook.fwd.n,
        "leonardo": leo.stats(), "hook_lag_max_ms": hook.lag_max, "hook_error": hook.error,
        "audit": [[dec, src, n] for (dec, src), n in sorted(table.items())],
        "raw_without_hook": dict(src)}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
