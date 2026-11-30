# PLAN-card-perception - PROPOSED 2026-11-30 (a layout; the planner session measures and fixes its numbers)

**What it is for (the user, 2026-11-30):** perception made modular - "1 perception when running on host, 1 for
running with low quality card and possible a third one with a good quality card, while keeping tracking and all the
rest intact." The card is the HDMI capture card of PLAN-second-pc.md (the challenge server on a second PC; this PC
sees it only through the card). **The user's card today is an MS2109** (USB id `345F:2109`, read 2026-11-30; its
modes by ffmpeg: 1920x1080 as MJPEG up to 60 a second, uncompressed YUY2 only up to 10 a second at 1080p): MJPEG
only at a usable rate = PLAN-second-pc's stop rule 1. This plan's "cheap card" is the MS2130 (1080p60 YUY2,
uncompressed) or better; the MS2109 is not planned for (its losses change with every frame: no `card()` can undo them).

**This file is a layout, not yet a plan by the rules of CLAUDE.md:** its steps, gates and stop rules are drafted from
reading the code; no prototype has run. The planner session (Fable, max; prompt at the end) measures first, then
fixes the numbers marked "to measure", may merge, split or reorder steps, and sets the status to PROPOSED for the
user's OK. Nothing is built in `maplebrain/` before that OK.

## Before this plan: from PLAN-second-pc.md
- **P1** (the picture, still): the card's chip, its formats, frames a second really delivered, the colour error
  against test PNGs, 1:1 or scaled. Step 1 is built on its grabs.
- **P4** (the delay, key to picture): the number every card frame's time is corrected by (step 4).
- **Stop rule 1 of PLAN-second-pc** (MJPEG only, under 50 frames a second, or scaled) stops this plan too: the user
  chooses another card first.

## Words
- **Host**: the game on this PC, grabbed by dxcam: native RGB, exact pixels. Today's perception.
- **Cheap card**: a card that does not give RGB 4:4:4 - the MS2130's YUY2 (4:2:2: brightness for every pixel,
  colour once per two pixels in a row), its RGB<->YUV conversion and possibly limited range (16-235).
- **Good card**: a card that gives RGB 4:4:4 at 60 frames a second, 1:1.
- **`card()`**: step 1's model of what the card does to a native frame (native RGB in -> what the card delivers out).
- **Frame source**: where frames come from, with each frame's shown-at time (the time it was on the second PC's
  screen) and a picture profile (exact / card model).
- **Backend**: frame -> `FrameFacts` + the evidence bitmaps (`track/evidence.py`). Two backends: **exact** (today's)
  and **card** (steps 5-6). The good card = a card frame source + the exact backend with a calibrated tolerance.
- **The memory part**: everything that remembers across frames - the trackers (`track/`), `world.py` while it lives,
  the HUD smoothing. It reads only facts and evidence.
- **Simulated footage**: the bank's native captures passed through `card()`.

## Decided (the user, 2026-11-30)
- The tracker, the events, the brain and the Motor stay as they are. A backend is a drop-in: the same `FrameFacts`
  fields with the same meaning, the same two bitmaps. **Any change to tracker code is a numbered finding the user
  approves** (step 8), never a quiet patch.
- Host play does not change: the exact backend gives identical facts and tracks after the split (step 3's gate).

## What the code shows today (read 2026-11-30, branch `tracker-build` 56094a6)
- `perception/perceiver.py` mixes the readers (frame -> readings) and the memory (World, MobTracker, Us, Players,
  Spawns, the HUD pairs) in one class.
- Every reader compares exact pixels: the scene camera, D (`scene.Scene.diff`, tol 4), the fit (`fit.py`, "within
  tol"), drops (`drops.py:50`, "native pixels are exact (+-4)"), clouds (`clouds.py`, `scene_tol`); the HUD digits,
  the hotkey reader (`slots.py`, pixel-exact), the tag templates (`selfpos.py`, `tags.py`), the HP meters' green.
- The tracker's only pixel comparison is the evidence's live source (`track/evidence.py:125, :214`:
  `|frame - expected| <= tol`) - perception code that lives in `track/`. Everything else in `track/` reads facts.
- Frame times are "now" at the grab (`capture.Screen.grab`); the event windows (the star's flight +-0.12 s, meter
  falls, HUD steps) depend on them.

## Steps (one executor session each, Opus, medium unless the planner says otherwise)

| # | Step | Needs the card | Can run beside PLAN-second-pc |
|---|---|---|---|
| 1 | The card model `card()` | P1's grabs only | after P1 |
| 2 | The damage report on simulated footage | no | yes |
| 3 | The seam: frame source / backend / memory | no | yes |
| 4 | The card frame source | yes | after P4 |
| 5 | The card-matched comparison (scene camera, D, fit, drops, clouds, evidence) | no | yes |
| 6 | The fixed-picture readers (HUD, slots, tags, meters, Lie Detector, minimap dot) | no | yes |
| 7 | Real card footage graded | yes | - |
| 8 | Tracker thresholds, each one approved | yes | - |

### Step 1 - the card model
Find exactly what the card does, from P1's grabs of test pictures shown full screen on the second PC (colour bars, a
ramp of every level per channel, 1 px lines and text, saved native game frames): the conversion matrix (BT.601 or
BT.709), full or limited range, how the colour is halved (which pixel of a pair, averaged or taken, any filter),
offsets and rounding. Written as `card(frame)` in `tools/hw/` (numpy and torch, the same answer).
**Gate:** on frames not used to fit it, simulated against real card frames: p99 error <= 2 levels a channel, max
<= to measure; the game frames' error no worse than the test pictures'. Missed: the card does something not modelled
- stop with the numbers (the residual's picture).

### Step 2 - the damage report
Pass the bank's native captures through `card()` (the 30-minute Line 1 capture, the two assassin captures, the
multi-hit one; their kept replays are the reference) and replay today's perception and tracker on them unchanged.
Per reader, its loss against the exact run: the scene camera's lock and share, D's unexplained share, the fit's mobs
found / missed / false, drops, HUD digits, hotkey slots, our tag and players' tags, HP meters, the Lie Detector, the
minimap dot; then the trackers' graders (`gate.py`, `replay_events.py`, the mobs / drops / players replays).
**Gate:** the table, nothing to pass - it decides which readers steps 5-6 rework and how (a reader that loses
nothing is left alone). **Stop rule 2** if the scene camera cannot lock on simulated frames.

### Step 3 - the seam
Split `Perceiver` into a frame source (dxcam today; a frame and its shown-at time), a backend (frame -> `FrameFacts`
+ evidence; the readers and the GPU work) and the memory part. The evidence's live source moves into the backend
(the tracker keeps the `Evidence` interface). A backend is chosen by a profile: `exact` (default) or `card`.
**Gate:** on host footage the exact backend gives identical facts and tracks (`gate.py`, the kept replay's facts
byte for byte on the 23 captures); pytest green; bot speed within noise of its last number. **Ordering, to settle
with the user:** PLAN-utility step 7 rewires the trackers (`world.py` deleted); this step goes after it, or is built
so that step 7 does not undo it.

### Step 4 - the card frame source
Grab the card's raw YUY2 (no conversion by the driver), convert it with step 1's model, cut the 1366x768 game window
out of the 1920x1080 desktop 1:1 (found once, checked every few seconds), each frame's time = its arrival - P4's
delay. A `record` through the card files into the bank with a `card` label and its picture profile.
**Gate:** the window found 1:1 (no column or row off, as `capture.game_columns` checks today); frames a second as P1
measured; dropped / repeated frames counted; the shown-at time checked against P4's jump take-off test (to measure).

### Step 5 - the card-matched comparison
One comparison core for the scene camera, D, the fit, drops, clouds and the evidence: the expected scene passed
through `card()` before it is compared, brightness compared tightly and colour loosely (the tolerances measured in
step 1). The approach is the planner's to prototype first (comparing in YUV, or the expected scene re-made through the
card in RGB, and their GPU cost).
**Gate on simulated footage:** the scene camera's lock, mobs found and drops within to measure of the exact run (step
2's table is the before); the evidence bitmaps agree with the exact run's on to measure % of pixels; ms a tick within
the margin the user sets. Its losses, if any, listed with frames.

### Step 6 - the fixed-picture readers
The readers that match drawn pictures: HUD digits, hotkey slots, our tag and other players' tags, the HP meters, the
Lie Detector, the minimap dot. Each template passed through `card()` (or a reader made tolerant where step 2 shows it
must be). Only the readers step 2 found losing.
**Gate on simulated footage:** each reading agrees with the exact run on the same frames >= to measure (proposed
99.5 %); a wrong reading (not "unreadable") <= to measure. HP / MP / EXP misreads matter most: the events read them.

### Step 7 - real card footage graded
The user records on the second PC through the card (a map the bank holds; the assassin on Ant Tunnel IV, the
reference recording's map). A kept replay of it in its own folder; the tracker's graders run on it. **The pairing
trick, the planner checks it first:** this PC's display mirrored to HDMI and grabbed by the card on this same PC gives
every frame twice, exact and through the card, at the same moment - a perfect pair; if the mirror is 1:1, step 7 is
graded on pairs.
**Gate:** each grader within to measure of the paired exact run (or of the same map's local capture, unpaired); every
gap listed with its frames.

### Step 8 - tracker thresholds
Only where step 7 shows a limit tuned on exact pixels fails on the card (the share of a body that must show the
scene, the wait under cover, the kind vote). Each change is a numbered finding with its numbers; the user approves it
before it is built; per-backend values in config, the host's unchanged.
**Gate:** step 7 re-graded: its gaps closed or accepted by the user; host numbers identical.

## Stop rules
1. PLAN-second-pc's stop rule 1 (the picture lossy beyond use): this plan does not start.
2. Step 2: the scene camera cannot lock on simulated frames - stop, the user decides (another card, or a camera
   from the minimap only).
3. Step 3 changes a single fact or track on host footage: stop.
4. A step's ms a tick beyond the margin the user sets: stop with the numbers.
5. Any change to tracker code not approved by the user: stop.
6. No workaround for a missed number: it is a finding, written down as it is (as PLAN-second-pc rule 6).
7. A new kept replay goes into its own folder, never over one a plan's numbers were measured on.

## Ideas to measure (the user, 2026-11-30)
1. **The bands.** Perception looks only in bands over the platforms that hold mobs: from each platform up to the
   tallest mob's height + a jump's height (from the map's graph and the camera; flying mobs, ropes and the Lie
   Detector window are outside it and need their own rule). For every backend, host included: fewer pixels a tick,
   no false mobs in far scenery. It does not reduce a card's loss inside the band.
2. **The MS2109 kept in play with a band detector.** The user's bet: the mobs' sprites, compressed or not, matched on
   brightness inside the bands with a looser tolerance, are found through MJPEG ("come on it's a snail"). The fuller
   form: the whole expected frame re-compressed with the quantization tables each MJPEG frame carries, compared on
   the same 8x8 grid. What the tracker needs beyond "found" decides it: the feet within ~3 px (graph `stand_tol`), the
   kind of look-alikes, the die / hit pose and its timing at the card's real frame rate, the HP meter's green share
   (colour, squeezed hardest by JPEG), the cover / gone evidence (block-coarse).
3. **The mirror test** (before step 1, on any card): this PC's display duplicated into the card over HDMI; the same
   moments grabbed by dxcam (exact) and by the card. Measures: the card's real frames a second at 1080p MJPEG and YUY2;
   whether the MJPEG tables change frame to frame; the residual of the exact frame re-compressed with the card's own
   tables against what it delivered (brightness, colour); then idea 2's band search graded on the pairs - mobs found,
   feet error px, poses right, meters read. Decides whether the MS2109 is a backend or only a test card.
4. **Filter both sides instead of copying the encoder** (the user, 2026-11-30): the frame AND the expected scene with
   the candidate sprites go through the same filter, then the usual subtraction and fit. Black point / range = a fixed
   per-card calibration; a blur (Gaussian, or 2x2-8x8 averages) removes what JPEG / 4:2:2 damaged on both sides alike,
   with no knowledge of the card's tables (fits the MS2109 and the MS2130); edge / normalized-correlation matching
   for the kind and pose. Never sharpening (it grows the artifacts). The mirror test grades it against idea 2's
   re-compression on the same pairs; the simpler wins if its numbers hold.

## Not in this plan
- A live hunt through the card: it needs the Leonardo sender, which PLAN-second-pc leaves to the amended PLAN-motor.
- The good card beyond step 4's source + the exact backend + one grading run (no separate backend for it).
- Wide maps, the CPU mode, anything of the trackers' own open items.

## Open questions for the planner to bring to the user
1. The order against PLAN-utility (step 3 against utility step 7) and against PLAN-motor.
2. The ms a tick margin the card backend may cost.
3. Whether the second PC's game graphics settings match `.claude/rules/perception.md` (they must; PLAN-second-pc's
   setup says so).
4. Which footage the user records through the card for step 7, and whether the mirrored-display pairing is usable.

## Session prompts
**The planner (Fable, max), after PLAN-second-pc's P1:** "Read PLAN-card-perception.md (a layout of 2026-11-30) and
PLAN-second-pc.md with P1's findings. Prototype before you write: fit `card()` on P1's grabs (step 1's gate), run
today's perception on simulated footage of two bank captures (step 2's table, a first cut), prototype the
card-matched comparison on one capture (its loss and ms), and check the mirrored-display pairing if the card is
here. Then rewrite this plan with measured gates, stop rules and one executor prompt a step; status PROPOSED. Build
nothing in maplebrain/. Ask the user the open questions."

**The MJPEG prototype (Fable, max; before the planner above, on the MS2109 the user has now):**
```
Read PLAN-card-perception.md (the layout and "Ideas to measure" 1-4), PLAN-second-pc.md (P1, stop rule 1) and
.claude/rules/perception.md. Your job: find out, by prototype and numbers, whether today's perception design runs on
the user's MS2109 (USB 345F:2109) through its 1080p MJPEG stream - and which comparison makes it work. Build nothing
in maplebrain/: prototypes in tools/hw/, outputs in F:\dev\maple-corpus\work\card-mjpeg\ (its own folder).

The design under test (agreed with the user 2026-11-30): the method stays - scene model -> the expected frame ->
subtraction -> the unexplained blobs -> the fit tries every kind / pose / facing of the map's mobs -> the best
explanation wins -> the trackers unchanged. Only the comparison changes, mostly on brightness, colour as a coarse
check, edges counted per 8x8 block. Two comparisons to grade against each other:
  A. FILTER BOTH SIDES (idea 4): the frame and the expected scene + candidate sprites through the same filter
     (range / black-point calibration, then a blur - Gaussian or 2x2..8x8 averages); never sharpening.
  B. RE-COMPRESS (idea 2): the expected frame + candidates JPEG-encoded with the quantization tables of the frame
     that came in, on its 8x8 grid, then compared.
Plus the bands (idea 1) as an optional mask: graded with and without.

1. The mirror setup (the user supplies it; ask for it first): this PC's graphics output -> HDMI -> the MS2109,
   Windows duplicating the display. Check before anything: the desktop is 1920x1080 on the card's side, the game's
   client area is 1366x768 native and 1:1 in the card's frame (find its offset), the graphics settings as the rules.
   Changing the desktop must not break the log's "1366x768 native (no resize)": if it does, stop and ask.
2. The card measured (P1 for this card): frames a second actually delivered at 1920x1080 MJPEG (and YUY2 at its 10),
   over 10 minutes: gaps p50 / p99 / max, repeats; whether the MJPEG quantization tables change frame to frame
   (read them from the raw packets - ffmpeg -c:v copy or dshow raw); the decode cost per frame (CPU, nvjpeg).
   Stop rule 1 of PLAN-second-pc applies: report it, the user decides whether to go on.
3. The pairs: the user plays a few minutes on a map the bank holds (Ant Tunnel IV, the assassin; nothing is sent to
   the game) while dxcam and the card grab the same moments. Pair each card frame with its dxcam frame by content
   (the card is late by its delay: measure it, it is P4's first number). Keep the pairs.
4. The residual: on the pairs, the card's frame against the exact frame passed through A and through B - per pixel
   brightness / colour error, p50 / p99 / max, flat areas vs edges; how much of B's residual is the card's encoder
   against ours.
5. Background subtraction: on pairs with nothing new (or the scene model's own expected frame), the share of pixels
   falsely "not background" under A and B, against today's on the exact frame. On pairs with mobs, how far the
   unexplained blob spreads past the exact one.
6. The fit and what the tracker needs (the decisive table), A vs B vs the exact frame, on the same pairs, graded
   against the exact run (and by-eye labels where the exact run is unsure): mobs found / false; feet error in px
   (the graph's stand tolerance is 3 px: p50 / p90 / max); kind right on the look-alikes (Horny / Zombie Mushroom);
   die / hit pose and its time at the card's real frame rate; facing; the HP meter's green share; the evidence
   ("the scene shows here") agreement per pixel and per block. Then the other readers, short: HUD numbers, hotkey
   slots, our tag and players' tags, drops, the minimap dot, the Lie Detector's window if one is on the bank's frames.
7. Cost: ms a tick for A and B on 60 a second of simulated footage (never judge speed on the card's rate).

Then write in PLAN-card-perception.md, "Findings": the numbers of 2-7, A against B, the bands' effect, and one line
per reader - holds / degraded (by how much) / broken. End with a recommendation in one paragraph: the MS2109 as a
backend (with A or B), or a test card only (wait for the MS2130 / a 4:4:4 card), and what that changes in the steps.
Rules: measure before you conclude, no workaround for a missed number (it is a finding), one GPU job at a time while
a speed number is measured, ask the user game questions directly. Report in plain technical English.
```

**An executor (Opus), per step, after the user's OK:** written by the planner (or the plan manager) when the plan is
approved.

## Findings
(none yet)

## Status
PROPOSED as a layout 2026-11-30. Waits on PLAN-second-pc's P1 (and P4 for step 4), then the planner session.
