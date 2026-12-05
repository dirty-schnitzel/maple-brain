# Session prompt: code review of the Arduino key path before it merges into `dev`

Run as: Opus, high. A review session: it reads and reports, it does not fix (fixes are a later session on the
user's word, on `serve-arduino`). The branch to review is **`serve-arduino-pr`** against `dev`
(`git diff origin/dev...origin/serve-arduino-pr`): `serve-arduino` without its `[no-merge] brain:` commit
69258fc, which is never merged and is not part of the review. Work in a worktree of `serve-arduino-pr`; leave the
main folder and `.claude/worktrees/serve-arduino` alone. No board and no game are needed.

Read first: `docs/arduino.md` (the state and what was measured), then the docstrings of `maplebrain/leonardo.py`
and `maplebrain/forward.py` (THE RULE). Use `/code-review high` on the diff if it helps, but answer the questions
below yourself, each with file:line and a concrete failure (inputs / state -> the wrong result).

## What the change is
- `--arduino PORT [--arduino-tick MS]` (run / serve / goto): every key the bot sends leaves through an Arduino
  Leonardo that enumerates as a Logitech Unifying receiver (`maplebrain/leonardo.py`, `keyboard.use_sender`,
  `firmware/`), commanded over a USB-to-TTL adapter. A hunt's log gets the board's counters.
- `serve --arduino PORT --forward-keys`: a low-level keyboard hook swallows the user's own keyboard and the board
  types it again (`maplebrain/forward.py`); `runtime/keylog.py` keeps its hook behind the forwarder's.
- Bench tools `tools/hw/*.py`, the firmware and its build script, `docs/arduino.md`.

## Questions, in this order of weight
1. **A key left held.** Every path on which a key can stay down on the board or in Windows' view after the bot or
   the user let go: a hunt's stop, pause and resume, focus lost, an exception in the hunt loop, Ctrl+C / atexit
   order (`__main__.py`: the hook's stop, then the board's close), the link failing mid-press, the dead-man, the
   bot's `release_all` while the user holds keys (`Leonardo.user`), `KeyHook.rehook()` while a key is down.
2. **The forwarder's rule (`Forwarder.event`).** Cases where an event is classified wrongly: the user's key let
   through (a leak), the board's key swallowed (the game loses it), a key typed twice. Think of: a tap shorter
   than the echo's delay; two keys changing within one 8 ms poll (the board's echoes then arrive together - is
   the per-code echo queue enough?); an echo older than 0.3 s; auto-repeat pairs whose order or gap differs
   (`pair_s` 20 ms against Windows' repeat periods and the 7.5 ms tick mode); the six-key limit (a seventh key
   is refused: what do `phys` and `Leonardo.user` hold then?); modifiers and their right-hand twins; Windows'
   "fake shift" events with the numeric pad; AltGr; a key pressed before the hook started and released after.
3. **Threads.** The hook thread, the bot's key thread, the board's read and heartbeat threads: `Leonardo.down` /
   `user` / `on_key` are touched without `Leonardo.lock`; `Forwarder.lock` is taken in `sent` from the bot's
   thread while the hook thread holds it and calls `send_code` (lock order, a deadlock?). What a slow
   `ser.write` (write_timeout 0.5 s) does to the hook's time limit (Windows drops a hook that is too slow).
4. **Fail open.** Anything that can leave the user's keyboard dead: an exception in the hook, the board
   unplugged, the port taken, the process killed. Is every one of them back to a normal keyboard?
5. **The bot unchanged without the flags.** With no `--arduino` the SendInput path, the hunt loop and the
   recorder must behave exactly as on `dev` (`keyboard.py`, `hunt_v2.py`, `keylog.py`, `__main__.py`).
6. **The project's rules** (CLAUDE.md, `.claude/rules/brain.md`): no game key named in code; thresholds and
   timings in config (`echo_s`, `pair_s`, the heartbeat are constructor defaults today - say whether they belong
   in `config.py`); "only input a real hand could make"; `encoding="utf-8"`; docstrings true to the code.
7. **Tests.** What `tests/test_leonardo.py` and `tests/test_forward.py` do not cover among 1-4; for each gap the
   test that would catch it. `KeyHook` and `runtime/keylog.py`'s `forwarder_first` have no test.
8. **The firmware** (`firmware/leonardo_hid/`): the parser, the queue (QN 32), the dead-man, `usageOf`, the
   keyboard report with six keys; anything that can type a wrong key or hold one. `firmware/build.ps1`: its
   bootloader upload compiles first (docs/arduino.md, "Flashing").

## Report
Findings most severe first, each: file:line, the defect in one sentence, the failure scenario, how sure
(confirmed by reading or by a test you ran / plausible). Then what you checked and found sound, and a short list
of what cannot be judged without the board. Do not report style. Write it to `REPORT-arduino-review.md` on a
branch of your own off `serve-arduino-pr` and push it; change no code.
