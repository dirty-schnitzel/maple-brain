# PLAN-motor: the execution layer - humanized input

**Status: APPROVED 2026-11-29 (the user: questions 1-3 "yes yes yes"; `motor-build` starts from the current
`tracker-build`, rebased onto a33531f). Proposed 2026-11-28** by the utility-brain plan session (branch `utility-plan`, worktree
`.claude/worktrees/utility-plan`, off `tracker-build` at 79e1d02). Nothing is built in `maplebrain/`. It is one of two
plans written together: this one is the body (how keys are pressed), `PLAN-utility.md` is the brain (which keys, when).
The measurements and prototypes are in `tools/brain/` (`keys_anatomy.py`, `keydriver_timing.py`,
`proto_motor_clock.py`, `jumpshot.py`); their outputs are in `F:\dev\maple-corpus\work\utility-plan\`.

**AMENDED 2026-12-06 (the user): the keys leave through the Arduino Leonardo, in two phases - "The key path" below.**
What it changes: "In short", measurement 5 (new), E1, E2, E5's device statistics, E6, the steps (M1-M3 = phase 1,
M4-M5 = phase 2, new), stop rules 2 and 6-9, questions 4-5, the session prompts. The two phases are the user's
decision. What this file derives from them - the clock as a thread, the gates' numbers of M1 and M3-M5 - is
**PROPOSED until the user's OK**. The gestures, the tempo, the anchors, the hand rules and the likeness score (E3, E4,
E5) stand as approved. Nothing of the Motor is built; the board's side exists (branch `serve-arduino`, `docs/arduino.md`),
so `motor-build` no longer starts from `tracker-build` alone: "Steps" says from what.

## The user's goal (2026-11-28, their words)
"Design a two tier (hierarchical) Utility AI as the project's brain ... **design the execution part too, humanized
input**." "The behavior should be maximizing exp/hour while remaining humanlike." The project's first goal (CLAUDE.md):
"the most realistic software in the world that automatically plays in a 2D combat game setting". Standing rules kept
(`.claude/rules/brain.md`): no fixed timings; only input a real hand could make ("change WHAT keys are pressed rather
than how the driver emits them"); one press = one swing; our facing is a belief.

## The key path: two phases (the user, 2026-12-06)
"First goal is to use arduino keys just like in serve today." "P2 is using a second PC with the same arduino setup but
keys are sent there, P2 would require a perception overhaul for capture card perception (WIP)."
```
 phase 1 (M1-M3)  brain -> Motor -> key clock -> keyboard._send -> leonardo.Leonardo(COM8) -> USB-to-TTL adapter
                  -> the Leonardo -> USB HID -> THIS PC: the game here, grabbed by dxcam (today's perception)
 phase 2 (M4-M5)  the same up to the Leonardo; its USB plug sits in THE SECOND PC: the game there, seen by this PC
                  only through the HDMI capture card (PLAN-card-perception.md, branch `card-plan`)
```
- **Phase 1, the first goal:** one PC. The Motor's keys leave exactly as `serve --arduino COM8` sends them today
  (`docs/arduino.md`): through `keyboard._send` to the board, which this PC sees as a USB keyboard. `--forward-keys`
  (the user's own keys through the same board) keeps working beside it. Without `--arduino` the same code sends with
  SendInput (tests, a PC without the board): no gate is measured there.
- **Phase 2** (the user's "P2"; not PLAN-second-pc's test P2, which is the link): the same board, adapter and
  commands - only the board's USB plug moves to the second PC, which carries no software of ours (PLAN-second-pc.md).
  This PC then sees the game only through the capture card, so phase 2 **waits for the card perception**
  (PLAN-card-perception.md: PROPOSED 2026-11-30, nothing built in `maplebrain/` - work in progress) and for the delay
  from a key to its picture (PLAN-second-pc P4, not measured).
- PLAN-second-pc.md held this plan (2026-11-29) for a re-evaluation against its findings. For the key path that
  re-evaluation is the table below, from the link's numbers on the board as it is flashed today (measurement 5).
  Its picture tests (P1, P4-P7) feed phase 2.

| What was approved on 2026-11-29 | Phase 1: the board in this PC (measurement 5) | Phase 2: the board in the second PC |
|---|---|---|
| The report grid is made in software: the clock sends on a 7.5 ms grid, within 0.1 ms (answer 1) | The board makes it. Its keyboard endpoint is polled every 8 ms (the value of the Logitech receiver it enumerates as), so this PC sees every key of the board on that grid whatever the bot's timing. A software grid in front of it would beat against it: **none is made**; the firmware's own 7.5 ms tick (`--arduino-tick`) stays off | the same board, the same grid; nothing can be read back there |
| The clock is its own process (answer 2): for the grid's 0.1 ms, and for a dead-man that outlives the bot | Both reasons moved to the board. What is left for the clock is to write each command at its due time, and an error there shows only as a key landing one poll (8 ms) later. **Proposed: a thread of the bot's process, gated on the board in M1; the process is the fallback** (question 4) | the same |
| The clock re-sends a held key (a keyboard's repeat) | Windows repeats the board's held key itself, as any keyboard's; `Leonardo.send` drops a key-down for a key already down. **No repeat is sent** | the second PC's own repeat (its delay and rate set by hand as this PC's: PLAN-second-pc, "The setup") |
| The dead-man lives in the clock: no heartbeat for 1.0 s, or its pipe closed | The board's: every key up 1.001-1.008 s after the last command. It covers the bot dead, the cable out, and - with the heartbeat tied to the Motor's tick (E2) - the hunt loop hung | the same; it is the only one that can act there |
| The focus guard before each send | stays (`Keyboard.focused`: the game in front on this PC; a lost link counts as "not focused") | no window of this PC to ask: the guard becomes "the card's picture shows the game in its place" (M4) |
| "Sent" = the SendInput time | the command's write time + the link's delay: 5.3 ms at the median, 9.0 at most (the poll's phase is not known per key) | the same; only the picture confirms that a key arrived |
| Windows marks our keys injected (E6: not a goal) | not marked: all 62 key names arrive as a keyboard's keys, none flagged injected | the same |
| A frame's time = its grab | holds | its arrival minus the path's delay (`FrameFacts.t` of PLAN-card-perception; PLAN-second-pc P4) |
| The bot's keys are compared with the user's own keyboard's (the bank, a 7.5 ms grid) | the hand's statistics as approved; the keyboard's own statistics only between streams of one device - the user's keys forwarded through the board (E5, question 5) | the user's keys on the second PC exist on record only when forwarded from this PC (M4) |

## In short
- **What your hands do, measured** (21.5 minutes of assassin keys, 41 minutes of spearman keys): every key event sits
  on a **7.5 ms clock** (your keyboard's own report rate); a jump-shot is a **chord** - the attack key goes down 37 ms
  after the jump key, the two holds move together (correlation 0.63) and either may come up first (349 / 356); one
  press's length predicts the next of the same key (correlation 0.25-0.45: a tempo); a change of direction has both
  walk keys down for a moment in a third of the cases; loot is tapped in bursts at one press per 172 ms.
- **What today's input layer does, measured** (`runtime/keys.py`, no game needed): it sends each key-down a median
  8.3 ms late (up to 16) and its holds are off by a median 7.6 ms, because its thread waits on Windows' 15.6 ms timer:
  **the holds it sends sit on a 15.6 ms grid** where yours sit on a 7.5 ms one. Its timings come from one skewed
  random factor per press, so the chord's two holds are unrelated and there is no tempo.
- **The design, three parts.** (1) **The key path** (amended 2026-12-06): a small **key clock** writes every key event
  to the Arduino board at its due time; the board is the keyboard - its USB poll is the report grid (8 ms), Windows
  repeats its held keys, and it releases every key by itself 1 s after the bot stops talking to it (the dead-man
  release), also when the bot dies. As approved on 2026-11-29 the clock was a process of its own making a 7.5 ms grid
  in software within 0.1 ms (as a thread the same code slipped 1.4 ms at the median and 9.4 ms at worst under load):
  with the board making the grid that is the fallback, not the first build (question 4). (2) A **gesture library**
  cut from your own recordings: a jump-shot, a turn, a loot burst are drawn as whole patterns (smoothed, never replayed twice the same, carried by a tempo), so what one hand
  does across keys is kept. (3) The **Motor**: the brain's one door to the keys - it places gestures on predicted
  moments (the next jump-shot is timed from the landing we expect, as you do: inside a run your next jump press
  comes about 0.08 s after landing), adds reaction delays, and refuses key combinations your hands never make.
- **How it is graded: a likeness score.** The same statistics tool reads your keys and the bot's; a small classifier
  is trained to tell 5-second windows of one from the other. The gate is that it cannot do so better than it tells
  two of your own captures apart. Then a short live check that the game takes the gestures as it takes yours.
- **Steps.** Phase 1, through the Arduino on this PC: M1 the Motor's shell and its key clock under today's brain; M2
  the style file, the gesture library and the likeness score (offline); M3 a short live check of the gestures. Phase
  2, the second PC, when the card perception exists: M4 the Motor with no game window on this PC; M5 the gestures there.

## Words
- **Key event:** one key going down or up. **Press:** a down and its up. **Hold:** the time between them.
- **Chord:** two keys pressed as one movement of the hand (jump + attack).
- **Gesture:** a short pattern of key events with their relative times: a jump-shot (with or without a walk key), a
  jump, a ground shot, a turn, a loot burst, a potion tap, a buff cast (the key tapped until it takes).
- **Intent:** what the brain asks for, with no timings: "jump-shot to the right, moving".
- **Anchor:** the moment a gesture is placed against: now, or an expected event (the landing, the swing's end).
- **Report grid:** a keyboard reports its keys on its own clock; the PC sees events only on that clock's ticks
  (yours: every 7.5 ms; the board's: every 8 ms, its USB poll).
- **The board, the link:** the Arduino Leonardo that a PC sees as a USB keyboard, and the serial line this PC
  commands it over (`maplebrain/leonardo.py`, a USB-to-TTL adapter, `--arduino COM8`; `docs/arduino.md`).
- **Phase 1 / phase 2:** the board's USB plug in this PC / in the second PC ("The key path").
- **Tempo:** a slow state that makes neighbouring presses alike (a fast stretch, a slow stretch).
- **Overlay:** a gesture played beside another without disturbing it (a potion tap during a flight).
- **Dead-man release:** no message from the bot for about a second -> every key up.
- **Style file:** one file per player and class holding their distributions and gesture instances
  (`styles/<name>.json`), built from the bank; the class profile (`profiles/<character>.toml`) says which key does what.
- **Likeness score:** how well a classifier separates the bot's key stream from the user's (AUC: 0.5 = cannot, 1.0 =
  always), beside the per-statistic distances.

---

## What was measured (2026-11-28)

### 1. Your key stream (`keys_anatomy.py`; assassin: `20261126_200826_2#0`, `20261126_202434_4#0`, `20261127_235920_1#2`; spearman: `20261121_000219_2#0`, `20261120_235747_1#0`, `20261128_194822_4#0`)
| What | Assassin (21.5 min, 7,851 events) | Spearman (41.0 min, 10,460 events) |
|---|---|---|
| the clock the events sit on (the period whose phases cluster most; R = 1 is perfect) | **7.5 ms, R 0.98** on the gaps (0.94-0.98 on the times of each capture) | 7.5 ms, R 0.97 on the gaps; over 30 minutes the phase drifts against the PC's clock (R 0.37 on the times) |
| holds, median (p10-p90) s | jump 0.18 (0.13-0.23), attack 0.14 (0.09-0.17), loot 0.09 (0.06-0.11), HP potion 0.11, MP 0.12, buffs 0.09 | attack q 0.10 (0.07-0.15), loot 0.08, jump 0.17, potions 0.11-0.14 |
| one hold against the next of the same key (correlation of the logs) | jump 0.41, loot 0.34, attack 0.31, potions 0.29-0.34; walk keys 0.01-0.12 | attack 0.33, loot 0.25, jump 0.31, potions 0.38-0.45; walk keys 0.05 |
| a log-normal's fit to a hold (KS distance; 0 = exact) | 0.19-0.24 for jump / loot / attack: not log-normal | 0.13-0.20 |
| the chord: attack-down minus jump-down | p10 0.007, **p50 0.037**, p90 0.090 s (n 705 of 803 attack presses; the attack first on 13) | (65 of 1,558: the spearman rarely shoots in a jump) |
| which of the chord's keys comes up first; its two holds | attack 349, jump 356; correlation 0.63 | - |
| what is held at a jump press | left or right 71 %, nothing 18 %, with up or down 6 % | - |
| a change of direction: new key down minus old key up | p10 -0.037, p50 +0.060, p90 +0.338 s; both down on 156 of 472 | both down on 183 of 506 |
| walk presses under 0.2 s (a turn or a nudge) | 283 of 937 | 291 of 1,334 |
| loot: presses in a burst; the gap inside a burst | median 7 (up to 50); p10 0.150, **p50 0.172**, p90 0.195 s | the same 0.172 s |
| attack presses inside a swing (a gap under 0.45 s) | 89 of 803 | 868 of 1,558 (the held-key habit) |
| key events a second | 6.1 (23 % of seconds hold 9 or more) | 4.3 |
| which keys go down while another is down | attack while jump is down 86 %; jump while a walk key 80 %; loot while a walk key 55 %, never with jump or attack; a buff key never with jump or attack; a potion key: nothing else down 36 %, a walk key 42 %, inside a chord 5 % | - |
| a potion press, seconds after the last jump press | p10 0.10, p50 0.57, p90 0.95: late in the flight or at the landing | - |

### 2. The jump (capture `20261126_200826_2#0`, with the tracker's state; `jumpshot.py`)
394 jump presses: 360 took off (19 pressed with nothing happening, 12 from a rope). On the same platform: air time
0.58 s, apex 79 px, 85 px forward at 153 px/s when a walk key is held (202 of 286), straight up otherwise (84). From
the press to the take-off: p50 0.049 s. From the landing to the next jump press: p10 -0.03, p30 0.06, p50 0.12, p70
0.38, p90 1.05 s (148 of 337 within 0.1 s). A cast's MP step shows 0.14 s after the attack press (p10 0.05, p90
0.24). Cast -> cast: 134 of 286 gaps lie in 0.55-0.80 s, their median **0.705 s** - the steady rhythm of a run of
jump-shots = 0.049 + 0.58 + about 0.08 s from the landing to the next press.

### 3. Today's KeyDriver (`keydriver_timing.py`: its real thread and clock, humanizing off, a send that only notes the time)
| Run | Key-down sent late by (ms) p50 / max | The hold's length off by (ms) p50 / max | The grid of the holds as sent |
|---|---|---|---|
| idle | 8.3 / 16.2 | 7.6 / 16.7 | **15.55 ms, R 0.95** |
| the main thread busy (10 ms of Python in every 16) | 9.2 / 22.3 | 9.6 / 23.9 | 16.6 ms, R 0.47 |
| the same, with a 1 ms Windows timer | 4.0 / 7.8 | 2.2 / 7.9 | none (R 0.30) |
Its thread waits with `Event.wait`, which wakes on Windows' 15.6 ms timer. `serve --arduino` runs this same thread in
front of the board today: its lateness is still there, then rounded up to the board's 8 ms poll. How that looks to
this PC is not measured - it is M1's "before" number.

### 4. A key clock that keeps time (`proto_motor_clock.py`: 300 events on a 7.5 ms grid, sleep then spin)
| Where it runs | Sent late after its tick (ms) p50 / p99 / max | The grid of the sent times |
|---|---|---|
| a thread of the bot's process, idle | 0.001 / 0.036 / 0.074 | 7.5 ms, R 1.00 |
| a thread, the main thread busy | 1.4 / 9.4 / 9.5 | lost (R 0.49) |
| **its own process, idle or busy** | **0.001 / 0.02-0.04 / 0.09** | **7.5 ms, R 1.00** |
`time.perf_counter()` is the same clock in both processes (checked: a child's reading lies between two of the parent's).

### 5. The Arduino link (added 2026-12-06; measured 2026-12-05 / 06 by the `serve-arduino` sessions - `docs/arduino.md`, tools in `tools/hw/`)
The board enumerates as the user's Logitech receiver; its commands come over the adapter (COM8, latency timer 1 ms).
| What | n | Measured |
|---|---|---|
| a key command -> the board's answer, each sent at once | 2,000 | median 1.87 ms, 90 % 2.27, max 2.58 |
| a key command -> Windows sees the key | 1,000 | **median 5.27 ms**, 90 % 8.15, **max 8.97** |
| the keyboard endpoint's poll (the report grid this PC sees) | - | **every 8 ms** (the receiver's descriptor; a stock Arduino: 1 ms) |
| the dead-man: the last command -> every key up | 5 | 1.001-1.008 s, each reported |
| release-all -> the key up | 5 | 7.9-8.0 ms |
| press / release pairs lost | 1,000 | 0 |
| key names arriving with the scan code SendInput sends, one down and one up, none flagged injected | 62 | 62 |
| the user's keys forwarded, 60 s of typing: typed by the board / came back / refused | 316 | 316 / 316 / 0; no key of the user's own keyboard got through (458 of 458 events let through were the board's) |
| live, `serve --arduino COM8`, today's KeyDriver and brain v2, 217 s: attack press -> the first hit sign | 49 | median 414 ms (two SendInput hunts: 425 / 430); the user: "indistinguishable from previous serves" |

Not measured: the grid and the holds as this PC's key hook sees them for a scripted key stream on today's firmware
(PLAN-second-pc P3 was taken on the stock firmware), with or without the perception running; a recording made with
`--forward-keys`; anything on the second PC.

---

## The design

### E1. Where it sits
```
the brain's action (PLAN-utility tier 2) or an old skill (brain/moves.py, travel.py)
   -> Motor (maplebrain/motor/motor.py):  play(intent, anchor) | hold(keys) | tap(key, secs, after)
        reaction delay or anchor -> the gesture player (gestures.py + library.py): key events with due times
   -> THE KEY CLOCK (motor/clock.py, a thread): each event written at its due time; the focus guard; the heartbeat
   -> keyboard._send -> leonardo.Leonardo (`--arduino PORT`): a 6-byte command on the serial line, as serve today
   -> THE BOARD: the key's USB report on its 8 ms poll; Windows' repeat of a held key; the dead-man release
   -> the game: on this PC (phase 1), on the second PC (phase 2)
   <- what was written and when, + the link's delay -> keys.jsonl of the run (the recorder's format, "inj": true),
      -> the tracker (our keys: the rope rule, "we took it", the measurers), -> the Motor's expectations (in the air
      until, swing until, facing)
```
(Amended 2026-12-06. As approved the clock was its own process behind a local pipe and its last hop was SendInput.)
The Motor has the KeyDriver's verbs (`hold`, `tap`, `busy`, `cancel_taps`, `held`, `release_all`, `lost_focus`, `want`,
`sent`), so brain v2, `goto` and `moves.py` run on it unchanged. `runtime/keys.py` stays until PLAN-utility's switch.

### E2. The key clock and the board (amended 2026-12-06)
- **The clock** is a thread of the bot's process, started by the Motor (`motor/clock.py`). It holds the events to
  come (id, key, down or up, due time), sleeps until ~1.5 ms before the next one and spins to it
  (`proto_motor_clock.py`'s loop), then sends it through `keyboard.Keyboard` -> `keyboard._send` -> the `Leonardo`:
  the path of `serve --arduino` today, so `--forward-keys`, the board's counters in a hunt's log and the pause on a
  lost link work unchanged. Events due together go out in their order. Cancel (ids) and release-all act at once.
- **No grid of its own.** The board's 8 ms poll is the report grid. The style file's period (7.5 ms, the user's own
  keyboard) is applied only where no board is in the path: the fake clock of the offline tests (E5) and the SendInput
  fallback - there as approved: an event goes out on the first tick at or after its due time, the grid's phase drawn at
  start and drifting slowly, a small jitter per send, both rates measured from the recordings in step M2.
- **No repeat of its own** behind a board: Windows repeats the board's held key. (The SendInput fallback repeats as
  the KeyDriver does today, with the delay and rate read from Windows' own keyboard settings, `SystemParametersInfoW`.)
- **The focus guard** (phase 1): before each send the game must be the foreground window, else every key up and
  "focus lost"; a lost link counts the same (`Keyboard.focused`, as today). Phase 2 has no such window: M4.
- **The dead-man release: two links of one chain.** While a hunt runs, the board's heartbeat is sent from
  `motor.tick` (once a tick), not by the link's own free-running thread: a hunt loop that hangs stops feeding it, and
  the board lets go 1 s later - as it does when the bot's process dies or the cable is out. `motor.tick` itself
  releases everything first when its last call was over `deadman_s` (1.0 s) ago. Outside a hunt (serve idle, the
  user's forwarded keys) the link's own heartbeat runs as today. Today a hung loop keeps our keys held (REWORKS.md,
  "Execution": the idea taken from another bot) - behind the board too, because its heartbeat thread keeps beating.
- **"Sent"** = the command's write time + `Motor.link_ms` (config: 5.3 ms, measurement 5's median; the poll's phase
  is not known per key, so a key's time is known to about +-4 ms; re-measured when the board, the adapter or its
  latency timer changes). The Motor's expectations, the tracker and the measurers get this time.
- **Its log:** every write as a `keys.jsonl` line (`t` = "sent" on the run's clock, `key`, `down`, `"inj": true` =
  the bot's own key - Windows itself does not flag the board's keys - and `late` when the write was 0.5 ms or more
  after its due time), so `keys_anatomy.py` reads the bot's stream as it reads yours. Commands the board refused or
  did not answer and a dead-man are in the hunt's log line, as today.
- **The fallback, built only on stop rule 2:** the clock as approved on 2026-11-29 - its own process
  (`python -m maplebrain.motor.clock`, started with `subprocess`, a `multiprocessing.connection` pipe; events, cancel,
  release-all and a heartbeat in, the sent times out; no torch, no perception: it shares no GIL with the frame's
  work), which then owns the serial port, the `Leonardo` and, with `--forward-keys`, the forwarder's hook.

### E3. The style file and the gesture library
`tools/brain/style_fit.py CAP [CAP ...] --profile Beeperz --out styles/<name>.json` reads the bank's keys (and the
kept replay where one exists) and writes:
- **device:** the grid's period, jitter and drift; the share of events that share a tick. It describes the keyboard
  the capture was typed on (the user's own: 7.5 ms). Behind a board the Motor does not apply it (E2).
- **gestures:** per kind, every recorded instance as its context and its times relative to the anchor key's down:
  | Kind | An instance holds | Context it is drawn by | Recorded today |
  |---|---|---|---|
  | jump-shot | attack-down offset, both holds, the walk key's own up or down inside it | walk key held or not; first of a run or continuing | 705 |
  | jump (no shot) | the hold; up-down offset and hold when it grabs a rope | travelling, grabbing a rope, dropping down | 253 |
  | ground shot | the hold | a walk key held or not | 98 |
  | held attack | the hold's length against the casts it gave (the key kept down: the game casts again with no new press) | the target needs 2 casts or more | 22 of 0.5 s or more on `20261127_235920_1#2` (median 1.1 s), 3 on `20261126_200826_2#0` |
  | turn | new-down minus old-up (negative: both down); a tap's hold | in a chord or between gestures | 472 changes, 283 taps |
  | loot burst | the number of presses, each hold and gap | walking or standing | 78 bursts, 838 presses |
  | potion tap | the hold; its place after the last jump press | in a flight, walking, standing | 171 |
  | buff cast | holds and gaps of the taps until the cast's HUD step | - | 12 casts, 45 taps |
- **tempo:** per key family, the correlation of one press with the next (measurement 1).
- **anticipation:** the gap from an expected event to the next gesture (landing -> the next jump press; the swing's
  end -> the next attack press), by "continuing a run" or not.
- **reaction:** stimulus -> first key delays. Measured so far: a mob in the hit box in front with no swing running ->
  the cast: p50 0.11, p70 0.22, p90 0.70 s. The others (a drop landing near, HP falling under the line, a platform
  cleared) are fitted in PLAN-utility's step 6 from the events; until then one default (a normal with an
  exponential tail, never under 0.08 s).
- **the hand table:** which keys go down while which are down, and how often (measurement 1's last rows).

**A draw** (`library.py`) = a smoothed bootstrap: one recorded instance of the wanted context chosen at random (never
the one used last), each of its times moved by a small random amount scaled to that time's spread among the
instances, then stretched by the tempo. The tempo is one slow number per key family that moves a little at every
press (an autoregression whose strength is the measured correlation), so a stretch of quick presses stays quick for a
while. Whole instances keep what a per-key distribution loses: the chord's 37 ms, the two holds moving together,
which key comes up first. Nothing is replayed verbatim, and the grid comes last: the board's own (the fake clock's in
the offline tests).
With humanizing off (tests): each kind's most central instance, no grid, no reaction delay.

### E4. The Motor: the brain's one door to the keys
```python
motor.play(intent, anchor=None)   # JumpShot(side, moving), Jump(side, moving), GroundShot(side), Turn(side),
                                  # HeldShot(side), LootBurst(n), Tap(role), BuffCast(role)  -> a handle (done / cancelled / refused)
motor.hold(keys)                  # the walk and climb keys to keep down (replaces the last set)
motor.tap(key, secs, after=0.0)   # the old verb (brain v2, moves.py)
motor.cancel(handle), motor.busy(role), motor.held(), motor.release_all()
motor.expect                      # what follows from the keys really sent: in the air until t, swing until t, facing
motor.tick(now)                   # once a tick: the heartbeat; reads what the clock sent -> motor.sent_events
```
- **Roles, never keys:** an intent names a role of the class profile (attack, jump, loot, an item's `use`, a buff's
  skill); the Motor looks the key up (`profiles/<character>.toml`).
- **Anchors:** `anchor=None` = now + a reaction delay. `anchor=("landing", gap)` or `("swing_end", gap)` = the
  expected moment (`motor.expect`: take-off = jump-down + 0.049 s; landing = take-off + the air time; both from the
  facts registry, measured live) + a gap drawn from the style's anticipation table. So a run of jump-shots keeps
  your 0.705 s rhythm without waiting to SEE each landing. When perception then shows otherwise (knocked back, no
  floor), the brain cancels the handle and plans again.
- **The hand rules:** a gesture needing a combination the hand table never shows is held back until it fits: no
  loot press while jump or attack is down, no buff key in a chord; a potion tap is placed in its own window of the
  flight (0.10-0.95 s after the jump press) and not within 60 ms of a chord's downs - unless the brain marks it
  urgent, when it goes at once.
- **The game's own rules stay** (rules/brain.md): one press = one swing; a direction key released during a swing is
  dropped, so a turn is sent before the chord, never inside a swing; a held attack key casts again with no new
  press (the profile's `hold`).
- **Expectations, checked by the brain:** each cast expects its MP step within 0.35 s; each jump its take-off within
  0.1 s; the facing follows the walk keys sent. A miss is an event for the brain, not a retry inside the Motor.

### E5. The likeness score (`tools/brain/likeness.py`)
- **The statistics:** `keys_anatomy.py`'s, per stream: the grid's period and R, each key's hold quantiles, the hold-
  to-next-hold correlations, the chord's offset and which key comes up first, the correlation of its holds, the
  direction change's gap and overlap share, the loot burst's period and sizes, events a second.
- **The distances:** per statistic, the two-sample distance (KS) between a bot stream and a user stream.
- **The classifier:** a logistic regression on the statistics of 5-second windows (numpy or torch: the environment
  has no scikit-learn), trained on some captures, graded on others. Reported as AUC, always beside **the same
  classifier telling two of the user's own captures apart**: that number is the floor (a player differs from
  session to session), and the gate is set against it.
- **The re-synthesis test (offline):** the intents are cut from a capture of the user's (a jump-shot here in this
  context, a loot burst of 7 there, a walk key from t1 to t2); the Motor plays them on a fake clock; its stream is
  compared with that capture's own keys and with a capture it was not fitted on. Today's KeyDriver is put through
  the same test for the "before" number.
- **The hand's statistics and the keyboard's (2026-12-06).** The grid's period and R and the share of events on one
  tick describe the keyboard, not the hand: the bank's captures were typed on the user's own keyboard (7.5 ms), the
  bot's keys come from the board (8 ms). They are reported for every stream, but they enter the distances' gate and
  the classifier only between streams of one device. Offline both sides have the recordings' grid (the fake clock
  applies it), so M2 is graded as approved. Live, the bot's stream is what this PC's key hook saw
  (`runtime/keylog.py`), and its device side is graded against a recording of the user's own play through the board
  (`serve --arduino PORT --forward-keys`, F5 / F6: question 5); until that recording exists the live likeness is
  gated on the hand's statistics and the two grids are only reported. In phase 2 no hook can run on the game's PC:
  the bot's stream there is the Motor's own log.

### E6. What this plan does not do
The mouse (PLAN-mouse-logger.md is another session's; the board has mouse commands, the Motor sends none); fatigue
over hours; typing chat; a second keyboard layout. Hiding that input is injected was "not a goal" on 2026-11-29;
through the board no key is marked injected - a property of the path (measurement 5), nothing this plan builds. The
board's firmware, its USB identity and the forwarder's rule (`forward.py`'s docstring) are `serve-arduino`'s: used as
they are (stop rule 7). The card perception and the second PC's own measurements are PLAN-card-perception's and
PLAN-second-pc's: phase 2 uses their results. The closed-loop movement skills (`moves.py`, `travel.py`) keep their
logic and only send their keys through the Motor.

---

## Steps (one executor session each: Opus; branch `motor-build`)
Every step: its own tests green (`tests/test_motor_*.py`; the whole suite when `runtime/` changes), the `bot speed`
line reported, the numbers written under the step in this file, live runs only with the user watching. A gate
missed: stop (stop rules). **The branch** starts from one that holds both the tracker and the Arduino key path: `dev`,
once the Arduino branches are merged into it (`dev` holds `tracker-build`; the key path is on `serve-arduino-pr` and
`arduino-fixes` on 2026-12-06 - the user merges them). Never from `serve-arduino` itself: it carries a `[no-merge]`
commit. **Phase 1** = M1-M3, on this PC through the board. **Phase 2** = M4-M5, the second PC. The gates' numbers of
M1 and M3-M5 are proposed (the amendment of 2026-12-06).

| # | What | Gate | Effort |
|---|---|---|---|
| **M1** | **Phase 1. The Motor's shell and its key clock, through the board.** `motor/clock.py` (the thread: due times, sleep then spin, cancel, its log), `motor/motor.py` with the old verbs, the heartbeat from `motor.tick`, `--motor new` for `run` / `serve` / `goto` beside `--arduino PORT [--forward-keys]`; `tools/hw/motor_bench.py` (a scripted key stream through the Motor and the board, read back by this PC's key hook; `--driver old` = today's KeyDriver); our sent keys handed to the tracker (`Us.update(..., keys=)`, the measurers, the events of `track/events.py`: casts and our hits need them - PLAN-tracker step 9's duty, the user 2026-11-29) | **Tests** (a fake serial port: no board, no game): the old verbs' behaviour as `tests/test_keys.py` states it; behind a board no second key-down for a held key; focus lost or the link lost -> every key up within one tick; no heartbeat once the ticks stop, so the fake board's dead-man fires 1.0 s later, and a `motor.tick` after a gap over 1.0 s releases first; no key left down after stop; the bot's release leaves a key the user holds through the forwarder; `tests/test_leonardo.py` and `test_forward.py` green, unchanged. **Timing on the board** (no game: the board in this PC, Notepad in front, the user's hands off, the real perception running in the main process - `tools/perf/bench.py`'s replay, in the main folder; 5 minutes of the keys of `20261126_202434_4#0`): a command written after its due time p99 <= 1.0 ms, max <= 8 ms (one poll); seen by this PC's hook after its due time: p50 / p99 / max reported beside measurement 5's 5.27 / 8.97 ms, no key over 18 ms; a hold as seen within 9 ms of the hold asked on >= 99 % of presses; 0 keys lost, doubled or out of order; 0 flagged injected; the grid as seen (period, R) and the same numbers for today's KeyDriver (`--driver old`, the "before") reported. **Live** (`serve --arduino COM8 --motor new`, brain v2, 3 minutes on the map and character of the comparison hunt `runs\v2\20261205_233507_1`): the hunt runs as before by the user's eye; `keys.jsonl` written; 0 keys down longer than 3 s but walk keys; the board's line: 0 refused, dead-man 0; `late` p99 <= 1.0 ms; F8 during a held walk key leaves nothing down (the stuck key of 2026-12-06), once more with `--forward-keys`. `bot speed` not slower than the baseline | high |
| **M2** | **Phase 1. The style file, the gestures, the likeness score** (offline, no board: the fake clock applies the recordings' own grid - E5). `tools/brain/style_fit.py`, `motor/library.py`, `motor/gestures.py`, the anchors and the hand rules in `motor.py`, `tools/brain/likeness.py` | **Fit** on `20261126_200826_2#0` + `20261127_235920_1#2`, **graded** on `20261126_202434_4#0` (stop rule 3). Re-synthesis: every statistic of E5 within the user-against-user distance + 0.05 (the table printed); the classifier's AUC <= the user-against-user AUC + 0.05; today's KeyDriver's AUC reported beside it. No instance replayed: in 10 synthesized minutes no three neighbouring events share their gaps to 0.1 ms with a recorded instance. Deterministic with humanizing off. A draw costs <= 0.05 ms | xhigh |
| **M3** | **Phase 1. The gestures live, through the board** (`python -m maplebrain motor-check --character Beeperz --arduino COM8`, about 60 s on a quiet platform, the user watching): walk both ways, turns, jumps, a run of 12 jump-shots at nothing, 3 ground shots | a take-off 0.03-0.08 s after the jump press ("sent", E2) on >= 95 % of jumps; an MP step after >= 95 % of the attack presses made with MP and no swing running; the run's steady rhythm (the median of its cast -> cast gaps) within 0.03 s of the user's 0.705 s; the facing belief right on every shot (the star flies where we believe: by the user's eye); the board's line: 0 refused, dead-man 0; the live stream's likeness (this PC's key hook's log of the run) as M2's gate on the hand's statistics, its grid beside the user's forwarded keys' when that recording exists (E5) | medium |
| **M4** | **Phase 2. The Motor with no game window on this PC.** Waits for PLAN-card-perception's step 5 (the card perception feeding the tracker, `serve --card --observe`) and PLAN-second-pc P4 (the delay from a key to its picture). The board's USB plug in the second PC; `--card` beside `--arduino PORT`: no window of this PC is looked for, focused or guarded; the guard = the card's picture shows the game in its place (the window found, the scene camera found), else every key up; the path's delay in the windows of `motor.expect`'s checks and taken off the drawn reaction delays (never under the style's floor); the forwarder for two PCs (the user's keyboard here, typed by the board there and logged here - the only record of the user's keys on the second PC; nothing to swallow there) | **Tests:** the picture lost -> every key up within one tick, and nothing pressed by itself when it is back; the delay's arithmetic on a recorded card stream. **On the second PC** (the user at both PCs; judged by the card's picture and the user's eye): with a walk key held, the bot killed, then the serial cable pulled - the character stops within 1.0 s + the path's delay + 0.1 s, 3 of 3 each (PLAN-second-pc stop rule 3); the HDMI cable pulled - it stops, by the user's eye on the second PC's own screen, 3 of 3; nothing held after F8, 5 of 5; 2 minutes of the user's forwarded play: 0 commands refused, dead-man 0, and the user's word that it plays as their own keyboard does there | high |
| **M5** | **Phase 2. The gestures on the second PC:** M3's run through the card (`motor-check --card --arduino PORT`, the user watching the second PC) | M3's gates with every frame's time corrected by the path's delay: the take-off, the MP step, the 0.705 s rhythm, the facing; the board's line: 0 refused, dead-man 0; the likeness on the Motor's own log (no hook can run there) against the user's forwarded keys of M4, on the hand's statistics. The windows that depend on the delay's spread (the take-off's) are fixed when P4 is measured, before the session starts | medium |

M2 is offline and can run beside PLAN-utility's step 1 (different files). M1 before both. Loot bursts, potion taps and
buff casts are checked live inside PLAN-utility's steps (they need drops, damage and a buff running out). **Phase 2
blocks nothing of phase 1 or of PLAN-utility**, whose steps and live gates all run on this PC through the board. M4
starts when its two inputs exist; whether PLAN-utility's live gates are repeated on the second PC is decided then.

## Stop rules
1. A gate missed: stop with the numbers. No workaround, no lowered gate.
2. M1's timing gate missed with the clock as a thread: stop with the profile and the bench's numbers. The next try,
   on the user's word, is the clock as approved on 2026-11-29 - its own process, owning the serial port (E2, "The
   fallback") - not a looser gate.
3. What is fitted on one capture is graded on another, never on itself.
4. Anything the game does with our keys that the user's own keys do not show (a dropped press, a swing that does not
   start): stop with the frames and the key log, read by the `run-analyst` agent.
5. A key left down after a stop, a focus loss or a crash test: stop - it is the layer's first duty.
6. One live run at a time; nothing presses keys while the user records or plays. The board types into whatever
   window is in front: a bench run starts only on the user's word, with Notepad (or the tool's own sink window) in
   front, never the terminal; it lasts at most 5 minutes and ends with release-all.
7. A step would need a change in the firmware, the board's USB identity or the forwarder's rule: stop and ask - they
   are measured as they are (`docs/arduino.md`). `leonardo.py`'s heartbeat is M1's to change, nothing else of it;
   M4's forwarder for two PCs is a new mode beside the one-PC rule, which stays as it is.
8. Phase 2: nothing is installed or run on the second PC, and nothing is sent to it while the user's hands are on it
   but the user's own forwarded keys (PLAN-second-pc stop rules 4 and 5).
9. Phase 2: a step would need the card perception to behave differently: stop and ask - the fix goes into
   PLAN-card-perception. M4 or M5 started without its two inputs: stop and say which is missing.

## Questions for the user
**Answered 2026-11-29: all three "yes"** - the 7.5 ms grid, the clock as its own elevated process, the presses that do
nothing kept at the user's rate. **Since the amendment of 2026-12-06:** answer 1 holds only where no board is in the
path (the offline tests, the SendInput fallback) - behind the board the grid is its 8 ms poll, the value the user
chose with its USB identity (2026-12-05: "8ms"); answer 2 is asked again as question 4; answer 3 stands.

1. **The 7.5 ms report grid: should the bot's keys sit on it too?** Recommended: yes. It is what your keyboard does
   to your own presses, the period is read from your recordings into the style file, and 0 switches it off. It
   changes when a key is sent by at most 7.5 ms, never which keys or how long.
2. **The clock as its own process** (a second small Python process, elevated like the bot): OK? It is what gives the
   0.1 ms timing and a dead-man release that survives a crash of the bot. The alternative (a thread) measured 1.4 ms
   late at the median and 9.4 ms at worst under load.
3. **A press that does nothing** (19 of your 394 jump presses took off nothing; 89 of 803 attack presses fell inside
   a swing): should the library keep these as you make them (recommended: yes, at your rate - they are part of your
   stream), or only presses that act?

**Open (2026-12-06):**

4. **The clock as a thread of the bot's process, not its own process?** Recommended: yes, gated by M1's timing on
   the board. The process was approved for two things the board now does itself: the grid (its 8 ms poll, whatever
   the bot's timing) and a dead-man that outlives the bot (1 s, in the firmware). A thread keeps the key path exactly
   as `serve --arduino` has it today and leaves the forwarder where it was debugged. What a thread risks, measured on
   2026-11-28 with a busy main thread (10 ms of pure Python in every 16): a write 1.4 ms late at the median and
   9.4 ms at worst - behind the board that moves about one key in six to the next poll (8 ms later), and at worst
   by two polls. What the real perception does to it is M1's first number. If M1's gate fails, the process is
   built (stop rule 2); it must then own the serial port and the forwarder's hook too.
5. **A recording of your own play through the board** (`serve --arduino COM8 --forward-keys`, F5 / F6; 10 minutes of
   assassin farming, or the utility plan's 30-minute reference itself)? With it the bot's live keys are graded
   against yours from the same device, grid included. It needs one check first (a recording made with
   `--forward-keys` has not been run live: `docs/arduino.md`, "Not checked yet") and your word that play through the
   forwarder is your normal play ("1-2 dropped keys" were possible on 2026-12-06). Without it the live likeness is
   gated on the hand's statistics and the two grids are only reported (E5).

## Session prompts (ready to paste; Opus; each ends with the `handoff` skill)
```text
Motor, step M1 (phase 1: the Motor's shell and its key clock, through the Arduino board). Needs the user's answer 4.
Read PLAN-motor.md - "The key path", Words, measurements 3-5, E1, E2, E4's verbs, step M1, the stop rules -
docs/arduino.md, .claude/rules/brain.md, maplebrain/runtime/keys.py with tests/test_keys.py, maplebrain/keyboard.py,
leonardo.py and forward.py (their docstrings) with tests/test_leonardo.py and test_forward.py,
tools/brain/proto_motor_clock.py and keydriver_timing.py, tools/hw/forward_bench.py. Branch motor-build, started as
the plan's "Steps" says (a worktree: other sessions use the main folder and the Arduino worktrees). Build
maplebrain/motor/clock.py (a thread: due times, sleep then spin, no grid and no repeat of its own behind a board) and
motor.py with the KeyDriver's verbs, the heartbeat from motor.tick, `--motor new` for run / serve / goto beside
`--arduino PORT [--forward-keys]`, tools/hw/motor_bench.py, our sent keys to the tracker (us, the measurers and
track/events.py). The firmware, the board's identity and forward.py's rule are not touched. Tests first. Then the gate
in its order: tests; the timing on the board (the user plugs it into this PC and says go - Notepad in front, hands
off, at most 5 minutes a run, release-all at its end; the perception's replay runs in the main folder, the user told
before a speed number is taken); the live 3 minutes with the user. Numbers into the plan under "Step M1"; a gate
missed: stop.
```
```text
Motor, step M2 (phase 1: the style file, the gestures, the likeness score). Needs M1 and the user's answers 1 and 3.
No board, no game: the fake clock applies the recordings' own grid (E2, E5). Read
PLAN-motor.md - measurements 1-2, E3-E5, step M2, the stop rules - and tools/brain/keys_anatomy.py, jumpshot.py,
jumpshot_kinds.py, capload.py. Branch motor-build. Build tools/brain/style_fit.py (-> styles/<name>.json),
maplebrain/motor/library.py and gestures.py, the anchors and the hand rules in motor.py, tools/brain/likeness.py
(numpy or torch only). Fit on 20261126_200826_2#0 and 20261127_235920_1#2, grade on 20261126_202434_4#0. Offline: no
game. Numbers and the statistics table into the plan under "Step M2"; a gate missed: stop.
```
```text
Motor, step M3 (phase 1: the gestures live, through the board). Needs M2, the user's answer 5 and the user at the
game with Beeperz on a quiet platform, the board plugged in. Read PLAN-motor.md - "The key path", E2, E4, E5's last
point, step M3 - and docs/arduino.md. Branch motor-build. Build `python -m maplebrain motor-check` (with
`--arduino PORT`; this PC's key hook logs the run), run it with the user watching, read the run with the run-analyst
agent. Numbers into the plan under "Step M3"; a gate missed: stop.
```
```text
Motor, step M4, then M5 in its own session (phase 2: the second PC). Start only when PLAN-card-perception's step 5 is
built and PLAN-second-pc P4's delay is measured - else stop and say which is missing (stop rule 9). Read
PLAN-motor.md - "The key path", E2, E5's last point, steps M4-M5, the stop rules - PLAN-second-pc.md (the setup, its
stop rules), PLAN-card-perception.md (the facts table, `FrameFacts.t`, its step 5), docs/arduino.md. Branch
motor-build with the card perception's branch merged in. M4: `--card` beside `--arduino PORT` (no window of this PC;
the guard from the card's picture), the path's delay in the Motor's checks and reaction delays, the forwarder for two
PCs; its tests, then the checks on the second PC with the user at both PCs. M5: `motor-check --card`. Nothing is
installed or run on the second PC. Numbers into the plan under "Step M4" / "Step M5"; a gate missed: stop.
```

## Commands (from the repo root, `.venv\Scripts\python`; no game, no GPU, nothing pressed)
```powershell
tools\brain\keys_anatomy.py CAP [CAP ...] [--roles assassin|spearman] [--out FILE.json]   # measurement 1
tools\brain\jumpshot.py "20261126_200826_2#0"                                              # measurement 2
tools\brain\keydriver_timing.py [--load] [--res-1ms]                                       # measurement 3
tools\brain\proto_motor_clock.py [--where thread|process] [--load]                         # measurement 4
```
Measurement 5's tools (`tools\hw\`, the Arduino branches: `p2_link.py`, `keys_check.py`, `forward_bench.py`) type
through the board into whatever window is in front: stop rule 6, never while the user plays.
