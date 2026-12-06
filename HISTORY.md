# maplebrain - history (moved out of HANDOFF.md on 2026-11-08, verbatim, original order)
Old sessions, the old brain (v1), superseded plans and the old reference sections. Nothing here is the
current state: HANDOFF.md is. "below / above" pointers inside refer to the old HANDOFF layout.
Names: since 2026-12-06 the package is `neuro/` (`python -m neuro`) and the repo `C:\Users\Yoav\dev\neuro`; the
entries below keep the names of their time, `maplebrain` and `maple-work` - grep for both when searching.
A second block - HANDOFF.md as it stood on 2026-11-21, when it was split into CLAUDE.md, .claude/rules/ and a
small HANDOFF.md (see claude_architecture.md) - is at the end of this file: search "HANDOFF.md as it stood on
2026-11-21". Later wrap-ups add finished work after it, newest last.

## (old HANDOFF title line)
# maplebrain — session handoff (updated 2026-11-08 late: NEXT SESSION = "START HERE NEXT SESSION: accuracy + speed" below - attack per press is DONE + live (the user: "the most significant change in bot behavior since start"), speed regression test in place; earlier 2026-11-08: attack per press plan; 2026-11-07: map recognition measures the minimap window; session 23 (2026-11-05): M2 combat LIVE 14.3 kills/min (the user: "SERIOUSLY impressive"), brain v2 restructured into brain/v2/ parts, hold-until-death + re-press committed, NOT live-tested - see 'START HERE NEXT SESSION' in 'Session 23'; session 22: M1 movement DONE (camshift + selfstate, moves + Travel + sim + `goto`, live 80 % first try, the user: natural), stalls fixed (14.4 fps); NEXT = M2 Hunt skill - see 'START HERE: M2'; session 21: BRAIN-V2 started - key logger, farming example, KeyDriver; session 20: look-alike maps by name; session 19: tracker + `--tracker` shim; session 18: GPU detection `--gpu`; session 17: game data from the client files)

## Session 23 (2026-11-05, branch `brain-v2`): M2 Hunt skill, COMBAT ONLY (the user: "start m2, focus on combat only")
Live since then (results further down this section). No loot, no patrol (M3), no buff.
- **Reach from the client data:** `tools/cwdata/export.ps1` now also exports `Character\Afterimage` (attack boxes per
  weapon type: lt/rb per stance) + `Skill\{000,100,..}.img` (pack `Packs\Skill_00000.ms`); `assets build` writes
  `assets/mcw/attacks.json`. **Spear and polearm have the SAME boxes** (both weapons: stabT1/T2, swingT2, swingP1/P2;
  checked on items 1432000/1/1442000/1). `brain/reach.py`: sure = where every stance's box overlaps the mob's body
  (mob.json lt/rb), maybe = any stance. Spear vs Bubbling: **sure 27..137 px in front, maybe -2..159** (dy -33..39).
  A swing can't hit closer than ~50 px with the swing stances; stabs reach in to ~24.
- **Offline check on the farming recording** (`tools/combat/reach.py RUN`, screen px on both sides = no camera error):
  hit share 0.7-0.9 for mobs 0..140 px in front, 0.57 at 140-160, ~0.3 past 160 -> agrees with the data.
  Press -> the tracker shows `hit` ~0.6 s later (peak 0.5-0.7) -> `SWING_LAND_S` 0.45 = the prediction horizon.
  The user's swing gaps: p25 0.77, median 1.16 s; 15 % quick re-taps (0.17-0.19 s); taps median 0.13 s.
- **`brain/brain_v2.py` BrainV2** (from scratch; `step(now, obs, s, driver)` presses keys itself like Travel):
  reflexes (HP/MP potions, HP stop, plain attack `c` when MP < `combat.skill_mp` and no MP potions);
  target every ~0.3 s = cheapest by seconds (same platform: walk to the standoff; other platforms:
  `NavMap.route(..., with_cost=True)`), -0.25 s per crowd mob, +1.5 s if someone else is hitting it, failed trips
  skip that platform 5-8 s, keep the current target unless 0.5 s cheaper; LOCAL: walk toward (never away), let go at
  a standoff picked per target inside the sure reach, turn with a short tap, max 2 turns per 2.5 s;
  **WHEN TO HIT: tap attack if a live mob's predicted x (vx x 0.45 s) is in front within [maybe.lo+4, sure.hi-4] and
  sure dy** - also while walking and while travelling (walk / approach phases); never at nothing / dying / tentative;
  next swing after 0.72-1.05 s (10 % quick re-tap 0.18-0.3). Elsewhere -> Travel (M1). Nothing tracked -> roam to a
  spawn platform weighted by spawns, linger 1-3.5 s (placeholder until M3). Trips start on ground OR rope (sim: hung
  on a rope top forever before). Kills by LAST HIT (dying <= 1 s after a swing that had it in front);
  every swing's outcome feeds `reach.learned()` (hit share per 30 px band) - logged, not acted on yet.
- **`runtime/hunt_v2.py`** = the v2 loop; `run`/`serve` `--brain v2 [--weapon spear|poleArm]` (implies --gpu; v1 stays
  the default). Ticks: timings.self / held / v2 (mode, target, cost, standoff, facing, travel), brain_ms. End of hunt:
  kills/min, swings per kill, turns, reach check + learned bands.
- **Tests** `tests/test_brain_v2.py` (17): reach numbers, strike rule (in reach / out / predicted / behind -> turn /
  never at nothing / cycle / plain attack), potions + HP stop, targets, last-hit kills, a 90 s hunt in the movement sim
  on Line 1 with fake Bubblings (3 hits, respawn). Sim 3 min x 8 seeds: **10-16 kills/min, 3.2-4.0 swings/kill,
  pendulums 0-4 per 3 min** (the user ~8.5). The sim has no knockback / other players: live will be lower.
- **WHEN TO HIT vs the user** (`tools/combat/agree.py RUN`, needs PYTHONPATH=.): of the user's 459 swings the rule
  fires within 0.35 s on 64 %; of the rule's firings the user swung on 73 %. The user's other swings: early at
  137-200 px (46), no live mob on our level (41), own tag hidden (38), nearest behind (25) - by design.
- **The user's idea (NOT built, the user: "do not implement yet"): lag calibration.** Agreed approach: not a one-off
  start calibration but measured every tick, free (frame age = now - grab time; key -> screen = walk key down -> our
  x starts moving, running median) in one `Latency` object every skill reads (Move let-go points, swing prediction,
  knockback windows, timeouts); split constants into game (client data) + measured pipeline parts. Costs microseconds
  (no pixels). Lag-dependent constants today: `moves.LAG` 0.1, slide/let-go px, `reach.SWING_LAND_S` 0.45.
- **Live `runs/v2a` + `runs/v2b` (3 min each, Line 1, spear, plain attack - the user's default: MP potions are
  too expensive; skill rotation + buffs later):** v2b 43 kills = **14.3/min** (kills = last hit by OUR weapon only:
  in reach at our swing, dying 0.2-1.0 s later; the user's rule, 2026-11-05), 2.0 swings/kill, 103 trips, 0 failed /
  stuck, no LD; live hits -26..144 px (median 72 = the user's). The user: **"boy brain v2 is SERIOUSLY impressive"**,
  "the run was great". Crash fixed first (v2a started on a ladder: route pricing in the air, `is_rope(None)`).
- **The user's notes after v2b:** (1) LRLR looked fine ("didn't even notice") - **don't overfit** (a pendulum patch
  was reverted, `a7c7185`); (2) **combat timing: the bot stops to think after a hit, esp. when swarmed - a player
  HOLDS the attack key** (swing gaps v2b median 1.02 s, p90 1.62; the weapon can swing again after ~0.6 s);
  (3) **no if-else mess like brain.py** -> restructured (below).
- **Restructure (behaviour-identical: 8 sim seeds x 3 min + agree.py matched the baseline exactly):** `brain_v2.py`
  only wires; parts in `brain/v2/`: `scene.py` (Scene = us + live mobs relative to us, once per tick = M0's
  obs.state; Facing), `ledger.py` (history, last-hit kills, contested, reach outcomes), `reflexes.py`,
  `targeting.py` (score = sum of named terms reach/turn/crowd/others; keep margin), `combat.py` (Weapon state machine
  ready/cooldown; Footwork rule table turn/hold/wait/approach/stand), `trips.py` (Travel holder + roam).
  **Rule for changes: a score term, a table rule, a state, or a parameter with its data source - never a special
  case in `step`.** Per-part tests added (21 in test_brain_v2.py).
- **Hold-to-attack built + 2 rounds of live fixes (the user ran `serve runs2 --brain v2`):**
  `runs/v2/20261105_084017_1` (7.5 min): **125 kills = 16.6/min (best)**, attack held 86-95 % of the time with
  the target 40-120 px in front (v2c 52-80 %), target < 26 px only 4 %. Changes: Weapon holds at once (no tap
  first), keeps holding by the ACTUAL position out to the maybe reach (knockback made the prediction leave the
  reach); Footwork `fight` rule (sure reach -> stand) and no `turn` while the attack is held (the game ignores
  direction keys mid-swing -> the bot thought it turned = face tanking); standoff at the spear's length (sure far
  edge - 12..30); a lost target is re-picked in the same tick; prediction may bring a mob up to us, never past us
  (245 ticks of "behind" at 20-40 px in front); turning = a varied 0.6-0.9 s gap since the last turn (was max 2 per
  2.5 s: ~14 s standing with the target behind). Keep reach halfway (~147) was tried and reverted (sim 12.4 vs 13.7).
  Sim now ignores direction keys mid-swing too. **Ladder stuck (runs/v2/20261105_085115_1, 21 s):** hung on ladder
  778 read at x 787.7 (tag x drifts on ladders) = "air" -> the brain waits to land forever. SelfTracker: off every
  surface + still >= 0.25 s within 16 px of a rope = on it (replay: 508/521 ticks rope).
- **Later the same day (2026-11-05):** pet A/B (`runs/pet0` vs `pet1`, `tools/combat/compare.py`): the pet changes
  nothing measurable (memory note). Ladder stucks fixed twice in SelfTracker (hover next to a ladder = on it; a walk
  key alone held 0.4 s without moving next to a ladder = hanging on it, latched until we move). `run` re-focuses the
  game after loading. Session `runs/v2/20261105_092129_1` (9.6 min, 18.2 kills/min): holds lasted only 0.48 s -
  152/330 cut by "air" (knockback), 80 by trips mid-fight, 3 by a death. **The user: hold the attack key until the
  death animation, release within a human response time** -> Weapon: engaged on one mob, held until it dies / vanishes
  (+ REACT_S 0.18-0.32 s; another mob in reach -> keep holding), or got away (0.3-0.5 s out of keep reach); knockback
  into the air no longer releases (rope does); targeting locked on the engaged mob; the brain finishes a fight
  before any trip. Sim 12.5 vs 13.7 (sim damages the closest mob, not the engaged one, no knockback) - live decides.
  **The user: keep the general attack logic documented in each file; patches are dangerous** -> v2/combat.py's doc
  holds THE ATTACK LOGIC END TO END (reach -> scene -> targeting -> brain -> weapon/footwork -> ledger); every other
  file's header points to it and states its own step. Keep that section true with every change; edit files directly
  (no string-patch scripts - they half-applied twice).
- **Hold-until-death live (`runs/v2/20261105_095316_1`): the user "attack is MUCH worse, not holding".** The key WAS
  held (97 %), but **the game swings on only while the attack is the LAST key pressed** (a held key's repeat stops
  when another key goes down): 0.55 hit reactions/s with the attack last vs 0.03/s after a walk key / tap. Fix: no
  walk keys while the attack is held (footwork `fight`), and any other key mid-hold -> a real let-go + press again
  0.12-0.25 s later (Weapon RE-PRESS; `Hands.stolen`). **The user: careful, Nexon watches for input tampering** ->
  never fake keyboard input (e.g. repeating a key that isn't the last pressed); only patterns a real keyboard + hand
  make. The sim now models the repeat: old code 6.5 kills/min, fixed 12.1. **`dfa25c1` NOT live-tested yet.**
- **Lie Detectors (the user asked 2026-11-05 if Nexon "knows"):** unknown. SendInput events carry the injected flag;
  whether it's used isn't public. LDs also came with no bot running (06:42 today, session 9) -> more like account-level
  suspicion than a live input check. Keep making play human-like; do NOT build anti-cheat evasion (hiding the injected
  flag, hardware input spoofing) - Claude declined that. The ban risk is the user's call.
- **Wrong-way holds + breaks (2026-11-05, NOT live-tested, not committed yet):** live `dfa25c1` sessions ran 12.8-14.9
  kills/min. The user: "stuck pressing space when monsters are BEHIND it". Cause: `Facing` is a belief from the walk keys
  we send; the game drops them mid-swing / in knockback, nothing corrected it (`runs/v2/20261105_101934_3` t=29: mob 54 px
  "in front" untouched 3 s, then a mob 63 px "behind" got hit; t=256: 5.9 s). Fix: no turn until the swing is over
  (SWING_TAIL_S after key-up), no attack press on top of a turn (TURN_SETTLE), and Weapon DRY: DRY_S in reach with no
  reaction in front -> let go, `Facing.doubt`, footwork turns us. Sim: belief wrong 354 s -> 6 s of 942 / 740 s held,
  11.8 -> 14.2 kills/min. Replay of DRY on 5 real runs (~21 min): 5 fires. Holds believed facing right failed 27 %
  vs 9 % left: unexplained. Swing period looks like ~0.81 s live, not SWING_PERIOD's 0.55-0.7 (one hold measured).
  **Breaks** (`brain/v2/breaks.py`, mode BREAK, stats beats / breaks / rest_s): beat = fight over, nothing within 250 px,
  50 %: 0.5-3 s; break = every 2-5 min, 10-40 s uniform, stops on the next rope mid-climb (no mob within 120 px), ground
  only after 20-40 s more (no mob within 350 px, no spawn within 150 px). Sim: 12.2 kills/min over 3 min, 9.1-11.7 over 10 min
  (4 seeds), most breaks on ropes, due-to-start lag 2-292 s: it waits for a rope, doesn't walk to one. If that's too late live,
  add a trip to the nearest rope. Tune the constants at the top of breaks.py.
- **Live `runs/v2/20261105_104455_1` (13.4 min, 13.9 kills/min, dry 2, 4 breaks, 45 beats):** the user: stuck on a ladder at
  the end. Not the breaks: a walk key right after the attack key doesn't move us (swing tail) -> SelfTracker read
  "hanging on the ladder" (next to one), Travel pressed up on the floor 3.3 s until the trip failed. 4 such freezes in the
  3 runs replayed, 0 after the fix (`ATTACK_FREEZE_S`). 2 of the 4 breaks ended in a hit 15-31 px under a ladder's top:
  ROPE_END_PX 30 -> 45. The fix came after that run started; `runs/v2/20261105_105915_2` still has the old tracker.
- **Breaks, round 2 (the user: "pauses with its head bobbing above the ladder, taking dmg"; "taking damage during break =
  break over"):** 45 px wasn't enough: head above the platform, mobs walking by hit it (27 live rope breaks: feet < 50 px
  under the top: 9 of 13 hit; >= 60 px: 1 of 14). Now ROPE_TOP_PX 65 / ROPE_FOOT_PX 35, judged where we come to rest
  (COAST_S); any HP drop ends a beat / break, next break 2-5 min on (stat `rests_hurt`). Short ropes leave only a 6-9 px
  window: watch that breaks still happen (sim OK). **Open, not fixed:** `runs/v2/20261105_120425_5` t=1039: 12.6 s of `up`
  read as rope -12 at its top (x 276, y 75), four trips failed "stuck" until a leap; once in 5 runs.
- **Ladder 778 (the user: "seems to be an issue with this ladder"):** the tag reads +10 px there, past rope_tol 7: every
  climb flipped rope / air, Travel let go of `up`; stopped at y 26, 13 px under platform 65's floor, the "camera may be off"
  floor fallback read that as standing on it: attacks did nothing, head above the platform, mobs hit (`runs/v2/
  20261105_191331_8` t=98, 8 s; `20261105_122553_6` t=414, 21 s). SelfTracker: stays on a rope within HOVER_TOL unless
  moving sideways; no floor fallback when tag + minimap both read below the floor next to a ladder. Replay of the last 7
  runs: ground-below-floor ticks 387 -> 0. Why the tag is +10 on this ladder (map x?) not looked into.
- **Stuck on a cart (2026-11-06, the user: "stuck on one of the carts of the bottom platform"; NOT live-tested, not committed):**
  `runs/v2/20261106_162027_12` t=447 (25 s) and t=798 (24 s): a drop from 273 at x 383-388 landed on the end of cart 275
  (right end 382), read as x 388 y 266: past the footholds = "air", the brain waits to land, Travel's "stuck" can't end
  a trip in the air. Same at the ends of 7, 19, 46, 56 (`20261106_115104_11` t=108: 52 s on 46). At rest the tag's x creeps
  to the minimap's value (383.5 -> 388.1), cause not looked into. SelfTracker: still HOVER_S, no rope, at surface height
  within HOVER_TOL past a platform's end = on that end (`ledge`, x clamped, held until we move). Replay of 108 Line 1 runs:
  every platform-end spell gone. Left: `20261105_124143_7` t=351 (47 s, x 273 y -38, under rope 1's bottom), `20261106_104547_3`
  t=943 (4 s, x 254 y 58): other causes, not looked into. Those still have no way out of "air".
- **Breaks halved (2026-11-06, the user; not live-tested):** BREAK_S 10-40 -> 5-20 s, BEAT_S 0.5-3 -> 0.25-1.5 s. How often they come (BREAK_EVERY_S 2-5 min, BEAT_CHANCE) unchanged.
- **EXP/hour (2026-11-06, v2 only, not committed):** `runtime/exp_meter.py`: total = HUD points now - at the start (the user: never
  a sum of rises; party EXP included), level-up keeps the total and drops the small remainder. Every 5 min the log says session +
  last 5 min EXP/hour; the end of the hunt says total + EXP/hour. Session = one F7-F8 hunt; breaks count as time, focus pauses don't.
  **Mesos: dropped for now, later "items" feature** (the bottom-right "You have gained mesos (+4)" lines are on screen; v2 doesn't loot).
- **All game keys + the serve hotkeys are set in ONE place: `Keys` in config.py (2026-11-07, the user); attack is now `q`** (older commands in this file still say `space`). CLI flags only override; `Keyboard` and `serve` read `cfg.keys`; tests take constants from it; tools reading recordings use `Keys.swing_keys` (attack, plain, `old_attacks`) so old `space` runs still read. Left on purpose: arrows (left/right/up/down double as direction names), lookup tables (SCAN, VK, hud.SLOTS), and the retired standalone `tools/hunt*.py`, `experiment1.py`, `bg_input_test.py`. Not live-tested.
- **START HERE NEXT SESSION:**
  0. Live check of the two items above: are the wrong-way holds gone (`dry` in stats, should be a few per session), do
     the pauses look human?
  1. Live check of `dfa25c1`: `..\auto-maple\.venv\Scripts\python -m maplebrain serve runs\v2 --brain v2` (F7 / F8,
     elevated, `watch` running; the user runs it). The question: does the attack really stay on until the mob dies,
     mobs kept at spear's length, no hesitation? Analyse with `tools/combat/compare.py RUN...` (compare with
     `runs/v2/20261105_092129_1`, 18.2 kills/min = best session so far). `Weapon` stats: holds, held_on, got_away,
     represses. Watch `got_away` (no walking while holding: the bot lets go, steps in, presses again).
  2. Measure SWING_PERIOD live (0.55-0.7 s is a guess): hit reactions during uninterrupted holds.
  3. Remaining pauses: knockback into the air before a press (Weapon presses only on the ground).
  4. Then the A/B vs the old brain (`run ... --gpu --tracker`; `tools/play/kills.py` needs a bot variant), polearm
     (`--weapon poleArm`, same boxes), loot (z bursts), buff `1`, skill rotation (the user: later; plain attack is the
     default, MP potions are too expensive), M3. Lag: the `Latency` idea above, still not built.

## START HERE: M2 (written 2026-11-05, end of session 22)
**ROADMAP (brain-v2; details per milestone in 'BRAIN-V2: THE PLAN' below):**
- [x] **M0 foundation** - key logger + the user's farming example, KeyDriver executor (default), loop stalls fixed.
  Open: `obs.state` (one fixed per-tick record of us + tracks + active skill) - add when M2 needs it.
- [x] **M1 movement** - exact own position, link moves, Travel along NavMap routes, `goto`; live 80 % first try.
- [ ] **M2 Hunt skill (IN PROGRESS, combat live: see 'Session 23')** - WHEN TO HIT: reach per weapon from the client data + learned live (spear now,
  polearm soon); tap attacks while walking; strike only when a live track is in reach; target = cheapest by route
  cost over all tracked mobs (other platforms via Travel); z-burst loot; reflexes (potions, buff `1`, plain attack
  `c` out of MP). New `brain/brain_v2.py` behind `--brain v2`; A/B vs the old brain by kills by last hit.
- [ ] **M3 Patrol** - the hub-and-loops zone plan per map (zones = platforms with spawns, value = spawns x EXP,
  cost = route seconds, loop sized to respawn time; the user's Line 1 loop is the reference); vary every lap;
  15-30 s breaks; replaces the old idle walks.
- [ ] **M4 human timing** - tap / hold / pause distributions from the user's recordings sampled by every skill;
  record the user on 1-2 more maps.
- [ ] **M5 (optional, later) learned execution** - behaviour cloning of movement from the user's recordings with
  the M1 scripts as fallback; combat stays scripted; sim / RL only if BC stalls.
- Then: the old brain retired once v2 wins the A/B; the user merges `brain-v2` into `main`.

**State:** branch `brain-v2` (all committed; `main` = last good, the user merges). Full pytest suite green.
M0 done except `obs.state` (SelfState + tracks cover most of it; add the per-tick record when M2 needs it).
**M1 done** (details: 'M1 step 1' + 'M1 steps 2-4' below): `nav/selfstate.SelfTracker` (exact x/y, ground/rope/air,
vx/vy) on `obs.me_map` (tag + camera from `perception/camshift.PlatformShift`); `brain/moves.py` (one state machine
per link kind, knockback recover, no back-and-forth), `brain/travel.Travel(nav, dst, dst_x)` (`step(now, s,
driver)`, re-plan, blacklist, stuck), `nav/sim.py` + `tools/nav/sim_tour.py` (offline tours, 97 %),
`python -m maplebrain goto OUT [--to P [X]] [--seconds S] --jump shift` (live, implies --gpu). NavMap.arc = jump
landing by height. Live `runs/g4`: 11/11 trips, 80 % moves first try (gate 90 % missed only by mob knockback),
direction flips inside the user's own range. **The user: "very impressed with platforming, looked natural";
watch for left-right-left-right - "looks very botlike" (fixed, keep it that way).**
**Also this session:** loop stalls fixed (LD check on its own thread, throttled wide tag search: 9.5 -> 14.4 fps);
`timings.parts` per perceive part in ticks; `tools/nav/live_check.py RUN`.
**Weapon:** the farming example was with the SPEAR; the user switches to a POLEARM soon (different reach) -> M2 reach
from data + learned live, never a constant.
**LD:** one came 06:42 between runs (no bot running) - gap LDs again; keep `maplebrain watch` running all session.

### First steps for M2 (next session)
1. Read this block, then 'M2 - Hunt skill' below, 'FARMING EXAMPLE', and skim `brain/moves.py` + `brain/travel.py`
   (the Hunt skill reuses Travel to reach targets on other platforms and the Move/Wish/KeyDriver pattern).
2. `git switch brain-v2`; pytest green; `maplebrain watch` running (by the user).
3. Reach data: export the attack boxes (Skill.wz Power Strike `lt/rb`, Character.wz afterimages per weapon type:
   spear stab vs polearm swing) with HaRepacker (`tools/cwdata/export.ps1`) into `assets build`; check offline
   against the farming example's killing distances (median 72 px in front, p90 120, spear) via `tools/play/kills.py`.
4. Then `brain/brain_v2.py` (new file, from scratch): reflexes (LD/HP stop, potions, buff) + Hunt(target) using
   tracks (`obs.mobs`) + SelfState + Travel; `--brain v2` in run/serve; live A/B vs the old brain by kills by last hit.
5. Live runs: the user positions the character and says go; Claude runs them (stop run/serve only, never `watch`).

## BRAIN-V2: THE PLAN (written 2026-11-05, end of session 21)
Branch **`brain-v2`** (from `main` = the merged `perception` work). `main` stays the last good state; the user
merges. The user is unhappy with the old brain (`brain/brain.py`, 1335 lines of timers tuned on one map/weapon) and
gets constant Lie Detectors; the rewrite should **fight + platform + path like the user** (farming example below).

### Decisions (the user, sessions 20-21)
- **Algorithm, not learning, decides WHERE and WHAT:** hunting is a solvable planning problem - zone value = spawns
  x mob EXP / respawn time, travel cost = `NavMap.route` seconds, kill cost = mob HP / our damage, crowding from other
  players' tags. No recording per map. Learning (later, M5) only for HOW keys are pressed (human feel).
- **A completely new file `maplebrain/brain/brain_v2.py`, written from scratch.** Functions may be copied from
  `brain.py`; the old brain is not edited into the new one. Old brain stays selectable until v2 wins an A/B.
- **Emphasis on WHEN TO HIT. Weapon range is variable** (the user now uses a SPEAR; the old zones 42/66/92 px were
  tuned on a sword) -> reach comes from data/measurement, never a constant (see M2).
- Human style = the farming example: tap attacks (~0.13 s) while walking, running jumps, jump+up rope grabs, a hub
  with loops over every platform, a few s per platform, short pauses (median 0.19 s), rare 15-30 s breaks,
  pickup in quick z bursts, MP potion `end`, armor buff `1` every ~4-7 min.
- Safety unchanged: Lie Detector stop + siren, HP stop, potions, focus check; every timing randomised (memory: no
  fixed timings). Kill counting = by LAST HIT (EXP is party-shared).

### Architecture (target)
```
perception (Perceiver + World tracker, --gpu)  ->  obs (+ obs.state, M0)
   -> brain_v2.BrainV2.step(obs) -> Intent {hold: set[str], taps: [(key, secs, after)]}
        reflexes first every tick: LD / HP stop, potions, buff timer, focus
        one active SKILL, an interruptible state machine with a cancel flag:
          Travel(route)   (M1)   walk / jump / drop / fall / grab / climb / exit / leap, re-plan on surprise
          Hunt(target)    (M2)   approach, WHEN TO HIT, tap attacks while moving, loot bursts
          Patrol(zones)   (M3)   the hub-and-loops circuit when nothing worth hunting is tracked
        skills emit events: arrived, failed(link), stuck, target_lost, killed, potions_low
   -> runtime/keys.KeyDriver (thread: hold set + queued taps, human timing; DONE, the default)
```
Runner: `--brain v2` selects BrainV2 (old brain default until the A/B); BrainV2 talks to `KeyDriver` directly
(`hold` / `tap`), not through `LegacyExecutor`.

### M0 - foundation
- [x] key logger for `serve --observe` (keys.jsonl) + `tools/play/{analyze,kills,route}.py`
- [x] the user's farming example recorded + analysed (section below)
- [x] KeyDriver executor, the default (`runtime/keys.py`); the old brain runs on it via LegacyExecutor
- [x] live check of KeyDriver with the old brain (kd1-kd3, 2026-11-05: stalls were perception's, fixed - see M1 step 1)
- [ ] `obs.state`: one fixed per-tick record: us (fine map x/y, platform / rope / air, vx, facing, HP/MP), tracks
  (id, mob, x/y, dx/dy to us, vx, state, unseen, platform), the active skill + its state. Logged in ticks.jsonl.

### M1 step 1 DONE (session 22, 2026-11-05): fine own position - offline on the farming recording
- **Found: the tracker's camera lagged.** `obs.scene_dx` (whole-frame phase correlation) locks onto the parallax
  background: it saw only 0.67 (median, p10 0.44) of the real camera motion -> tag + cam was WORSE than the minimap
  (x vs the rope we hung on p10..p90 -23..+27 px). Mob map positions had the same lag.
- **`perception/camshift.py` `PlatformShift`:** strips under every visible platform surface (tiles are 1:1 with the
  map), matched in the next frame around the PREDICTED shift (last shift x dt ratio: loop stalls of 0.3 s at 150 px/s
  went past a fixed window), of look-alike peaks (repeating tiles) the one nearest the prediction, median. Fallback:
  scene shift (`obs.cam_src` = platforms / scene). ~5.7 ms/frame (12 strips, +-32 px). Config
  `Perception.platform_shift` (on). **`Camera` leash** (`TrackCfg.leash` 24): our feet never > 24 px from the
  minimap's on either axis (bounded error after a missed shift). New `obs.me_map` = tag + cam (exact px).
- **`nav/selfstate.py` `SelfTracker`** -> `SelfState(x, y, src tag/minimap, state ground/rope/air, platform, rope,
  vx, vy)`; on the ground y snaps to the floor; the camera's y may be ~10-15 px off -> the minimap's floor + our exact
  x decides. Tests `test_selfstate.py`, `test_camshift.py`.
- **`tools/nav/selfstate_eval.py RUN`** (replays saved frames; writes RUN/selfstate.jsonl). On
  `runs/play/20261105_000802_1` (7669 frames, every 3rd, 0.13 s apart): x vs rope x -3.2 / +1.9 / +5.4 px (p10/50/90);
  minimap-rope frames we call rope 553/607; ground platform == minimap's 5714/5714; jump-then-up grabs on a rope
  within 1 s 79/94; air episodes 325 (224 after a jump key, 22 drops, 10 off ropes, 69 other = walk-offs, knockback,
  1-frame blips). With +-48 px / 24 strips (8 ms) it was 574/607 - live frames are 3x closer, so +-32 should do.
- **Live (2026-11-05, Line 1, old brain, `run --gpu --tracker`):** `runs/kd1` 3 min: platforms used 1737/1744 frames,
  me_map vs minimap abs median 4.8 px. M0 live check of KeyDriver: no errors, no LD, but still 46 gaps > 0.3 s ->
  NOT the keys: per-part timings (`timings.parts` in ticks, new) in `runs/kd2` showed the Lie Detector check (4
  full-frame matches, 100-500 ms every 0.3 s) and the wide own-tag search (120-155 ms every frame while hidden).
  Fixed: LD on its own thread (answer <= one look late; a new hunt drops the old answer), wide tag search every
  0.25 s while lost (edge search only if last seen near a side). **`runs/kd3` 90 s: 14.4 fps (was 9.5-9.7), gaps >
  0.3 s 3 (1.3 s; was 21 / 10.8 s per 90 s), perceive median 51 / p90 64 ms (was p90 158), me_map vs minimap 3.5
  px.** The user's idea: LD on the GPU - held back (the thread already keeps it off the loop; CPU path works without
  --gpu); do it if CPU contention shows. `tools/nav/live_check.py RUN` = these numbers. M0 KeyDriver check: DONE.
- The user will switch the spear to a POLEARM soon (different reach -> M2 reach from data + learned live).

### M1 steps 2-4 (session 22, 2026-11-05): moves + Travel + sim + `goto` - first live tours
- `brain/moves.py` (link state machines), `brain/travel.py`, `nav/sim.py` (+ SimDriver), `tools/nav/sim_tour.py`,
  `runtime/goto.py` (`python -m maplebrain goto OUT [--to P [X]] [--seconds S] --jump shift`, implies --gpu).
  NavMap.arc: walking-jump landing from the real arc (reach depends on the height), Nav.jump_vx 155 calibrated.
  Sim tour (200 trips, Line 1): 197-198 done, ~96 % of moves first try.
- **Live `runs/g1`:** hub 273 -> 79 in 7.4 s (walk, rope grab, leap, walk_to), all first try.
  **`runs/g2` (3 min tour): 8/10 trips, 50/80 moves first try (62 %).** Causes: (1) Bubblings on the hub knock us
  back (also MISS touches) mid run-up / crouch; (2) a jump tap queued by a failed attempt fired in the next one
  (no up held -> flew past the rope); (3) a drop at a ladder top climbed down the ladder instead (then timeout).
  Fixed (not live-tested yet): knockback -> 'recover' phase + retry, not blamed on the link; Travel cancels queued
  taps between moves (KeyDriver.cancel_taps); drops avoid +-24 px of ropes/ladders at the platform; any move
  reaching its dst by any way = done, an unexpected node fails at once. **The user: "very impressed with
  platforming, looked natural to my eye".** A Lie Detector came at 06:42:34 BETWEEN runs (kd3 ended 06:30, g1
  started 06:44) - again a gap LD.
- **Live `runs/g3` (3 min): 60/76 moves first try (79 %, was 62 %), 8/10 trips.** Left: mob knockback (many
  'knocked' events, HP potions at 46 %); descend pendulum +-25 px around rope x 1960 (the live slide is longer
  than walkDrag says); stuck 15 s ON a ladder top at x -108 (looks like the floor; caught while falling from a drop
  with down still held). Fixed (sim 200/200 trips, 97 %): tight targets lined up in short taps; down released right
  after the drop's jump; holding a walk key 0.4 s without moving at a ladder end -> hop off sideways.
- **The user (g3): "platforming looks very good", BUT "left-right-left-right incidents ... especially above the
  ladder - this looks very botlike".** -> no back-and-forth anywhere: walk_to turns round at most once, then 1-2
  short taps and close enough = arrived; descend like a player: walk at the ladder and press down while passing
  over it (down stops + catches), missed -> a tap or two, down again (max 3). Sim 200/200, descend 10/10.
- **Live `runs/g4` (3 min): 11/11 trips done, 45/56 moves first try (80 %).** Back-and-forth by numbers
  (direction flips of the held walk key; pendulum = 3+ flips in 2.5 s): g2 11, g3 8, **g4 3** pendulums per 3 min,
  flips 19 -> 10/min. The user's own farming: 19 flips/min, ~8.5 pendulums per 3 min (turning to fight) - g4 is
  inside the human range; its 3 were jump run-up retries ~1 s apart after knockbacks. Failures: mostly 'knocked'
  (mobs) + a few landings elsewhere (296 / -12 / -5 / 111 / 79 / 93: re-planned fine).
- **M1 gate (>= 90 % first try live) not met, 80 %; the gap is mob knockback on a busy map** -> M2 (the hunt
  attacks what's in the way) is the fix, not more movement tuning. Next: M2.
- Known open points (movement): falls in the sim 26/37 (air momentum after walking off an edge unknown - measure
  live); landings elsewhere are re-planned fine; ladders hide our tag sometimes (minimap fallback works).

### M1 - movement skills (DONE, session 22 - the original plan, kept for reference)
Existing pieces: `nav/navmap.py` (platforms, ropes, links walk/fall/drop/jump/grab/descend/exit/let_go/leap,
`route(src, pos, dst, dst_x)` = Dijkstra in seconds, `landing()`, `step_ahead`, `rope_at`, `platform_at`);
`nav/localize.py` (minimap dot -> map x/y, 16 px coarse -> `obs.map_pos / platform / rope`);
`perception/world.py` `Camera` (map = screen + C every frame -> `obs.cam`); Physics.img constants in `config.Nav`
(walk 125 px/s, jump 555, gravity 2000; jump_height 70, jump_reach 85, rope_grab 80, climb 125 px/s, rope_leap
110). **The old brain never used ropes or `route()`** - Travel is new code. Steps:
1. **Fine own position:** `me_map = obs.me (screen feet from our name tag) + obs.cam` (exact px), the minimap as
   the absolute check; platform via `platform_at`; state ground / air (off every surface, or moving vertically) /
   rope (at a rope's x within top..bottom, no surface under). Watch: our tag is hidden on some ladders (runs/prec1:
   me = None on the ladder platform) -> fall back to the minimap + the rope's x. Verify OFFLINE first on
   `runs/play/20261105_000802_1` (the user's ropes and jumps): error vs the minimap, platform agreeing with
   `obs.platform`, rope/air states where the user was on ropes / jumping (keys.jsonl says when).
2. **Link executors** (a small state machine each, closed loop on the fine position, randomised timing):
   walk_to(x, tol) (hold left/right, let go a random few px early - momentum; overshoot is fine);
   jump (running jump: shift tapped while the walk key is held; take-off point random inside [lo, hi]);
   drop (down held + shift tap); fall (walk off the end); grab (running jump, then hold up once in the air near
   the rope's x - the user's `up while left+shift`); climb (hold up/down to a y); exit (up at the top);
   let_go / leap (jump sideways off the rope: shift + left/right). Expected time per link from the physics;
   slower than ~2x expected = failed.
3. **Travel(route):** `route()` -> links, executed one by one; after each landing compare our platform with the
   link's dst: same -> next link, other -> re-plan from where we are; a link failing twice -> blacklisted for the
   hunt (and logged: navmap fixes). No progress ~1.5 s -> event `stuck`.
4. **Test harness:** `python -m maplebrain goto PLATFORM [X]` (or a serve hotkey) = travel there and stop; a "tour"
   of random goals over the map logging per link kind: success rate, time vs expected, re-plans. Unit tests on
   the real Line 1 map.json (a route between every pair of platforms; link state machines on a fake clock with
   scripted positions - like tests/test_keys.py).
5. **Gate:** a 3-min live tour on Line 1: >= 90 % of links succeed first try, never stuck > 3 s, no LD; the user
   watches it once ("looks human?").

### M2 - Hunt skill (WHEN TO HIT first)
- **Reach per weapon / skill, not a constant:** (a) from the client data: the attack skill's `lt/rb` box (Skill.wz:
  Power Strike, the basic attack per weapon type - spear/polearm vs sword) - export it in `assets build`;
  (b) learned live: (dx, dy) of every swing whose target then showed `hit` / `dying` in the tracker -> a reach
  estimate per weapon; disagreement with (a) logged. The user may switch weapons: re-learn when misses pile up.
  (The farming example killed at a median 72 px in front, p90 120 - WITH THE SPEAR, the user confirmed 2026-11-05.)
- **Strike rule:** tap attack when a live (not dying) track's predicted position (its vx x (reaction + swing
  delay)) is inside the reach box in front; face it first; tap again only after the swing landed (hit seen) or
  its time passed; never swing at nothing. Hits-to-kill per mob learned (HP / damage) -> no wasted swings / MP.
- Approach while attacking (taps while walking, like the user); keep enough distance that the mob doesn't touch
  us (Bubblings walk into us: the old "too close -> step back" fired in 38 of 42 fights); platform edges from the
  navmap (never walk off mid-fight unless that's the plan).
- Target choice: nearest by route cost over ALL tracked live mobs (other platforms too); skip dying ones / ones
  being finished by others; prefer platforms with several mobs; switch only with a margin.
- Loot: after our kill, a z burst (2-3 taps ~0.1 s apart) when the drop is within pickup reach; walk-pickup later.
- Reflexes: MP potion `end` at the threshold, HP potion, armor buff `1` on a varied ~4-7 min timer, plain attack
  `c` when out of MP.
- A/B vs the old brain by kills by last hit (`tools/play/kills.py` needs a bot-run variant using ticks' actions).

### M3 - Patrol: the hub-and-loops zone plan (per map, computed at F7)
Zones = platforms (or stretches) with spawns; value = spawns x EXP (x mobRate); cost = `route()` seconds; the loop
= a small orienteering problem over the zones, sized to the respawn time (measure respawn with the tracker: death
-> new mob at that spawn). The user's loop is the Line 1 reference: hub 273, ground 244, east 79-56-65, north-east
33-7-46-111, west 19-25-93 (rare). Live overrides: a tracked mob cheaper than the next zone -> Hunt; other
players in a zone -> lower its value; a bandit over hunts re-weights zones. Vary every lap (order, take-off
points, a skipped zone) - no two laps alike. Breaks of 15-30 s now and then, idle micro-moves. Leash in map
coordinates. Replaces `_spawn_way` (and its ping-pong).

### M4 - human timing from the farming example
Tap / hold / pause distributions from `runs/play/20261105_000802_1` (attack tap 0.13 s median, jump 0.17, z 0.09,
walk holds 0.5-0.6 s median with a long tail, pauses 0.19 s median) sampled by the skills; record the user on
1-2 more maps when useful.

### M5 (later, optional) - learned execution
Behaviour cloning of movement (state + waypoint + recent keys -> keys held) from the user's recordings, with the
M1 scripts as the fallback when it makes no progress; combat stays scripted. Sim / RL only if BC stalls. A local
LLM planner (town trips etc.) = idea level only.

## Older start-here (sessions 11-13, background only): (session 13: loot off + idle LD watch in serve, 884 tests - see 'Session 13'; session 12: map recognised on F7, 806 tests - see 'Session 12'; end of session 11, 774 tests green; session 10: out-of-MP plain attack; **session 11: jump & drop groundwork, see below**)
**The user's goal: TARGETING ACCURACY and KILL RATE** (Perion Street Corner = benchmark, packed with fast bots).
Loot (needs a proper rework, the user's own topic) and the own name tag come after. **2026-11-03: the user removed
their pet (while it was summoned, targeting got drastically worse) and re-added loot-by-sight** - code defaults still
off: runs need `--loot --loot-sight` (`--loot-sight` alone is ignored). See the suspected loot bug below.
**Jumping work continues in its own session: read 'Jumping work: START HERE' below** (live on the Rain-Forest).

## Session 21 (2026-11-04, branch `brain-v2`) - BRAIN REWRITE, step -1: record + analyse the user's play
`perception` merged into `main` (ff, `62cdf35`); `brain-v2` branched from `main`. **Plan agreed:** scripted
navigation (zone loop computed per map from NavMap + spawns, targets by route cost from the tracker) + learned /
statistical human timing for the keys; new executor (a SET of held keys, non-blocking - today's holds ONE key and
Tap blocks the loop); new brain in its own package behind `--brain v2`, old brain stays default until v2 wins an A/B.
Milestones: M0 executor + obs.state + key recording -> M1 movement skills (walk/jump/drop/rope, finer own position)
-> M2 hunt skill -> M3 zone loop + rests -> M4 humanizer from the user's stats, then behaviour cloning.
**Step -1 (the user's call): record the user farming + keys, analyse before designing.**
- Built: `maplebrain/runtime/keylog.py` `KeyLogger` (WH_KEYBOARD_LL hook on its own thread) -> `RUN/keys.jsonl`
  `{"t", "key", "down"}` (+`inj` injected, +`lag` ms >= 5), t = the ticks' obs.t clock; transitions only, downs only
  while the game is focused, ups always; started only in `serve --observe` hunts (F7..F8). Tests `test_keylog.py`.
- Done: the user recorded 18.5 min on Line 1 (see 'FARMING EXAMPLE'). Record more with
  `serve runs\play --attack space --jump shift --pickup z --observe --gpu --tracker --frames` (elevated console,
  `watch` running); analyse with `tools/play/analyze.py RUN`, `kills.py RUN 1.0`, `route.py RUN`.

## brain-v2 executor: KeyDriver (session 21, 2026-11-05) + the user's notes for brain-v2
- **Built: `maplebrain/runtime/keys.py` `KeyDriver`** - a thread owns the keyboard: `hold(set)` = every key to keep
  down (several at once), `tap(key, secs, after=0)` queued and non-blocking (a 2nd tap of a key still waiting is
  dropped; taps of one key never overlap), random reaction pause per key-down / release pause per key-up (keys
  changed together never flip at the same instant), varied tap lengths, auto-repeat of the last pressed key
  (~0.5 s delay, ~33 ms), focus lost -> everything up, wishes dropped, `lost_focus`. `pump(now)` = all logic
  (tests: fake clock). `LegacyExecutor` = the old brain's Hold/Release/Tap on it, nothing blocks. **THE
  DEFAULT** (the user: no flag; the old blocking `runtime/executor.py` + its test are deleted): run/serve always
  drive keys through it (`Keyboard.send` = raw event; `kb.release_all` still called as a safety net). Config
  `Humanize.release_* repeat_*`. Tests `tests/test_keys.py` (12). **Not live-tested yet:** first live run = check
  loop stalls > 0.3 s are gone, and watch for Tap spam / turns and step-backs that behave differently now that the
  old brain's taps no longer block.
- **The user's notes for brain-v2 (2026-11-05):** (1) **a completely new file `maplebrain/brain/brain_v2.py`, from
  scratch** - functions may be copied from brain.py; (2) **emphasis on WHEN TO HIT: the user now uses a SPEAR**
  (longer reach than the sword the old brain's zones 42/66/92 were tuned on); weapons change, range is variable ->
  reach from data (skill/weapon hit boxes in the client files) and/or learned live (distance of swings that hit).

## Session 20 (2026-11-04, branch `perception`) - NEXT TASK: the brain navigates Line 1 - START HERE
**Done this session (UNCOMMITTED - ask the user before committing):**
- **Look-alike maps told apart by the name** (`nav/identify.py`, quick fix, no OCR - the user: "quick fix no ocr";
  HP/MP/EXP reading is fine as is, no refactor). Only when the minimap pictures tie (within `lead` 0.05): each tied
  map's map.json `name` is drawn in Arial Bold 12 px without smoothing (closest to the game's title font; Tahoma /
  Verdana / Arial Narrow scored near 0), lined up on the shared prefix, and only the differing glyph runs are compared
  (each +-1 px on its own). Pick if best >= 0.5 and 0.15 ahead, else refuse as before ("two maps look alike").
  Line 1 is a 3-way tie: Line 1 <Area 1> 0.89 / Line 1 <Area 2> 0.87 / **Line 2** <Area 1> 0.85 -> names 0.86 /
  0.59 / 0.60. 18/18 recorded frames right; live: "told apart by the name" (2.5 s at F7). Not tested: standing in
  Area 2 itself (only a synthetic test). Shared names (Mushroom Town x2, Backalley Semi-Basement x2, Shortcut x2,
  Coconut Harvest x3) stay refused. Tests: `tests/test_identify.py` (+ fixtures `10003061_line1_area1_{0,1,2}.png`).
  `--map` is no longer needed on Line 1.
- **5-min live test `runs/l1a1_5m`** (`run --tracker --gpu`, no --map, Line 1 <Area 1>): 40 kills / 300 s (8/min;
  l1a1_trk2 3 min: 16). Time: ENGAGE 118 s (39 %), SEEK 117 s (39 %), LOOT 65 s (22 %).
  - **SEEK with mobs tracked on OTHER platforms: 79 s (26 % of the run)**; the tracker saw mobs on our platform the
    brain didn't use for only 1 s -> perception is fine, the brain fights its own floor only. We spent the run on the
    ground (platform 244, x -305..3185, the whole map); mobs mostly on platforms 273 / 111 (then 46, 79, 33),
    median 260 px above us, 270 px to the side.
  - **Idle-walk ping-pong** (the user's log: "walking right, toward the densest spawns (map x 2737, we're at 2436)" /
    "walking left" every ~1 s): the ground's 18 spawns are spread evenly (-253 .. 3136), so the "densest" x is
    arbitrary, and `_spawn_way` has no hysteresis at `spawn_home` 300 (2436 is 301 away). Why it turns *left*
    rather than walking on right isn't traced yet (a `blocked` right? the 'avoiding ... where we were hidden' rule?).
  - Other: LOOT 22 waits, 10 picked up nothing; 17 kills by others (10 were our target, 19 s); 69 loop stalls
    > 0.3 s = 34 s; "too close -> step back" in 38 of 42 fights (Bubblings walk into us); perceive 53 ms median.

### NEXT TASK (the user, 2026-11-04): design and implement a solution for the brain to navigate Line 1
Goal: on Line 1 <Area 1> (10003061: 25 platforms, 18 ropes/ladders, 358 links) the brain goes where the mobs are,
instead of pacing the ground floor. Design first (short plan to the user), then build, then A/B with 5-min runs
(baseline = `runs/l1a1_5m`: 40 kills, 79 s of SEEK with mobs on other platforms).
Pieces the design has to cover:
1. **Target choice across platforms:** nothing fair on our floor -> nearest tracked live mob by route cost
   (`NavMap.route`: walk / jump / drop / fall / grab / ladder links, cost in seconds), not by straight distance;
   skip dying / about-to-be-taken mobs; prefer platforms with several mobs.
2. **Executing a route:** walk to the take-off point, jump / drop / climb (ropes & ladders: grab, climb, exit at
   the top), re-plan when we land somewhere else; give up + blacklist a link that fails twice. Existing pieces: jump &
   drop groundwork (session 11, 'Jumping work: START HERE'), "target on lower ground -> stepping down to it",
   `step_ahead`, `landing`, `rope_at`. Ladder climbing is the new part (check what exists first).
3. **Fighting on any platform:** engage / reach / edge rules must work on narrow upper platforms (don't walk off an
   edge mid-fight unless that's the plan; edges = platform ends from the navmap).
4. **Idle when nothing is tracked anywhere:** replace "densest spawns" on Line 1 with a patrol between platforms
   (or the platform with the most spawns / recent sightings); fix the `_spawn_way` hysteresis either way (walk until
   well inside, e.g. 150 px; skip when spawns are spread evenly).
5. **Safety:** leash in map coordinates (today minimap px from the start dot), Lie Detector / HP stop unchanged;
   randomised timings everywhere (memory: no fixed timings).
Tools: `livemap` (watch it live), `tools/perc/track_run.py`, ticks.jsonl `obs.mobs` (tracks with `platform`),
`obs.platform` (ours). Then the 'NEXT GOALS' list below still applies (shim confirm, Phase 0 executor).

## Session 19 (2026-11-04, branch `perception`): the tracker
Commits on `perception` (`main` untouched, the user merges): `746649b` session 18 checkpoint, `368931b` tracker +
cover masks + livemap, `9287975` dying fix + edge probes, `a3a9f99` the `--tracker` shim. All committed.
**Built (all live in `serve/run --gpu`, PASSIVE: logs `obs.mobs` / `obs.cam`, the brain still uses `known_mobs`):**
- `perception/world.py` `World`: tracks in map coords (id, voted mob type - Pig/Ribbon Pig look alike, feet x/y,
  vx measured per track, facing, anim, state tentative/live/hit/dying/hidden/offscreen, vis). `Camera`: map = screen
  + C (scenery shift each frame + 5 % pull to the minimap anchor + clamp to vrBounds; Rain-Forest sits at the clamp).
  Ends need time unseen AND >= 4 missed frames (the bot's loop stalls up to 0.5 s during taps: 42 gaps > 0.3 s/3 min).
- `GpuSpriteDetector.find_near`: every pose (hit/die too) around each unseen track, plain batched conv; with `vis`:
  **visible-only NCC** (pixels under cover/players skipped; a Pig in grass 0.53 -> 0.90), windows past the screen
  edges. Fixed batch shapes + `warm_near()` at map load (~14 s once per map per process: cudnn.benchmark times each
  new shape, 0.4-4.5 s; unwarmed = 1.3 s stalls mid-hunt; a lower benchmark_limit picks 10-40x slower kernels).
  Frame uploaded to the GPU once per frame (`_dev_frame`, `find` always uploads fresh).
- **Cover masks** (`maplebrain/cover.py`, the user's idea): what the game draws over mobs = tiles/objects of layers
  above the mob's foothold layer (HeavenClient draw order). Exporter now exports Map/Obj.wz + Tile.wz (5967 + 619
  pictures); `assets build` writes `maps/<id>/cover_<L>.png` + map.json `cover` for 300+ maps (build 7 s -> 2.5 min).
  Verified pixel-exact on the Rain-Forest (upper platforms = layer 0 behind the trees; ground = layer 1, covered by
  the 2 grass patches, mushrooms, ladder). Not yet: `back` entries with front=1 (counted as `front_backs`).
- Player bodies (from name tags, `find_tags` on a CPU thread in parallel with the GPU pass; ours too) masked like
  cover; mob tags ("Lv.7 Pig" under a track's feet) skipped. Cover probes: 4 rotating spots/frame along platforms in
  cover (visible-only search -> new tracks). Probes beside players: built, OFF (`probe_players`: +2 mobs, +4 false,
  +10 ms).
- `livemap` (`python -m maplebrain livemap [runs\manual] [--map ID] [--width N] [--replay --t0 S]`): whole map in the
  console, redrawn in place every 0.3 s (the user: "amazing"); `perception/mapascii.py`, `tools/perc/mapascii.py MAP`.
  Focusing its window pauses the bot (game not focused) - just look at it. Hunt logs now name their map (from the
  next serve start; until then `--map`).
- Recorder: frames written on a thread; `--frames-every N` (run/serve). Recording `runs/track1b` (3 min, every frame,
  Rain-Forest, 1.6 GB).
- Tools: `tools/perc/track_run.py RUN MAP [--show T0 T1]` (offline tracker -> tracks.jsonl + timings),
  `label_eval.py RUN` (vs labels), `track_draw.py`, `track_eval.py` (vs truth.jsonl - obsolete, see below).
**Reference = Claude's by-eye labels (the user: "always use claude labeling instead of truth.py"):**
`runs/track1b/labels.json` (30 frames, 82 mobs). truth.py found only 51 % of them (blind to covered mobs).
**Result (track1b vs labels): found 87.8 %, false 8.9 %** (+4 dying with no corpse, +9 hidden = unverifiable);
within 150 px of us 20/23. Per frame: whole-screen 13.9 ms, near+probes 8.6 (p90 15.7), world 0.6; live perceive
35 ms median vs 26 before (~+9 ms). Still missed: half behind players (5), daffodil edge (3), left screen edge (2).
Tests: test_world (8), test_cover, test_mapascii, visible-only NCC tests; suite green.
**Later in session 19:**
- **Second map, Line 1 <Area 1> (10003061, Kerning City Subway; Bubbling; 25 platforms, 18 ladders, cover on 4
  layers):** worked first time, no code changes. Map recognition refuses to choose there: Area 1 vs Area 2 minimaps
  look alike (0.88 vs 0.84) -> runs need `--map 10003061` (open issue: look-alike maps). Runs: `runs/l1a1_1` (1 min),
  `runs/l1a1_rec` (3 min, every frame, labelled: 30 frames, 141 mobs). **Tracker vs labels: 92.9 % found, 7.7 %
  false** (Rain-Forest 87.8 % / 10.0 %). Live perceive on this busy map 43 ms median / 99 p90 (tracker ~25 of it;
  the rest = loot-by-sight / HUD / CPU parts - profile later).
- **Labels are in git:** `tools/perc/labels/{track1b,l1a1_rec}.json` (+ README; `runs/` is git-ignored: copy to
  RUN/labels.json, score with `tools/perc/label_eval.py RUN`; it also reports "found but marked dying").
- **Dying fix (`9287975`):** a death needs a die sighting >= 0.75 or two; a lone weak one is undone by a clear live
  pose, or made final when nothing else was seen after it; a dead track never takes live poses (a new mob where one
  died = a new track). l1a1_rec: live mobs marked dying 9 -> 0.
- **Edge probes:** visible-only search at both screen edges on every platform crossing them (own rotation, 2 per
  frame); tracks count as in view up to 40 px past the side edges.
- **The shim (`a3a9f99`), `--tracker` (needs `--gpu`):** the brain's known_mobs / sprite_mobs = confirmed tracks on
  our level (hidden ones while hidden, others unseen <= 0.4 s; boxes from the client's body lt/rb at the feet); the
  target is held by track id (`target_src` "sprite" = seen alive this frame, "track" = coasting/hidden,
  `target_dying` from the track). Live `runs/l1a1_trk2` (3 min) vs `l1a1_rec`: lost targets 3 -> 0, blind swings
  12 -> 3, kills 16 vs 19 (one run each, crowded map, 21 vs 38 kills by others: NOT conclusive). The extra "no mobs
  in sight" were mobs on other platforms / mid-jump (the brain still fights on its own level only).
  `runs/l1a1_trk1` = invalid (the character wasn't on the map: 0 GPU hits in 4307 frames).
  The user's command: `serve runs\manual --attack space --jump shift --pickup z --loot --loot-sight --gpu --tracker`
  (restart serve to load new code; first F7 on a map waits ~17-20 s for the GPU warm-up).

## NEXT GOALS (agreed 2026-11-04, end of session 19) - START HERE
Perception is good enough; **the brain is the bottleneck now.** In order:
1. **Confirm the shim** (needs the user at the PC, ~15 min): back-to-back 3-min runs on one spot, alternating
   old / `--tracker` / old / `--tracker`, MP potions stocked, `watch` running; compare kills/min, lost, blind swings.
   Not worse -> `--tracker` becomes the default.
2. **Brain Phase 0** (Claude, no user needed): (a) non-blocking executor - key timing on its own thread, the loop
   never stalls (today 0.3-0.5 s gaps, dozens per 3 min); (b) `obs.state` - one fixed state format per tick (us:
   map pos, platform/rope/air, HP/MP, facing; tracks: offset, vx, type, state, unseen; nearby platforms/links); (c)
   record the user's keys in `serve --observe` -> then the user records 30-60 min of farming on 2-3 maps.
3. **Rule-brain upgrades the tracks make possible** (the kill-rate gains; A/B each): (a) mobs on other platforms -
   nearest by path, reached with the existing jump/drop/ladder links (most of Line 1's "no mobs in sight"); (b) lead
   a moving target (its measured vx); (c) skip dying mobs / mobs about to be finished by others; (d) keep a target
   hidden in cover or behind a player and wait at the cover's edge.
4. **Later: the trained brain** ('Brain plan' below): sim v0 calibrated on our recordings, model v0 with the user's
   recorded style, live vs the rule brain. The user's own learning sim (note below) can grow into it.
**Not now:** more perception tuning, the pet, own position from the picture, profiling busy-map frames.

## Brain plan (the user, 2026-11-04): a trained model, simulator + a little human play
The user wants to replace the rule brain with a trained model that reads the tracker's state and plays. Agreed:
- **No live RL** (millions of steps; random flailing = bot profile). Train in a **simulator built from our client
  data** (map.json footholds/ropes/spawns, mob.json stats/frames, Physics.img, HeavenClient mob logic), calibrated
  against recorded runs (replay their keys in the sim, compare positions / mob motion / perception noise).
- **Minutes to an hour of the user's own farming** (`serve --observe` + key logging - not built yet) teaches STYLE:
  adversarial imitation (AMP/GAIL-style "looks like the human" reward) + EXP/min reward in the sim; domain
  randomisation (perception misses/ghosts from the labels, physics +-10 %, other players stealing kills).
- **Model:** multi-input - self scalars (MLP) + track list (attention/set transformer) + local map grid around us
  (~8 px cells, small CNN) + ~1 s history (GRU) -> keys + hold time; ~100k params, < 1 ms on the GPU.
- **The user: no shadow mode, no guard rails - go live as soon as it plays sensibly in the sim.** Kept only what
  exists and protects the account: Lie Detector stop + siren, HP stop, potions, focus check.
- **Phase 0 (useful for any brain):** (1) shim - today's brain reads the tracks (known_mobs/target from confirmed
  tracks, target held by track id); (2) `obs.state` - one fixed state format per tick; (3) non-blocking executor (key
  timing on its own thread, the loop never stalls); (4) record the user's keys in `--observe`.
  Then: user records 30-60 min on 2-3 maps; sim v0 (flat Pig map); model v0; live 3-min A/B vs the rule brain;
  grow the sim (platforms, ropes, loot, other players, maps).
- Earlier discovery (still valid): `C:\Users\Yoav\.claude\plans\read-handoff-read-relevant-rustling-castle.md`.

### Note to self (the user): learning AI - not a task
Background: almost-finished CS + EE degree, career in cybersecurity QA automation (ML evaluation = QA work).
- Deep learning basics: Karpathy "Neural Networks: Zero to Hero" (YouTube), fast.ai "Practical Deep Learning",
  pytorch.org tutorials (torch + CUDA already in `..\auto-maple\.venv`).
- RL: Hugging Face Deep RL course, OpenAI "Spinning Up", Sutton & Barto (reference); tools Gymnasium,
  Stable-Baselines3, CleanRL.
- Imitation / sim-to-real: behaviour cloning, DAgger, GAIL, AMP (Adversarial Motion Priors), domain randomisation.
- **Small brain project to learn on:** a tiny Gymnasium env from the Rain-Forest's real map.json + Pig mob.json
  (one flat platform, me + 3 Pigs; actions left/right/attack/idle; reward EXP), PPO via Stable-Baselines3, watched
  with `mapascii.render`; then add platforms, jumps, noise. Claude offered to set up the skeleton (`sim/`).

## PRIORITIES (the user, 2026-11-03) - these two come before everything else below
1. ~~Remove maplestory.io completely~~ **DONE (session 17, 2026-11-03, git branch `client-data`)**: all game data
   comes from our own client files. See 'Priority 1: done' just below.
2. **Now: the perception rework** (mob tracker in map coordinates). Frame origins (feet), body boxes and frame
   delays are now in `assets/mcw/mobs/<id>/mob.json` -> `frames`.
   **Session 18 (2026-11-03/04, branch `perception`, UNCOMMITTED - ask the user before committing/merging):**
   GPU whole-screen mob detection built, wired in as `--gpu`, live-tested once (`runs/gpu1`). Details in
   'Priority 2' below. **NEXT SESSION = THE TRACKER (stage 3) - see 'TASK: the tracker' right below.**

### TASK: the tracker (stage 3) - next session, START HERE (the user, 2026-11-04)
Read 'Priority 2' first (decisions + measurements). Build `perception/world.py` on top of `GpuSpriteDetector`:
- **Tracks** in map coordinates: id, mob id, platform (or "in the air": Ribbon Pigs / Pigs jump, jumps reuse
  move_0 - seen 43 px over pit 49), feet x/y, vx, facing (from the Pose), last pose, last seen, state (unhit /
  fighting us / hit / dying / dead / off screen). Screen -> map: map = screen + (our map pos - our screen pos);
  relative geometry stays in exact screen px (our map pos is 16 px coarse, x ~7-15 px off on Rain-Forest).
- **Acquire / track split (the user's idea, measured):** the whole-screen GPU pass (stand/move/fly) acquires;
  each track then gets a small window every frame with ALL its poses (hit1 / die1 / attack too) and a **lower
  threshold where a track is predicted** - this is what catches the half-hidden mobs (gpu1/Rain-Forest misses
  were real Pigs behind a player / a mushroom at 0.62-0.64 < 0.65) and mobs next to our own body.
- **Map filter (the user's idea, used as a check, not a search mask):** feet on a platform surface near a
  spawn's rx0..rx1 -> plausible; floating in the trees -> reject (unless a flyer or a tracked mob mid-jump).
  Search stays whole-screen (7-10 ms anyway; a mask would depend on our own map position being right).
- Association by predicted x per mob type + platform; motion model from mob `speed` + HeavenClient logic
  (decide ~every 1.6 s, turn at edges, knockback >= `pushed`); frame `delay`s give hit (600 ms) / die lengths.
  Gaps: keep the track; end on die animation / EXP / spot visible and empty for k frames.
- **Own position (stage 2) with it:** the picture (our tag's screen motion + camera shift) is the measurement;
  key-press physics (Physics.img: walk 125 px/s, jump 555, gravity 2000) only as the prediction step and a
  knockback/blocked detector (the user preferred the picture: "the information is in the picture").
- Output `obs.mobs` / `obs.me_map` in ticks.jsonl; a shim derives today's `known_mobs` + target so the current
  brain gains first; then A/B live (CPU vs GPU vs GPU+tracker, 3 min each back to back, same spot, MP potions
  stocked - gpu1 ran out of MP). Gate before brain changes: >= ~95 % recall of mobs within 100 px of us
  (offline, `tools/perc/gpu_eval.py` / `truth.py`).
- Live runs: 3 min, `watch` running.

### Priority 1: done - game data from the client files only (session 17, 2026-11-03)
**Git (new, the user asked for it):** the project is a git repo now (`.gitignore`: runs/, captures/, caches, .idea).
`main` = baseline before the refactor (`b143100`, assets/mcw = the maplestory.io copy); the work is on branch
`client-data`. Back to the old state instantly: `git switch main`. Repo-local identity (the user's name/email),
`core.autocrlf=false` (exact bytes). **Merged into `main` 2026-11-03** (fast-forward, after the live run); old state = `b143100`.
**Pipeline** (full guide: `assets/README.md` 'How it's made' + 'After a game patch'):
`tools/cwdata/export.ps1` (~10 s; every map + minimap PNG, every mob + frame PNG, UOL/_inlink/_outlink resolved,
String names) -> `C:\Users\Yoav\dev\cw-data\export` -> `python -m maplebrain assets build` (~7 s;
`maplebrain/gamedata.py`, now the converter) -> `assets/mcw` (same layout and field names the bot always read, so no
reader changed) + `changes.txt` (what the build changed vs the previous one). Removed: every download path
(`assets update`, the runner's auto-download on a missing `--map` -> now says "isn't in assets/mcw ... assets build").
**Diffed against the maplestory.io copy before switching** (every map/mob/frame): footholds, ropes, minimap fields
and canvases, mob stats, sprite pixels all equal except where the API was wrong or older:
- the API had dropped **502 portals** (every one with a destination) as null; the client has them all;
- mob spawn `y` 1 px off on slopes on 132 maps: the API recomputed y from the foothold line, we keep the client's
  `cy` (the client's `y` is where the sprite is first drawn: kept as `spriteY`);
- mob 700006 Shade `skill2` frames 3-8: the API followed the client's frame links wrongly;
- older data in the API: maxHP of mobs 40 41 44 45 (e.g. Copper Drake 2595 -> 2379 in the client), the minimap of
  10001021, a few frames of mobs 39 / 700003 / 810004 (1-3 px different sizes); map 10006121 only in the client.
- **Correction:** the API did NOT trim frame PNGs (an earlier note here said so): they are the client's raw
  canvases, pixel-equal. Frame files are numbered 0..count-1 in play order (client numbers can skip: mob 39 stand
  0,1,3,4,5; the client's number is kept as `n`). `pack_ignore.txt` in the Mob pack is not a mob (117 mobs, 2154
  frames).
- Found on the way: `sprites._cover` looped forever on flat one-colour poses (score -1 even on themselves; the
  client has 1x1 placeholder frames) -> fixed + test.
Tests: 959 green (new `test_gamedata.py` = the converter on a tiny fake export + checks on the real assets; 2 runner
tests for the missing-map path). **Live-tested 2026-11-03** `runs/client1` (2 min, Rain-Forest 10001070, no `--map`,
`--loot --loot-sight`): map recognised from the new minimaps (score 0.75, next 0.42), Pig/Ribbon Pig sprites, 9 platforms,
2 ropes, 53 links; 20 kills, 11 jumps, 11.7 fps, no errors, no Lie Detector.
**After a game patch (the user, 2026-11-03):** reading the client doesn't make patches free. Re-copy `Data`,
re-export, rebuild, run pytest, then **read `assets/mcw/changes.txt`** (+ `git diff --stat assets/mcw`) and look
again at whatever the bot is tuned on that changed (footholds/ropes of the farming maps, minimap pictures for map
recognition, mob frames for sprite detection, mob stats), then a short live run before long sessions. The export
can also break on a new client format: HaRepacker may need an update. Steps in `assets/README.md`.

### Priority 2: perception rework - mob tracker in map coordinates (after priority 1)
Replaces the 'HANDOFF TASK: complete refactor of targeting' research below as the next step (that section stays
as background). Today (verified): `Perceiver.observe` makes a plain list of screen boxes per frame (`known_mobs`), keeps
only mobs on our level (`reachable_level`), no IDs/history/velocity/map position; one template `Tracker` on the target
bridges gaps up to 0.6 s. The brain's blind swings / keep-swinging / dead reckoning cover these gaps.
Plan (`perception/world.py`):
- **Own position fused:** minimap (absolute, 16 px steps) + motion predicted from the keys held, using the client's
  real physics (`Physics.img` = v83 exactly: walkForce 1400, walkDrag 800, walk 125 px/s, jump 555 px/s, gravity
  2000, fall 670; 'force/100' units) + camera shift.
- **Mobs on the map:** sprite match -> the frame's **origin** = exact feet -> map x/y -> snap to the platform
  (`NavMap.platform_at`), bounded by the spawn's rx0/rx1. Tracking is 1-D along the platform (jumpers: Pig, Ribbon Pig).
- **Tracks:** id, mob id, platform, x, vx, facing, last seen, state (unhit / fighting us / hit by us / dying / dead /
  off screen). Association by predicted x per mob type and platform. Motion model from mob `speed` % and the
  HeavenClient mob logic (stand/left/right every ~1.6 s, turn at edges, knockback if damage >= `pushed`).
- **Gaps:** keep the track. Expect misses during hit/die poses (frame `delay`s give their length) and next to our
  body: lower threshold there. End on death animation / EXP / spot visible and empty for k frames.
- Detect mobs on all platforms (not only our level), maybe a full scan every Nth frame.
- Output `obs.mobs` / `obs.me_map` in ticks.jsonl. A shim derives today's `known_mobs` + target -> the current brain
  benefits first (live A/B), and a future brain uses the tracks directly.
- Later: reach from real hitboxes (mob `lt/rb` + our attack range from Skill/Character data) instead of the zones
  42/66/76; maybe read damage numbers (digit pictures in the client's Effect data) -> mob HP left -> exact swings.
- Verify offline first on recorded frames (recall of mobs within 100 px of us, ID switches, gaps bridged; hard sets:
  Rain-Forest Ribbon Pigs, Perion crowd, runs/prec2). Gate: >= ~95 % recall near us before any brain change.
- **The user (2026-11-03): rethink the whole computer-vision approach.** The narrow band around our feet is a
  stopgap; "we should have the compute power to recognize all sprites on a given screen very fast - feasible and
  not that hard". Agreed. Facts measured the same day:
  - Hardware: **RTX 4070 Ti SUPER (16 GB) + 20 CPU threads, the GPU unused by the bot**. No torch/onnx in the venv.
  - CPU OpenCV `matchTemplate` over the whole 1366x700 play area, per pose: masked full size 224 ms, unmasked 52,
    masked at 0.5 scale 48, unmasked 0.5 11 (Ribbon Pig = 14 poses) -> the CPU can't do every pose over the whole
    screen every frame; that's why today's detector needs colour blobs + a band.
  - Pixel-exact tricks (hashing sprite pixels) are out: the game picture is rescaled (e.g. windowed 2560x1440 ->
    1366x768 capture) and JPEG'd in recordings.
  Options (Claude's recommendation: A first, B only if A misses the recall gate near our body):
  - **A. GPU template matching** (PyTorch/CUDA): every pose of every mob on the map as one batched masked NCC
    over the full frame (~tens of GFLOP -> a few ms on that GPU). Same maths as today, no training,
    deterministic; also makes `truth.py` ms per frame instead of 2.6 s. Weak spot stays: partial occlusion
    (our body, mobs overlapping, damage numbers) lowers the score.
  - **B. Small learned detector** (YOLO-style, box + mob id + pose + feet point) trained on **synthetic frames**:
    the client gives every sprite + origin, the recordings give thousands of backgrounds -> paste sprites (all
    poses, flips, partly covered, overlapping, our character on top) = unlimited labelled data for free.
    ~3-5 ms per full frame on the GPU, robust to occlusion. Cost: torch dependency + a training pipeline.
  - **The user's idea (2026-11-03): acquire with the main pose, track with all poses.** Scan the untracked screen
    for one key pose per mob (both facings); once a mob is acquired, look for all its poses in a small window
    around it (hit/die only there). Checked on data: mobs are ~90 % in their stand/move loop (20 s Rain-Forest
    sample: 34 of 47 sightings move, 5 stand, 8 hit/die), BUT each loop is 3 frames that differ a lot for Pigs
    and Stumps (best single pose vs the others: mean similarity 0.62, min 0.30; Snails 0.78-0.89, min 0.59-0.65).
    What makes it work anyway: the loops cycle every 0.5 s (Pigs, Stump move 0.72, Snail 0.9; Stump stand is one
    still frame) -> a walking/standing mob shows its key frame at least once per cycle -> **acquisition within
    <= ~0.5-0.9 s with ~2 key frames per mob (one stand, one move) x 2 facings = 4 templates.** Fine for far mobs.
    CPU cost of that full-screen scan: ~4 x 11 ms (unmasked, 0.5 scale) to 4 x 48 ms (masked) -> on CPU rotate
    it (a third of the screen per frame); on the GPU it's free. Plan: build detection as **acquire (cheap,
    whole screen, key frames) + track (all poses, small window, every frame)** whichever backend (A/B) runs it.
  - **Decided (the user, 2026-11-03): GPU masked NCC with stand + move (+ fly) frames only**, searched only in
    **strips just above platforms** (following slopes segment by segment; tallest mob + ~50 px for jumpers) and
    only **on platforms with spawn points, within each spawn's rx0..rx1** (the user's ideas); whole screen only
    for flying mobs, or as a fallback while our own map position is unknown (air / rope / tag lost).
    torch 2.11.0+cu128 installed in the venv. `tools/perc/gpu_bench.py RUN MAP TICK` (GpuNCC = 3 convs, sums in
    fp32 - fp16 sums cancel and gave scores of 86; now equal to OpenCV's TM_CCOEFF_NORMED with mask to 3
    decimals). Rain-Forest tick 396, 24 templates (Pig + Ribbon Pig, 6 frames x 2 facings), per frame incl.
    upload: **0.5 scale (what live uses): whole play area 6-7 ms, all platform strips 2.5-3 ms, spawn strips
    1.2-1.4 ms**; full size 72 / 17-22 / 8 ms. CPU OpenCV on the same: 1100 / 330 / 165 ms (0.5 scale) -> the
    strips cut the work 3-6x but the CPU still can't do it every frame; the GPU need shrinks (a GPU ~10x weaker
    would still do strips in ~15-30 ms), it doesn't disappear. Cost grows ~linearly with templates (Perion: 4-5
    mob types). fp16 vs fp32 conv: same speed here -> fp32.
  - **Built (2026-11-04): `maplebrain/perception/gpu_sprites.py` `GpuSpriteDetector`** - whole play area (y < 700),
    every stand/move/fly frame x 2 facings: coarse masked NCC at 0.5 (3 batched convs), flat windows -> -1 (std <
    2 grey levels: sky once scored 32 -> 10k peaks, 23 s a frame), local peaks per mob, <= 64 candidates, then
    **refine on the GPU** (full size, +-4 px, each candidate's 3 best coarse poses, grouped convs, one batch) ->
    `Hit(mob_id, box, feet, Pose, score)`. Refine is needed: coarse-only on Perion = 987 detections vs 161 (rock
    inflates half-size scores). **Wired in as `--gpu` (run/serve, 2026-11-04, the user tests it live):**
    `GpuBand` = drop-in for SpriteDetector in the Perceiver: whole screen once per frame, `find` returns only the
    band the Perceiver asks for (same contract: our level, excludes) -> the brain is unchanged; `dying` / `mobs` /
    `max_h` from the CPU detector. Warm-up at map load (~2 s). ticks.jsonl `timings.gpu_ms` + `gpu_mobs` [[id,
    feet x, feet y, anim, score]] = every mob on screen. `Perception.gpu` flag.
    **Live `runs/gpu1` (2026-11-04, 3 min, Rain-Forest recognised at start, `run ... --loot --loot-sight --gpu`):**
    **fps 23.6 (CPU runs ~11.7), perceive median 25 ms (CPU 66)**, gpu_ms median 10.1 / p90 13.1 (rare spikes to
    118), own tag found 99.2 %, no errors, no LD. 22 kills = 7.3/min (client1 CPU 10.0/min, loot1 CPU 3.4/min -
    not comparable: other players / spawns / 19 % of ticks in LOOT / out of MP -> plain attack). Mobs in our band
    0.59/tick (client1 0.35); 132 ticks had mobs on screen but none in our band (the tracker's to use). "Hit by
    something unseen" 6.7/min and "lost target before reaching it" 2.7/min unchanged vs CPU (expected: the
    next-to-us gaps are the tracker's job). The user's `serve` was stopped for the run (by command line; `watch`
    kept). Command: `..\auto-maple\.venv\Scripts\python -m maplebrain serve runs\manual --attack space --jump
    shift --pickup z --loot --loot-sight --frames --gpu`.
    Tests `tests/test_gpu_sprites.py` (equal to OpenCV where scores matter, pasted Pigs anywhere with pose/feet,
    flat frame = nothing). Eval: `tools/perc/gpu_eval.py RUN MAP [--truth F]`.
    **Results:** Rain-Forest (76 frames): 36/38 reference live mobs, 0 false, 9.9 ms median / 12 p90 (the 2
    misses = real Pigs half covered by a player, 0.62-0.63 < 0.65). Perion acc3 (67 frames): 120/121, 20.5 ms
    median / 22 p90 (CPU refine: 97 ms). The live bot had 31/38 and 141/493 of the same (its band = our level only).
    All 12 sampled Perion "GPU-only" detections were real mobs (half hidden behind players/tags) - the
    one-pass reference had lost them (see truth.py below).
  - `tools/perc/truth.py` now: GPU coarse (`--cpu` = old OpenCV path, 2.6-8.7 s/frame), **two passes** (live
    poses; then hit1/die1 only where no live mob - in one pass Perion's rock matched Snail die1_2 / Stump die1_1
    at 0.60-0.67, 68 of 71 "mobs", and claimed real mobs' spots), `supported()`: hit/die < 0.75 kept only with a
    live sighting of the same mob within 80 px in the 1.5 s before (hit: +0.5 s after). Still open: on
    Rain-Forest it also dropped 3 real covered hit/die poses (0.64); two-pass Perion is ~1.3 s/frame (94 hit/die
    candidates a frame) - cut candidates before using it on long runs.
  - Either way the tracker (stage 3) stays: identity, gaps, map coordinates. The band and the colour-blob
    pre-step go away; detection covers the whole screen (all platforms) every frame.
- **Work so far (session 18, branch `perception`, uncommitted):** stage 1 - `sprites.Pose` (anim, n, facing,
  origin) per frame from mob.json, `SpriteDetector.find(..., with_pose=True)` -> (box, id, score, Pose),
  `feet_of(box, pose)`; test `test_find_reports_the_pose_and_the_exact_feet`; suite green. Stage 0 tools:
  `tools/perc/truth.py RUN MAP` (exhaustive offline reference, every pose incl. hit1/die1 over the whole play
  area -> RUN/truth.jsonl; 2.6 s/frame - the refine step re-checks up to 40 spots x all poses at full size) and
  `tools/perc/mapview.py RUN MAP TICK OUT.png` (frame with platforms/ropes/spawns projected from our minimap
  position + mobs at their feet in map x/y, and a side view of the whole map). Tried on
  runs/manual/20261103_103433_2 tick 396: the projected footholds sit exactly on the grass/pits/ladder; a
  Ribbon Pig read 43 px over pit 49's floor = mid-jump (jumps reuse move_0) -> tracks need an "in the air" state.
  Found: mob `jump_0.png` is a 1x1 placeholder with `_inlink: move/0` (not resolved to pixels; harmless, jump
  isn't searched, but check the exporter's inlink handling).
- Wider context (AI / simulator discussion, not scheduled): plan file
  `C:\Users\Yoav\.claude\plans\read-handoff-read-relevant-rustling-castle.md`.

## SUSPECTED LOOT BUG (the user, 2026-11-03): "it's barely looting anything" - investigate first when loot resumes
`perception/drops.py` `DropSpotter.update` (line ~191): a **new** drop whose centre is within `own_reach` 48 px of our
centre is discarded (added in pkg_sight1 because our own axe bobbing while we breathe looked like a drop at dx -28).
But we kill in melee (swings at dx ~47-56, step-backs at edge gap 34-43): **our kills' drops land right in that
dead zone**, and are only kept if first seen from farther away (we're usually standing next to them). Two more masks
make it worse: `_characters` blanks our body box (me_x +-20 px, 72 px tall) out of the diff, and a +-44 px box
(`char_half`) around every other name tag (other players, and maybe pets with tags).
To do: (1) measure on recorded `--loot-sight` runs (pkg_sight*, frames/) how many kills' drops are never spotted vs
spotted, and where they lie relative to us; (2) fixes to weigh: mask only the weapon (its known pose/side, or a
template of our standing weapon) instead of a 48 px circle; let drops within reach through when a kill just
happened at that spot (death position known); or just press Z (randomized) a couple of times after each kill,
since items within pickup range need no walking.
**Live test 2026-11-03, Rain-Forest 10001070, `--loot --loot-sight`:** `runs/loot1` (2 min, 6 kills, `loot_pickups` 0,
1 walk pickup) and `runs/loot2` (killed at ~100 s by the user's stop, not analysed yet). Offline on loot1: **the
bigger cause looks like the look window, not the 48 px zone** - kill #4 (30.68 s): a meso coin lay ~75 px left of us
(outside 48 px) from ~32.1 s (1.4 s after the kill), but the bot had left at 32.40 s "no (more) drops in sight":
`Timing.drop_look_s` 0.7 s after the death animation (~1.4-1.7 s after the kill in total) is shorter than the time a
drop needs to land + bob once (bob test compares a ~0.4 s older frame). Kill #2's drop was spotted only 1.3 s after
the kill (dx ~+120). Kill #3: no drop visible (none dropped). No drop landed within 48 px in loot1, so the dead zone
is still unproven (`_loot_sight` already presses Z where we stand when our mob died next to us with nothing seen).
fps was 5.8 (perceive ~226 ms; normal ~12) - slower spotting too. Next: analyse loot2 the same way, then decide
(longer look window, e.g. ~2-2.5 s after the kill; measure kill -> drop-visible time over all kills first).
Helper: scratch `strip.py RUN OUT y0 y1 x0 x1 frame...` stacked crops (rewrite if needed; frames are every 3rd tick,
named by tick n).

## TASK (2026-11-03): read Classic World's own game data with HaRepacker-resurrected
**Why:** the user is exploring a rewrite (tracker in map coordinates, later maybe a simulator / a model that learns
from their play). That needs the game's *real* rules: player physics, full mob stats, respawn times. maplestory.io
(`assets/mcw`) serves only part of the data: no `Physics.img`, no per-spawn `mobTime`. (Session 17: assets/mcw
is now built from the client - see 'Priority 1: done'.)

**Findings so far (2026-11-03):**
- Install: `C:\Nexon\Library\maplestorycw\appdata\Data\`, the modern layout: per-category folders with split `.wz` files
  (`Data\Map\Map_000.wz` 73 KB + `Map.ini`, 180 `.wz` in all) + encrypted packs `Data\Packs\Mob_00000.ms` (6 MB),
  `Skill_00000.ms` (46 MB). Mob data is inside an `.ms` pack.
- **Tool: HaRepacker-resurrected** (https://github.com/lastbattle/Harepacker-resurrected/releases): `.ms` pack support
  since 9.0.0, `.ms` v4 (ChaCha20) since 10.0.0 (Jul 2026), 64-bit split data. Classic World isn't named in any
  release note: if the `.ms` won't open, report the version/error. WzComparerR2 is the fallback for plain `.wz` only.
- v83 player physics, decompiled from the client's movement code (`CVecCtrl`), source:
  https://github.com/neeerp/RustMS/issues/295. Constants live in `Map.wz/Physics.img`: walkForce 1400, walkDrag 800,
  walk 125 px/s, jump 555 px/s, gravity 2000, fallSpeed 670, jump + direction = +80 % top speed. **They match our live
  measurements** (walk ~120-125, jump peak 64-80 px, ~0.6 s in the air) -> Classic World ~= v83 physics; read
  CW's own values to confirm.
- Mob movement reference (HeavenClient `Gameplay/MapleMap/Mob.cpp`, mirror github.com/gmh5225/MapleStory-HeavenClient):
  decide every ~200 update ticks: 1/3 stand / left / right, 25 % jump for jumpers, turn at edges, force = (speed +
  100) x 0.001, knockback on hit. Server rules (respawn, EXP split): Cosmic (P0nk/Cosmic, v83).
- Decided: **no private server for now** (not needed for the tracker; revisit only if a simulator needs mass testing).

**DONE 2026-11-03 (headless, no GUI, read-only on a copy):** HaRepacker 11.1.0 in `C:\Users\Yoav\dev\harepacker-11.1.0`
(`app\` = the official zip; `lib\` = its single-file bundle unpacked by `tools/cwdata/unbundle.py` -> MapleLib.dll).
Data copied to `C:\Users\Yoav\dev\cw-data\Data` (674 MB). Exporter: `tools/cwdata/load.ps1` + `export.ps1`, run as
`$env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\cwdata\export.ps1` (R2R off: the bundle's composite native
image clashes with pwsh's own Newtonsoft). **Key: `WzMapleVersion.BMS` (zero IV), client version 779**; GMS/EMS
"parse" but give garbage names. `.ms` packs open with `WzMsFile(...).ReadEntries(); LoadAsWzFile()`.
XML in `C:\Users\Yoav\dev\cw-data\export\`: `Map\*.img.xml` (Physics, Effect, MapHelper, UpDownBackInfo), `Map\Map0\`
(42, 10004040, 10004050, 10001070), `Mob\` (all 118 mobs), `String\Mob|Map.img.xml`. Findings:
- **Physics.img = v83 exactly** (raw walkForce 140000, walkDrag 80000, walkSpeed 125, jumpSpeed 555, gravityAcc
  2000, fallSpeed 670, slipForce 60000, maxFriction 2, minFriction 0.05; the RustMS numbers are these / 100).
- Mob info (speed is a % modifier: -65 = 35 % of base): Snail 2 lv1 45 HP spd -65 | Blue Snail 3 lv2 51 HP -50 |
  Red Snail 5 lv4 68 HP -50 | Stump 6 lv5 133 HP -70 | Pig 8 lv7 128 HP 0, jumps | Ribbon Pig 10 lv10 172 HP +5,
  jumps, pushed 25 | Dark Stump 11 lv11 236 HP -70, pushed 25. Also exp, PADamage, acc/eva, elemAttr per mob.
- Spawns: `mobTime` is 0 or absent on every spawn of the 4 maps (= normal pooled regen, no per-spawn timer);
  mobRate 42 1.0, Perion 1.0, East Rocky 0.9, Rain-Forest 1.0 (only 9 mob spawns there). Respawn timing itself is
  server-side (not in the client).
- Next (not done): `docs/game_rules.md` comparing these to the live measurements; other maps: add ids in export.ps1.

**Steps (the user does 1-3, Claude parses):**
1. Download HaRepacker-resurrected from the official GitHub releases only.
2. **Copy** `Data\Map`, `Data\Mob` (if present), `Data\Packs` (or all of `Data`) to e.g. `C:\Users\Yoav\dev\cw-data\`. Open
   ONLY the copy; never save into the game folder (integrity check). Read-only browsing, no Save.
3. Export (XML/JSON, PNG not needed) to `C:\Users\Yoav\dev\cw-data\export\`:
   - `Map\Physics.img` (whole node)
   - Mob entries from `Mob_00000.ms` for the hunted mobs (Snails 2/3/5, Stump 6, Dark Stump 11, Pig 8, Ribbon Pig 10, by
     CW ids): `info` (speed, knockback, flags like jump/fly, mobTime?)
   - Map `.img` for 42, 10004040 (Perion), 10004050, 10001070 (Rain-Forest): the `life` entries (spawns: mobTime?),
     `info` (mobRate)
4. Claude: parse the exports with Python run as `-I` (untrusted data). Write `docs/game_rules.md` (constants +
   formulas + sources) and compare each against "Facts measured live" + Session 11's jump numbers.

## HANDOFF TASK: complete refactor of targeting (the user, 2026-11-02, after session 15) - START HERE
The user: **"a complete refactor of targeting - I want to research this properly and change the behavior
fundamentally."** Not a patch on `Brain._seek/_engage/_fight`; a redesign. **Research and propose first, discuss
with the user, then build** (the user's live verdict decides; "very bad" = revert at once).

**What the user wants from fighting (their words, collected):** precise and lethal - hit exactly the hits needed,
no wasted MP, no hitting the air or dead mobs; HOLD the attack key (human-like) but only at a target that's there;
walk with purpose straight to the target and hit it; no face-tanking; no "thinking all the time" (stops, dithering);
the closest mob first; attack every mob whatever others do (no kill-steal avoidance); decisive like the fast bots
on Perion (benchmark) / Rain-Forest.

**What's wrong today (evidence, all in runs/):**
- runs/manual/20261102_093743_5 (509 s serve, 52 kills): attack held 110 s, only ~11 s on a target in reach;
  69 s blind swings ("hit by something unseen" 33x, often our own HP bar still draining after a kill), 24 s after
  kills. 131 engages, 52 'lost target before reaching it'. `runs/prec/holds.py RUN`, `runs/prec/mpcast.py RUN`.
- runs/prec2 (session 15 try, reverted): without blind/keep-swinging -> 7 kills/3 min, face-tanking. **Root
  issue: perception, not just policy** - the sprite detector loses mobs next to us (hit/knockback poses, Ribbon
  Pig quick-pose misses, a mob behind our own body), so the brain's fallbacks (blind swings, keep-swinging, dead
  reckoning) exist to paper over gaps.
- The brain is one ~1250-line rule pile (zones, cooldowns, switch margins, proofs, back-offs, step-backs ...)
  tuned run by run; behaviour emerges from many interacting timers.

**Research directions to evaluate (propose, don't assume):**
1. **Perception first:** a per-mob tracker (ID, position, velocity, last pose, HP-bar state, alive/dying) that
   keeps mobs through detection gaps (Kalman/IoU tracking, pose-robust matching, masking our body) - measure recall
   of mobs within ~100 px of us on recorded frames before touching policy. Damage numbers / hit effects as "our
   swing connected" evidence.
2. **Policy as an explicit model:** a small state machine or utility/score-based target selection (distance,
   reachability via NavMap, mob HP left, who's fighting it, threat) with few clear states (approach / strike /
   reposition / idle) instead of scattered timers; hits-to-kill learned per mob (damage per swing from the HP
   bar fraction) to stop swings exactly.
3. **Offline evaluation harness:** replay recorded ticks/frames through perception + brain, metrics per run
   (kills/min, held-attack s on target vs air/after kill, approach time, face-tank hits, idle %), so changes are
   measured before a live run. Possibly learn from the user's own play (`serve --observe` records them playing).
4. Consider ML only where it pays: a learned mob detector (small CNN/YOLO on auto-labelled sprite crops) if
   template matching can't reach the recall needed.
Deliverable of the first session: a written proposal + measurements on existing runs, for the user to choose.

**Lie Detectors 2026-11-02 (watch caught 3: 10:24, 11:05, 11:43, each gone in ~25 s; PNGs runs/watch/lie_*.png):**
the 11:43 one ended a 1931 s nonstop serve hunt (runs/manual/20261102_111130_1, 181 kills, out of MP the whole
time -> plain attack `c`, correct). 2nd LD at ~31-32 min of nonstop hunting -> the planned **rests every ~15 min**
(Future tasks) look important. The `watch` process died twice this session (mss BitBlt error, then exit 127):
check it's alive before every hunt.

## NEXT BIG FEATURE (the user, 2026-11-02) - after jumping & platforming work: an overarching 'AI' layer
The user: keep the **'instinctual' fighting** (computer vision + recognition, what we have: SEEK/ENGAGE) as is, and
add **on every hunt an analysis of the map and a calculated path** - "via machine learning / AI / a proposed
algorithm, I'm open to discussion". **Discuss with the user before building.** A starting proposal:
1. **Per-hunt map analysis (deterministic, offline data we already have):** at F7 the map is recognised ->
   `NavMap` (platforms, ropes, links, `route()`) + `spawns` (map.json 'mobs') + mob levels/EXP (assets) ->
   cluster spawns into **hunting zones** per connected platform group; score each zone = expected EXP/min
   (spawn count x mob EXP, `mobRate`) minus travel cost (`route()` time) and crowding.
2. **Plan = a circuit through the best zones** (a small TSP/orienteering over the zone graph, routes via the
   existing links: walk / jump / drop / rope). The fighting brain runs inside a zone; the planner only decides
   *where to be* when nothing is in sight (it replaces today's `_spawn_way`, which is the 1-zone version).
3. **Learning on top (optional, cheap):** log kills/min, others' presence, deaths per zone per hunt -> a bandit
   (UCB/Thompson) re-weights zones across hunts (crowded by bots -> move elsewhere). Real ML (RL on raw pixels)
   is not worth it here: the game state we need is already extracted by vision + map data.
4. Live state needed first: reliable map localization on every floor (minimap dot -> map x/y; see 'Jumping work')
   and executing route() moves (ropes/platform jumps).

## Session 15 (2026-11-02) - precise attacks: tried, live-tested, REVERTED (code back to session 14, 906 tests)
- The user, after a 509 s serve hunt (runs/manual/20261102_093743_5): "too aggressive, hitting the air, hitting
  after enemies are dead ... precise and lethal, no wasted MP"; then "better to hold the key down, it's more human
  like ... but only when target is present".
- Measured there (`runs/prec/holds.py RUN`): attack held 110 s - 69 s with no target (blind swings after "hit by
  something unseen", 33x; often the HP bar still draining from the mob we had just killed), 24 s right after
  kills, 6 s out of reach, 11 s on a target. Holding = a Power Strike at once, then one every ~0.8 s.
- Tried: no hold without `obs.target` (no blind swings, no keep-swinging while the target is unseen) + let go after
  a learned per-mob killing swing. **Live runs/prec2 (3 min): the user "very very bad ... face tanking again,
  thinking all the time, not walking with purpose to target and hitting it"**: 7 kills (vs ~18 per 3 min), held
  only 4.4 s. Cause: the sprite detector often loses a mob right next to us (hit pose, after a knockback, Ribbon
  Pig) - keep-swinging / blind swings were what killed those. (prec2 also ran at half speed: perceive ~110 ms vs
  ~53 ms normally - PC load, not the code.) Patch kept for reference: `runs/prec/patch_attack.py`.
- **Lesson:** don't remove swinging at a mob we just lost sight of until detection of mobs next to us / in hit
  poses is reliable. Safer next steps (discuss first): (1) ignore 'unseen hit' when the HP drop began during the
  fight that just ended (the false trigger after our own kills); (2) shorter blind swings; (3) fix detection
  first (Ribbon Pig poses, mob behind our body - lead #3), then precision.
- runs/prec1 is invalid (the character stood on the ladder platform at x 1118: the ladder hides our name tag ->
  me = None the whole run, no keys sent). The `watch` process crashed once with mss 'BitBlt failed'.

## Session 14 (2026-11-02, 906 tests) - idle walks head for the densest spawns (live-tested, Rain-Forest)
- The user: "the bot is always pulling ... gets stuck to the left of the portal where there is minimal spawn ...
  gravitate towards the most dense spawning area"; "this has to be determined for every map, on every hunt".
- **Cause of the left drift:** `Brain.patrol_dir` defaults to `"left"` and only a wall flipped it, so every "no
  mobs in sight" walk went left. `runs/rain_base` (2 min, start x 1118): 25 walks left / 1 right, 21 % of ticks
  left of the left portal (x < -465).
- **Fix:** `NavMap.spawns` (map.json mobs, not hidden) + `NavMap.spawn_center(y)` = argmax of a gaussian density
  (`Nav.spawn_bw` 300) over spawns within `Nav.spawn_level` 80 of our feet (our floor + its pits), cached.
  `Brain._spawn_way`: nothing in sight and > `Nav.spawn_home` 300 px from it -> walk there (no standing on the
  way; logs "walking X, toward the densest spawns"; stat `spawn_walks`); inside -> the usual 2-3 s walk + stand.
  Idle-jump bursts hop toward the centre when off it and end early before a hop would leave the area.
  `Nav.seek_spawns = False` switches it all off. Computed per map from its own map.json; the runner logs
  `spawns: N points, densest around map x X` at every hunt start (Brain + navmap are new per hunt / F7 map).
  Rain-Forest: centre x 852. Tests: `tests/test_spawns.py`; `test_jump.py`'s fixture turns it off (jump tests
  stand at x -400 on purpose).
- **Live `runs/rain_spawn2`** (2 min, start x -594): crossed right in ~20 s, then median x 942, 91 % of ticks at
  x > 300, 1 % left of the portal (was 21 %); 18 kills (rain_base 21). `runs/rain_spawn1` is invalid: the user's
  old `serve` was hunting at the same time (two bots on the keys -> "blocked walking right" on open floor).
- **Never run `run` while a `serve` is hunting** - check `Get-CimInstance Win32_Process -Filter "Name='python.exe'"`.

## Session 13 (2026-11-02, 884 tests)
- **Looting is OFF by default** (the user will work on loot later down the line; no pet either since 2026-11-03). `Perception.loot = False`: a kill -> a short randomized phase pause -> SEEK (no
  LOOT mode, no Z, no `pending_loot`, no walking pickup, `--loot-sight` ignored). `--loot` (run/serve) turns the
  old code back on; `--loot-sight` needs `--loot` too. Gates: `Brain._go_loot`, `_leave_loot`, `_sight()`.
  Tests: `tests/conftest.py` runs every test with loot ON (they cover the loot code) unless marked
  `@pytest.mark.loot_off` (3 new tests check the off default).
- **`serve` now watches for the Lie Detector while idle between hunts too** (before: only during a hunt, so one
  right after F8 / a stop went unnoticed). Siren until gone + `runs\manual\lie_idle_<time>_<n>.png`; only looks,
  never sends a key. Before the first F7 the screen is measured with the console possibly in front (see
  `Screen.calibrate`) - if that ever misses one, run `watch` alongside as below. Not live-tested yet.

- **A 3rd kind of Lie Detector (2026-11-02 14:07, the user's screenshot, Rain-Forest):** a translucent blue box in
  the centre, white "Question in 10 seconds" / "Answer within 10 seconds" (a quiz, no window). Template
  `assets/lie_detector_question.npy` (the words "Question in"), in `liedetector.NAMES` - so `watch` and `serve`
  see it. 1.00 on the screenshot, best 0.52 on 11,833 other frames. Only one sample: if it's ever missed, grab
  frames of it. Today's Lie Detectors: 10:24, 11:05, 11:43, 13:05 (blue mini-game), 14:07 (quiz).

**Safety first - before ANY live run or series, start the Lie Detector watcher in the background** (session 9: a
Lie Detector came up seconds after a run ended, nothing was watching; the user had to catch it):
```
..\auto-maple\.venv\Scripts\python -m maplebrain watch runs\watch --seconds 14400
```
(run_in_background; siren + PNG in runs\watch on detection; the game must be visible - not covered by a window).
When the user reports a missed Lie Detector: check thoroughly (every frame, the LAST frame, tick gaps, focus
pauses) and show evidence - don't brush it off as "between runs" after a quick scan.

**Where we stopped:** the user's 10 x 1-min series (`runs/accN`, analyse + fix after each) was paused after acc3
(acc1 7, acc2 7, **acc3 12 kills/60 s**). Then the user moved to **East Rocky Mountain I (map 10004050)** and
hunted with `serve`; their report there ("far targets at the screen edge are often not acquired") -> slope fix
(session 9 notes below), **not live-tested yet**. Ask the user which map to continue on; resume the series as
acc4..acc10. Commands (always from `C:\Users\Yoav\dev\maple-work`, elevated console - a relative venv path from
`~` fails):
```
..\auto-maple\.venv\Scripts\python -m maplebrain run runs\acc4 --seconds 60 --attack space --jump shift --pickup z --map 10004040 --loot-sight
..\auto-maple\.venv\Scripts\python tools\acc\analyze.py runs\acc4
..\auto-maple\.venv\Scripts\python -m maplebrain serve runs\manual --map 10004050 --attack space --jump shift --pickup z --loot-sight --frames
```
(game in front; mouse OFF the quickslots; HP potions on Del, MP on End; `space` = Power Strike.)

**Character / setup now:** JenkinsJob, **Warrior (Swordsman) lv ~13-14**, `space` = Power Strike (MP; potions
at 20 % are fine). EXP points are past 1,000 ("EXP. 1,201") - the reader handles the comma since session 9.
Maps: Perion Street Corner `10004040` (Stump 6, Dark Stump 11, Snails); East Rocky Mountain I `10004050` (Blue
Snail 3, Red Snail 5, Stump 6, Dark Stump 11; slopes, many platforms/ropes). Other maps: look up ids with
`(gc assets\mcw\manifest.json | ConvertFrom-Json).maps.PSObject.Properties | ? { $_.Value.name -like '*X*' } | % { $_.Name + ' ' + $_.Value.street + ' / ' + $_.Value.name }`.

**How to measure a run:** `tools/acc/analyze.py runs/X` -> EXP gains (true kills; must equal `kills`), outcomes,
HP hits (drop >= 2 % within 0.4 s) with what we held and the target dx, every walk->swing (dx, closing speed, HP
lost after), "SEEK with a mob sprite on screen" share. `tools/acc/montage.py runs/X t0 t1 out.png` -> crops
around us with target box/src/EXP/actions per frame (write PNGs to the scratchpad with Windows paths for cv2).
Also useful: offline `SpriteDetector.find` on `frames/` vs live `sprite_mobs` (perception misses); replaying
`ticks.jsonl` through a fresh `Brain` (`_pickable`/`_fair`/`_allowed` per seen mob).

**Open leads for targeting accuracy / kill rate (most promising first):**
1. **Live-test the slope fix** on East Rocky Mountain I (mobs up the slope at the left edge should now be
   targeted); watch fps (perceive 47 -> 75 ms there).
2. **Speed** (the bots react faster): fps ~12 on Perion, ~11 expected on East Rocky. The camouflage scan cost grows
   with band height. Ideas: scan the upper (slope) strip only every other frame / only far from us (the slope rule
   needs |dx| >= rise / 0.3); scan every other frame + tracker in between; fewer duplicate poses.
3. **A Stump touching our body is not detected** (acc3 18.64 s: scan 0.51 < 0.65, our sprite covers it) -> it
   hit us while we walked to a farther one. Idea: lower threshold within ~70 px of us, or mask our body out.
4. **Own name tag lost -> "hidden" back-out + ~3 s avoid** also drops targets (acc1: 3 self_lost). Agreed plan
   below ("own name tag"). **Clouds fixed (2026-11-01, separate session):** drifting clouds on East Rocky
   (manual 20261101_225745_2 286 s) washed the tag's dark box -> score 0.38-0.47 with the tag still readable ->
   "hidden? backing out" spam. `selfpos.find_self` now matches **high-passed** gray (frame - GaussianBlur sigma 2)
   with flat windows (std < 3) excluded; thresholds 0.66 full / 0.64 near (own median 0.91, p5 0.75; other
   players' tags <= 0.59 over 11.5k frames of 30+ runs). That run: tag-lost frames 60 -> 2 (real overlaps by a
   mob tag), 0 position changes, +448 frames found overall, ~4 ms. Fixtures `self_under_cloud*.jpg`. Not
   live-tested yet. Remaining tag losses = real occlusion (mob tags, screen edge) -> still the body/minimap plan.
5. Step-backs vs Stumps now fire at centre dx 47-56 (edge gap 34-43, same as snails) - fine so far; watch them.
6. **others_kill_wait_s 0.4 s**: one EXP gain came 0.6 s after "killed by someone else" (perion6 174.7 s).
7. **Damage share metric**: a full Stump ~3-10 points at lv 13-14; log per-kill points to compare with the bots.
8. Real map localization (minimap dot -> map coords + footholds): x fits on map 10004050 (dot origin 26, ~16.5
   map px per minimap px), y was ~108 px off from the canvas match -> needs calibration over several floors. The
   base for jump & drop / ropes; would replace the slope heuristic with "connected walkable ground".
- The user rejected kill-steal avoidance (don't propose avoiding mobs others fight).

## Session 12 (2026-11-02, 806 tests) - the whole game offline + map recognised on F7 (not live-tested)
The user: "init phase on F7: check the map; known -> go; unknown -> download it" -> chose **download everything
upfront, all sprites too**, then recognise the map at runtime.
- **`assets update --all`** (`gamedata.fetch_all`, resumable): 335 maps (12 "Up and Up" event maps 404 on the API)
  + all 118 mobs (also ones no map spawns), 45 MB in `assets/mcw`. (Session 17: gone - `assets build` from the client.)
- **`nav/identify.py` `MapIdentifier`**: the screen minimap is NOT the raw canvas (drawn semi-transparent + blurred:
  screen ~ 0.45-0.6 x canvas + offset; canvases ~40-50 % transparent), so colour error and plain correlation both
  failed (Henesys Townstreet - one house - "matched" every minimap). What works: (1) **window frame fit** - the
  bright window border sits 1 px outside the canvas; every canvas size tried at every spot by box sums; top and
  bottom edges must be > 50 brighter outside, sides on average (A Split Road's portal dots against the right edge
  cut it to 34); (2) masked correlation at that spot, then a **3 % trimmed** correlation (fit gain/offset, drop the
  worst pixels = markers). Look-alikes exist at the same size: East Rocky Mountain I vs IV (lead 0.13), Snail
  Hunting Ground III vs Hot Sand. Decision over 3 frames ~0.25 s apart: score >= 0.5, lead >= 0.05.
  Offline: 200 F7-like trials over 42/50/Perion/East Rocky runs -> **0 wrong**, misses only with the inventory over
  the minimap and the old squeezed-capture run. ~0.3 s per frame (~1 s per F7).
- **Runner**: no `--map` -> each F7 (and `run` start) calibrates, identifies, loads the map (sprites + NavMap +
  locator, cached per process) and logs `map recognised: <id> <street / name>, score, (next: ...)`. Can't tell ->
  **no hunt**, falling chirp, the reason logged (`can't tell which map this is: ...`); F7 again retries. `--map`
  still fixes the map (no recognition).
- Tests: `tests/test_identify.py` (fixtures `tests/fixtures/mapid/`: 3 frames each of 42, crowded 50, Perion, East
  Rocky + inventory-covered; needs the full download), runner tests for F7 init. Suite now ~31 s (was ~11).
- **Live (user, serve, Rain-Forest East of Henesys 10001070, windowed 2560x1440 -> `game picture at x (0, 2560)`):**
  recognised at F7 (score 0.71, 1.3 s), hunt 1 3 kills/40 s. Hunt 2: 0 kills - another player on the same Pigs
  AND **Pigs missed by the sprite quick check**: it tried only the stand_0 pair and cut at 0.45; Pig poses differ a
  lot (stand_0 0.44 where stand_2 0.75). **Fixed (`SpriteDetector` quick_cover 0.5, quick_gray):** representative
  poses by greedy cover of the pose-similarity matrix (Snails 2, Pig 5, Ribbon Pig 6, Stumps 8), tried in gray,
  then in colour the best one's look-alikes first. Offline vs exhaustive (all poses) reference, min_score 0.65:
  Pig hunt 2 22 -> 52/52, hunt 1 47 -> 173/177, 17-24 -> 33-42 ms; Perion 242 -> 245/245 (59 ms), East Rocky,
  42, 50 unchanged in recall and speed; 0 extra detections anywhere. Fixtures `ribbon_pig_{stand2,hit,move}.jpg`.
  Not live-tested. (A parallel session fixed EXP kill credit in brain/config - see its notes.)
- **Next: live check** - `serve runs\manual --attack space --jump shift --pickup z --loot-sight` (no `--map`), F7
  on Perion / East Rocky, then on a map never hunted before; watch the console line. Minimap must be open and
  uncovered at F7.

## Jumping work: START HERE (state 2026-11-02 ~01:35, 871 tests green)
**The user's scope now:** map **10001070 The Rain-Forest East of Henesys** (Pig 8 / Ribbon Pig 10), **ground floor
only - no platforming, no ropes/ladders yet**. Wanted: (1) `shift` = jump; (2) jump at a jumpable step on the floor
(here: the two 60 px-deep pits, platform 49 x 39-231 and 91 x 849-1041, floor y 215); (3) a few jumps when idle;
**(4) every jump moves in a direction** ("important - moving a certain direction when jumping"). The user said they
may revert all jumping and stay grounded: keep it isolated, every change revertable (list below).

**Status - all 4 built, live-tested in rain1-3 (3 min each, `runs/rainN`):**
- **Step jumps work live (rain3): 9 fired early while walking, 0 stalls in the nook** - after the fix of rain1/rain2
  (no minimap position: party dots, see below). The user's complaint "stuck in the nook, other bots jump on it
  seamlessly without stopping" is answered by rain3 - **not yet confirmed by the user's eye** (LD interrupted).
- **Idle jumps: 3 in rain1, 0 in rain2/rain3** - each burst holds one direction until landing. Never yet watched by
  the user: ask whether they look human (burst size 1-3, every 10-30 s, alternate directions).
- Blocked fallback (not moving 1 s -> one running jump, then the old avoid): fired 7/9 times in rain1/rain2 (when
  position was missing), 0 in rain3. Map edges / walls > jump_height: no jump (the map knows).
- **rain3 got a LIE DETECTOR at 165.7 s** (3rd 3-min run there in ~20 min, first runs with jumping, in a party). The
  bot stopped as designed. **The `watch` process was killed at the user's request: start it before any run.**

**How it works (where to look):**
- `maplebrain/nav/localize.py` `MinimapLocator`: minimap canvas by template match (sub-pixel origin, `nav.canvas_score`
  0.4 - Rain-Forest scores 0.47-0.62 at (50, 72)), dot -> map (x, y), `NavMap.platform_at` (tries +-8/16 px: x is
  16 px coarse and ~7-15 px right of truth on this map). Perceiver -> `obs.map_pos / platform / rope` (ticks.jsonl).
- `perception/hud.py minimap_dot`: **hue >= 23, area >= 6** - party members' orange dots (hue 18-19, rims ~20-22)
  made a 2nd 'dot' -> no position at all in rain1/rain2. The user plays **in a party** now.
- `nav/navmap.py NavMap.step_ahead(platform, x, dir)` -> (distance to the closed end, rise beyond; inf = map edge).
- `brain/brain.py`: `_step_jump` (end of `_step`: holding left/right, 4 < rise <= `nav.jump_height` 70, distance <=
  random 12-40 px -> Tap(shift) with the walk key still down; 3 failed tries -> avoid that way), `_block_jump` /
  `_block_jump_ok` (in both blocked branches), `_idle_jump` + `_walk_on` (standing phase), `_jump` (cooldown 0.8 s).
  Config `Timing.jump_* step_jump_* block_jumps idle_jump*`, `Nav.*`. Stats `jumps step_jumps block_jumps idle_jumps`.
- Executor: a Tap of a non-movement key keeps a held walk key down -> running jump (no executor change needed).
- Tests: `tests/test_jump.py` (real map 10001070), `test_navmap.py`, `test_localize.py`, `test_hud.py` (2 party-dot
  tests: a rain1 fixture + a synthetic raw-frame one that fails on the old filter).

**Commands** (elevated, from `C:\Users\Yoav\dev\maple-work`; game in front; character on the Rain-Forest floor):
```
..\auto-maple\.venv\Scripts\python -m maplebrain watch runs\watch --seconds 14400          # FIRST, in the background
..\auto-maple\.venv\Scripts\python -m maplebrain run runs\rain4 --seconds 180 --attack space --basic-attack c --jump shift --pickup z --map 10001070 --loot-sight
```
Analysis helpers (scratch, run with `PYTHONPATH=.`): `runs/jump/tmp/relocate.py RUN MAP [-v]` (re-localize saved
frames offline), `runs/jump/tmp/stuck.py RUN MAP` (position + walk key before each 'blocked' event),
`runs/jump/tmp/check_moves.py` (Perion rope graph vs the user's recorded moves). In the log: grep `jump`.
Check `obs.platform` is non-null in most ticks first - if not, localization broke (save a raw PNG of the minimap:
JPEG frames hide colour problems, rain2's dot failed live but not on its JPEGs).

**Next steps (ask the user which):**
1. A 4th run with the watcher on, the user watching: confirm "seamless" pit exits and idle jumps look human.
2. Jump *into* a target's direction when it's up the step (now only walking triggers it - fine so far).
3. Unify the 16 px x bias per map (Rain-Forest x reads ~7-15 px right; Perion fit was +1.2 minimap px): a per-map
   marker offset, or fit it live from wall contacts.
4. Later (user's call): platforms/ropes - the graph (`route()`, rope nodes: grab/exit/let_go/leap) exists and is
   tested on Perion, no executor/brain use yet (see Session 11 below).
**Not this work (another session owns it):** Rain-Forest targeting ("very bad, walks to map edges, indecisive" -
the user); that session found party-EXP 'kills' at dx 400-1100 (`Timing.kill_credit_s`, `Target.swung_at`,
stat `foreign_exp`) and a Ribbon Pig quick-pose miss in `perception/sprites.py` - **don't edit those**; both
sessions edit brain.py/config.py: only exact string replacements, never whole-file writes.

**Revert (jumping only, keep localization):** in brain.py remove `navmap`, the jump fields, `_idle_jump _jump
_step_jump _block_jump _block_jump_ok`, `+ self._step_jump(obs, acts)` in `_step`, the two `_block_jump` branches,
the idle lines in `_walk_on`; config Timing jump block; `runner.py` Brain(navmap=...); `tests/test_jump.py`; the
test_brain.py edits (search `block_jumps`, `idle_jumps = False`, `2026-11-02`). **Keep the hud.py dot fix** (the
leash/blocked logic needs the dot; in a party it was gone). Full revert of nav: see 'To revert jump & drop entirely'.

## Session 11 (2026-11-01, 774 tests) - jump & drop, steps 1-2 on Perion Street Corner (offline, no live run)
The user chose to build jump & drop on **Perion (10004040)**. Built (no brain changes yet; nothing live-tested):
- **`maplebrain/nav/navmap.py` `NavMap`**: platforms = walkable foothold chains (x1 < x2; x1 == x2 wall, x1 > x2
  ceiling), id = leftmost foothold id. Ends open unless a wall rises above the surface or the map ends there (the
  15 px stubs hanging under small platforms don't close them). Links by 4 px sampling: `walk` (surfaces meet),
  `fall` (walk off an open end), `drop` (down+jump, first floor below), `jump` (dir 0 straight up through a
  platform <= `jump_height` above; dir +-1 walking jump landing ~`jump_reach` ahead, never lower than one jump
  height), `rope` (foot platform -> the platform at its top, rope top sits 0-10 px under that surface; both ways).
  `platform_at / below / rope_at / route()` (Dijkstra, seconds). Config `Nav` (jump_height 65, jump_reach 55,
  rope_grab 80, climb_speed 90 - **all guesses until measured live**).
- **Perion facts**: ground floor = platform 54 (x -1373..2543, y 1905-2145, closed both ends). **No jump from the
  ground: every platform is >= 180 px up -> the only ways up are 8 ropes** (x -980, -124, 668, 1808, 2166, 2421;
  + 165->83 x 1732 ladder, 191->128 x -813). Small 136 px platforms form 60 px stairs (jumpable). All 31 platforms
  reachable from the ground. Many ropes hang 170+ px over the ground (ungrabbable; mobs only).
- **`maplebrain/nav/localize.py` `MinimapLocator`**: finds the minimap canvas (map.json miniMap) by template match,
  **sub-pixel** (the 3440->1366 scaling puts the whole frame at x 6.05 in some runs and 6.68 in others - 1 minimap
  px = 16 map px), map = (dot + box corner - origin + marker) * 2^mag - (centerX, centerY). Marker offset fitted:
  `marker_dx 1.2` (on the x=470 rope, 173 perion4 frames, median 0.4 px), `marker_dy 7.25` (floors, median 2.4 px).
  All 7054 recorded Perion frames: 95.4 % on a platform, 2.4 % rope, 2.2 % air, 1 no dot.
- **Bug fixed: `MINIMAP_BOX` (x <= 210) cut off Perion's 243 px canvas** -> no dot on the right ~640 map px (828
  of 7054 frames). With a locator the dot box = the canvas (same corner, so `obs.dot` keeps its meaning; not past
  the canvas' bottom: game world there, a yellow pixel made a 2nd dot). Canvas positions: Perion (6, 72), East
  Rocky (30, 72), map 50 (6/28, 104) - always found, never hard-coded.
- Observation now has **`map_pos`, `platform`, `rope`** (in ticks.jsonl) whenever `--map` is given; the locator
  resets per hunt (serve re-measures the screen crop on each F7).
- Tests: `tests/test_navmap.py` (real Perion map.json), `tests/test_localize.py` (fixture
  `minimap_perion.npz`: 6 minimap crops - platform 174, ground, far right, rope 470, air, yellow under canvas).

**Live measurement (same session): `runs/jump/20261101_234718_2`** - the user jumped around Perion for 58 s with the
new **`serve --observe`** (records frames + map position, never presses or releases a key - Keyboard.release_all
would cut the player's jumps). Findings:
- Localization works live: the platform/rope timeline matches every montage frame checked (runs/jump/inspect).
  The minimap dot moves in **16 map px steps** (x and y), updates every tick.
- Jumps: 60/64 px platform jumps always land; ground hops peak 64-80 px; single walking jump 80-112 px ahead,
  ~0.6 s air; climb 128 px/s; ropes grabbed from the ground with their bottom 41-43 px up, 0.3-0.4 s after take-off.
  Config set: jump_height 70, jump_reach 85, climb_speed 125. Walking jumps may now land up to 2 jump heights lower.
- **The user moves rope to rope** (-492 -> -355 -> -275 -> 174 -> -25 -> 151 -> 252 -> 362 -> 470 -> 148; side
  jumps of 80-176 px, losing 16-96 px of height), jumps sideways from a platform onto a rope beside it (174 -> -25,
  162 -> 920, 186 -> 764) and off a rope onto a platform. **NavMap can't express this** (a rope is only "foot ->
  top"). -> **Done (2026-11-02): ropes are graph nodes** (below).
- **Stacked platforms < ~25 px apart are ambiguous** with 16 px steps (130/199 at x -968: 19 px; ledges
  113/121/124/127). Fix idea: continuity - the platform only changes after an air phase / a link's landing zone.

**Ropes as nodes (2026-11-02, 786 tests; the user said they may revert all of jump & drop and stay grounded):**
rope node id = -1 - index in `NavMap.ropes` (`rope_id / rope / is_rope`); a position is x on a platform, y on a
rope. Link kinds now: walk, fall, drop, jump, **grab** (platform -> rope, jump + up, straight or sideways within
jump_reach; rope bottom <= rope_grab over our feet), **descend** (top platform -> rope, down), **exit** (rope -> the
platform at its top), **let_go** (rope -> what's under its bottom), **leap** (rope -> nearest rope <= rope_leap 110
px that way, caught ~leap_drop 40 lower; or rope -> the highest platform 40-80 px out). `route(src, pos, dst,
dst_x)` and `landing(link, t)` handle both. 21 of the user's 23 recorded moves are links (the other 2 were double
leaps, each hop is a link) - `test_rope_moves_seen_live_are_links`. Routes: ground -> 71 = grab -124, leap -25,
exit (was a 1000 px walk to -980); 174 -> 148 = the user's own path over 5 ropes. Config: grab_body 50,
rope_leap 110, leap_drop 40, leap_land 60. Check script: `runs/jump/tmp/check_moves.py` (run with PYTHONPATH=.).

**To revert jump & drop entirely** (the brain never uses any of it): delete `maplebrain/nav/`, `tests/test_navmap.py`,
`tests/test_localize.py`, `tests/fixtures/minimap_perion.npz`; remove `class Nav` + `nav:` from `config.py`; in
`perception/perceiver.py` drop `locator` / `_locate` / `map_pos, platform, rope` (back to `obs.dot =
hud.minimap_dot(frame)`) - **but that brings back the clipped-dot bug** (no dot on Perion's right 40 minimap px);
in `runtime/runner.py` drop `Rig.locator` and the NavMap/MinimapLocator setup. `hud.minimap_dot(frame, box=...)`
and `serve --observe` (`_NoKeys`, test in test_runner.py) are harmless to keep.

**Jumping in the brain (2026-11-02, 851 tests, NOT live-tested yet)** - the user: start on **The Rain-Forest East
of Henesys (map 10001070**, Pig 8 / Ribbon Pig 10; floor y 215 across x -759..1569 with two 60 px-deep pits:
platform 49 x 39-231 and 91 x 849-1041; higher platforms only by rope - out of scope), **no platforming, no
ropes**: (1) shift = jump; (2) jump at a jumpable step on the floor; (3) a few jumps when idle; "important -
moving a certain direction when jumping". Built:
- `NavMap.step_ahead(platform, x, dir)` -> (distance, rise) of the closed end ahead (inf = map edge / no floor
  beyond; None = open end, walk off). Brain gets `navmap` (runner passes the locator's).
- `Brain._step_jump`: holding left/right on a known platform, a step with 4 < rise <= nav.jump_height (70) within
  a random 12-40 px (`step_jump_min/max`) -> Tap(shift) with the walk key still down (running jump). One press per
  `jump_cooldown_s` 0.8; after `step_jump_tries` 3 failed tries -> that way is avoided like a wall.
- Blocked (not moving 1 s): first `block_jumps` 1 jump (walk key down), then the old avoid - unless the map says
  the wall ahead is too high / the map edge (no jump). Works without a minimap too.
- Idle (standing for a spawn, `idle_jumps` True): after 2-8 s a burst of 1-3 jumps, **each moving one way** (hold
  the direction, jump, hold until landing ~0.8 s, release); pause 0.15-0.8 s after landing between jumps; next
  burst after 10-30 s in the other direction (stays put; never into an avoided way / off the leash).
- Stats `jumps / step_jumps / block_jumps / idle_jumps`. Tests `tests/test_jump.py` (real map 10001070); old wall
  tests allow one extra blocked period (the jump try); the two idle walk-then-wait tests run with idle_jumps off.
- To revert only this: `Brain.navmap` + jump fields/methods (`_idle_jump _jump _step_jump _block_jump
  _block_jump_ok`), the `_step` dispatch `+ self._step_jump`, the two `_block_jump` branches, `_walk_on`'s idle
  jump lines, Timing `jump_* step_jump_* block_jumps idle_jump*`, tests/test_jump.py, the 5 test edits in
  test_brain.py (search "2026-11-02" / "idle_jumps = False" / "block_jumps").
- **rain1 (3 min, map 10001070): 19 kills; 10 jumps = 7 blocked-jumps + 3 idle, 0 step jumps.** The user: "it got
  stuck in the nook (pit 49), other bots jump on it seamlessly without stopping". Causes, all fixed (861 tests):
  1. **No minimap dot in all 1617 ticks: the character is in a party** - party members' orange dots leak 2-5 px of
     'yellow', 'exactly one dot' failed -> `hud.minimap_dot` needs area >= 10 (ours 16-24). This also disabled the
     leash/blocked-by-minimap logic in any party. Test `test_minimap_dot_with_party_members_on_the_map`.
  2. Canvas match 0.49 < 0.5 (small busy minimap, right spot (50, 72)) -> `nav.canvas_score` 0.4.
  3. x reads ~7-15 px right of truth here; at a wall that's the wrong side -> `platform_at` tries +-8/16 px when
     nothing matches; step jump accepts readings up to 20 px past the wall.
  Replay (`runs/jump/tmp/stuck.py runs/rain1 10001070`): 6 of 7 stalls began standing in pit 49's left corner (x ~46,
  wall 39) then walking left -> now jumps on the first walking tick. Offline relocalization of rain1's frames:
  P49 256 / P71 201 / P48 49 / air 57 (real jumps/falls). Note: the game picture measured x (0, 2560) this run.
- **rain2 (3 min): 25 kills, 9 jumps = all blocked-jumps, 0 step jumps again**; ended HP 27 %, MP potions used up
  (plain attack). Live ticks had a dot in only 23 of 1903 (offline on the JPEG frames: every frame) - in raw frames
  the party members' orange dots leak more 'yellow' than in JPEG, so the area >= 10 filter isn't enough. Measured
  hues: party dots 18-19 (max 20), ours 26 (max 28); the filter started at hue 20 -> **fixed: hue >= 23, area
  >= 6** (same or better on every recorded Perion/Rain frame; synthetic raw-frame test fails on the old filter).
  Raw-vs-JPEG is the likely cause, unproven: if the next live run still lacks dots, save a raw PNG of the minimap.
- **rain3 (2026-11-02 ~01:27-01:30): the minimap fix works live - 9 step jumps fired early, 0 blocked-jumps (no
  stall in the nook); 20 kills. LIE DETECTOR at 165.7 s** -> the bot let go of the keys and stopped (siren until
  the window was gone, 180.1 s). The `watch` process caught it again at 01:30:03; **the user asked to stop the
  siren -> watch (PID 26064) killed: no watcher running now - start one before the next run.** Context: 3rd
  3-min run on this map within ~20 min (rain1 01:0x, rain2, rain3), all with idle/step jumps, in a party.
- **THE USER (2026-11-02): on the Rain-Forest the TARGETING IS VERY BAD - walking constantly to the map edges (seen
  in the recordings rain1/rain2), indecisive in attacking, overall bad.** rain1: 9 "lost target before reaching it",
  rain2: 14; many far targets (dx 400-1000) chosen and switched ("closer mob ... switching"). Not analysed yet -
  needs its own session (Perion's tuning doesn't carry over: Pigs, an open flat map, other players' pets/mobs?).
- **Rain-Forest targeting analysed (2026-11-02, session maple-work-41, 866 tests, not live-tested):**
  1. **FIXED - party EXP = fake kills.** In a party, members' kills raise our EXP every ~2 s (even in SEEK with
     nothing on screen). Every EXP change during an engagement was credited to our target: 11/19 (rain1) and 17/24
     (rain2) 'kills' had the target 100-1170 px away (rain2 144.0 s: engage dx +964, 'kill' 0.18 s later, walked
     964 px to 'loot' it) = the walking to the map edges + the 'hit by something unseen' after each. Now EXP counts
     only if the target is within hold_max or we swung at it in reach within `kill_credit_s` 1.5 s
     (`Target.swung_at`); otherwise log 'not our kill (party share / another mob)', re-base, stat `foreign_exp`.
     Test `test_party_exp_is_not_a_kill_of_a_far_target`; `test_far_loot_is_not_worth_walking_to` now marks the
     target as hit. NB `tools/acc/analyze.py`'s 'EXP gains must equal kills' doesn't hold in a party.
  2. **FIXED by the F7-init session (quick_cover 0.5 default, see Session 12): the quick pose gate dropped walking
     Pigs.** Verified on these 6 frames: Ribbon Pig found 0.80-0.88 in all 6 (was 1). rain2 001143-001158: Ribbon Pig 0.36-0.44 on the stand_0 pair (< quick_score
     0.45 -> rejected before the move poses), 0.80-0.88 with quick_score 0 in every frame, pit included -> 'lost
     target before reaching it' (14 in rain2). Fix: quick set = stand_0 + move_0 pairs (or quick_cover).
  3. Party members' drops are visible to us (not private in a party): SEEK walks to them ('drop seen at dx +414').
     Loot is the user's topic - left alone. The flower 'Snail' with a tag is a pet, not a mob.

**Next (jump & drop), if kept:** 4. Executor actions per link kind (Jump(dir), Drop = down+jump, Grab = jump(+dir)
+ up, Climb up/down, Leap = jump+dir while holding up for a rope) with humanized timing + a NAVIGATE phase following
`route()`, landing checked via `obs.platform` / `obs.rope` (retry once, then avoid the link). First use: back to
the ground when on a platform / route to mobs seen on other platforms. Before that, maybe the continuity fix above.

## Session 10 (2026-11-01, 767 tests) - out of MP: plain attack (live OK), used-up potions
- The user: out of MP **and** out of MP potions -> main attack `c` (plain attack) instead of `space` (Power Strike);
  enough MP again -> `space`, until out of MP again. Built: `Brain._pick_attack` each tick (before potions):
  MP < `safety.basic_below_mp` (now 0.025, see below) and `not obs.mp_potions` -> `attack_key` = `keys.basic_attack` ("c", CLI
  `--basic-attack`); back at MP >= `skill_again_mp` (now 0.045) or MP potions seen again. Log lines "plain attack (c)" /
  "skill attack again (space)", stat `basic_switches`. `_swinging()` treats both keys as a swing. Not live-tested.
  Thresholds are bar fractions (no absolute MP read): tune from the user's max MP / Power Strike cost.
- **Live: it didn't switch at first** - the quickslot keeps the potion icon with a "0" when the last one is used
  (`runs/manual/20261101_233227_1/inspect/slots.png`), so `slot_filled` stays True: the bot pressed End every second
  and the 45 % HP stop could never fire either. Fixed: each potion press must raise its bar by `potion_gain` 0.03
  within `potion_verify_s` 0.7; `potion_fails` 2 misses in a row = used up (`Brain._have`, stat `potions_out`), one
  probe press every 20-40 s (restock). 763 tests (+ test_localize.py from another session, failing, not ours).
  Live `runs/oom1`: used up at 28.4 s -> C; one MP misread 1 % -> 18 % flipped back to space for ~4 s (to check).
  `runs/oom2`: used up at 7.3 s, then **every swing Hold(c)** (39, no space), 3 kills, probe at 42 s.
  **fps 2.7-3.7, perceive median ~258 ms** (normal ~25 ms on Perion) - not this change (brain only); another
  session's scratchpad `val.py` was running at the same time. Recheck fps with nothing else running.
- The user: "didn't come back to space although I had enough MP". oom2 MP was 13-29 of 275 and the back-to-skill
  line was 15 % (41 MP). Measured over past runs: one Power Strike drains 1-2 bar px = ~4-6 MP. Now
  `basic_below_mp` 0.025 (~7 MP), `skill_again_mp` 0.045 (~12 MP). 767 tests. Replay of oom2's MP: space all run.
  `runs/oom3`: MP 28-32 % (regenerated) -> space only, no switch to test; 8 own-tag losses, fps 3.5 (still slow).
- **Live-confirmed `runs/oom4` (the user: "great feature, seems to work")**: MP potions used up at 7.4 s; space
  at MP 5 %; C at 20.9 s (MP 1 %); probe End at 27.7 s; space again at 44.6 s (MP 5 %, a cast landed: 5 % -> 2 %);
  C at 48.1 s; 5 kills / 60 s. Done.
- **OPEN: fps 3.2-3.7 in oom1-4** (acc3 had 12.5): perceive median ~260-294 ms (`timings.perceive_ms`, already in
  ms). Not the attack/potion change (brain only). Suspect: another session wired `nav.localize.MinimapLocator` /
  `NavMap` into the runner + perceiver (`map_pos`, `platform`; runner.py/perceiver.py edited 23:36-23:44 while
  these runs happened) - profile perceive with and without the locator before the next accuracy run.

## Session 9 (2026-11-01, 711 tests) - accuracy series on Perion (stopped after acc3), East Rocky Mountain I
The user asked for 10 x 1-min runs back to back (`runs/accN`, analyse + fix after each). Stopped after acc3:
the user reported a missed Lie Detector (bottom right, the known panel shape). The user said it came "during the
last 1m run"; acc3's last frame (65.2 s) is clear and every frame of acc1-3 scored < 0.8 (also inverted / edge /
multi-scale) -> it came up seconds after the run's limit, when the bot had exited.
- **perion7** (3 min): bot logged 4 kills but the true number was ~18: **the HUD writes "EXP. 1,012" from 1,000
  points on** - the reader read nothing past 996, so every later kill became "killed by someone else".
  Fixed: `hud.exp_points` picks the digit count from the '[' position allowing 5 px commas (`EXP_COMMA`);
  fixture `tests/fixtures/exp_points_comma.npz`; all 788 perion7 frames read, monotonic.
- **Face tanking (the user: "stops too late against a Stump walking at us")**: zones are centre to centre and were
  measured on 35 px snails; Stump boxes are 62 px -> everything ~13 px late. Fixed: `Zones.mob_width` 35, the fight
  measures to the target's edge (`Target.wide`); `anticipate_s` 0.3 -> 0.45 (Power Strike lands ~0.3-0.5 s after
  the press). Test helper `mob()` default width now 35 (real snail width).
- **Hidden in reach**: a target last seen within hit reach may stay unseen `keep_close_s` 1.8 s (was 1.0) before
  "target gone" (acc1 38-39.6 s: our Stump covered by our body + a player, died to our hits 0.5 s after we left).
- Results: acc1 7 kills/60 s (2 hits taken), acc2 7 (1 hit, all swings vs Stumps at 80-112 px, no damage),
  **acc3 12 kills/60 s**, ENGAGE 74 %, 0 lost, 1 hit. Tools: `tools/acc/analyze.py runs/X` (EXP gains, outcomes,
  hits, walk->swing dx), `tools/acc/montage.py runs/X t0 t1 out.png`.
- **Lie Detector miss explained**: it came up seconds after acc3's 60 s limit (last frame 65.2 s clear) - the bot
  had exited. Built `python -m maplebrain watch [out] [--seconds]` (mss, LD check every 0.3 s, siren, PNG): run it
  in the background during every series.
- **East Rocky Mountain I = map 10004050** (Blue Snail 3, Red Snail 5, Stump 6, Dark Stump 11; tall
  map 2006x2061, 134 footholds, minimap magnification 4 = 16 map px per minimap px). The user's serve hunt
  `runs/manual/20261101_222747_1`: "targets far away at the screen edge are often not acquired" -> screen x 0-200
  had 7 detections in 261 s: **mobs up the slope at the left, 60-80 px above our feet**, cut off by the 75 px band
  and rejected as 'another level'. Built: `reachable_level(..., dx, climb_slope 0.3, climb_max 75)` + the sprite
  band reaches climb_max + tallest sprite. Offline: +36 real mobs on 314 frames (all checked: Blue/Red Snails,
  Dark Stumps), 0 false; Perion unchanged. Cost: perceive 47 -> 75 ms on this map (21 -> 27 ms on Perion).
  Minimap -> map coords tried: x fits (origin 26 in dot coords), y was ~108 px off from the canvas match - real
  localization needs a per-map calibration over several floors (jump & drop work).
- Found in acc3 18.64 s: a Stump touching our body is not detected (START HERE lead 3).
- perion7's stats were wrong (comma bug): its 28 "others' kills" included ~14 of ours.

## Session 7 state (631 tests)
**State:** loot by sight works live (pkg_sight3/4: "very good results") but is still **opt-in** (`--loot-sight`,
`loot_by_sight=False`); every test since pkg_sight2 ran with it on map 50. Ask the user before making it default.
Live command used: `python -m maplebrain run runs\NAME --seconds 300 --attack space --jump shift --pickup z --map 50 --loot-sight`
(game in front, minimap + quickslots uncovered, HP potions ("Egg") in the Delete slot - only 2 left at the end).
**Next live step:** rerun the 5-min test (pkg_sight6 stopped at 131 s, capture bug, now fixed - see below) and
watch for a Lie Detector.
**Open safety items the user was offered (not approved yet):** Lie Detector check while the game is NOT in front
(today paused = no check), a capture watchdog (pkg_sight5's ticks stopped at 106.6 s with no log line, probably
dxcam `get_latest_frame` hanging), Telegram alert (Future tasks).
**The user's plan:** start using skills and change locations/patterns, then see whether Lie Detectors drop
(see "Lie Detector triggers" below). Likely next feature: skill keys (attack skills/buffs, randomized use,
cooldowns) - ask which keys/skills. Roadmap otherwise: jump & drop → rests.
**Don't:** propose avoiding mobs other players fight (kill-steal avoidance - the user rejected it twice); blame
breaks or player reports for Lie Detectors (the user ruled both out).

### Session 8: Perion Street Corner (map 10004040), character is now a Warrior (Swordsman), 651 tests
New map: `--map 10004040` (Victoria Road / Perion Street Corner; mobs Snail 2, Blue 3, Red 5, **Stump 6, Dark
Stump 11** - hues 15-24 / 15-19, loaded fine). 221 footholds, 28 ropes. Find map ids:
`(gc assets\mcw\manifest.json | ConvertFrom-Json).maps.PSObject.Properties | ? { $_.Value.name -like '*X*' } | % { $_.Name + ' ' + $_.Value.street + ' / ' + $_.Value.name }`. Skills: not built yet (the user has them now).
**perion1** (3 min, --loot-sight): 6 kills, 15 killed by others, 7 "lost before reaching", 16.8 fps (perceive
median 44 ms). The user: "bad combat - indecisive targeting, other bots walk straight to the nearest mob";
"barely any loot picked, but picked while moving (minor success)".
- **Built: always the closest mob** (the user's rule, strict): while the target is out of reach, any pickable mob
  (fair, not past a wall/leash) closer than the target by `switch_margin` 20 px takes over, either side;
  `closer_cooldown_s` 0.4 against flip-flop; stat `closer_switches`. `_pickable()` shared with SEEK. A target in
  reach is never dropped for a closer one. Old test "a mob behind us does not distract" inverted on purpose.
- **Own tag lost 5x (up to 4.1 s)**: another player standing on us (tags overlap: "JenkinsJob" + "dfdfsafasf")
  plus drifting fog; even found frames scored only 0.61-0.63. Partial-template matching tried and rejected:
  other tags score up to 0.72 with half a template, ours 0.65-0.75 (`runs/perion1/inspect/tags.png`). Open.
- **hp_potions None for the whole run**: slots read fine offline (50 HP potions on Del, 30 MP on End), so every
  tick was skipped as "cursor over the quickslots" - the mouse was probably parked on them (GetCursorPos after
  the run mapped to (934, 700), inside QUICKSLOT_RECT). With None the 45 % stop fires although potions exist and no
  potion is ever drunk. Keep the mouse off the quickslots; TODO: log the cursor in ticks + warn when unread > 5 s.
- Loot: 1 pickup + 3 walk pickups in 3 min - to analyse next.
**perion2** (closest-target build): 2 kills, 18 others' kills, 9 closer_switches. The user: "back to the initial
problems: very hesitant targeting, missing targets, walking past mobs, face tanking; looting is bad".
**Root cause: the bot was nearly blind on this map** - 0.1-0.16 sprite mobs/frame (map 50: 1.65), 90 % of
frames with none. Stumps (hue 15-24) share the colour of Perion's rock: the hue blob = the whole floor, rejected
by size. **Built (653 tests): camouflaged mobs** (`SpriteDetector.camouflaged`: hue covers > `camo_share` 25 % of
the band; Shroom on map 50 = 18 %, Stumps 27-37 %) are found by shape: every distinct pose (both ways, stand_0 ==
move_0 deduped) slid over our own floor band at half res, peaks ≥ min_score (`_scan`); Stump/Dark Stump share one
scan (same masks, `shape_key`). Offline perion2: 0.16 → 0.57 mobs/frame (0.72 at the live 0.65 threshold, all boxes
checked = real Stumps), +~37 ms/frame on Perion only (maps 42/50 unchanged ~10-13 ms). Lower floors not scanned.
Fixture `tests/fixtures/perion_stumps.png` (both Stumps found). Rejected: stand-only scan (misses poses: a Stump
in move_1 scored 0.95 vs ≤ 0.51 for other frames), quarter-res scan + refine (slower, missed).
**Open: mob HP bars under Perion's fog** are washed out (S ~103 vs required > 235) → "no HP bar for us" quit our
own Stump 6x in perion2 (frames 7.3-8.8 s: bar + our damage numbers visible). Lowering S alone = thousands of
false bars on grass. A frame check (light border rows above/below) looked promising but saved JPEG frames are
unusable to validate (JPEG kills saturation: old detector finds 5 bars in 88 fight frames) → needs raw (PNG)
frames from a live run.
**perion3** (camo scan live): 1 kill; 0.39 sprite mobs/frame live (was 0.16), 14.2 fps, perceive median 56 ms.
8 × "no HP bar for us" (our own Stumps left after ~1.1 s, fog hides the bar) + 19 × killed by someone else
(very crowded). **Built (661 tests):** sprite mode keeps hitting an unproven target while its *sprite* is still
re-found (`Target.sprite_at`, `target_src == "sprite"` within 0.3 s), up to `sprite_proof_s` 6 s; a target only
tracked by template still gives up at `proof_s`. Kill = EXP as before.
**The user's decision (session 8): mobs by sprite only - no HP bar / name dependency (sprite mode).** Built, 665
tests: the perceiver skips `find_mob_bars` when sprites are on (`bar_mobs` = [], `target_has_bar` False); the brain:
proven = sprite matched (at engage + every `target_src == "sprite"`), so "no HP bar for us" can't happen; died =
EXP up and the target's live sprite no longer found (still found = EXP from another mob, fight on); others' kill
= death animation without EXP (unchanged); target gone = we hit it and its sprite is gone > `keep_swinging_s`;
"fighting us" (`_fighting_us`) = we've hit it. The old no-`--map` mode still uses bars. Next (offered, not
approved): own position without the tag - learned body looks + near-last-position search + minimap dot/vrBounds
(camera clamps at map ends: the character can hug a wall, not centred). Player tags stay (player vs mob/drop).
**perion4** (sprite only): 4 kills / 47 targets; 22 killed by others (map packed with fast bots - the user:
"they are faster than us and their targeting is spot on"), 0 "no HP bar", 11 own-tag losses. The user: targeting
much better, faster response, "but still too much thought"; a lone visible Stump missed at the start.
**Built after perion4 (675 tests):**
- The missed Stump: we stood on the slope (feet 511) - (a) the scan was limited to our own floor height, (b) with
  sky in the band the Stump share fell < 25 % → colour path (blind). Now: the scan covers the full band (incl.
  step-down) at `scan_scale` 0.375 (same recall as 0.5, ~40 ms; 0.25 = false hits), and **camouflage is sticky**
  per mob once seen in `camo_frames` 15 frames (one odd frame - a band of sky - flagged Blue Snail in a test).
  Fixture `perion_slope_stump.jpg` (perion4 11.2 s).
- **Mobs before loot** (sight mode): in LOOT any pickable mob in sight ends looting unless a drop is within
  `loot_vs_mob` 60 px (perion4 12-15 s: walked 555 px to a drop past a Stump); SEEK takes drops before mobs only
  within 60 px (was `loot_max` 120; the old mode keeps 120). Drops are private: SEEK collects them when no mob.
- Phase pause 0.15-0.5 → **0.08-0.25 s**.

**perion5**: 80 engagements (47), ENGAGE 56 % of the time (35 %), LOOT 4 %, 34 others' kills, 4 kills, 12.7 fps.
The user: "definitely much better"; **Perion stays the benchmark ("I want to compete here")**; some Stumps not
targeted immediately vs the bots. Found by replaying ticks.jsonl through a fresh Brain and asking `_pickable` per
seen mob (a useful tool; beware: a replayed walk with a recorded still dot = fake wall):
- **Drop zones** (45 px, 6 s, map x quantized to 15 px) rejected live Stumps near another's death spot → in
  sprite mode `_fair` is always True (a shape match is never a drop).
- **Leash** 60 minimap px blocked Stumps at +55 from start (stood 1.6 s; "past the leash") → `leash_minimap_px` 120.
- Remaining: the own-tag "hidden" avoid (~3 s per side) also blocks targets → part of the own-tag work.
- Perception miss seen: 160.8 s a Stump on the flat below the slope, not detected.
683 tests.

**perion6** (drop zones off, leash 120): 77 engagements, ENGAGE 67 %, "mob seen but not engaging" 2.4 % of ticks,
5 "kills", 22 others' kills, **15 "lost target before reaching it" at dx ±60-90**. Cause: **one-hit kills not seen**
- Power Strike one-shots Stumps (147 dmg), the EXP bar is 114 px (1 px = 0.88 % ≈ 15 points at lv ~13, a Stump
≈ 3 points) → EXP bar moved 5 times while the points rose 16 times; our kills ended as "lost before reaching" /
"target gone" (no loot). The 22 others' kills were real (points flat after 20 of them).
**Built (689 tests): `hud.exp_points`** reads the HUD text "EXP. 885 [51.57%]" points: monospaced 6x7 digit cells
from (749, 740), digit count from the green '[' (`(bracket_x - 749 + 1) // 6`), templates `assets/exp_digits.npy`
(36 labelled frames, every digit; '9' needed perion6 samples - with 3 it read 9 as 8). Validated on every 2nd frame
of 9 runs (2- and 3-digit, lv 6-13): 0 unreadable, 0 decreases. Perceiver: `obs.exp_points` = median of the last 3
readings; brain: **the EXP bar is gone** (the user): kill = points changed; points down (e.g. 10000 -> 3) = level-up;
unreadable = no verdict. `hud.exp_fill`/`EXP_BOX`/`obs.exp` removed; test helper `obs(exp=0.25)` → 2500 points.
The '[' colour: H 30-75, S > 45 (older frames are paler). Validated: 11 runs, every 3rd frame, 0 unreadable. Fixture
`tests/fixtures/exp_points.npz`. Note: one EXP rise came 0.6 s after "killed by someone else" (wait 0.4 s) - rare.
**Game rule (the user): EXP is split by damage dealt** - the top damager gets most (and the drop); others hitting
our mob cut our share. So points up = "we did damage to it", not "our kill"; stat `kills` counts mobs we got EXP
from. "Death animation + no points" = we did no damage. After a shared kill the drop may be the other player's
(invisible to us) → loot by sight finds nothing and moves on (no Z without a seen drop).

### LATER (the user): **loot is horrible - the user will work on it and it needs proper attention.** (session 13: OFF by default, nothing picks up; `--loot` re-enables)
Don't patch loot piecemeal before that session (session 9 = targeting/kill rate first). Data: perion1-4 loot_pickups 0-1, walk_pickups 0-3 per 3 min.

### After loot / next: **own name tag lost - "can't continue"** (the user). Plan agreed in principle: tag first;
when lost, learned body looks of us (saved while the tag is clear, several poses, refreshed - gear changes) searched
near the last position; minimap dot (+ `vrBounds`, camera pinned at map ends) for a coarse x; full-frame + dot at
start. perion4: 11 losses, 17 backouts.
- `space` = **Power Strike** now (the user, session 8): uses MP; MP potions on End at 20 % are fine (the user).
- (answered: yes, `space` = Power Strike.) One MP 1 % misread triggered an MP potion at perion2 144 s.

### pkg_sight6 (5 min planned, map 50, --loot-sight) → stopped at 131 s: "no HP potions" with Eggs in the slot
`Screen.calibrate()` measured the game at x 439-**3034** (every earlier run 439-3001): something lit in the right
pillarbox bar at startup counted as game → frame squeezed 1.3 % → HP bar 5 px, quickslots 13 px off → the Delete
slot box sat on the gap between keys → `hp_potions` False all run → HP 43 % < 45 % → safety stop.
**Fixed (`capture.game_columns`):** a column is game only if > 30 % of its rows are lit, and the width is always
the 1366:768 shape at the client height (lit span wrong → centred). `tests/test_capture.py`. The Egg (mostly
white, ~8 % coloured) reads filled when aligned (pkg_sight4) but sits right at `slot_filled`'s 0.08 threshold -
if potions ever misread again, consider counting dark outline/quantity-digit pixels too.
Run itself: 4 kills / 131 s, 8 "killed by someone else", 20 step-backs (very crowded); no Lie Detector.

### pkg_sight5 (3 min, map 50, --loot-sight) → Lie Detector at 55.5 s, siren did NOT sound
A **new blue variant** ("The Lie Detector Mini-game" title in blue, panel 55.54 s, mouse mini-game ~65.9 s, the
user passed it, SUCCESS 82.3 s) that the gold-title templates missed → the bot hunted through it. Fixed:
`lie_detector_blue_title.npy` added to `NAMES` (panel 1.00, game 0.96; best on 7311 other frames 0.55), fixtures
`tests/fixtures/lie_detector_blue_{panel,game,none}.jpg`. Ticks then stopped at 106.6 s without a log line (see
capture watchdog above).

### pkg_sight4 (3 min, --loot-sight, walking pickup) → "very good initial success"
10 kills (3.3/min, best yet), Z 11.7/min (session 6: 39), 0 give-ups, 20.9 fps. **Z while walking DOES pick up**
(frames: shells/spores fly up right after walking bursts at 55, 61.7, 64, 99 s; the old 'walking Z does nothing'
note was wrong). Coins next to items were left (spinning coins are recognized less often).
The user: "the amount of presses is too low, many items were missed" + "when there are no mobs around a player
would prioritize getting loot". Changed (624 tests): bursts 3-5 presses (walking: over 0.3-0.65 s), **+1 per
other drop lying within 30 px**, cap 8; no mob in sight → drops anywhere on screen (`loot_idle_max` 600) are
collected. Next idea for the misses: coin sprites (universal, 4 spin frames, see session 7 notes).
Retargeting to a closer mob → Future tasks.

### pkg_sight3 (3 min, --loot-sight, priority fix) → "Very good results" + walking pickup
9 kills (3.0/min, session-6 level). 18 of 19 give-ups were false drops **below the ground line**: megaphone chat
scrolling up under the floor = vertical-only motion. Fixed: drops only on our own floor (lower platforms wait for
jump & drop); the brain checks the height too; a re-found drop may not drift > 3 px from where it was first seen.
**The user's change (built, 612 tests):** "humans pick up loot while walking at every opportunity, spamming a few
Zs when they pass the item; with a lot of loot in one spot they fully stop". And: "make the bursts humanized:
number of presses, time between presses, total time per attempt".
- `_walk_pickup` (any mode, walking): a seen drop within `pass_reach` 30 px → 2-4 Z over a random 0.25-0.55 s,
  each gap jittered, walk key kept down; a started burst is tapped out even if we stop; swinging cancels it.
- LOOT walks *through* drops (`pass_over` 15-35 px past) instead of stopping; a pile (≥3 within 30 px), a drop
  right under us, or one still there after a walk-by (1 s grace: picked items fly up and are 'seen' a moment)
  → stop + burst + look (as before). Looting that ends mid-walk walks on the same way (no turn-around).
- **Unverified:** one earlier live observation said Z while walking over a coin did NOT pick it up. If walking
  pickups never work live, the fallback (stop on it) still gets the item, but with extra Z. Check the log:
  `walking past a drop` vs `still there after walking past it`.

### pkg_sight2 (3 min, map 50, --loot-sight, minimap visible)
The user: "looks like an improvement, I saw it go straight for loot and grab loot a few times, but quite a few
misses ... completely ignored coins and items". Data: Z 21/min (was 39), LOOT 17 % of the time (as before).
**Misses were priority, not recognition:** 1025 ticks had a seen drop ≤120 px; SEEK always took any mob in sight
first (41.0 s: drop 7 px away, walked ~500 px to a Shroom) → on a crowded map drops were only taken on an empty
screen. Fixed: drops ≤ `loot_max` come before mobs farther than `mob_over_loot` 140 px; a close mob or one
fighting us (HP bar) still first; a mob in reach still interrupts looting. Still open: a coin at our feet not picked
after 2 bursts (93 s, unknown why), a Red Snail mid-fight taken for a drop (135 s), small false boxes near tags.

### pkg_sight1 (3 min, map 50, first live run of loot by sight)
8 kills, 18.4 fps, Z 34/min (was 39). Real pickups seen (93.7 s: a Red Snail Shell flies up to us). Two bugs, both
fixed + regression tests (582 tests):
- **Our own weapon was a 'drop'**: standing still facing left, the axe sticks out ~28 px and bobs with our idle
  breathing ("drop seen at dx -28/+28" over and over; most of the 14 'pickups' and 10 give-ups were the axe).
  → no NEW drop within `own_reach` 48 px of our centre (known ones are still followed in); other characters'
  margin 44 px. Fixture `tests/fixtures/drops/map50_own_axe_none`.
- **No minimap dot in 93 % of ticks**: the user had the inventory (Etc tab) open over the minimap → the wall check
  never fired; held left into a step for 5 s twice. → blocked also by our own movement (odometer < 4 px in
  `blocked_s`) when there's no dot. (The leash is off without the dot too.)

## Session 7 summary (2026-11-01): loot by sight — universal, no item assets
**The user's decisions (don't re-litigate):** must work on **every map with no per-map item work** (drop tables
+ item sprites rejected: the API has no drop tables; thousands of items); **Z: spam 2–4 presses per item, short
humanized gaps** ("humans usually press Z multiple times"); **in Classic World other players' drops are invisible
(no party) → every drop on screen is ours** (no ownership logic needed; the floor of map 50 was full of *our* old
drops the blind sweeps missed).

**Perception — `perception/drops.py` `DropSpotter`** (fed every frame by `Perceiver` → `obs.drops` [boxes]):
- The user: items on the ground "shimmer, float and move slightly vertically". Measured: a red potion bobs y
  549–554 (±3 px) with x fixed; picked up it flies up to us (y 549→500) and vanishes. So: frame vs one ~0.4 s
  older (camera shift from `phaseCorrelate` on a strip around our floor) → changed patches → **the old patch
  re-appears at the same x (±1 px), shifted 1–7 px vertically only (and better than unshifted)** = a drop.
  Scenery doesn't change; players/mobs move sideways / change shape; spinning coins pass often enough.
- Filters: name-tag bodies (`find_tags(rows=...)`, now band-limited), our own body (narrow, ±20 px: drops at
  our feet are in pickup range), UI, tag-text patches (someone climbing a rope = vertical-only motion too),
  on-ground only (bottom feet−12..feet+4, or lower ground ≤ +86), item size 10–44 px; wider blobs split into
  item-wide pieces (a coin touching a spore = two drops); a piece overlapping a bigger drop is merged.
- Memory: each drop keeps up to 4 looks (coin spin phases) and is re-found by template every frame; gone when
  not re-found for 0.8 s while in view and not behind a character (picked up). Hidden behind us = not reported but
  not forgotten.
- Offline (tools/loot/replay_drops.py): map 50 crowd stretches → **no false positives** (7 players, Shrooms,
  swings, berry bushes, fading-in mobs); map 42 snails/flowers → none. Every lying item found within a few
  frames; misses: thin items (a stick/arrow < 10 px wide), coins sometimes (spin), items under our body.
  ~10 ms/frame (tags 2–3, shift ~3, detect ~5).
- Rejected on the way (don't retry): matching API item icons (shell 0.30 behind a rope/grass; per-map lists);
  "new near our kill" frame differencing (players/swings swamp it; and leftovers were there *before* the kill);
  "perfectly still" (items bob). Coin sprites exist (`/api/wz/MCW/1/Item/Special/0900.img/0900000[0-7]/iconRaw/n`,
  4 spin frames, matched 0.84–0.89) — not used; add only if live coin recall is poor.

**Brain (sprite mode, `cfg.perception.loot_by_sight`, default on with --map)** — `_loot_sight`:
- After our kill: LOOT; drops already visible are taken at once, otherwise look for `drop_delay_s` + `drop_look_s`
  (0.7). Nearest seen drop within `loot_max` (not past a wall/leash) → walk onto it (no Z while walking; release
  early by the slide), stop, **burst 2–4 Z** (`drop_taps_min/max`, gaps `pickup_gap_*`), wait `loot_check_s`
  0.35 → gone = picked (`loot_pickups`) → next drop; still there → 2nd burst → give up (`bad_drops` 30 s).
- Standing on a drop hides it, so "gone" may mean "covered": every burst spot is remembered (`drop_bursts`);
  a drop seen again where we burst twice is left alone (no Z loop).
- Our mob died ≤ 40 px from us and no drop in sight → one burst where we stand (drops behind our body).
- No drop seen → **no Z at all** → SEEK. SEEK with no fair mob and drops in sight → collect them (instead of the
  idle walk). Mobs outrank drops; a mob in reach interrupts looting. `pending_loot` (blind) is off in sight mode.
- The old sweep LOOT still runs without --map (tests unchanged).
- **Assets: `run/serve --map <id>` downloads the map and its mobs the first time** (`gamedata.ensure_map`);
  `assets update` still works for refreshes. (Session 17: both gone - a missing map now says `assets build`.)
- Tests: `tests/test_drops.py` (3 recorded sequences in `tests/fixtures/drops/` + synthetic bob/slide/still/
  climber/picked/hidden), `test_brain.py` `test_sight_*` (simulator `_sight_walk`: drops hidden under our body,
  Z picks only standing still within 30 px). Tools: `tools/loot/` (replay_drops, export_seq, probes).

## Session 6 summary (2026-11-01, all live-tested unless noted)
- **Decisive** (pkg_decisive1, "perfect test, very human like"): fight stops 5.0 s → 0.23 s per run. Hold zone
  walks in at once (waits ≤ 0.2 s only to measure if a snail charges); a target missed mid-approach is walked to
  by dead reckoning; a random 0.15–0.5 s beat after looting, never mid-approach.
- **serve / hotkeys** (the user's own testing: "amazing amazing amazing bot behavior", 31 min, 111 kills).
  Bug found: capture must be calibrated with the game in front (`Screen.calibrate()` on every F7).
- **Humanized timing**: skewed ±25 %, wandering session tempo ±8 %; step-backs vary (0.24–0.42 s, a beat before
  turning, 15 % skipped).
- **Other players' kills**: death animation detection (`dying()`), stop swinging at once, no Z on their drops
  (Z/min 84 → 39, kills/min 2.0 → 3.0 on map 50).
- **Lie Detector #2** after 31 min nonstop on crowded map 50; siren worked. Analysis below ("Manual serve
  session" / "5-min analysis run").

**B.** Keep in mind every change must not reintroduce repetitive patterns (lie detector, see below).

0. Idle stop: **done, live-tested in pkg_idle1** ("stop and wait was perfect"). **Lie Detector stop: built, 481
   tests green, not seen live yet** (see "Lie Detector" below).
1. **Live-test potions** (built, never run live; pkg_potions1 never dropped below 95 % HP): `run runs\pkg_potions1 ... --map 42`. Check:
   the log shows `HP xx% -> potion (delete)` below 20 %, the potion count on the Del keycap drops, no 45 % stop while
   potions remain, and the stop *does* happen at 45 % once the slot is empty. Make sure HP is full before the run.
2. **New goal: jump & drop recognition** (see the section below): the next big feature.
3. Smaller open items: see "Open issues".

## User & working style
- Senior Python test-automation dev (Windows, infra). Wants evidence (logs, frames, numbers) and test-first fixes.
  Watches every live run and reports what they saw; their game knowledge is gold.
- Loop that works: **user says "ready" → 90 s live run → read log.txt / ticks.jsonl / frames (crop montages around
  the character) → reproduce as a test → fix → pytest green → record in this file → next run.**
  Reply with what was found, the fix, and the run command; keep it short.
- Character **JenkinsJob**, Beginner (~lv 6), map **42 = Snail Hunting Ground III** (Maple Road), ground floor.
  Other players farm there too. The user moves the character to the spot they want before a run.
- **Keys:** attack `space`, jump `shift`, pickup `z`, HP potion `Del` (the user calls it "DEF"), MP potion `End`.
  HP potions on Del (4 on 2026-11-01); **no MP potions yet** (MP logic built, test later).
- **User decisions (don't re-litigate):**
  - **No fixed intervals between actions** (bot detection): every press/wait through `hz.vary/between/count`.
  - **Attack every mob regardless of other players** — no kill-steal avoidance; don't propose it.
  - **Be decisive like a player**: no stop-and-look pauses; walk to a mob and hit it in one motion.
  - **Nothing to attack → walk a random 2–3 s, then stand still and wait for a spawn.** pkg_potions1 paced
    wall to wall for 57 s on an empty floor and **triggered a lie detector test** (very bad). Never patrol endlessly.
  - **Potions:** drink at 20 % HP (not 60); the 45 % stop applies only when no HP potions are left.
  - **Loot by sight** (session 7): universal, by the bob of lying items, no item assets; 2-4 Z per item.
  - The **bridge** on map 42 (dot x≈156) hides the name tag completely: ignored by choice (user farms elsewhere).
  - LOOT keeps the user's description: burst 3–5 Z on the drop (then 1–2 further across).

## Environment
- Project `C:\Users\Yoav\dev\maple-work` (package `maplebrain`, tests `tests/`, run outputs `runs/`, old experiments
  `tools/` unused). Not a git repo.
- Python venv `C:\Users\Yoav\dev\auto-maple\.venv` (Py 3.12: opencv 5, numpy, mss, dxcam, pytest).
- **The game runs elevated, so the bot must too** (Windows drops SendInput from a lower-integrity process).
  Check: `whoami /groups | Select-String Mandatory` → "High Mandatory Level". The sessions so far ran elevated.
- Screen 3440x1440; the game renders 1366x768 pillarboxed; everything is normalized to 1366x768 (`capture.py`).
  **Measured: sprites appear 1:1 in these frames** (no widescreen stretch). Saved frames are 1366x768.

## Commands (from `C:\Users\Yoav\dev\maple-work`)
```powershell
..\auto-maple\.venv\Scripts\python -m pytest                       # 959 tests, ~40 s, no game needed
Get-Process python | ? Path -like '*auto-maple*'                    # make sure no bot is running
..\auto-maple\.venv\Scripts\python -m maplebrain watch runs\watch --seconds 14400   # Lie Detector siren, no hunt (keep running)
..\auto-maple\.venv\Scripts\python -m maplebrain run runs\NAME --seconds 90 --attack space --jump shift --pickup z --map 42
..\auto-maple\.venv\Scripts\python -m maplebrain assets build    # game data from the client export (assets/README.md)
```
**Manual testing (the user's own sessions):** `python -m maplebrain serve runs\manual --map 42` (same key options
as `run`, plus `--frames`; loot is off unless `--loot`): loads once, **F7 = start a hunt, F8 = stop** (all keys released; rising/falling chirp),
as often as wanted; Ctrl+C in the console quits. Between hunts it still watches for the Lie Detector (siren). Each hunt → `runs\manual\<date_time>_<n>\` (log + ticks; frames
only with `--frames`). F7 is ignored unless the game is focused. The user finds problems this way, then runs a
captured `run` from Claude to reproduce.
`run`: 3 s countdown, brings the game to front, pauses + releases keys on focus loss, stops on the time limit or
HP < 45 % with no potions (alarm). Output: `log.txt` (decisions), `ticks.jsonl` (every tick: Observation,
actions, timings), `frames/` (JPG every 3rd tick + every Track/Stop/Forget). Run it with a ~200 s timeout and
`| Select-Object -Last 80`. **Always pass `--map 42`** (sprite mode); without it the old motion/library mode runs.

## Game data (`assets/mcw/`, read `assets/README.md`)
- **From the game's own client files only** (session 17; before: a maplestory.io copy). `tools/cwdata/export.ps1`
  exports a copy of the client's Data folder, `python -m maplebrain assets build` (`maplebrain/gamedata.py`) converts
  it; the bot only reads local files. All 336 maps (301 with a minimap) and 117 mobs. Classic World ids: Snail 2,
  Blue Snail 3, Red Snail 5; maps 40/41/42 = Snail Hunting Ground I/II/III.
- `maps/<id>/map.json`: **footholds** (`x1,y1,x2,y2`, `prev/next`, `layerId`, `groupId`), **ladderRopes**
  (`x, y1, y2, isLadder`), mob spawns (`y` = ground, `walkAreaX1/X2`, `mobTime`), npcs, portals, **miniMap**
  (`centerX/Y`, `magnification`, canvas), `vrBounds`, `info`. `minimap.png`.
- `mobs/<id>/<anim>_<n>.png`: every animation frame, RGBA, facing left; `mob.json`: `info` (all client stats),
  `frames` with each frame's **origin (feet), lt/rb body box, head, delay**.
- Player physics (`Physics.img`, = v83) is in the export (`cw-data\export\Map\Physics.img.xml`), not in assets.

## Architecture
| Module | Role |
|---|---|
| `config.py` | every threshold, zone and timing (`Keys Zones Timing Perception Safety Humanize`) |
| `capture.py` | window lookup, dxcam capture (mss fallback) → BGR 1366x768, cursor position |
| `keyboard.py` | SendInput scan codes, focus-guarded `Keyboard` (humanized press/gap/reaction), `bring_to_front` |
| `humanize.py` | `Humanizer.vary(secs)` ±20 % triangular, `between(lo, hi)`, `count(lo, hi)` |
| `gamedata.py` | client export → `assets/mcw` (+ CLI `assets build`, `changes.txt`) |
| `perception/liedetector.py` | **Lie Detector** (anti-bot test) by its gold window title → `obs.lie_detector` |
| `perception/hud.py` | UI mask; HP/MP/EXP fill; minimap dot; mob HP bars; **quickslots** (`SLOTS`, `slot_filled`) |
| `perception/selfpos.py` | own name tag (template); partial match at the screen edges (`_at_edges`) |
| `perception/sprites.py` | **`SpriteDetector`**: mobs by their game sprites (colour blob → masked match) |
| `perception/drops.py` | **`DropSpotter`**: loot on the ground by its bob (no item pictures) → `obs.drops` |
| `perception/mobs.py` | `Tracker` (template follower); `MobLibrary` (learned looks; off in sprite mode) |
| `perception/tags.py`, `motion.py` | other name tags, motion blobs (only used without `--map`) |
| `perception/perceiver.py` | frame → `Observation` (me, hp, mp, potions, bar/sprite/known mobs, target, scene_dx) |
| `brain/brain.py` | `Brain.step(obs) -> [actions]`: **no I/O, time from obs.t**, fully unit-testable |
| `brain/actions.py` | Hold / Release / Tap / Look / Track / Untrack / Learn / Forget / Stop |
| `runtime/runner.py` | live loop, recording; `runtime/executor.py` actions → keys (a non-movement Tap keeps a held walk key) |

Brain tests run 4× (jitter off + seeds 1–3); sprite-mode tests use the `sbrain` fixture. Assertions must allow
for jitter (`longest()` helper). `_loot_walk` in test_brain simulates walking, slide and odometer gain.

## Perception (sprite mode, `--map 42`)
- **SpriteDetector**: per mob, signature shell hues from its sprite (Snail 80–94, Blue 100–109, Red 165–174);
  blobs of that hue in the ground band, shell-sized (0.3–3× the sprite's); around each, masked TM_CCOEFF_NORMED of
  the stand/move/hit1 frames (both directions) at half resolution; stand pair first (< 0.45 = reject), stop at the
  first frame ≥ 0.85, last matched pose tried first. Hits ≥ 0.65 → `obs.sprite_mobs` → `known_mobs`.
  Offline: ~79 % of HP-bar mobs found (misses: hidden behind us mid-swing, LEVEL UP banner, dying), ~2 mobs/frame
  nobody had hit, **no false positives seen**; ~13 ms/frame.
- **Target**: re-found each frame from the sprite hits (nearest within 70 px of where it should be, camera shift
  applied); then its HP bar; the template tracker only bridges gaps ≤ `unconfirmed_s` 0.6 s and may never report
  a box on our own centre.
- Own tag: full match 0.62 / near 0.55; at the screen edges the visible part (≥ 44 of 74 px) is matched.
- HP: best of last 6 readings; the low-HP flash (pale pink *and* dark) is handled. MP likewise.
- Quickslots: `slot_filled` = ≥ 8 % coloured pixels (empty keycap 0 %, potion ~25 %); frames with the cursor over
  the key layout are skipped (tooltip), majority of the last 5. "Slot empty" = "no potions left".
- `reachable_level`: a mob's bottom within `same_level` 35 of our feet, or up to `step_down` 80 below.

## Brain behaviour (SEEK → ENGAGE → LOOT → SEEK; LOOT only with `--loot` since session 13)
1. **Potions** (every tick, before anything): HP < 20 % and HP potions → Tap Del (cooldown ~1 s varied); MP the
   same on End. **Stop** at HP < 45 % only if no HP potions. **Can't see own tag** → release, back out the way it
   came; afterwards avoid that direction ~3 s (`hidden_avoid_s`).
2. **Blocked** (walking, minimap x frozen 1 s) → avoid that direction 15 s; walls both ways → walk away from the
   last one. **Leash** 60 minimap px around a *steady* start reading; new targets need leash − 6, a fight may run to
   leash + 6 (no edge flip-flop).
3. **SEEK** (sprite mode): nearest fair known mob → ENGAGE; nothing → walk on for a random 2–3 s
   (`idle_walk_min_s/max_s`), then **stand still until a mob shows up** (stat `waits`); each engage resets it.
   Pending loot (left for a fight) is collected first when no bar mob is around.
4. **ENGAGE**: kill = EXP up (target's bar gone now or within 0.5 s). A target that showed its bar and is unseen
   > `keep_swinging_s` 1 s → "target gone" → loot its spot. Target on lower ground (> 35 px below our feet) → walk
   to it (step down). Zones (centre to centre): < 42 contact → one 0.3 s step back (~1.2 s cooldown);
   ≤ 66 hit; walking in → attack at 76 + its approach speed × 0.3 s (the swing stops the walk, the slide carries
   us in); standing 66–92 → walk in, unless it charges at us ≥ 35 px/s (then face it and swing as it arrives;
   with a bar we wait ≤ 0.2 s to measure that). A target missed mid-approach → walk on by dead reckoning.
   After looting: a random 0.15–0.5 s beat before walking to a far target (phase boundary, never mid-route).
   Mob approach speed = `_approach()` from odometer + rel_dx over ≤ 0.5 s. A mob in reach / in our path / hitting
   us outranks a far target (switch margin 20 px + ~1 s cooldown). Proof of mob: hit 1.2 s, no bar → not a mob →
   loot it (single item).
5. **Hit by something unseen**: go back to where we were hit, swing there (≤ 2 s).
6. **LOOT**: wait ~0.9 s for the drop → walk onto it pressing Z → stop (after a ≥ 0.4 s walk let go 22 px early:
   slide) → burst 3–5 Z → 45 px further across (single item: back the near side) → burst 1–2. A mob in reach
   interrupts it (drop → pending).

## Facts measured live (don't re-derive)
- **User's rules:** a mob shows HP bar + name **only after being hit**; loot **never** has text under it; players
  **always** have a name under them. Knockback throws you either way, but **the mob stays where you were hit**.
- Mob HP bar: pure green (H≈60, S 255), 3 px tall. Mob box = (bar.x−10, bar.y+8, max(w,30)+20, 50).
- HP bar x 503–607, MP 611–715, y 751–764; EXP 724–837. Quickslots 4x2 at (942|977|1012|1047, 631|665), 28x25:
  Shift Ins Home PgUp / Ctrl **Del** **End** PgDn.
- ~15 screen px per minimap px (map x ≈ dot_x·15 + rel_dx). Beginner walks ~120–125 px/s; slide after letting go
  ~8 px (short walk) / ~16 px (full speed). Camera shift via `cv2.phaseCorrelate` → `scene_dx`; the odometer sees
  ~85 % of real movement.
- Hits land at dx 56–66. Snails walk at us at ~40–110 px/s once hit. A hit knocks you 50–95 px.
- Drops appear ~0.9 s after the kill, spread ~±60 px. **Pickup range ~±30 px, one item per press. Pressing Z
  while walking over a coin did NOT pick it up**; standing still works.
- A snail can vanish without EXP for us (another player's kill).
- Loop ~17–22 fps with dxcam in sprite mode (perception ~25–40 ms live).

## Run history (90 s each; `runs/`)
| Run | Kills | HP end | Notes |
|---|---|---|---|
| pkg_burst1 | 9 | 70 % | best before sprites (motion + library mode) |
| pkg_sprites1 | 2 | 93 % | first sprite run: "combat quality enormous, much more human"; motion targets wasted time |
| pkg_sprites2 | 3 | 97 % | too many look pauses; stuck 57 s in a dip between ledges (**needs jumping**) |
| pkg_sprites3 | 6 | 51 % | hesitant approach; both directions avoided → stood 10 s; tag cut at the screen edge |
| pkg_sprites4 | 4 | 86 % | bridge hides the tag; tracker on own body → air swings; ran into snails |
| **pkg_sprites5** | **10** | 75 % | **best**: "amazing run"; wanted slightly more aggressive |
| pkg_sprites6 | 6 | 67 % | great until 42 s, then a leash-edge engage/drop loop (fixed) |
| pkg_sprites7b | 5 | 71 % | 14 s swinging at flowers after the target vanished (fixed); stood between two walls (fixed) |
| pkg_sprites8 | 6 | 44 % | 6 kills in 42 s among Blue Snails → safety stop → **potions built** |
| pkg_potions1 | 5 | 95 % | potions never needed (untested); no mobs from 37 s → paced wall to wall → **lie detector test** → idle stop built |
| pkg_idle1 | 4 | 100 % | idle stop works: walked 2.4 s, stood 31 s, engaged the spawn at once; "stop and wait was perfect" |
| **pkg_decisive1** | **9** | 88 % | decisiveness: 1 stop of 0.23 s in fights (was 5.0 s); "perfect test, very human like" |

## Manual serve session 2026-11-01 (map 50 A Split Road, crowded) → Lie Detector #2
The user: "amazing amazing amazing bot behavior … behavior looked perfect"; the siren worked. Hunts 13:30–14:19
with short gaps; **hunt 5 (`runs/manual/20261101_134811_5`) ran 31 min nonstop** (111 kills, 3.5/min) and got the
Lie Detector at 1877 s. Profile (`tools/session_profile.py <hunt>`), what a detector could see:
- **No break in ~45 min** of play, nothing but fighting (no chat/inventory/rest). → rests task below.
- **Z spam: 82 presses/min, 2583 total ≈ 23 per kill**, much of it on empty ground: sweeps after "target gone"
  (71), "not a mob" (52), going back to drops left behind (57). A player presses Z when they *see* an item.
  → loot by sight would cut most of these; meanwhile fewer Z per sweep.
- **Step-backs 256 (8/min)**, always the same shape: 0.3 s step away + 35 ms turn tap back.
- **Swinging at nothing**: 52 × "not a mob" (1.2 s at something with no HP bar) + 86 blind swings (hit by
  something unseen): odd-looking in a crowd where other players watch (reports?).
- Long stretches at 19–40 % HP (15 potions in 31 min).
Unknown what actually triggers it: pkg_potions1's test came 52 s into a run (so not just session length; maybe
random checks, player reports on crowded maps, or behaviour). Both times on maps with other players.

### 5-min analysis run `runs/pkg_human5m` (map 50, crowded; new humanized timing)
10 kills in 5 min; **of 50 engagement outcomes only 10 were our kills**: 18 "not a mob", 13 lost before reaching,
9 target gone. Montage `runs/pkg_human5m/notamob.png`: **the 18 "not a mob" were real Shrooms/Blue Snails**,
nearly all **killed or being hit by another player** (242 s: fgbcas kills our Shroom as our first hit lands; the
death animation, then a respawn, frames 004158–004176). No EXP for us → no HP bar for us → after ~1.1 s "not a mob"
→ **we keep swinging at the spot, then sweep Z over another player's drop**. Z: 420 presses for 10 kills (42/kill).
That is the most bot-like thing seen: run at a mob someone else is fighting, swing at air, Z-spam their loot.
Possible fixes (the user decides; they rejected *avoiding* such mobs before): stop swinging the moment the target's
sprite vanishes / plays its death animation; no Z sweep where the kill wasn't ours (no EXP); fewer "lost target"
(sprite flicker in crowds). Step-backs now vary (26 in 5 min, all different lengths).
**Built (the user said yes), live-tested `runs/pkg_others2m` (2 min, map 50), 534 tests:**
- `SpriteDetector.dying()`: the target's own death frames (`die1_*`), only in a small window where the target was
  (`Perceiver.target_mob` = its mob id). `obs.target_dying` ≥ `die_score` 0.72 (dying Shroom 0.74–0.91; 491 live
  targets max 0.673). Fixtures `tests/fixtures/{dying,live}_shroom.png`.
- Brain: death animation → stop swinging at once; EXP within ~0.4 s (`others_kill_wait_s`) → our kill, loot as
  before; none → "killed by someone else" (stat `others_kills`), no loot, drop zone marked, phase pause.
  Sprite mode: "target gone" without EXP and "no HP bar for us" (was "not a mob" → loot) → no Z sweep.
- Result: Z 84 → **39 presses/min**; kills 2.0 → **3.0/min**; 11 other players' kills recognized (all checked:
  EXP flat after each), 2 "target gone", 4 "no HP bar for us".

## Future tasks
- **Skills** (the user will start using them against Lie Detectors): configurable skill keys, used a randomized
  share of swings / on cooldown, buffs on a timer; ask the user for keys, cooldowns, MP cost.
- **Lie Detector check while unfocused** + **capture watchdog** (no new frame for ~2 s → re-create dxcam / stop
  with an alarm) - offered, not approved yet.
- **Retarget to the closest mob (the user, pkg_sight4):** once a far target is chosen, a mob that spawns much
  closer is ignored - the bot walks the long way to the first one. A player switches to the close one. Today a
  switch only happens for a mob in reach / in our path (`_fight` step 5, `switch_margin`); widen it: while walking
  to an unhit target, any fair mob clearly closer (e.g. < half the distance, margin + cooldown against
  flip-flop) becomes the target.
- **Rests (the user, 2026-11-01): every ~15 min (randomized, e.g. 11–19 min) stop and rest like a player**: walk
  to a ladder/rope or a ledge (`ladderRopes` / footholds from map.json), stand or hang there a random 1–4 min,
  maybe sit; then resume. Needs ladder/ledge navigation (jump & drop work) for the "go there" part; a first
  version can rest where it stands (no mobs in reach) and only move on to ladders once navigation exists.
- **Telegram alert to the user's phone when the Lie Detector shows up** (the user asked, 2026-11-01): a Telegram
  bot message (bot token + chat id from a local, untracked config/env var — never in code) sent from the runner
  alongside the siren, so the user can react when away from the PC. Same channel could later carry HP-stop alerts.

## Goal: jump & drop recognition (next big feature)
The bot only walks on the floor it stands on. Live it got stuck in a dip between two ledges for 57 s
(pkg_sprites2: snails up on the ledges, walls both sides) and could only reach lower ground by walking off a step.
**Goal: recognize when a jump or a drop is needed, and where, then do it like a player:**
- **Jump up** onto a step/ledge in the way or above a target (hold the direction + `shift`; Beginner jump height
  and length to be measured live).
- **Drop down** from a platform to a lower one (`down` + `shift` on a thin platform; walking off an edge works for
  steps — already done for targets on lower ground).
- **Recognize** that a mob or loot is on another level and pick the way to it; recognize "blocked = a step I can
  jump" versus "a wall"; never step back or loot-walk off a ledge by accident.
- Later: ladders/ropes (`up`/`down`), using `ladderRopes`.

Suggested plan (test-first, as before):
1. **Localization:** map our position into map coordinates. `map.json` has the minimap's `centerX/centerY` and
   `magnification`, and `vrBounds`; calibrate dot → map x/y on map 42 (on screen we measured ~15 px per minimap
   px; the minimap window is scaled — verify with a few known spots, e.g. walls at both ends).
2. **Footholds as a graph:** platforms = chains of footholds (`prev/next`, `groupId`); walls = vertical segments.
   From our map position: which platform we're on, where its edges are, what's above/below within jump reach.
3. **Measure the jump** live: height and horizontal distance at walking speed; drop timing. Record frames.
4. **Brain:** when blocked by a step within jump height → jump; target/loot on another platform → path (walk to
   the right edge/spot, jump or drop); ledge awareness for step-backs and loot walks.
5. Tests with map 42's real footholds (no game needed), then live runs.

## Open issues (by priority)
0. **Swing-out step-in fires while hits are landing** (minor, pkg_decisive1 40.19 s, montage
   `runs/pkg_decisive1/inspect/stall_39_41.png`): swinging from 69–72 px, damage numbers 17/19/22 showed the hits
   *landed*, but after 0.3 s the bot stepped in anyway; the swing then locked movement ~0.8 s while it held right.
   7 step-ins in that run, most after hits knocked the snail back to 70–76 (those are fine). Idea: a landed hit
   (bar fill dropped / damage number) = in reach → no step-in. Measured reach on sprite centres: up to ~72 px.
1. **Step-backs**: ~1 per kill; snails keep walking into us while we swing. Idea: measure the Beginner swing timing
   from frames (press → hit lands → can act again) and time the press so the hit lands at ~60 px.
2. **Loot**: items left when a fight interrupts looting or drops bounce beyond the sweep → loot by sight (later).
3. **Far targets lost on the way** ("lost target before reaching it"): re-search near the expected spot.
4. **Bridge** (map 42, dot x≈156) hides the tag: ignored by choice. Idea: keep walking while the dot moves.
5. HP drain in crowds of Blue Snails (expected per the user; potions should cover it).

## Session 16 (2026-11-02) - false "no HP potions left" stop with 49 Meat
- `runs/manual/20261102_144214_2`: stopped at 397.9 s "HP 45% below 45% and no HP potions left"; the Del slot read
  filled all run. Meat raises the HP bar +3 % only **0.6-0.8 s** after the press; `potion_verify_s` was 0.7 -> the
  295.2 s press (bar rose at +0.8 s) counted as a miss; the 372.7 s press really did nothing (cause unknown, maybe
  swallowed) -> 2 misses -> "used up" -> stop 25 s later.
- Fixed: `potion_verify_s` 0.7 -> 1.2; `Brain._have` counts a press still being judged as "have"; HP under `hp_stop`
  while "used up" -> one last-chance probe press (`stop_probed`) before stopping. 3 regression tests.

## Session 16 - breaks (Lie Detector suspect: ours never paused; other bots go 'attack x3-4, rest 1-2 s, ... rest 5 s')
- `Brain._rest` (gate before the mode dispatch in `_step`) + `_count_kill_rest` (on each confirmed kill).
  Short rest after every 2-4 kills (redrawn): 0.9-2.2 s, 25 % of them 3.5-6 s. Long break 10-15 s every 48-80 s.
  Only when calm: SEEK, not hit in the last 1 s, no fair mob within hold_max (a chain kill keeps the rest pending).
  Keys up the whole time; potions + Lie Detector check still run; **any HP drop ends a break at once**.
  Log: "short rest X s after the kills" / "long break X s" / "break over" / "hit -> break over"; stats `rests`, `breaks`.
- Config `timing.rests*` / `break_*`; CLI `--no-rests`. Tests: conftest `rests_off` autouse (old scenarios), mark
  `@pytest.mark.rests` for the 5 new tests. **Not live-tested yet: check whether Lie Detectors get rarer.**

### Session 16 live test `runs/rest10m_b` (600 s, Rain-Forest 10001070, crowded with bots, breaks ON)
- (`runs/rest10m` invalid: started on the top shop platform in a crowd, own tag covered -> me=None from 26 s;
  dropped down by hand.) Analysis script: `runs/prec/analyze.py RUN`.
- **No Lie Detector** during the run or after (watch alive; its 2 LDs 17:55/17:59 were the user's serve hunts
  started before the rests code). One clean run is not proof - compare over hours.
- Breaks worked as designed: 17 short + 7 long, 82 s resting (14 %); 10 of 24 ended by a hit (all real 1-px HP
  drops, ~7 HP); long breaks averaged 7.5 s actual of 12.4 planned (mobs walk into us on a crowded floor).
- **50 kills = 5.0/min, but by location:** min 0-6 at dot x ~150 (right side, bot pack): 0-5 kills/min, 49 %
  of engagements 'lost target before reaching it' (median |dx| at loss 132 px, 1.8 s after engage); min 7-9 at dot
  x ~85-105: 10-11 kills/min, mobs on screen ~0.65/tick vs ~0.35. The spawn walk took 6 min to get us out.
- Out of MP almost all run (no MP potions): `c` held 91 s vs Power Strike 28 s -> less damage share vs bots.
- 238 engagements -> 50 kills (21 %); 60 closer-switches + 26 reach-switches; 48 blind swings; walking 44 % of time.

### Session 16 - user's verdict on the improvement list + built
- The user: (1) leave contested zones -> **no, part of the hunt revamp**; (2) MP potions -> **no, they're expensive,
  saving them**; (5) step away before long breaks -> **no**; (6) blind swings -> hunt refactor later.
- **Built (3) no far chases when contested:** `Brain._lost_one` on 'lost target before reaching it' / 'killed by
  someone else' / 'gone, no EXP'; `timing.crowd_losses` 3 within `crowd_window_s` 45 -> `contested`: `_pickable`
  refuses new targets farther than `zones.chase_max` 200 px (unless fighting us). Log "contested: only mobs within
  200 px" / "far mobs are fair game again". Replay of rest10m_b: contested ~95 % of that crowded run.
- **Built (4) fewer switches:** a closer mob takes over only if closer by max(`zones.closer_margin` 40 px,
  `closer_ratio` 0.25 x distance) (was 20 px); `closer_cooldown_s` 0.4 -> 0.8. Reach switches unchanged.
- 4 new tests; all green. **Not live-tested.**

### Session 16 - breaks REMOVED (the user: LD right after the test = fail)
- LD 18:31:43 in the user's serve hunt (with rests, 256 s in). All rest/break code, config, `--no-rests`, tests
  and the conftest fixture removed; tests green. (The contested/closer-switch changes stay.)
- `runs/prec/ld_hunts.py [DATE]`: every hunt on the wall clock vs every LD (watch log). 2026-11-02: ~1 LD per
  35 min hunted, gaps 2-74 min, 25-946 kills between LDs; no link to loot, Z rate, map or hunt length so far.
- Seen on the 18:31 LD screenshot: chat "You don't have enough MP to use this skill" at MP 10/359 - Power Strike
  pressed with too little MP (`basic_below_mp` 0.025 = 9 MP; lv 18 needs more). A visible bot tell; not fixed yet.

### Session 16 - HP/MP from the HUD numbers only (the user) + Power Strike MP fix
- The user: "look ONLY at the numbers above the bar" (HP [409/783], MP [10/359], EXP 2,179 [15.89%]).
  `hud.read_pair(frame, HP_TEXT|MP_TEXT)` reads the digits between the green brackets (6x7 cells, same font as the
  EXP points, `assets/exp_digits.npy` + new `assets/hud_slash.npy`; 5 px commas). Robust to JPEG frames: every
  pair of green pieces tried as brackets, start offsets +3..+6, stop at a green (']') cell. 3000 random recorded
  frames: 99 % read; every disagreement with the old bar fill checked was the bar being wrong (flashing MP bar).
  ~2.3 ms/frame. `hp_fill`/`mp_fill`/`HP_BOX`/`MP_BOX` removed. Observation: `hp_now/hp_max/mp_now/mp_max`;
  `hp = hp_raw = cur/max`. Unreadable -> last good reading; a new max only after 2 reads in a row.
- **Power Strike fix:** `_pick_attack` measures the skill's MP cost (median of the last 5 MP drops while the skill
  is held, `skill_cost_max` 60) -> plain attack when MP < cost, skill again at MP >= cost. Cost unknown: skill
  held `skill_stall_s` 1.5 s under 15 % MP with MP not dropping -> plain attack, skill again from that MP + 1.
  No exact MP -> old share thresholds. Log "space costs N MP (measured)". **Not live-tested.**

## (lines replaced in HANDOFF on 2026-11-08: stale branch state, v1 wording)
**Branch state (2026-11-08 late):** `dev` = `a6158f7` + UNCOMMITTED: steps 1-2 below (probes, per-press Weapon,
swing length from the client, `--attack-speed`). Older note: `dev` = main + `9a32d7f` (map recognition). UNCOMMITTED on dev (ask before committing):
`--mob-score` flag (run/serve; sets perception.sprite_score + TrackCfg.for_mob_score probe score; test in
test_world.py), REACT_S 0.18-0.32 -> 0.04-0.10 s (v2/combat.py), `tools/combat/probe/` (analysis scripts + README).
1106 tests green. The user's game setup now: polearm with SLOW attack speed, `q` set to the PLAIN attack (saves MP),
in a PARTY -> MP drops don't count swings and EXP rises are party shares, not kills (use `probe/after.py`,
`probe/stale.py`, frames). Live runs this session: `runs/v2/2026110{7_191504_1,7_191658_1,7_191756_1,7_191848_2}`
(--mob-score 0.65/0.70/0.80/0.80, the last with frames), `runs/v2/` itself (a 3-min `run` with frames, REACT_S old),
`runs/v2/react1` (3 min, frames, REACT_S new). Run tests with `run ... --frames-every 3` into a SUBFOLDER.
2. **DONE 2026-11-08, NOT live-tested, uncommitted on `dev`:** v2/combat.py Weapon = one press per swing (`ready` ->
- **Reaction**: `Brain.step` checks it **first** (before potions): Release + `Stop("LIE DETECTOR ...")`. The runner
- Multi-line edits: a small Python script (heredoc into the venv python) with `assert s.count(a) == 1` before
  each replace works well; long inline `-c` one-liners break on quoting.

## ===== HANDOFF.md as it stood on 2026-11-21 (commit 3f16e93, branch `rules`), moved here verbatim =====
Nothing below was edited. "below / above / the first section" pointers inside refer to that old layout. Its
stable sections (working style, environment, commands, code map, gotchas) were also carried into CLAUDE.md and
.claude/rules/, its START HERE into the new HANDOFF.md, its prompts 2 and 3 into docs/prompts/.

## (old HANDOFF title line)
# maplebrain — session handoff (updated 2026-11-21)
**Read this file top to bottom; it holds only the current state.** NEXT SESSION = "START HERE NEXT SESSION" below:
**2026-11-21: the planning was recalibrated with the user (the first section below): next = the tracker, redone
from scratch so that it is ready for ML, and a simulator; before the tracker's plan session come two preparation
sessions (the rules write-up, the kept replay of the bank). The corpus work (PLAN-data.md) is done as far as it
goes: `data` = `dev`.**
2026-11-17 the OLD PERCEPTION IS DELETED (branch `perception-only` off `perception`; the user merges): the scene
camera + the fit are the only mob perception, clean maps + the native window only, a lost camera pauses the
hunt. Before it: the perception redesign (**PLAN-perception.md**) steps 0-3 DONE and live-checked (3.4's hunt:
"absolutely MASSIVE difference in bot behavior"); brain v3 (**PLAN-v3.md**) steps 1-3 DONE, Platform mode live.
NEXT (the user, 2026-11-17): **the recording corpus first (PLAN-data.md, OK'd), step 4 (the tracker) waits for it.**
2026-11-17 PLAN-data.md **Session 1 BUILT on branch `data`** (the recorder, lossless video, the corpus tool; gates
a / d / e passed): its live gates wait for the user's recorded walk + a `serve --video` hunt (START HERE).
2026-11-18: `data` rebased on `dev` (loot part 1 merged). The user: recording this way is THE way data is collected
from now on - one bank for perception, the live map + tracking, later AI training; footage replaces the gates ->
the recorder also writes the mouse buttons + `session.json`; the corpus is at `F:\dev\maple-corpus`
(`config.CORPUS`), **filed as a folder per map** (`maps\<map>\<stay>\`: every stay's frames written again
losslessly and proven identical; built the same day, START HERE).
Sessions 6-23, the old brain (v1), and superseded plans moved verbatim to **HISTORY.md** on 2026-11-08: grep it for
old runs, numbers and decisions.
Latest: 2026-11-15 Platform mode live (runs below), F9 mark fix; the hybrid BT + imitation-learning proposal reviewed
and declined (below); VM work parked on `vnc-keys`. 2026-11-09 edge ghosts fixed + live-checked (`runs/v2/air1/fix3`), package renamed maplebot -> maplebrain;
`main` = `dev` = 5998a33, pushed. 2026-11-08 attack per press built + live (`runs/v2/press1`; the user: "the most significant change in bot
behavior since start"), speed regression test, brain v3 planned; 2026-11-07 map recognition measures the minimap
window; 2026-11-05 M2 combat live, brain v2 split into parts; M1 movement done.

## START HERE NEXT SESSION (2026-11-21): the recalibration - tracking ready for ML + a simulator; next = the rules write-up
**The user's goal (2026-11-19):** "have a great perception / tracking / data model in order to feed that into an
ai to see how many hours of farming on a specific map with a specific class and style are needed to teach it to
farm a map efficiently and humanlike. Then benchmark different models at the same job". **Priorities
(2026-11-20):** "good tracking ready for ML applications, and a simulator that can 1 - show the current state of
the game live just like livemap but with real assets, 2 - take our input and be used to train AI". **Left open by
the user:** a full FSM or a cloned-behaviour AI. It does not change the order below; both get scored in the
simulator once it exists.

### Decided by the user
- **v83 is the rulebook (2026-11-20):** "no guessing or measuring v83 client is more than good enough, the server
  behavior hasn't changed that much over the years and certainly would not affect bot behavior - all the concepts
  are the same". Game rules come from v83 code + our client files, never from guesses, and measuring them from
  footage is not a precondition. Sources: HeavenClient (github.com/gmh5225/MapleStory-HeavenClient: the movement
  of our character AND of the mobs - the client simulates both) and Cosmic (github.com/P0nk/Cosmic: the server's
  side - respawn, EXP, drops). Both online and AGPL-3.0 on 2026-11-20, neither cloned on this PC. The project's
  2026-11-03 reading is in HISTORY.md (grep v83 / HeavenClient / Cosmic: Physics.img = v83 exactly, live walk /
  jump numbers matched, first notes on Mob.cpp).
- **Graphics settings (2026-11-21): small damage numbers, own skill effects 20 %, other players' 0 %.** The
  standard from now on; the tracker is designed on footage at these settings. Captures at them: the two Line 1
  captures below (no label says so; checked by eye against a normal-settings capture: no burst over our character
  at `q`, smaller digits) and `20261119_210307_1#0` (label `new-settings`). Everything older = normal settings.
- **Not wanted now:** the two bot hunts for PLAN-data gate (b)'s tick cost; loot scene 3 of PLAN-loot.md section
  13 (windows over drops: "inventory will come much later down the line and is not a part of tracking").
- **Drops in the tracker:** "expect the loot to be there for 2 mins (max loot decay time) and if it disappears
  then update the model" - a drop stays in the model from its first resting sighting until its place is seen
  without it, or until it is 130 s old when we never look there again.

### The footage for the tracker is recorded (2026-11-21)
`20261121_000219_2#0`: **Line 1 <Area 1>, 30.6 minutes of the user's farming, one stay** - 110,082 frames at 60.0
a second, 0 dropped, 10.8 GB, filed by itself in 195 s; 835 presses of `q`, 679 of `z` (pickup), 130 of `e`, 30
of `w`, potions 62 MP / 25 HP; no pet, other players on the map, one 1.2 s pause at 1,476 s (the game lost focus).
`20261120_235747_1#0`: the same map, 4.2 minutes, 0 dropped. Bank: 19 recordings, 50 captures, 93 minutes,
31.9 GB (F: ~240 GB free). Before these two the longest farming capture at the full rate was 2.9 minutes.
**Loot scenes 1-2 were answered from the 30-minute capture** (PLAN-loot.md section 13's result block): a drop left
alone lies 2 minutes (40 of 40 went 118.5-128.5 s after coming to rest, removed in rounds ~10.1 s apart; none
earlier), it fades out in place over ~1 s; our own pickup = a hop up toward us for ~0.5 s, then a short fade, from
within ~50 px at the drop's height. Tools: `tools/loot/life_capture.py`, `end_sheet.py`; the replay rows (every
3rd frame) are in `F:\dev\maple-corpus\work\20261121_000219_2#0\replay\loot3.jsonl`.

### The rules write-up is DONE (2026-11-21, branch `rules`, the user merges it into `dev`)
**`docs/game_rules.md`** holds the game's rules as v83 code has them, in px and seconds, each with its source
line and the client-file field it reads: sections A-K (our movement, being hit, mobs' movement, a mob that was
hit, spawning, our attacks + every Warrior / Spearman skill in the client files, EXP, drops, potions, the camera,
clocks) and three tables (every mob.json / map.json / Physics.img field -> its rule; our code against the rules;
the questions). Sources cloned to `C:\Users\Yoav\dev\v83-ref\` (HeavenClient 0daa69d, Cosmic fec53bc; reading
only). `tools/cwdata/export.ps1` now also exports `Skill\130.img.xml` and `String\Skill.img.xml` (re-run clean;
`assets build` not re-run). Open = table 3 of the doc, 21 questions; the ones that shape the next sessions: how
a mob with aggro moves and attacks is in no source (HeavenClient has the flag only); mob movement exists only in
HeavenClient's approximated physics (top speed (speed + 100) x 0.625 px/s, a decision every > 1.6 s, knockback
~27 px in 0.25 s); the walk range `rx0`/`rx1`, `fs`, `summonType`, `mobRate` are read by no source; Cosmic's
respawn numbers (a round every 10 s, 75 % of the spawn points with one player) are that emulator's config and
design; Classic World's skill list is not v83's; which skills are on `w` / `e`. No pytest (a doc).
**The user's answers (2026-11-21):** Classic World raised the base jump and move speed, so our fitted movement
values stand over v83's constants (`Nav.jump_vx` 155 etc.); the swing length stays `(10 + attackSpeed) / 16` for
now, to be recalculated with the tracker; **no further work on server data (Cosmic: respawn, aggro, drop
lifetime, EXP) until a job needs it.**

### Proposed by Claude in these sessions (the user works along it; not OK'd as a whole)
- **One description of the game's state, three programs around it:** the tracker (the game's screen -> the
  state), the simulator's engine (the state + our input -> the next state, by the v83 rules), the viewer (the
  state -> a picture with real assets = PLAN-livemap.md, prototype `tools/livemap/proto.py`). The user's use 1 of
  the simulator = tracker + viewer, use 2 = the engine. The rules serve both sides: for the engine they are how
  the world advances, for the tracker how a mob can have moved between two frames.
- **What "ready for ML" asks of the tracker** (input for PLAN-tracker.md): (1) the same tracks live and from a
  replayed recording - inputs = the frame's facts + the key log + map data, nothing from the scripted brain,
  nothing tied to one class (read what happened to the mob, not what our weapon should have done); (2) a
  hindsight twin (looks both ways in time on a recording) = the truth the live tracker is graded on and the
  labeller of the user's play, never an input of the AI - prototyped in `tools/perc/track/oracle.py`, `score.py`;
  (3) facts, not verdicts: seen or not, covered by what, for how long, how see-through - in place of today's
  timeouts (lose_s 0.5, fight_s 1.2, covered_s / hidden_s 2.0); (4) one identity per mob with its history (hits
  taken, age), identity switches per mob life as a gate number; (5) events as outputs (spawned, hit, died by our
  last hit or not, dropped, picked up, we got hurt) = the training labels and the scoreboard, kills counted the
  same way for the user, the scripted bot and any model; (6) the whole map with memory (per platform: last seen
  when, how many, the respawn rule) and a slot for everything that moves: mobs, drops, other players, us (our
  facing is still a belief from the keys); (7) perception one-way (today the tracker calls back for a second
  look), so each frame's facts are computed once and a tracker change re-runs in seconds.
- **Parked until the FSM-or-clone decision:** REWORKS.md's Execution and Brain reworks, v3 steps 4-6 (the FSM
  path); hours of recordings on one map, the dataset builder, the training code (the clone path). Parked without
  a date: Perion's moving clouds, wide maps, by-eye validation of every map (PLAN-data Sessions 2-3: only its
  automatic half runs, inside prompt 2 below), the one gate list on the bank, the CPU mode.

### The order from here
1. **Opus: the rules write-up** -> `docs/game_rules.md` (prompt 1). No GPU, no design decisions. Branch `rules`;
   the user merges it into `dev` (the tracker and the simulator both read the doc).
2. **Opus: one replay of the bank, kept** + today's tracker scored on it -> `REPORT-track-before.md` (prompt 2).
   About an hour of GPU: best while the user is not recording. Branch `tracker`.
3. **Fable (max): the tracker plan session** -> `PLAN-tracker.md`, PROPOSED until the user's OK (prompt 3).
4. **Opus: the tracker built in shadow** beside today's, switched when it matches or beats it. Beside it, at any
   time: the viewer (PLAN-livemap.md Session 1 - its prompt says "from the current head of `perception`": use
   `dev`), then the engine's own plan session (the engine outputs the tracker's state description).
5. **FSM or clone**, decided on what both score in the simulator and live.

**Prompt 1 - the rules write-up (Opus, high):**
```
You are the executor of the rules write-up. Read HANDOFF.md's START HERE first: it holds the decisions this
prompt rests on. Goal of this session: ONE file, docs/game_rules.md - the game's rules as v83 code has them, in
our units, each tied to the client-file field it reads. It is the rulebook for two later jobs: the tracker
redesign (how a mob can move, be thrown, die and respawn between two frames) and the simulator's engine (how the
world advances from our input). No code is written in this session.

The user's rule (2026-11-20): v83 is the rulebook - "no guessing or measuring". Take every rule from the sources
below. Where no source has a rule, write NOT FOUND and put a question for me in the list at the end; never fill
a gap with a guess, and do not propose measuring it from footage.

Sources
1. HeavenClient, a v83 client re-implementation (C++): https://github.com/gmh5225/MapleStory-HeavenClient - the
   movement of our character AND of the mobs (the client simulates both), the camera, drops in flight, damage
   numbers.
2. Cosmic, a GMS v83 server emulator (Java): https://github.com/P0nk/Cosmic - respawning, which client moves a
   mob (the "controller") and aggro, damage and its checks, EXP, drops (lifetime, ownership), potions, levels.
3. https://github.com/neeerp/RustMS/issues/295 - v83 player physics read out of the original client's movement
   code.
4. Our client files (Classic World): C:\Users\Yoav\dev\cw-data\export\ (XML: Map\Physics.img.xml, Mob\, Skill\,
   Afterimage\, Character\, Item\, Etc\) and what `assets build` made of them in assets/mcw/ (assets/README.md).
5. What the project already read: HISTORY.md (grep v83, HeavenClient, Cosmic, CVecCtrl) and the section "Game
   rules from open-source code" in C:\Users\Yoav\.claude\plans\read-handoff-read-relevant-rustling-castle.md.
Clone 1 and 2 with `git clone --depth 1` into NEW empty folders C:\Users\Yoav\dev\v83-ref\HeavenClient and
C:\Users\Yoav\dev\v83-ref\Cosmic (outside the repo). They are reading material only: build nothing, run nothing
from them, execute none of their scripts. Write each clone's commit hash at the top of the doc.

What every rule entry holds
- the rule in plain words, in game terms (the reader knows the game, not the code);
- the formula and its constants, converted to pixels and seconds (say how: e.g. the client's update step in ms);
- where it is: repository, file, function, line range;
- which client-file field feeds it - our name in assets/mcw and the client's name (e.g. mob.json info.speed);
- what our code does today for the same thing (file:line) and one word: same / differs / missing.

Topics (a section each; add what the sources hold beyond them)
A. Our character's movement: walking (force, drag, top speed, the speed stat), slopes, stopping, the jump (force,
   the jump stat), control in the air, falling (gravity, the fall-speed cap), dropping through a platform
   (down + jump), ropes and ladders (when a grab succeeds, climbing speed, jumping off), lying down, map edges.
B. Being hit: touching a mob (bodyAttack, PADamage against our defence, the miss chance), the knockback (which
   way, how far, how long), the time we cannot be hit again, a mob's own attacks (attack / skill entries).
C. Mobs' movement: speed from speed / flySpeed; when a mob decides and the odds (stand, left, right, jump);
   platform ends and its walk range (walkAreaX1/X2), fs; jumpers; flyers; which animation plays when and for how
   long (frame delays).
D. A mob that was hit: the knockback rule (pushed), its force and length, the hit pose's length, turning on the
   attacker and following (aggro: whom it follows, for how long; the "controller" - which player's client moves
   the mob - and when it changes), HP, death (the die animation, when the body is gone).
E. Spawning: mobTime, mobRate, the map's mob cap, how often the server refills and how many per round, which
   spawn points, how a new mob appears (summonType, the fade-in), the first spawn on an empty map.
F. Our attacks: from a key press to the hit (the swing's length from the weapon's attack speed and the stance -
   check it against brain/reach.py's (10 + attackSpeed) / 16; when in the swing the hit lands), which mobs a
   plain attack and each skill hits (how many, the box from Afterimage / the skill's lt-rb), the damage range
   from the character's stats (the spear / polearm formulas, mastery), the mob's defence (PDDamage), hit or miss
   (accuracy, eva, level difference), the damage digits.
   Skills: the character is a Spearman, level 31; the keys w and e are skills the code does not know. List every
   Warrior (100) and Spearman (130) skill the client files hold with its box, mob count, MP cost and timing, so I
   can say which key is which. The export holds Skill\000-400.img.xml only: if 130 is not in it, say so
   (extending the export = tools/cwdata/export.ps1, memory cw-client-data-harepacker - only if it is a small job).
G. EXP and levels: the EXP of a kill (exp), the share by damage dealt and in a party, the level table.
H. Drops: when a drop appears after a death, its flight and where it lands, how long it lies, who may take it
   and when that changes, the pickup's reach and its animation, when a press of the pickup key takes nothing, a
   pet's pickup, meso amounts. Drop TABLES are server data: say where Cosmic keeps them, copy none. Seen on our
   own footage (PLAN-loot.md section 13's result): a drop lies 120-130 s and goes in rounds ~10 s apart - write
   what the code says next to it.
I. Potions and recovery: what the potions on my keys restore (Item data), natural HP / MP recovery.
J. The camera: how the view follows the character and where it stops (vrBounds), so "what the screen shows" can
   be worked out from where we stand.
K. Clocks: the client's update step, the server's periods that show on screen (respawn, drop expiry).

Three tables at the end
1. Every field of mob.json `info`, of map.json (the spawns and `info`) and of Physics.img -> the rule that reads
   it, or "no rule found reads it".
2. Our code against the rules: nav/sim.py and config.Nav, perception/world.py TrackCfg (gate_x, vmax, hit_s ...),
   the brain's constants (SWING_LAND_S, moves.LAG), tests/test_brain_v2.py FakeMobs. No code changes.
3. Questions for me: every NOT FOUND, every place the two sources disagree, every Classic World field v83 code
   does not know. One known already: HISTORY.md says HeavenClient's Mob.cpp has an aggro flag but no chase.

Not in this session: a simulator, a tracker, anything under maplebrain/, measuring from footage, the game's own
binary or its anti-cheat, a private server.

House rules: branch `rules` off `dev`; Python = .venv\Scripts\python.exe; a `record` or `watch` process may be
running - never stop it; nothing is ever pressed into the game; no sed on repo files (CRLF: the Edit tool); both
sources are AGPL-3.0 - write the rules in your own words, quote a constant or one line at most, always with its
file reference; define each term in game terms the first time it appears. Commit and push the branch, no Claude
attribution. No pytest is needed for a doc. Be terse in chat: the doc carries the detail.

Done means: every topic has its section or a plain NOT FOUND; every number has a source reference and units;
the three tables exist; HANDOFF has one paragraph on what the doc holds and what is open. Then report: the
topics covered, the NOT FOUND list, the questions for me. A source that cannot be cloned or lacks a whole topic:
say so and go on with the rest.
```

**Prompt 2 - the kept replay and the "before" numbers (Opus, high):**
```
You are the executor of the tracker's preparation: one replay of the bank, kept, and today's tracker scored on
it. Read HANDOFF.md's START HERE first. Nothing in maplebrain/ changes in this session: it measures.
Branch `tracker`: `git branch -f tracker dev` first (it has no commits of its own), then check it out.

Why: the tracker is redesigned next, in a plan session. REWORKS.md's rule: the gate exists before the design.
The planner needs (a) perception's per-frame output on the bank's 60-frames-a-second footage, stored, so tracker
prototypes run in seconds without the GPU; (b) which captures perception is sound on; (c) today's tracker scored
against the hindsight truth - the "before" numbers.

The material
- The bank: F:\dev\maple-corpus (`python tools\data\corpus.py list --stays`). Take every capture of the dev group
  recorded at the full rate (n_frames / (minutes * 60) > 45) on a map with a clean scene model, labels farming or
  traveling; not the two `bot` hunts, not the old every-3rd-frame recordings. NEVER the hold-out group (the tools
  refuse it without --holdout: do not pass it). The long one is the design capture: 20261121_000219_2#0 (Line 1
  <Area 1>, 30.6 minutes, the settings the user keeps); 20261120_235747_1#0 is its 4-minute twin.
- tools/perc/track/ (untracked, written by the plan session that was stopped on 2026-11-17): load.py (a run's
  ticks -> the fit's mobs per tick, tracklets), dump.py (per frame everything a tracker could ask: the fit's mobs,
  today's tracks and looks, the patches, and two bitmaps - where the frame shows the expected scene / where a mob
  could show), oracle.py (the hindsight truth: the fit's own mobs linked, then stitched across their unseen
  moments looking both ways in time = "chains"), score.py (a tracker's tracks against the chains: HELD /
  DEAD-LIVE / GHOST / SWITCHES / FOUND), e10_basics.py, e12_why.py. Read each file's docstring. They were written
  for PNG run folders with a ticks.jsonl (dump.py still calls replay.saved_frames, which is gone).

Steps
1. Port tools/perc/track/ to bank captures: a capture's id SESSION#K through tools/perc/frames.py `clip` (as
   tools/perc/replay/run.py does); a `record` capture has no ticks.jsonl - its "ticks" are a replay of every
   frame. Outputs under F:\dev\maple-corpus\work\SESSION#K\track\ (never in the repo, never on C:). Commit the
   folder.
2. The kept replay: the live Perceiver, unchanged, over EVERY frame of each chosen capture (the live rate),
   written once: per frame the camera, our place, the fit's mobs, the looks at today's tracks, today's tracks,
   the drops, the patches, the two bitmaps. Say per capture: frames, seconds of GPU time, GB written. The game
   may be running and a `record` process is loaded: while the user is recording (a folder in
   F:\dev\maple-corpus\incoming), wait.
3. Per capture, automatic (PLAN-data.md section 6 item 1): the share of frames with the scene camera found, the
   share of the known scenery's pixels the scene explains, mobs tracked, the tick's ms. PLAN-data's stop rules
   become a verdict per capture (camera lost on > 1 % of the frames, or < 95 % explained -> "not sound": listed,
   left out of step 4), not a stop of the session.
4. Today's tracker against the chains (score.py), per sound capture and pooled, at the live rate: HELD by gap
   length, DEAD-LIVE, GHOST, SWITCHES, FOUND; e12_why.py's classes of why a chain is lost.
5. The truth's own check, by eye (the reference is your judgment, never a tool's agreement): 40 stitched gaps and
   20 chain ends picked at random over the sound captures, each as a sheet of frames around it - is it the same
   mob across the gap, did it really die / leave / get covered? Report right / wrong / can't tell.
6. REPORT-track-before.md (repo root): the tables of 3-5 in plain words, each term defined in game terms the
   first time; what the kept replay holds and how to load it; anything that surprised you. HANDOFF: one paragraph.

Rules: no change to perception or the tracker, no threshold tuned, nothing fixed - list what you find. Python =
.venv\Scripts\python.exe; long jobs with run_in_background; never stop `record` / `watch`; nothing pressed into
the game; no sed on repo files (CRLF); pytest + the 'bot speed' line before the commit (it must not move: nothing
on the bot's path changed); commit + push `tracker`, no Claude attribution. A step that cannot work as written:
stop that step with the numbers and go on with the others.
```

**Prompt 3 - the tracker plan session (Fable, max):**
```
Tracker plan session. Read HANDOFF.md's START HERE, then docs/game_rules.md, REPORT-track-before.md,
PLAN-perception.md step 4, PLAN-loot.md (drops are part of this rework: section 13's result and my rule for
them), REWORKS.md's recipe, tools/perc/track/. Design the tracker from scratch as the state an AI learns from
and is scored by, and the one state description three programs share (the tracker, the simulator's engine, the
viewer). Experiments first, on the kept replay (no GPU needed for prototypes), dev group only. Then
PLAN-tracker.md: PROPOSED, with per-step gates on footage, stop rules and ready-to-paste Opus prompts. Build
nothing in maplebrain/. Ask me game-knowledge questions directly.
```

## Edge ghosts at Ant Tunnel IV's right wall (2026-11-09, DONE: fix e68066e on main + dev; live-checked `runs/v2/air1/fix3`)
**Seen:** `runs/v2/20261109_003124_1` (no frames) 362-382 s: 17 presses + "kill #56" at a "Zombie Mushroom" that isn't
there; `runs/v2/20261109_011503_1` (frames) 56.5-63 s the same ("stuck on the side of the map"). Both: camera at the
map's right wall (vrBounds right 2610 = the screen's right edge), track feet at screen x 1366-1376, y ~468, score
0.57-0.68. Pictures of the third case are in `runs/v2/air1/20261109_014902_1` (ghost_vision.gif / ghost_play.gif /
ghost_live_50.0.png: make_images.py functions, crop 486..1366 x 110..605).
**Cause:** born from the search around a DYING mob at the wall (78 -> 89, 509 -> 512 -> 546 -> 547): a live pose there
became a new track at the follow bar (0.55), past `--mob-score`; tentative -> live on 2 sightings. The visible-only
search compares half a mushroom (37-48 % of its body on screen) with lit stalagmites. (The whole-screen search pads the
frame's right / bottom edge with copies of the last column, too.) `--mob-score 0.70` would NOT have stopped it.
**Third case (live test `runs/v2/air1/20261109_014902_1`, the fix (1)+(2) on):** a REAL mob (track 72, 0.98) walked
to the wall at 46.6 s; at 47.0 its near search matched the wall spot (0.57-0.64) and the track stayed there 17 s
(swings, "stuck"). GIFs + still in that run folder (ghost_vision.gif / ghost_play.gif, 44-60 s).
**Fix (world.py):** (1) a live pose on a dying mob's spot needs `probe_score` (= the mob score), like any new mob;
(2) `new_onscreen` 0.6: a new track needs 60 % of its body box inside the play area (stat `rejected_edge`);
(3) `edge_score` 0.70: ANY sighting (whole-screen or near, known tracks too) with < 60 % of the body on screen counts
only at >= 0.70 (`_weak_edge`). Such sightings in 6 Ant Tunnel runs: ghosts p50 0.62, max 0.68 (0 of 1685 pass);
real mobs 80 % pass, the rest are unseen frames (coasting). Separate from `--mob-score` (still 0.65).
Tests: tests/test_world.py (3), tests/test_world_edge.py (real frames, tests/fixtures/edge_ghost, 4 frames). All green;
bot speed 58.6 ms vs baseline 59.6.
**Replay, old vs new world.py** (live Perceiver on the recorded frames, mob score 0.65; ~6 fps vs 28 live):
011503_1 -6 weak (the ghost too), real 89 -> 89; air1 real 87 -> 87, the real mob's track follows it to its death
(52.1 s) and never sits at the wall (old: 178 frames there); 191848_2 -10 weak, real 103 -> 103; press1 -12 weak,
real 167 -> 163; react1 -6 weak, real 187 -> 186. The real ones lost / later: at the screen edges 460-750 px away or
250-430 px above / below us (never targeted), 2 picked up 0.3-0.5 s later at the edge, and ONE near us (press1
174.5 s): a Horny Mushroom walking in behind a dying one, only seen at 0.575 there, then an off-platform hit: watch
for "late on a mob that steps in where one died" live.
**Live check `runs/v2/air1/fix3`** (2.4 min hunting, mob score 0.65, camera at the right wall 85 % of the time): no
ghost at the wall, every counted sighting < 60 % on screen >= 0.705; the user: "the edge ghost seems resolved". 74
presses: solid 51 (69 %, was 61 % in 003124_1), stale 16, nothing 7. `--mob-score` stays 0.65 (the user may test 0.70).
The remaining air presses -> P2 accuracy, A2 / A4 / A6 below.

## Goal
A **fully automated mob farmer** for **MapleStory Classic World** (official GMS Classic, launched 2026-10-21):
find mobs, fight them like a player, pick up loot, use potions, and **navigate platforms (jump up / drop down,
later ropes/ladders)**. Vision-only: reads the screen, sends key presses; never reads memory or packets.
The user supervises every run at the PC. Botting is against Nexon's ToS (ban risk); the user accepted it.

## Earlier START HERE (2026-11-19): the corpus - PLAN-data.md Session 1 is BUILT (branch `data`); the first walk is filed
**2026-11-21: the two hunts for gate (b)'s tick cost are NOT wanted now (the user: "--video while serve is not
important atm"); more walks are welcome but nothing waits for them. Current next steps: the first section of this
file.**
**State 2026-11-17 (branch `data` off `dev`, pushed; the user merges):** the recorder, the video writer / reader,
the corpus tool and the ported tools are built and tested; gates (a), (d), (e) PASSED; **2026-11-19: (c) and (f)
PASSED on the user's first walk, (b) in its recording half** - the two hunts for the tick cost are still owed
(below). The corpus exists: `F:\dev\maple-corpus` holds the 11 old native PNG recordings, filed
by map (11 stays in 7 map folders; the PNG folders in `runs/` are untouched - every gate still reads them, see
below).
**The tracker redesign (step 4, the section below) still waits for the corpus.** 2026-11-18: `data` was rebased
on `dev` (loot part 1 merged) and the loot tools read frames through the corpus reader (bed4333).

### HOW THE USER'S RECORDINGS GET INTO THE BANK (read this first in a fresh session; 2026-11-19)
**The recorder files its own recordings.** The user runs `python -m maplebrain record --label exploration`
(F7 start, F8 stop; chat MINIMIZED - the user's rule since 2026-11-19: the bot plays so, an open chat hides the
lowest strip of the map). While it records it notices every loading screen (a run of black frames: the game
always shows one between two maps - measured on 14 changes, confirmed by the user in the game) and starts a new
video file there. At F8 it starts `tools/data/corpus.py add` on the recording in the background: every piece
between two loading screens is named with ~3 looks at its minimap and its files are MOVED into
`maps\<map> (<id>)\` (hold-out maps: `holdout\`); class + level into the manifest; a Lie Detector the
recorder saw is copied into `lie\`. The result is printed in the recorder's terminal and kept in
`F:\dev\maple-corpus\work\filing\<recording>.log` (after filing also `sessions\<recording>\filing.log`).
~0.2 s of tool time per recorded second (it was ~1.3 with the minimap cut done twice and every frame rewritten).

**What Claude does when the user says "more recordings" / "check the recordings":**
1. `ls F:\dev\maple-corpus\incoming` - a folder still there is either being recorded (never touch it, never
   stop `record`), being filed (`F:\dev\maple-corpus\.filing` exists), or NOT FILED: read
   `work\filing\<folder>.log` for why. `incoming\lie_*.png` = Lie Detectors met while no recording ran: leave.
2. Not filed because a stretch has no map name: `corpus.py add --dry <folder>` draws the frames into
   `work\cuts\<folder>\` - look at them. A map whose minimap is on screen but not named = a gap in the
   recogniser (nav/identify.py) to close first, then `corpus.py add <folder>`; a shop / a closed minimap =
   `corpus.py add --unknown <folder>`. `class / level NOT READ` = a new digit or class: add its picture to
   `tools/data/hud_glyphs.json` (`corpus.char_glyphs(frame)` prints it), then `corpus.py char`.
3. Report in plain words: the maps, time on each, labels, hold-out or not, frames a second / dropped (log.txt
   in `sessions\<recording>\`), the bank's totals (`corpus.py list`).
A recording made by a recorder started before this change (no pieces), a hunt (`--video`) or an old PNG
recording: `corpus.py add <folder>` cuts it by the minimap - a look every 10 s, halving between two looks that
disagree down to the exact frame (0.06-0.12 s per recorded second; the same 27 maps as the old look-a-second
cut on the four walks in the bank, edges within 9 frames) - and writes every capture again, read back frame by
frame. `add` STOPS at a stretch without a map name (`--unknown` files it); **no by-eye look at cut sheets any
more** (the user, 2026-11-19: "you don't need to verify again ... if the past cuts were OK" - 22 were looked
at, all right); `--dry` draws them when one is wanted.
The tool is described at the top of `tools/data/corpus.py` (the same text is `README.txt` in the bank);
`corpus.py list --stays` = what the bank holds, `verify [--frames]` = are the files what was filed.
Standing words of the user: the bank stays lean (nothing redundant kept), it lives on F:, never C:; say
"capture" and "labels".
**The live check of the new recorder PASSED (2026-11-19, recording 20261119_204522_1, 7.6 min, Henesys ->
Ellinia):** 27,274 frames at 60.0 a second, 0 dropped, queue at most 6 of 120 across 8 loading screens, time
between frames p99 19.7 / max 38.6 ms (as before); 9 pieces = 9 captures, every one named (26 of 27 looks),
filed by itself in 56 s = 0.12 s per recorded second. Bank: 47 captures. **Next steps:** the user goes on
walking (chat minimized); the two hunts for gate (b)'s tick cost are still owed; Session 2 (validation) when
the user says the walking is done. Ideas not built: drop preview.mp4 (the slowest part of filing now); count
`w` / `e` skill presses for the farming label once they are in `Keys`; add a label to a filed capture.

### 2026-11-19: Session 1b on the first walk - gates (c) and (f) PASSED, (b) half; the walk is in the bank
**The user's first walk** (`20261118_232410_1`: 2026-11-18 23:24, 16.4 minutes, recorded with the label
`exploration` on commit daec2b0 = the assets rebuilt from that day's client patch) went down the whole Ant Tunnel:
**Ant Tunnel I -> II -> III -> IV -> Dark Cave -> Dangerous Steam -> Deep Ant Tunnel I -> II -> Ant Tunnel Park ->
The Cave of Evil Eye I -> II -> III -> IV -> Drake Hunting Ground** = 14 maps, 13 map changes, 14 captures.
- **Gate (b), the recording half: PASSED.** 59,163 frames in 986.1 s = 60.0 a second, **0 dropped**, the queue at
  most 1 of 120, handing a frame over cost the loop 0.155 ms on average / 0.69 ms at most; time between frames
  p50 16.8 / p99 19.9 / max 54.1 ms (9 of 59,163 over 25 ms). **The tick-cost half is OPEN:** the two hunts
  (`serve F:\dev\maple-corpus\incoming --video` and `serve runs\v2`, same map and spot, ~2 minutes each) are not
  recorded yet. Smoothness: answered - "Game is smooth" (the user, 2026-11-19).
- **Gate (c): PASSED.** 6.27 GB = 0.38 GB a minute = 23 GB an hour (the plan allowed 0.2-0.7).
- **Gate (f): PASSED on this walk.** All 13 cut sheets looked at by eye: every cut sits on the portal's fade to
  black, and every name the tool gave is the name in the minimap's title on the frames before and after; each two
  maps in a row are joined by a portal in the client data (no map skipped). 1,872 frames looked at, 48 without
  a name, 202 named through the window measured beside them; no unnamed stretch outlasted a loading screen, so
  no "unknown" capture. **Loading screens: 0.22-0.60 s (median 0.33) -> `KEEP_S` = 2 s stays** (3 times the
  longest). Not yet seen by the cutter in real footage: a shop / a map without a minimap, a town, a death, a
  channel change, the world map opened over the minimap.
- **Filed** with `add --keep`: 14 captures, 59,163 frames, every one read back identical; then every capture's
  sheet.jpg looked at (each shows its one map, the labels fit) and `verify --frames` over the whole bank: all as
  filed. Cost: the cut 0.45 s + the filing 0.32 s per recorded second = **~46 minutes per recorded hour**,
  unattended. The original was deleted from `incoming\` on 2026-11-19 (the user: "delete anything redundant ...
  everything should be there"): every frame is in a capture, the small files are in
  `sessions\20261118_232410_1\` (compared byte for byte first; `verify` after: all as filed). From now on plain
  `add`, which empties `incoming\` itself. `E:\maple-corpus` (the first layout's copy) was deleted too, on the user's word.
- **The bank now:** 12 recordings, 25 captures, 18 maps, 37.3 minutes, 9.8 GB (F: 242 GB free = ~10 more hours).
  **Hold-out by the rule:** Deep Ant Tunnel I, Ant Tunnel Park, The Cave of Evil Eye II (3 of the walk's 14).
- In the footage: a Lie Detector (The Cave of Evil Eye I, capture #9, from ~28 s in for 22 s: its window is in
  the frames), two pauses of 7.4 s and 6.4 s (PowerShell in front: the clock jumps inside captures #9 and #11,
  their lengths include it), other players in almost every frame (the user: popular maps are always crowded).
- **`w` and `e` are skills the brain does not have yet** (the user, 2026-11-19; 288 and 76 taps, neither in
  `Keys`). The farming label counts only the attack keys of the day (`q`, `c`), so its counts are low where the
  user fought with `w` (Deep Ant Tunnel II is "farming" on exactly 5 presses of `q` beside 44 of `w`). When
  the skills get their entries in `Keys`, the label can count them (the keys are in every keys.jsonl).
- **The Lie Detector folder (the user, 2026-11-19): `F:\dev\maple-corpus\lie\`.** Every Lie Detector met while
  recording is copied there by `corpus.py add` (and by `corpus.py lie` for sessions filed before): the frames it
  is on screen (the bot's own recogniser, a look a second, then frame by frame for the edges) with 3 s before
  and after, lossless, with frames.jsonl (the mouse and its buttons per frame), keys.jsonl, lie.json,
  sheet.jpg, preview.mp4. A copy: the capture under `maps\` keeps every frame. `verify` checks the sections
  too. In it now: the one of this walk, `2026-11-18_233550_The Cave of Evil Eye I_0m27s_ld1` (id
  `20261118_232410_1@ld1`): on screen 22.4 s, 1,647 frames, 21 key presses, 1 click - the announcement, the
  "follow the fading figure with the mouse" mini-game, SUCCESS (the sheet looked at). The 11 older sessions
  were looked through: none. The look costs ~4 min per recorded hour on top of the filing.
- **Class and level (the user, 2026-11-19): in the manifest, not in the names** (`job`, `level`, `level_to`
  when a capture ends on another level; shown in route.txt, `list --stays`, the sheet's title). Read off the
  status bar's left end by comparing pixels with `tools/data/hud_glyphs.json`, which holds only what was met:
  the digits 3 and 1, the class Spearman. **A new digit or class reads as NOT READ in `add`'s output:** add its
  picture to hud_glyphs.json (`corpus.char_glyphs(frame)` prints it), then `corpus.py char`. All 25 captures:
  Spearman lv 31. Why not in the names: tools pick captures by the manifest, a level changes inside a capture,
  the paths are long already.
- **2026-11-19, later: two more recordings filed** (`20261119_122901_1`: Construction Site North of Kerning
  City, Sunset Sky; `20261119_123331_2`: Kerning City Construction Site, L Forest I-III, Kerning City Middle
  Forest I, 3-Way Road-Split, Forest West of Henesys, A Hill West of Henesys). In the second, two maps came out
  `unknown` with the minimap in plain sight: **a canvas wider than the minimap window scrolls sideways** and
  `MapIdentifier.fits` skipped it. Now `_scrolled`: the window's picture is searched for in the wide canvas,
  the part found is scored like any other (0.56-0.72 against 0.3 for the runner-up on those two maps; narrower
  maps unchanged at 0.93-0.99). **Side effect for the bot:** F7 now recognises wide maps it used to refuse;
  whether the locator / perception work on them is untested. Bank: 35 captures, 28 maps, 47 minutes, 14.9 GB.
- **Enough for Session 2?** No: 18 maps / 37 minutes, all but 4 in one dungeon. The plan's walk (section 4) is
  hours across the popular maps; Session 2 (the validation pass) starts when the user says the walk is done.
  More walks: `python -m maplebrain record [--label NAME]`, then `corpus.py add --dry` -> the sheets -> `add`.

**Labels (the user, 2026-11-19: "--scene should just be an added label, also farming and traveling are just labels
not modes"):** `record --label NAME` (as many as wanted; `--scene` is gone) gives a recording words for what the
player set out to do. A capture's `labels` (a list in its manifest line / stay.json = the words in its folder's
name) are those, then the one the tool works out from the keys (`corpus.play_label`: farming / traveling / town /
idle / bot): `2026-11-18_2324_exploration_farming_0m57s_s00`. They are only words - no tool behaves differently
for one. session.json holds `labels` (the recordings of 2026-11-18 hold one name under `scene`: still read).
Manifest lines are version 3 (2 had `mode` + `scene`; the bank's 11 lines were converted, the old manifest is
`work\manifest.v2.jsonl`). The attack presses are now counted with the recording's own keys (session.json
`config.keys`), not today's. Not built: giving a capture a label AFTER it was filed (the user's picture - "each
one has different labels" - may want it: `labels` + a folder rename).

### 2026-11-18: what the corpus is FOR (the user), and what was built for it
**The user's frame:** (1) this is the final way data is collected in this project; (2) the bank built with it
serves everything - validating perception, the live map data model and tracking on it, later custom AI training;
(3) footage recorded this way will replace all gated checks.
**Built for it (the capture side: what a recording cannot be given later):**
- **Mouse buttons** per frame: `frames.jsonl` `"b"` = the buttons held as bits (1 left, 2 right, 4 middle, 8 / 16
  the side buttons; absent = none), asked once per frame (`session.buttons`, ~1 microsecond; no hook in the
  mouse's path). The position (`"cur"`, frame pixels) was there already.
- **`RUN\session.json`** (`runtime/session.py`, written by the recorder, nobody types it): the whole config as it
  was (which key is the attack / jump / potions, the weapon, its speed), the code's commit, the client data's
  build, the wall clock at t = 0 (`epoch`), the capture (kind, picture, monitor refresh rate), what each input
  file holds. Without it "q went down" means nothing once keys or character change.
- **`record --label NAME`** (repeatable; first built as `--scene`): what the player set out to do (`exploration`;
  PLAN-loot.md section 13's three: `expiry`, `pickups`, `windows`); kept in session.json, a word in the names.
- **Where the recordings go = one parameter:** `CORPUS` in `maplebrain/config.py` (now `F:\dev\maple-corpus`;
  `record --corpus DIR`, `corpus.py --corpus DIR` or the environment variable MAPLE_CORPUS for one command).
  The 11 recordings were copied there from `E:\maple-corpus` (93 files, sha256 identical); the E: folder is left
  as it is. **This repo is on C: (76 GB free): never the corpus.** F: = an NVMe SSD (257 GB free = roughly 6-13
  hours of footage at the plan's estimate), E: = a USB hard disk (2.8 TB free): record on the SSD, archive to E:
  later (the user: "start on F, move to E later").
- For AI training: human play is recorded with `record` only (with perception running, `serve --observe` delays
  the key times).

**Loot and the footage gates (the user's question):** the frame-series gate is `tools/perc/replay/gate.py` - 6
clips (5 of ~1 minute + Dark Cave's 16 s; `--quick` = 3), the code before vs after a change on the same frames,
cached. Loot added its own: drops on all 9 recordings (14,962 frames, product = reference), its by-eye labels
(keyed recording + frame name), the cost bench (4 stretches). So FOUR lists name the same PNG folders under
`runs/` (gate.CLIPS, loot's pick.RUNS, bench_drops.CLIPS, run_all.RUNS). Nothing changes in what is captured
(drops need exact pixels and every frame: that is the recorder). What follows from it: one gate list naming bank
entries instead of four lists of `runs/` paths; a recording's name + frame numbers are its permanent identity
(loot's labels hang on them); the old clips hold every 3rd frame (~20 a second) - new footage shows the tracker
all 60, as live, so the gate list is re-chosen from it once it exists.

**The bank's layout (the user 2026-11-18: "filed per map, build it") - BUILT the same day:**
```
F:\dev\maple-corpus\
  README.txt  index.txt     the layout in the bank itself; `list`'s report, rewritten by every `add`
  incoming\                 fresh recordings; `add` empties it
  maps\Ant Tunnel IV (10005063)\2026-11-16_1548_farming_1m41s_s00\        one stay on a map = one folder
      Ant Tunnel IV_2026-11-16_1548_farming_1m41s_s00_000.mkv ...  frames.jsonl  keys.jsonl  stay.json
      video.json  sheet.jpg  preview.mp4   (+ ticks.jsonl, log.txt: a hunt / an observe run brings its own)
  maps\_unknown\<stay>\    stretches nobody could name (a shop has no minimap; the minimap closed)
  holdout\<map>\<stay>\    the same for the hold-out maps: apart, nothing opens them by accident
  sessions\<SESSION>\      session.json, log, notes, the whole keys.jsonl / frames.jsonl, route.txt, cuts\
  manifest.jsonl  labels\SESSION#K\  work\SESSION#K\
```
- **Ids for tools, names for people.** A stay's permanent id is `SESSION#K` (SESSION = the recording's folder
  name as recorded, K = its number in the session): what tools, labels and gates take (`clip` also takes the
  stay's folder). The folder's name is for people: date, the time the stay began, its labels, length, K. Labels
  = the player's (`record --label NAME`), then the tool's (`corpus.play_label`): `farming` (5+ attack presses),
  `traveling`, `town` (60 s+ on a map without mobs), `idle` (3 min+ without fighting), `bot` (a bot hunt). A
  better rule can rename folders.
- **`add` files physically:** every stay's frames are read from the recording in order and written again,
  losslessly, into the stay's folder (video files named `<map>_<stay>_000.mkv`: a file says what it is wherever
  it is copied). A stay's files begin with the frames nobody could name before it (its loading screen: `arrive`
  in its line), so every frame of a session is in exactly one stay; tools get the frames ON the map.
- **The proof:** each frame's fingerprint (sha256 of its pixels, 16 hex digits) is taken from the original as it
  is read and kept in the stay's frames.jsonl (`"h"`); every stay is then decoded again and compared (a second
  thread, while the next stay is written). Only then the manifest; only then is the original removed - and only
  an original inside `incoming\` (`--keep`: not even that; a folder elsewhere, like `runs/`, is never touched).
  A filing that fails leaves nothing half-filed and the recording as it was.
- **`corpus.py verify [--frames]`**: every video file against its sha256 in the manifest; `--frames`: every frame
  against its fingerprint - the proof after the move to E:.
- **Labels apart from tool output:** by-eye labels in `labels\SESSION#K\` (`Clip.keep`; label.py and patches.py
  write there), re-creatable output in `work\SESSION#K\`. A plain run folder keeps both in itself, as before.
- Also in a stay's folder, for people only: `sheet.jpg` (nine frames across it) and `preview.mp4` (half size,
  30 fps, lossy - the lossless files do not play in every player). `sessions\<SESSION>\route.txt` = the walk's
  maps in order.
- **Measured 2026-11-18:** the 11 old recordings re-filed from their video copies - 16,410 frames into 11 stays in
  7 map folders, every frame read back identical; then every filed frame against the PNG file it once was (runs/):
  0 of 16,410 differ; `verify --frames`: all as filed; the tracker replayed on a filed stay (Line 1 <Area 1>) = the
  gate's last cached replay of its PNG run on 541 of 541 rows; an unpacked PNG = the original. Filing costs ~8 ms a
  frame (write + read back: 3,858 frames in 31 s) on top of the map looks: at 60 fps roughly 40 minutes per
  recorded hour, unattended - the first walk gives the real figure
- **Decided by the user 2026-11-18:** the one gate list for the perception and loot gates = agreed, a FUTURE
  TASK designed once the corpus has substance (its own section below). **Sound is not recorded** ("vision only,
  like a Tesla"). Faster filing: not needed for now. The user's picture of the bank, which this layout is: "a
  directory for each map with multiple captures, each one has different labels, and possibly different uses" -
  a capture's labels = the words in its stay.json `labels` (exploration, farming) and the facts beside them (who
  played, date, length, attack presses, marks, group) + its by-eye labels in `labels\SESSION#K\`; a use = a list
  pointing at captures by id (today: the dev / hold-out group).
- **A limit:** footage can gate whatever reads the screen (perception, tracking, the live map, what the brain
  would press vs what the user pressed); not what depends on the bot's own actions (kills a minute, getting
  stuck): a recording does not answer back - those stay live runs.

### What the user runs (gates b, c, f) - an elevated PowerShell in `C:\Users\Yoav\dev\maple-work`, branch `data`
**2026-11-19: step 1 is done once (the first walk, above); step 2 - the two hunts - is still owed; more walks =
step 1 again, with `--label NAME` if wanted.**
`watch` running as always; no `serve` / `run` of an older branch left open. Game windowed 1366x768, logged in,
chat minimized, **the minimap open in its usual place**.
1. **The walk** (10+ minutes, 3+ maps; fight on at least one, only cross at least one):
   `.venv\Scripts\python -m maplebrain record`
   F7 in the game = start (rising chirp), F8 = stop (falling chirp), Ctrl+C in the console = quit. It writes
   `F:\dev\maple-corpus\incoming\<date_time>_1\` and prints the numbers. Say whether the game felt as smooth as
   without it. Optional: F12 (the marker key) when another player changes what you do.
2. **Two short hunts on the same map and spot, ~2 minutes each** (Ant Tunnel IV as usual), one with the video:
   `.venv\Scripts\python -m maplebrain serve F:\dev\maple-corpus\incoming --video`  (F7 ... F8, Ctrl+C)
   `.venv\Scripts\python -m maplebrain serve runs\v2`                              (F7 ... F8, Ctrl+C)
3. Claude then: `python tools\data\corpus.py add --dry F:\dev\maple-corpus\incoming\<walk>` -> looks at every cut
   sheet in `F:\dev\maple-corpus\work\cuts\<walk>\` by eye (gate f) -> `add --keep` for real (the first walks: the
   original stays in `incoming\` until the filed stays were looked at; later plain `add`); reads the numbers out of the
   logs (frames a second in the file, dropped frames, GB a minute; the two hunts' `speed:` lines and the video
   line's "handing a frame over cost the loop ..."). **Stop rules:** drops, or a tick cost over 1 ms -> stop with
   the numbers (fallbacks to weigh then: preset p1, every 2nd frame, the CPU encoder); a cut or a map name wrong
   -> stop with the frames.

### What was built (PLAN-data.md section 5; each file's docstring is the detail)
- **`maplebrain/runtime/video.py` `VideoWriter`**: one ffmpeg (the plan's command: lossless HEVC on the GPU
  encoder, a keyframe every 120 frames, 5-minute chunk files `RUN\frames_0000.mkv` ...) fed by a writer thread.
  `put` only queues the frame (its own buffer: the capture hands out a fresh array per frame) - a full queue
  (120 frames = 2 s) drops the frame. `RUN\frames.jsonl`: one line per frame handed over (number, time, the
  mouse's place and the buttons held, `"drop"`); `RUN\video.json`: the stream + the totals; `RUN\ffmpeg.log`.
- **`python -m maplebrain record [OUT]`** (`runtime/record.py`; default `F:\dev\maple-corpus\incoming`): F7 / F8 as
  serve. No perception, no key sent, ever. Frames -> the video, the player's keys -> `keys.jsonl` (same clock).
  Paused while the game is not focused / the window moved (never another window's picture in the video). Refuses
  to start on a window that is not native 1366x768 or a drive with under 30 GB free; stops under 5 GB. The Lie
  Detector look once a second on its own thread (`LieWatch`: siren + the frame saved; the recording goes on),
  between recordings too. The log's last lines are the gate's numbers.
- **`--video` on `run` / `serve`** (`runtime/recorder.py`): every tick's frame into the hunt's video; ticks.jsonl
  keeps `"frame": "000123.png"` = the tick, so every old reader works. No JPEG files beside a video; with
  `--frames-png` the PNG files of every Nth tick are written too (same names, same pixels). `--frames-png` stays
  until Session 3 is done. (The hunt's `speed:` line now has one decimal.)
- **`tools/perc/frames.py`**: `read(run, name)` = the PNG file if it exists, else the video frame (`Video`: reads
  on when the frame is within 100 ahead, jumps otherwise). `clip(arg)` = what the ported tools take: a run folder
  or a corpus stay - its id `SESSION#K` or its folder (outputs then go to `F:\dev\maple-corpus\work\SESSION#K\`,
  by-eye labels to `labels\SESSION#K\`); a stay on a hold-out map only with `--holdout`, each use logged.
  `Clip.sight()` = what perception saw per frame: the recording's own ticks.jsonl, or (a `record` walk has none)
  a replay of the stay. `map_of(folder)` reads a stay's map from its stay.json.
- **Ported** (frames from PNG or video, RUN or `SESSION#K`, `--holdout`): `tools/perc/replay/run.py`,
  `label_eval.py`, `labels/{pick,patches,label}.py`, `synth/{synth,make}.py`. Every other tool: PNG files on
  demand from `python tools\data\unpack.py RUN [numbers | names | A-B] [--every N] [--out DIR]`.
- **`tools/data/corpus.py add RUN`**: check -> cut into maps -> the keys and the labels per stay -> every stay
  filed in its map's folder (the layout above), the footage read-only. `--dry` stops before filing (cut sheets in
  `work\cuts\SESSION\`; filed: `sessions\SESSION\cuts\`). `add --dev MAP` moves a map to dev, its folder from
  `holdout\` to `maps\` (refused once it was used as hold-out). `corpus.py list [--stays]` = the report of
  section 4. `corpus.py verify [--frames]`. A recording with a log that names its map (a hunt, an observe run,
  an old PNG recording) is one stay on that map; a PNG recording's frames are read from its PNG files and the
  folder is left as it is.
- `tools/data/gate_video.py`: gates (a) and (d) without the game (re-runnable).

### Decisions made while building (not in the plan's text - the user's word changes them)
1. **The cut, beyond "can't tell keeps the map"** (found in the data): 35 of the client's 336 maps have no
   minimap at all (weapon stores, salons, job halls, the Subway Ticketing Booth), so "town -> shop -> town" would
   have been filed as the town. Rule now: frames nobody can name for more than **2 s** (`KEEP_S`, a guess until
   the walk shows how long a loading screen takes) are their own segment - "unknown", or named by the portals
   only when the maps before and after do not connect directly and exactly one no-minimap map connects them
   (Kerning City -> Subway Ticketing Booth -> Line 1 <Area 1>). Shorter = a loading screen / a covered minimap.
2. **A frame the recogniser can't measure is confirmed with the window measured beside it** (`Namer`): on 77
   frames of 3 old recordings the recogniser found no minimap window for 1-2 s while the minimap was in plain
   sight (something drawn over its frame). Such a frame is the same map when that map is still the clear winner
   inside the window measured on the nearest named frame (77 of 77; on the 737 frames of the dragged-window Dark
   Cave recording: 0, where other maps reach 0.6-0.76 with the stale window - it only ever confirms, never names).
3. A look that names a NEW map counts only when the next 2 frames AND the look a second later name it too (no map
   is visited for under a second; a minimap drawn wrong for a moment while a map loads names nothing).
4. **Old recordings**: one segment = the whole recording, the map from its log; the minimap is still looked at
   and must not name another map (it never did).
5. Chunk files sit flat in the run folder; frame numbers of a `record` recording start at 0 (a hunt's = the tick,
   from 1); the marker key is **F12** (`Keys.note`, `--note-key`) - pick another if the game uses it.
6. A bot hunt's "attack presses" for the corpus = the swings in its ticks (`timings.v2.swing`; the hunts of
   2026-11-17: 75 and 45 = their logs).

### Gates run by Claude (2026-11-17)
- **(a) video = PNG, bit for bit: PASSED.** Unit test (150 fixture frames in 3 chunk files: in order, by name,
  jumps over the borders). The real chunk size: 18,240 frames through the recorder's writer -> chunk 0 holds
  exactly 18,000; frames 17,700..18,239 across the border 0 differ; 200 random jumps 0 wrong (0.29 s each); every
  frame decoded. Hard cuts (a map change) do not move the keyframes (600 frames with 11 cuts: 5 chunks of exactly
  120). And every old recording in full: the 11 old recordings copied into the corpus, 16,410 frames, every one identical to its PNG (3.5 GB of video for 14.9 GB of PNG files: 4.2x smaller).
- **(d) killed mid-recording: PASSED, after one fix.** The recorder's python killed (taskkill /F) in the second
  chunk: ffmpeg finished the file by itself 0.6 s later; 18,488 of 18,609 listed frames in the files, all
  identical, jumps exact - the 121 lost are the queue (full in this flat-out test; a live recording has 0-2
  queued). ffmpeg itself killed: 18,405 of 18,586, all identical after the repair (`add` rewrites the cut chunk
  as a finished file, a stream copy) - **found:** the killed encoder leaves ONE frame at the file's end that is
  the picture of 4 frames later (it writes a frame others lean on ahead of the ones shown before it); `add` now
  counts only the frames before a hole in the times. (video_safety.py's "373 of 400, all exact" had not hit it.)
- **(e) pytest green: 339 tests; bot speed 14.0 ms a tick (p90 15.3; the baseline is 18.4) - and `dev` alternated with this branch, three pairs: 13.9 / 14.2 / 14.0 vs 14.0 / 13.9 / 14.0 ms = unchanged.** The perception gate (`gate.py --quick`): SAME tracks on ant4 / line1 /
  transfer (the ported reader changes nothing).
- **The port, end to end:** the same recording replayed from its PNG files and from its corpus video: 541 of 541
  rows identical. As a `record`-style recording (no ticks, no log, named by the minimap alone -> Line 1
  <Area 1>, told from <Area 2> on all 57 looks): the same tracks on 541 of 541 frames; pick / patches / unpack run
  on the segment (picks equal to the PNG run's; an unpacked PNG = the original).

- **2026-11-18, the per-map filing:** the 11 old recordings re-filed from their video copies - 16,410 frames into
  11 stays in 7 map folders, every frame read back identical; then every filed frame against the PNG file it once
  was (runs/): 0 of 16,410 differ; `verify --frames`: all as filed; the tracker replayed on a filed stay (Line 1
  <Area 1>) = the gate's last cached replay of its PNG run on 541 of 541 rows; an unpacked PNG = the original.
  Filing costs ~8 ms a frame (write + read back: 3,858 frames in 31 s) on top of the map looks: at 60 fps roughly
  40 minutes per recorded hour, unattended - the first walk gives the real figure
- **(e) again:** pytest 357 passed, bot speed 14.4 ms a tick (p90 15.7-16.6 over the day's runs; baseline 18.4).

### The corpus today (`python tools\data\corpus.py list --stays`)
```
F:\dev\maple-corpus: 11 session(s), 11 stay(s), 20.7 minutes, 3.5 GB

      map  name                                         group   stays farming  bot travel minutes attacks marks
 10005063  Dungeon / Ant Tunnel IV                      dev         5       3    2      0    14.0     357     0
 10005065  Dungeon / Dangerous Steam                    dev         1       1    0      0     1.6      21     0
 10005064  Dungeon / Dark Cave                          dev         1       1    0      0     1.3       9     0
 10004041  Hidden Street / Land of Wild Boar            dev         1       1    0      0     1.2      42     0
 10004040  Victoria Road / Perion Street Corner         dev         1       1    0      0     1.1      14     0
 10003061  Kerning City Subway / Line 1 <Area 1>        dev         1       1    0      0     0.9      22     0
 10003062  Kerning City Subway / Transfer Area          dev         1       1    0      0     0.7      17     0

stays (the id tools take; its folder):
  20261116_012059_1#0        5.70 min dev     farming     177 attacks  maps/Ant Tunnel IV (10005063)/2026-11-16_0120_farming_5m42s_s00
  20261116_084719_1#0        1.28 min dev     farming       9 attacks  maps/Dark Cave (10005064)/2026-11-16_0847_farming_1m16s_s00
  20261116_084844_2#0        1.56 min dev     farming      21 attacks  maps/Dangerous Steam (10005065)/2026-11-16_0848_farming_1m33s_s00
  20261116_085108_3#0        0.93 min dev     farming      22 attacks  maps/Line 1 Area 1 (10003061)/2026-11-16_0851_farming_0m55s_s00
  20261116_085215_4#0        0.67 min dev     farming      17 attacks  maps/Transfer Area (10003062)/2026-11-16_0852_farming_0m40s_s00
  20261116_085414_5#0        1.06 min dev     farming      14 attacks  maps/Perion Street Corner (10004040)/2026-11-16_0854_farming_1m03s_s00
  20261116_085620_6#0        1.24 min dev     farming      42 attacks  maps/Land of Wild Boar (10004041)/2026-11-16_0856_farming_1m14s_s00
  20261116_154819_1#0        1.70 min dev     farming      44 attacks  maps/Ant Tunnel IV (10005063)/2026-11-16_1548_farming_1m41s_s00
  20261117_092718_1#0        1.78 min dev     farming      16 attacks  maps/Ant Tunnel IV (10005063)/2026-11-17_0927_farming_1m46s_s00
  20261117_094333_1#0        2.57 min dev     bot          45 attacks  maps/Ant Tunnel IV (10005063)/2026-11-17_0943_bot_2m33s_s00
  20261117_111248_1#0        2.23 min dev     bot          75 attacks  maps/Ant Tunnel IV (10005063)/2026-11-17_1112_bot_2m13s_s00

coverage (7 maps: 7 fought on, 0 only crossed; 0 hold-out):
  mob types: 11 of 51 on clean maps (the ones perception hunts on), 12 of 72 in all
  background sets: 3 of 13 on clean maps (the ones perception hunts on), 4 of 20 in all
  not seen yet on a clean map -> the clean maps it lives on:
    ... (50 lines: every mob type / background set not seen yet, with the clean maps it lives on)
```

### Not done / open
- Gate (b)'s tick cost: the user's two hunts (above; the game is smooth, their word). Gates (c), (f) passed on
  the first walk (2026-11-19, top of this section): 13 real map changes, all cut and named right.
- `KEEP_S` (2 s) stays: real loading screens are 0.22-0.60 s. The portal rule (decision 2) has not met a real
  shop yet: the first walk with a town in it is its test (look at that cut sheet).
- `add` costs ~46 minutes per recorded hour at 60 fps (measured on the first walk: the cut 0.45 s + the filing
  0.32 s per recorded second), unattended. Making it faster: the user, 2026-11-18: not needed for now.
- **A walk split in the wrong place** (the tool names a map change a few seconds off, or takes two maps for
  one): found AFTER filing, the frames sit in the wrong capture's folder and there is no command that moves
  them - a fix by hand (every frame is there, numbered by its session). It is about a mistake of the tool, not
  about the layout. Guard: `--dry` + the cut sheets first, the first walks filed with `--keep`. A `refile`
  command only if such a mistake ever happens.
- The one gate list: the FUTURE TASK section below (the PNG folders under `runs/` stay until then).
- `E:\maple-corpus` still holds the first layout's copy of the 11 recordings (3.5 GB): the user's to remove.
- Session 2 writes the coverage of its replays (deaths per mob type, platforms stood on, the camera's share) back
  to the manifest; `list` prints only what Session 1 knows (minutes, attack presses, mob types / background sets
  by map).
- The Dark Cave recording (20261116_084719_1) is clean only for its first 16.3 s (the window was dragged): its
  segment is the whole recording; `gate.CLIPS` knows.
- `tools/perc/track/` (untracked) = a step-4 session's experiments: left as they are.

## FUTURE TASK (agreed with the user 2026-11-18): the gates read the bank - ONE gate list
**Not now: designed once the corpus has substance** (the user: "waiting to have some substance to corpus before
we design it"). A plan session of its own (PLAN-*.md, the user's OK), not a side job of another session.
- **What:** one list of bank captures (stay id `SESSION#K` + a time range) with the accepted result of each
  check on each, read by every gate that replays frames - instead of today's four lists in the code that name PNG
  folders under `runs/`: `tools/perc/replay/gate.py` CLIPS (6 clips, `--quick` = 3), `tools/loot/labels/pick.py`
  RUNS (drops on 9 recordings + the by-eye labels keyed recording + frame), `tools/loot/bench_drops.py` CLIPS,
  `tools/loot/run_all.py` RUNS.
- **Why wait:** today's clips keep every 3rd frame (~20 a second) of 7 maps; the walk brings every frame (60 a
  second, what the tracker sees live) of many maps. The list is chosen from that footage, not from the old.
- **For the designer:** a capture is filed once, under its map; a USE is a list that points at captures by id
  (the user's picture: a folder per map with many captures, each with its own labels and possibly several uses) -
  never a copy and never a folder of its own. The everyday list is drawn from `dev` maps; `holdout\` stays for
  milestones or it stops being an honest number. The gate's replay cache (`RUN/replay/fp_*.jsonl`) moves to
  `work\SESSION#K\`. Loot's labels move to `labels\SESSION#K\`. Footage gates what reads the screen; what
  depends on the bot's own actions stays a live run.
- **What it frees:** only when no gate reads them can the PNG folders under `runs/` go (15.7 GB on C:; all 11
  are in the bank, 0 of 16,410 frames differ).

## Earlier START HERE: the recording corpus decided (2026-11-17, session "data")
The reworks were tuned on too little - 7 maps, 11 of the 51 mob types the hunted maps have, ~300 labelled frames.
**PLAN-data.md** (OK'd) builds a recording corpus on `E:\maple-corpus` and tests every rework on it; step 4 waits
for it. Then the user walks the maps they choose (no list; 2-3 minute stops, each mob type killed a few times, many
platforms; the minimap open in its usual place), `corpus.py add` after each sitting; then Sessions 2-3 (perception
unchanged over the corpus: per-map numbers, the failure kinds, labels, the hold-out maps once), a review session
for the fixes, and only then step 4 on the corpus. Evidence for the plan: `tools/data/` (codec_bench,
video_safety, paced_enc, map_cover, map_along).
**Deleted 2026-11-17 (the user's call):** every JPEG frame under `runs/` (73,871 files, 25.8 GB; lossy, most from
before the native window; nothing read them). Each run's log / ticks / saved pictures stay. The native PNG
recordings (15.7 GB) are untouched - the loot worktree reads them; they go only after loot part 1 is merged (they
sit in the corpus as video since Session 1).

## AFTER THE CORPUS: the tracker redesign (step 4) as a Fable-max plan session (PLAN-perception.md step 4)
**Loot part 2 is part of this rework (the user, 2026-11-18):** the tracker redone from scratch also tracks drops
(FrameFacts v5 `drops`, loot part 1: REST births a drop, weak only confirms, gone = the scene shows at its place;
PLAN-loot.md). Recordings it needs, still owed by the user (PLAN-loot.md section 13) - record them in the corpus
walk: (1) drops expiring by themselves, pet OFF, ~5 min; (2) our own pickups, near and on top, pet OFF, ~2 min;
(3) windows opened / closed over drops on screen, ~1 min.
**Live check of the deletion PASSED (the user, 2026-11-17, `runs/v2/20261117_111248_1`, `serve runs\v2
--frames-png`, Ant Tunnel IV, platform mode 262 / 454 / 463, 2.2 min; the user OK'd the merge):** scene camera on
8010 / 8010 ticks (the first too: 0 pauses), tick p50 16 / p90 18 / p99 32 ms, 59.8 fps; 42 last-hit kills =
18.8 / min, 1.8 swings / kill, EXP 1,819 = 48.9 k/hour, TRAVEL 21 % of ticks (3.4's hunt 52 %) - not a clean A/B
(competition differs). No error, stopped by F8, keys released.

### The deletion (DONE 2026-11-17)
**DONE 2026-11-17: the old perception is deleted** (branch `perception-only` off `perception` 58d266e; `perception`
= last good; the user merges). The user's words: "completely delete the old perception from code, no fallbacks, we
continue with new perception exclusively". The only mob perception now: the scene camera + D + the fit +
Fitter.look feeding world.py. ~8,000 lines out.
- **Gone:** perception/{sprites, gpu_sprites, mobs, motion, camshift, drops}.py, brain/{brain, actions}.py (brain
  v1), keys.LegacyExecutor; in the Perceiver the whole-screen search, find_near, phase correlation, PlatformShift,
  the minimap-pull camera, the v1 target tracker + library + motion look, the 3.3 shadow path, the scene camera's
  1-look-a-second back-off; in world.py the probes, the edge-ghost score rule, the `near` path and the camera's
  shift / pull / leash / vrBounds clamp (`Camera` = the scene camera's C); config Zones, Timing, the old
  Perception fields (sprite_score = `--mob-score`, tracker, gpu, fit, fit_tracks, platform_shift, library, loot ...),
  Safety's v1 fields, Nav.seek_spawns, Config.brain; CLI `--brain`, `--gpu` (watch keeps its own), `--tracker`,
  `--mob-score` (had no effect since 3.4: fit sightings are 1.0), `--loot`, `--loot-sight`, `--pickup`; FrameFacts
  v4 (- scene_shift, plat_shift, hits; v1-v3 still read). Tests of deleted code deleted (test_brain, test_sprites,
  test_gpu_sprites, test_camshift, test_drops, test_jump, test_spawns, test_fit_shadow + v1 parts of others; the 3
  nav-only tests moved to test_navmap.py); tools importing deleted modules deleted (perc/truth, track_run,
  gpu_eval, synth/before, nav/selfstate_eval, combat/probe/lost, loot/replay_drops, redesign/exp_bg, exp_score,
  prof_tick); native_check.py's run mode stubbed (its `measure` kept + tested). All in git at 58d266e.
- **Moved / kept:** `Hit` / `Pose` -> perception/sighting.py (same fields); `MapKit` (perceiver.py) replaces
  `GpuBand` as what a map gives perception (navmap, mob.json dicts, scene, fitter, cover, the GPU device); the
  Perceiver uploads the frame itself; `cudnn.benchmark` still set at map load (the old detector set it).
- **KEPT ON PURPOSE (found while listing): cover.py + its masks + the tracker's `hidden` state.** They are live on
  the fit path (Track.vis -> `hidden` holds a track up to 2 s instead of the 0.5 s timeout). HEAD replayed with
  cover off: ant4 / ant4b / line1 / darkcave identical, steam 131 -> 135 real tracks (found 99.1 / 98.4 %),
  transfer 59 -> 61 (100 / 98.5 %), sighted 100 % the same - only coasting behind scenery differs. The gate said
  "the deletion must not change tracking", so they stay until step 4 (its 3-valued evidence replaces the
  timeouts) - or the user's word now.
- **What the bot does now:**
  - map without a clean scene model (Perion's clouds: moving / animated backs; no `assets scene`) or a game
    picture that isn't the native 1366x768 -> `NOT STARTED: <why>` (run / serve F7 / goto; runner.refuse).
    Observe (`serve --observe`) still records there: frames, HUD, our tag, the minimap - no camera, no mobs (said
    in its log).
  - scene camera not found on a tick (lost mid-hunt, or not found yet at the start) -> every key released, no brain
    step, until it is found: `PAUSED: scene camera lost -> keys released, no presses until it is found` / `scene
    camera found again after X s (N ticks) -> resumed` (brain.reset, no settle sleep); ticks.jsonl
    timings.paused = "scene camera"; the log's end says how many pauses. The Perceiver gives no camera and no
    mobs on such a tick; the tracks wait unchanged. **TODO: handle a lost camera properly as cases come up live**
    (a 1-tick miss releases every key today - watch for it; ideas: keep walking N ticks on the last camera,
    re-seed from the minimap). goto pauses the same way.
- **Gate (2026-11-17):** full tools/perc/replay/gate.py, base HEAD 58d266e = fp 746dfeb114 (cached), work = fp
  a4713c8eae: **SAME tracks on all 6 native clips** - real / weak / found 100.0 / 100.0 % both ways / sighted /
  surface / tag identical everywhere, camera exact on every frame. Static import check: 195 .py files, 312
  maplebrain imports, 0 broken; grep: nothing imports a deleted module.
- **Bench:** 14.3-14.5 ms p50 (p90 15.7-18.7), pinned, game up, nothing of mine running - above the
  13.6 of 3.4's day, but an alternating A/B in the same state (a worktree of 58d266e, assets/scene linked)
  read HEAD 14.6 / 14.7 / 15.3 vs this branch 14.3 / 14.5 / 15.0: the deletion is ~0.2-0.3 ms FASTER; the
  machine read ~1 ms slow today (the user's idle serve process was up). Not re-baselined (test_perf passes
  on 18.4). pytest: see the commit.
- `tools/perc/replay/run.py --old REF` builds only refs from this commit on (bench.build's shape changed); older
  refs = the gate's cached fp_* replays (HEAD 58d266e = fp 746dfeb114, on all 6 clips) or a worktree. gate.py: the
  FHD clip dropped (no fallback path left to test).
- **Remind the user:** `watch` is not running (restart it); a `serve runs\v2 --brain v2 ... --frames-png` started
  from 58d266e was still running idle: it imports modules lazily at F7, so restart it (the new command has none of
  those flags) before hunting on this branch.
- NEXT: the user's live check - ONE short hunt (~2-3 min, Ant Tunnel IV, the usual spot, `watch` running):
  `.venv\Scripts\python -m maplebrain serve runs\v2 --frames-png` (restart serve first), F7 / F8.
  Look for: `scene camera + fit: ...` at load, the hunt runs as 3.4's (runs/v2/20261117_094333_1), the log's
  `scene camera: paused N time(s)` (expected 1 = the start's "not found yet"; any mid-hunt pause -> its ticks /
  frames), the speed line (3.4: 16 ms p50). Optional: F7 on a Perion map -> `NOT STARTED: ... no clean scene`.
  Then step 4 (the tracker redesign) as a Fable-max plan session (PLAN-perception.md step 4).

## Loot rework part 1: PERCEIVE drops - PLAN-loot.md OK'd by the user 2026-11-17 (branch `loot`)
**START HERE for loot work: part 1 (perceive drops) DONE - Sessions 1-3, every gate met, the user's live minute
passed 2026-11-18; drops are in FrameFacts v5, nothing reads them yet; next = part 2 (use them).** Branch `loot`, checked out in maple-work (the maple-loot
worktree was removed 2026-11-18, the user's call; `data` waits on its own branch).
### Session 3 result (2026-11-17/18): the product in shadow, S7-S9 - EVERY GATE MET
- **S7** `maplebrain/perception/drops.py` DropFinder: items.npz (1,920 pictures: not weak, not cash) -> vote.Voter
  (tints off, new `fades=False`: no fade / pair tables); the pass = ONE CUDA graph on its own stream: `launch` copies
  frame / expected / known / world mask / the front planes (Scene.layers >= 128, stacked per map, cropped at C) on the
  side stream and replays; `fetch` waits, downloads one tensor, picks on the CPU (the reference's pick: greedy by
  SEEN, under / front / mob / ring with fit mobs + character boxes, lootlib's foothold rule, kinds as amended). ABSENT
  is counted without front and per layer slot (8) in the graph, front bits per pixel. Build 0.5 s + capture.
- **A design point proved wrong on the data (S7's "every catalogue picture found alone"), fixed - the user may veto:**
  the plan's graph table (keys in <= 8 places only) left 4 pictures unfindable even alone (Tobi / Mokbi Throwing
  Stars 3 votable features of the reference's 54 / 44, Black Gomushin 4 / 64, Black Cloth Vest 15 / 68; p1 over all
  pictures 26). MAXP 16: 1 still missed, +0.57 ms GPU. Cutting those keys' rows to 8 places (neediest pictures
  first): a hat read as its near-twin (wrong identity) -> reverted. **Kept: a second pool in the same graph** - the
  features whose key is in > 8 places (7,481 keys, <= 64 places = the reference's table) get NF2 = 4,096 slots x 64
  places (cells sorted a frame 393 k -> 655 k). -> 1,920 / 1,920 found alone, REST, class + box exact. No rule changed.
- tests/test_drops.py (3): fixture (40 frames) = the reference's facts on every frame (votes aside), REST 50 / 50,
  0 false, 0 wrong, feet exact 73 / 73, drop-free frames empty; the catalogue alone 1,920 / 1,920.
- **S8** one DropFinder per process (`Rig.drops`, built + `warm()` in runner._load_map at the first clean map; every
  kit's `MapKit.drops`); `set_map` per Perceiver (footholds + front planes, cached per map); launched right after
  `expected()`, fetched after world.update (needs fit.taken + the tags); part `drops` = launch + fetch + pick (the
  launch kept out of the next part); `_world_ui` now shared by the fit and the drops; FrameFacts **v5** `drops` +
  `drops_ms` {launch, fetch, pick, feat, feat2, cands}; config `perception.drops` (default on); replay rows carry both.
  Nothing reads them.
- **S9 gates:**
      gate.py, 6 clips (drops on)                 SAME tracks (100.0 / 100.0 found everywhere, camera exact)  MET
      synth drops_s1 (385 frames), product        REST 2,053 / 2,057 = 99.81 %, 0 false, 0 wrong of 2,508,     MET
                                                  feet exact 2,508 / 2,508 - drop_eval's output = the reference's
                                                  line by line; fixture 50 / 50, 0 false, 0 wrong, 73 / 73
      labels, rows made by the Perceiver itself   REST 629 / 631 = 99.68 %, 0 false REST, 0 wrong of 789,      MET
      (tools/loot/drops_replay.py)                0 of 36 flights / hops REST = Session 2's; same 2 misses
      the 9 recordings (14,962 frames; the        facts identical on 14,962 / 14,962 (votes aside), REST sets  MET
      reference run on each tick's own inputs)    equal on all (70,610 REST sightings each); differences: none
      cost: bench A/B off / on, +<= 1.0 ms p90    perceive p90 on - off: busy +0.46, steam +0.59, line1 +0.41, MET
      (tools/loot/bench_drops.py, 2026-11-18:     ant4 -1.23 (noise); p50: +1.02 / +0.36 / +0.76 / +0.57.
      game up, P-cores, 3 rounds alternating,     busy (12 drops a frame) off 12.95 / 14.88 -> on 13.97 / 15.34
      150 frames a clip, nothing else of ours)    part drops p50 / p90: busy 0.90 / 1.00 (launch 0.29 / 0.39,
                                                  fetch 0.12 / 0.13, pick 0.44 / 0.50), steam 0.50 / 0.90,
                                                  line1 0.60 / 0.70, ant4 0.60 / 1.00. self_wide is 0.4-0.8 ms
                                                  lower with drops on (the GPU pass overlaps its wait) - so on -
                                                  off is below the part's own ms.
  Main-thread parts before the gate (unpinned, game down, 1 round, busy stretch 094333_1 t 100-140, 12 drops a frame):
  launch 0.28 / 0.35, fetch 0.12 / 0.13, pick 0.43 / 0.49 ms p50 / p90 (part `drops` 0.90 / 1.00). The first pick
  was 0.86 / 1.05 (per-drop numpy on two padded planes): now an accepted drop's taken / drawn pixels are laid out only
  for a later candidate whose box + ring meets its box, the ring bits come as "ring and not known / not explained",
  the mob window is read only where a fit mob's box touches it (Perceiver passes the hits' boxes) - same numbers.
  Fixed sizes on the 14,962 frames: features p50 13,307 / p99 27,377 / max 33,844 (NF 49,152: 0 over); second pool
  p50 1,255 / p99 2,670 / max 4,164 (NF2 4,096: 1 frame over, 092718_1 006306 - its facts still = the reference's);
  cells >= 16 votes p50 6 / p99 21 / max 35 (NC 64).
- Open points: the ring bar vs a skill effect (111248_1 005613) stays (the user: transient - REST on 143 of the
  item's 172 rows, weak only while the effect is behind it). **Two rule fixes approved by the user 2026-11-18**
  (product + reference alike, tests/test_drops.py still product = reference):
  (1) foothold = the one NEAREST the drop's bottom among those at / below bottom - 14 (was the topmost: on stairs the
  step 13 px above won); (2) a second look after the greedy pick: under / front / ring of each accepted drop again with
  EVERY other accepted drop (the pick knew only the earlier ones: 012059_1 002895's Charm under a later, smaller
  edge-on coin read weak) - kinds only go weak -> REST, the accepted set never changes. Why (1) although looting the
  top item reveals the rest: the user wants to know a big pile is there (later human-like loot behaviour).
  After the fixes:   synth REST 2,057 / 2,057 = 100 % (was 2,053: clear +1 = stairs, pile +3), 0 false, 0 wrong,
                     product eval = reference eval line by line (eval_fix2.log / eval_product_fix2.log)
                     labels REST 630 / 631 = 99.84 % (the coin's Charm fixed; left: the skill effect), 0 false REST,
                     0 wrong of 789, 0 / 36 flights / hops (runs/loot_labels/eval_fix2.log)
                     9 recordings: facts identical on 14,962 / 14,962, REST sets equal (70,826 each, was 70,610)
                     gate.py SAME on 6 clips (gate_fix2.log); pytest green, bot speed 15.1 ms (p90 17.2; drops 0.7)
                     cost (bench_fix2.log, game up, pinned, 3 rounds): p90 on - off busy +0.60, steam -0.06, line1
                     +0.41, ant4 -0.90 (gate +1.0: MET); busy pick 0.58 / 0.65 (was 0.44 / 0.50: the second look on
                     piles), part drops 1.00 / 1.30.
- Outputs: runs/loot_labels/replay_product/ (per frame product + reference), finder_product.jsonl, eval_product.log,
  gate_s3.log; runs/synth/drops_s1/eval_product.log.
- pytest green (+ tests/test_drops.py 3, test_facts v5); bot speed 15.4 ms (p90 17.4; part `drops` 0.7; Session 2:
  13.0 - unpinned, machine state; baseline 18.4, not re-baselined).
- **Live minute (the user, 2026-11-18, `serve --observe --frames-png`, Ant Tunnel IV, runs/manual/20261118_140357_1):
  PASSED.** 2,871 ticks at 54.9 fps, drops on every tick, no errors; part drops 0.6 / 0.8 ms p50 / p90 (launch 0.29
  / 0.41, fetch 0.12 / 0.13, pick 0.15 / 0.27), perceive 14.0 / 16.0, tick 16 / 18 ms; sizes far under the fixed
  ones (features max 26,017 / 49,152, second pool 2,220 / 4,096, cells 8 / 64). The 957 saved frames replayed:
  product = reference on 957 / 957 (1,138 REST sightings each), and the live facts = the replay's on 957 / 957.
  By eye (runs/loot_labels/live1_sheet.png): REST = coins, potions, arrows, 4000019 resting on the ground; weak =
  coins in flight, worn gear (a hat, a top), items behind skill effects / windows / the minimap / the screen edge.
  The frames were deleted after the check (the user's call; log + ticks kept).
- **NEXT:** part 2 (use the drops).
### Session 2 result (2026-11-17): by-eye labels, S5-S6 - GATE MET
- **S5** tools/loot/labels/pick.py (pick / sheets / legend / build / zoom / check; README = its docstring): 201 frames
  over all 9 native recordings (84 even + 26 kill + 22 pickup + 23 pile + 19 covered + 16 drop-free + 8 player + 3
  open inventory; find_v4 only to FIND hard moments). Sheets = the scene's residue blobs (frame vs expected, minus the
  mob fit's explained pixels; never the finder's boxes), 3,231 lettered, 93 pages (runs/loot_labels/pages). My
  judgments: tools/loot/labels/judgments.txt; built -> RUN/loot/labels.json + tools/loot/labels/<run>.json: **757
  drops** (613 clear, 18 pile >= 50 %, 12 pile < 50 %, 19 front, 6 effect, 5 ui, 5 covered, 3 edge, 1 cover, 1
  mob over it, 28 flight, 8 pickup, 38 unsure) + **746 not-drop regions** (509 worn = characters, 96 mob parts, 53
  windows incl. the open inventory / quickslots / chat window / a pet tooltip, 88 other); 46 drop-free frames (every
  map). No section-13 recording exists yet (none in runs/play after 092718_1).
  Position = my named item snapped to its exact place in my blob (share of its opaque pixels = `vis`); motion = the
  same map place in >= 2 of the frames +-0.3 / 0.6 s (a single frame cannot show it).
- **S6** synth_find.py `labels` (the prototype with the live inputs on the labelled frames: find_v4's registered
  camera, expected scene, world mask, the mob fit, our + players' tag boxes, front planes, footholds) ->
  runs/loot_labels/finder_labels.jsonl; drop_eval.py `labels` (feet within 3 / 8 px, own class first; identity by
  items.json `same`); drop_sheet.py `labels`. **Gate (section 7.3 as amended):**
      gated visible resting (clear + pile >= 50 %)   REST 629 / 631 = 99.68 %    MET (>= 99 %)
      FALSE REST                                     0                           MET (509 worn, 96 mob-part, 53
                                                                                 window, 88 other regions; 46
                                                                                 drop-free frames)
      identity                                       0 wrong of 789 found        MET
      flights / pickup hops read REST                0 of 36                     MET
  Look-alike sightings the finder made, all weak: 44 window icons, 17 worn, 3 on drop-free frames, 18 elsewhere.
  Not gated: pile < 50 % 12/12 REST, front 17/19, effect 4/6, ui 1/5, covered 2/5, edge 1/3, unsure 7/38 REST (the
  7 are at the resting height: landing / pickup instants), flight 0/28, pickup 0/8.
- **The 2 gated misses** (runs/loot_labels/sheet_miss_final.png): a Charm in front of a player's white skill effect
  (111248_1 005613: ring 4 / 507 < 0.1 -> weak: the user's ring bar), a Charm under an edge-on gold coin (012059_1
  002895: SEEN 282 / 393, u 0.26 -> weak: "under an accepted drop" depends on the pick order - Session 1's open point).
- **Label errors found and fixed on the way (honest count):** the first eval read 66 FALSE REST; every one looked at
  (runs/loot_labels/sheet_false_first_eval.png): **all 66 are real resting drops my blind labels missed** (edge-on
  coins 5 px wide, items at characters' feet / beside the quickslots that I marked as worn / window regions, pile
  members) -> tools/loot/labels/adjudicated.json, graded as `added` (not false, never in recall; 65 / 66 REST). Also
  fixed by the snap / motion checks: edge-on coin colours (bronze <-> gold) in 5 frames, rest / flight calls after
  tracing (52E, 69J, 94F, 190J, 190K, 169L move; 169N rests), 3 items that were not there (101B, 168F = a Zombie
  Mushroom's talisman, 169A). 38 "clear" by eye turned
  out to move between frames (31 of them 24-252 px above the foothold) -> `unsure`, not graded.
- Open for Session 3 (unchanged): pick order for "under an accepted drop" (1 gated miss), the ring bar vs skill
  effects (1 gated miss), foothold lookup on stairs.
- pytest green (tools only: nothing in maplebrain/ changed); bot speed 13.0 ms (p90 14.5; baseline 18.4).
### Session 1 result after the user's amendments (2026-11-17; PLAN-loot.md "AMENDED")
The user, on the stop report: the 3 confused hat / shades pairs are NX items ("no way they are floating on the
floor"), AIR isn't needed -> (1) cash-shop items not searched (info/cash: 2,750 equips, 2,675 cash-only pictures;
1,920 searched instead of 4,577; export + build carry `cash`), (2) kinds REST / weak only, (3) REST needs ring >= 0.1
(>= 60 known ring px; else pass). Synth regenerated: drops only from pictures that can drop (worn gear and window
icons still use cash items). **S4 on synth (runs/synth/drops_s1, 385 frames): gated REST 2,053 / 2,057 = 99.81 %,
FALSE 0 (410 window icons, 74 worn, 123 Stirges, 50 drop-free frames), identity 0 wrong of 2,508, feet exact on
2,508 / 2,508 -> GATE MET; fixture (40 frames) MET too.** Reported: effect 0 % REST (92 none, 15 weak: digits over
them), ui 13.6 %, edge 74 %, front 91.2 %, pile < 50 % 7 / 10, flights read REST 2 / 107 (another foothold just below
them: dy -6 / +1), weak pictures 0 / 6. Gated misses: 1 clear on a stair (dy 11: the foothold lookup takes a step
above), 3 pile items weak (the drop over them accepted after them). Finder build 0.7 s (1,920 pictures, 668 k table
entries). pytest green; bot speed 14.8 ms (p90 16.9).
Open for Session 2 / 3: the foothold lookup (topmost at / below bottom - 14 -> nearest to the bottom), the pick
order for "under an accepted drop" - both minor, the user's call when labels show them.
### Session 1 state BEFORE the amendments (kept for the numbers): S1-S3 DONE, S4 gate NOT MET
- **S1 DONE** tools/cwdata/export.ps1 item section: `Item\png\<id>_raw.png` (iconRaw only), mesos 09000000-3 x 4
  frames, `Item\items.json` (kind, name, raw [w, h, ox, oy], link); 257 UOL links resolved (256 via LinkValue, 1 =
  02023002 "icon" = its own sibling, via the parent). Skipped and listed: 1 nameless cash weapon 01702302 (iconRaw
  _inlinks to an info/icon the client lacks); 0900.img's 09000004-7 (a face coin, red glowing coins, a bronze copy:
  not the 4 meso sizes). Also fixed: the UI section failed on 32 AntiMacro pictures (folder 'emphasis ' with a
  trailing space; Windows drops it) - the export exits 0 again (~55 s). The plan session's draft output moved to
  `cw-data\export\ItemDraft` (export_items.ps1's default now; lootlib.Items reads it; the synth's window icons need
  its `icon`s).
- **S2 DONE** `assets build` -> assets/mcw/items/items.npz (2.0 MB) + items.json (+ manifest, changes.txt "items:"
  line, assets/README.md); `gamedata.load_items()` / `ItemPictures`, `item_classes`, `item_features`. **Gate: 5,028
  pictures = 4,771 + 257 linked; 4,601 distinct** = the plan's 4,597 (it counted only pictures with >= 30 opaque px:
  3 have none - 1392000, Free Spirit, Transparent Item) + 1 picture only a link has (Inkwell's Blessing). **24 weak**
  (< 16 usable features): Transparent Hat, Transparent Face Accessory, Fu Manchu, Blue / Purple Aviator Shades,
  Frameless Glasses, Transparent Eye Accessory, Nerdy Glasses, Round Shield Shades, Pink Aviator Sunglasses, Flat
  Mini Glasses, Black Suit Pants, Old School Uniform Skirt, Transparent Gloves, Blue / Green / Yellow / Pink Nymph
  Wing, 1392000, Kumbi Throwing Stars, Free Spirit, Arwen's Glass Shoe, Transparent Item, Piece of Ice.
  tests/test_items.py (5).
- **S3 DONE** tools/loot/synth_drops.py (README = its docstring): bases = native recordings at find_v4's camera
  with every moving thing erased (Ant Tunnel IV 154819_1, Dangerous Steam 084844_2, Line 1 085108_3, Transfer Area
  085215_4); cases cat (the whole catalogue, 24 a frame), pile, mob, player, effect, ui, edge, flight, window (real
  `icon`s on a panel with the real inventory's slot colours), worn, mobpart (Stirges), free. Full set
  runs/synth/drops_s1 (496 frames, 5,303 drops, all 4,601 pictures, 571 not-drops, 337 MB; ~95 s); fixture
  tests/fixtures/synth_drops (40 frames, crops + exp + masks, 6.2 MB; tests/test_synth_drops.py: complete, clear
  drops = the picture 1:1, drop_eval scores the truth 100 % / 0 false). tools/loot/drop_eval.py (two-pass matching:
  own class within 3 / 8 px first, then overlap = wrong identity), tools/loot/synth_find.py (the prototype per frame
  with the live inputs: expected, world mask, the mob fit's explained pixels, character boxes, front planes,
  footholds; the fixture run also stores the fit's pixels in masks_fit.npz), tools/loot/drop_sheet.py (pictures).
  Found + fixed in my tool on the way: real drops chained into our kept blob stayed in 15 bases (all confirmed in
  find_v4) -> each find_v4 sighting is erased explicitly.
- **S4 "before"** (dropvote.py now reads items.npz by default: 4,577 searchable pictures = 4,601 - 24 weak; kinds +
  facts of sections 5 / 8 in `facts` / `kind_of`; cand_votes 16), `synth_find.py runs\synth\drops_s1` +
  `drop_eval.py ... --list all --misses misses_before.json`:
      gated visible resting (clear / mob / player / pile >= 50 %, nothing over them)  REST 4,333 / 4,344 = 99.75 %  MET
      position: 5,083 / 5,083 found exactly at the box                                                     MET
      0 REST / AIR on 119 Stirges (mob parts), 83 worn, 50 drop-free frames                                MET
      FALSE: 36 window icons = 27 REST + 9 AIR                                                         NOT MET
      IDENTITY: 2 wrong of 5,085 found                                                                  NOT MET
  Reported (not gated): effect 0 % REST (87 none, 12 weak), ui 26.7 %, edge 81.3 %, front 92.5 %, flight AIR 94.9 %
  (6 read REST), pile < 50 % 2 / 6, weak pictures 0 / 24. Fixture: gated 52 / 52, 6 window REST, 0 wrong.
  Pictures: runs/synth/drops_s1/sheet_false_before.png, sheet_wrong_before.png, sheet_miss_before.png (gated misses).
- **Why it fails (design points proven wrong on synth - the user's call, nothing changed):**
  1. **Window icons at the resting height pass REST** (27): a window draws `icon`, which holds every iconRaw pixel
     (SEEN 1.00, u 0), and a slot row at a foothold's height has dy in -7..+5; their ring is 0 (the panel) but REST
     has no ring bar (section 5/6: "not needed on this data"; the real 1,867 window icons never sat at a foothold).
     A REST ring bar 0.05 / 0.1 / 0.2 / 0.3 (>= 60 known ring px) costs 0 of the 4,333 gated REST on synth (their
     ring p1 0.88) and removes 27 / 27; section 6 on the real footage: 0.1 costs 0.5 %, 0.3 1.5 % of resting
     sightings (drops in front of mobs / players).
     **Window icons over UNKNOWN scenery pass AIR** (9: Transfer's animated objects, Steam's animated backs): ring
     not measurable (< 60 known px) = pass. "AIR needs a measurable ring" would cost 1 of 112 found synth flights.
  2. **Identity: 3 pairs of pictures have identical OPAQUE pixels** and differ only in soft-alpha ones, which the
     vote and SEEN never use (Santa Hat / Rudolph Santa Hat, Prismatic / Crystal Blue Sun Cap, Blue / Purple Aviator
     Shades - the last pair weak): the finder can't tell them apart; S2's classes are byte-identical canvases.
     Classes by opaque pixels = 4,598 (the 2 wrong become right). Note Prismatic's canvas is 8 rows taller (soft
     glow below): the box / feet of the merged class would be the representative's.
  Minor, reported, not gated: 3 clear misses on stairs read AIR (dy 13 / 14 / 13: lootlib.Footholds.under takes
  the TOPMOST foothold at / below bottom - 14, here a step 13 px above; nearest-to-bottom would fix it); 2 thin
  shades (Orange / Black Shades, 39 / 62 usable features) not found; 4 pile items read weak because the drop over
  them was accepted AFTER them (greedy by SEEN: "under an accepted drop" depends on the order).
- pytest green (+ test_items, test_synth_drops); bot speed 14.0 ms (p90 15.4; baseline 18.4, not re-baselined:
  nothing live changed).
### Plan session summary (2026-11-17)
**PLAN-loot.md "Session 1" (S1-S4); the prompt is in its section 14.** The user's answers
(2026-11-17): the plan is OK; the capsule of its section 12 is another player's NX cosmetic, not loot; the three
recordings of section 13 will come soon (none blocks Session 1).
Plan session (Fable max; in parallel with the tracker plan session). **Nothing built in maplebrain/; nothing reads
drops.** Branch `loot` off `perception-only`, checked out in its own worktree `C:\Users\Yoav\dev\maple-loot`
(the tracker session was working in `maple-work`; `assets\scene` and `runs` there are junctions to maple-work's).
Read PLAN-loot.md; the experiments are tools/loot/ (E-L0 .. E-L13), the tables runs/loot_plan/*_v4.txt, the
per-frame results RUN/loot/find_v4.jsonl. In short (9 native PNG recordings, 14,962 frames, 5 maps):
- **A resting drop is pixel-exact** (`info/iconRaw`, 1:1, opaque): the mob fit's vote with item pictures as poses
  finds it. All 4,597 distinct pictures (Etc / Use / Setup / equips / meso frames) in one table: 0 wrong identity
  with every picture pasted on real frames (99.45 % found; the misses = 28 see-through pictures); ~0.2 ms more
  than a list of 11 items -> search every picture, no per-map list. Item pictures are NOT in the export yet
  (tools/loot/export_items.ps1 is the draft: cw-data\export\Item; 257 items are links the draft skips).
- A drop: x fixed, picture bottom 1..5 px below its foothold's y at the lowest point, bob 5-6 px with a 2.00 s
  period; flight in 0.99 s (apex ~100 px; items spin, mesos don't), mob death -> rests 1.25 s p50; pickup = a
  ~33 px hop toward the looter in ~0.4 s, then a short fade; drops are drawn OVER mobs and players, UNDER damage
  digits, front scenery, windows / tooltips / chat bars. Expiry not seen (longest 122 s).
- **Look-alikes** and the rule that drops them (0 of 3,893 sightings kept; 97.9 % of 51,016 resting-drop
  sightings kept): worn equipment (icon = part of the worn sprite, SEEN <= 0.64) -> unexplained cover <= 0.2;
  window icons (inventory, quickslots) -> the resting height (box bottom - foothold in -7..+5) / the ring around
  the picture; an item that is part of a mob (Stirge Wing on a Stirge) -> the mob fit's explained pixels.
  Scenery in FRONT of a drop is cover, not absence (a ladder post hid two drops for 123 frames: found by the
  independent residue check, now a term). Kinds: REST (what a tracker starts from) / AIR (flight, pickup: hints) /
  weak.
- **Cost beside the fit** (pinned, only `watch` running): the whole pass as one fixed-size CUDA graph on its own
  stream, launched before the fit and read after it: +0.6 .. +1.05 ms p90, same drops as the reference on 450 /
  450 frames (tools/loot/dropgraph.py). A plain second vote: +3.4 ms; numpy on a reader thread: +3.7 ms.
- FrameFacts v5 `drops` (proposed, in shadow): item class, box, feet, kind, the counts (seen / absent / under a
  drop / under front scenery / mob), ring, foothold. first-seen = the tracker's.
- **Open for the user:** three recordings (section 13: expiry with the pet off, own pickups, windows over
  drops).
- 3 Opus sessions in the plan (data + synthetic truth; by-eye labels; the product in shadow), prompts inside.

## Earlier START HERE: DELETE THE OLD PERCEPTION (the user, 2026-11-17, after 3.4's live hunt)
The user: "completely delete the old perception from code, no fallbacks, we continue with new perception
exclusively"; no retest of 3.4 wanted ("perception is on the right path, we fix issues as we go"). Decisions:
1. Brain v1 (brain/brain.py) goes too; `--tracker` goes (always on: scene camera + fit path).
2. Maps without a clean scene (Perion clouds, non-native window): REFUSE to start the hunt, with a clear message.
3. Scene camera lost mid-hunt: PAUSE (release keys, no presses) until it is found again; log it. TODO note: address
   this properly as it comes up in live runs.
Scope found 2026-11-17: ~2,600 lines in perception/{sprites, gpu_sprites, mobs, motion, camshift}.py, cover.py,
brain/brain.py; ~50 referencing files (runner, perceiver, world, config, CLI, ~25 tests, ~20 tools). Work on a NEW
branch off `perception` (= last good). After it: the tracker redesign (step 4) as a Fable-max plan session.

## Earlier START HERE: step 3 (the mob matcher), order AGREED 2026-11-16 - see "Step 3 state" below
Step 2 is done and live-checked (below). Step 3's order is in PLAN-perception.md ("Step 3") and "Step 3 state"
(after "Step 2 state"): 3.0a labels -> 3.0b synthetic frames -> 3.1 D in shadow -> 3.2 the fit -> 3.3 FrameFacts v2
in shadow -> 3.4 the switch on clean maps. **3.0a + 3.0b DONE (labels, synthetic frames, "before" numbers on both in
"Step 3 state"); 3.1 (D in shadow) DONE too; 3.2 (the fit) IN PROGRESS: accurate but 12-40x too slow (62 / 116 /
200 ms). 2026-11-17: the speed problem was reviewed and a new search PROPOSED - PLAN-fit-speed.md (exact-colour
voting replaces the least-squares stage 1; prototype tools/perc/redesign/exp_vote.py: candidates in ~2 ms, synth
opaque cases 100 %, labels 94.3 %). OK'd by the user 2026-11-17. Session 1 (S1-S3) DONE 2026-11-17: vote + fit on
votes in maplebrain/ (fit 2.6 / 3.2 ms p50 / p90 on the labels frames, was 119 / 160); every gate met but the labels
one AS WRITTEN (its classes hold fading mobs, S4's); the user ACCEPTED it on the not-fading subset 2026-11-17 (full
classes = S4 / S5's gate). Session 2 S4 (fades) DONE 2026-11-17 and accepted by the user (per-cell alphas, the
1 / o tolerance, fade pass ~1.7 ms p50 kept) - see "3.2 Session 2" in "Step 3 state". S5 (tints) DONE 2026-11-17,
every gate met ("3.2 Session 2, S5"). S6: flyer layers fixed, tracks gate met on all 6 clips, fit p90 5.13-5.47
ms on 4 clips ACCEPTED by the user (option A = fade-pass CUDA graphs noted for later) -> **3.2 CLOSED 2026-11-17.
3.3 (the fit in shadow in the Perceiver) DONE 2026-11-17 ("3.3 DONE" in "Step 3 state"): tracks the same on all 7
clips, fit vs tracks = S6, +5.3 ms p50 (the bound: ~5), test_perf fails on the 18.4 baseline - the user decides the
re-baseline (not done: 3.4's gate is the old 18.4). 3.4 (the switch) DONE OFFLINE 2026-11-17 ("3.4 DONE" in "Step 3
state"): bench 13.6 ms (test_perf passes on 18.4), labels 94.2 % (every class >= before), real track-frames up on
every clip, 0 scenery ghosts among the 97 new-only tracks. Live observe check PASSED (16 ms p50, 59.6 fps); the
live HUNT check must be re-run WITH `--gpu --tracker` (without it no brain v2 hunt ever used the scene camera /
the fit path - "Live check 2"). OPEN: that hunt, the user's word on line1's track count (64 -> 59 = fewer false
deaths); step 4 ON HOLD for the user's instructions.** `watch` was NOT
running on 2026-11-17 (no python process): the user's to restart; never stop it.

### TASK (the user, 2026-11-16): improve the gate test by taking NEW footage
The tests on pre-native footage were deleted (d87e5b4; the Lie Detector ones kept); for now the gate = today's
native clips (tools/perc/replay/gate.py) + the lossless perf fixture. The user can record more. Proposed set
(each ~1-2 min, the user playing, `serve runs\play --observe --gpu --tracker --frames-png`, native window, current
code so ticks.jsonl carries the FrameFacts + scene camera as the "before"):
| # | Map | What to do | Tests |
|---|---|---|---|
| 1 | Ant Tunnel IV | fight hard in a dense spot, pet out | effects over mobs, deaths, fade-ins, speech bubbles; a future bench fixture |
| 2 | Dangerous Steam | walk the whole map, then fight | the ghost gate (83 of its 85 weak tracks were scenery ghosts of one type) |
| 3 | The Rain-Forest East of Henesys (10001070, clean) | hunt Pigs near the grass | mobs behind front scenery |
| 4 | Line 1 <Area 1> | stay near spawns | see-through Bubblings, spawn fade-in |
| 5 | any clean map, busy channel | fight among other players | players / skills / tags over mobs |
| 6 | Dark Cave | fight the flyers, don't move the window | the old clip is cut at 16 s by a window drag |
Reuse: Transfer Area (animated objects); Perion Street Corner at native as the FALLBACK clip instead of fix3 (FHD).
Then: clips into gate.CLIPS, ~40-50 picked frames per clip for labels (pick.py), native unit tests for the HUD /
quickslots / own tag / map id (their old tests are gone: those readers have no tests until then), a real
Lie Detector at native when one comes (watch's PNG). Any clean map works if one isn't practical: 110 maps have a
clean scene (`Scene.clean_meta`).

## Earlier START HERE (after 2026-11-16 night): step 2 DONE (2.9 committed) -> one live check, then step 3
**2.9 DONE (see "DONE 2.9" in "Step 2 state"): bench p50 22.0 -> 18.4 ms, p90 25.7 -> 21.1 (gate 20 / 25 met),
re-baselined; full replay gate: the same tracks on all 7 clips.** Cut by the user to what survives step 3 (HUD
cache + CPU readers in threads); the FFT whole-screen search and a faster `find_near` were DROPPED - step 3
replaces both (rule: memory no-work-step3-replaces).
- **Remind the user: `watch` is OFF - restart it** (`... -m maplebrain watch runs\watch --seconds 14400`: now 1 look
  / s on the CPU by default; `--gpu` exists, but the bench showed no gain from it - see the numbers).
- **DONE: the live check of 2.8 + 2.9** (`runs/play/20261116_193954_1`, Ant Tunnel IV, 132 s, 6889 ticks, serve
  --observe --gpu --tracker, watch running; the user played): **tick p50 19.0 / p90 22.0 / p99 33.4 ms, 52.3 fps**
  (154819_1: 28 / 31 / 54, 34.5 fps). Parts p50: gpu 11.3, world 4.0, scenecam 0.7, upload 0.3, hud 0.1; self /
  scene / grey 0 (hidden); `lie` 3.0 ms p50 (max 5.8) on its 423 look ticks (1 in ~16); self_wide 4.1 ms on 36
  ticks (was 28); locate 2.3 p50 on 434 ticks (1 / s), max 21. HP / MP / EXP read on 100 % of ticks, 62 distinct HP
  readings, EXP never decreasing, max HP / MP constant (1659 / 670), slots read on 100 %; tag 95.7 %; Lie Detector
  best score 0.508 (none on screen). Scene camera on every tick after the first tag (ticks 0-58 = the first 1.4 s,
  no seed until our tag was found), share p50 0.92.
- **NEXT: step 3 (the mob matcher)** - order to agree with the user first; inputs measured for it in "DONE 2.9"
  (the near search's cost by window size).
- The bar back to 0.80? The user's word only. Facts for it: the gold title's best false score on 8641 native frames
  0.496, the sound title 0.434, blue title 0.565, "Question in" 0.522 -> the set's 0.565; the client's own windows
  pasted at native >= 0.970. Old stretched JPEG fixture panel: 0.79 (a non-native window would sit near 0.80).
- Any real Lie Detector at native: its PNG from watch -> check the gold title's score (expected ~0.97+) and cut the
  blue title / "Question in" (font text, no client picture) 1:1 from it.

Read PLAN-perception.md (step 3 row) and "Step 2 state". Branch `perception`, all pushed.
Rules unchanged: agree changes with the user, pytest + the speed line
(baseline 18.4 ms, re-baselined 2026-11-16 at 2.9; BENCH ONLY WITH THE GAME RUNNING - the GPU idles at P3/P5 without
it and everything reads 40 % slow) + `python tools/perc/replay/gate.py --quick` per sub-step, the full gate before a
commit that changes tracking; no live / scripted input without the user's OK; never stop `maplebrain watch`
(**it is OFF since 2026-11-16 for the 2.8 measurements - the user stopped it: restart it or ask**); never optimize
code a later step replaces. The 300 picked frames for by-eye labels are still unlabelled.

## Earlier START HERE (2026-11-16): the perception redesign, PLAN-perception.md step 0
**Read PLAN-perception.md top to bottom** (the scene model: explain the frame with the client's own assets; the
experiments E0-E6 behind it are in tools/perc/redesign/, README there). The user agreed the direction on 2026-11-16:
target **60 fps cap, ~100 % accuracy**, game window at **native 1366x768, windowed, no resize**. Branch
`perception` (off dev a8b9487; 1709ddf = the proposal + experiments).
- **PLAN-perception.md REPLACES ROADMAP phase 1a and 1b below**: S1-S3 (threads, GPU self-tag / camshift / resize,
  slow HUD) = its step 2 (pipeline), S4 = steps 4 / 6; A1 / A3 / A5 / A6 = step 5, A2 / A4 = steps 3-4 (the fit +
  3-valued evidence). "TODO: game window at native 1366x768" below = its step 0. Phases 2-5 of the ROADMAP stand
  (FrameFacts = phase 2's perception record).
- **Bench baseline re-written on purpose 2026-11-16: tick 32.7 ms (p90 51.5), 30.6 fps** = resize 0.0 + perceive
  32.6 [gpu 10.7, world 6.4, hud 6.0, self 2.7, locate 2.4, camshift 2.0, scene 1.2]. Was 59.6 ms (2026-11-08): the
  Windows power plan is *Ultimate Performance* since ~11-13, every CPU part runs ~2x faster (check
  `powercfg /getactivescheme` before judging speed), and the bench no longer resizes (`SCREEN` = 1366x768, -1.8 ms).
  Repeats spread 32.7-37 ms. Re-baselined again the same day on the NATIVE fixture: 30.0 ms (step 0 state below).
- Every step: pytest green + the bot speed line + tracker replay (tools/perc/replay) same or better; the order of
  code changes is agreed with the user first; no live / scripted input without their OK.
- **Step 0 state (2026-11-16):**
  - DONE `tools/perc/replay/` (README there): `run.py RUN [--old REF [--only files]]` = the live Perceiver
    (`bench.build`) over a run's saved frames, the old code served from git by an import hook (nothing checked out);
    `compare.py RUN A B | --live B`. Proven on press1 + air1/fix3: same code twice and working tree vs `--old HEAD`
    = the same tracks on 100 % of the frames, but NOT to the digit (GPU run-to-run noise: scores <= 0.005, a
    position 1 px about once in 5000 track-frames) -> every "replay identical" gate means compare.py's "the same
    tracks"; press1 at 0.65 gives 163 real tracks = the 2026-11-09 replay's number; vs the live tracks on the same
    frames 89-90 % of real track-frames either way (the replay sees every 3rd tick). ~55 s per run.
  - DONE native-window readiness: `capture.normalize` returns a 1366x768 picture untouched; the run log says
    `game picture at x (0, 1366), 1366x768 native (no resize)` or `... WxH -> resized to 1366x768`; bench SCREEN.
    Nothing else assumed a larger window (world / hud / cover / camshift work in normalized coordinates;
    `localize.py`'s sub-pixel canvas offset should read ~0 at native: check on the recording).
  - DONE `--frames-png` (serve / run): lossless frames. **JPEG 92 leaves only 22 % of exactly drawn sprite pixels
    within +-4 levels** (q100: 40 %; +-16: 87 %), so the 1:1 gate and every colour-exact experiment need PNG
    (~1.1 MB, ~40 ms writer thread per frame; 5 min ~3.3 GB). E1's "61-66 % within +-16" was partly JPEG.
  - DONE `tools/perc/native_check.py RUN [--sheet N]`: clear mobs vs their client sprite, share of opaque pixels
    within +-4 / 8 / 16, colour shift, per mob; prints the gate. Before-number (press1, FHD + JPEG): 12 % / 33 % /
    59 %, 155 clear mobs.
  - The game window IS at native already (checked read-only 2026-11-16: client area 1366x768 at (8, 32), display
    scale 100 %, monitor 3440x1440).
  - **DONE: the native reference recording `runs/play/20261116_012059_1`** (the user playing, Ant Tunnel IV, 342 s,
    11,576 ticks = 33.8 fps, tick p50 29 ms / p90 32, 3858 PNG frames, 3.1 GB, keys.jsonl). **The picture IS 1:1:**
    - mobs (`native_check.py`, 300 frames, 445 clear mobs): per-mob median 100.0 % of sprite pixels within +-4,
      325 mobs exact to 100 %, detector score median 1.000, never 1 px off, no colour shift. Pooled 90.2 % because
      pixels are either exact or NOT the sprite (+-4 = 90.2 %, +-16 = 91.7 %): the 329 mobs with score >= 0.9995
      pool 99.7 %; the rest are half-transparent (spawn fade-in / death fade: NCC still 0.99, 15 % of pixels exact)
      or under a translucent effect. Gate >= 95 % on opaque uncovered mobs: PASS. Tolerances can be +-4.
    - scenery (`exp_render.py check`): registers at scale 1 (score 0.92; FHD 0.88) = the same view of the map as
      FHD; 91.8 % of the rendered tile / object pixels are within +-4 of the frame (within 30: 92.6 %: exact or
      covered here too).
    - today's tracker on it: sighted live scores p50 1.00 (FHD observe run 0.90), weak sightings < 0.7: 7 % (28 %);
      replay: 471 real + 11 weak tracks (live: 26 weak).
  - **Found at native (constants and templates measured on stretched windows):**
    - FIXED: the HUD's EXP text sits 1 px left -> `exp_points` read 0 of 11,576 ticks; it now tries both places
      (193 of 193 frames, 14 by-eye checked in tests/fixtures/exp_points_native.npz). HP / MP read 100 %.
      (CAUSE found later that day: not the HUD - THIS RECORDING was captured 1 px off, see "Step 1 on 7 maps".
      The reader stays tolerant; the perf fixture and exp_points_native.npz are from the shifted recording.)
    - OPEN: `assets/self_tag_gray.npy` is a resampled-look template: tag score p50 0.864 at native (found 91.7 % of
      ticks; a 1:1 template would be ~1.0) -> re-cut it from the PNG run (step 2 at the latest).
    - **OPEN, safety: the Lie Detector templates are resampled-look too.** Estimate (HUD text through the old
      stretch + shrink, matched on native pixels): -4..5 % score -> the announcement panel 0.89-0.90 would read
      ~0.85 at native (bar 0.80; best false score on native frames 0.65). Not verifiable without an LD at native:
      the user decides whether `LieDetector.min_score` goes 0.80 -> 0.75 until native templates exist (watch needs
      a restart then: the user's).
      **DECIDED 2026-11-16 (the user): the bar is 0.75** (`LieDetector.__init__`). Best false score on all 3609
      native frames of the 6 new recordings: 0.668 (the panel template, 0.644-0.668 per map). A running `watch`
      keeps 0.80 until the user restarts it.
    - OPEN: the tracker's camera reads +6 px x / +3 px y (p50) off the scenery registration at native (FHD: 0 / +1):
      probably the minimap's sub-pixel handling in `localize.py`. Step 1's registration replaces it; until then
      platform edges are ~6 px off.
  - DONE new perf fixture (tests/fixtures/perf_ant4 = 45 frames of the native run, a fight, t 51.1-54.9 s, JPEG q85,
    SOURCE.txt) + baseline on purpose: **tick 30.0 ms (p90 31.4), 33.3 fps** [gpu 11.1, world 7.5, self 2.8, hud 2.6,
    camshift 2.5, locate 1.5, scene 1.3] (serve --observe + watch were running idle; repeats 29.8-31.5).
  - DONE picked for by-eye labels: `tools/perc/labels/20261116_012059_1_pick.json` (300 frames: 150 even + 150 hard:
    swings near mobs, unseen near us, weak, dying, edge, tentative, rope; `labels/pick.py`). **NOT labelled yet**
    (labels -> RUN/labels.json + a copy in tools/perc/labels/, label_eval.py).
  - Replay noise on the long native run: same code twice differs on 2-5 of 18,170 real track-frames -> the gate is
    "track-frames found >= 99.9 % both ways" (replay README).
- **Step 1 state (2026-11-16): the scene model works on Ant Tunnel IV; Line 1 + Perion need native recordings.**
  - `tools/cwdata/export.ps1` now also exports Map/Back (36 sets, 789 pictures), Npc (233), Pet (35), Effect/BasicEff
    (510 pictures); pixel format 1537 (flat 16x16 colour blocks, e.g. Perion's sky) is decoded in the script.
  - **The backgrounds are exact** (E7, tools/perc/redesign/exp_back.py): the picture's origin is drawn at
    `b + off + trunc(r * (C + off) / 100)`, off = 682 (x) / 468 (y), integer division toward zero, tiled every
    cx / cy; all 65 layer positions fitted on 13 frames match. Backs are 4-bit dithered pictures: 1 px off = half
    the pixels wrong, so nothing but the exact arithmetic works.
  - `maplebrain/scene.py`: `python -m maplebrain assets scene [MAP ...]` -> `assets/scene/<map>/` (NOT in git; all
    206 maps with mobs: 95 s, 310 MB; 95 have moving / animated backs = unknown pixels, 76 animated objects);
    `Scene.load(map)`, `expected(C)` = the picture where nothing moves + which pixels are known,
    `locate(frame, last_C, seed=minimap camera)` = the camera from ~800 tile / object edge landmarks on the GPU
    (a wrong offset matches ~2 % of them, the right one 44-95 %; under 20 % = not found, never a guess).
  - **Measured on the native recording** (`tools/perc/scene_check.py RUN`, 120 frames; pictures with the platforms
    drawn + what is left after subtraction in RUN/scene_check/):
    - camera found on 120 / 120 and it is the best of the 25 cameras within 2 px by whole-picture count on all 120;
      followed through all 3858 saved frames (every 3rd tick) without a loss, 1.7 ms p50 (wide look 32 ms on 8 %:
      camera steps up to 35 / 77 px between SAVED frames; live ticks are 3x closer).
    - explained within +-4: whole play area p50 95.1 %; what is left = mobs, players, pets, tags, damage numbers,
      drops, effects, the cursor, chat, game windows. Outside those blobs the scene explains 99.82 % (p5 99.55 %):
      gate >= 98 % PASS. Register + expected + compare 3.0 ms on the GPU.
    - **today's tracker camera is off by +5 px x / +3.5 px y at the median, > 8 px on 39 % of frames, max 41 px.**
  - Line 1 (old FHD JPEG run, tolerance 30): registers 60 / 60, the 29 background layers sit right (picture in
    runs/play/20261105_000802_1/scene_check/), exact numbers need a native PNG recording; Perion: no frames at all.
  - **NEXT:** the user records 1-2 min native PNG on Line 1 <Area 1> and on Perion (the fog) -> scene_check there
    (step 1's remaining gates); then step 2 (pipeline: FrameFacts, one upload, the scene camera replaces camshift /
    phase correlation / the per-tick minimap; watch at 1 look / s + Lie Detector on the GPU). The 300 picked frames
    are still to label (now with the subtraction picture to check by).
- **Step 1 on 7 maps (2026-11-16, later): the user recorded 6 more native PNG runs** - runs/play/20261116_
  084719_1 Dark Cave (77 s), 084844_2 Dangerous Steam (94 s), 085108_3 Line 1 <Area 1> (56 s), 085215_4 Transfer
  Area (40 s), 085414_5 Perion Street Corner (64 s), 085620_6 Land of Wild Boar (74 s); with Ant Tunnel IV = 7 maps.
  - **FIXED capture bug: `capture.game_columns` cropped (1, 1367) when the game's left edge column was dark** (the
    native window has no bars to measure; now the whole width is taken unmeasured). Ant Tunnel IV (012059_1) and
    Dangerous Steam (084844_2) were recorded 1 px LEFT of their place, the last column from outside the window.
    Those two runs carry `xshift.txt` = 1; `tools/perc/frames.py` (`read`) puts the picture back, and
    `python tools/perc/frames.py RUN..` measures / marks a recording. This was the "EXP text 1 px left", 1 px of
    the "tracker camera off" and the 682.
  - **The background arithmetic is one formula on all 7 maps:** `b + off + trunc(r * (C + off) / 100)`, off **683**
    (half the width) / 468, measured layer by layer (E8, tools/perc/redesign/exp_backfit.py): 736 of 736 positions
    in x (rx -2 .. -80), 587 of 587 in y. With 682 Line 1 (rx -30 / -50 / -80) explained only 81 % of the picture.
  - **FIXED `Scene.locate` on scenery that repeats:** Transfer Area's brick walls let a camera one brick over match
    31 % of the landmarks; following frame to frame it was taken (61 px off for 2 s). Now a look is final only if
    it matches about as well as the last frame did (`last_share` x 0.85), else all looks are made and the best
    wins. "A wrong offset matches ~2 %" holds only on scenery that does not repeat.
  - **`scene_check.py RUN --n 120 --follow`** (new: --follow registers every saved frame from the one before, as
    the bot would; --t1). Camera found on every saved frame of every run and the best of its 25 neighbours on
    120 / 120 everywhere. Explained outside blobs p5 / p50, whole play area p50, unknown p50:
        Ant Tunnel IV        99.58 / 99.87 %   95.2 %   0.0 %
        Dark Cave (0-16 s)   99.86 / 99.95 %   96.8 %   0.0 %
        Dangerous Steam      99.61 / 99.87 %   96.4 %   1.7 %
        Line 1 <Area 1>      99.64 / 99.80 %   94.1 %   0.9 %
        Transfer Area        99.44 / 99.89 %   96.6 %   1.5 % (max 26.7 %: animated objects)
        Perion Street Corner 99.27 / 99.71 %   60.9 %  24.3 %
        Land of Wild Boar    99.54 / 99.85 %   52.1 %  34.8 %
    Register + expected + compare 4-10 ms (Line 1 / Transfer Area 16-22 ms: 29-36 background layers drawn one by
    one -> pre-compose the layers of one parallax in step 2).
  - **DEFERRED (the user, 2026-11-16: "ignore the clouds and focus on clean maps for now") - TASK FOR LATER:
    Perion's moving clouds (type 4 backs, rx 5 .. 35 = a speed, not a parallax).** Until then the two Perion maps
    (and any map with moving backs: 95 of 206) are NOT covered by the scene model; work and gates use the clean
    maps (Ant Tunnel IV, Dark Cave, Dangerous Steam, Line 1, Transfer Area). They drift over
    the background rocks (never over tiles / mobs). Today their place is taken from the fixed formula: the area
    marked unknown is not where they are, and where they are the rocks behind read as "something drawn over the
    scene" (blobs 43-50 % of the play area). To do: measure where / how they move (y, speed), then either mark
    the rows they can reach unknown or - better - find each layer's x per frame (a known picture, 1-D search) and
    explain it.
  - Dark Cave 084719_1: **the game window was moved ~33 px left / 22 px up at 16.4 s** (a mouse drag; no key) and
    the capture kept its old place: from then on the picture is cut (the desktop shows at the right edge). Only
    0-16.3 s is a clean picture. Measured later (HUD strip per saved frame): a DRAG of 1.15 s, 16.37 -> 17.53 s,
    over -46 / -38 to its rest at -30 / -22 px; the focus guard never fired (a title-bar drag keeps focus).
  - **DONE (2026-11-16): the capture re-checks the window - `Screen.check()` + `maplebrain/runtime/window.py`.**
    The user chose the check on EVERY tick (not ~1 / s): before and after each grab, like the two focus checks, so
    a frame is used only if the client box was the aimed one on both sides (1.51 microseconds per check on the
    real window). Not aimed -> `WindowLost` (a `FocusLost`): the pause path, keys released, log `PAUSED: game
    window moved: capture aimed at (x, y) WxH, window now at ...`. `wait_back` ends the pause when the game is
    focused, the client area is 1366x768 and the box read the same on two looks (varied ~0.2 s apart: a window
    still dragged is not aimed at) -> `calibrate()` + `capture re-aimed: game window moved OLD -> NEW`, then
    "resumed" as after a focus loss (brain reset, ~1 s varied settle). **Not 1366x768 (resized, minimized = 0x0,
    window gone): said once, paused, NEVER re-aimed / resized silently** (the user: native windowed always), and
    "game window back" when it is. Covered: `_hunt` (v1 + observe), `hunt_v2`, goto's `_tour`, serve between
    hunts and `watch` (`window.Aim.ok()` per look: a look is skipped while not aimed; watch's Screen is now
    `Screen(hwnd, dxcam=False)`). A running `watch` gets it at its next start (the user's).
    Dark Cave replayed through the guard (tests/test_window.py, the measured drag): paused at 16.41 s (the first
    shifted tick; 0 shifted frames used instead of 60 s of them), re-aimed once at 17.8-17.9 s on the final place,
    back at 18.1-18.2 s (+ the settle). Tests: tests/test_window.py (16). pytest green, bot speed 31.0 ms
    (baseline 30.0; the bench has no window), replay press1 HEAD vs work: 166 real + 11 weak both, 100 % found.
    Left open: the compositor may show a move 1-2 frames before / after the box reports it (not measurable on
    the recording: no box was logged); NOT live-tested yet (drag the window during a `serve --observe`).
  - Sprites 1:1 on the new maps (`native_check.py`, per-mob median 100 % everywhere): Stirge / Horny / Zombie
    Mushroom 95-99 % pooled. Bubbling (Line 1) 50 %: a half-transparent mob (score 0.995) - needs sprite-over-
    scene, not sprite alone (step 3). Wild Boar 74 %, Snail 78 %: some are pale (fading in, to check).
  - Today's tracker on them: Dangerous Steam 85 weak tracks (83 of one mob type: scenery ghosts) beside 173 real;
    Perion Street Corner 31 weak / 96 real. **Tick 61-68 ms on the two Perion maps** (gpu 18-40 ms, world 15-32 ms).
  - **Speed finding: the bench read 42-46 ms today with and without these changes (A/B by stash), 28.8-29.2 ms
    pinned to the performance cores** (affinity 0xFFFF + AboveNormal; baseline 30.0). Windows runs a background
    console process on the efficiency cores while the game is in front - the live bot is such a process.
    **DONE (the user: "pin everything to performance"): `maplebrain/procperf.py`** - run / serve / goto / watch and
    the bench pin their own process to the performance cores (highest efficiency class: 16 of 20 here), priority
    Above Normal, power throttling off; the first console line says what was set. Bench launched unpinned from the
    background: 30.2 ms (was 42-46). A running `watch` gets it at its next start. Live tick not measured yet.
  - pytest green pinned (speed 28.8 ms); replay press1 HEAD vs work: 166 real + 11 weak both, 100 % found.
  - **NEXT:** step 2 on the clean maps (order to agree). Labels still open.
- **Step 2 state (2026-11-16, later): the order AGREED with the user** (each sub-step: pytest + bot speed line +
  replay HEAD vs work on the 5 clean native maps + press1 + fix3, track-frames >= 99.9 % both ways):
  0 live "before" number (the user records `serve runs\play --observe --gpu --tracker --frames-png`, Ant Tunnel IV,
  ~2 min, watch OFF) | 2.1 one upload + one grey | 2.2 FrameFacts | 2.3 minimap window per map | 2.4 pre-composed
  backgrounds | 2.5 scene camera in shadow (logged, unused) | 2.6 scene camera takes over (camshift, phase
  correlation, per-tick minimap -> fallback only; maps without a clean scene keep today's path whole) | 2.7 own
  tag 1:1 (re-cut from PNG, then GPU, wide look off the main path) | 2.8 Lie Detector: watch 1 look / s, the match
  on the GPU, measured watch off / 0.3 s / 1 s / GPU; native templates (client UI files first, else the next real
  LD's PNG from watch; bar back to 0.80 only on the user's word) | 2.9 async GPU + CPU threads + HUD cache + FFT
  search (the plan's gate p50 <= 20 ms, p90 <= 25).
  The user's answers: the bench stays on the JPEG fixture with the scene camera at +-30 (exactness gated by
  scene_check on PNG runs); press1 / fix3 (FHD JPEG) test only the fallback path; the explained gate is the p50
  per map (Transfer Area p5 99.44 % is fine); `watch` was STOPPED by the user for the measurements ("run whatever")
  - remind them to restart it; the capture guard for a moved window is done (f639199).
  - **DONE 2.1 + 2.2 (284ef51):** the frame goes to the GPU once per tick (`GpuSpriteDetector.upload` ->
    `frame_u8`); the half-size picture of the whole-screen search is made there (`_half`: floor((sum + 2) / 4) =
    cv2 INTER_AREA bit for bit, tested) instead of a CPU resize + 2nd upload. Grey once per frame (tag, Lie
    Detector thread - no frame copy any more -, phase correlation, camshift); HSV once in find_tags; the tag's near
    search crops before converting. `perception/facts.py` FrameFacts v1 (own tag, HUD readings, slots, minimap dot /
    position, both shifts, detector hits, players' tags, Lie Detector look; + scene_cam / scene_share with 2.5):
    `Perceiver.facts`, written per tick to ticks.jsonl as "facts" (Recorder.tick(facts=)), FrameFacts.from_dict
    round-trips (tests/test_facts.py, strict JSON). Replay: press1 + fix3 identical, native Ant Tunnel 18165 of
    18170 real track-frames both ways.
  - **Profile (bench fixture, game up): the `gpu` part is 13.6 ms of which the whole-screen NCC convolutions are
    10.75**; resize 0.14, play upload 0.31, full grey 0.24, full HSV 0.55. So 2.1 saves ~1.5 ms; the big cut is the
    FFT search (2.9, E6: 8.5 -> 4.7 ms).
  - **Speed finding: without the game running the GPU idles at P3 / ~1000 MHz and the bench reads 40-43 ms (HEAD
    too); with the game up 2745 MHz and the baseline holds** (code before this session 29.1-29.5 ms). Bench only
    with the game open (or A/B in the same state).
  - **DONE 2.3 (f5b07cb):** the minimap window's real rectangle: `hud.minimap_rect(window)` = (0, 0, x+w+5, y+h+14)
    from the locator's measured inside (`MinimapLocator.window`, set at calibrate); measured on all 7 native runs
    by the border pixels and checked by eye: Line 1 277x152, Ant Tunnel IV 230x198, Dangerous Steam 219x198,
    Transfer Area 175x201, Perion SC 254x171, Wild Boar 181x178 (UI_RECTS' 215x195 was wrong both ways).
    `hud.ui_mask(shape, minimap)` for our tag + players' tags (+ the scene camera's landmarks).
    **The minimap picture is SEE-THROUGH where its canvas is transparent:** a Horny Mushroom walking behind it was
    tracked at 0.90 (Ant Tunnel #448, 012059_1 t 319-321) - mob tracks are NOT masked there. Replay: same tracks
    everywhere (fix3 99.94 %). Bench with the game up: 29.1-29.5 -> 27.3 ms (self 2.7 -> 1.2).
  - **DONE 2.4 (720564d):** `Scene._compose`: consecutive known background layers with the same (rx, ry) are drawn
    once at load into one fp16 plane covering every camera of the rendered area (Line 1: 29 layers -> 4 groups,
    Transfer Area 36 -> 3; 41-126 MB of GPU memory per map); `expected()` crops it (per-layer fallback outside the
    plane, `pre=False` = the reference). Max difference < 0.5 levels, known mask the same (tests). scene_check
    --follow, 5 clean maps: register + expected + compare Line 1 16-22 -> 2.1 ms p50, Transfer Area 1.8, Dangerous
    Steam 2.9, Dark Cave 2.2, Ant Tunnel IV 3.5; explained outside blobs unchanged (99.44-99.86 / 99.80-99.95 %),
    camera on every saved frame.
  - **DONE 2.5 (scene camera in shadow):** `scene.SceneCamera` (locate around the last camera + its last step - a scroll moves
    up to ~26 px a live tick, the near look reaches 12 -; `last_share`; the tracker's camera as the seed; not found
    -> None, the last camera kept as the next guess, nothing guessed). `runner._load_scene` attaches the scene to the
    detector (`sprites.scene`) only when `assets/scene/<map>` exists AND the map has no moving / animated backs
    (`Scene.clean`); the log says which camera the map gets. The Perceiver runs it on `frame_u8` after the detector,
    part `scenecam`, -> obs.scene_cam / facts.scene_cam + scene_share; nothing reads it yet. Config
    `perception.scene_tol` (4; the bench 30 on its JPEG fixture, now unshifted by tests/fixtures/perf_ant4/xshift.txt
    via tools/perc/frames.py). Bench: scenecam 0.7 ms p50 / 1.4 p90 (found on 44 of 45 fixture frames: the first has
    no seed yet), tick 28.2-28.7 ms. The replay (tools/perc/replay/run.py) now reads frames through frames.read (the
    1 px shift of 012059_1 / 084844_2 undone) and writes scene_cam + per-part ms.
    Gate: tracks the same on all 7 runs (>= 99.98 % of track-frames both ways; Ant Tunnel's totals are 18160 now on
    both sides: the unshifted frames). Scene camera on the 5 clean maps: found on every saved frame but each run's
    first (no seed yet - 2.6 seeds it from this frame's minimap), scenecam p50 0.7-0.9 ms, p99 1.6-3.1, max ~20
    (the first wide looks); scene - tracker camera p50 dx -0.5..-4.8, dy -1.2..-3.8 px, p5..p95 up to -20..+14.
    On FHD JPEG (press1 / fix3) at +-4: found on 0 frames - never a wrong camera - but 1.4 ms a tick spent
    looking: 2.6 backs off to ~1 look / s while it keeps failing.
    Lie Detector (for 2.8): the client HAS the windows (UI_000.wz LieDetector.img / AntiMacro.img, pictures in
    UI/_Canvas, BMS key). The small gold "LIE DETECTOR" title (today's panel + game templates) is drawn into
    AntiMacro lieDetectorStandBy/back, lieDetector/back1, soundLieDetector/stanby/backgrnd, on a see-through bar
    (alpha 170): today's panel template scores 0.77-0.81 there (bar 0.75!), the game template 0.91-0.93 on the
    same title - any template counts, so a native one is still caught. The blue title and "Question in" are font
    text (staticText in the img): no picture, those need a real LD.
  - **Live recording with 2.1-2.5 (the user, `runs/play/20261116_154819_1`, Ant Tunnel IV, 102 s, 3522 ticks, PNG,
    serve --observe, watch off): tick p50 28 ms, p90 31, p99 54 (012059_1 before: 29 / 32), 34.5 fps.** Parts p50:
    gpu 11.7, world 5.4, hud 2.6, locate 2.0, camshift 2.0, self 1.3, scene 1.1, scenecam 0.7. The p99 = the
    whole-screen tag look (`self_wide` 28 ms when it runs: 2.7). Scene camera live: found on 3521 of 3522 ticks
    (the first: no seed), share 0.9, 0.7 ms p50 / 1.9 p99; today's camera > 8 px off it on 31 % of ticks; the
    camera moves p50 2 px / p99 13 / max 38 per live tick. facts on every tick (v1).
  - **DONE 2.6: the scene camera takes over** (brain v2 / v3 = `--tracker`; v1 keeps today's camera, the scene camera
    only logged): `Camera.update(exact=)` takes it as it is (no shift, pull, leash or clamp); obs.cam_src "exact".
    While it holds (found on the last tick): no phase correlation, no camshift matching (its reference frame is kept
    for the fallback), the minimap read only every `perception.minimap_every_s` (1 s) and whenever our tag is lost
    (SelfTracker's fallback) - a scrolled minimap window (Ant Tunnel IV) is found anew then (`_locate(fresh=)`).
    First frame: seeded from this frame's minimap (map_pos - our screen feet). Lost: today's path for that tick
    (camshift from the kept reference); 10 misses in a row (no such scenery, FHD frames) -> one look a second.
    obs.scene_dx / dy = the scene camera's step (the v1 target tracker reads them).
    **Evidence (replay HEAD = 2.5 vs work, 8 runs):** mob feet vs their platform's surface, within 2 px: Ant Tunnel
    IV 23-27 % -> 97.5-97.9 % (p5..p95 -3.8..+11.4 -> -0.9..+1.2 px), Line 1 57 % -> 97 %; Dark Cave / Dangerous
    Steam / Transfer Area stay wide either way (flying Stirges: the measure doesn't apply). Sighted track-frames the
    same in both 97.8-99.7 %; the rest = mob TYPE flips (1.6-1.8 % on Ant Tunnel: the two checked by eye - t 7.8
    and 90.4 of 154819_1, Horny Mushrooms - the NEW camera has the right type, the old one said Zombie Mushroom)
    and coasting tracks (predicted in map px: they move with the camera). Real tracks 183/183, 471 -> 478, 63 -> 64,
    125 -> 126, 47 -> 46; weak 2 -> 1, 3 -> 1, 1 -> 3, 13 -> 15: the 2 new weak ones looked at = a 2nd track beside a
    dying Bubbling at the screen edge (Line 1 17.8 s) and a coasting one over a Zombie Mushroom under a hit effect
    (Ant Tunnel 63.6 s, HEAD has its own there) - the A2 / A4 ghost classes, step 3's job. press1 / fix3 (FHD JPEG:
    the scene camera fails, today's path) 99.8-100 % both ways. Tools (tools/perc/replay/): surface_check.py,
    diff_kinds.py, weak_new.py, show_track.py - the camera / type evidence for later gates.
    **Bench (game up): 28.2 -> 24.3 ms (p90 25.9), 41 fps - RE-BASELINED on purpose** (camshift 2.2, scene 1.1,
    locate 1.4 gone; scenecam 0.7).
  - **THE GATE CHANGED (the user, 2026-11-16): `tools/perc/replay/gate.py`** (README there): ~1 min clips of every
    clean native map + 1 FHD clip instead of whole runs ("more ~1m footages of various maps is better than 1 long
    footage"); replays cached by a fingerprint of code + tracked assets + replay tools (the after of one sub-step =
    the before of the next: no double replays); `--quick` (3 clips, ~3 min) per sub-step, the full 7 (~7 min) before
    a commit that changes tracking; nothing to replay when the fingerprint didn't change. Found while building it:
    `run.py --old` serves code from git but assets from disk - the first 2.7 template gate compared the new template
    with itself (void, redone with the cache). The user may record more ~1 min clips on other clean maps.
  - **DONE 2.7a: own tag template 1:1** (`assets/self_tag_gray.npy` = per-pixel median of 488 aligned tags of
    154819_1; same 17x74 frame, thresholds unchanged): whole-frame look on 8 native recordings own p50 0.86-0.88 ->
    0.94-0.95 (Perion 0.91), anything else <= 0.53. A stable-pixel mask was tried: 105 ms and false peaks 0.99, no.
    Gate (full, 7 clips): tracks the same (real / weak counts equal everywhere, sighted 100 %), tag found +0.2..+2.5
    points on every native clip (Dangerous Steam 78.2 -> 80.7 %, Transfer 80.8 -> 82.6 %), FHD clip 90.1 -> 89.6 %.
  - **DONE 2.7b: our tag's whole-screen look on the GPU** (`selfpos.GpuTagLook`: the same high-pass + NCC as
    convolutions on the frame uploaded at the tick's start - `GpuSpriteDetector.prepare`, one-shot, find() reuses it;
    the CPU near search confirms at its best place, so place and score are the CPU's; nothing there + the tag last
    near a screen side -> the old CPU look with its edge search). Wide look 42-44 -> 8-12 ms p50 on the clips; first
    call warmed at load (cudnn timing: 3.5 s, would have stalled the first tag loss). Gate (full): the same tag on
    every clip, tracks the same. Bench 24.0 ms (the fixture rarely loses the tag: the gain is the live p99, 54 ms).
    tests/test_perception.py: GPU look + confirm = CPU look on the perf fixture.
  - **DONE 2.8 (code; the user's live check open - START HERE):**
    - **Native templates** (`tools/perc/ld/cut_native.py`; the client export now has `UI\AntiMacro` +
      `UI\LieDetector`: tools/cwdata/export.ps1's new section). The gold title is the same letters in the panel
      (lieDetectorStandBy/back) and the mini-game (lieDetector/back1), on a see-through bar (alpha 170-187 around
      the letters, letters 204-255), so candidates (crop x backing grey) were graded over real native scenery: each
      client window alpha-blended onto 150 native frames at random places + the false max over all 8641 native PNG
      frames of the 2026-11-16 recordings + the 90 saved real ones (runs/*/lie*.png, all stretched captures).
      **Found: today's templates were weaker at native than estimated** - the old panel template on the client's
      panel min 0.677 / p5 0.762 (would miss at the 0.75 bar), the old game template 0.780 / 0.882 (it alone caught
      it). Chosen `lie_detector_title.npy` (letters + 1-2 px, over grey 96, 8x65): min 0.970 / p5 0.981 (panel),
      0.978 / 0.988 (game), false max 0.496 (old 0.671); `lie_detector_sound.npy` (the sound kind's larger yellow-
      green title, never seen live): 0.995 / false 0.434. They replace panel + game (removed); blue title + "Question
      in" stay (font text: a real one at native needed). Every real frame the old set caught is still caught
      (title 0.83-0.94 on the stretched captures; the stretched JPEG fixture panel 0.79). Tests: the client's
      windows (tests/fixtures/lie_client_*.png) pasted on native frames >= 0.95 anywhere.
    - **The hunt's look on the GPU** (`liedetector.GpuLieLook`, `LieDetector.use_gpu`, config
      `perception.lie_gpu` True; the Perceiver passes the uploaded `frame_u8`): one rfft2 of the frame x the
      templates' spectra (one batched irfft2), window sums from int64 integral images, cv2's rule for flat windows,
      cv2's 15-bit grey bit for bit. Exact: max |cpu - gpu| 1.7e-05, same places (`tools/perc/ld/ld_check.py`, 90
      real + 346 native frames); 3.5 ms vs ~90 ms CPU; warmed at load. On the frame itself: no thread, never late.
      (A plain conv2d version: 1 s and wrong on flat windows - the FFT one is the reusable piece for 2.9.)
    - **watch**: a look every 1 s by default (`--every`), `--gpu` optional (no gain measured, keep CPU).
    - **Speed** (`tools/perc/ld/ld_speed.py`, the bench's tick on the fixture x3 forth and back, a real watch
      process beside it, game up; cycle 1 of 2 - stopped for the session's end): tick p50 / p90 / p99: hunt CPU
      thread + watch off 21.6 / 23.9 / 37.9; + watch 0.3 s 21.8 / 24.0 / 37.0; hunt GPU + watch off 21.6 / 24.0 /
      37.1; + watch 0.3 s 21.6 / 24.7 / 36.9; + watch 1 s CPU 21.5 / 24.0 / 37.0; + watch 1 s GPU 21.8 / 24.9 /
      37.9 -> all in the noise; kept: hunt GPU (never late) + watch 1 s CPU. The `lie` part: <= 3.1 ms on a look tick.
  - **DONE 2.9 (bench 22.0 -> 18.4 ms p50, p90 25.7 -> 21.1; the gate p50 <= 20 / p90 <= 25 met):**
    - Profile before (synchronized timers, fixture, game up): whole-screen search convolutions 7.6, peaks + refine
      2.4, `find_near` 6.3 p50 / **20.0 p90**, players' tags 6.1 (already on a thread), HUD 2.4 (HP / MP text 2.0),
      own tag near 1.3, scene camera 0.7, grey 0.5, upload 0.3.
    - **2.9a HUD cache** (`hud.HudText`): HP / MP / EXP each re-read only when its crop (number row, rows 740-746)
      changed - a reading is a pure function of that crop, so the result is identical by construction. Crops repeat
      on 94-98 % of saved native frames 3 ticks apart (3 recordings). HUD 2.4 -> 0.1 ms; bench 22.0 -> 19.4-19.7.
      Test: tests/test_hud.py (mixed sequence = plain readers on every frame; a pixel inside / outside a crop).
    - **2.9b CPU readers in threads** (`Perceiver.readers`, 3 threads): right after the upload, `_read_self` (the
      grey + own tag near search + the fallback's phase correlation), `_read_hud` (HudText + the potion slots) and
      players' tags start; this thread runs the Lie Detector look + the mob detector on the GPU meanwhile; everything
      with memory (HP / MP pairs, slot votes, EXP history, prev_small, me_near, the wide look) is applied after the
      join. Parts `self` / `hud` / `scene` / grey -> ~0 (hidden); `gray` part renamed `upload`. One order change:
      players' tags get the minimap rectangle from before this tick's minimap read (differs only on a tick that
      re-finds the minimap window). `hud.ui_mask` made thread-safe (returned from the local, not re-read from the
      cache another thread may clear). Bench 18.2-18.4 (p90 20.8-22.4); full gate: SAME tracks on all 7 clips,
      every column identical.
    - **Dropped (the user: "Don't do anything that step3 replaces"):** the FFT whole-screen search and a faster
      `find_near`. Measured for later (tmp scripts, not committed):
      - FFT whole-screen masked NCC (rfft2 of the frame, its square and the centred frame x cached template / mask
        spectra, batched irfft2): **7.7 -> 4.4 ms** on Ant Tunnel IV's 26 poses; the detector's peak set identical
        on 45 of 45 fixture frames (329 peaks); scores above 0.58 within 0.011; BUT the FFT error is absolute
        (relative to the whole image's energy), so near-flat windows differ by up to 1.4 - GpuLieLook's exactness
        came from int64 integral box sums, which a masked search can't use. Worth it only for maps without a clean
        scene, if they keep the dense search after step 3.
      - **`find_near` = the tick's p90 (input for step 3):** always the visible-only path; tracks unseen > 0.12 s get
        pad 32 at ~1.1 ms per spot (pad 24: ~0.5), and a batch is rounded up to 2/4/8/16 spots - 9 spots cost 16
        (17.6 ms on fixture frames 5-20, 9-14 coasting / hidden tracks). Step 3's windows must not scale like that.
- **Step 3 state (2026-11-16): the order AGREED with the user** (PLAN-perception.md "Step 3"; each sub-step: pytest +
  the speed line + `gate.py --quick`, full gate before a commit that changes tracking).
  - Facts behind the order (from the code): (1) the fit needs the scenery split at the mob's layer - scene.png is all
    8 layers merged; a mob on foothold layer L is drawn over layers <= L and under layers > L + front backs; the
    cover masks are binary (alpha >= 128) and miss front backs -> per mob layer "behind" + "front" planes (3.2).
    (2) The perf fixture was JPEG -> DONE d87e5b4: lossless WebP, same 45 frames, shift undone; bench 18.3 ms
    (baseline 18.4, not re-baselined). (3) The documented ghost runs (P2 table) are FHD JPEG: the scene camera never
    registers there, so they only test the fallback -> the ghost gate is native (Dangerous Steam + the clips' weak
    tracks). (4) Ant Tunnel IV: 2 types, 46 poses (all animations x 2 facings), 26 live.
  - Cost input from DONE 2.9: find_near ~1.1 ms per spot at pad 32 because every pose is convolved over every window
    (padded to the largest pose) then masked, batches rounded to 2/4/8/16 (9 spots = 16 ms = the tick's p90) -> the
    new windows: packed by area, each window only its candidate poses, D-pruned positions. The FFT (7.7 -> 4.4 ms
    whole screen) is NOT used in the fit: its error is absolute (up to 1.4 on near-flat windows, where the fit must
    be exact); kept as the option for the fallback if it outlives the clouds task.
  - Decided: COVERED / ABSENT go to today's tracker as None in 3.4 (its timeouts stay until step 4); maps without a
    clean scene keep today's path whole, per tick; labels = the 300 picked frames of 012059_1 (no extra maps until
    the new footage); tests on pre-native footage deleted (d87e5b4: 1200 -> 1074 tests; kept: every Lie Detector
    test + test_runner / test_window, which run the loop on look_snails + tests/fixtures/self_tag_gray.npy).
  - **3.0a DONE (2026-11-16): all 300 picked frames of 012059_1 judged** -> RUN/labels.json v2: 1547 mobs, 102
    recording tracks judged empty, 93 unsure spots; classes (a mob may carry several) clear 917, player 227, effect
    177, fade 133, dying 82, ui 72, edge 60, scenery 51, hit 33. `tools/perc/label_eval.py RUN [--tracks
    replay/X.jsonl] [--list]` reads v2 (v1 too): recall + type per class, false tracks by source (unmatched tracks
    at an unsure spot / dying / hidden not counted). **"Before" = HEAD (926c467) replayed over every saved frame**
    (`replay/run.py RUN --out before`, mob score 0.70, 169 s; RUN/replay/before.jsonl):
    found 1334 / 1547 = 86.2 % (not dying 86.0 % of 1465), wrong type 74; false tracks 145 = 9.8 % (coast 134,
    near 6, acq 5; not counted: unsure 45, dying 58, hidden 5). Recall per class: clear 94.0 %, scenery 90.2,
    dying 90.2, effect 86.4, hit 81.8, player 75.8, edge 71.7, ui 66.7, fade 51.1 (type right on 85-100 % of the
    found; ui 85.4 / edge 88.4 / clear 94.0 lowest). Takeaways: false tracks are almost all COASTING tracks (no
    sighting: the mob moved / died / was a fade) = step 4's evidence; misses are fade-ins, UI over the mob, players
    in front and the screen edge = 3.2 (opacity + per-pixel labels) and step 5 (players as occluders).
    Labelling notes: where two mobs overlap and one track sits between them, the token moves it (@x,y) to the mob
    of its type if one is there, else to the nearer; mobs fully under the quickslots = "?" or not added.
    `tools/perc/labels/patches.py RUN PICK` = the camera followed over every saved
    frame (3858 / 3858, cached RUN/labels/cams.json), D patches per picked frame (p50 13, max 27), one sheet per frame
    in RUN/labels/sheets/ (the frame + the recording's tracks lettered + a 2x tile per track and per untracked patch,
    screen ticks + footholds). Judgments: tools/perc/labels/20261116_012059_1_judged.jsonl (format in
    tools/perc/labels/label.py: a token per track letter + added mobs + unsure spots, classes e/p/s/u/f/d/x/h);
    `label.py RUN JUDGED` -> RUN/labels.json v2. Seen while labelling: many weak / unseen tracks are real
    mobs under the cursor tooltip / quickslots / chat (u), behind players (p), or fading in (f); "n" = tracks on
    nothing (dying tracks after the corpse went, a few ghosts).
  - **3.0b DONE (2026-11-16): synthetic frames with exact truth** (tools/perc/synth/, README = make.py / synth.py
    docstrings; nothing on the live path). Base = the 300 labelled frames of 012059_1 at their followed camera
    (cams.json) with their real mobs ERASED (every D blob that isn't our character's blob or under the UI ->
    the expected scene); what can't be erased (our blob, often with a mob merged into it; the UI) = "dontcare"
    boxes + the labelled mobs there as "unsure". Mobs drawn as the client does: sprite alpha x opacity, feet on a
    foothold, the tiles / objects of the layers above the foothold's re-drawn over it (rendered from the export
    by scene.build_scene on those layers, cached runs/synth/cache/<map>/front_L.png; Ant Tunnel IV: all 497
    footholds on layer 1, no front backs), both facings, every pose (19 Horny: stand 3 / move 4 / hit / die 4;
    21 Zombie: stand 2 / move 4 / jump / hit / die 3). Over them: **Effect/BasicEff WAS exported** (export.ps1,
    2026-11-16) -> the client's red damage digits (NoRed1 first + NoRed0, HeavenClient's advances); our character
    cut from 24 other frames (D blob at obs.me, <= 140x120: body, tag, the pet snail, drops beside it); the UI
    (chat / quickslots: the base's own UI pixels re-drawn, opaque where they differ from the scene; only rects with
    no real mob near: a mob under the UI passes for UI). Not available: weapon hit sparks / skill effects (not in
    BasicEff), speech bubbles (none cut). Dying / hit frames carry a "prime" frame (the mob alive, same feet) shown
    to the tracker first (it turns tracks dying, never starts one so).
    Truth (synth.json = labels.json v2 + per frame case / base / C / dontcare, per mob pose / facing / opacity /
    onscreen / vis / cover {s, e, p, u} / layer / box). `make.py RUN --n 500 --seed 1 --out runs/synth/ant4_500`
    (~2 min, 0.6 GB, + sheet.png = one frame per case), `before.py OUT` (today's Perceiver per frame: fresh
    tracker, scene camera started at C, 2 ticks 0.05 s apart; 61 s), `label_eval.py OUT --labels synth.json
    --tracks before.jsonl --synth` (+ recall per case / opacity / on-screen / visible share, "seen" = sighted on
    that frame, the ghost test). pytest set: tests/fixtures/synth_ant4 (seed 7, 40 frames, stored as the window
    around the mobs, 4.7 MB; tests/test_synth.py: clear mobs 1:1 with the sprite, the fade opacity from the
    regression slope within 0.12, label_eval scores the truth 100 % / 0 false).
    **"Before" on synthetic (HEAD detector + tracker, mob score 0.70, runs/synth/ant4_500, 500 frames, 786 mobs):**
    found 67.4 % (not dying 62.5 %), wrong type 0, **false tracks 0, ghost test 0 on 50 mob-free frames** (half
    with damage digits / our character over bare scenery; not counted: unsure 254 = real mobs kept in our blob,
    dontcare 4). Recall per case (synthetic | labels): clear 100 | 94.0, scenery 93.8 | 90.2, dying 100 (seen, as
    die poses by the near search) | 90.2, hit 100 | 81.8, fade 71.4 | 51.1, ui 40.7 | 66.7, player 31.8 | 75.8,
    effect 31.5 | 86.4, edge 14.0 | 71.7. Fade by opacity: 0.20-0.35 8.7 %, 0.35-0.50 71.9 %, >= 0.5 100 %. Edge
    by on-screen share: 0.3-0.5 0 %, 0.5-0.6 12.5 %, 0.6-0.7 42.9 % (the new-track rule: 60 % on screen, < 60 %
    needs 0.70). By visible share: < 0.5 0 of 111, 0.5-0.7 18 %, 0.7-0.9 85 %, >= 0.9 92.6 %. Why lower than the
    labels on effect / player / edge: the labelled ones are mostly mobs the tracker already followed (it holds a
    track through cover), the synthetic ones are first sightings - the honest number for "can the frame show it";
    synthetic covers are also heavier (visible share p50: effect 0.62, player 0.61, ui 0.60, edge 0.50). Takeaway for 3.2: the misses are all "part of the body is
    something else" (cover, opacity, edge) - exactly the per-pixel fit's job; no ghost to fix on this map.
  - **3.1 DONE (2026-11-16): D in shadow** (nothing reads it; tracking unchanged). `Scene.diff(frame, C, tol, mask)`
    (scene.py) on the frame already uploaded: |frame - expected(C)| > tol (any channel) on known scenery outside
    hud.ui_mask (the minimap's measured rectangle), erode 3x3 + dilate 13x13 as max pools on the GPU (cv2's borders)
    -> the blob mask back (1 MB, 0.15 ms); `scene.patches` = cv2 connected components, >= 60 px -> [x, y, w, h, area]
    biggest first, on a reader thread while the tracker runs. Exact connected components ON the GPU (torch label
    propagation + pointer jumping) were measured: 12 ms p50 / 31 p90 -> no. Perceiver: only on ticks where the scene
    camera was found (config `perception.scene_diff`, tolerance = scene_tol); parts `diff` (main thread) + `patches`
    (the thread's own ms). FrameFacts v2 `patches` (None = no D this tick; v1 records still read), in ticks.jsonl
    and in the replay's jsonl. Exactness: GPU blobs = tools/perc/labels/patches.py's rule on 80 / 80 labelled frames
    and on all 40 fixture frames (test).
    Measured (`tools/perc/dcheck.py synth OUT | labels RUN | clips`; IN = one patch box holds >= 90 % of the mob's
    body box (on screen, outside the UI), TOUCHED = any patch box overlaps it):
    - **synthetic (runs/synth/ant4_500, 783 mobs): touched 100 % in every case / visible-share / opacity bin; in
      99.2 %** (clear / dying / effect / fade / hit / player / scenery 100 %, ui 98.2, edge 91.2: the 6 not "in" =
      5 edge + 1 ui mobs whose box is mostly transparent sprite margin beyond the patch, all touched). Opacity
      0.0-0.3: 16 of 16 in. **Mob-free frames (50): 0 patches away from our blob / the UI / the pasted distractors.**
      Patches per frame p50 4, max 7. (make.py now records the distractors' boxes: synth.json "distractors"; frames
      and every other field regenerated bit-identical, ant4_500 + the fixture.)
    - **labels (012059_1, 300 frames, 1453 judged mobs): touched 99.5 %, in 93.7 %**; per class in / touched: clear
      96.7 / 99.8, player 92.8 / 99.6, effect 94.6 / 100, fade 80.8 / 97.6, dying 78.4 / 100, ui 86.6 / 100, edge 77.4
      / 98.1, scenery 95.9 / 98.0, hit 93.9 / 97.0. The body box here = the type's stand frame at the labelled feet
      (pose / feet approximate: most "not in" are that). The 6 untouched, looked at (frame | D picture): 2 under the
      UI strip (feet y 690 / 728: no world pixel), 3 fade-ins with D max 1 on their spot (nothing drawn yet: n1440 x2,
      n9081), 1 clear Zombie at n6060 (400, 385) with nothing there and a mob ~70 px above (a label to re-check).
    - **gate clips (working-tree replays): patches per frame p50 7-14, p90 11-18, max 27; a patch's box area p50
      1.9-4.2 k px, p90 8.7-15.8 k; all boxes of a frame p50 31-91 k px, p90 50-127 k (3-13 % of the play area)** =
      the fit's work in 3.2. D on every frame of the 6 native clips, never on the FHD clip (no scene camera).
    - **cost, bench A/B in the same state (game up, Ultimate Performance, 3 rounds): D off tick p50 19.8-20.1 / p90
      22.5-23.4, D on 22.7-23.0 / 25.3-25.8 -> D = +2.8 ms p50** (diff 1.75 on the main thread = expected() +
      compare + pools + the mask back; connected components 1.3 on the thread; world +0.8 beside it). The machine
      read 1.6 ms above the 18.4 baseline with D off today; pytest's line: 22.3 ms (D on). Gate "bench <= 18.4 + D's
      cost": met on the A/B. In the replays (no game timing) diff 2.8-4.3 ms, components 2.4-2.5. expected() is most
      of `diff` and 3.2 replaces it with the per-layer planes: not optimized (rule).
    - **full gate: the same real / weak counts, sighted, surface, tag and camera on all 7 clips; verdict CHANGED
      only from ant4 3804 / 3808 = 99.89 % (the working tree's replay had 3-4 more real track-frames). Replayed
      that clip again with D off and D on: 3805 / 3805 both ways, identical -> GPU noise of that replay.**
    Tests: tests/test_scene_diff.py (2; skipped without assets/scene/10005063): GPU blobs = the label tool's rule
    on all 40 fixture frames; every fixture mob in a patch, mob-free frames only at dontcare / distractors.
  - **3.2 proposal (the fit) - OK'd by the user 2026-11-16:**
    (1) Planes (scene.py, at load): per foothold layer L used by the map, BEHIND_L = backs + tiles / objects of
    layers <= L, FRONT_L = tiles / objects of layers > L + front backs, as premultiplied colour + alpha (fp16, like
    _compose); front over behind = today's expected() (test). Ant Tunnel IV: 1 layer -> 2 planes.
    (2) Model per pixel for a pose (sprite colour s, alpha a) at feet p with opacity o:
    I = F + (1 - A) * (B + o * a * (s - B)). Where A < ~0.98: I' = (I - F) / (1 - A), so I' - B = o * a * (s - B):
    o* in closed form (least squares over the sprite's pixels, clamped 0..1) + the residual. All sums expand into
    correlations of the sprite (a, a*s, a*s^2) with fixed images of the window (I', B, I'*B, B^2): exact, no FFT.
    (3) Per-pixel labels at the best few (pose, p): SEEN (residual <= t), COVERED (front plane opaque, UI, or
    neither sprite nor B: something drawn over it - effects, players), ABSENT (the pixel is B where the sprite is
    opaque and differs from B). A mob = SEEN share >= x and ABSENT share <= y; x, y, t fitted on synth, checked on
    labels.
    (4) Windows: D patches (every type x pose x facing of the map; feet y only on footholds crossing the window,
    +-2 px - flyers: free y) + track predictions (voted type + die poses). Cost: positions ~ window widths x ~3 rows,
    not area: clips' p90 ~127 k px of boxes -> ~2 k x positions x 3 y x 46 poses x ~3 k px ~ 0.8 G MAC as batched
    matmuls (target <= 5 ms p90; flyer maps are the risk).
    (5) Deliverables: the planes + test; perception/fit.py (not wired: 3.3 runs it in shadow); tools/perc/fit/
    (offline: thresholds on synth, report on labels). Gate: synth recall >= 99 % per case, 0 false mobs on the 50
    mob-free frames and on Dangerous Steam's ghost spots, every label class >= today's (3.0a's "before"), ms.
  - **3.2 IN PROGRESS (2026-11-16): accuracy gate met on synth + steam, SPEED NOT - stopped for the user's call.**
    - DONE planes: `assets scene` writes `layers/behind_L.png` + `front_L.png` per foothold layer (rebuilt the 5
      clean maps; scene.png bit-identical); `Scene.split(C, L)` -> B, known_B, F, A; expected() refactored onto
      `_backs` / `_anim` (same output). tests/test_scene_layers.py: F + (1 - A) B = expected() within 1.5 levels
      (two rounded uint8 canvases; kept uint8, fp16 of them = the same numbers). Line 1 / Transfer: 8-10 planes, ~250 MB.
    - `perception/fit.py` (not wired; docstring = the method): positions (ground on footholds +-2; jump poses /
      flyers free y but only where a D blob's lower or upper edge meets the pose's lowest / highest row), D-pruned
      (core-box share of D among valid pixels >= 0.3, integral images), stage 1 = the plan's exact Srq / Sqq (+ Srr)
      by gather + fp16 matmul (cudnn's 75x72-kernel conv: ~3 TMAC/s, 220 ms -> dropped), candidates per window and
      type = best 24 (+4 / 4000 px) by gain + best 12 by explained fraction (faint / covered mobs), <= 6 per 6 px;
      stage 2 per pixel, o = mode of per-pixel ratios; greedy pick. UI: minimap + keycaps masked (unmasked keycaps
      broke stage 1's ranking), the chat rect (630-700) is world at native: unmasked in V and in the tool's D.
    - tools/perc/fit/run.py (synth | labels [--tracks] | ghosts RUN --replay HEAD.jsonl --live), sweep.py (grid /
      score / ghosts; --r X Y match radius; label_eval.py got --r too). Loose runs in RUN/fit/*.jsonl.
    - **synth ant4_500 (rule seen >= 0.03, >= 60 px, absent <= 0.1): 99.5 % (782 / 786), 0 false (0 on the 50
      mob-free frames), wrong type 1**; per case clear / fade / dying / hit / scenery / ui / edge 100 %, player 98.2,
      effect 97.8 (misses: 4 mobs 31-40 % visible, ranked 16th-49th in their window, or seen 82 px under
      semi-transparent digits). sweep: any rule from 0.03-0.08 / 10-200 px / 0.1-0.3 gives 0 false. (sweep's
      dontcare now reaches 80 px below a box: the base frames' unerased real mobs under the chat / HUD.)
    - **Dangerous Steam ghost spots (live run's 85 weak tracks, 266 sightings on saved frames): a fit mob at 2 =
      two REAL Zombie Mushrooms behind a steam geyser (looked at: 1548 px exact); 0 at the 264 scenery spots.**
    - labels 012059_1 (per frame, no memory; before = the tracker WITH memory), r 25 | r 40/30: found 92.0 | 93.3 %
      (before 86.2 | 86.9); clear 96.3 (94.0), fade 91.7 (51.1), ui 80.6 (66.7), edge 93.3 (71.7), scenery 96.1
      (90.2), hit 84.8 (81.8), dying 90.2 (90.2), player 77.5 (75.8), **effect 76.3 (86.4: below - the tracker
      coasts through effects; track windows (3.3) not tried yet: `run.py labels --tracks replay/before.jsonl`)**.
      false 236 (die 54): sampled ones are mostly label offsets of 25-60 px / unlabelled real mobs - unjudged.
    - **SPEED (the blocker): fit ms p50 / p90 - synth 62 / 85, labels frames 116 / 154 (16 windows, 34 k kept
      positions), Dangerous Steam 200 / 279 (Stirge flyers: 867 k positions)** vs the target 5 p90. Profile
      (labels frames): stage 1 gathers 49, Python glue ~45, stage 2 11, positions 11, images 5. s1_step=2 (stage-1
      sums on every 2nd row / column; an approximation, stage 2 stays exact): stage 1 49 -> 21 ms, synth 99.5 %.
      No cupy / triton / nvcc in the venv (a custom kernel = an install: the user's call).
      Options put to the user: (a) s1_step 2; (b) GPU-side selection (kill the Python glue); (c) skip thin
      windows (chat line strips, tags); (d) a custom CUDA kernel (install); (e) track windows first, D windows only
      where no track explains the blob (3.3 design); (f) a looser ms target for the fit.
  - **3.2 speed review (2026-11-17, Fable max; PLAN-fit-speed.md, OK'd by the user the same day).** The user's
    answers that day: label matching at 40 / 30 px for both sides OK; the chat box is kept minimized (memory
    chat-minimized). Speed options (b) + (c) + (e) were OK'd, then the user asked for a review first - its result:
    - they cannot reach the target: the cost is the QUESTION stage 1 asks (every feet position x every pose x 54 k
      values; 34 k positions a real frame, 870 k with flyers), estimated 25-40 ms after (b) + (c) + (e).
    - **Measured (E9, tools/perc/redesign/): native frames show sprite colours EXACTLY** (difference 0 on 98.57 % of
      827 k opaque pixels, the rest covered); palettes are tiny (Horny 77 colours, Zombie 134, Stirge 14) and
      sprites dithered (~1350-1900 non-flat 2x2 blocks per pose); real fades are exact (residual 0 on 90 %, one o
      per mob; respawn waves fade in together); **the blue "hit" mobs are FROZEN mobs = sprite x (B 255, G 168, R
      10) / 255 exactly** (the LS fit accepts them at "seen 17 %" by their black outline).
    - **Proposed search = voting:** palette id per pixel (LUT) -> 2x2 id blocks = features -> a table says which
      (pose, feet) cells a feature allows -> votes -> exclusive votes (a feature counts for its best cell) -> ~4-7
      cells a frame -> the existing stage 2 + pick. Fades: un-blend the residue at the alpha that makes its pixel
      pairs sprite colour pairs, then the same vote. Tints: more palette colours. No windows / footholds / air
      case; the opaque vote needs no scene.
    - **Prototype numbers (exp_vote.py candidates -> today's stage 2 + pick, nothing tuned):** synth 99.5 %, 0
      false, every opaque case 100 % (player / effect were 98.2 / 97.8), fade 96.2 (alpha not refined); labels at
      40 / 30: 94.3 % (LS fit 93.3, before 86.9), clear 97.5, player 90.7 (82.8), ui 87.5 (80.6), scenery 98.0,
      edge 96.7; below the LS fit until built: fade 82.7 (93.2), dying 90.2 (93.9), hit 78.8 (84.8: frozen).
      Candidate search 1.7-3.8 ms p50 whole frame (2.1-2.3 on Line 1 / Steam / Transfer), stage-2 candidates 4-7
      (max 27) instead of ~380-720. Other maps vs today's well-sighted tracks: Bubbling 91.9 %, Stirge 94.7-98.0 %.
    - The plan: 2 Opus sessions (S1-S3 the vote + fit on votes + tools; S4-S6 fades, tints, other maps, close 3.2),
      gates and prompts inside. Not built: anything in maplebrain/ (fit.py is still the LS fit of 7744b1d).
  - **3.2 Session 1 (2026-11-17, PLAN-fit-speed.md S1-S3): DONE; the labels gate as written FAILS - the user's call.**
    All ms pinned to the performance cores (procperf; run.py does it now: unpinned from the background the vote read
    ~3 ms instead of 1.5), game up, expected() not counted (D's; 1.8 / 2.3 ms).
    - S1 `perception/vote.py` (`load_poses` follows `_inlink` / mob `link` placeholders; `Voter.ids` / `cells`):
      cells IDENTICAL to E9 on 300 / 300 labels frames. Ant Tunnel IV: 46 poses, 198 colours, int32 mixed-radix keys,
      75.5 k entries / 19.9 k keys; features with D's raw mask (|I - exp| > 4 or unknown) p50 16.7 k (all pixels 71.7
      k); 3 syncs; run lengths by sort + index_add (cummax / cummin were 0.6 ms). **Vote 1.53 / 2.12 ms p50 / p90 on
      the labels frames (gate 2.5 p90: met).** tests/test_vote.py: every opaque fixture mob's cell (or its identical-
      picture alias) >= 24 exclusive votes, no scene.
    - S2 `perception/fit.py` rewritten: candidates = cells >= cand_votes -> stage 2 (B = expected, valid = known & ui &
      the mob layer's front alpha < 0.5 (+ front backs' cover); layer = nearest foothold at / below the feet, flyers
      the lowest spawn layer) -> pick. LS stage 1, positions, windows, s1_step / prune / top / near / margin / fh_dy
      deleted. Stage 2's ~60 GPU ops run as CUDA graphs (buckets 8 / 16 / 32 / 64 candidates, padded): 1.5 -> 0.56 ms
      p50, mobs identical to eager on 300 / 300 frames.
    - S3 tools/perc/fit/run.py (no windows, `clip` mode for timing, --loose seen 0.02 / cand_votes 8) + sweep.py
      (cand_votes in the rule / grid). **Re-fit: seen >= 0.03 / >= 60 px / absent <= 0.1 (as before) + cand_votes 16
      (the plan said 24: on synth 24 loses n446, a Horny Mushroom 39.5 % visible under an effect - D's mask drops its
      pixels equal to the scene, 25 -> 16 votes; 12-48 all 0 false).**
    - **synth ant4_500: every opaque case 100 %** (clear / dying / hit / scenery / ui / edge / player / effect; LS:
      player 98.2, effect 97.8), **0 false, 0 on the mob-free frames**, wrong type 0; fade 0 of 105 (no fade path
      until S4) -> all 86.6 %.
    - **Dangerous Steam ghost spots: 0 at the 264 scenery spots**; 2 = the two real Zombie Mushrooms behind the geyser
      (1548 px exact), as the LS fit.
    - **fit ms p50 / p90: labels frames 2.60 / 3.21 (gate 4: met)** [vote 1.66 / 2.19, stage 2 0.56 / 0.80, pick 0.25 /
      0.43; candidates 6 / 14], synth 2.43 / 3.10, Dangerous Steam whole clip (930 frames, flyers) 2.64 / 3.41, its
      ghost frames 2.63 / 3.15. LS fit re-run on the labels frames: 119 / 160.
    - **labels at 40 / 30 px, vote vs LS (7744b1d re-run with the same rule; RUN/fit/labels_ls.jsonl):** all 82.0 vs
      93.8; clear 92.6 / 96.8, player 80.2 / 85.0, effect 84.2 / 81.4, ui 75.0 / 84.7, edge 85.0 / 96.7, scenery 90.2 /
      96.1, hit 72.7 / 84.8, dying 56.1 / 93.9, fade 1.5 / 93.2 -> **"non-fade classes >= the LS column" FAILS.**
      Why: **191 of the 1547 labelled mobs are FADING** (E9 finds them only by a fade cell: respawn waves at alpha
      156-246, labelled clear / player / ui / edge - by eye a 0.98 mob is clear); the LS fit's opacity search takes
      them, the opaque vote by design not (S4). Misses of the non-fade classes: fade cell 93, no cell on either path
      62, D's mask 0, stage 2 rejected 2. **On the 1356 NOT fading: all 93.5 vs 93.3; clear 97.4 / 96.7, player 89.7 /
      84.2, effect 86.1 / 80.9, ui 85.7 / 85.7, edge 96.2 / 96.2, scenery 97.9 / 97.9, hit 77.4 / 83.9 (= 2 FROZEN
      mobs the LS fit takes by the outline at seen 0.16 / 0.17: S5), dying 85.2 / 92.6 (die frames fade: S4).**
      False (unjudged labels): vote 121, LS 436.
    - pytest green (+ tests/test_vote.py); bot speed 21.8 ms (p90 25.2; baseline 18.4 - the D-on state of 3.1, which
      read 22.3; no live code changed: nothing live imports vote.py / fit.py).
    - ACCEPTED by the user 2026-11-17 ("yes"): the labels gate on the not-fading subset for Session 1; was asked: accept it on the not-fading subset for Session 1 (the full classes are S4 /
      S5's gate), or another call. The comparison: `tools/perc/fit/subset.py` (E9 fade cells cached in
      RUN/fit/fading_e9.json; the LS rows from 7744b1d's fit.py + run.py via git show).
  - **3.2 Session 2, S4 fades (2026-11-17): DONE (b39503a). ACCEPTED by the user the same day: (A) one alpha per
    cell, no cap a frame + the 1 / o tolerance replace "at most 2 alphas a frame"; (B) the fade pass stays at ~1.7 ms
    p50 (no CUDA graphs, no spot restriction): the gate is the whole fit <= 5 ms p90 incl. fades (S6). NEXT = S5.**
    All ms pinned, game up, expected() not counted (D's).
    - **Design point (c) "at most 2 alphas a frame" is wrong on synth:** 34 of the 50 synth fade frames hold 2-3
      fading mobs at different opacities; 18 of the 105 fading mobs are beyond their frame's top 2 alphas -> ceiling
      82.9 % (measured 77.1 % with (c)). Built instead (PROPOSED): ONE alpha per 48 px cell (its own refined o; a
      cell without one takes its 3x3 neighbourhood's best), no cap a frame; the residue un-blended at its cell's
      alpha goes into the SAME id picture as the opaque ids -> one vote (`Voter.fade`, fit.py `me` = our body box
      from obs.me, kept out). Constant cost however many fades are on screen.
    - **The +-2-level un-blend misses faint fades** (o ~0.1-0.27, |I - B| max 32-67: rounding x 1 / o, and step 3
      is coarse at low alpha): labels fade 87.2 / dying 89.0 / edge 95.0 with it; the 9 mobs the LS fit has and the
      vote didn't were all such (E9 misses them too). Fix (tuning of the plan's "+-2"): LUTs at +-2 / 3 / 4 / 6
      levels, picked by o (need 1.5 + 0.5 / o; `Voter.FADE_TOLS`), indexed b + 258 g + 258^2 r with channels clamped
      to -1..256 (the range check is the table's border); 4 x 34 MB GPU.
    - **Gates now:** synth ant4_500 **786 / 786 = 100 %, fade 105 / 105 (o < 0.3: 16 / 16, o >= 0.3: 89 / 89), 0
      false, 0 on the mob-free frames**, wrong type 0; labels at 40 / 30, FULL classes, vote vs LS: all **95.2** /
      93.8, clear 97.6 / 96.8, player 90.3 / 85.0, effect 86.4 / 81.4, ui 87.5 / 84.7, edge **96.7** / 96.7,
      scenery 98.0 / 96.1, **dying 93.9 / 93.9, fade 93.2 / 93.2** (gates met), hit 78.8 / 84.8 (frozen = S5); false
      (unjudged labels) 156 / 436. Dangerous Steam ghost spots: 0 at the 264 scenery spots (2 = the real Zombies
      behind the geyser, as before).
    - **ms: fade pass 1.65 / 1.86 p50 / p90 (synced, labels frames; gate <= 1 / <= 3: p50 MISSED)** = residue 0.15
      + pairs 0.25 + alpha search 0.86 + un-blend 0.38. Launch-bound (~60 small ops at ~15 us; the fused
      un-blend / integer key / cached grids moved it 1.95 -> 1.65 only). Residue on these frames p50 53 k px,
      strong pairs (quarter) p50 4.1 k / p90 12 k. Whole fit incl. fades: labels 4.12 / 4.63, synth 3.99 / 4.87,
      Dangerous Steam clip (930 frames) 4.06 / 4.81 (S6's 5 ms p90: met so far). Plan lever 1 (restrict to dying
      tracks / spawn points) cuts pairs, not launches, and synth draws fades anywhere (its gate would need new synth).
      Options put to the user: (A) CUDA graphs for the alpha search + un-blend (bucketed by pairs / residue, as
      stage 2; est. ~1.0-1.2 ms), (B) accept ~1.7 ms (the fit stays <= 5 ms p90), (C) lever 1 anyway.
    - Tools: run.py passes `me` (ticks.jsonl obs.me; synth: the base frame's), prints fade ms / pairs; `--set
      fade_report=1` lists the cells' alphas; `Voter.prof` = synced per-part ms (fade_ms).
    - pytest green; bot speed 21.1 ms (p90 24.0; Session 1 read 21.8; nothing live imports vote.py / fit.py).
  - **3.2 Session 2, S5 tints (2026-11-17): DONE, every gate met.** All ms pinned, game up, expected() not counted.
    - **Rounding measured** (exp_tint.py now prints it): frame = round(s m / 255) per channel, m = (B 255, G 168, R 10),
      on 8299 / 8299 opaque pixels of the 3 measured mobs (floor 81-93 %, >> 8 67-87 %). `vote.TINTS` + `vote.tinted`.
    - **Built as the plan says:** tinted palette colours = extra LUT entries of the SAME ids. The tint merges colours
      (R x 10 / 255): Ant Tunnel IV 198 -> 158 (40 groups of 2, 38 % of the opaque pixels), Line 1 9 groups,
      Stirge none; a merged colour maps to the group's most frequent id (a block of such pixels may key wrong; a
      frozen mob still gets 800-1700 exclusive votes). Stage 2 tries every candidate with the plain AND the tinted
      sprite, the variant with the most SEEN stays -> `FitMob.tint` ("" / "frozen"); `FitConfig.tints`.
    - **labels at 40 / 30, FULL classes, vote vs LS:** all 95.6 / 93.8, clear 97.6 / 96.8, player 90.3 / 85.0,
      **effect 88.7** / 81.4 (gate 88.7), ui 87.5 / 84.7, edge 96.7 / 96.7, scenery 98.0 / 96.1, **hit 90.9** / 84.8
      (gate 84.8), dying 93.9 / 93.9, fade 93.2 / 93.2; false (unjudged) 158 (S4 156), wrong type 16. 8 frozen mobs
      found (seen 0.91-1.0), the 3 measured ones among them, feet within 1 px.
    - synth ant4_500 786 / 786, 0 false, 0 on the mob-free frames; Dangerous Steam ghost spots 0 at the 264 scenery
      spots (2 = the real Zombies behind the geyser).
    - **ms p50 / p90: labels fit 4.26 / 4.78** (S4 4.12 / 4.63; stage 2 0.65 / 0.89 was 0.56 / 0.80: twice the
      candidates), synth 4.13 / 4.68, steam ghost frames 4.27 / 4.85.
    - **Unknown tints are logged, not guessed:** `tools/perc/fit/tintlog.py` (`run.py ... --tint-log`): residue
      blobs no fit mob explains whose silhouette matches a pose (IoU >= 0.6) -> crop + row (colour-map share, per-
      channel a / b). Check with the tint OFF: 4 of the 8 frozen mobs logged with the exact multiplier (1.00 / 0.659
      / 0.039), 0 of the other 361 blobs look like a colour map (share p90 0.25: players, effects, covered mobs); the
      other 4 merged with neighbours (wrong alignment) or were taken plain at seen 0.13. Tint ON: 0 unknown tints
      on the 297 frames.
    - Tests: test_vote.py (rounding; every pose frozen on a blank frame gets its cell), tests/test_fit.py (S6).
      pytest green; bot speed 23.5 ms (p90 26.4) - WRONG STATE: a stale tool run of mine was still running beside it
      (found later in S6); clean re-run 20.1 ms (p90 23.0).
  - **3.2 Session 2, S6 (2026-11-17): STOPPED at the ms gate - the user's call.** All ms pinned, game up, clean
    state (no other job), expected() not counted (D's).
    - **FIXED (as the plan says, "flyers: their spawn layers"): a flyer was always put on the LOWEST of its spawn
      layers**, so a Stirge flying on a higher layer had all its pixels under that layer's front plane (Transfer
      Area: spawns on layers 5 / 2 / 4, the bricks of layer 5 in front of layer 2; frame 126: 312 votes, SEEN 0 on
      layers 1-4, 645 / 645 on layer 5). Now every spawn layer is a stage-2 variant (with the tints); per cell the
      most SEEN wins, ties -> the lowest layer (SEEN only grows with the layer: this = the lowest layer that leaves
      every matching pixel uncovered). Steam ghost spots still 0 (2 = the real Zombies); labels / synth unchanged.
    - **Fit vs today's well-sighted tracks** (gate replays fp_08bcbe1bd1_*, live / dying, sighted, score >= 0.9;
      `tools/perc/fit/tracks.py`): same type within 20 px | any type:
          ant4 96.1 | 99.9 %   ant4b 96.8 | 99.8   steam 98.2 | 99.7 (was 91.6 before the flyer fix)
          line1 (Bubbling) 99.9 | 99.9   transfer 99.3 | 99.3 (was 93.8)   darkcave 100 | 100      -> gate 95 % MET
      **"Another type there" = the TRACKER's type wrong** in every one looked at (4 / 4: a blue spiky cap tracked as
      Zombie, the game's own "Zombie Mushroom" label over a track typed Horny, a Horny tracked as Stirge with anim
      "move"; steam 1668: the fit has both the Horny and the Stirge the track mixed up).
    - **20 misses by eye** (sheets RUN/fit/misses_clip_<clip>[_other]/): tracker type wrong 6; UI mask 4 (the tool's
      STATIC ui: `UI_RECTS`' top-right rect 1140-1366 x 45-160 masks world where no buff icon is drawn - steam 456,
      transfer 1290 / 1383 (that one has an icon) - and the default minimap rect instead of the measured one -
      transfer 150); flyers over ANIMATED scenery (unknown pixels -> not valid -> SEEN 0: steam 558 / 879 / 993,
      1635 likely) 4; fades the fade path missed 4 (ant4b 6759 at o 0.955, 6873, transfer 687 / 690); dying tracks
      with nothing / a splash under our body box 2 (line1); two overlapping Hornies under name labels beside us 1;
      flyer layer (fixed) 2.
    - **ms p50 / p90 per gate clip (every frame with a scene camera) - GATE <= 5 p90 FAILS on 4 of 6:**
          ant4 4.60 / 5.47   ant4b 4.36 / 5.16   steam 4.25 / 5.13   line1 4.46 / 5.37   transfer 3.86 / 4.76
          darkcave 4.17 / 4.64   (labels frames 4.14-4.26 / 4.78-5.06 run to run; synth 4.13 / 4.68)
      parts p90 on ant4: vote 2.34, fade 2.27, stage 2 1.13, pick 0.43 (candidates p90 15, features p90 25.7 k).
      Levers: (A) CUDA graphs for the fade pass (S4's option, est. -0.6..0.8 ms p90); (B) stage 2's variants: a tint
      flag from the vote instead of trying every candidate tinted (-0.2), flyer layers in one pass; (C) accept ~5.5.
    - Thresholds by sweep (synth loose): 100 % / 0 false on seen 0.03 x min_seen 10-60 x absent 0.1-0.2 x
      cand_votes 12-16: the rule stays.
    - tests/test_fit.py (fixture recall 100 %, 0 false, mob-free clean, clear mobs' pose + feet exact; a frozen mob
      of every 3rd pose found with tint "frozen", pose + feet exact). Dead LS code: none left in the fit;
      `Scene.split` (+ the behind_L planes it reads) is used only by tests/test_scene_layers.py now - scene.py is a
      live module, left for 3.3 to decide.
    - **The user's call 2026-11-17: the ms ACCEPTED as is ("note option A for later if needed, and proceed with
      plan"). 3.2 CLOSED.** Context given: today's bench 20.1 ms (~50 fps, no fit); estimated 3.3 (both matchers)
      ~24.5 ms ~41 fps; 3.4 (the fit replaces search + refine 9.7 + find_near 6.3 p50 / ~20 p90) ~9-11 ms p50 =
      ~90-110 fps uncapped - the 60 fps cap is reached with the fade pass as is.
    - **TODO LATER (only if needed): option A = CUDA graphs for the fade pass** (Voter.fade; bucketed by pairs /
      residue like stage 2's graphs; est. 1.65 -> ~1.0-1.2 ms p50, -0.6..0.8 ms fit p90). Also open: (B) a tint flag
      from the vote instead of trying every candidate tinted (-0.2 ms).
  - **3.3 DONE (2026-11-17, OK'd by the user the same day): the fit in shadow in the Perceiver - every gate met
    but the speed one sits AT its bound (+5.3 ms p50 vs "+<= ~5") and test_perf fails on the old baseline: the
    re-baseline is the user's call.** Nothing reads the fit; tracker / brain / keys unchanged.
    - Wiring (perceiver.py `_track` -> `_fit`): ONE `Scene.expected()` a tick (`diff(..., ek=)` takes it), the fit after
      `world.update` on `frame_u8` (scene camera found this tick), ui = hud.ui_mask (the measured minimap) with
      `hud.CHAT_WORLD` (285-850 x 630-700) as world, `me` = the tag-based body box (run.py's me_box); parts `fit` +
      `hints`. `Fitter` built in runner._load_map beside the scene (config `perception.fit`, default on) + `warm()`
      (CUDA graphs + one vote): Fitter 0.12-0.18 s + warm 0.02-0.06 s on the 4 clean maps (scene load 0.28-0.51 s)
      -> no thread. Log line `fit in shadow: N poses, built in X s`.
    - FrameFacts v3: `fit` [FitMob dicts] / `fit_ms` / `fit_hints` (None = not run); v1 / v2 still read. The replay
      rows carry them (tools/perc/replay/run.py); `tools/perc/fit/shadow.py` reads a gate replay's own rows.
    - Hints (`Fitter.hints`): each live / hit / hidden / dying mob track with feet within -40..SW+40 x 0..PLAY_H+68
      and no fit mob of its type within 20 px -> one stage-2 batch: every frame of its last anim with its facing (+ die
      poses when dying) x tints x layers; best by SEEN (ties: least ABSENT share); pixels an accepted fit mob explained
      = COVERED. **Detail added (data): an opacity floor `FitConfig.hint_o_min` 0.3** (an extra meta column, 0 for the
      fit = identical fit output): where the frame shows the scene instead of the mob, stage 2's o goes to ~0 and no
      pixel is informative = no ABSENT evidence at all (seen on the synth test before the floor); fades < 0.3 read
      COVERED. Bug found by the gate + fixed: the `taken` lookup sliced out of range for small sprites (Transfer's
      Stirges) past the screen side / below the play area (test with a Stirge-only Fitter fails on the old slice).
    - Decisions of point 5 done: `Scene.split` DROPPED, behind planes no longer loaded (`Scene.layers` = L -> front
      alpha uint8; the build still writes both, tests/test_scene_layers.py composes them from disk + checks the loaded
      alpha); `UI_RECTS`' top-right rect KEPT (until step 5).
    - **Bench A/B (game up, Ultimate Performance, pinned, 3 rounds alternating, nothing else of mine running): fit ON
      26.1 / 26.5 / 26.7 ms p50 (p90 29.3-29.4), OFF (= the D-on state) 21.0 / 21.0 / 21.3 (p90 23.7-24.4) ->
      +5.3 ms p50** = fit 4.6-4.7 + hints 0.6-0.7 (the rest identical: gpu 10.1-10.3, world 7.3-7.5, diff 1.7,
      patches 1.3). pytest: 1092 passed, 1 failed = test_perf (bot speed 26.3 ms, p90 29.0, vs baseline 18.4 + slack
      = 25): NOT re-baselined (the user's call). (The A/B ran before the `taken` fix: CPU slicing of edge tracks only.)
    - **Full gate.py: SAME tracks on all 7 clips** (found 100.0 / 100.0 both ways everywhere, real / weak / sighted /
      surface / tag identical; base HEAD = fp b7430fd18f, made via the stash procedure; work fp 547d442703).
    - **Fit vs the tracker from the replays' own rows** (shadow.py; tracks.py's `well` rule, 20 px): same type | any
      type: ant4 96.1 | 99.9, ant4b 96.8 | 99.8, steam 98.2 | 99.7, line1 99.9 | 99.9, transfer 99.4 | 99.4 (S6 99.3),
      darkcave 100 | 100 = S6 (all >= 95 %). Replay fit ms p50 8.1-9.2 (unpinned, no game timing: not the bench's).
    - **Hints on coasting track-frames (src none, step 4's input)** - the fit FOUND the mob anyway on: live 33-55 %,
      dying 8-20 %; of the rest, one look each read (SEEN / ABSENT / COVERED, the fit's own rule; ABSENT = >= 50 % of
      the informative pixels show the scene):
          live:  ant4 0.4 / 39.7 / 59.9 % (267 looks)   ant4b 0.8 / 52.1 / 47.1 (119)   steam 0 / 43.0 / 57.0 (251)
                 line1 2.5 / 52.9 / 44.6 (121)   transfer 0.4 / 37.5 / 62.1 (224)   darkcave 0 / 100 / 0 (10)
          dying: ant4 0 / 76.6 / 23.4 (201)   ant4b 2.5 / 69.2 / 28.3 (120)   steam 3.0 / 27.3 / 69.7 (33)
                 line1 0 / 75.6 / 24.4 (221)   transfer 4.3 / 76.8 / 18.8 (69)   darkcave 0 / 80 / 20 (5)
      = about half the coasting live tracks show the scene where the tracker predicts them (moved / gone: step 4's
      ABSENT), the other half something else over them; dying ones mostly gone.
    - Tests: tests/test_fit_shadow.py (the rig with fit on vs off on 10 fixture frames: tracks identical, facts fit /
      hints on every frame with a camera, sighted tracks found), test_fit.py hints test (found -> no look; SEEN /
      COVERED / ABSENT cases; edge tracks), test_facts.py v3 round trip.
  - **3.4 DONE offline 2026-11-17 (the switch on clean maps) - every gate met; open: the user's live check (proposed
    in the session's report) and the user's word on line1's track COUNT (below).**
    - Pet check first (3.3 replays, 6 native clips): no pet tracks exist (`kind="pet"` is never set since the pet
      code went 11-03); 0 tracks living near us except ant4 #39 = a real Zombie fighting us; the Snail pet (out in
      ant4 / ant4b / line1) gets no fit mob in the sampled crops; the fit's extra mobs near us = real mobs under our
      body / effects / digits (hit / die / stand poses, seen 0.07-0.46). Nothing built for it.
    - Built: config `perception.fit_tracks` (default on; off = 3.3's shadow). Perceiver: `observe` skips the old
      search when the scene camera held LAST tick; `_track`: camera found THIS tick -> `_fit_mobs` before the
      tracker, each FitMob -> `Fitter.hit` (gpu_sprites.Hit, the pose's box, score 1.0), `f.hits` = [], world.update
      gets `look` = `Perceiver._look` -> `Fitter.look` (one stage-2 look per unseen track at its predicted feet;
      `Fitter.seen` = the fit's own rule -> a Hit there, else None; rows -> `fit_hints`; part `hints`); camera lost
      this tick -> the old search runs late, find_near + probes whole. world.update(look=): no probes (cover +
      edge), no edge-ghost score rule (`new_onscreen` 60 % for a NEW track stays); `Fitter.hints` (shadow) = `look`
      filtered. **Detail added (data): a die-pose sighting no track claims starts no track** (the old search had
      live poses only, probes skip die poses; the fit path made 11 tracks born "live" in a die pose, 16 of ~19 k
      track-frames; the fallback path can't reach the rule). Tests: tests/test_world_look.py (2),
      test_fit_shadow.py (+ the fit-path test; the shadow test runs with fit_tracks off).
    - **Bench A/B (game up, Ultimate Performance, pinned, 3 rounds alternating, nothing else of mine running): new
      13.4 / 13.7 / 13.3 ms p50 (p90 14.7 / 15.2 / 14.3) vs old path (`--no-fit`) 20.1 / 21.7 / 29.2 (round 3 =
      machine noise) vs 3.3's shadow (`--no-fit-tracks`) 25.9 / 25.4 / 25.6.** New parts p50: fit 6.3-6.5 (4.5 in
      shadow: it now runs right after D's queued GPU work + beside the reader threads), diff 2.2-2.4, scene 1.6
      (the wait for our tag + grey thread, hidden behind the old 9.8 ms search before), patches 1.4 (thread),
      scenecam 0.9, hints 0.6, world 0.5. pytest: 1096 passed; **bot speed 13.6 ms (p90 15.2), test_perf passes on
      the 18.4 baseline (NOT re-baselined: the user's call; 26 % faster).**
    - **Full gate.py (base HEAD = fp 547d442703, work fp 746dfeb114; VERDICT CHANGED, judged):** real track-frames
      base -> new (sighted share): ant4 3805 -> 4270 (79.6 -> 88.2 %), ant4b 2360 -> 2760 (85.0 -> 90.8), steam 3334
      -> 3533 (86.1 -> 91.8), line1 2279 -> 2443 (81.3 -> 89.0), transfer 2383 -> 2538 (82.4 -> 88.2), darkcave 326
      -> 353 (91.4 -> 95.8); fhd (fallback) identical. Real tracks 127>163, 66>87, 98>131, **64>59**, 46>59, 6>6.
      Weak 0 everywhere = by construction (score 1.0): compare.py's WEAK class can't flag ghosts on this path ->
      `tools/perc/replay/new_tracks.py RUN A B` (every B track A doesn't find on > 50 % of its frames, drawn).
      **Every one of the 97 new-only tracks looked at (sheets RUN/replay/new_fp_746dfeb114_<clip>.png): 0 scenery
      ghosts** - real mobs in fights, under the quickslots (gaps) / behind the minimap edge / behind players,
      respawn waves fading in (ant4 35.2 s: 9 mobs at o 0.17 -> 0.66 in 0.4 s), flyers (feet below the body), and
      tracks the old path typed differently. Steam: no geyser-spot track.
      **line1 64 -> 59 real tracks:** the 13 line1 tracks only the base has are all ones the old near search turned
      "dying" on a live Bubbling (die1 match), coasted, and replaced by a new track; the new path keeps that mob on
      one track (sheet checked). Base real track-frames the new path doesn't find (ant4 15 %, ant4b 8, steam 7, line1
      15, transfer 7, darkcave 2.5): type disagreements (the old tracker's type wrong, S6), coasting frames / dying
      bookkeeping, 20-45 px offsets; base-SIGHTED live frames with nothing in the new replay: ant4 116 = 113 of
      **base #51 = an old-path GHOST on the quickslot keycaps** (a Zombie walked under the quickslots, find_near held
      0.574 on Shift / Ctrl for ~20 s; the new look reads ABSENT) + 2 frames; ant4b 1, line1 4, transfer 7, steam 0.
    - **Labels (012059_1, 300 frames; replay of every saved frame, RUN/replay/fit34b.jsonl, mob score 0.70) vs 3.0a's
      before:** found 86.2 -> **94.2 %** (r 40 / 30: 86.9 -> 95.4); clear 94.0 -> 96.0, player 75.8 -> 88.1, effect
      86.4 -> 96.0, fade 51.1 -> 92.5, dying 90.2 -> 93.9, ui 66.7 -> 88.9, edge 71.7 -> 85.0, scenery 90.2 -> 96.1,
      hit 81.8 -> 90.9 (every class >= before); wrong type 74 -> 41. False tracks 145 -> 216 (acq 5 -> 97, coast 134
      -> 118): the 81 acq at r 40 / 30 all sit on an exact fit mob (n_seen 61-3127); by eye (43 without a label of
      their type near): unlabelled real mobs - behind players, under the minimap / quickslots / tooltips, faint
      respawn fades (o 0.15-0.37), a frozen Zombie, n6060 (3.1's "label to re-check"); the rest label offsets /
      other-type labels 16-113 px away, 8 under the HUD (y > 700). No scenery ghost.
    - Evidence: shadow.py --fp 746dfeb114 (well-sighted vs fit 97.7-100 % same type - partly circular now; coasting
      LIVE track-frames looked at: SEEN 0-0.9 %, ABSENT 26-40 %, COVERED 59-74 %; dying: ABSENT 45-69 %);
      coast_sheet.py ant4 / steam / line1 -> RUN/fit/coasting_<clip>.png (seen there: ant4 #16 knocked back ~100 px,
      the fit sees it, the gate (30 + vmax t) doesn't reach = step 4's knockback model).
    - **Live check 1 (the user, 2026-11-17, `runs/play/20261117_092718_1`, serve --observe --gpu --tracker
      --frames-png, Ant Tunnel IV, 110 s, the user playing): PASSED.** 6380 / 6381 ticks on the fit path (tick 1:
      the old search late), camera exact on all; **tick p50 16 / p90 18 / p99 32 ms, 59.6 fps**; parts p50 fit 6.5,
      diff 2.9, scene 1.7, scenecam 1.1, world 0.5. Replays of its 2123 saved frames, old path (`--old d3bddab`) vs
      new: real track-frames 12078 -> 13682 (+13 %), sighted 82.2 -> 91.6 %; the live tracks = the new replay
      96.9 / 95.8 % both ways (the replay runs at 1/3 rate). 58 new-only tracks looked at (RUN/replay/new_new.png):
      0 ghosts; 10 are respawn waves seen from their FIRST frame (opacity 0.16-0.20, +0.06 a tick; the old path saw
      them at ~0.5) -> live tracks ~0.3 s earlier: whether a spawning mob can be hit = step 4's opacity states.
    - **Live check 2 (`runs/v2/20261117_093228_1`, `serve runs\v2 --brain v2 --mob-score 0.70 --frames`) did NOT
      run 3.4: my proposed command lacked `--gpu --tracker`.** Without `--tracker` (`use_tracks`) the Perceiver
      never takes the scene camera (camera = platforms on 4302 / 4303 ticks), so the old search ran and the fit only
      in shadow - true of EVERY brain v2 hunt since step 2.6 (brain v2 reads obs.mobs either way; it uses none of
      the v1-only parts `--tracker` also switches: sprite_mobs, Track / Untrack). Kept as the "before": 2.2 min, 21
      kills (9.6 / min), bot_presses 59: solid 47 (80 %), stale 10, nothing 2; tick p50 30 / p90 33 ms. Re-run
      with: `serve runs\v2 --brain v2 --mob-score 0.70 --gpu --tracker --frames`.
    - **Live check 3 = the hunt on the fit path (the user, `runs/v2/20261117_094333_1`, `--gpu --tracker
      --frames-png`, 2.6 min, same spot; the user: "absolutely MASSIVE difference in bot behavior, the improvement
      is palpable") vs live check 2 (old path, 2.2 min):** fit path on 9164 / 9165 ticks, camera exact; tick p50 30
      -> 16 ms (33.7 -> 62 fps). Tracker-independent (HUD EXP + key log): the SAME EXP (+1005 vs +1007) with 59 ->
      45 presses: EXP per press 17.0 -> 22.4 (+32 %), presses per whole-mob EXP gain 2.57 -> 1.80; split-EXP gains
      7 -> 0. Tracker-based: stale presses 10 -> 0, nothing 2 -> 1; the brain's swings / kill 2.8 -> 1.7, reach hit
      53 -> 89 %. **NOT up: the kill rate** - EXP / min 460 -> 392, whole-mob EXP gains 10.5 -> 9.7 / min (same
      competition: 2.8 players on screen both runs; ~25 kills each = +-20 % noise). Where the time went: TRAVEL 26
      -> 52 % of the time (34 -> 80 s; trips p50 1.0 -> 2.1 s), LOCAL 56 -> 38 %, ROAM 11 -> 2 %: more mobs seen (live
      on screen 5.8 vs 4.6) = always a target, often on another platform; targets dropped without our kill 62 -> 68
      % (others kill them). The old log's "kills" undercounted (21 vs 30 EXP gains). = the brain's target choice
      (unchanged) is now the limit, not perception; a longer same-channel A/B is needed to call the rate.
  - **3.4 OK'd by the user 2026-11-17 (the switch on clean maps; DONE above).** On ticks where the scene camera is found:
    1. the tracker's sightings come from the fit: each FitMob -> a detector Hit (type, feet, pose, box from the pose),
       score 1.0 (the fit's rule already decided); the whole-screen search + refine (`sprites._all`) skipped; the fit
       runs BEFORE world.update.
    2. `find_near` replaced by the hint look: world.update's `near` callback = Fitter.hints-style looks at the
       tracker's predicted spots; SEEN -> a near sighting, ABSENT / COVERED -> none (the timeouts stay until step 4).
    3. off on that path: the cover probes and the edge-ghost score rule; the fallback path (no camera / unclean map /
       FHD) untouched, per tick. To check first: pet tracks (the fit knows mob poses only).
    4. Gate: full replay judged per clip (real tracks same or more, 0 scenery ghosts among the weak ones), labels
       (label_eval vs 3.0a's before), bench <= 18.4 ms p50 (test_perf then passes on the old baseline), the user's
       live check. Evidence tools: tools/perc/fit/shadow.py, coast_sheet.py (pictures of coasting tracks + the fit).
    - **The 3.3 tick broken down (bench fixture, fit on, pinned, synced timers, p50; tick 25.4):** main thread: gpu 9.8
      = today's whole-screen search (convolutions of every pose 7.3 + refine 1.2 + peaks ~1.3) | world 7.05 = tracker
      6.9 of which `find_near` 6.1 | fit 4.5 = vote 1.65 + fade pass 1.76 + stage 2 0.76 + pick 0.27 | diff 1.7
      (expected() 1.2) | scenecam 0.7 | hints 0.6 | upload 0.3 | hud 0.1 | lie 0 (p90 2.5: a look ~1 tick in 16).
      Hidden on threads: players' tags 6.7, own tag + grey 1.7, HUD 0.2, D's patches 1.3. 3.4 removes gpu 9.8 and
      find_near 6.1 on the fit path -> est. ~10 ms p50 (the players' tags thread, 6.7 ms, may become the wait).
  - **3.3 as PROPOSED (2026-11-17, kept for reference): the fit in shadow in the Perceiver.** Nothing reads it;
    the tracker keeps today's detector; brain / keys unchanged.
    1. Wiring (perceiver.py, where D runs - scene camera found, `scene_diff` on): ONE `expected()` per tick shared by
       D and the fit (`Scene.diff` takes / returns exp + known); `Fitter` built with the Scene at map load (measure
       its build time; a thread if > ~0.5 s); ui = D's mask (the measured minimap) + the chat rect as world (memory
       chat-minimized); `me` = our body box from obs.me; config `perception.fit` (default on).
    2. FrameFacts v3: `fit` = [FitMob dicts] (None = not run this tick) + `fit_ms`; v1 / v2 records still read.
    3. Hints: each live track the fit did not find gets ONE stage-2 look at its predicted feet with its type / last
       pose (+ die poses if dying) -> SEEN / ABSENT / COVERED counts in FrameFacts `fit_hints` (step 4's evidence;
       nothing reads it). Same CUDA-graph buckets.
    4. Measure: bench A/B fit off / on (same state; then the user decides the re-baseline); tick p50 / p90 + the
       fit's part; gate replay of all 7 clips: tracks the SAME (compare.py) + per clip the fit vs the tracker frame
       by frame from the replay's own rows (tools/perc/fit/tracks.py logic: >= 95 % same type, the S6 numbers within
       noise) + hint shares on the tracker's unseen / coasting frames (how many coasting tracks the fit calls ABSENT
       = step 4's input).
    5. Decide at 3.3 (proposals): drop `Scene.split` + stop loading the behind_L planes (only front alpha is used;
       GPU memory on Line 1 / Transfer) - the planes test reads them from disk; `UI_RECTS`' top-right rect (1140-
       1366 x 45-160) masks world where no buff icon is drawn (S6: 3 Stirges) - keep (safe) until step 5's UI work.
    Gate: pytest + the speed line; full gate.py: tracks identical on all 7 clips; fit-vs-tracks per clip as S6; the
    tick +<= ~5 ms p50 over the D-on state (A/B); no live behaviour change. Live: the user's optional short `serve
    --observe` recording to read the fit's ms on live ticks.
- Still open from 2026-11-15: merge `dev` (v3 steps 1-3 + the F9 fix) into `main` (the user merges).

### ROADMAP (agreed 2026-11-15, the user: "lets start with perception improvement (and then data model)")
Main line = the scripted v3 brain, made human by analysis of the user's recordings; a human-vs-bot CLASSIFIER is the
referee that decides whether learned parts are needed. Why: "UPDATE later the same day" + the discussion summary at
the end of this list.
- **Phase 0:** merge `dev` -> `main` (the user). Optional: the 1366x768 window A/B (TODO below).
- **Phases 1a + 1b below are SUPERSEDED by PLAN-perception.md (2026-11-16)**; kept for the reasoning.
- **Phase 1a speed, 16 -> >= 30 fps:** profiling review first (offline on tests/fixtures/perf_ant4 + recorded runs:
  where the ~58 ms tick goes, per part and per line, ranked fixes with expected savings; GPU ~15 ms of it, the rest
  CPU in series) -> S1 CPU parts in threads beside the GPU -> S2 self-tag / camshift / resize on the GPU (GpuNCC
  exists), frame uploaded once -> S3 HUD / LD / minimap at ~4-5 Hz -> S4 tracker re-check at the new fps. Gate:
  bench tick p50 < 33 ms (re-baseline on purpose), tracker replay same or better (rebuild the old-vs-new replay as
  tools/perc/ - it was never committed).
- **Phase 1b accuracy:** A1 mask our body + pet, A2 dying-mob association on the whole-screen path, A6 speech bubbles,
  A3 HP bars, A4 effect-robust scores, A5 hit time per weapon (details in P2 below). Gate: label_eval.py, bot_presses
  solid share 69 % -> >= 85 %, 3-min live check with marked frames.
- **Phase 2 recording data model:** versioned per-tick schema from the v3 World (us: pos, ground/rope/air, facing,
  HP/MP, platform + edge distances, nearest rope dx/dy; N nearest mobs relative + state; goal + task; perception
  quality; frame index) + RAW key events (down/up timestamps, injected flag) + run metadata (map, weapon, attack
  speed, resolution, party, code version). One recorder for bot runs and `serve --observe`; Parquet per run, loader,
  validator; convert the old 27 min where fields allow. Must allow labelling the user's play AFTERWARDS with tasks
  (next mob hit = target, platform arrived on = destination, link used = move). Design together with v3 step 4
  (memory). Gate: round-trip tests, old runs converted, a per-recording sanity report.
- **Phase 3 recordings (the user):** polearm, Ant Tunnel IV, 15-30 min sessions, varied (crowded / quiet, solo /
  party), later 1-2 maps; bot runs of the same setup; ~1-2 h for phase 4; quality check after each session.
- **Phase 4 humanness report + classifier:** per-feature user vs bot with 2-sample tests, ranked (press / hold per
  key, presses per swing, gap rhythm / autocorrelation, reaction in-reach -> press, turns, overlaps, idle gaps,
  breaks). Classifier human vs bot on 1-2 s windows of key events + context: gradient boosting on features, then a
  small GRU on raw events; split BY SESSION; same map / setup on both sides; control = user session A vs B (~50 %
  = the floor). Output: held-out accuracy, features used, most-certain windows drawn as key timelines.
- **Phase 5 loop:** top difference -> rule / sampled distribution / correlated timing process -> sim gate (kills,
  clean kills, stuck unchanged) -> bot run -> classifier again. Plateau above the floor -> learned parts there,
  narrowest first: conditional timing models, then movement BC conditioned on the v3 task (planner + targeting +
  Travel still decide WHAT and WHERE; the model only replaces moves.py's key output), scripted shield + scripted
  brain as DAgger expert. Exit: near the floor, kills / clean kills not worse.
- Alongside: v3 steps 4-6 (memory, Auto, Path), M2 loot / buff.
Discussion summary (2026-11-15): a smart state machine can plausibly fool players, server statistics and simple
timing checks; a dedicated sequence classifier probably still beats it above chance (small per-window gaps add up
over hours - true for BC too); the strongest signals are not behaviour (SendInput's injected flag, the process /
hook / capture: LDs started at `serve --observe` with no keys) and neither approach touches them - no evasion.

**Platform mode live test, 2026-11-15, Ant Tunnel IV, local client (`serve runs\v2 --brain v2 --mob-score 0.70
--frames`) - PASSED ("perfect platform mode test"):**
- `runs/v2/20261115_015200_1` (40 s): marks 364 (y 1560) + 399 (y 1712); moves between them both ways (jump up /
  drop), off the area 2x (on 417, a route crossing) and back after 2-3 s.
- `runs/v2/20261115_015246_2` (3.2 min): marks 168 + 364 + 399; 21 kills by last hit (6.6/min), 3.5 swings / kill,
  962 EXP (18,080/hour); off the area 13x (417 / 373, between the marks), back after 1-8 s every time, the leash
  (36-42 s) never ran out; tick p50 31 ms.
- First try `runs/v2/20261115_013124_1`: only 168 got marked -> **bug, FIXED (uncommitted at writing):** the first
  F9 on a map loads it (17-21 s live: recognition + sprites + GPU warm-up); hotkeys aren't polled meanwhile (a 2nd
  F9 is lost) and the platform was read AFTER the load (where we stood then). Now `_mark_here` grabs the frame at
  the press (`_platform_here(rig, say, frame)`), and a mark taking > 2 s says "an F9 pressed meanwhile was NOT seen
  - press it again". Test: tests/test_runner.py `test_mark_reads_the_platform_from_the_frame_at_the_press...`.
  Usage: on the first F9 per map, stand still until the chirp.

**Direction review, 2026-11-15 (the user brought a proposal from another AI: utility behaviour tree at 15 Hz +
imitation-learning micro policy at 60 Hz with action chunking + "biomechanical" key timing). Outcome: keep v3.**
- Its macro half = what v3 already is: Blackboard = v3/model.py World; utility BT root = Planner + Goals (scored
  terms); survival = Reflexes; anti-stuck = Travel; MemSequence = Task.can_cancel.
- The learned micro layer: declined again (as in sessions 20-21; M5 stays optional, movement only): the tick is ~30-60
  ms (no 60 Hz), one 18.5-min recording of the user (spear, Line 1) vs today's polearm / Ant Tunnel, and it would
  replace per-press combat (the best thing built).
- **The user challenged "the server never sees finger-level timing" - rightly:** movement packets carry per-segment
  durations, attacks carry timing, the server knows reaction times to spawns; the client-side anti-cheat sees every
  key event. Plus: LDs began on `serve --observe` start with no keys sent. So input realism plausibly matters.
- Today only combat gaps use the user's measured deciles (`Humanizer.pick`); everything else is nominal +-25 %
  (triangular) + tempo drift; key overlaps, holds while walking, reaction delays are not modelled or compared.
- **Offered (not answered): humanness report** - tool comparing a bot run's keys.jsonl vs the user's keylog per
  feature (press / hold length per key, attack gaps, reaction from in-reach to first press, overlaps: attack while
  walking, turn while holding the other way, idle gaps, running jumps) with a 2-sample test -> a table of where the
  bot differs; then replace the worst nominal timings with measured distributions (= M4 pulled earlier); record
  1-2 more sessions of the user with the polearm on Ant Tunnel IV.
- Small ideas from the proposal worth taking (logged, not built): softmax + noise on roam / zone choice (a score
  term with a temperature); potion thresholds drifting over a session (Reflexes parameter; today HP 50 % / MP 10 %).
- **UPDATE later the same day (a 2nd proposal: utility AI + GRU behaviour cloning at 30 Hz, relative-geometry state,
  recovery dataset):** the user: "the goal is the knowledge and the software, not the game itself"; mistakes and
  reports are no factor; they will record the data once perception is good and a proper data model stores it. So the
  learned motor layer is now a REAL milestone (not "M5 optional"). Order: perception (speed review first, then
  accuracy) -> recording data model (versioned schema from the v3 World snapshot + goal / task; RAW key events with
  timestamps, not only a 30 Hz held grid; the same schema for bot runs) -> the user records -> humanness report as
  the eval harness -> learned layer conditioned on the v3 task (movement first). Testing a learned policy: seeded
  replayable runs, statistical gates (offline per-key / timing tests vs the user; sim kills, clean kills, stuck,
  falls vs the scripted baseline), a scripted SHIELD that vetoes (no press after a death, progress watchdog ->
  scripted moves) and logs each veto, model probabilities in ticks.jsonl next to the scripted choice, and the
  scripted brain as the DAgger expert in the sim (it labels any state: "what"; the user's data: "how"). Not built:
  no virtual-HID / injected-flag hiding (stays SendInput).

### TODO (later): game window at native 1366x768 (the user, 2026-11-15)
The user plays at FHD now (1920x1080; earlier 2560x1440). The game lays the world out on a 1366x768 logical screen
(client sprites match our normalized frame at file size, minimap canvas 1:1, a fixed 16:9 picture pillarboxed on
3440) and stretches it to the window; `capture.normalize` shrinks it back -> every frame resampled TWICE (blurred
sprite edges vs the 1:1 client templates; ghosts 0.57-0.68 vs real 0.80-0.98 is a narrow gap; the minimap sub-pixel
jitter `localize.py` works around). Speed is NOT the reason: resize 2560x1440 -> 1366 = 1.7 ms, FHD 1.3 ms; live
grab + resize p50 4 ms of a ~58 ms tick (`runs/v2/20261115_015246_2`).
- Setup: WINDOWED, client area exactly 1366x768 (not borderless = stretched; not exclusive fullscreen = mode switch,
  dxcam trouble). Windows display scale 100 % (125 % may DPI-stretch the window). Never below 1366x768.
- Checks: the run log's `game picture at x (a, b)` spans exactly 1366, height 768; the view shows exactly the same
  part of the map as FHD (if not, the "renders 1366x768 and scales" assumption is wrong - stop and look). Not settled:
  whether the game renders a 1366 image and stretches it or draws sprites stretched into the window (its own
  screenshots `C:\Nexon\Library\maplestorycw\appdata\Maple_A_*.jpg` are saved at window size; a blur test on them was
  inconclusive, JPEG).
- A/B: 1-2 min `serve runs\play --observe --gpu --tracker --frames` on Ant Tunnel IV at 1366x768 (no keys) -> detector
  scores of real mobs vs weak hits / ghosts against FHD + 2560x1440 frames of the same map. Better -> the standard setup.
- If adopted: `tools/perf/bench.py` assumes `SCREEN = (2560, 1440)` -> set (1366, 768) and re-baseline on purpose;
  `normalize` could skip the no-op resize.

**2026-11-15: back to the local game process (capture + SendInput as before). The VM experiment is parked on branch
`vnc-keys` only (never on `dev` / `main`). `dev` = `v3` = steps 1-3; `main` NOT updated.**
**2026-11-09 (branch `v3` off dev 02a639a): steps 1 + 2 DONE, gate identical; step 3 (Platform mode) BUILT +
sim-tested, NEXT = its live test** (the user positions the character on a map they OK, F10 -> platform, F9 on 1-3
platforms, F7). Decisions + how it works: PLAN-v3.md "Platform mode as built". New: runtime/marks.py, F9 / F10 in
`Keys`, v3/goals.py HuntArea (fence + fight back + 36-44 s leash), v3/tasks.py Back, Trips.area_goal, Targeting
`area` term, livemap `*` = marked. tests/test_v3_area.py (sim, Line 1). Auto mode still gate-identical.
- **Sim harness bug found (NOT fixed, kept for the gate):** nav/sim.py only knows a key named "jump"; the brain
  presses `shift` (Trips' keymap) -> in tests/test_brain_v2.py `_hunt` (and so the gate seeds) running jumps and
  drop-throughs NEVER happen (jump links time out, get blacklisted; e.g. 244 -> 285 on Line 1). test_v3_area
  translates the key. Fixing `_hunt` = a deliberate gate re-record: ask the user.
- Gate: `python tools/v3/gate.py` (sim seeds 1-8 x 180 s + agree.py on runs/play/20261105_000802_1) vs
  tests/fixtures/v3_gate.json, recorded on dev BEFORE any change (`d4f73f3`); `--quick` = seeds 1-2 x 60 s, also
  tests/test_v3_gate.py on every pytest. Re-record (`--record`) only on purpose. Proven to catch a 0.5 -> 0.45
  keep margin (names the 10 s where it starts).
- Step 1 `9c1957b`: brain/v3/model.py (world model: Mob, Map + Spawn + route seconds, Character = SelfState +
  Facing + HUD + hands, World) - the v2 parts read these. Step 2: brain/v3/planner.py (Goal / Task contracts,
  Planner: goal ~1x/s + on events, own rng seeded without drawing from the brain's), v3/goals.py (Hunt = the old
  chain), v3/tasks.py (Fight / Fight finishing / Goto / Roam / Rest). The goal names its task EVERY tick (combat
  needs it; PLAN-v3.md's sketch said only when due); every task can_cancel at once (as the chain did).
- Bot speed 59.4 ms vs 59.6 (brain 0.1 ms). NOTE: with `serve` + `watch` running it reads ~85 ms (test_perf fails):
  stop them before judging speed.
- Edit-tool gotcha: a new_string ending in a space loses it (`near =lambda`, `Map(line1),Humanizer`): check.
Original task:
Read **PLAN-v3.md** first (layers, contracts, gates). P1 = its migration steps 1-3, in order, on a NEW branch off
`dev` (e.g. `v3`; `main` = last good, the user merges):
1. **Objects:** Map / Platform / Mob / Character wrap today's parts; the brain reads them instead of dicts. Record
   the baseline BEFORE any change; gate: sim 8 seeds x 3 min + `tools/combat/agree.py` match it EXACTLY (as the
   session-23 restructure did).
2. **Planner:** the Goal / Task contracts; one goal `Hunt` = today's chain moved into Fight / Goto / Rest tasks.
   Gate: the same, behaviour identical.
3. **Platform mode (`HuntArea`):** `serve ... --mark-platform`, F7 = a no-keys marking phase; F9 (new key in `Keys`)
   marks / unmarks the platform we stand on (chirp + log line); livemap draws the marks; marks per session only
   (nothing saved); then hunting: targets only on marked platforms, moving between them to the highest-priority
   target, routes may cross unmarked ones, back to the nearest marked platform when knocked / fallen outside. Close
   the roam gaps listed in PLAN-v3.md. Gate: sim on Line 1 with 2-3 marked platforms (never a target outside, always
   back after forced drops), then a live run (the user positions the character and OKs the spot).
**Ask the user at the start of step 3** (PLAN-v3.md open decisions): whole platforms or x-ranges on long ones; marks
kept across F8 -> F7 within one serve; swing at mobs in reach on the way back, or not.
Keep while doing it: per-press combat untouched (Fight = today's Weapon + Footwork); the `bot speed` line after every
pytest must not move (the brain is 0.2 ms of the tick today); each file's header states its layer and step.

## P2 (after Platform mode): accuracy + speed (2026-11-08, after the per-press live run; the user: "the most
## significant change in bot behavior since start, so much more accurate and lethal")
**Branch state (2026-11-09):** `main` = `dev` = 5998a33, pushed. Commits of the per-press session (2026-11-08):
`4f31e36` attack per press (one press per swing, next decided after the swing; swing length from the client,
`--attack-speed`, default weapon poleArm) -> `bda9f6d` live check (`runs/v2/press1`, `probe/bot_presses.py`) ->
`939a189` this plan -> `a375cae` speed regression test. 1107 tests green. Details of the per-press work: the section
"attack per press" below (steps 1-2 DONE, step 3 = A1-A4 here).
**Rules learned this session:** no scripted / probe input in a populated map - check the screen and get the user's OK
for the spot first (memory "no scripted input in public": the Ant Tunnel probe got the user reported). Live tests
of normal hunting on Ant Tunnel IV are fine after the user's OK.

**The speed regression test (S0 below) - how to use it:**
- Every `pytest` run (the venv: `.venv\Scripts\python -m pytest`) ends with a `bot speed` section:
  `bot speed (replay, 40 frames): 15.8 fps, tick 63.1 ms (p90 73.6) = resize .. + perceive .. [gpu .., hud .., world
  .., self .., camshift .., locate .., scene ..] + brain .. | baseline 16.8 fps, tick 59.6 ms (2026-11-08)`.
  Look at it after EVERY change: it says "N % slower" past 10 %, "FASTER ... re-baseline" past 15 %.
- `tests/test_perf.py` FAILS when the tick median > baseline x 1.25 + 2 ms, or any part's median > its baseline x 1.5
  + 3 ms (message names the part). A failing first try is measured again (the game may hold the GPU); the faster
  counts. Skipped without CUDA / torch, without the fixture, or on a machine with no baseline (the baseline stores
  `machine` = host + GPU name; another PC needs its own `--baseline`). Takes ~20 s.
- It runs `tools/perf/bench.py --json` in its OWN process (inside pytest, after the other GPU tests, it read ~17 %
  slow). Standalone repeats agree within ~5 % (59.6-64.8 ms seen).
- After a deliberate speed change (S1-S3, or a new perception part worth its cost): `.venv\Scripts\python
  tools\perf\bench.py --baseline` (rewrites tests/perf_baseline.json) and commit it with the change.
- Bench any recorded run: `bench.py --frames runs/v2/press1/frames --map 10005063 --n 200`. The fixture
  (tests/fixtures/perf_ant4, 45 JPEG q85 frames, 7.8 MB, SOURCE.txt) is a fight stretch of press1 (t 40.8-49.2 s);
  the first 5 frames are warm-up. NOT measured: the dxcam capture itself, the key driver thread, ticks/frames writing.
- Live: every v2 run's log.txt now ends with `speed: tick p50 .. ms (.. fps), p90 ..; perceive parts p50 [..]`
  (hunt_v2.speed_line) - compare with the replay; live adds the capture and the game's own GPU load (press1: 58 ms).
- Already visible: in the fight frames the HUD read costs 12-13 ms per tick (run average 4) - an S3 candidate.

Where a tick goes (`runs/v2/press1`, median 58 ms = 16 fps, p90 72, p99 119): grab+resize 11, perceive 47 = gpu 15 +
world (tracker) 10 + self tag 7 + camshift 6 + hud 4 + scene 3 + locate 2; brain 0.2. The GPU is a quarter of it; the
rest is CPU work run one after another. 16 fps costs LATENCY (gap after a swing 0.25 s vs the user's 0.09; turn 0.5 vs
0.36) but the biggest error is EVIDENCE: 22 of 59 presses at weak tracks (our own body / pet, a dying mob's spot).
Accuracy (offline first on press1 / react1 frames, `bot_presses.py` + marked frames as the check):
  A1. No mob detections on our own character + pet: mask our box (known from the tag) in the detector.
  A2. A detection on a dying track's spot belongs to that track (association), never a new live track. 2026-11-09:
      the near-search path is done (world.py rule (1): such a hit needs the mob score). STILL OPEN for the
      whole-screen path: `runs/v2/air1/fix3` #154 born at 108.0 s at 0.658 (just over 0.65) on the fading body of
      dying #151 under our swing's blue arc, then followed at 0.55-0.61 onto our polearm blade: 3 presses at nothing
      (`fix3/weak154.png`, `weak154_zoom.png`). Idea: a live-pose hit within the dying track's box during its death
      animation joins it unless >= confirm_score 0.75. Cost to check: press1 174.5 s, a real Horny Mushroom walking
      in right behind a dying one (0.575 there) is then picked up later.
  A3. HP bars on with sprites (find_mob_bars; check the Perion fog case): a bar emptied by our hit = the kill ~0.25 s
      before the death animation - the user's own cue (they stop ~0.3 s into the killing swing).
  A4. Effect-robust sprite scores (ignore bright saturated spark / arc pixels): mobs stay visible under our hits.
  A5. Hit time per weapon from the client (SWING_LAND_S is still 0.45 fixed; live polearm ~0.50-0.56).
  A6. Speech bubbles (pets' "yummy", "FOOD!! FOOD!!") match the Zombie Mushroom's white body at ~0.66 and start
      tracks that live 2-3.5 s (`runs/v2/20261109_011503_1` #23 #35 #37, air1 #33). Not measured yet: reject hits that
      are mostly flat white with a dark text line, or test the white-body share.
  Evidence 2026-11-09 for the user's "a few air hits" (`runs/v2/air1/fix3`): the 16 stale presses were all real
  mobs within ~150 px of us, unseen 0.5-2.9 s (dying / under our effects) = A4; #154 = A2. Weak tracks of the last 3
  runs, each at birth and ~1 s later: `fix3/weak_sheet_1..4.png` (dying body + our arc, speech bubbles, real mobs
  behind the chat box, 3 Horny Mushrooms bunched behind a rope, other players' skills, the minimap window). DROPS
  are NOT matched as mobs (the user suspected it): a pile of talisman + coins + Horny cap scores 0.23-0.29 on the
  detector (`fix3/drops_126.png`); no weak track started on one (drops aren't logged in v2 ticks: frames only).
  Tool for old vs new tracker on recorded frames: the replay used this session (live Perceiver from bench.build with
  a chosen mob score; a module swap for the old world.py) was NOT committed - rebuild it as tools/perc/ if needed.
**Recordings with targeting mistakes (all Ant Tunnel IV 10005063, brain v2 per press; frames = every 3rd tick, JPEG):**
| run | frames | what to look at |
|---|---|---|
| `runs/v2/20261109_003124_1` | none | 6.5 min, the user's "ton of attacking the air" run. Edge ghost #512 (+ #546, #547) 354-382 s: 17 presses + fake "kill #56". 222 presses, 61 at a target not seen well in 0.5 s: 17 ghost, 8 weak tracks near us (A1), 36 stale real mobs (A4) |
| `runs/v2/20261109_011503_1` | 634 | edge ghost #89 56.5-63 s ("stuck on the side"), born from dying #78; speech-bubble tracks #23 #35 #37 (A6); dying body + effect tracks #21 #84 #97. Pictures: ghost_vision.gif / ghost_play.gif (54.5-64.5 s), ghost_live_58.5.png, ghost_live_zoom.png, ghost_spot_on_press1_frame.png, ghost_edge_padding_zoom.png (the whole-screen search's copied edge column) |
| `runs/v2/air1/20261109_014902_1` | 610 | a REAL mob's track (#72) handed over to the wall spot at 47.0 s, followed 17 s (fix rule 3). ghost_vision.gif / ghost_play.gif (44-60 s), ghost_live_50.0.png; weak #22 #25 #33 (bubble) #53 (a player's skill) |
| `runs/v2/air1/fix3` | 866 | AFTER the edge fix (live check). #154 108-110.5 s: born on dying #151's body under our arc, 3 presses at nothing (A2: weak154.png, weak154_zoom.png); 16 stale presses at real mobs next to us (A4; t 30.2, 37.2, 38.3, 41.8, 42.9, 45.2, 50.2, 51.6, 74.8, 95.6, 96.7, 120.4, 128.4, 141.7, 150.2, 153.5, 161.0, 162.3); weak_sheet_1..4.png (26 weak tracks of the 3 runs above), drops_126.png (drops are not mobs), midscore_sheet.png (detector hits 0.5-0.75 off real mobs: mostly UI / quickslots / minimap / portal / players). Paused at 168.9 s (focus lost): use t < 168 |
| `runs/v2/press1` | 970 | marked_presses.png: weak tracks ON OUR BODY / PET (#41 4 presses 58-62 s, #148 at 145 s) and a weak track born on a dying mob (#222 on #213 at 198.5 s; 162.4 s alike) = A1 / A2. late_mob_174.png: 174.5 s a real Horny Mushroom walking in behind a dying one (the case the A2 rule must not lose) |
| `runs/v2` (root) | 1059 | the hold-era 3-min run: marked_049.96.png / marked_184.98.png / marked_199.09.png = swings at dead mobs kept alive under effects (A4) |
| `runs/v2/react1` | 958 | kill_71.png / kill_94.png: clean kills (death animation timing); mobs lost under hit effects (`probe/lost.py` on `runs/v2`) |
| `runs/v2/20261107_191848_2` | 845 | --mob-score 0.80: track #84 t 62-64.5 s keeps a dead mob alive on empty space, then snaps onto another mob (near_score 0.55 follows anything) |
| `runs/v2/20261107_184350_1` | none | 33 of 35 never-strong tracks = Zombie Mushroom template on scenery (memory "weak tracks = air swings") |
Check tools: `tools/combat/probe/bot_presses.py RUN` (solid / stale / nothing per press), `tools/readme/make_images.py`
(overlay + GIF functions; this session's GIF script used them with a crop), `tools/perc/label_eval.py` (by-eye labels).

Speed (target >= 30 fps, frame -> decision < 35 ms; measure tick p50/p90 + the gap after a swing vs the user):
  S0. DONE: speed regression. `tools/perf/bench.py` replays the live v2 tick (resize from 2560x1440 -> perceive ->
      self state -> brain) on tests/fixtures/perf_ant4 (45 fight frames from press1) in its own process;
      tests/test_perf.py fails when the tick median is > 25 % (+2 ms) over tests/perf_baseline.json (this machine:
      59.6 ms = 16.8 fps; repeats within ~5 %) or a part > 50 % (+3 ms) over its own; EVERY pytest run ends with a
      "bot speed" line (conftest.py), FASTER by > 15 % says to re-baseline (`bench.py --baseline`). Live runs end
      with a `speed:` line in log.txt (hunt_v2.speed_line). In the fight frames the HUD costs 12-13 ms (run average 4).
  S1. Overlap: CPU parts (self tag, camshift, hud) in threads while the GPU detector runs -> the tick ~ the longest
      part, not the sum.
  S2. Move self-tag and camshift matching onto the GPU (the GpuNCC machinery already exists); upload the frame once,
      resize there.
  S3. Slow things slower: HUD HP/MP digits, lie detector, minimap at ~4-5 Hz instead of every tick.
  S4. Then re-check what the tracker gains from more frames (fewer lost mobs under effects, ghost time).
Order: A1 + A2 (cheap, offline-testable) -> A6 -> S1-S3 -> A3 -> A4 -> A5. Live check after each pair with bot_presses.py +
turning.py, 3 min with frames, marked frames for the user.

## attack per press - clean kills, instant turns (2026-11-08, branch `dev`; steps 1-2 DONE + live, steps 3-4 = the
## accuracy plan above)
**Goal of the session (the user):** drop the held attack key. Attack with presses, humanized press lengths and
humanized gaps between them, while promising CLEAN KILLS: no swing after the mob's death (other bots on Ant Tunnel IV
"hit exactly and accurately every target, and stop hitting immediately after death"). Also: turn to face mobs
behind us fast, and to the mob attacking us AT ONCE (the user: "facing the mob attacking you should also be
instant"). The user dislikes added logic layers ("no no no 'track must be proven'"): prefer better evidence and
simpler mechanics over new rules. The user can record a new keylogged session (see step 1).

**State of the per-press work:** all committed on `dev` (see the branch state above). The user's game setup now:
polearm with SLOW attack speed, `q` set to the PLAIN attack (saves MP), in a PARTY -> MP drops don't count swings and
EXP rises are party shares, not kills (use `probe/after.py`, `probe/stale.py`, frames). Live runs:
`runs/v2/2026110{7_191504_1,7_191658_1,7_191756_1,7_191848_2}` (--mob-score 0.65/0.70/0.80/0.80, the last with
frames), `runs/v2/` itself (a 3-min `run` with frames, the hold), `runs/v2/react1` (3 min, frames, REACT_S new),
`runs/v2/press1` (per press). Run tests with `run ... --frames-every 3` into a SUBFOLDER.

### Why the bot swings after deaths (measured, Ant Tunnel IV)
1. **The held key races the death animation.** Clean kill, `runs/v2/react1` t=71 (`react1/kill_71.png`): killing
   hit (spark + 810 dmg, mob HP ~420) 71.46 -> death animation 71.69 (~0.23 s later) -> the swing ends ~71.75 and,
   the key still down, the game starts the next (long overhead) swing -> key up 71.85. The death shows ~0.05 s
   before the next swing starts: no reaction to the death animation wins that, human or bot. REACT_S 0.04-0.10
   cut death -> key up from 0.36 to 0.18 s median (p90 0.97 -> 0.55), which removed the SECOND extra swing, not the
   first. (Retracted guess: "the game queues a swing from the key's repeats" - the clean clip shows the next swing
   start before the key-up.)
2. **Mobs vanish under our own hit effects.** Re-running the GPU detector on frames where the tracker lost a proven
   mob next to us (`probe/lost.py`, `runs/v2`): 52 of 60 found NOTHING there even at 0.4 - the mob is there
   (`runs/minimap_check/lost.png`) under the hit spark, our swing's white/blue arc (big with the polearm), damage
   numbers, or in its hit pose. Gaps: median 0.17 s, p90 0.7, up to 1.3 s for live mobs; 0.35 / 1.2 s for dead ones -
   they overlap, so no timeout separates "covered" from "dead" (a 0.3 s cap: -15 of 26 s ghost time but 13 of 53
   live mobs dropped mid-fight). That's why the tracker keeps a mob next to us 1.2 s unseen (fight_s) and the scene
   1.5 s (UNSEEN_MAX) -> swings at the dead (`runs/v2/marked_*.png`, `mark.py`).
3. **Weak matches keep ghosts alive / start false mobs.** The Zombie Mushroom template (mob 21) also matches cave
   scenery, effects, chat, the minimap at 0.51-0.67 (real mobs 0.80-0.98; `runs/minimap_check/det.png`). New-track
   threshold sprite_score 0.65 let 30 such tracks start (fixed by --mob-score 0.70: they peak < 0.70); following
   uses near_score 0.55 and keeps a dead mob's track alive on empty space, our body, effects, then can snap onto
   another mob (`runs/v2/20261107_191848_2` t=62-64.5, track 84). --mob-score 0.65/0.70/0.80 didn't change the share
   of attack time with a real mob in reach (61-69 %).
4. **HP bars are unused.** `hud.find_mob_bars` is OFF whenever sprites are on (perceiver.py:229, a Perion-fog fix),
   so brain v2 never had them. On Ant Tunnel frames a bar sat over a mob in reach in 56 % of real-fight frames vs 3 %
   of ghost frames (JPEG frames need S > 200, live 235). A bar emptying at the killing hit is the ~0.25 s-earlier
   signal a player uses ("sees the bar about to empty").

### The user's own play = the model (keylogged: `runs/play/20261105_000802_1`, 18.5 min, Line 1, normal-speed spear)
`probe/presses.py`, `probe/human.py`, `probe/human_turn.py`:
- Attack presses: 411; 81 % taps (< 0.35 s); press length p10 0.075 / median 0.127 / p90 0.855 s (31 holds > 1 s).
- Gaps between presses in a fight (< 2 s): p10 0.17, p25 0.23, median 0.83, p75 1.04, p90 1.36 s - two groups:
  double taps ~0.17-0.23 s and a rhythm of ~one press per swing ~0.8-1.0 s.
- Clean kills: 117 of 129 kills by last hit had no press at nothing within 1 s after the death; 12 had exactly one.
  Killing press -> death visible p10 0.21 / median 0.59 / p90 0.76 s. Death -> next press median 2.1 s.
- Turns: a mob within 110 px behind -> the user faces it after median 0.21 s (p90 0.45).
- A NEW recording with the slow polearm on Ant Tunnel IV would fit today's setup better (the user offered):
  `.venv\Scripts\python -m maplebrain serve runs\play --observe --gpu --tracker --frames` (F7..F8, 10-15
  min; keys.jsonl + ticks + frames). Then re-run the three probes on it.

### NEW ISSUE (analysed, NOT fixed): turning too slowly, hitting with mobs behind (the user, 2026-11-08)
`probe/turning.py` on `runs/v2/react1` and `runs/v2` (3 min each), mobs proven (peak >= 0.8), same level:
- A mob came within 110 px behind 23x / 26x: we turned to it 7x / 3x, after median 0.6 / 1.4 s; mostly it left or
  died first (16 / 23 of them). The user: 0.21 s median.
- Attack held with a mob close behind and nothing in front: 3.6 / 5.0 s per 3 min.
- Hit by a mob within 80 px (HP drop): 17x / 12x, already facing it 11 / 5; otherwise we turned after median 3.5 /
  1.5 s (p90 4.9 / 13.4 s).
- Time with a mob close behind, by state: `ready + brace` (can't turn yet: TURN_GAP 0.6-0.9 s after the last turn,
  SWING_TAIL_S 0.6-0.8 s after the key-up) ~4 s; `pressure + brace` (holding: no turns while the key is held, by
  design) 2-3 s; `pressure + fight, target elsewhere` up to 5.4 s (holding at a mob/ghost in front, targeting LOCKED on
  the engaged mob while another one behind hits us).
- Causes in code: the hold itself (v2/combat.py Footwork rule `fight`: no walk keys while held; Weapon only lets go on
  death / GOT_AWAY_S 0.3-0.5 / DRY), the lock on the engaged mob (targeting), Facing.can_turn (TURN_GAP, swing tail),
  the `close` condition (behind AND <= standoff + 15), and no notion of "who is hitting us" (an HP drop is never tied
  to the mob next to us). Per-press attacks remove the first two; the swing tail is real (the game ignores direction
  keys mid-swing) but should be the real swing length, not 0.6-0.8 s + TURN_GAP on top.

### Plan for the session
1. **Measure the game first** (short live tests with `--frames`, or the user's new recording): (a) a press DURING a
   swing - ignored, or queued as the next swing? (decides whether double taps are safe; the user double-taps
   ~0.2 s apart); (b) a direction key mid-swing - ignored or applied at the swing's end?; (c) real swing lengths per
   stance with the slow polearm (stab vs overhead swing; ~0.4-1 s in the frames) - can also come from the client:
   `Character/Weapon` (attackSpeed, in the cw-data copy, not exported yet) + `Character.wz` stance frame delays;
   (d) shortest press the game takes.
   **STEP 1 DONE (2026-11-08).** Client: body `00002000.img` swingT2/P1/P2 = 300+150+350 = 800 ms, stabT1/T2 =
   300+100+350 = 750 ms; attackSpeed every polearm (0144xxxx) = 8, spears 6-7. Scaled x (10 + speed) / 16: polearm
   0.90 s, spear 0.80 s. **Live probe** `runs/probe/sauna1` (`swing_live.py`, 21 trials, Regular Sauna, 60 fps;
   `swing_read.py`'s automatic reading is unreliable there - steam, other players overlapping - so read by eye with
   zoomed strips + an arc-pixel count; `runs/probe/swing1` is USELESS: on a ladder in a crowded Ant Tunnel, the user
   got reported - see memory "no scripted input in public"):
   - swing ends +0.89..0.92 s after the key-down (all 6 single/short trials); the white slash arc peaks +0.50..0.56
     (the hit), a gold starburst shows the wind-up from ~+0.05;
   - a key-down DURING a swing is IGNORED, not queued (6 double taps, 2nd press +0.23..+0.76: one arc each);
   - the attack fires on key-DOWN EVENTS: holding q 2.5 s with one key-down (no auto-repeat) = ONE swing. A held key
     only keeps swinging through the keyboard's repeats (KeyDriver emulates them) - why "held key = last pressed";
   - 21 ms and 29 ms taps both swing (d: any press length works);
   - a direction tap released BEFORE the swing ends is DROPPED (5 trials, +0.24..+0.72); one still down at the end
     (+0.90..0.97) turns us; a direction tap 0.09-0.16 s before the attack press turns that swing (turn_first x2).
   **The user's polearm play** (`runs/play/20261108_224651_1`, 8.4 min Ant Tunnel IV, party;
   `probe/human_swings.py` rebuilds SWINGS from the keylog with the rule above):
   - MASHING: 893 presses, all taps (deciles 0.074..0.111 s, median 0.083), press -> press median 0.18 s; 626 of them
     ignored mid-swing, 267 swings (32/min). Next swing starts after the last one's end: with a mob in front, deciles
     0, .015, .03, .052, .068, .09 (median), .112, .15, .188, .458, .98 s;
   - clean kills 64 of 71 (90 %; spear recording 140/153); the 7 others had exactly ONE swing at nothing;
   - killing swing start -> death visible p10/50/90 0.62 / 0.78 / 0.93 s (just before the swing's end at 0.90);
   - the user stops mashing BEFORE the death shows: last press of the burst median 0.48 s before it (p90 0.12 after)
     = ~0.3 s into the killing swing - predicting the kill from the HP bar, not reacting to the death;
   - turn to a mob behind: median 0.36 s, p90 1.03 (spear: 0.21). An LD came at 471 s of this MANUAL play.
2. **DONE 2026-11-08 (`4f31e36`, live-tested below):** v2/combat.py Weapon = one press per swing (`ready` ->
   `swing` -> `ready`), Hands / RE-PRESS / GOT_AWAY / REACT_S / SWING_PERIOD / SWING_TAIL_S gone. The next press is
   decided at swing end + a gap drawn from the user's deciles (`Humanizer.pick`, combat.GAP_DECILES, median 0.09 s):
   engaged mob live and in keep reach, or another live mob in reach in front -> press (PRESS_S 0.088, varied by the
   driver); a dying / gone mob gets no press (CLEAN KILL). Turns only once our swing is over (Facing.swung = swing
   end), TURN_SETTLE before the press after a turn. Targeting locked while engaged. Swing length from the CLIENT:
   export.ps1 now writes Character/00002000.img.xml + weapons.json, `assets build` puts stance_ms / speeds / items in
   attacks.json, `Reach.swing_s` = longest swing stance x (10 + attackSpeed) / 16 (polearm 0.90, spear 0.85);
   `Combat.attack_speed` / `--attack-speed` overrides (Booster), default weapon now poleArm. Sim (tests): game rules
   per the probe, deaths show 0.15-0.45 s after the killing hit; 4 x 3 min: ~10 kills/min, 3.5-3.9 swings/kill,
   swings at nothing after a death 7-14 % (the user 10 %). 1106 tests green. Still a fixed number: SWING_LAND_S 0.45
   (reach.py, the prediction horizon; live hit ~0.50-0.56 with the polearm). The probes `after.py` / `stale.py` /
   `turning.py` read held-key time and need a per-press version before step 5.
   **LIVE `runs/v2/press1`** (committed code 4f31e36, 3 min Ant Tunnel IV, party, --mob-score 0.70, started on a
   rope): 59 presses (20/min), 13 kills by last hit (55 deaths not ours: party), 4.5 swings/kill, 9 HP potions.
   `probe/bot_presses.py`: aimed at a mob seen well in front 37, stale tracks only 18, nothing 4; 19 deaths in
   front, 3 presses at no solid mob <= 1 s after one. Gap after the swing p10/50/90 0.09/0.25/1.13 (user
   0.015/0.09/0.46), 0 presses mid-swing. `turning.py` vs `react1` (the hold): mob behind -> turned 16/25 (was
   7/23) median 0.5 s (user 0.36); hit by a mob within 80 px -> turned median 0.36 s (was 3.46), never-turned 0.
   `marked_presses.png`: the stale presses are WEAK TRACKS (0.58-0.60) ON OUR OWN BODY / PET (track 41: 4 presses at
   58-62 s; 148 "hidden" at 145 s) and a weak new track starting ON A DYING MOB (222 on 213 at 198.5; 162.4 alike)
   -> the unclean presses. Next = step 3 evidence (perception, not a brain rule): no mob detections on our own
   character (we know our box from the tag), no new live track on a dying mob's spot, then the HP bars.
   (Original plan text:) **Weapon per press** (replace pressure/hold in v2/combat.py, keep its doc section true - see memory): press when a
   live mob is in reach in front and the last swing is over; press length drawn from the user's taps; next press
   decided at the swing's end on fresh evidence (death animation seen / HP bar empty / mob gone) - by then the death
   animation is up (killing hit + ~0.23 s), so the extra swing can't start. Gaps humanized from the user's rhythm,
   never fixed (memory: no fixed timings).
3. **Evidence for "dead":** turn the HP-bar reader on in v2 (find_mob_bars with sprites; check Perion fog separately),
   a bar emptied at our hit = the kill. Optional, bigger: make sprite scores ignore effect pixels (bright, saturated
   sparks/arcs) so mobs stay visible through hits - test offline on `runs/v2` frames first.
4. **Turning:** with no hold, turn at the next swing's end toward a mob close behind; a mob that just hit us (HP drop,
   the nearest one within ~80 px) wins over the current target. Target the user's 0.21 s.
5. **Check** with the probes against the user's baseline: presses at nothing after a kill (user: 12 of 129 kills),
   death -> next press, mob behind -> turn (user 0.21 s), hits taken from behind, swings per kill. 3-min `run` with
   frames on Ant Tunnel IV; mark frames for the user.

## Map recognition: the window is measured, not predicted (2026-11-07, branch `dev`, NOT live-tested with a hunt)
The user: "new maps are not recognized and we always have to add some kind of fix for every map". Root cause: identify
and the locator both assumed the minimap window = the canvas. It needn't be:
- **Scrolled:** Ant Tunnel IV (canvas 219x172) shows 219x112, 1:1, and scrolls with the player: rows 0-111 at the top,
  60-171 in the lower right; never sideways. East Rocky Mountain I shows all its 128 rows, the minimap was maxed (grey
  "+"), and nothing in map.json predicts it. Only 3 positions seen: centred-on-player is possible, not proven.
- **Widened:** a long name makes the window wider than the canvas (Rain-Forest: 144 px in 232), the canvas centred,
  see-through strips beside it whose brightness follows the scenery. Don't measure a canvas' sides from the strips.
- **Too big:** the old SEARCH (x < 330, y < 330) ruled out Henesys, Lith Harbor, Henesys Market, Ellinia, Forest of
  Patience Step 2, Forest North of Ellinia. How the game shows those is NOT known yet (may scroll sideways -> refused).

`localize.find_window` measures the outer window; `identify.fits` places each canvas at its centre (edge check as the old
frame check), at the best scroll row; `MinimapLocator.follow` tracks the row every tick (~1 ms), `lost` = no position until
calibrate finds it (a portal, a covered window); `origin` stays the canvas' corner, above the window while scrolled.
Failed F7: frame saved to the run folder (`unknown_map_*.png`).
Results: live frame lower right of Ant Tunnel IV: score 0.88, row 60, x 2152 on the rope at 2150 (the user was on that
ladder). Old vs new code on 199 recorded frames: 188 same, 10 both refuse, 1 only new, 0 only old, 0 disagree. All 301
canvases drawn in simulated windows: 254 right, 0 wrong, 43 ties (names off in that test), 4 low scores. Known limit: strips
as dim as the canvas = no edge = refused (not seen live; the old check refused too).
**Discussed, not decided:** read the title (Tesseract or letter templates), then let the picture confirm. Whole-name Arial
templates can't do it (right map first in 7 of 16 frames), real letter reading is untested. `I/II/III/IV` are its hard
case, which the pictures tell apart; the two fail in opposite places. The user: finish and test this first.

## Brain v2 today (the only brain since 2026-11-17: brain v1 and `--brain` deleted)
Each file's header states its step; v2/combat.py's doc holds THE ATTACK LOGIC END TO END and the game's swing rules.
History of how it got here: HISTORY.md "Session 23", "BRAIN-V2: THE PLAN", "M1 steps".
- **Loop** `runtime/hunt_v2.py`: grab -> Perceiver (GPU sprites + tracker; `--gpu` implied) -> SelfTracker ->
  BrainV2 -> KeyDriver. ticks.jsonl: timings.self / held / v2 (mode, target, travel) / parts / gpu_ms. The log ends
  with kills/min, swings per kill, reach check + learned bands, stats, EXP/hour (`exp_meter.py`: HUD points now -
  at the start, every 5 min too) and a `speed:` line.
- **Brain** `brain/brain_v2.py` only wires the parts in `brain/v2/`: reflexes (potions, HP stop, attack vs plain
  key) - ledger (kills by OUR last hit, contested mobs, swing outcomes) - scene (us + live mobs relative to us;
  Facing = a belief from our keys, Weapon DRY corrects it) - breaks (beats 0.25-1.5 s after a fight; every 2-5 min a
  5-20 s break on a rope / safe spot; any HP drop ends it) - targeting (score = named terms: reach or route seconds,
  turn, crowd, others; keep margin 0.5 s; locked on the engaged mob) - combat (Weapon: one press = one swing, the next
  decided at the swing's end + a gap from the user's deciles -> clean kills; Footwork rule table turn / brace / wait
  / fight / approach / stand) - trips (Travel to a target elsewhere; roam = a weighted spawn, placeholder until M3).
- **Reach** from the client (`assets/mcw/attacks.json`, `brain/reach.py`): sure / maybe boxes per weapon vs the
  mob's body; spear and polearm have the same boxes; swing length = longest stance ms x (10 + attackSpeed) / 16
  (polearm 0.90 s, live 0.89-0.92). Default weapon poleArm; `--weapon`, `--attack-speed`, `--mob-score` (new-track
  threshold; 0.70 on Ant Tunnel). Still fixed: SWING_LAND_S 0.45 (live hit ~0.50-0.56 with the polearm).
- **Movement (M1):** `nav/selfstate.py` (exact x/y, ground / rope / air; ladder hover + hang, platform-end `ledge`,
  ATTACK_FREEZE_S fixes), `perception/camshift.py` (camera from platform strips), `brain/moves.py` (one state
  machine per link kind; no back-and-forth), `brain/travel.py` (routes, re-plan, blacklist, stuck), `nav/sim.py` +
  `tools/nav/sim_tour.py`, `goto`. Live 80 % of moves first try (the misses: mob knockback).
- **Best live numbers:** 18.2 kills/min (`runs/v2/20261105_092129_1`, Line 1, spear, the hold); per press on Ant
  Tunnel IV in a party: 13 last-hit kills / 3 min, 4.5 swings/kill, 0 presses mid-swing (`runs/v2/press1`).
- **Known open (movement):** `runs/v2/20261105_120425_5` t=1039: 12.6 s of `up` at a rope top read as rope; "air"
  with no way out: `20261105_124143_7` t=351 (under rope 1's bottom), `20261106_104547_3` t=943; ladder 778's tag
  reads +10 px (cause not looked into); at rest the tag x creeps toward the minimap's value.
- **Kept rules:** kills = last hit by our weapon only (in reach at our swing, dying 0.2-1.0 s later); never fake
  input; no left-right-left-right; a change is a score term / table rule / state / parameter with its data source,
  never a special case in `step`.

## Roadmap
- [x] M0 foundation (key logger, the user's farming example, KeyDriver). `obs.state` never built: it becomes the v3
  world model.
- [x] M1 movement (selfstate, moves, Travel, sim, `goto`).
- [ ] **M2 Hunt skill, IN PROGRESS:** combat per press is live; P2 = the accuracy + speed plan above. Then: the A/B
  vs the old brain (`tools/play/kills.py` needs a bot variant) -> v2 the default, v1 retired; loot (z bursts); buff
  `1`; skill rotation (the user: later; plain attack is the default, MP potions are too expensive).
- [ ] **Brain v3 (PLAN-v3.md): steps 1-3 DONE, Platform mode live-proven 2026-11-15; steps 4-6 later:** world model + planner over today's parts; modes Platform (= Area, `--mark-platform`) /
  Path / Auto. **M3 patrol = v3's Auto mode** (zones = spawns x EXP / respawn, cost = route seconds; the user's Line 1
  loop in the FARMING EXAMPLE is the reference).
- [ ] M4 human timing: tap / hold / pause distributions from the user's recordings (combat gaps already use them);
  record 1-2 more maps.
- [ ] M5 (optional, later): behaviour cloning of movement from the recordings; combat stays scripted.
- Ideas, not built: `Latency` (measure lag every tick for free: frame age, key -> screen; one object every skill
  reads instead of moves.LAG 0.1 / SWING_LAND_S 0.45); map title reading (Tesseract or letter templates, then the
  picture confirms): discussed, undecided.

## FARMING EXAMPLE: the user, lv 23, Line 1 <Area 1> (10003061, Bubbling) - the reference for the new brain
Recording `runs/play/20261105_000802_1` (2026-11-05, 18.5 min, `serve --observe --gpu --tracker --frames`, 2.6 GB:
ticks + keys.jsonl + every 3rd frame; in a party). Tools: `tools/play/analyze.py RUN` (keys, combos, route),
`tools/play/kills.py RUN 1.0` (kills by last hit), `tools/play/route.py RUN` (platform time vs spawns, transitions).
- **Kills by LAST HIT (the user: count it that way; EXP gains are party EXP, not kills): 179 = 9.7/min** (per
  minute 6-19). Our swing -> mob turns `dying` in the tracker: peak 0.5-0.8 s, few after 1.0 s -> window 1.0 s.
  Time between kills median 4.3 s (p10 0.7, p90 15). 2.6 attack presses per kill. Distance at the killing swing:
  median 72 px in front (p10 13, p90 120). Deaths seen near us but not our hit: 68 (others / party). EXP gains
  764 (41/min) = party shares (5-8 EXP vs Bubbling's 28) - NOT kills. Bot `l1a1_5m` "40 kills / 5 min" = the
  bot's own kill stat, not counted the same way: re-count before comparing.
- **Attack = TAPS** (space n 411, median 0.13 s, p90 0.85, max 2.4 - short holds exist, rarely). 219 of 411
  started while walking (space while left 127 / right 92): attacks while moving. `c` 48 taps (MP ran out: min 0 %,
  median 29 %; plain attack). Gap between attacks median 1.0 s.
- **Movement:** left/right held 35 % / 33 % of the time, hold median 0.5-0.6 s (p10 0.15, p90 3.1, max 15);
  direction reversals while still holding the other way (57 left-while-right, 33 right-while-left). Jumps (shift)
  275, hold 0.17 s, almost always running (106 while right, 103 while left). Rope grab = running jump then up
  (up while right+shift 37, left+shift 32); up hold median 0.8 s. Down (drop / down-jump) 67.
- **Never still for long:** no key held 22 % of the time, in short bits: median 0.19 s, p90 0.65 s, max 13 s.
  Attack pauses > 15 s only 6 times (longest 28 s at 238 s: 25 s standing on rope 1267 = a break).
- **Pickup `z`:** 80 taps in bursts (gap median 0.10 s: 2-3 quick taps), hold 0.09 s; not after every kill.
- **Other keys (the user):** `end` = MP potion, 25x (gap median ~46 s; MP still hit 0 %); `1` = armor buff, 6x
  (~every 4-7 min); `home` = pressed by mistake (it was the MP potion key before); `vka1` (vk 0xA1 = right shift?)
  5x; menus (esc 4, i 3, k 2, enter 2). No HP potion used: HP min 39 %, median 54 %.
- **Route: the whole map, every platform, a hub with loops.** Time per platform vs spawns (64 on the map):
  273 (y 198, full width, 13 spawns) 28 % - THE HUB, revisited every ~19 s; 244 (ground y 323, 18 spawns) 20 %,
  every ~34 s; 79 (y 73, 4 spawns) 15 %, every ~35 s; 111 (5) 7 %; 65 (4) 7 %; 56 (3) 5 %; 19 (4) 4 %; 7 (3) 3.5 %;
  33 (2) 3 %; 46 (2) 2.6 %; 25 (3) 1.9 %; 93 (3) 1.4 %; in the air ~8 %. Time follows spawns but favours the centre:
  the far-west platforms 19/25/93 (10 spawns) get 7 % (19 revisited every ~260 s).
  Top transitions: 244<->273 (20/18), 273->79 13, 79->56 10, 65->273 9, 273->111 9, 56->65 8, 33<->79 7/6.
  Loops seen: **east** 273 -rope1626-> 79 -rope1267-> 56 -> 65 -> drop 273; **north-east** 79 -rope1896-> 33 ->
  7 -> 46 -rope2550-> 111 -rope2714-> 273; **west** 65 -rope768-> 19 -> 25 -> 93 -rope269-> 273 (rare); plus
  sweeps of the ground 244 between them. Single stays are short: a few s, max ~20 s.
- Lessons for brain-v2: tap attacks while walking, multi-key executor (walk + jump + up / attack), a hub-and-loops
  zone plan (value ~ spawns, travel cost from the hub), leave a platform after a few s when it's cleared, occasional
  breaks of 15-30 s, quick pickup bursts.

## User & working style
- Senior Python test-automation dev (Windows, infra; cybersecurity QA). Wants evidence (logs, frames, numbers) and
  test-first fixes. Watches every live run and reports what they saw; their game knowledge is gold.
- Loop that works: the user positions the character and says go -> short live run (3 min, frames) -> read log.txt /
  ticks.jsonl / frames (montages, marked frames for the user) -> reproduce offline / as a test -> fix -> pytest
  green -> record here -> next run. Reply with what was found, the fix and the run command; keep it short.
- Game setup (2026-11-08): polearm, SLOW attack speed, Ant Tunnel IV, in a party; `q` = the plain attack. The
  earlier reference map: Line 1 <Area 1> with a spear (FARMING EXAMPLE).
- **Decisions (don't re-litigate):** no fixed timings anywhere (every press / wait randomised); attack every mob, no
  kill-steal avoidance; be decisive like a player; an algorithm (not learning) decides where and what; prefer better
  evidence and simpler mechanics over new rule layers ("no no no 'track must be proven'"); plain attack by default
  (MP potions are too expensive); big changes on a branch, `main` = last good, the user merges; ask before
  committing.
- **Safety rules:** before a live test stop `run` / `serve` only (by command line), NEVER `maplebrain watch`; keep
  `watch` running all session (LDs come between runs too); scripted / probe input only in a spot the user OKs (an Ant
  Tunnel probe got the user reported); never fake keyboard input; no anti-cheat evasion (hiding the injected flag,
  hardware spoofing): Claude declined that; the ban risk is the user's call.

## Environment
- Project `C:\Users\Yoav\dev\maple-work` (package `maplebrain`, tests `tests/`, runs `runs/`, analysis tools
  `tools/`; `tools/hunt*.py`, `experiment1.py`, `bg_input_test.py` are retired). Git: `main` (last good) and `dev`.
- Python venv `maple-work\.venv` (Py 3.12.3: opencv, numpy, mss, dxcam, torch + CUDA 12.8, pillow, pytest; pinned in
  requirements.txt, how to make it in its header). Until 2026-11-18 it was auto-maple's venv (`..\auto-maple\.venv`,
  same versions; the user keeps that folder for now).
- **The game runs elevated, so the bot must too** (Windows drops SendInput from a lower-integrity process). Check:
  `whoami /groups | Select-String Mandatory` -> "High Mandatory Level".
- The game: WINDOWED, client area exactly 1366x768 (native, since 2026-11-16; before: FHD / 2560x1440 stretched) on
  the 3440x1440 monitor, display scale 100 % -> the log says `game picture at x (0, 1366), 1366x768 native (no
  resize)` (anything else = resampled or a bad crop); nothing may cover the game window. Keys don't reach the game while it is
  unfocused (tested), so no background play.

## Commands (from `C:\Users\Yoav\dev\maple-work`)
```powershell
.venv\Scripts\python -m pytest                    # ~1100 tests, no game needed; ends with "bot speed"
Get-Process python | ? Path -like '*maple-work*'                 # running bot processes (never stop `watch`)
.venv\Scripts\python -m maplebrain watch runs\watch --seconds 14400            # LD siren, no hunt
.venv\Scripts\python -m maplebrain serve runs\v2 [--frames | --frames-png]   # F7 / F8 (scene camera + fit: clean maps, native window only)
.venv\Scripts\python -m maplebrain run runs\v2\NAME --seconds 180 --frames-every 3
.venv\Scripts\python -m maplebrain serve runs\play --observe --frames-png   # record the user (records on any map)
.venv\Scripts\python -m maplebrain record                                   # the corpus walk: F7 / F8, lossless video + keys -> F:\dev\maple-corpus\incoming (no perception)
.venv\Scripts\python -m maplebrain serve OUT --video                        # a hunt with every frame in a lossless video (frames_0000.mkv ...)
.venv\Scripts\python tools\data\corpus.py add [--dry] RUN                   # file a recording: check, cut into maps, manifest
.venv\Scripts\python tools\data\corpus.py list [--segments]                 # what the corpus holds + coverage
.venv\Scripts\python tools\data\unpack.py RUN [frames] [--out DIR]          # PNG files out of a video
.venv\Scripts\python -m maplebrain goto OUT [--to P [X]] [--seconds S]     # movement test
.venv\Scripts\python -m maplebrain livemap [runs\v2]                         # console map of the hunt
.venv\Scripts\python -m maplebrain assets build                              # client export -> assets/mcw
.venv\Scripts\python tools\perf\bench.py [--baseline]                     # tick speed vs the baseline
.venv\Scripts\python tools\perc\replay\run.py RUN [--old HEAD]              # tracker replay -> RUN\replay\ (RUN = a run folder or a corpus segment RECORDING#K)
.venv\Scripts\python tools\perc\replay\compare.py RUN HEAD work             # old vs new tracks (the gate)
.venv\Scripts\python tools\perc\replay\gate.py [--quick]                  # the perception gate (6 native clips)
```
(Gone 2026-11-17 with the old perception: `--brain`, `--gpu` (serve / run / goto; `watch --gpu` stays), `--tracker`,
`--mob-score`, `--loot`, `--loot-sight`, `--pickup`; `native_check.py`'s run mode.)
`--frames-png` (serve / run) saves the frames lossless: reference recordings (JPEG is useless for colour-exact work).
`serve`: loads once, F7 starts a hunt (the map is recognised then; ignored unless the game is focused), F8 stops it
(all keys released, rising / falling chirp), Ctrl+C quits; it still watches for the Lie Detector between hunts. Each
hunt -> `<out>\<date_time>_<n>\` (log.txt, ticks.jsonl, frames/ with --frames). `run`: 3 s countdown, brings the game
to front, pauses + releases keys on focus loss.
Analysis: `tools/combat/probe/` (README: bot_presses, turning, human_swings, after, stale, lost, mark, ...),
`tools/combat/{agree,compare,reach}.py RUN` (PYTHONPATH=.), `tools/play/{analyze,kills,route}.py RUN`,
`tools/nav/live_check.py RUN`, `tools/perc/label_eval.py` (grade detection vs Claude's by-eye labels; never truth.py).

## Game data (`assets/mcw/`, read `assets/README.md`)
- **From the game's own client files only.** `tools/cwdata/export.ps1` (HaRepacker) exports a copy of the client's
  Data folder; `python -m maplebrain assets build` (`maplebrain/gamedata.py`) converts it; the bot reads local files only.
  All 336 maps (301 with a minimap) and 117 mobs.
- `maps/<id>/map.json`: **footholds** (`x1,y1,x2,y2`, `prev/next`, `layerId`, `groupId`), **ladderRopes**
  (`x, y1, y2, isLadder`), mob spawns (`y` = ground, `walkAreaX1/X2`, `mobTime`), npcs, portals, **miniMap**
  (`centerX/Y`, `magnification`, canvas), `vrBounds`, `info`, `name`. `minimap.png`.
- `mobs/<id>/<anim>_<n>.png`: every animation frame, RGBA, facing left; `mob.json`: `info` (all client stats),
  `frames` with each frame's **origin (feet), lt/rb body box, head, delay**.
- `attacks.json`: attack boxes per weapon type and stance (Character Afterimage), stance lengths (body
  `00002000.img`), weapon attack speeds + items (`weapons.json`); skill boxes from `Skill\*.img`.
- Player physics (`Physics.img`, = v83) is in the export (`cw-data\export\Map\Physics.img.xml`); its constants are
  in `config.Nav` (walk 125 px/s, jump 555, gravity 2000, ...).

## Code map
| Where | What |
|---|---|
| `config.py` | every threshold and timing: `Keys` (all game keys + serve hotkeys, the only place keys live), `Combat`, `Perception`, `Nav`, `Humanize` |
| `capture.py`, `keyboard.py`, `humanize.py` | capture (dxcam, mss fallback), SendInput + focus guard, randomised timing |
| `perception/` | `perceiver.py` frame -> Observation (+ `MapKit`: what a map gives perception); `../scene.py` the scene model + scene camera + D; `vote.py` + `fit.py` the mobs (the fit) and the looks around tracks; `sighting.py` Hit / Pose; `world.py` tracker (tracks in map coordinates); `facts.py` FrameFacts v4; `selfpos.py` own name tag; `tags.py` players' tags; `hud.py` HP/MP/EXP digits, quickslots; `liedetector.py`; `mapascii.py`; `../cover.py` cover masks (the tracker's `hidden`, until step 4) |
| `nav/` | `navmap.py` platforms / ropes / links / `route()`; `localize.py` minimap window + our map position; `identify.py` which map; `selfstate.py`; `sim.py` |
| `brain/` | `brain_v2.py` + `v2/` (above) + `v3/`, `reach.py`, `moves.py`, `travel.py` (brain v1 deleted 2026-11-17: git 58d266e / HISTORY.md) |
| `runtime/` | `runner.py` (run / serve / watch, setup, map init at F7, `refuse`, the observe loop), `hunt_v2.py` (the hunt loop), `keys.py` KeyDriver, `keylog.py`, `recorder.py`, `exp_meter.py`, `goto.py`, `record.py` (`record`: the corpus walk, no perception), `video.py` (the lossless video writer) |
| `gamedata.py`, `livemap.py` | `assets build`; the console map |

Measured game facts that still hold (the user's rules): a mob shows its HP bar + name **only after being hit**; loot
**never** has text under it; players **always** have a name under them; knockback throws you either way, but the mob
stays where you were hit; other players' drops are invisible to us (no party loot).

## Lie Detector (the game's anti-bot test) — very important
- pkg_potions1: at **52.4 s** a panel came up bottom right ("LIE DETECTOR — 5 sec until the Lie Detector mini-game
  starts. Please find the beautiful Violetta…"), then the **mini-game window** in the centre (4 numbered pictures,
  answer by clicking/number, timer). The bot walked on through both for 40 s. Frames: `runs/pkg_potions1/frames/
  001197.jpg` (panel), `002907.jpg` (mini-game). Likely trigger: endless wall-to-wall pacing (fixed by the idle stop).
- **Detection** (`perception/liedetector.py`): both windows carry the same small gold "LIE DETECTOR" title;
  grayscale TM_CCOEFF_NORMED over the whole frame with two 74x12 templates (`assets/lie_detector_{panel,game}.npy`).
  Panel 0.89–0.90, mini-game ~1.0; best match on ~14,000 frames of 29 runs without it: 0.67 → threshold 0.8.
  ~13 ms per check, so it runs every 0.3 s (`check`, throttled by obs.t).
- **Reaction**: checked **first** every tick (v2: `hunt_v2` on `obs.lie_detector`, on its own thread since session
  22; v1: `Brain.step`). The runner releases every key, plays a **siren distinct from the HP alarm** (1500/1000 Hz) **until the window is gone**
  (max 120 s; re-checks the screen between beeps), then ends the run. The bot never answers it: the user does.
- Live: manual hunt 5 → siren worked. pkg_sight5 → a **blue-title variant** was missed (template added since).
  Anything new about its windows (other titles, positions) → add a template. Templates live in `assets/` and
  `tests/fixtures/`; `NAMES` in liedetector.py.
- **Not checked while the game is unfocused** (the runner pauses perception) - open safety item.

### Lie Detector triggers - what we know (3 so far)
| When | Where | Profile |
|---|---|---|
| pkg_potions1, 52 s | map 42, nobody else | pacing wall to wall on an empty floor |
| manual hunt 5, 31 min | map 50, crowded | nonstop fighting, Z 82/min |
| pkg_sight5, 55 s | map 50, crowded | 9 targets killed by others + long cross-map runs in 55 s (most of any run; but pkg_sight3 had 8 with none) |
- The user (certain): **not player reports** (hours on maps full of bots) and **not breaks** (AFK ~80 % of the
  time; tests are short). Z count is not it either (pkg_sight5 had 8 Z before it).
- A non-bot friend of the user got one while killing low-level mobs, no skills, for hours, lots of loot - the
  same profile as the bot. Working theory: the server scores the farming *profile* over time (account history),
  and the moment it fires is not tied to one action. Passing probably doesn't wipe the history.
- Detection logic is server-side; the client can't tell us (we don't reverse the client/anti-cheat).
  Measure instead: idea offered - a cross-session record (time, map, kills/min, skill share, pickups, LD yes/no).

## Gotchas when editing
- **`Screen.calibrate()` must run with the game in front** (it finds the pillarbox bars). Each run logs
  `game picture at x (439, 3001)` in fullscreen; **since 2026-11-02 the user plays windowed at full resolution
  (2560x1440 client) on the left of the 3440 monitor -> `(0, 2560)` is correct** (same 1440 height = same scale:
  sprites 0.8-0.97, minimap canvas 1:1). Anything else means a bad crop (pkg_sight6: 3034). Windowed: nothing may
  cover the game window (the capture reads that screen area). serve started from the
  console measured x 0–3440 instead of 439–3001 → whole desktop squeezed into the frame → HP 56 %/EXP 37 % misread,
  no tag, nothing found. Now calibrated on every F7 (serve) and after the focus wait (run).
- Windows default encoding is cp1252: always `encoding="utf-8"`.
- Edit files directly (the Edit tool); no string-patch scripts on code (they half-applied twice), no `sed -i` (it
  strips the CRs: HANDOFF.md and many files are CRLF). Long inline `-c` one-liners break on quoting.
- Editing a file and restoring it within the same second at the same size leaves a stale `__pycache__` .pyc
  (mtime compared to the second): delete `__pycache__` after such tricks.
- To prove a test catches a bug: temporarily revert the fix/value, run the test (must fail), restore.
- `tests/test_humanize.py` imports helpers with `from test_brain import ...` (no relative import).
- Parametrized fixtures (`brain`, `sbrain`) can't be fetched with `request.getfixturevalue`: write two tests sharing
  a helper.
- Don't put `tools/` first on sys.path. Run Python on downloaded/untrusted files with `-I`.
- Other bot repos reviewed for ideas only (none used); jackexyou/maplebrain's `scripts/dev/admin_worker.ps1` is a
  privilege-escalation hole: never run it.

## Backlog (not scheduled)
- Lie Detector check while the game is unfocused + a capture watchdog (no new frame for ~2 s -> re-create dxcam /
  stop with an alarm): offered, not approved yet.
- Telegram alert to the user's phone on a Lie Detector (bot token + chat id from an untracked config / env var, never
  in code); the same channel could carry HP-stop alerts.
- Minimaps too big for the old search (Henesys, Lith Harbor, Henesys Market, Ellinia, ...): how the game shows them
  is not known yet.
- Weak tracks = air swings (Ant Tunnel scenery matches Zombie Mushroom at ~0.6): covered by the plan's A1 / A2 / A4.
- Old brain only: Power Strike pressed with too little MP shows "You don't have enough MP" in chat (a visible tell).

## History
Everything older is in **HISTORY.md** (moved verbatim 2026-11-08, nothing deleted): sessions 6-23 in full, the old
brain v1 (SEEK -> ENGAGE -> LOOT, zones, loot by sight, rests), its run history and open issues, the tracker / GPU /
client-data work, the trained-model brain plan (dropped for an algorithm), and the brain-v2 plan with M0-M5 details.

## 2026-11-21 - the CLAUDE.md skim (moved from HANDOFF.md)
Done the same day: the user's review is commits 46217cb and 34c2050. The block as it stood:

**First in the next session, before anything else (the user, 2026-11-21): skim CLAUDE.md together.** It was
written on 2026-11-21 from the old handoff's stable sections and from Claude's memory, the user has not read it
yet, and it is loaded into every session from now on. Go through it section by section - a few plain lines each,
the rules in their own words - and ask what is wrong or missing; correct CLAUDE.md (or the `.claude/rules/` file
the point belongs in) on the spot. The places where the writer had to choose:
- **Git:** "work on a side branch; commit and push there without asking once pytest is green; a docs-only commit
  needs no pytest; the user merges into `dev` and `main`". Open: may a session commit handoff and doc changes
  straight on `dev`, as sessions did until now?
- **Parallel sessions:** "leave files you did not create alone"; a second session that edits code works in its
  own worktree; the speed line's A/B "with a WIP commit or a worktree" (the old text said `git stash`, but the
  stash is shared between sessions).
- **Left out as outdated:** the 2560x1440 / fullscreen window notes, "ask before committing" (replaced by the
  user's 2026-11-16 rule), "an algorithm (not learning) decides where and what" (FSM or clone is open now), two
  test gotchas that no longer match the code.
- **Taken from memory and REWORKS.md, not from the old handoff:** the Lie Detector as an account flag that
  measures nothing; "not arguments against a design: account risk, being reported"; the pinned bench for the
  speed line.
- Two proposals of the review are still unanswered: commit subjects under 72 characters with the details in
  the body, and `/goal` for executor sessions (claude_architecture.md, section 4).

When the skim is done, delete only this paragraph with its list (from "First in the next session" down to this
line) and row 0 of the table - the rest of START HERE stays - and go on with step 2.

Row 0 of the order table: `| 0 | Skim CLAUDE.md with the user (the block above) | any | FIRST | - |`

## 2026-11-21 - the kept replay of the bank (moved from HANDOFF.md)

- **`tools/perc/track/`** (untracked in the main folder, left by the tracker plan session that was stopped on
  2026-11-17): the hindsight truth and the scoring prototypes. Step 2's prompt ports and commits it.
- **The Field South of Ellinia:** about 20 % of the play area is off the scene model (the background's light
  rays) although the map counts as clean; not investigated.
- `data` is merged into `dev`. `tracker` is an old pointer: step 2 resets it to `dev`.
- Step 2 (`docs/prompts/tracker-before.md`, Opus high) DONE 2026-11-21 on `tracker`: REPORT-track-before.md.

## 2026-11-21 - the moving-scenery plan session (moved from HANDOFF.md)

Row P0 of the order table, as it stood: `| **P0** | **The moving-scenery plan session: a design for both moving backgrounds behind the mobs and Perion's clouds in front of them -> `PLAN-moving-scenery.md` filled, PROPOSED until the user's OK.** The ideas in it are optional (the user: a fresh look) | Fable, max | **NEXT**, on `dev`. GPU prototypes: not while the user records | the block at the bottom of `PLAN-moving-scenery.md` |`
DONE 2026-11-21: the plan is filled (PROPOSED), its tools are on branch `moving-scenery` (e25a820).

- **Moving scenery = two problems, one plan, P0 (2026-11-21).** (1) Moving backgrounds BEHIND the mobs (sky
  clouds, light rays, portals): they should stop bothering perception; (2) Perion's clouds IN FRONT of the mobs:
  mobs found through them, or "covered by cloud" as a fact. `PLAN-moving-scenery.md` = goal + facts + the
  planner's prompt; the ideas from the conversation that set it are marked OPTIONAL - the user wants a Fable max
  session to take a fresh look and design a solution for both. The tracker is designed on the 13 sound captures
  until it is built.
- **The Victoria Road forest maps are "clean" yet not sound** (REPORT-track-before.md section 3): moving clouds
  in the sky (Henesys side), the light rays (The Field South of Ellinia), an animated portal - 80-93 % of the
  scenery explained, against >= 95.6 % on caves / dungeons / the subway. Not investigated further.
  (Investigated 2026-11-21: nothing moves there - PLAN-moving-scenery.md, "What was measured" 2.)
- Parked without a date (the list as it stood): Perion's moving clouds, wide maps, by-eye validation of every map
  (PLAN-data Sessions 2-3: only its automatic half runs, inside step 2's prompt), the one gate list on the bank,
  the CPU mode.
- **The footage for the tracker (recorded 2026-11-21).** `20261121_000219_2#0`: **Line 1 <Area 1>, 30.6 minutes
  of the user's farming, one stay** - 110,082 frames at 60.0 a second, 0 dropped, 10.8 GB; 835 presses of `q`,
  679 of `z` (pickup), 130 of `e`, 30 of `w`, potions 62 MP / 25 HP; no pet, other players on the map, one 1.2 s
  pause at 1,476 s (the game lost focus). `20261120_235747_1#0`: the same map, 4.2 minutes, 0 dropped. Bank: 19
  recordings, 50 captures, 93 minutes, 31.9 GB (F: ~240 GB free). Before these two the longest farming capture
  at the full rate was 2.9 minutes.
- **Loot scenes 1-2 were answered from the 30-minute capture** (PLAN-loot.md section 13's result block): a drop
  left alone lies 2 minutes (40 of 40 went 118.5-128.5 s after coming to rest, removed in rounds ~10.1 s apart;
  none earlier), it fades out in place over ~1 s; our own pickup = a hop up toward us for ~0.5 s, then a short
  fade, from within ~50 px at the drop's height. Tools: `tools/loot/life_capture.py`, `end_sheet.py`; the replay
  rows (every 3rd frame) are in `F:\dev\maple-corpus\work\20261121_000219_2#0\replay\loot3.jsonl`.
- **`docs/game_rules.md`**: the game's rules as v83 code has them, in px and seconds, each with
  its source line and the client-file field it reads - sections A-K (our movement, being hit, mobs' movement, a
  mob that was hit, spawning, our attacks + every Warrior / Spearman skill in the client files, EXP, drops,
  potions, the camera, clocks) and three tables (every mob.json / map.json / Physics.img field -> its rule; our
  code against the rules; the questions). `tools/cwdata/export.ps1` now also exports `Skill\130.img.xml` and
  `String\Skill.img.xml` (re-run clean; `assets build` not re-run). **Open = its table 3, 21 questions.** The
  ones that shape the next sessions: how a mob with aggro moves and attacks is in no source (HeavenClient has
  the flag only); mob movement exists only in HeavenClient's approximated physics (top speed (speed + 100) x
  0.625 px/s, a decision every > 1.6 s, knockback ~27 px in 0.25 s); the walk range `rx0`/`rx1`, `fs`,
  `summonType`, `mobRate` are read by no source; Cosmic's respawn numbers (a round every 10 s, 75 % of the spawn
  points with one player) are that emulator's config and design; Classic World's skill list is not v83's; which
  skills are on `w` / `e`.
- The kept replay's tools, as listed: `tools/perc/track/` (`score.py --pool`, `e12_why.py`, `sound.py`,
  `sheets.py`, `oracle.py`).
- `dev` holds everything: the rules write-up (`rules`) and this file layout (`claude-arch`,
  claude_architecture.md) were merged into it on 2026-11-21, fast-forward, on the user's word. Both branches can
  be deleted; the `claude-arch` worktree is already removed. One other worktree is registered: `wt64`, detached
  at 64f9713, in another session's scratchpad - not this layout's; leave it to that session.
- `tracker` (step 2: the ported `tools/perc/track/`, REPORT-track-before.md) was merged into `dev` on 2026-11-21,
  fast-forward, on the user's word; both point at the same commit. `data` is merged into `dev`.

## 2026-11-21 - `moving-scenery` merged into `dev` (moved from HANDOFF.md)

- `moving-scenery` (e25a820, off `dev`, pushed, not merged): `tools/perc/scenery/` only - the plan session's
  measurements and prototypes. The plan's executor steps continue on it.
  (Merged into `dev` the same day, on the user's word: `/handoff push everything to dev`.)

## 2026-11-21 - moving-scenery step 1; finished items (moved from HANDOFF.md)
| 1 | The rules write-up -> `docs/game_rules.md` | Opus, high | DONE 2026-11-21, merged into `dev` | - |
| 2 | One replay of the bank, kept, + today's tracker scored on it -> `REPORT-track-before.md` | Opus, high | DONE 2026-11-21, merged into `dev` | - |
| P0 | The moving-scenery plan session -> `PLAN-moving-scenery.md` | Fable, max | DONE 2026-11-21: the plan is filled, **PROPOSED until the user's OK**; its tools are merged into `dev` | - |

- **Loot scenes 1-2 are answered** (PLAN-loot.md section 13's result block): a drop left alone lies 2 minutes
  and fades out in place; our own pickup = a hop up toward us, then a short fade.

- **Left unknown by PLAN-moving-scenery.md:** animated objects (76 maps, under 0.8 % of the play area) and
  portals (its optional step 7); why a few moving backs creep against their law (followed each frame: harmless).

- **PLAN-loot.md:** part 1 (perceive drops) is done and merged; part 2 (use them) is inside the tracker rework.

## 2026-11-22 - another bot reviewed: maplestory-automation

- **What it is:** github.com/jeffreycao1998/maplestory-automation, cloned for reading only to
  `C:\Users\Yoav\dev\maplestory-automation` (no licence: ideas, never code). A Magic Claw training bot for GMS
  Classic World, built by Claude subagents in 3 days (2026-10-23..25, 47 commits): 12.6k lines (5.6k of them the
  app: GUI, setup wizard, updater), 637 test functions, never run against the game ("Claude never runs the bot
  against the live game"). Perception: OpenCV template matching of client sprites, 8 templates a tick, a 15 Hz
  loop; on its one labelled frame 3 of 6 mobs at 256 ms a frame (4 of 6 with all 14 templates; its own report:
  fails its 90 % gate). Tracking: none (last frame's boxes only narrow the next search). Navigation: the minimap
  dot in minimap fractions; jump / drop links typed in by hand or proposed from a measured jump. Keys: SendInput
  scan codes, fixed tap lengths, its random reaction delay (0.08-0.20 s) off by default.
- **Verdict given (2026-11-22):** ours better on perception, tracking, navigation, execution and speed; theirs
  better as an installable product (setup wizard, updater, OCR) and in its key-release plumbing.
- **The ideas taken, each in the phase the user put it in** ("1,2,3 are the best 4,5 nice to have"):
  1. *Perception, to plan and execute (the wide maps):* `src/maplebot/perception/map_reference.py` places a
     scrolling minimap on the map's saved minimap picture: several textured patches must agree on one shift
     (`configs/map-tracking.yaml`: 17 px patches scoring >= 0.92, at least 4 agreeing within 1.5 px), else the
     place is unknown - never the last one. Ours (`nav/localize.py`) measures the window and follows a tall
     map's rows (Ant Tunnel IV); sideways scrolling is untested.
  2. *The Execution rework:* `src/maplebot/controls/controller.py`: a key is counted as held before the OS call
     and forgotten only once its release succeeded; pause takes the same lock that presses keys, so a tick in
     flight cannot press again after it; a release at interpreter exit; after a resume our facing is unknown again.
  3. *The tracker / data model:* `src/maplebot/behavior/targeting.py` casts only at a mob whose feet sit at our
     platform's height at the mob's x (from the footholds), and not when another platform explains its feet as
     well: a mob on the platform below is out of reach even when it looks level with us.
  4. *The Execution rework:* the same controller's dead-man thread (`_watch_movement`): a movement key held and no
     tick for the set time -> everything released, "Movement input lease expired: capture/decision loop stalled".
     Ours: `runtime/keys.py` holds the brain's keys, and auto-repeats the last one, until the game loses focus;
     the hunt loop (grab -> perceive -> brain) is one thread, and dxcam's `get_latest_frame()` waits forever for a
     new frame. The recorder never blocks it (queues). The release time: from the longest normal tick of live
     hunts (`total_ms` in ticks.jsonl). Closes the keys half of "there is no capture watchdog".
  5. *Perception, lower priority (nice to have):* `src/maplebot/perception/interruptions.py` pauses on any large
     window in the middle of the screen (a crude shape test). Ours finds only the Lie Detector (4 title pictures);
     the client's own UI pictures, cut 1:1 the same way, would find other windows: a stop + siren, and "covered by
     a window" for the tracker. Asked, not answered: which windows pop up uninvited while farming in Classic World.
- **Offered, not placed by the user:** a stop when HP stays unreadable (`brain/v2/reflexes.py` skips the potion
  and the HP stop while `hp_now` is None; theirs: `supervisor/watchdogs.py`); a wider ledge margin while a mob is
  within 100 px (their knockback margin, `behavior/machine.py`), asked as a game question.
- **Already ours, not taken again:** a hold-out group scored once (PLAN-data); the brain against the user's own
  keys on footage (PLAN-data's limits, above); reaction delays (the "humanness report" offer, above);
  fall-through footholds (`docs/game_rules.md` question 3).

## 2026-11-24 - the data-model discussion, as proposed before docs/state_model.md and PLAN-tracker.md replaced it (moved from HANDOFF.md)
### Proposed by Claude in the planning sessions (the user works along it; not OK'd as a whole)
- **OK'd 2026-11-23 with the tracker plan's prompt (discussed 2026-11-21..23): no guessing.** The user: "we simply shouldn't try
  to guess, at all ... We see the actions with perception and we act upon them"; a human farming "doesnt have
  memory of the exact location of every mob it has seen, he is basically looking at the map and following a set
  of rules"; "the data model has to be chosen before designing tracking". What follows from it:
  - **The data model = the map's graph + what is on screen now.** The graph is fixed per map and exists
    (`nav/navmap.py`: platforms and ropes = nodes, walk / jump / drop / climb links = edges; 364 of 364 maps
    build, portals are not edges). Per frame, for every mob, drop, other player and us: what it is, where on the
    graph (platform + place along it), which thing of the previous frames it is, how it is seen (clear, or
    covered by what). Plus the events since the last frame: spawned, hit, died by our last hit or not, dropped,
    picked up, we got hurt = the training labels and the scoreboard. **Plus every attribute and fact of the
    world state (the user, 2026-11-21):** our move speed, jump speed, current weapon range, and the like for
    mobs and the map, each with its source (`docs/prompts/tracker-plan.md`, Part 1).
  - **Out of the tracker:** behaviour predicted from assumed server rules (respawn, aggro, mob AI). Its inputs =
    perception + static / calculated data; predicting where a thing is from what was seen and what covers it is
    allowed (the user, 2026-11-23). A short cover = a few seconds, up for debate. **The goal (the user,
    2026-11-23):** very fast, very accurate, all of perception into the model, the frame rate not lowered or as
    little as possible. **Dynamic values** (skills and keys, move speed, jump, weapon reach...) change during
    play: the session lists them and decides how each is set. **Memory is IN (the user, 2026-11-23: "we
    definitely need memory, this needs to be designed in the tracker session")**, together with mobs that die
    under cover and drops that vanish out of view - the session designs it (`docs/prompts/tracker-plan.md`).
  - **Position (the user leans to it, 2026-11-23):** node + place along it, the raw map (x, y) kept beside it;
    placement types standing / air / rope / flying, one rule for every kind (OK'd); "on our platform" = a derived
    fact (same floor = joined by walk links), not a field.
  - **No simulator engine now** (the user, 2026-11-22: "there might be an engine down the line, but after
    tracking and at least full fsm behavior"). A clone learns from recordings (the state + the user's keys);
    FSM and clone are benchmarked in live runs counted by the tracker's events. The viewer stays.
  - **Kept from the earlier list:** the same tracks live and from a recording, nothing tied to the scripted
    brain or one class; the hindsight twin as the truth (`tools/perc/track/oracle.py`); perception one-way.
  - **Left to the session:** how long "a short cover" is, and the drops rule under "Decided by the user" (an
    input to the memory design).

## 2026-11-24 - tracker step 7 done (moved from HANDOFF.md)
The order table's step-4 status, as it stood before step 7's handoff:
**step 2 DONE 2026-11-24, gate met, merged into `dev` (0e68464)**: `maplebrain/track/graph.py` (the plan's "Step 2"); its rebuild stays a worker thread (the user: "keep same thread"). Step 1: see the plan (its gate missed, on `tracker-build`); step 3 waits for the Line 1 capture and step 1's labels; step 7's footage is filed

Waiting on the user, the footage line as it stood (the quickslot footage was filed 2026-11-24):
- **Its footage** ("Footage asked of the user"): 5 minutes of farming on Line 1 (step 3); 1-2 minutes of the
  quickslot bar with a skill on a key, an amount at 0, a tooltip, a window over it (step 7); welcome: a map with
  flying mobs, an Ant Tunnel map (the buff ask is dropped: the warrior has none).
The order table's row 3 (the tracker plan session, done):
| 3 | The tracker plan session, in two parts: (1) the data model -> `docs/state_model.md`, stop for the user's OK; (2) the tracker that fills it -> `PLAN-tracker.md`, PROPOSED until the user's OK. Take along: per mob, on our platform or not (Open items, "Ideas from another bot") | Fable, max | **DONE.** Part 1: `docs/state_model.md`, OK'd by the user 2026-11-23. Part 2: **`PLAN-tracker.md` APPROVED 2026-11-24** (questions 1-7 answered, 40 % kept, question 8 postponed to step 5) | done (the prompt, `docs/prompts/tracker-plan.md`, is in git history) |

What the next sessions build on, the moving-scenery paragraph:
- **`PLAN-moving-scenery.md` (steps 1-5 DONE 2026-11-23 and merged into `dev`; each step's numbers under its
  heading there; steps 6-7 wait for footage).** The forest
  maps hold no moving scenery: the export decoded the sky's colour wrong and Ellinia's light rays are an ADDED
  layer - both right now (`export.ps1`, `scene.py` on `moving-scenery`): 9 of 9 forest captures sound (model
  96.3-99.7 %, the kept replay re-made), the live fit = the prototype's on Forest S of Ellinia, `gate.py` SAME. A moving back keeps its exact
  colours and goes `5 x rx` px a second along the map: drawn in and followed each frame, the fit finds what
  stands in front of it (+27 % sightings on Kerning's construction site, none lost). Perion's clouds in front =
  the client's 7 weather cloud pictures (42 maps), each cloud at its own constant opacity and speed, never
  opaque: undone, the fit finds the mobs under them (174 of 174 test mobs). About +3 ms a frame on Perion. After
  steps 1-5, 82 of the 95 refused maps hunt. Tools: `tools/perc/scenery/` (its README); results and by-eye
  sheets: `F:\dev\maple-corpus\work\scenery\`.
Open items, resolved:
- **The local scenes were stale until 2026-11-21** (PLAN-moving-scenery.md step 1, "Found on the way"): only
  the gate clips' 5 maps had the fit's front planes, so every other map's live hunts and replays ran without them;
  all 233 built now (+7 % sightings on Ant Tunnel I, up to +62 % on the forests).
Decided by the user, the entries kept elsewhere now (rules files, the finished plan):
- **v83 is the rulebook (2026-11-20):** "no guessing or measuring v83 client is more than good enough, the server
  behavior hasn't changed that much over the years and certainly would not affect bot behavior - all the concepts
  are the same". Game rules come from v83 code + our client files, never from guesses, and measuring them from
  footage is not a precondition. Sources: HeavenClient (the movement of our character AND of the mobs - the
  client simulates both) and Cosmic (the server's side - respawn, EXP, drops), cloned to
  `C:\Users\Yoav\dev\v83-ref\` (HeavenClient 0daa69d, Cosmic fec53bc; reading only, both AGPL-3.0).
- **Graphics settings (2026-11-21): small damage numbers, own skill effects 20 %, other players' 0 %.** The
  standard from now on; the tracker is designed on footage at these settings. Captures at them: the two Line 1
  captures below (no label says so; checked by eye against a normal-settings capture: no burst over our character
  at `q`, smaller digits) and `20261119_210307_1#0` (label `new-settings`). Everything older = normal settings.
- **Moving scenery = two problems, one plan, P0 (2026-11-21).** (1) Moving backgrounds BEHIND the mobs: they
  should stop bothering perception; (2) Perion's clouds IN FRONT of the mobs: mobs found through them, or
  "covered by cloud" as a fact. The tracker is designed on the 13 sound captures until the plan is built. The
  plan OK'd 2026-11-21 ("execute moving-scenery plan"); its three questions are still open.

What the next sessions build on, the game_rules bullet in full:
- **`docs/game_rules.md`**: the game's rules as v83 code has them, in px and seconds, each with its source line
  and the client-file field it reads (sections A-K, three tables). **Open = its table 3, 21 questions**, among
  them: how a mob with aggro moves and attacks is in no source; the walk range `rx0`/`rx1` is read by no source;
  Classic World's skill list is not v83's; which skills are on `w` / `e`.

## 2026-11-24 - tracker-build's branches (moved from HANDOFF.md)
  `tracker-build-graph` (step 2) is merged into `dev` (0e68464), not yet into `tracker-build`: merge `dev` in there
  (PLAN-tracker.md changed on both: keep both sides). Worktree `.claude/worktrees/graph` (links `assets/scene` to
  the main folder's; its local `dev` is behind `origin/dev` - pull it) can be removed.
  `tracker-build-slots` (step 7) is merged into `tracker-build` (df8b20c) and can be deleted; worktree
  `.claude/worktrees/slots` can be removed.

## 2026-11-24 - the tracker plan's prototype numbers, moving scenery, the truth's check (moved from HANDOFF.md)
  The plan: every part has a prototype that ran from the kept replay (`tools/perc/track/proto_*.py`, branch
  `tracker-plan`; outputs in `F:\dev\maple-corpus\work\track-plan\`). Mobs, 13 captures: found 98.7 % (today
  96.3), the id kept across a cover 93.4 % (78.5), 1,022 id changes (2,232) - by keeping the places an unseen
  mob can be and dropping those that show the scenery, 4 s at most when nothing can be checked. Drops 746, none
  lost and found again; every HP / MP / EXP step explained; the 8 hotkeys read exactly on every frame; other
  players by name tag.
- **`PLAN-moving-scenery.md` (steps 1-5 DONE 2026-11-23, merged into `dev`; steps 6-7 wait for footage):** the
  forest maps sound, moving backs drawn in and followed, Perion's clouds undone; 82 of the 95 refused maps hunt.
  Each step's numbers under its heading there; tools `tools/perc/scenery/` (its README).
  (The kept replay:) The truth checked by eye on 60 cases: gaps 21 right / 0 wrong / 19 can't
  tell (mostly off screen), ends 15 / 3 / 2; its chains are kept on disk (`cache.py`).

## 2026-11-25 - tracker step 3 and the slope fix's start (moved from HANDOFF.md)
From the order table's row 4 (PLAN-tracker), replaced by the slope fix's result:
**Step 3 DONE 2026-11-25, accepted by the user on try 2's numbers** (no try 3; carry-overs: the steep-slope step rule -> its own small session now (the user: "lets fix the slopes"), L2's re-grade -> step 4b, the whole frame's +0.3 ms -> step 9: the plan's "The user's decision") (f97dd4e, 48cbcb5; the plan's "Step 3, try 2"): the user's answers built (5 px on slopes, flyers never stand, `edge` first, `first_pose` apart; 29 L1 bounce mobs relabelled, L2's second covers `also` in the bank's files); MET: the 13 captures' rows, the feet (jolts 550 <= 556), the live path (shadow = replay 100 %, GPU = bitmaps 100 %, new kept replay `track_s3`), `gate.py` SAME; MISSED: L1 97.57 % (99), L2 13 of 16 (90 %), L3 19 of 22 (95 %), the tracker's p50 1.04 ms (1.0) and the frame +0.97 ms (+0.3). **Next: the slope fix (main folder), step 4a beside it** (worktree `.claude/worktrees/drops`, branch `tracker-build-drops`, links `.venv` / `runs` / `assets/scene`), **then 4b**; 5 / 6 / 8 follow the plan's table
From Branches: `tracker-build` ... **the main folder is on it** (at 48cbcb5, pushed) ... No worktree is registered now.

## 2026-11-25 - tracker step 4b (moved from HANDOFF.md)
From HANDOFF.md:
## START HERE (2026-11-25): `PLAN-tracker.md` is APPROVED - steps 1, 2, 3 and 7 DONE; the slope fix DONE (L1 98.98 %, accepted); 4a running, 4b next
From HANDOFF.md:
**step 2 DONE 2026-11-24, gate met, merged into `dev` (0e68464)**: `maplebrain/track/graph.py`; its rebuild stays a worker thread (the user: "keep same thread"). **Step 1 DONE** on `tracker-build` (try 3, 86f6ff3: its plan section). **Step 7 DONE 2026-11-24, gate met** (L7's gate reworded by the user), merged into `tracker-build` (df8b20c): `perception/slots.py`, FrameFacts v7 `slots`, `track/us.py` (the plan's "Step 7"). **Step 3 DONE 2026-11-25, accepted by the user on try 2's numbers** (carry-overs: L2's re-grade -> step 4b, the whole frame's +0.3 ms -> step 9: the plan's "The user's decision"). **The slope fix (3's carry-over 1) DONE 2026-11-25, accepted by the user at L1 98.98 %** (71cc992; the plan's "Step 3, the slope fix"): the step = 1 px + the foothold's own rise, rounded up to a whole pixel; case 124 relabelled `stand`; every row met (hops 0.47 % / 0.175 %, the 13 captures' rows and jolts 550 unchanged) except **L1 775 of 783 = 98.98 % (99 %: missed by one case)** - cases 155 and 184 are not slope steps (a 6 px step for 1 px, 4 for 3 on near-flat ground). **Step 4a runs beside it** (worktree `.claude/worktrees/drops`, branch `tracker-build-drops`, its own session), **then 4b**; 5 / 6 / 8 follow the plan's table
From HANDOFF.md:
  bottom two rows (y 698-699) are the HUD's edge and are not masked; our own tag is in the tag list on 1,179
  frames of the 30-minute capture where `FrameFacts.tag` is empty.
From HANDOFF.md:
- **When `tracker-build` merges into `dev`:** CLAUDE.md's code map gets `perception/slots.py` (the hotkey reader)
  and a `track/` row (the new tracker: `graph.py`, `us.py`, `mobs.py`, `kinds.py`, `evidence.py`, `state.py`).
- **The tag list is not only players** (step 3, try 2): our own tag (merged with a mob's) and mobs' own name tags
  are in it, and the mob tracker takes each as a player's box (L2 57, 61) - step 4b's tag sorter parts them.
From HANDOFF.md:
- `moving-scenery`: steps 1-5, merged into `dev` 2026-11-23 (9085f5b); nothing on it is missing from `dev`.
- `tracker-plan` (2026-11-24): the plan session's tools - `tools/model/` (Part 1) and the prototypes in
  `tools/perc/track/` (Part 2); **merged into `dev` 2026-11-24 on the user's word** (8f00b8e), can be deleted.

From HANDOFF.md:
  71cc992, the slope fix, pushed). `dev` is merged into it (steps 2 and 7 are in); a step that runs beside another
  works in its own worktree on `tracker-build-<step>` and is merged back. Registered: `.claude/worktrees/drops` on
  `tracker-build-drops` (step 4a, off ff01379 - it does not have the slope fix yet).
From HANDOFF.md ("What the next sessions build on", compressed there):
- **The kept replay + the "before" numbers (`REPORT-track-before.md`, branch `tracker`).** Today's Perceiver,
  unchanged, over every frame of 23 captures (204,131 frames, 2.5 GB) in `F:\dev\maple-corpus\work\SESSION#K\track\`:
  per frame the camera, us, the fit's mobs, today's tracks and looks, drops, patches and the two bitmaps - a
  prototype runs from it with no GPU (`tools/perc/track/dump.py`, `load.ticks`). Perception is **sound on 13
  captures** (caves, dungeons, both Line 1); not sound on the 9 forest captures (PLAN-moving-scenery.md's step 1
  makes them sound) nor on Cave of Evil Eye III (camera lost). Today's tracker's numbers on the 13 stand beside
  the prototype's in PLAN-tracker.md. The truth's chains are kept on disk (`cache.py`). **Two scene builds in
  it:** re-made on the full build = the 9 forest captures + Ant Tunnel I; the other 8 stay as they are. A new
  kept replay of any capture may be made on today's build, into its own folder, never over the old one (the user,
  2026-11-24: the "no re-make" of 11-23 meant the `--frames-png` recordings under `runs\`; PLAN-tracker stop rule 5).

## 2026-11-26 - tracker step 4b try 2 (moved from HANDOFF.md)
From HANDOFF.md:
**Step 4b built and STOPPED 2026-11-25** (afcf13d, the plan's "Step 4b, 2026-11-25"): `track/players.py` (the tag list sorted, players followed by the tag's width, two tags side by side split, pets sorted out), `track/us.py` (our feet and place + every SelfState stuck case as a test), the mob tracker's covers from the sorted tags; the port exact (1,095 of 1,095 tracks). Met: the 2 s cover (29), the stuck cases, L2 on the 16 (93.8 %: step 3's carry-over 2). Missed: L5, L1 us, SelfState, our feet known, the ms - **the user decides** (Waiting on the user).
From HANDOFF.md:
  reference; their numbers are its measurements. **Built so far** (`tracker-build`): the graph and placement (`track/graph.py`, step 2), the
  hotkey reader (`perception/slots.py` + `track/us.py`'s slots, step 7: every key's item / skill and amount, exact
  or "unreadable" - a fade, the cursor, a window - never a wrong item; ~0.016 ms a frame, the bot speed unchanged);
  its pictures come from `tools/cwdata/export_slots.ps1` (called by `export.ps1`) -> `assets build` ->
  `assets/mcw/slots`; the mob tracker in shadow (step 3: `track/mobs.py`, `kinds.py`, `evidence.py`, `state.py`; the
  Perceiver runs it beside world.py, nothing reads it; `tools/perc/track/replay_mobs.py` grades it from a kept
  replay); us and the other players in shadow (step 4b, stopped: `track/us.py`, `players.py`; the mob tracker's covers
  read their sorted tags; `tools/perc/track/replay_players.py`); the drops (step 4a: `track/drops.py`, graded from the
  kept replay by `tools/perc/track/replay_drops.py`; not called live yet). **Found:** mobs move at 2 x the v83 rule's speed (noted in `docs/game_rules.md` C1); the
From HANDOFF.md:
- **Found by step 4b (PLAN-tracker.md "Step 4b"):** a name tag with a medal is 19-22 px tall (ours 17), so "feet =
  the tag's top - 1" puts such a player 2-5 px over the floor; the graph's rope rule takes a fall or a jump past a rope
  as `rope` (no motion test); ~20 L1 "us" cases are jump frames labelled stand from one frame (strips were made only
  near ropes); live, every extra GPU round trip costs ~0.4 ms (the transfer back waits on this driver).
From HANDOFF.md:
- **Found by step 4a:** the 2026-11-18 captures had the pet "Snail" out (it loots near us); a pickup hop is taken from
  ONE sighting 12+ px over the drop, so an item flying past can end a drop that stays (1 of 746, accepted).

From HANDOFF.md:
- **`perception/perceiver.py`'s line endings** were rewritten by step 3's try 1 (85547b9: 468 / 444 lines in `git
  diff --numstat`, 24 real): harmless, noise in its diffs.

From HANDOFF.md:
- **The chat was open** in the 2026-11-18/19 exploration captures (mobs behind it seen through it or lost).

From HANDOFF.md:
- **PLAN-data's camera stop rule (2026-11-21):** counted from the first fix after a portal to the exit fade (the
  ~1 s blind start and the fade do not count) - OK'd as read in REPORT-track-before.md section 3.

From HANDOFF.md:
  step 3b, pushed). `dev` is merged into it
From HANDOFF.md:
- **Step 4b's five questions** (PLAN-tracker.md "Step 4b", "For the user"): L5 (the prototype's own rules: 85.1 % found,
  node 89.3 %) - accept or change rules; L1 us 83.5 % - relabel ~20 jump cases on strips + a motion test in the rope
  rule; SelfState 95.81 %, our feet known 97.04 %, the live 0.7 ms - accept or what.
From HANDOFF.md:
- **Its footage** ("Footage asked of the user"): welcome: a map with flying mobs, an Ant Tunnel map. Step 3's new
  kept replay of `20261120_235747_1#0` is made (`work\20261120_235747_1#0\track_s3\`, f97dd4e; stop rule 5); the
  buff ask is dropped (the warrior has none).

## 2026-11-26 - tracker step 4b try 2 (moved from HANDOFF.md)
From HANDOFF.md:
**Step 4b, try 2 STOPPED 2026-11-26** (3c437ef, the plan's "Step 4b, try 2"): the user's answers built - "not yet known" under 6 sightings, feet from the tag's top (a 21 px medal tag: its bottom), pets by the 75th percentile of a track's body heights against 50 px (measured first), L1J (18 "us" jump labels stand -> air on strips), a rope motion test, the body question in the mob tracker's one GPU transfer. Met: step 3's rows and the hops gate unchanged, one transfer a frame. Missed: L5 (found 92.8 %), the cover (33), L1 us 84.62 % (93.41 % without the motion test), the ms (0.7) - **the user decides** (Waiting on the user). SelfState 95.81 % and our feet known 97.04 % accepted (try 1).
- **Step 4b, try 2's four questions** (PLAN-tracker.md "Step 4b, try 2", "For the user"): pets (75th percentile, a
  share, or first the association: an owner's track taking its pet's box) and the cover with them; L1 us (drop the rope
  motion test: 93.41 %, this frame's step: 92.86 %, keep: 84.62 %); the ms (accept ~0.8, or a cheaper body question).

## 2026-11-26 - tracker step 4b try 3 (moved from HANDOFF.md)
**Step 4b, try 3 STOPPED 2026-11-26** (d8f4248, the plan's "Step 4b, try 3"): the user's answers built - design 1 "clean sightings teach, crowded ones only follow" (a track with a sure width continues only on its own width; names run together split by the widths known; width, body height and class learn only from tags standing alone), a rope grabbed only with up / down down (our keys known; live: the plain rule), the rope speed test gone (players too: no difference on L5), a settled track not asked the body question. Met: pet / player 2.52 %, the node 96.5 %, step 3's rows (L2 16 of 16), the hops gate. Missed: players found 85.4 % (95.8 % if `unsure` were "not yet known"), non-players 2.04 %, the cover 34; L1 us 95.05 % (accepted at the key rule); the ms live 0.6 - **the user decides** (Waiting on the user). SelfState 95.70 %, our feet known 97.04 %.
- **Step 4b, try 3's five questions** (PLAN-tracker.md "Step 4b, try 3", "For the user"): `unsure` (under 5 alone body readings) as "not yet known" (95.8 % found) or a miss (85.4 %); non-players 2.04 % (a light pillar, medal tags); the cover 34; the ms line (us_players p50 0.6 live); "FreakyRafiki" (a name cut by scenery learned as a narrower width).

## 2026-11-26 - tracker steps 3b, 4a and 4b try 4 (moved from HANDOFF.md)

**Step 4b, try 4 STOPPED 2026-11-26** (a46b6d8, the plan's "Step 4b, try 4"): the user's answers to try 3 built - `unsure` graded as "not yet known" (try 3 then meets players found, 95.8 %), the cover as a rate (try 3 9.6 %, try 4 5.8 %: met), non-players (2.04 %) and "FreakyRafiki" accepted; the cheaper body check A (asked every 4th frame) + B (an early settle from 8 readings) MISSES players found (92.8 %; A alone 93.5, B alone 91.5) and saves little live (us_players mean 0.40 -> 0.37 ms, p90 0.8 both: the question costs per call, not per tag). Met: non-players 1.55 %, pet / player 4.49 %, the node 96.6 %, L1 us 95.05 %, step 3's rows, the hops gate - **the user decides** (Waiting on the user).

**Step 3b DONE 2026-11-26** (the plan's "Step 3b, try 3" and its answers): the mob tracker takes the fade's direction (a die pose at >= 0.99 = a death, under it fallen = a death, rising / flat = the live mob keeping its feet, on a remembered track held one sighting; a faint birth is "faded in" only while its opacity rises) - 0 fading-in splits, one id 92.33 %, extra ids 994, jolts 524, every step-3 row met; `track/spawns.py` + `state.SpawnPoint` in shadow: 585 of 594 faded-in mobs traced to one point (98.5 %), sheet 29 of 30, live rows = replay rows (15,211 of 15,211), 0.045 ms live. **Step 4a DONE 2026-11-25, accepted by the user as it is, merged into `tracker-build`** (the plan's "Step 4a, 2026-11-25"): `track/drops.py` (proto_drops ported; "we took it" = the pickup key DOWN in the window; from_mob from the mob tracker's deaths), the port exact (746 of 746); 746 drops, L6 97.4 %, exactly one death 88.5 %, ms p50 0.197; accepted misses: 35 pickup hops without our key down (the pet "Snail" on the 2026-11-18 captures) and 1 false "gone" (a passing flight read as a pickup hop). Not in the live frame yet (no key events there).

- **Step 4b, try 4's three questions** (PLAN-tracker.md "Step 4b, try 4", "For the user"): the body check - try 3's sampling (95.8 % found, us_players live mean 0.40-0.46 ms), A alone (93.5 %, -0.04 ms) or A + B (92.8 %); the ms line (us + players live p50 0.2-0.5, p90 0.8, p99 1.0); the delay with A (a class known p50 0.65 s later).

## 2026-11-26 - tracker step 5a handoff (moved from HANDOFF.md)
From "The order from here":
| **P0.1-5** | **The plan's steps 1-5, one executor session each:** 1 the pictures right (the forest maps sound), 2-3 moving backs drawn and followed (40 maps hunt), 4-5 Perion's clouds followed and undone (42 maps hunt). Steps 4-5 need the user's Perion recording | Opus (high) | **steps 1-5 DONE 2026-11-23**, the numbers each missed gate fell short on ACCEPTED by the user (PLAN-moving-scenery.md's status); merged into `dev` 2026-11-23 (9085f5b). Steps 6-7 wait for footage | `PLAN-moving-scenery.md`, "Session prompts" |

From "Decided by the user":
- **Game rules (2026-11-25): our footage > meowdb's Classic World guides > v83 code** ("replace cosmic game
  rules with meowdb when possible, observed data still beats server rules"). Done in `docs/game_rules.md`
  (source MW; a replaced rule kept, marked) + `docs/meowdb.md` (what the guides say, checked against ours).
  meowdb's swing formula is ours, `(10 + attackSpeed) / 16`; its 7.56 s respawn round lost to our measured ~7.1 s.

From "Open items":
- **Found by step 4b (PLAN-tracker.md "Step 4b, try 2"):** a pet's name tag is often taken by its owner's track (10 of
  13 L5 pets called players: the boxes merge and part - fixed by try 3's design 1); a spear attack stance reads 10-22 px between the legs; try 1's
  "the GPU transfer waits ~0.4 ms" was wrong - the GPU is idle there (a sync costs 0.03 ms), the cost is Python and
  torch calls (`ask_columns` 0.37 ms for one tag).

## 2026-11-27 - tracker step 5a, try 1's state and questions (moved from HANDOFF.md)
Replaced by step 5a try 2 (PLAN-tracker "Step 5a, try 2"). From the order table's status cell:
**Step 5a built in shadow, its gate MISSED on 3 rows** (b3d7bc2; the plan's "Step 5a, 2026-11-26"): met - the fill 83 of 83 within 3 points, 0 meters on a mob we did not hit, step 3's rows identical, L9's second look 100 %; missed - found on 94.1 % of L9's frames (meters hidden behind another meter or digits), tied 45 of 110 (0 wrong: the overlap guard and unread fills leave the rest; perception's one candidate alone 110 of 110), the reader's ms p50 0.101 (the frame +0.00). **The user answers the plan's 3 questions there; then step 5 (events, xhigh, with the meter) and 6 (facts + profile + Skill.img, medium) beside each other**

From "Waiting on the user" (answered 2026-11-27: found and the ms accepted, the tie "trust the candidate"):
- **Step 5a's 3 questions** (PLAN-tracker "Step 5a, 2026-11-26", "For the user to decide"): accept found 94.1 % or
  place a meter with no white end at its mob's expected box; the tie - the overlap guard as built (45 of 110 taught, 0
  wrong) or perception's one candidate among seen mobs (110 of 110); accept the reader's ms p50 0.101 or a speed pass.

From "Open items" (checked 2026-11-27 by step 5a try 2: 27,343 frames over 455.69 s, 0 dropped):
- **The user's `record --label assassin --label farming` (2026-11-26, from 20:07)** ran while step 5a's CPU jobs (8
  decoders, ~20:20-20:35) did: check that recording's dropped frames when it is filed (`corpus-check`).

## 2026-11-27 - tracker step 5a try 2 and its decision (moved from HANDOFF.md)
From the order table's step 4 row (replaced by step 5a's close, e9776a5):
**Step 5a:** try 1 (b3d7bc2) missed 3 rows - the user accepted found 94.1 % and the ms 0.101 and chose "trust the candidate" for the tie; **try 2 (02b473f, the plan's "Step 5a, try 2") built it and MISSED: L9's meters with a read fill tied 61 of 83 (73.5 %, >= 99 % asked), 0 wrong** - the 22 left are refused by the guard against unseen tracks (in 17 no hidden mob there carries a meter; in 5 one does, drawn at its own place; the candidate right on all 22); step 3's rows identical, bot speed 17.1 ms; the assassin report beside it. **The user picks (a) drop the guard / (b) refuse only where more meters than seen mobs (78 of 83) / (c) keep (61 of 83); (a) or (b) = try 3, an executor (Opus, medium) whose prompt the plan manager writes.

From "Waiting on the user" (the user answered (a), design 1 relaxed, 2026-11-27):
- **Step 5a's tie** (PLAN-tracker "Step 5a, try 2"; sheets `meter\sheet_guard_t5a2_0..1.png`): (a) drop the guard - the
  candidate decides (L9 83 of 83; risk: a hidden mob of one kind and pose within 3 px behind the seen one), (b) refuse
  only where more meters than seen mobs (78 of 83), (c) keep try 2 (61 of 83, never wrong). Claude's reading: (a).
- **The fade-in measured on Classic World: 0.82 s** (v83 E3: 0.32 s; PLAN-tracker "Step 3b, try 2") - into
  `docs/game_rules.md` E3 as observed? (not asked yet)
- **`PLAN-tracker.md` (APPROVED 2026-11-24): question 8** (EXP in the kill rule), put to the user by step 5's
  session. Questions 1-7 answered and written into the plan: observed data beats server rules, no pets, players'
  cover 2 s, no buffs / cooldowns for the warrior, HP x 1.24 = the warrior's passive; the empty-place rule 40 %.
- The "explained" reading of PLAN-data's stop rule (REPORT-track-before.md section 3), to confirm or change:
  map places the scene model misses on more than half of the frames that show them (what moves over the
  scenery does not count). PLAN-moving-scenery.md assumes it.
(The last three stay open in HANDOFF.md, shortened.)

From "Branches (2026-11-26)" (rewritten shorter, nothing dropped):
- `dev` holds everything: `rules`, `claude-arch`, `tracker` and `data` are merged into it (2026-11-21, on the
  user's word) and can be deleted. One worktree is registered that is not this layout's: `wt64`, detached at
  64f9713, in another session's scratchpad - leave it to that session.
- `moving-scenery` and `tracker-plan`: merged into `dev` (2026-11-23 / 11-24), nothing missing; can be deleted.
- **`tracker-build`** (2026-11-24, off `dev` at 8f00b8e): PLAN-tracker's steps; **the main folder is on it** (at
  step 5a try 2, 02b473f, pushed). `dev` is merged into it (steps 2 and 7 are in); a step that runs beside another
  works in its own worktree on `tracker-build-<step>` and is merged back. `tracker-build-drops` (step 4a) is merged into it (2026-11-25) and can be
  deleted with its worktree `.claude/worktrees/drops`. `.claude/worktrees/slots`: an empty leftover, deletable.

## 2026-11-28 - tracker step 6 built (moved from HANDOFF.md)
Next: step 5 (events, xhigh, with the meter; its prompt carries the user's changes of 2026-11-28 - it waits for the user's multi-hit footage, the plan's "Footage asked of the user" 5) and 6 (facts + the per-character profile, its form in design 9, + Skill.img, medium) beside each other** (each in its own worktree on `tracker-build-<step>`), **then 8**
- **`w` and `e` are skills the code does not know** (not in `Keys`); the bank's farming label counts only
  `q` / `c` until they are. Seen in the footage: q Power Strike, w Slash Blast, e Rush (PLAN-tracker.md
  measurement 6); the profile file of its step 6 is where they will live.
- **Polearm Mastery's level** (adds JenkinsJob's speed; PLAN-tracker design 9) - for step 6.

## 2026-11-28 - tracker step 6b: the old status row and waiting items (moved from HANDOFF.md)
The order table's row 4, status, before step 6b:
**Steps 1, 2, 3 (+ the slope fix: L1 98.98 %, accepted) and 7 DONE** (their plan sections; 2 is in `dev`). **Steps 3b, 4a, 4b DONE** (their plan sections; 4b: the plan's "Step 4b, close", 743c600 - A and B undone, try 3's sampling: players found 95.8 %, the cover 9.6 %, pet / player 2.87 %, the node 96.5 %, step 3's rows and the hops gate equal, the ms live p50 0.5 / p90 0.8 against the user's line 0.5 / 1.0; accepted: non-players 2.13 %, "FreakyRafiki", L1 us 95.05 %; a cheaper body call left for step 9). **Step 5a:** tries 1-2 and the user's answers: the plan. **The close (e9776a5, the plan's "Step 5a, close"): the guard against unseen tracks dropped (the user's (a), design 1 relaxed) - L9's read meters tied 83 of 83, 0 wrong; step 3's rows identical; bot speed 15.9 ms; STOPPED on a wrong tie outside L9** (Cave 7 frame 35601: the fit missed a Zombie Mushroom behind an Evil Eye, and the Zombie's meter was taught to the Evil Eye; over the 13 captures at most 36 of 15,809 readings carry an unseen track's fill; a track's HP rose 29 times, try 2 5). Part 2 (report only): the meters decide 50 of 994 fair id errors (11 against the tracker, ~8 right by eye) and 1 of 187 overlapped deaths. **Step 5a DONE (2026-11-28, the user: "keep" - (a) as built; the meters at overlaps dropped completely). Step 6 BUILT (2026-11-28, 804f341 on `tracker-build-facts`, the plan's "Step 6, 2026-11-28"): every row MET - walk 153.5 px/s, climb 123.8, the swing 0.862 s, potions +198 / +150, Bubbling x 2.02, `gate.py` SAME, tick 15.1 ms; two readings for the user (below); merged into `tracker-build` on the user's word. Next: step 5 (events, xhigh, with the meter; its prompt carries the user's changes of 2026-11-28 - it waits for the user's multi-hit footage, the plan's "Footage asked of the user" 5; it gives `track/measure.py` its `cast` / `mob_hit` / `mob_died` events in place of step 6's stand-ins)**, **then 8** (the stored tables, medium: needs 5). Step 5's session puts question 8 (EXP in the kill rule) to the user before it builds

Open items:
- **Step 6's two readings, for the user (PLAN-tracker "Step 6, 2026-11-28"):** the swing 0.862 s rests on the rule's stab length for "a press inside the swing" (0.878 with nothing from the rule); hits per kill (56 of one hit, 5 of two) comes from a stand-in for step 5's events. `w` / `e` are in JenkinsJob's profile now; the bank's farming label
  still counts only the attack and the plain attack (`Keys().swing_keys`).

Branches:
- **`tracker-build`** (2026-11-24, off `dev` at 8f00b8e): PLAN-tracker's steps; **the main folder is on it** (step 5a
  close, e9776a5, pushed); `dev` merged in (steps 2, 7); a step beside another works in a worktree on
  `tracker-build-<step>`, merged back. Deletable: `tracker-build-drops` + `.claude/worktrees/drops` (merged 11-25),
  `.claude/worktrees/slots` (an empty leftover). **`tracker-build-facts`** (`.claude/worktrees/facts`, pushed): step 6, NOT merged yet; its `runs` is a junction to the main folder's (remove the junction first, never by a recursive delete). The main folder's untracked `profiles/yoav.toml` (a per-player draft) is replaced in content by `profiles/JenkinsJob.toml` / `Beeperz.toml`: its owner decides.

Waiting on the user (both done by 2026-11-28: the footage filed, step 6 merged, JenkinsJob's levels given):
- **The multi-hit footage for step 5** (PLAN-tracker "Footage asked of the user" 5): the spearman, 15-20 min farming
  where most mobs need 3+ hits, other players on the mobs if possible. Step 5 waits for it.
- **Step 6: the word to merge `tracker-build-facts` into `tracker-build`**, and the unknown levels (edit `profiles/JenkinsJob.toml`): Polearm Mastery (the measured walk says 2 or 3), Improved HP Recovery (x 1.24 = level 3 in the files), Slash Blast (18 or 19); Beeperz's passives.

Open items shortened to pointers (the plan holds them):
- **The mob finder's misses, found by tracker step 3 (not in its scope, stop rule 4; cases in PLAN-tracker.md
  "Step 3, 2026-11-24" and "Step 3, try 2"):** 46 L1-labelled mobs no track saw (the labellers added them, the fit
  missed them); 5 L2 mobs in plain view the fit missed (cases 24, 29, 34, 36, 71); 6 mobs with the fit's feet 9-35 px
  off the surface (L1 cases 24, 29, 34, 35, 42, 158: Evil Eye `jump_0` / `hit1_0`, Zombie Mushroom).
- **Found by step 5a (try 2's assassin capture `20261126_200826_2#0`, the close), for steps 5-6:** perception finds US by
  the warrior's own-tag picture (`assets/self_tag_gray.npy`): another character needs its own (`meter_ranged.py tag`,
  `dump.py --self-tag`; step 6's profile); a HELD attack key casts again with no key-down (step 5); its `c` = the basic
  attack. A track's taught HP rising > 3 points flags an id error (29 times, 21 at a fair switch: step 5); a death a
  living pose takes back can land on the wrong mob (Line 1 frames 5764-5776); 3 overlapped deaths may be one body
  under two ids (step 5's corpse-track row).


## 2026-11-28 - tracker step 5 built, its gate missed; HANDOFF's replaced paragraphs (moved from HANDOFF.md)
The step's numbers and the user's four decisions: PLAN-tracker.md "Step 5, 2026-11-28" (commit 6886b0d).

## START HERE (2026-11-28): `PLAN-tracker.md` - steps 1-4b, 5a, 6, 6b, 7 DONE; next step 5 (events)

| 4 | **PLAN-tracker.md's steps, one executor session each** (branch `tracker-build` off `dev`, after `tracker-plan` is merged into `dev`): 1 label sets by eye, 2 the graph and placement, 3 mobs in shadow, 4a drops, 4b other players and us, 5a the HP meter (added by the user 2026-11-26), 5 events, 6 the facts registry + profile + Skill.img, 7 the hotkey reader, 8 the stored tables, 9 the switch (the brain reads the new state, `world.py` goes). Steps 1, 2 and 7 could run beside each other, 4a beside 4b, 5 / 6 / 8 in pairs (the plan's table) - the user decides. Beside it, at any time: the viewer (PLAN-livemap.md Session 1: use `dev`). No engine session | Opus (effort per step: 1 medium, 2 high, 3 xhigh, 4a / 4b high, 5 xhigh, 6-8 medium, 9 high) | **Steps 1-4b, 5a, 6 and 7 DONE** (each in its plan section; the plan's top block sums them up). **Step 6b (the weapon and the swing, added by the user 2026-11-28; e14a191, the plan's "Step 6b, 2026-11-28"): BUILT** - the profile names its weapon (`Mithril Pole Arm` = 1442004 in Classic World: v83's 1442001 is "Iron Ball" here; `Meba` = 1472007, attackSpeed 3) -> `assets/mcw/weapons.json`; Reach and the registry take the attack speed from it; a running Booster from Skill.img; JenkinsJob's swing 0.90 s unchanged. Its check (casts by the MP step, which jitters ~0.3 s) missed the 17 ms gate; the means sit within ~10-20 ms of the rule, so **the user (2026-11-28): "close enough, lets go by the numbers" - 6b DONE**, the rule used as built (held Power Strike's ~40 ms early recast and Claw Booster's 1 tier observed vs 2 in the files: noted, not pursued). **Next: step 5** (events, xhigh; the multi-hit footage is DONE; its prompt carries the user's changes of 2026-11-28; it gives `track/measure.py` its `cast` / `mob_hit` / `mob_died` events), **then 8** (the stored tables, medium: needs 5). Step 5's session puts question 8 (EXP in the kill rule) to the user before it builds | `PLAN-tracker.md`, "Session prompts" |

  placement (`track/graph.py`), the hotkey reader (`perception/slots.py` + `track/us.py`'s slots; pictures by
  `tools/cwdata/export_slots.ps1` -> `assets build`), in the Perceiver's shadow the mobs (`track/mobs.py`, `kinds.py`,
  `evidence.py`, `state.py`), spawn points (`spawns.py`), us and other players (`us.py`, `players.py`), the HP meter
  (`perception/meters.py` -> FrameFacts v8 `meters` -> the mob record's `hp`, `hp_t`), and from the kept replay only
  the drops (`drops.py`); the facts registry, the profiles and the measurers (`facts.py`, `../profile.py`,
  `measure.py`; the weapon by name from `assets/mcw/weapons.json`); each graded by `tools/perc/track/replay_*.py`. **Found:** the HP meter shows only over a mob
  we hit, 0.27-0.72 s after our `q`, 30 px over its pose frame's body box (one rule for every kind), its lost part red
  fading to black in 2 s; mobs move at 2 x the v83 rule's speed (noted in `docs/game_rules.md` C1); the
  fit makes false sightings from slivers of players at the screen's edge; the truth (`oracle.py`) swaps two
  mobs of a kind at crossings (457 of the prototype's 1,022 "id changes"), so the plan's gates use a fair count.

- **Step 6:** hits per kill (56 / 5) comes from a stand-in for step 5's events; the bank's farming label still counts
  only the attack and the plain attack (`Keys().swing_keys`), not `w` / `e`.

- **The bot speed in a worktree:** `tools/perf/bench.py` and pytest's `bot speed` line run the fit only where
  `assets/scene` exists (not in git): in a worktree without it the tick is ~3.7 ms instead of ~14.5 ms (found by
  step 7, 2026-11-24). Measure speed in the main folder or with `assets/scene` linked (proposed for CLAUDE.md
  "Measuring"; not yet agreed by the user).

- **Found by step 5a, for step 5:** a taught HP rising > 3 points flags an id error; a death a living pose takes back
  can land on the wrong mob; overlapped deaths may be one body (PLAN-tracker "Step 5a, close"; HISTORY 2026-11-28).

- **`tracker-build`** (2026-11-24, off `dev` at 8f00b8e): PLAN-tracker's steps; **the main folder is on it** (step 6b,
  e14a191, pushed); `dev` merged in (steps 2, 7); a step beside another works in a worktree on
  `tracker-build-<step>`, merged back. Deletable: `tracker-build-drops` + `.claude/worktrees/drops` (merged 11-25),
  `.claude/worktrees/slots` (an empty leftover), `tracker-build-facts` + `.claude/worktrees/facts` (step 6, merged
  11-28; its `runs` is a junction to the main folder's: remove the junction first, never by a recursive delete). The
  main folder's untracked `profiles/yoav.toml` (a per-player draft, replaced in content by `JenkinsJob.toml` /
  `Beeperz.toml`) and `PLAN-mouse-logger.md` are another session's: their owner decides.

- **`PLAN-tracker.md` question 8** (EXP in the kill rule), put to the user by step 5's session (questions 1-7 are
  answered and written into the plan).

- **Its footage** ("Footage asked of the user"): welcome - a map with flying mobs, an Ant Tunnel map.

## 2026-11-29 - tracker step 5b, the assassin's events (moved from HANDOFF.md)
The row of the order table, the open item and the waiting item as they stood before step 5b (the user accepted step 5 on 2026-11-29: the widened windows taken, the credit rows, L4 88.5 % and the MP -15 step accepted - PLAN-tracker "Step 5, 2026-11-28", "The user's decision"):

| 4 | **PLAN-tracker.md's steps, one executor session each** (branch `tracker-build`): 1 label sets, 2 the graph and placement, 3 mobs in shadow, 3b spawn points, 4a drops, 4b other players and us, 5a the HP meter, 5 events, 6 the facts registry + profile + Skill.img, 6b the weapon and the swing, 7 the hotkey reader, 8 the stored tables, ~~9 the switch~~ (replaced by PLAN-utility, row 4a). Beside it, at any time: the viewer (PLAN-livemap.md Session 1: use `dev`). No engine session | Opus (effort per step: 5 xhigh, 8 medium, 9 high) | **Steps 1-4b, 5, 5a, 6, 6b, 7 DONE. Step 5 ACCEPTED as built by the user 2026-11-29** (multi-hit included: "all I wanted was to get the aoe basics down"; the plan, "Step 5, 2026-11-28", "The user's decision"). **Next: step 5b, the assassin's events** (Opus, high; Lucky Seven's windows and box measured, the buffs as casts, Rush / Slash Blast's widened windows, a report of steps 3 / 4a / 4b / 7 on the assassin; prompt in the plan; PLAN-utility step 3 needs it), step 8 beside it or later. Step 5's numbers: met casts 503 / 78 / 10 (q / e / w; 500 / 78 / 10 asked), "by us" by chance 0.43 %, corpse tracks 0 / 0, step 3's rows identical (110,082 of 110,082 frames). Missed: one HUD step without a cause (MP -15, frame 11806: the prototype's too), an `ours` death with no whole EXP step 1.05 % (<= 1), whole-EXP kills not `ours` 4.08 % (<= 2; the prototype's window rule alone already 2.08 % on these tracks), L4 88.5 % (>= 95; the prototype's own verdicts 82-87 %). **Stop rule 7:** the multi-hit footage contradicts Rush's meter window (0.15-0.65 s; meters up to 0.87 s) and Slash Blast's (0.20-0.80; falls to 1.1 s); a what-if with both widened still misses (2.81 %). Step 8 (the stored tables, medium) is not needed by PLAN-utility | `PLAN-tracker.md`, "Session prompts" (step 5b) |

- **Found by step 5 (2026-11-28, the plan's "Step 5, 2026-11-28"):** the tracker starts a track on a dying body (4 on
  the 30-minute capture; events.py's corpse rule handles it, the tracker does not); Slash Blast kills 2-4 Evil Eyes in
  one EXP step, some of their die poses 0.3-0.45 s after it; Claw Booster's three casts on the assassin capture are not
  confirmed by their -30 MP step (a buff's own timing, not measured); the profile's `hold = false` for Slash Blast while
  step 6b's held `w` recast 13 times (the cast rule counts holds for every skill key); Bubbling's die1 delays are the
  file's 180 ms where the prototype saw 150 / 183.

- **The bot speed** depends on the machine: 22.2 ms a tick at step 5's close with the game running in front (A/B 20.7
  / 21.9 with the step, 20.9 without); in a worktree without `assets/scene` the bench skips the fit (~3.7 ms, meaningless).

- **PLAN-tracker step 5's four decisions** (the plan, "Step 5, 2026-11-28", "For the user to decide"): 1 the two meter
  windows (stop rule 7: take Rush 0.15-0.90 / Slash Blast 0.20-1.00 from the multi-hit footage, or keep step 5a's);
  2 the credit rows against EXP (accept as measured, or `unknown` blows count as ours, or another's lone hit pose does
  not make a death `shared`, or else); 3 L4 88.5 % (accept, or a second witness to measure); 4 the one MP -15 step.

- **Step 5's changes (2026-11-28):** the multi-hit footage graded beside the 30-minute capture; a held key casts again
  (holds counted); "a low first reading = another hit first" dropped; the swing = the rule from the profile's weapon,
  the MP step confirms THAT a cast happened, never WHEN; two casts in one repaint = two; the assassin report only.

## 2026-11-29 - the minimap canvas on its opaque pixels (moved from HANDOFF.md)
- **Was open (step 6b):** the scene camera never found The Murky Swamp II (10003111; 1,398 of 1,398 frames).
- **Cause:** the game draws some maps' backgrounds into the minimap canvas' transparent part (Murky Swamp I / II: 76 %
  transparent); a match over every pixel scored 0.34-0.36, under `canvas_score` 0.4 - no canvas, no seed for the camera.
- **Fix (a33531f, branch `minimap-mask`, fast-forwarded into `tracker-build` 2026-11-29):** `find_canvas` uses the masked
  match the scrolled path already used, searched around the measured window. Bank A/B, 5 frames of every dev capture
  (330): 293 at the same place (<= 0.5 px), 22 newly found (Murky Swamp I / II, Dark Cave, Forest West of Henesys), 0
  lost; unscrolled find median 9.6 -> 4.4 ms. Still not found: sideways-scrolled windows (Kerning City Construction
  Site, a 2026-11-16 Dark Cave capture) and frames with no window.
- **Kept replays on a33531f** (`work\<cap>\mmask\`, Beeperz's tag): `20261127_235920_1#2` 26,244 frames, 0 without a
  camera, 317 tracks started; `20261128_201547_1#0` 1,398 / 0 (was 1,398 / 1,398), 13 tracks (was 0);
  `20261127_235920_1#1` (Murky Swamp I) 1,478 / 0, 39 tracks. The places and tracks themselves not checked by eye.

## 2026-12-06 - the Arduino key path before the adapter (moved from HANDOFF.md)
- **`serve-arduino`** (`.claude/worktrees/serve-arduino`; holds `second-pc`'s firmware): `--arduino PORT` sends keys
  through a Leonardo that enumerates as a Logitech Unifying receiver (046D:C52B; flashed 2026-12-05, HID identical to
  the real one, its USB serial port dead under Logitech's driver - no key typed yet). State: `docs/arduino.md`. **Next
  session (Opus, medium): `docs/prompts/arduino-ttl-serve.md`** - the USB-to-TTL adapter, `receiver_nocdc`, live serve.
- **The USB-to-TTL adapter** for the Leonardo: which chip, 5 V on its RX or not; wired at the next Arduino session.

## 2026-12-06 - decisions recorded in the rules files and plans; the Arduino branch before its merge (moved from HANDOFF.md)
- **Question 8 (2026-11-26) = (a):** EXP is out of the live kill rule, only the offline grader on solo captures; solo
  only, parties later; a death's credit = ours / shared / theirs / unknown + our share of the HP the meter saw lost
  (`.claude/rules/perception.md`, `docs/state_model.md` section 4, PLAN-tracker "Step 5 - the user's answers").
- **Step 5 accepted as built (2026-11-29):** the widened meter windows taken (built in 5b), the credit rows against EXP,
  L4 88.5 % and the one MP -15 step accepted; "main goal is assassin jump shot gameplay for now"; a proper multi-hit
  build gets its own footage later (PLAN-tracker "Step 5, 2026-11-28", "The user's decision").
- **Movement and server data (2026-11-21):** Classic World raised the base jump and move speed, so our fitted
  movement values stand over v83's constants (`Nav.jump_vx` 155 etc.; meowdb explains it: walking 150 px/s at
  Speed 100); **no further work on server data (respawn, aggro, drop lifetime, EXP) until a job needs it.**
- **`serve-arduino`** (`.claude/worktrees/serve-arduino`): `--arduino COM8` = every key through a Leonardo that is a
  Logitech Unifying receiver to Windows (hunts live 2026-12-05 / 06), `--forward-keys` = the user's keyboard too:
  `docs/arduino.md`. Its `[no-merge] brain:` commit 69258fc is never merged: **the PR to `dev` is `serve-arduino-pr`** (the
  same commits without it). **Next session (Opus, high): the code review, `docs/prompts/arduino-review.md`**; then the user merges.
- **`--forward-keys`: "1-2 dropped keys", maybe** (the user, 2026-12-06): serve's "forwarded keys: ..." line at Ctrl+C (`docs/arduino.md`).
- **Drops in the tracker:** "expect the loot to be there for 2 mins (max loot decay time) and if it disappears
  then update the model" - a drop stays in the model from its first resting sighting until its place is seen
  without it, or until it is 130 s old when we never look there again.

## 2026-12-06 - open items moved at the rename (moved from HANDOFF.md)
- **The bot speed** depends on the machine (18.9 ms a tick at step 5b's close, quiet; 22.2 at step 5's, the game in
  front); in a worktree without `assets/scene` the bench skips the fit (~3.7 ms, meaningless).
- **Older items, not re-checked since the perception rework of 2026-11-16/17 - they may be moot:** the "P2" plan A1-A6
  and "turning too slowly" (2026-11-08); a rope top read as rope, "air" with no way out, ladder 778's tag +10 px; the Lie
  Detector not looked for while the game is unfocused, no capture watchdog; a phone alert on a Lie Detector.
- (The rename pass's pytest, 2026-12-06: 697 passed, tick 14.5 ms against the 18.4 ms baseline - the machine, not code.)

## 2026-12-06 - the rename merged (moved from HANDOFF.md)
- **`rename`** (off `dev` at c09fbb4, pushed, 5 commits; the main folder is on it): `maplebrain` -> `neuro` and
  `maple-work` -> `neuro` everywhere in the repo; pytest 697 green. Not merged: the user looks first, then merges.
- **The rename** (branch `rename`): a look, the merge into `dev`, then delete the old memory folder `...\projects\
  C--Users-Yoav-dev-maple-work` (`...-neuro\memory` has all 52 files; `maplebrain-*.md` -> `neuro-*.md`). Left outside
  git: `.venv`'s pyvenv.cfg and `Scripts\*.exe` launchers name the old folder (pip.exe fails, `python -m pip` works; a
  new `.venv` fixes it); the GitHub repo `maple-brain`; `.idea\maple-work.iml`; the bank's README.txt, old kept replays'
  `maplebrain_dirty`. Kept on purpose: HISTORY.md, PLAN-moving-scenery.md, claude_architecture.md's quoted incident.
- (The review, 2026-12-06: leftovers, line endings, paths, firmware FQBN, rules globs all clean; fixed on `rename`
  (04d8458): step 5's 8 saved `*_events*.pkl` named `maplebrain.track.events` (oldpickle.py), `run.py --old` on a
  pre-rename ref replayed the working tree silently (now stops), `tools/acc/analyze.py` lines 84-88 LF again; not
  fixed: `gate.py --base` before the rename. pytest 701 passed, tick 14.7 ms. Merged as bfcbd4d; `rename` deleted;
  the old project folder's `memory\` deleted after checking the 52 copies, its transcripts kept.)

## 2026-12-06 - the rename's and the Arduino key path's lines (moved from HANDOFF.md)

From "Open items":
- **The Arduino key path, after its merge (REPORT-arduino-review.md, in `dev`):** findings 3 (a slow hook dropped by
  Windows: queue in the hook, write on a thread), 5-9; 4 is fixed by 13c84d1; the timings into a config class. Live
  2026-12-06: the Leonardo's USB pulled -> "link ... lost (no answer for 417 ms)". Not run live: a wrong port at start;
  the "1-2 dropped keys" (finding 2 likely; serve's Ctrl+C line now counts refused / echoes skipped / dead-man).

From "Branches (2026-12-06)":
- **The rename is in `dev`** (bfcbd4d, 2026-12-06; branch `rename` deleted here and on origin; the main folder is on
  `dev`): the package is `neuro/` (`python -m neuro`), the repo `C:\Users\Yoav\dev\neuro`; pytest 701 green.
- `.claude/worktrees/` is empty.
- **The Arduino key path is in `dev`** (088162e, `docs/arduino.md`); its branches and worktrees are deleted.
- **`tmp-assassin-brain`** (off `dev` at cc606da, pushed, no worktree): the `[no-merge] brain:` Beginner fixes (91909a9)
  on top of today's `dev` - for hunts with the Arduino; never merged.

From "Waiting on the user":
- **The rename's last leftover:** `.idea\maple-work.iml` (the IDE's project file, not in git). The GitHub repo is
  `dirty-schnitzel/neuro` (origin updated) and `.venv` was made anew (2026-12-06).
