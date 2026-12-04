# PLAN-second-pc - PROPOSED 2026-11-29 (rewritten the same day as a prototype plan)

**The user's decision (2026-11-29):** PLAN-motor is held. A second-PC prototype with the challenge server comes
first - live tests of the picture's quality, the frame delay, the key delay and the key grid, and more - and
PLAN-motor is re-evaluated against what is found. This plan takes precedence.

The private-server security challenge ("my friend's server": pass its server-side humanness checks and its Lie
Detectors) is played on a second PC that carries **no software of ours** (the user: "only human emulation"). This
PC sees it through an HDMI capture card and drives it through an Arduino Leonardo that the second PC sees as a
USB keyboard and mouse. **The whole of maplebrain is to run through this path** (the user), not only the Lie
Detector solver - so the card's picture must carry today's perception, or the plan stops there with numbers.

**This plan measures; it builds nothing in `maplebrain/`.** Its tools live in `tools/hw/`, its firmware in
`firmware/leonardo_hid/`, its outputs in `F:\dev\maple-corpus\work\second-pc\`. It ends with a report and a list
of changes for PLAN-motor. The real capture source and the real sender are built after that re-evaluation.

## The setup
```
 THIS PC (maplebrain)                                   SECOND PC (challenge client [+ server])
   capture card (USB)  <-------- HDMI ----------------  graphics output, 1920x1080 @ 60, RGB full range
   USB-to-TTL adapter  -- TX/RX/GND --> Leonardo pins 0/1 (Serial1);  Leonardo USB --> a USB port (HID)
```
- **Hardware (the user's):** an HDMI capture card (AliExpress), an Arduino Leonardo, a USB-to-TTL adapter, cables.
- **The second PC, set by hand once:** the game windowed at 1366x768 on a 1920x1080 desktop at 100 % scale, always
  in front; "Enhance pointer precision" off; the keyboard's repeat delay and rate as on this PC; the game's
  graphics settings as `.claude/rules/perception.md`. No network beyond what the challenge server needs.
- **Wiring:** adapter TX -> Leonardo pin 0 (RX1), adapter RX <- pin 1 (TX1), GND - GND. **VCC not connected** (the
  Leonardo is powered by the second PC). The Leonardo's TX is 5 V: the adapter's level is checked first (P2).

## What the card probably is (P1 confirms)
Cheap HDMI sticks are nearly all one of two chips. MS2109 (USB 2, `534d:2109`): 1080p only as MJPEG, in practice
30 frames a second - lossy. MS2130 (USB 3, `345f:2130`): 1080p60 uncompressed YUY2 - brightness at full
resolution, colour at half horizontal resolution. Neither is RGB 4:4:4, which the scene model's pixel difference
was built on. The ways out, should P1 say so: a 4:4:4 card, or the scene model put through the card's own colour
transform before the comparison (a perception plan of its own).

## The tests
Each is run by an executor (Opus, medium) with the user at the two PCs; numbers under "Findings" in this file.

| # | Test | What is reported | Tells the motor / perception plans |
|---|---|---|---|
| P1 | **The picture, still.** The chip (USB id), its formats. The user opens test PNGs full screen on the second PC by hand (colour bars, 1 px lines and text, a saved native game frame); 600 raw frames grabbed (`cv2.VideoCapture`, no conversion) | Per format: frames a second really delivered; per channel the error against the PNG (mean / p99 / max) on flat areas and on edges; frames repeated, torn or dropped; the desktop's pixels 1:1 or scaled | Whether today's perception can run at all (**stop rule 1**) |
| P2 | **The link.** The adapter's chip and voltage checked, then wired. A prototype firmware: key down / up, mouse move / button, release-all, heartbeat, a 1 s dead-man; every command answered with the Leonardo's own clock (`micros`). Two modes to compare: send at once, and send on the firmware's own 7.5 ms tick | Command -> answer: p50 / p99 / max at 115,200 and 500,000 baud; 10,000 press pairs typed into Notepad: lost or reordered; the drift between the two clocks; the dead-man's time with the cable pulled | Where the report grid must live (this PC or the firmware); how early a command must leave |
| P3 | **The key grid as a PC sees it** (a bench PC with our recorder's key hook - question 2): the Leonardo types 5 minutes of a recorded key stream, both modes of P2 | `keys_anatomy.py`'s grid (period, R) and holds, against the same stream as the user typed it; the events are not marked injected | Whether E2's software grid, its repeat and its jitter model are needed on this path |
| P4 | **The delay, key to picture.** Notepad: answer -> the first frame showing the character, 200 times. Then in the game on the challenge server: jump press -> the take-off frame, 100 times (on this PC that gap is p50 0.049 s, PLAN-motor measurement 2: the difference is the path's delay) | p50 / p90 / max and the spread; frame arrival gaps (p50 / p99 / max) over 10 minutes | The number to subtract from every frame's time (the Motor's expectations, the tracker's event windows, the reaction delays); **stop rule 2** |
| P5 | **The game's picture, moving.** 5 minutes of the user's own play on the challenge server (a map the bank holds), grabbed through the card into its own folder; today's perception replayed on it offline | The scene camera's lock; the share of unexplained pixels; mobs and our place against by-eye labels of 30 frames - each beside the same map's local capture | What perception loses on this path, in its own measures |
| P6 | **The mouse.** Moves of 1..127 counts, 50 targets, clicks, on the desktop and in the game window (the game draws its own cursor) | Counts to pixels; the cursor found in the captured picture or not, and how late; the report rate the firmware can hold (125 - 1000 a second) | What a pointer channel can assume (PLAN-motor has no mouse today) |
| P7 | **The held key and the hand's cases:** a key held 3 s (the second PC's own repeat), 4 keys down at once, both walk keys down, a chord 37 ms apart | What the game does, by the picture and by the user's eye, against the same on this PC | The repeat and the chord on a real keyboard device |

Order: P1 and P2 first (no game needed, beside each other), then P4, P5, P6, P7; P3 when a bench PC is agreed.

## Stop rules
1. P1 finds the picture lossy beyond what P5 could survive (MJPEG only, under 50 frames a second, or scaled):
   stop with the numbers - the user chooses another card or a perception plan; nothing else here is worth running.
2. The delay key -> picture over 150 ms at p90, or its spread over 30 ms: stop with the numbers.
3. A key or button ever left held on the second PC after this PC stops sending: stop - the dead-man is broken.
4. A test would need anything installed or run on the second PC: stop and ask.
5. One live test at a time; nothing is sent to the second PC while the user's hands are on it.
6. No workaround for a missed number: it is a finding, written down as it is.

## How it ends: the re-evaluation
`REPORT-second-pc.md`: the findings table, and for PLAN-motor one line per assumption it makes about a local game -
the grid made in software (E2), the clock re-sending a held key, the focus guard before each send, the dead-man in
the clock alone, "sent" = the SendInput time, frame times = now, no mouse (E6) - each marked holds / changes / open,
with the measured number. Then the user decides how PLAN-motor is amended and what is built first.

## What this plan does NOT do
- No capture source or sender in `maplebrain/`; no Lie Detector solver; no mouse style (PLAN-mouse-logger.md feeds it).
- Nothing changes for play on this PC. No use against Classic World: the card and the Leonardo serve the second PC.

## Open questions for the user
1. **Is the server on the second PC too**, or only the client? Is the challenge client installed and playable
   there today (P4's second half, P5 and P7 need it; P1, P2, P6 do not)?
2. **The bench PC for P3:** this PC with the game closed, a third machine, or P3 left out? (The second PC cannot
   log its own keys: no software of ours there.)
3. **The adapter's chip** (FTDI, CH340, CP2102 - Device Manager shows it) and whether it has a 3.3 V / 5 V jumper.
4. **PLAN-motor's M2** (the style file and the likeness score, offline, from your recordings) does not depend on
   any of this: held too, or may it run meanwhile?

## Session prompts
**P2 + P3, the link and the key grid (Opus, medium; no capture card needed; written 2026-12-04 - the user has the
Leonardo, the USB-to-TTL adapter and the cables; the card on hand is the MS2109, the MS2130 is on order):**
```text
Second PC, tests P2 and P3 (the link, then the key grid). Read PLAN-second-pc.md - the setup, the wiring, rows P2
and P3, the stop rules - and PLAN-motor.md's measurements 1, 3, 4 and E2 (`git show origin/utility-plan:PLAN-motor.md`),
tools/brain/keys_anatomy.py and proto_motor_clock.py, maplebrain/runtime/keylog.py. Work in a worktree on a branch
`second-pc` off dev. Build nothing in maplebrain/: tools in tools/hw/, the firmware in firmware/leonardo_hid/,
outputs in F:\dev\maple-corpus\work\second-pc\.

Ask the user first: (1) the bench - recommended: the Leonardo's USB plugged into THIS PC with the game closed, so
our own key hook logs what a PC sees (P3) and Notepad's text can be read back (P2); or a third machine; (2) how the
firmware is flashed (Arduino IDE or arduino-cli on this PC: ask before installing anything).

Order: 1. The adapter: its chip and COM port (Get-PnpDevice), its TX level measured or read from its jumper BEFORE
it is wired to the Leonardo (the Leonardo's TX is 5 V; VCC is never connected). 2. The firmware: key down / up,
mouse move / button, release-all, heartbeat, a 1 s dead-man, every command answered with micros(); two modes - send
at once, and send on the firmware's own 7.5 ms tick. Its first test is the dead-man and release-all, before any
long run. 3. P2's numbers: command -> answer p50 / p99 / max at 115,200 and 500,000 baud; 10,000 press pairs into
Notepad, lost or reordered; the drift between the two clocks over 10 minutes; the dead-man's time with the serial
cable pulled (the user pulls it). 4. P3's numbers: 5 minutes of a recorded key stream (the keys of
20261126_202434_4#0) typed in both modes, logged by our key hook, read by keys_anatomy.py: the grid's period and
R, the holds against the same stream as the user typed it, and whether the events are marked injected.

Safety: the Leonardo types into whatever window is in front. Each run starts only on the user's word, with Notepad
(or the hook's own sink window) focused, never the terminal; a run is at most 5 minutes and ends with release-all.
Stop rules 3, 4, 5, 6 apply. Numbers into PLAN-second-pc.md under "Findings", P2 and P3, and for PLAN-motor one line
each: where the report grid must live (this PC or the firmware), how early a command must leave, whether E2's
software grid, repeat and jitter model are needed on this path. End with the `handoff` skill.
```

## Findings
(none yet)

## Status
PROPOSED. Nothing built. Next on the user's OK: P1 and P2.
