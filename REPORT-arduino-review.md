# Review: the Arduino key path (`serve-arduino-pr` against `dev`), 2026-12-06

Scope: `git diff origin/dev...origin/serve-arduino-pr` (12 commits, 30 files). Read in full: `leonardo.py`,
`forward.py`, the touched parts of `keyboard.py`, `__main__.py`, `hunt_v2.py`, `keylog.py`, the firmware, `build.ps1`,
both test files, and the code they call (`runtime/keys.py`, `record.py`, `runner.py`, `window.wait_back`).
No code was changed. "Confirmed (script)" means the case was replayed on the real classes with a fake serial port and
a fake clock: `review_cases.py` (scratchpad, printed results quoted below). `pytest tests/test_leonardo.py
tests/test_forward.py tests/test_keylog.py tests/test_keys.py`: green.

**The decision for the user:** findings 1 and 2 should be fixed before the merge. Finding 1 can leave the user's
keyboard dead. Finding 2 can drop a key the user pressed and then silently block the bot's own use of that key.
Everything else can follow after the merge.

## Findings, most severe first

### 1. A board that does not answer leaves the user's keyboard dead (`--forward-keys`)
- **Where:** `leonardo.py:230-242` (`ok` turns False only when `ser.write` raises), `leonardo.py:321-344` (the read
  loop never notices silence), `forward.py:105` (the forwarder fails open only on `not ok`).
- **Defect:** the writes go to the USB-to-TTL adapter, and they succeed whether or not the board is there.
  Nothing checks that answers or echoes come back.
- **Failure:** with `serve --arduino COM8 --forward-keys`, any of these makes every key the user presses get
  swallowed and never typed: the Leonardo's own USB cable is pulled; the board resets or sits in its bootloader;
  a TTL wire is loose or swapped (docs/arduino.md: "TX to pin 0 = no answer"); or `--arduino` names another serial
  device. Ctrl+C is swallowed too, so the console can only be closed with the mouse. At start-up the constructor
  sends `R` and `T` and waits for no answer, so a wrong port is not caught there either.
- **Script:** ten events with no echo were all swallowed (`True` x10), `ok` stayed True, and `echo_expired` went
  to 8. Confirmed.
- **Suggested fix:** wait for the answers to `R` and `T` at start-up and refuse to start without them. Then set
  `ok = False` when no answer has arrived for about 100 ms after a command or heartbeat (answers are already
  counted). The forwarder can also fail open after two echoes in a row that never come back.

### 2. A stale echo at the head of a key's queue swallows the board's real key, and the key then sticks on the board
- **Where:** `forward.py:91-99` (`_is_echo` compares only the queue's head), `leonardo.py:278-281` (the echo is
  queued before the write and is never taken back), `leonardo.py:310-319`.
- **Defect:** an echo the board will never produce stays at the head of that key's queue for 0.3 s. While it is
  there, it hides a real echo of the opposite direction queued behind it, and it can match a user event of its
  own direction.
- **Ways to get a stale echo:**
  - (a) the board's dead-man key-up reaches the hook before its `0xDD` answer reaches the read thread, so a `U`
    is sent for a key the board already let go;
  - (b) the firmware refuses a seventh key (status 2, `leonardo_hid.ino:74`);
  - (c) the race in finding 4.
- **Failure, case (a):**
  1. The user presses q again. The board's down is not recognised as the echo (the stale `U` is at the head), so
     it is treated as the user's auto-repeat and swallowed: **the game never gets the press.**
  2. The user's key-up then matches the stale `U` and goes straight to the game.
  3. Now `phys` and `Leonardo.user` both still hold q, and the board holds q down. `Leonardo.send` suppresses the
     bot's own q (`leonardo.py:255`), so **the bot cannot press q** until the user presses q again.
  - **Script:** confirmed (`phys: {(16, False): 113}`, `leo.user: {113}`, no new `D` for the bot's q).
- **Failure, case (b):** the seventh key is lost (a documented limit). If the user presses it again within 0.3 s,
  their own keyboard's event matches the stale `D` and goes to the game untracked (`swallowed: False`, `phys: {}`).
  Confirmed (script).
- **Likelihood:** this is a candidate for the "1-2 dropped keys" the user may have seen, but the forwarder's
  counters from that session were not kept, so it cannot be told.
- **Suggested fix:** keep `seq -> (code, up)` and drop the echo when the answer's status is non-zero. On a
  `DEADMAN` answer, clear `echo` and `phys` too. Match an echo anywhere in the code's queue, not only at its head.

### 3. Windows can silently remove the hook, which leaves the user's held keys held on the board for good
- **Where:** `forward.py:199-214` (the hook does serial I/O and waits for `Leonardo.lock`), `forward.py:219-231`.
- **Defect:** the hook procedure runs Python under the GIL that the perceiver shares, takes `Forwarder.lock`, and
  inside `send_code` takes `Leonardo.lock`, which the bot's key thread or the heartbeat may hold during their own
  `ser.write` (`write_timeout` 0.5 s). If one call takes longer than `LowLevelHooksTimeout`, Windows 7 and later
  remove the hook without any notice. Nothing in `KeyHook` can detect that.
- **Failure:** the user is holding left when the hook is removed. Their key-up now goes to the game directly,
  but `Leonardo.user` keeps left, so the board holds it until `close()`, and the bot's own left is suppressed
  (finding 2's effect) for the rest of the session. The keyboard itself does work again (it fails open).
- **How sure:** plausible. The hook's lag during a hunt has never been measured (docs/arduino.md, "Not checked yet").
- **Suggested fix:** the hook only classifies the event and puts the board command on a queue; a writer thread does
  the I/O. Log `lag_max` at the end of every hunt. A watchdog can compare the hook's call count with the board's
  echoes.

### 4. `release_all`'s `R` can let go of a key the user has just pressed
- **Where:** `leonardo.py:283-295`.
- **Defect:** `if self.user:` is read on the bot's thread with no lock, and the hook thread can add to `user`
  before the `_write("R")` that follows.
- **Failure:** the board releases the user's newly pressed key while `user` and `phys` still hold it. The game sees
  the key go up mid-hold; the user's next auto-repeat re-presses it, about 33 ms later or after the 0.5 s repeat
  delay.
- **When:** the call happens at every hunt's end (`hunt_v2.py:127`, `Keyboard.release_all`), which is exactly when
  the user is pressing F8.
- **Script:** confirmed (`[('D',216), ('D',113), ('R',0)]`, `leo.user: {113}`).
- **Suggested fix:** do the whole `release_all`, `send` and `send_code` under `Leonardo.lock` (an RLock), with
  `on_key` called inside it.

### 5. `rehook()` opens a gap with no hook, and a key-up inside that gap sticks the key on the board
- **Where:** `forward.py:226-231`, `forward.py:237-243`. It runs on every recording start
  (`keylog.py:99` <- `record.py:372`, serve's F5).
- **Defect:** the old hook is removed before the new one is installed, and the GIL can make the gap several ms
  long.
- **Failure:** the user presses F5 while holding an arrow key and lets go of the arrow inside the gap. The key-up
  goes to the game, the board keeps the arrow down, and the bot cannot press that arrow until the user presses it
  again (finding 2's effect). Key-downs inside the gap also leak to the game.
- **How sure:** plausible, with a low chance per F5.
- **Suggested fix:** install the new hook first, then remove the old one; both are on the same thread.

### 6. With `--arduino`, keys.jsonl can no longer tell the bot's keys from the user's
- **Where:** `keylog.py:126` (`inj` comes from `LLKHF_INJECTED`), `record.py:35` (the docstring: "keys.jsonl marks
  the bot's inj").
- **Defect:** the board's keys are real hardware input, so a serve recording (F5) made during a hunt with
  `--arduino` logs every bot key as the player's.
- **Failure:** `tools/combat/probe/human*.py` and `presses.py` filter out `inj` to keep only the human keys. On such
  a recording they would count the bot's keys as human, and a bank capture would carry bot input labelled as
  human play.
- **How sure:** confirmed by reading.
- **Suggested fix:** let the KeyLogger mark the board's echoes of the bot's keys, for example from
  `Leonardo.on_key`. At the least, write the key path into `session.json` and fix the `record.py` docstring.

### 7. A lost link pauses the hunt for good
- **Where:** `keyboard.py:115`, `window.py:99-107`.
- **Defect:** `ok` never turns True again, so `wait_back` loops until F8.
- **Failure:** after a USB hiccup, serve has to be restarted. That is acceptable, but nothing says so: the pause
  line names a foreground window, not the link. Confirmed by reading. Low severity.

### 8. `bring_to_front`'s Alt tap may arrive after `SetForegroundWindow`
- **Where:** `keyboard.py:178-181`.
- **Defect:** under SendInput the Alt tap is in the input queue before the call returns. Through the board it
  arrives 2-9 ms later, after `SetForegroundWindow` has already run, so the foreground lock may still be on.
- **Also:** the tap becomes a real 8 ms Alt press that reaches the game, which is not a tap a hand makes.
- **How sure:** plausible. It is used by `run` / `goto` (`runner.py:269`, `:446`).

### 9. Small defects
- **`--arduino-tick` above 127.5 ms wraps silently.** `leonardo.py:222`: `round(tick_ms * 2) & 0xFF`, so 200 ms
  becomes 72 ms (script: 144 x 0.5 ms). A negative value gives nonsense. Confirmed.
- **The firmware reports "six keys down" as status 2,** "unknown op or key" (`leonardo_hid.ino:11`, `:74`, `:106`).
  The hunt's "refused" count cannot tell the two apart.
- **`'T'` to mode 0 strands the tick queue.** `leonardo_hid.ino:128-131`: commands queued in tick mode are never
  acted until an `R`. leonardo.py always sends `R` first, so this cannot happen today. Confirmed by reading.
- **Two docstrings point to the wrong branch.** `leonardo.py`'s docstring and `ARDUINO_HELP` say the firmware is on
  branch `second-pc`; it is in this branch.
- **The firmware's header** still says "a prototype, not the final sender".
- **`leonardo.py`'s docstring overstates the failure handling.** "a link that fails (the cable out) ... ok turns
  False" holds only for the adapter's cable (finding 1).

## Answers to the prompt's questions, in short

**1. A key left held.**
- Sound: the hunt's stop, pause, focus loss, Lie Detector and exception paths. Each releases through
  `KeyDriver.release_all` and `Keyboard.release_all` in `finally`.
- Sound: `atexit` runs LIFO, so the hook's stop (and `Forwarder.stop`'s key-ups) runs before `leo.close()`'s `R`.
  That is the right order.
- Sound: when the process is killed, the hook dies with it and the dead-man (1 s) lets go. A dead-man clears
  `down`, and the KeyDriver's own repeat then re-presses a key the bot still wants.
- Holes: findings 2-5.

**2. The forwarder's rule.**
- Sound: a tap shorter than the echo, both orders. Two keys inside one 8 ms poll are fine, because the queue is
  per key code and each report goes out as its own packet in order.
- Sound: a key pressed before the hook started and released after it heals itself.
- The auto-repeat pairing is sound at Windows' default rate. With a 33 ms period, the gap within a pair is at
  most 16.5 ms whatever the delay, so it stays under `pair_s` 20 ms even in 7.5 ms tick mode. With a slow repeat
  rate setting and more than 20 ms of hook lag plus link delay, every repeat is swallowed.
- An echo older than 0.3 s: the board's down is swallowed as a lone repeat. The cause is hook lag (finding 3).
- The six-key limit: finding 2(b).
- Not judgeable here: fake shifts (numpad with NumLock and Shift) and AltGr's fake LCtrl. Which scan code and
  extended flag they carry in a low-level hook decides whether they are forwarded or let through. See the last
  section.

**3. Threads.**
- No deadlock. The order is always `Forwarder.lock` -> `Leonardo.lock`: the bot thread releases `Forwarder.lock`
  (`sent`) before `_write`, and the read thread takes no lock.
- `down`, `user` and `on_answer`'s clears are check-then-act without a lock: finding 4, and the dead-man case of
  finding 2.
- A slow `ser.write` inside the hook: finding 3.

**4. Fail open.**
- These are all back to a normal keyboard: an exception in the hook (caught, `CallNextHookEx`), the adapter
  unplugged (the write raises, `ok` False, so the next event passes; the one key in flight is lost), the port taken
  at start (the error is raised before the hook), and the process killed.
- These are not: the board silent (finding 1) and the hook removed by Windows (finding 3, where the keyboard
  works but a held key stays held).

**5. Unchanged without the flags.** Yes. `_sender` and `_forwarder` are None, so `_send`, `focused`,
`release_all`, `KeyLogger.start` (the rehook is a no-op) and the hunt's log (`sender_stats` returns "") behave as
on `dev`. pyserial is imported only when a port is opened.

**6. The project's rules.**
- `echo_s` 0.3, `pair_s` 0.02, `heartbeat_s` 0.25, `write_timeout` 0.5 and the baud rate are timings and belong in
  `config.py` (an `Arduino` class), per CLAUDE.md.
- `heartbeat_s` must stay well under the firmware's 1 s dead-man: say so beside it.
- No game key is named in the new code (`CODES` and `USAGE` are name tables).
- `encoding`: no new text-mode `open` without it.
- "Only input a real hand could make": findings 8 and 2(b), and "no repeats at all while held" in the lone-repeat
  case.

**7. Tests: what is missing, and the test that would catch each gap.**
- Finding 1: the board silent, then `event()` lets keys through. This needs an answer timeout.
- Finding 2(a): the dead-man key-up before its answer (the script's case 2).
- Finding 2(b): a refused answer retracts the echo.
- Finding 4: an `on_key` that calls `fwd.event` between the check and the `R` (the script's case 4).
- `Leonardo._read_loop`: resync, a bad checksum, an answer split across reads. It has no test today.
- `KeyHook`: the proc's fail-open on an exception, and rehook's order (with a fake `user32`).
- `keylog.forwarder_first`: `KeyLogger.start()` calls the forwarder's `rehook`.
- `__main__`: the atexit order (the hook's stop before `leo.close`).
- The pair rule with an offset over `pair_s`.

**8. Firmware.**
- Sound:
  - The parser resyncs on the start byte. A false frame after a lost byte needs a valid XOR (1 in 256) and a valid
    op, so it is very unlikely.
  - `usageOf` matches `forward.code_of` for every table entry (the test mirrors it), and all codes stay at or
    below 237.
  - The report's six slots and modifier bits are right. `keysDown` and the report agree, because no two codes in
    use share a usage.
  - The dead-man uses an unsigned difference, so it is safe when `micros` wraps.
  - `QN` 32: only tick mode queues, and the queue is drained on every tick.
- Note: when three or more reports are made within one 8 ms poll, `USB_Send` blocks (two banks), and the 64-byte
  Serial1 receive buffer can overflow only if more than 10 commands arrive meanwhile. That is unlikely with today's
  traffic.
- `build.ps1`:
  - `-Upload -Bootloader` compiles first (line 450), which eats into the ~8 s bootloader window. Add `-NoCompile`,
    or upload from `--build-path` without compiling.
  - The default `-Board receiver` is the build with the USB serial port, which does not work on this PC. Make the
    default `receiver_nocdc`, the board that is flashed.
  - The non-bootloader upload (the 1200-baud touch) cannot work on `receiver_nocdc` at all, because it has no port.

## What cannot be judged without the board
- The hook's lag, and Windows' `LowLevelHooksTimeout` behaviour, during a real hunt (findings 3 and 5).
- What a low-level hook reports for fake shifts (Shift plus the numpad with NumLock on) and for AltGr's LCtrl on
  the Hebrew layout. If they come as `(0x2A|0x1D, False)`, the forwarder takes them for the user's own Shift or
  Ctrl.
- Whether the "1-2 dropped keys" were finding 2: keep `fwd.stats()` and `lag_max` after a hunt with forwarding.
- How often finding 1's silent board and the dead-man race (finding 2a) happen in practice; whether
  `bring_to_front` still lifts the foreground lock through the board (finding 8).
