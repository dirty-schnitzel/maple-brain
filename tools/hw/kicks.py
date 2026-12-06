"""The kick bank (<corpus>/kicks/, written by run / serve: neuro/runtime/kick.py): every kick, then the kicks grouped
by the error box's text.

    .venv\\Scripts\\python tools\\hw\\kicks.py [--root DIR]

Each row: when, the character, the key path (SendInput / the board, +fwd = --forward-keys), what the bot was doing,
seconds from the last key to the kick, the box's text.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def load(root: Path) -> list:
    p = root / "kicks.jsonl"
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(rows: list) -> str:
    if not rows:
        return "no kick in the bank"
    out = []
    for r in rows:
        keys = r.get("keys") or {}
        path = (keys.get("path") or "?") + ("+fwd" if keys.get("forward_keys") else "")
        since = r.get("s_since_last_key")
        out.append(f"{r['kick'][:19]}  {(r.get('character') or '?'):12} {path:14} {(r.get('phase') or '-')[:36]:36} "
                   f"{'-' if since is None else f'{since:.0f} s':>7}  {r.get('text') or ''}")
    out.append("")
    out.append("by the box's text:")
    for t, n in Counter(r.get("text") or "" for r in rows).most_common():
        out.append(f"  {n:3}  {t}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="the bank's folder (default: <corpus>/kicks)")
    a = ap.parse_args()
    if a.root:
        root = Path(a.root)
    else:
        from neuro.runtime.kick import kicks_root
        root = kicks_root()
    print(f"{root}\n{table(load(root))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
