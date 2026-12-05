# The Arduino key path

Branch `serve-arduino` (worktree `.claude/worktrees/serve-arduino`). State of 2026-12-06. How to build, flash and
recover the board: `firmware/README.md`. The measuring plan this grew out of: `PLAN-second-pc.md`.

## What it is
An Arduino Leonardo (ATmega32U4) is the keyboard + mouse of the PC its USB plug is in. The bot sends it 6-byte
commands over a serial line; the board turns each into a USB HID report. Nothing is injected with SendInput. With
`--forward-keys` the user's own keyboard goes through the board too.

```
 maplebrain  --  keyboard._send  --  leonardo.Leonardo(port)  --  USB-to-TTL adapter, 115,200 baud  --  the Leonardo  --  USB HID  --  the game's PC
 the user's keyboard  --  forward.KeyHook (swallows)  --  forward.Forwarder  --^
```

| Piece | Where |
|---|---|
| The PC side: `--arduino PORT [--arduino-tick MS]` on `run` / `serve` / `goto` | `maplebrain/leonardo.py` (the protocol in its docstring), `maplebrain/keyboard.py` (`use_sender`), `maplebrain/__main__.py`; tests `tests/test_leonardo.py` |
| The user's keys through the board: `serve --arduino PORT --forward-keys` | `maplebrain/forward.py` (THE RULE in its docstring); tests `tests/test_forward.py` |
| The firmware | `firmware/leonardo_hid/leonardo_hid.ino` (commands, the queue, the 1 s dead-man), `logi_hid.h / .cpp` (the USB HID side) |
| The board entries (the USB identity) | `firmware/hardware/maplebrain/avr/boards.txt`: `receiver`, `receiver_nocdc` (flashed) |
| Build / flash | `firmware/build.ps1` (arduino-cli 1.6.0 at `C:\Users\Yoav\dev\arduino-cli\`, core `arduino:avr` 1.8.8) |
| Dumps | `tools/hw/usb_dump.py` (device / configuration / strings through the hub), `tools/hw/hid_caps.py` (the HID collections Windows parsed) |
| Bench tools | `tools/hw/link.py`, `p2_link.py`, `p3_grid.py` (PLAN-second-pc P2 / P3); `keys_check.py` (every key name and the mouse, read back); `swallow_test.py`, `rawsrc_probe.py`, `forward_bench.py`, `late_repeat.py` (key forwarding) |
| The dumps and numbers taken | `F:\dev\maple-corpus\work\second-pc\`: `usb-identity\` (`before`, `after`, `nocdc` + `_caps`, `c52b_caps.txt`), `p2_link_nocdc.json`, `keys_check_nocdc.json`, `forward_bench.json` |

The PC side takes the port by name only (`--arduino COM8`); nothing looks the board up by vendor / product id.
A hunt's log ends with the board's counters of that hunt (`arduino COM8[, 7.5 ms tick]: N commands, N answered,
N refused, dead-man N`); commands count the heartbeats, and an answer still on the wire is not counted yet.

## The USB identity (the user, 2026-12-05)
The board enumerates as the user's own Logitech Unifying receiver, 046D:C52B, not as an Arduino. The target was
chosen because the firmware is a keyboard and a mouse, as a receiver is, and because every value could be read from
the real unit on this PC.

| Field | Stock Leonardo | The real receiver | The board: `receiver_nocdc` (flashed 2026-12-05, measured) |
|---|---|---|---|
| idVendor:idProduct | 2341:8036 | 046D:C52B | 046D:C52B |
| bcdDevice | 0100 | 2411 | 2411 |
| Strings | "Arduino LLC" / "Arduino Leonardo" | "Logitech" / "USB Receiver" | as the receiver |
| Serial string | "HIDFG" | none | none |
| Device class | EF/02/01 | 00/00/00 | 00/00/00 |
| bMaxPacketSize0 | 64 | 32 | **64** |
| Max power | 500 mA | 98 mA | 98 mA |
| Configuration's string index | 0 | 4 | **0** |
| Interfaces | CDC x2, one HID (mouse + keyboard by report id) | 0 boot keyboard, 1 boot mouse, 2 vendor | the receiver's three (0-2) |
| HID endpoints: packet / interval | 64 / 1 ms | 8 / 8 ms, 8 / 2 ms, 32 / 2 ms | as the receiver (endpoints 1-3) |
| Report descriptors | 101 bytes | 59 / 148 / 98 bytes | 59 / 148 / 98 |
| bcdHID | 1.01 | 1.11 | 1.11 |

How it is done without editing the installed core: the ids, strings and power are build flags of a repo-local
board entry that references Arduino's core; the interfaces are a PluggableUSB module of the sketch
(`logi_hid.cpp`) in place of the Keyboard / Mouse / HID libraries; the device descriptor is answered by that same
module, which the core asks before it answers itself (USBCore.cpp, `SendDescriptor`).

**Measured after the flash (`usb-identity\nocdc.txt`, `nocdc_caps.txt`):** the two bold fields are the only
differences in the device and configuration descriptors; no device of the board is in error (its interface 0 is
"Logitech USB Input Device", status OK, as the real one's); it has no COM port; all eight HID collections Windows
parsed from the board are identical, field for field, to the real receiver's. The raw report-descriptor bytes
cannot be read on Windows (the hub refuses the request, no public dump has them): `logi_hid.cpp`'s are rebuilt
from the parsed list and have the receiver's lengths; a byte-level difference with the same meaning cannot be
ruled out.

### What still differs from the real receiver
- `bMaxPacketSize0` 64 (32) and the configuration's string index 0 (4): fixed inside Arduino's core. Matching them
  needs a copy of the core in the repo-local platform - not done, not asked.
- The vendor ("HID++") interface is described but never answers. Logitech's software asks it questions.
- Outside the firmware: a double-tap of reset shows "Arduino Leonardo bootloader" (2341:0036) for ~8 s; Windows
  keeps the old Arduino devices in its history; this PC shows two C52B receivers while the board is plugged in here.
- The first build, `receiver` (with the USB serial port: class EF/02/01, two CDC interfaces in front of the HID
  ones), had no working COM port on this PC: Logitech's driver package (`oem34.inf`) claims
  `USB\VID_046D&PID_C52B&MI_00`, which on that build was the serial port's control interface (error code 10).
  **Decided (the user, 2026-12-05): the commands move to the USB-to-TTL adapter, the USB serial port goes.**

## The USB-to-TTL setup (wired 2026-12-05)
```
 adapter pin labelled RX  --  Leonardo pin 0 (RX1)        this adapter labels its pins from the OTHER device's
 adapter pin labelled TX  --  Leonardo pin 1 (TX1)        side: label to label, not crossed (TX to pin 0 = no answer)
 adapter GND              --  Leonardo GND
 adapter VCC                  NOT connected (the Leonardo is powered by its own USB plug)
```
- The adapter: an FT232R board (USB 0403:6001, serial A623Z5TN), **COM8** on this PC. Its voltage jumper sits on
  **5V** (it came on 1.8 V; the Leonardo's TX is 5 V), and the cap that bridged its TX and RX (a loop-back for
  self-tests) is off.
- **Its latency timer is 1 ms** (the driver's default is 16: answers were held back 11-12.5 ms). Registry,
  `HKLM\SYSTEM\CurrentControlSet\Enum\FTDIBUS\VID_0403+PID_6001+A623Z5TNA\0000\Device Parameters\LatencyTimer`, or
  Device Manager -> the port -> Port Settings -> Advanced. It took effect at the next open of the port. Another
  adapter or another PC starts at 16 again.
- 115,200 baud at start (`'S'` switches Serial1 to 500,000 or 1,000,000; `leonardo.py` does not use it).
- `--arduino COMn` names the ADAPTER's COM port. The adapter is a USB serial device of its own maker: on one PC it
  is visible beside the game; with two PCs it sits on the bot's PC only.
- **Flashing** a board without the USB serial port: double-tap reset, then within ~8 s the upload to the
  BOOTLOADER's port (it appeared as COM9). Run once, 2026-12-05, with a watcher that waits for the new COM port and
  then makes `build.ps1`'s upload call itself: `build.ps1 -Upload -Bootloader` compiles first, which eats into the
  8 s - compile beforehand (`build.ps1 -Board receiver_nocdc`), or add the watcher to the script.

## Timing (measured 2026-12-05 on `receiver_nocdc`, over the adapter, latency timer 1 ms)
- **The keyboard endpoint is polled every 8 ms** (the receiver's value; the user, 2026-12-05: "8ms"); the stock
  Arduino's was 1 ms. A key event reaches the PC on an 8 ms grid. PLAN-motor's key clock is 7.5 ms (the user's own
  keyboard): the two grids beat against each other. USB allows whole milliseconds only. `-DKBD_INTERVAL=` in the
  board entry.

| `p2_link.py` (F15 only), `p2_link_nocdc.json` | n | median | 90 % | max |
|---|---|---|---|---|
| Heartbeat -> answer | 2,000 | 1.83 ms | 2.23 | 2.43 |
| Key command -> the board's answer, each sent at once | 2,000 | 1.87 ms | 2.27 | 2.58 |
| Key command -> Windows sees the key | 1,000 | 5.27 ms | 8.15 | 8.97 |
| Key command -> answer, the firmware's 7.5 ms tick | 600 | 5.66 ms | 8.53 | 9.60 |

- The dead-man let go 1.001-1.008 s after the last command (5 of 5, each reported); release-all had the key up in
  7.9-8.0 ms (5 of 5); 0 of 1,000 press / release pairs lost; in tick mode every key left on the 7.5 ms grid.
- `keys_check.py`: all 62 names of `leonardo.CODES` arrive with the scan code the bot sends with SendInput, one down
  and one up, none flagged injected; the mouse moves the right way in four directions (20 counts = 43-65 px with
  Windows' pointer acceleration), left / right / middle arrive as themselves; nothing left held.
- Numbers of PLAN-second-pc P2 / P3 taken on the stock firmware do not describe this one.

## Live (2026-12-05 / 06, Perion Street Corner, the user watching: "indistinguishable from previous serves")
- `serve --arduino COM8`: `runs\v2\20261205_233507_1` (217 s, 25 kills = 7.0 a minute, 1,023 key events, no pause,
  no dead-man line). The run analyst against two SendInput hunts of the day before (other brain code, one in
  platform mode - a loose comparison): attack press -> first hit sign, the star's flight removed, median 414 ms
  (n 49) against 425 / 430; walk key -> first movement 138 ms (n 9) against 133 / 133; 0 cases of a walk key
  wanted 0.6 s with no movement. The hunt's records resolve one tick (23 ms), not the 8 ms poll.
- `--arduino-tick 7.5`: `20261206_002204_1` (42 s; 205 commands, 203 answered, 0 refused, dead-man 0; press ->
  hit 431 ms, n 6). The user: not worth a longer comparison - the bench above is the measurement.
- Not attributed (the analyst): at 30-119 px the Arduino hunt hit 8 of 43 swings where a SendInput hunt hit 41 of
  86, with more turns (7.9 a minute against 5.3) - the key path, the brain changes, or the mobs' places; a
  SendInput hunt on the same code would tell. Not run (the board's counters show no key refused or lost).

## The user's own keys through the board (`--forward-keys`, 2026-12-06)
The rule is `maplebrain/forward.py`'s docstring. What was measured for it:
- **The game does not see a key a low-level hook swallowed** (`swallow_test.py`, the user in the game: no
  reaction for 30 s). So one PC is enough; the mouse is left alone (the user: "let's leave it like that").
- **The hook cannot know a key's device.** Raw Input names it, but its message arrives after the hook was called
  (`rawsrc_probe.py`: 760 of 760), and a swallowed key makes no Raw Input message at all (`forward_bench.py`).
  So the board's keys are recognised by what the board was told to do (an echo within 0.3 s).
- **Auto-repeat comes in pairs**: Windows repeats a held key per keyboard, so the user's keyboard and the board
  both repeat; the first of a pair is swallowed, the second goes through.
- `forward_bench.py`, 60 s of typing in Notepad: 316 key events typed by the board, 316 came back, 0 refused;
  917 hook events, 458 let through, 458 Raw Input events, **all 458 from the board's device = no key of the user's
  keyboard got through**; auto-repeats 142 through / 143 swallowed; the hook's longest wait 0 ms (no bot running).
- In the game (the user, serve + play by hand + a hunt + keys pressed during the hunt): "overall play feels
  similar", the hotkeys work through the board, "there could or could not have been 1-2 dropped keys".
- No firmware change: `usageOf` takes any HID usage as usage + 136. Pause and Print Screen are not forwarded.
- With forwarding the recorder's key log (`runtime/keylog.py`) puts the forwarder's hook in front of its own, so
  keys.jsonl holds the board's keys - what the game gets.

## The stuck key (found and fixed 2026-12-06)
Seen by the user: after F8 the character walked right for a few seconds and the user's own keys did not turn it.
- **The cause.** Windows auto-repeats a key the board holds. When the bot (or the user) lets go, the board's
  key-up needs ~5 ms to arrive (the 8 ms poll), and Windows can make one more repeat key-down in that time. The
  hook saw that key-down after the key had left the bot's keys: by the old rule it was "a press of the user's",
  so it was swallowed and typed again by the board - which then held the key for the user, who never pressed it.
  Nothing released it until the user pressed and released that same key (or serve quit): the bot's `release_all`
  leaves the user's keys down. So the key was down ON THE BOARD, not only in Windows' view.
- **The evidence.** Hunt `runs261206_011150_1` (the run analyst): the bot's last "right" was held 0.805 s
  (past the repeat delay) and released at 51.652 s on the tick a swing started; a second swing started at 52.467 s,
  F8 came at 52.51 s; at the last tick the bot wanted no key. The game does not walk during a swing, so the
  re-pressed "right" showed only when the swings ended - after the stop. The session's counters fit (0 echoes
  lost, 0 refused, dead-man 0: no key was lost, one was added). Not on record: how it ended (the user pressing
  "right" would end it; nothing else in the code does).
- **The fix** (`forward.py`'s rule): a key-down of a key whose key-up the board was just told to make, and that
  has not come back yet, is the board's last repeat: let through. And who holds a key now changes under one lock
  with the forwarder's decision (`Leonardo.keys`). Tests: `tests/test_forward.py`, the three "repeat" / "F8"
  tests (they fail on the old rule). Serve's line at Ctrl+C now counts "N repeats after a release".
- **On the board, no game:** `tools/hw/late_repeat.py COM8` (Notepad in front, hands off): "taken for the user's"
  must be 0, "repeats after a release" says how often the case occurs.

## A silent board, and echoes the board never made (fixed 2026-12-06, REPORT-arduino-review.md 1 and 2)
- **A silent board left the keyboard dead.** The writes go to the USB-to-TTL adapter and succeed whether or not the
  board is there, so a board unplugged, reset or wired wrong (or `--arduino` naming another port) swallowed every
  key the user pressed, Ctrl+C too. Now the start waits for the answers to `R` and `T` (`start_s` 1 s) and refuses
  to start without them; after that, no answer at all for `answer_s` (0.3 s; an answer takes ~2 ms, ~10 on the
  7.5 ms tick) after a command = the link is lost: the forwarder lets every key through, the hunt pauses, and the
  line says "restart". The heartbeat (every 0.25 s while quiet) makes sure a quiet board is asked.
- **An echo the board never made swallowed the user's key, then stuck it.** The forwarder recognised the board's
  keys by a queue per key that kept an event the board never made, and checked only its head. Now a key command
  the firmware refuses (a seventh key, its queue full) is taken back from the owner's set and from the queue; the
  dead-man's answer forgets every echo and what the user held (their next repeat is a new press); and an echo is
  the first of its direction in the queue, the older ones dropped. Serve's line at Ctrl+C counts "refused by the
  board, echoes skipped, dead-man".
- Tests: `tests/test_leonardo.py` (the start, the silence, a refusal, the reader thread) and `tests/test_forward.py`
  (the review's cases 1, 2a, 2b; each fails on the old code).
- **Not checked on the board:** the start against the real board (and a wrong port), and pulling the Leonardo's USB
  plug during serve with `--forward-keys`: the keyboard must come back within ~0.3 s.

## Not checked yet
- **The stuck key's fix live**: `late_repeat.py` on the board, and a hunt with F8 as before (the user).
- **The possible 1-2 dropped keys with `--forward-keys` in the game.** Not reproduced, no data: the forwarder's
  counters of that session were not kept (the line serve prints at Ctrl+C: "forwarded keys: ..., hook lag max N
  ms"). The hook shares Python's lock with the perceiver, so a key can wait for a tick's work: read the lag and
  the "did not come back" count after a hunt; `forward_bench.py` beside a running hunt would measure it.
- A recording (F5 / F6, `record`) made with `--forward-keys`: the key log's order of hooks was not run live.
- A key the user presses while the bot holds the same key, or in the ~5 ms after a release of it, goes to the
  game from the user's keyboard (the rule's limit); the board holds six keys at once (the receiver's boot-keyboard report).
- The mouse through the board in the game (the bot sends no mouse yet).
- With two PCs (PLAN-second-pc): the forwarder needs no swallowing there - not built.
