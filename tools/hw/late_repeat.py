"""The stuck key of 2026-12-06 on the board alone: does a release by the bot leave the key down for "the user"?

    .venv\\Scripts\\python tools\\hw\\late_repeat.py COM8 [--n 60] [--key right] [--lead 6]

Put Notepad in front and DO NOT TOUCH THE KEYBOARD between the two beeps. The forwarder's hook runs as in
`serve --arduino COM8 --forward-keys`; the "bot" holds one key 0.7-1.1 s (long enough for Windows to auto-repeat
the board's key) and lets go, N times. Nobody types, so the forwarder must never take a key for the user's:

    taken for the user's (forwarded)   must be 0. Each one is an auto-repeat that Windows made before the
                                       board's key-up arrived, seen by the hook after the bot had let go; the
                                       forwarder typed it again and the key stayed down (until the user pressed
                                       and released that key themselves)
    repeats after a release            the same events, recognised (forward.py's rule since the fix)
    left held at the end               must be none

Measured 2026-12-06: see docs/arduino.md, "The stuck key".
"""
from __future__ import annotations

import argparse
import random
import sys
import time
import winsound
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from maplebrain.forward import Forwarder, KeyHook  # noqa: E402
from maplebrain.leonardo import CODES, Leonardo  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--key", default="right")
    ap.add_argument("--lead", type=float, default=6.0)
    a = ap.parse_args()
    leo = Leonardo(a.port)
    fwd = Forwarder(leo)
    hook = KeyHook(fwd).start()
    if hook.error:
        print(hook.error)
        return 1
    print(f"Notepad in front, hands off the keyboard: {a.lead:g} s ...")
    time.sleep(a.lead)
    winsound.Beep(880, 150)
    stuck_after = []
    try:
        for i in range(a.n):
            leo.send(a.key, False)
            time.sleep(random.uniform(0.7, 1.1))
            leo.send(a.key, True)
            time.sleep(random.uniform(0.15, 0.3))
            if CODES[a.key] in leo.user:
                stuck_after.append(i)
                leo.send_code(CODES[a.key], True)          # let go for the next round; counted above
                with fwd.lock:
                    fwd.phys.clear()
                time.sleep(0.1)
    finally:
        held = sorted(leo.held())
        hook.stop()
        leo.close()
        winsound.Beep(660, 150)
    n = fwd.n
    print(f"{a.n} releases of '{a.key}' after a 0.7-1.1 s hold")
    print(f"taken for the user's (forwarded): {n['forwarded']} key events; the key was left down after "
          f"{len(stuck_after)} of {a.n} releases {stuck_after}")
    print(f"repeats after a release (recognised): {n.get('late_repeat', 'not counted by this build')}")
    print(f"left held at the end: {held or 'none'}; hook lag max {hook.lag_max} ms")
    print(fwd.stats())
    print(leo.stats())
    return 0


if __name__ == "__main__":
    sys.exit(main())
