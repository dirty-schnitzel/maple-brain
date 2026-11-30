# PLAN-card-perception - PROPOSED 2026-11-30

A second perception, for the second PC's picture as the HDMI card delivers it (1920x1080 MJPEG, 60 a second). It
runs beside today's Perceiver and fills the same facts, so the tracker, the utility brain and the motor do not know
which one ran. **Nothing built in `maplebrain/`.** Prototypes: `tools/perc/card/` (each tool's docstring says what
it measures). Outputs: `F:\dev\maple-corpus\work\second-pc\20261130_card_plan\`. Footage: `...\second-pc\
20261129_card_mjpeg_2\card.mkv` (23,994 frames, a beginner on A Split Road, The Field West of Amherst, Amherst).

## The user's answers (2026-11-30)
The challenge = the Classic World work: the assassin's jump shot on Ant Tunnel IV style maps. The client is based on
Classic World: its files only. The Lie Detector is in, "treat LDs similarly to CW". Drops are in.

## What was measured (every number: a tool in `tools/perc/card/`)
1. **The client is Classic World's on screen.** HUD, quick slots, minimap and quest helper sit where
   `perception/hud.py` has them; today's HUD reader and own-tag finder work on it unchanged (7, 8). The prompt's
   "not Classic World's" was wrong.
2. **Decode** (`exp_decode.py`, 300 frames): the whole frame grey 5.73 ms; **the window's blocks only, grey, 6
   threads: 1.98 ms** (p95 2.20; the marker scan 0.47 is in it), byte for byte the whole decode's pixels (210
   checks). A restart marker after every 16x8 block makes each block decodable alone. Upload to the GPU 0.2 ms. A
   small colour crop (the HUD strip) ~0.4 ms more.
3. **The brightness** (`exp_cam.py`, `exp_kernel.py`): the card's Y of a Classic World colour =
   `0.0705 B + 0.7090 G + 0.2141 R + 6.23` (541,257 block means, residual 1.6 levels RMS; BT.601's weights: 8.0),
   then **a fixed 3x3 filter**: centre 1.195, left / right -0.115, up / down +0.12, corners -0.05 (sharpens
   sideways, softens up and down; its source - card or second PC - not known). Still scenery against the scene
   model with both: 97.6 % within 16 levels, 99.5 % within 24 (without the filter 95.4 / 98.7). One tolerance or one
   per pixel (`exp_tol.py`): false 3x3 cores a frame at one tolerance of 20: 10 px (p95 75); at 8 + 0.15 x the
   block's range: 8 (p95 103). **One tolerance.**
4. **The camera** (`exp_track.py`): today's `SceneCamera`, code unchanged, on a grey copy of the scene model
   (`cardscene.grey_scene`: every stored picture converted, written to all three channels) and the Y plane three
   times: **found on 6,000 of 6,000 consecutive frames** (two maps), landmarks matching 0.77-0.84 at tolerance 16,
   the best wrong offset <= 0.37 (natively ~0.02: so `min_share` 0.45, not 0.2); its offset the best one in 600 of
   600 checks. Simulated Ant Tunnel IV: the native camera on 300 of 300 frames. ms: camera 0.8, expected 0.9, D 0.55.
5. **The simulated card** (`sim.py`: a native frame -> brightness -> filter -> the card's JPEG table): scenery error
   mean 4.4 levels where the real card has 5.1, a found mob's pixels 95 % SEEN where the real card's are 77 %. It is
   for development on the bank's labelled captures; **no gate passes on it.**
6. **Mobs** (`cardperc.py`; design below). Simulated card, Ant Tunnel IV, the bank's 300 by-eye frames (1,547 mobs,
   old graphics settings, chat open), beside today's fit on the same frames as captured:

   | Class (n) | card: found | fit, native |
   |---|---|---|
   | clear (917) | **91.6 %** | 96.8 % |
   | our body over it (227) / an effect over it (177) | 45.8 % / 48.6 % | 85.5 % / 86.4 % |
   | scenery over it (51) / at the screen's edge (60) | 78.4 % / 40.0 % | 98.0 % / 93.3 % |
   | fading (133) | 1.5 % | 91.7 % |

   The kind right on 99.3 % of the found. False mobs 14 on 300 frames. Why the covered ones are lost
   (`dbg_miss.py`): at the true pose and place the card sees as much as the fit does (40 % SEEN against 39 %), but
   in brightness a flat surface matches half a sprite by chance (an open settings window: 45-54 %, 9 false mobs at
   a 45 % rule), so the rule asks 60 % where the exact-colour fit asks 60 pixels. A rule on purely seen textured
   cells was tried: +3 points on the covered, +9 false - not taken. **Real card, by eye:** 11 of 11 mobs on 2 frames; of 77 found on
   30 frames 56 are mobs and 21 sit on portals' light (`mobs_card\sheet_found.png`) - nothing else false.
   ms, untuned: 5.5 (84 poses) - 8.0 (stage 1 1.5-3.0, stage 2 2.8-3.6: it tries 84-138 boxes for ~5 mobs).
7. **Us** (`exp_ui.py`): `selfpos.find_self` unchanged on the Y plane, the template cut from card frames: score
   median 0.96, at or over 0.66 on 92.1 % of 600 frames, anything else on the screen <= 0.45.
8. **HUD:** `hud.HudText.read` unchanged on the colour picture with the probe's colour matrix undone: HP on 396,
   MP 397, EXP 397 of 399 frames, no value that jumped and came back; as decoded (no colour fix) HP on 72.
9. **Lie Detector** (`exp_ld.py`): `LieDetector.score` unchanged on the bank's two real ones through the simulated
   card: 247 of 247 frames at 0.758 (native 0.848; the bar is 0.75), frames without one <= 0.46.
10. **Drops** (`exp_drops.py`, real card): small unexplained blobs still at their map place 0.5 s later, 36 on 40
    frame pairs (`drops\drops_sheet.png`): ~9 drops; the rest the cursor 4, an NPC 4, a breakable box 8, portals 3,
    mobs the finder missed 4, texts 3, us 1 - all things whose place or look is known.

## Design
```
card frame (JPEG bytes, arrival time) -> the window's Y plane (6 threads) -> GPU
  -> camera (SceneCamera on the grey scene) -> E = expected brightness through the 3x3 filter, valid
  -> mobs (2 stages) | D's patches | drops          CPU threads: our tag (Y), HUD (colour crop), Lie Detector (Y)
  -> FrameFacts + an evidence object  ->  track/ (unchanged)
```
- **The seam** = `FrameFacts` + `track/evidence.Gpu`. `Gpu` reads `fitter._last` (frame, camera, expected, valid):
  the card perception hands it its own four (Y and E as three equal channels) and `Gpu` runs unchanged.
- **Shared code is called, never edited:** `Scene`, `SceneCamera`, `Scene.diff`, `find_self`, `HudText`,
  `LieDetector`, the Fitter's foothold layers and front planes. New code lives in `maplebrain/card/`.
- **Mobs.** Stage 1, like the camera's landmarks: per pose 48 flat inner points; a place (the pose's centre, even
  pixels) is tried where a 24 px box is half unexplained; candidates = local maxima with >= 55 % of the points
  showing the sprite's brightness. Stage 1b: the exact place within 3 px on flat + sharp points. Stage 2: today's
  SEEN / ABSENT / COVERED per inner pixel in brightness (tolerances 24 / 20, informative = sprite 40 levels off the
  scene), opacity 1; a mob = 60 SEEN pixels, SEEN >= 60 %, ABSENT <= 15 %; greedy, SEEN pixels taken. Portals,
  NPCs and reactors (map data) are not valid.
- **Colour** only for the HUD strip, off the fast path. Look-alike kinds may be named wrong
  (`...\20261130_quality_probe\recolours\table.txt`).

| Fact | Card | An empty one: its reader |
|---|---|---|
| `t` | arrival time - the path's delay (PLAN-second-pc P4; 0 until measured) | - |
| `scene_cam`, `scene_share`, `patches` | filled | - |
| `fit` (type, pose, facing, feet, n_seen, shares; opacity 1, tint "") | lower quality: table 6 | - |
| `tag`, `tag_look`, `hp`, `mp`, `exp_points`, `lie` | filled (7-9) | - |
| `drops` (feet, box, foothold, kind rest; item None) | lower quality | `track/drops.py`: a drop without a name |
| `tags` (other players) | [] | `players.py` tracks nobody; `mobs.py` names no player's cover |
| `slots` | {} | `us.py`: "not read", no slot events; potion counts unknown |
| `meters` | None | the mob record's `hp` None; a death's credit from the hit windows alone |
| `dot`, `map_pos`, `platform`, `rope` | None: the map is told at the start, the first camera is a whole-map search | not read by `track/` |
| `movers`, `clouds`, `fit_hints` | None / [] - such maps are refused | not read on other maps |

## Steps (one executor session each; Opus; branch `card-build` off `tracker-build`)
| # | Builds | Gate (labels by eye on CARD frames; numbers proposed for the user's OK) |
|---|---|---|
| 1 | `card/source.py` (a recording's frames; live: the card's raw MJPEG + arrival times), `card/decode.py`, the window's place found by itself, `tools/perc/card/calibrate.py` (brightness, filter, colour matrix from 100 frames). **Label set C1** on footage A: 60 frames - every mob (kind, clear / covered), our feet, drops; 100 HUD values | decode = the whole decode on 1,000 frames; <= 2.5 ms p50, 3.0 p95; live 10 min: 60 a second, no gap over 34 ms; the calibration of footage A within 0.01 per weight and 0.03 per filter value of measurement 3, else it is re-fitted and said; the window's place = by eye on 3 recordings |
| 2 | `card/scene.py`, `card/perceiver.py`: camera, E, valid, D, the evidence, our tag, HUD, Lie Detector (its own bar in config) | camera found on >= 99.9 % of footage A's frames, = C1's place on 60 of 60; our feet known on >= 95 % of frames with us in view, no jump over 30 px in a frame; HUD >= 99 % read, 0 wrong of 100; every Lie Detector frame of footage B over the bar, the best frame without one >= 0.15 under it |
| 3 | `card/mobs.py` | **a late mob:** a clear mob found on >= 90 % of its frames, and within 0.1 s of coming into clear view (p90); **a swing at air:** false mobs <= 2 per 100 frames, none in the same place on 30 frames in a row; the kind right >= 99 % outside the look-alike table; <= 5.0 ms p50 |
| 4 | `card/drops.py`: unexplained blobs of a drop's size resting on a foothold for 1 s, after mobs, us, the cursor, NPCs, reactors, portals and the message lines are taken out | a resting drop in the facts within 1.5 s of landing >= 90 % (n >= 40); false drops lasting 1 s <= 1 a minute. Missed twice: stop rule 1 - drops leave version 1 only on the user's word |
| 5 | `card` wired to `track/` (shadow: nothing pressed), a `replay` over a card recording -> a kept replay in its own folder, `serve --card --observe` | the tracker on footage A: mobs found (its own measure) >= 90 %, **a jittery walk:** our feet p95 step <= 12 px a frame; **a lost place:** blind stretches over 0.5 s: 0 on a clean map; **speed:** decode + perception <= 11 ms p50 / 13 p95, + tracker <= 2, leaving >= 2 for the brain inside 16.7; pytest of `card` green, today's tests and bot speed untouched |

## Stop rules
1. A gate missed after two tries: stop with the numbers and a picture sheet of the cases - no workaround.
2. A step would need shared code to behave differently (anything outside `maplebrain/card/`): stop and ask.
3. No gate passes on simulated frames. No footage A: steps 1-5 stop at "built, measured on card.mkv, gate open".
4. The speed gate missed by over 2 ms after the listed cuts (fewer boxes in stage 2, CUDA graphs as fit.py): stop.
5. A new kept replay goes into its own folder; card.mkv and the bank are read only.

## Inputs from PLAN-second-pc (not edited here)
- **P4, the frame delay:** `FrameFacts.t` subtracts it. Until it arrives the delay is 0 and no gate here times an
  event against a key. **P1, the colour bars:** should give measurement 3's weights and filter; if not, step 1's
  calibration tool is run on them - no code changes.

## Not in this plan (one line each)
Fading and tinted mobs (found only once opaque). Moving scenery and weather clouds (those maps refused). The mobs'
HP meters. Other players' tags. The hotkey reader. The minimap (which map, a place without our tag). Windows over
the world other than the Lie Detector. Wide maps. The events' fine timing (needs P4). Sending keys (PLAN-motor).

## Footage asked of the user (through the card, recorded exactly as card_mjpeg_2 was)
- **A, `card-assassin`:** 10 minutes of your normal assassin farming on the challenge server, on the map the
  challenge will be played on; graphics settings as `.claude/rules/perception.md`, chat minimized, minimap open,
  the window not moved. In it: 20 s standing still at the start, loot picked up, a rope climbed, 2 potions, one
  walk out of the map and back.
- **B, `card-ld`:** each Lie Detector kind the challenge server can raise, twice, 30 s around each - if it can be
  raised on demand. Without B, step 2's Lie Detector gate stays open (stop rule 3).

## Open questions for the user
1. The gate numbers of steps 2-5 (90 % / 0.1 s / 2 per 100 frames / 95 % / 11 ms): OK, or others?
2. Half-covered mobs are found on about half their frames (table 6); the tracker's cover rule keeps them. Accepted
   for version 1, or is a rule for them part of step 3?
3. `slots` and `tags` empty in version 1 (no potion counts, other players not tracked): accepted?

## Session prompts
```text
Execute PLAN-card-perception.md step N (card-build; N = 1..5). Read the plan, HANDOFF.md's START HERE,
.claude/rules/perception.md and the docstrings of tools/perc/card/ (the prototypes are the reference; their numbers
are the plan's measurements). Build only step N's files under maplebrain/card/ and its tests; call shared code,
never edit it. Measure the step's gate on card footage against label set C1; report the numbers beside the plan's.
A gate missed, or anything outside maplebrain/card/ that would have to change: stop with the numbers (stop rules).
```

## Status
PROPOSED. Nothing built. Next on the user's OK: footage A (and B), then step 1.
