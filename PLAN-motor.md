# PLAN-motor: the execution layer - humanized input

**Status: APPROVED 2026-11-29 (the user: questions 1-3 "yes yes yes"; `motor-build` starts from the current
`tracker-build`, rebased onto a33531f). Proposed 2026-11-28** by the utility-brain plan session (branch `utility-plan`, worktree
`.claude/worktrees/utility-plan`, off `tracker-build` at 79e1d02). Nothing is built in `maplebrain/`. It is one of two
plans written together: this one is the body (how keys are pressed), `PLAN-utility.md` is the brain (which keys, when).
The measurements and prototypes are in `tools/brain/` (`keys_anatomy.py`, `keydriver_timing.py`,
`proto_motor_clock.py`, `jumpshot.py`); their outputs are in `F:\dev\maple-corpus\work\utility-plan\`.

## The user's goal (2026-11-28, their words)
"Design a two tier (hierarchical) Utility AI as the project's brain ... **design the execution part too, humanized
input**." "The behavior should be maximizing exp/hour while remaining humanlike." The project's first goal (CLAUDE.md):
"the most realistic software in the world that automatically plays in a 2D combat game setting". Standing rules kept
(`.claude/rules/brain.md`): no fixed timings; only input a real hand could make ("change WHAT keys are pressed rather
than how the driver emits them"); one press = one swing; our facing is a belief.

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
- **The design, three parts.** (1) A **key clock in its own process**: it sends every key event on a keyboard-like
  report grid, within 0.1 ms (prototype: as a thread of the bot's process the same code slips 1.4 ms at the median
  and 9.4 ms at worst under load); it also releases every key by itself when the bot stops talking to it (the
  dead-man release) or dies. (2) A **gesture library** cut from your own recordings: a jump-shot, a turn, a loot
  burst are drawn as whole patterns (smoothed, never replayed twice the same, carried by a tempo), so what one hand
  does across keys is kept. (3) The **Motor**: the brain's one door to the keys - it places gestures on predicted
  moments (the next jump-shot is timed from the landing we expect, as you do: inside a run your next jump press
  comes about 0.08 s after landing), adds reaction delays, and refuses key combinations your hands never make.
- **How it is graded: a likeness score.** The same statistics tool reads your keys and the bot's; a small classifier
  is trained to tell 5-second windows of one from the other. The gate is that it cannot do so better than it tells
  two of your own captures apart. Then a short live check that the game takes the gestures as it takes yours.
- **Steps:** M1 the key clock and the Motor's shell under today's brain; M2 the style file, the gesture library and
  the likeness score (offline); M3 a short live check of the gestures.

## Words
- **Key event:** one key going down or up. **Press:** a down and its up. **Hold:** the time between them.
- **Chord:** two keys pressed as one movement of the hand (jump + attack).
- **Gesture:** a short pattern of key events with their relative times: a jump-shot (with or without a walk key), a
  jump, a ground shot, a turn, a loot burst, a potion tap, a buff cast (the key tapped until it takes).
- **Intent:** what the brain asks for, with no timings: "jump-shot to the right, moving".
- **Anchor:** the moment a gesture is placed against: now, or an expected event (the landing, the swing's end).
- **Report grid:** a keyboard reports its keys on its own clock; the PC sees events only on that clock's ticks
  (yours: every 7.5 ms).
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
Its thread waits with `Event.wait`, which wakes on Windows' 15.6 ms timer.

### 4. A key clock that keeps time (`proto_motor_clock.py`: 300 events on a 7.5 ms grid, sleep then spin)
| Where it runs | Sent late after its tick (ms) p50 / p99 / max | The grid of the sent times |
|---|---|---|
| a thread of the bot's process, idle | 0.001 / 0.036 / 0.074 | 7.5 ms, R 1.00 |
| a thread, the main thread busy | 1.4 / 9.4 / 9.5 | lost (R 0.49) |
| **its own process, idle or busy** | **0.001 / 0.02-0.04 / 0.09** | **7.5 ms, R 1.00** |
`time.perf_counter()` is the same clock in both processes (checked: a child's reading lies between two of the parent's).

---

## The design

### E1. Where it sits
```
the brain's action (PLAN-utility tier 2) or an old skill (brain/moves.py, travel.py)
   -> Motor (main process, maplebrain/motor/motor.py):  play(intent, anchor) | hold(keys) | tap(key, secs, after)
        reaction delay or anchor -> the gesture player (gestures.py + library.py): key events with due times
   -> a local pipe -> THE KEY CLOCK (its own process, motor/clock.py):
        each event on its report-grid tick, the keyboard's repeat of a held key, the focus guard, the dead-man release
   -> SendInput with scan codes (keyboard._send, as today)
   <- what was sent and when -> keys.jsonl of the run (the recorder's format, "inj": true), -> the tracker (our keys:
      the rope rule, "we took it", the measurers), -> the Motor's expectations (in the air until, swing until, facing)
```
The Motor has the KeyDriver's verbs (`hold`, `tap`, `busy`, `cancel_taps`, `held`, `release_all`, `lost_focus`, `want`,
`sent`), so brain v2, `goto` and `moves.py` run on it unchanged. `runtime/keys.py` stays until PLAN-utility's switch.

### E2. The key clock (its own process)
- **Started** by the Motor with `subprocess` as `python -m maplebrain.motor.clock`, talking over a
  `multiprocessing.connection` pipe. Its module imports the standard library and `keyboard.py`'s tables only (no
  torch, no perception: it starts in well under a second and shares no GIL with the frame's work).
- **Messages in:** an event (id, key, down or up, due time), cancel (ids), release all, a heartbeat (once a tick),
  stop. **Out:** for each event when it was really sent; focus lost; the dead-man fired.
- **The grid:** period `P` from the style file (7.5 ms; 0 = none). An event is sent on the first tick at or after its
  due time: sleep until ~1.5 ms before, then spin. Events due on one tick go out together in their order, as one
  keyboard report holds them. The grid's phase is drawn at start and drifts slowly, and each send has a small jitter:
  both rates are measured from the recordings in step M2 (the 30-minute capture shows the drift; R 0.98 allows a
  jitter of about 0.24 ms).
- **A held key repeats** like a keyboard's: only the last key pressed, after the delay, at the rate - as the
  KeyDriver does today, with the delay and rate read from Windows' own keyboard settings
  (`SystemParametersInfoW`), not from config.
- **The focus guard:** before each send, the game must be the foreground window; else every key up and "focus lost".
- **The dead-man release:** no heartbeat for `deadman_s` (1.0 s) -> every key up, and it says so; the pipe closed
  (the bot's process died) -> every key up, exit. Today a hung loop keeps our keys held and repeating (REWORKS.md,
  "Execution": the idea taken from another bot).
- **Its log:** every send as a `keys.jsonl` line (`t` on the run's clock, `key`, `down`, `"inj": true`, and `late`
  when the send was 0.5 ms or more after its tick), so `keys_anatomy.py` reads the bot's stream as it reads yours.

### E3. The style file and the gesture library
`tools/brain/style_fit.py CAP [CAP ...] --profile Beeperz --out styles/<name>.json` reads the bank's keys (and the
kept replay where one exists) and writes:
- **device:** the grid's period, jitter and drift; the share of events that share a tick.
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
which key comes up first. Nothing is replayed verbatim, and the grid is applied last, by the clock.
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

### E6. What this plan does not do
The mouse (PLAN-mouse-logger.md is another session's); hiding that input is injected (Windows marks SendInput's
events: not a goal here); fatigue over hours; typing chat; a second keyboard layout. The closed-loop movement skills
(`moves.py`, `travel.py`) keep their logic and only send their keys through the Motor.

---

## Steps (one executor session each: Opus; branch `motor-build` off `tracker-build`)
Every step: its own tests green (`tests/test_motor_*.py`; the whole suite when `runtime/` changes), the `bot speed`
line reported, the numbers written under the step in this file, live runs only with the user watching. A gate
missed: stop (stop rules).

| # | What | Gate | Effort |
|---|---|---|---|
| **M1** | **The key clock and the Motor's shell.** `motor/clock.py` (the process: grid, repeat, focus guard, dead-man, its log), `motor/motor.py` with the old verbs, `--motor new` for `run` / `serve` / `goto`; our sent keys handed to the tracker (`Us.update(..., keys=)`, the measurers, the events of `track/events.py`: casts and our hits need them - PLAN-tracker step 9's duty, the user 2026-11-29) | **Tests** (a fake send, no game): the grid; the old verbs' behaviour as `tests/test_keys.py` states it; focus lost -> every key up within one tick; the dead-man fires 1.0-1.3 s after the heartbeats stop and at once when the parent process is killed; no key left down after stop. **Timing, with the real perception running in the main process** (`tools/perf/bench.py`'s replay, in the main folder): sent after its tick p99 <= 0.3 ms, the grid's R >= 0.97 at the style's period, the clock process up in <= 1 s. **Live** (brain v2, JenkinsJob, Line 1, 3 minutes, `--motor new`): the hunt runs as before by the user's eye, `keys.jsonl` written, 0 keys down longer than 3 s but walk keys, the clock's `late` p99 <= 0.3 ms. `bot speed` not slower than the baseline | high |
| **M2** | **The style file, the gestures, the likeness score** (offline). `tools/brain/style_fit.py`, `motor/library.py`, `motor/gestures.py`, the anchors and the hand rules in `motor.py`, `tools/brain/likeness.py` | **Fit** on `20261126_200826_2#0` + `20261127_235920_1#2`, **graded** on `20261126_202434_4#0` (stop rule 3). Re-synthesis: every statistic of E5 within the user-against-user distance + 0.05 (the table printed); the classifier's AUC <= the user-against-user AUC + 0.05; today's KeyDriver's AUC reported beside it. No instance replayed: in 10 synthesized minutes no three neighbouring events share their gaps to 0.1 ms with a recorded instance. Deterministic with humanizing off. A draw costs <= 0.05 ms | xhigh |
| **M3** | **The gestures live** (`python -m maplebrain motor-check --character Beeperz`, about 60 s on a quiet platform, the user watching): walk both ways, turns, jumps, a run of 12 jump-shots at nothing, 3 ground shots | a take-off 0.03-0.08 s after the jump press on >= 95 % of jumps; an MP step after >= 95 % of the attack presses made with MP and no swing running; the run's steady rhythm (the median of its cast -> cast gaps) within 0.03 s of the user's 0.705 s; the facing belief right on every shot (the star flies where we believe: by the user's eye); the live stream's likeness as M2's gate | medium |

M2 is offline and can run beside PLAN-utility's step 1 (different files). M1 before both. Loot bursts, potion taps and
buff casts are checked live inside PLAN-utility's steps (they need drops, damage and a buff running out).

## Stop rules
1. A gate missed: stop with the numbers. No workaround, no lowered gate.
2. The clock's timing under real perception worse than the gate: stop with the profile - do not move it back into a
   thread.
3. What is fitted on one capture is graded on another, never on itself.
4. Anything the game does with our keys that the user's own keys do not show (a dropped press, a swing that does not
   start): stop with the frames and the key log, read by the `run-analyst` agent.
5. A key left down after a stop, a focus loss or a crash test: stop - it is the layer's first duty.
6. One live run at a time; nothing presses keys while the user records or plays.

## Questions for the user
**Answered 2026-11-29: all three "yes"** - the 7.5 ms grid, the clock as its own elevated process, the presses that do
nothing kept at the user's rate.

1. **The 7.5 ms report grid: should the bot's keys sit on it too?** Recommended: yes. It is what your keyboard does
   to your own presses, the period is read from your recordings into the style file, and 0 switches it off. It
   changes when a key is sent by at most 7.5 ms, never which keys or how long.
2. **The clock as its own process** (a second small Python process, elevated like the bot): OK? It is what gives the
   0.1 ms timing and a dead-man release that survives a crash of the bot. The alternative (a thread) measured 1.4 ms
   late at the median and 9.4 ms at worst under load.
3. **A press that does nothing** (19 of your 394 jump presses took off nothing; 89 of 803 attack presses fell inside
   a swing): should the library keep these as you make them (recommended: yes, at your rate - they are part of your
   stream), or only presses that act?

## Session prompts (ready to paste; Opus; each ends with the `handoff` skill)
```text
Motor, step M1 (the key clock and the Motor's shell). Read PLAN-motor.md - Words, measurements 3-4, E1, E2, E4's
verbs, step M1, the stop rules - .claude/rules/brain.md, maplebrain/runtime/keys.py with tests/test_keys.py,
maplebrain/keyboard.py, tools/brain/proto_motor_clock.py and keydriver_timing.py. Branch motor-build off tracker-build
(a worktree: another session uses the main folder). Build maplebrain/motor/clock.py (its own process, started with
subprocess, a multiprocessing.connection pipe, standard library only) and motor.py with the KeyDriver's verbs, `--motor
new` for run / serve / goto, our sent keys to the tracker (us, the measurers and track/events.py). Tests first. Then the gate in its order: tests, the timing
under the real perception (the main folder, the user told before a speed number is taken), the live 3 minutes with the
user. Numbers into the plan under "Step M1"; a gate missed: stop.
```
```text
Motor, step M2 (the style file, the gestures, the likeness score). Needs M1 and the user's answers 1 and 3. Read
PLAN-motor.md - measurements 1-2, E3-E5, step M2, the stop rules - and tools/brain/keys_anatomy.py, jumpshot.py,
jumpshot_kinds.py, capload.py. Branch motor-build. Build tools/brain/style_fit.py (-> styles/<name>.json),
maplebrain/motor/library.py and gestures.py, the anchors and the hand rules in motor.py, tools/brain/likeness.py
(numpy or torch only). Fit on 20261126_200826_2#0 and 20261127_235920_1#2, grade on 20261126_202434_4#0. Offline: no
game. Numbers and the statistics table into the plan under "Step M2"; a gate missed: stop.
```
```text
Motor, step M3 (the gestures live). Needs M2 and the user at the game with Beeperz on a quiet platform. Read
PLAN-motor.md - E4, step M3. Branch motor-build. Build `python -m maplebrain motor-check`, run it with the user
watching, read the run with the run-analyst agent. Numbers into the plan under "Step M3"; a gate missed: stop.
```

## Commands (from the repo root, `.venv\Scripts\python`; no game, no GPU, nothing pressed)
```powershell
tools\brain\keys_anatomy.py CAP [CAP ...] [--roles assassin|spearman] [--out FILE.json]   # measurement 1
tools\brain\jumpshot.py "20261126_200826_2#0"                                              # measurement 2
tools\brain\keydriver_timing.py [--load] [--res-1ms]                                       # measurement 3
tools\brain\proto_motor_clock.py [--where thread|process] [--load]                         # measurement 4
```
