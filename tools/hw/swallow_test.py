"""Does the game still see a key that a low-level keyboard hook swallowed? (the first question of key forwarding)

    .venv\\Scripts\\python tools\\hw\\swallow_test.py [--seconds 30] [--lead 6]       # an elevated console

Forwarding the user's own keys through the Leonardo on ONE PC needs the user's keyboard hidden from the game: a
low-level hook swallows its keys, the board types them again. A hook hides a key from programs that read window
messages; a program that reads raw input (DirectInput sits on it) may get the key all the same - then every key
would arrive twice and no hook can help. This test answers it for the game in front:

  1. start it, switch to the game within the lead time (a high beep = the hook swallows from now);
  2. between the beeps press walk keys, jump, attack on the keyboard: does the character react?
  3. the low beep = keys are normal again. It prints what it swallowed, so "nothing happened" can be told from
     "the hook saw nothing" (a console that is not elevated sees no key of an elevated game).

The mouse is left alone. Nothing is sent to the board; the hook ends with the process.
"""
from __future__ import annotations

import argparse
import sys
import time
import winsound
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
sys.path.append(str(HERE.parent.parent))
from keys_check import LLKHF_EXTENDED, LLKHF_INJECTED, LLKHF_UP, Hooks  # noqa: E402
from maplebrain.keyboard import EXTENDED, SCAN  # noqa: E402

NAMES = {(v, False): k for k, v in SCAN.items()} | {(v, True): k for k, v in EXTENDED.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--lead", type=float, default=6.0)
    args = ap.parse_args()
    hooks = Hooks(swallow_mouse=False)
    print(f"switch to the game now: keys are swallowed in {args.lead:g} s, for {args.seconds:g} s", flush=True)
    time.sleep(args.lead)
    hooks.keys.clear()
    hooks.swallow = True
    winsound.Beep(1200, 150)
    try:
        time.sleep(args.seconds)
    finally:
        hooks.swallow = False
        ev = list(hooks.keys)
        hooks.close()
        winsound.Beep(500, 250)
    downs = Counter()
    for _, vk, scan, flags in ev:
        if not flags & LLKHF_UP:
            downs[NAMES.get((scan, bool(flags & LLKHF_EXTENDED)), f"vk{vk:02X}/sc{scan:02X}")] += 1
    injected = sum(1 for e in ev if e[3] & LLKHF_INJECTED)
    print(f"swallowed {len(ev)} key events ({injected} flagged injected); key-downs with auto-repeat, per key:")
    print("  " + (", ".join(f"{k} x{n}" for k, n in downs.most_common()) or "none - the hook saw no key"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
