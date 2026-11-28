# maplebrain - handoff: the current state

This file is already in your context: CLAUDE.md imports it, so there is no need to read it again. It holds only
what is true NOW and what comes NEXT. The `handoff` skill rewrites it at the end of a session - it is never
appended to. Everything older is in HISTORY.md (grep it; what left this file on 2026-11-21 is its last
blocks). Rules that stay true: CLAUDE.md and .claude/rules/. Plans and their progress: PLAN-*.md.

## START HERE (2026-11-29): `PLAN-tracker.md` step 5 ACCEPTED; next step 5b (the assassin's events), its prompt ready

**The user's goal (2026-11-19):** "have a great perception / tracking / data model in order to feed that into an
ai to see how many hours of farming on a specific map with a specific class and style are needed to teach it to
farm a map efficiently and humanlike. Then benchmark different models at the same job". **The benchmark ends in
a research paper (the user, 2026-11-24)** - what it needs and the reviewers' risks to design for (reproducible
release without the frames, live-run ethics, other players' names, small n): the `north-star-learning-curve`
memory; nothing scheduled for it yet. **Priorities
(2026-11-20):** "good tracking ready for ML applications, and a simulator that can 1 - show the current state of
the game live just like livemap but with real assets, 2 - take our input and be used to train AI". **Decided
2026-11-29:** "utility plan is the following plan after tracking, all ai and learning options are postponed until it
is functional" (PLAN-utility.md + PLAN-motor.md, both APPROVED; they replace tracker step 9). **OK'd 2026-11-23 with the tracker plan's prompt:** no guessing
in the tracker, the data model first, no simulator engine now (the model: `docs/state_model.md`; the discussion
that led to it: HISTORY.md, the block of 2026-11-24).

### The order from here
| # | Session | Run as | Status | Prompt |
|---|---|---|---|---|
| 4 | **PLAN-tracker.md's steps, one executor session each** (branch `tracker-build`): 1 label sets, 2 the graph and placement, 3 mobs in shadow, 3b spawn points, 4a drops, 4b other players and us, 5a the HP meter, 5 events, 6 the facts registry + profile + Skill.img, 6b the weapon and the swing, 7 the hotkey reader, 8 the stored tables, ~~9 the switch~~ (replaced by PLAN-utility, row 4a). Beside it, at any time: the viewer (PLAN-livemap.md Session 1: use `dev`). No engine session | Opus (effort per step: 5 xhigh, 8 medium, 9 high) | **Steps 1-4b, 5, 5a, 6, 6b, 7 DONE. Step 5 ACCEPTED as built by the user 2026-11-29** (multi-hit included: "all I wanted was to get the aoe basics down"; the plan, "Step 5, 2026-11-28", "The user's decision"). **Next: step 5b, the assassin's events** (Opus, high; Lucky Seven's windows and box measured, the buffs as casts, Rush / Slash Blast's widened windows, a report of steps 3 / 4a / 4b / 7 on the assassin; prompt in the plan; PLAN-utility step 3 needs it), step 8 beside it or later. Step 5's numbers: met casts 503 / 78 / 10 (q / e / w; 500 / 78 / 10 asked), "by us" by chance 0.43 %, corpse tracks 0 / 0, step 3's rows identical (110,082 of 110,082 frames). Missed: one HUD step without a cause (MP -15, frame 11806: the prototype's too), an `ours` death with no whole EXP step 1.05 % (<= 1), whole-EXP kills not `ours` 4.08 % (<= 2; the prototype's window rule alone already 2.08 % on these tracks), L4 88.5 % (>= 95; the prototype's own verdicts 82-87 %). **Stop rule 7:** the multi-hit footage contradicts Rush's meter window (0.15-0.65 s; meters up to 0.87 s) and Slash Blast's (0.20-0.80; falls to 1.1 s); a what-if with both widened still misses (2.81 %). Step 8 (the stored tables, medium) is not needed by PLAN-utility | `PLAN-tracker.md`, "Session prompts" (step 5b) |
| 4a | **The utility brain and its input, after the tracker:** PLAN-motor M1 the key clock + the Motor's shell, M2 the style file, gestures, likeness score (offline), M3 the gestures live; then PLAN-utility 1 skeleton + Potion, 2 Combat's shot, 3 Combat's where, 4 Loot, 5 Buff + Rest, 6 the long run + the dial, 7 the switch (`world.py`, brain v2 / v3 and the old KeyDriver deleted). Branches `motor-build` off `tracker-build`, then `utility-build` off it with `motor-build` merged in | Opus (effort per step in each plan) | **APPROVED 2026-11-29** (answers in both plans, "Questions for the user"). Open: utility question 2 (rest) - the user answers after the reference recording is analysed; step 5 waits for it. M1 and utility steps 1-2 do not need tracker step 5 | PLAN-motor.md / PLAN-utility.md, "Session prompts" (branch `utility-plan`, rebased onto a33531f) |
| 4b | Wide maps: plan, then execute, the scrolling minimap placed by several agreeing patches (Open items, "Ideas from another bot") | Fable, max -> Opus | after the tracker (the user, 2026-11-22) | - |
| 5 | **All AI and learning options** (FSM or clone, the clone, the benchmark) | - | **postponed until the utility brain is functional** (the user, 2026-11-29) | - |

### Decided by the user (also: the rules' sources - `.claude/rules/gamedata.md`; the graphics settings -
`.claude/rules/perception.md`; earlier ones in HISTORY.md)
- **Question 8 (2026-11-26) = (a):** EXP is out of the live kill rule, only the offline grader on solo captures; solo
  only, parties later; a death's credit = ours / shared / theirs / unknown + our share of the HP the meter saw lost
  (`.claude/rules/perception.md`, `docs/state_model.md` section 4, PLAN-tracker "Step 5 - the user's answers").
- **Step 5's changes (2026-11-28):** the multi-hit footage graded beside the 30-minute capture; a held key casts again
  (holds counted); "a low first reading = another hit first" dropped; the swing = the rule from the profile's weapon,
  the MP step confirms THAT a cast happened, never WHEN; two casts in one repaint = two; the assassin report only.
- **Not wanted now:** the two bot hunts for PLAN-data gate (b)'s tick cost; loot scene 3 of PLAN-loot.md section
  13 (windows over drops: "inventory will come much later down the line and is not a part of tracking").
- **Drops in the tracker:** "expect the loot to be there for 2 mins (max loot decay time) and if it disappears
  then update the model" - a drop stays in the model from its first resting sighting until its place is seen
  without it, or until it is 130 s old when we never look there again.
- **Movement and server data (2026-11-21):** Classic World raised the base jump and move speed, so our fitted
  movement values stand over v83's constants (`Nav.jump_vx` 155 etc.; meowdb explains it: walking 150 px/s at
  Speed 100); **no further work on server data (respawn, aggro, drop lifetime, EXP) until a job needs it.**

### What the next sessions build on
- **`docs/state_model.md` (OK'd) + `PLAN-tracker.md` (APPROVED 2026-11-24).** The model: the map's graph, the
  facts, per frame us / mobs / drops / players with where each is on the graph and how it is seen, the events.
  The plan's prototypes (`tools/perc/track/proto_*.py`; outputs in `F:\dev\maple-corpus\work\track-plan\`) are the
  reference; their numbers are its measurements. **Built so far** (`tracker-build`; nothing reads it): the graph and
  placement (`track/graph.py`), the hotkey reader (`perception/slots.py` + `track/us.py`'s slots), in the Perceiver's
  shadow the mobs (`track/mobs.py`, `kinds.py`, `evidence.py`, `state.py`), spawn points (`spawns.py`), us and other
  players (`us.py`, `players.py`), the HP meter (`perception/meters.py` -> the mob record's `hp`, `hp_t`), and from
  the kept replay only the drops (`drops.py`) and **the events (`track/events.py`, config `Events`; it needs our keys,
  so the Perceiver runs it from step 9; `tools/perc/track/replay_events.py cache | run | l4` grades it on the real
  tracker's records; outputs `...\track-plan\step5\`)**; the facts registry, the profiles and the measurers
  (`facts.py`, `../profile.py`, `measure.py`; the weapon by name from `assets/mcw/weapons.json`).
- **The footage for the tracker:** `20261121_000219_2#0`, Line 1 <Area 1>, 30.6 minutes of the user's farming
  in one stay (110,082 frames at 60 a second, 0 dropped), and `20261120_235747_1#0` (the same map, 4.2 minutes) -
  both at today's graphics settings; **the multi-hit capture `20261128_194822_4#0`** (The Cave of Evil Eye I, 6.1 min,
  Evil Eyes need 1-4 hits; its kept replay `work\20261128_194822_4#0\track\`, made 2026-11-28, FrameFacts with the
  meters). Bank: `corpus.py list`.
- **`docs/game_rules.md`**: the game's rules from our footage, meowdb and v83 code, each with its source; **open =
  its table 3** (21 questions, 4 answered by meowdb 2026-11-25).
- **The kept replay** (`F:\dev\maple-corpus\work\SESSION#K\track\`, `tools/perc/track/dump.py`): the Perceiver's
  facts + two bitmaps for every frame of 23 captures (+ the multi-hit one) - the tracker's steps run from it with no
  GPU. A new kept replay goes into its own folder, never over the old one (PLAN-tracker stop rule 5).

### Parked
- **No simulator engine now** (the user, 2026-11-22: "there might be an engine down the line, but after
  tracking and at least full fsm behavior"). A clone learns from recordings (the state + the user's keys); FSM
  and clone are benchmarked in live runs counted by the tracker's events. The viewer stays.
- **REWORKS.md's Execution and Brain reworks are now PLAN-motor.md and PLAN-utility.md** (row 4a; v3 steps 4-6 and
  PLAN-brain.md are only their reference). **Postponed until the utility brain is functional:** hours of recordings
  on one map, the dataset builder, the training code (the clone path). Parked without a date: by-eye validation of
  every map (PLAN-data Sessions 2-3), the one gate list on the bank, the CPU mode.
- **The code no plan reworks** (brain, execution, navmap's edges, the EXP meter, the Lie Detector, the viewers):
  REWORKS.md, "Left to rework".

## Open items (not scheduled; the detail is in the named file, or in HISTORY.md under the quoted words)
- **Found by step 5 (2026-11-28, the plan's "Step 5, 2026-11-28"):** the tracker starts a track on a dying body (4 on
  the 30-minute capture; events.py's corpse rule handles it, the tracker does not); Slash Blast kills 2-4 Evil Eyes in
  one EXP step, some of their die poses 0.3-0.45 s after it; Claw Booster's three casts on the assassin capture are not
  confirmed by their -30 MP step (a buff's own timing, not measured); the profile's `hold = false` for Slash Blast while
  step 6b's held `w` recast 13 times (the cast rule counts holds for every skill key); Bubbling's die1 delays are the
  file's 180 ms where the prototype saw 150 / 183.
- **Ideas from another bot, each for its phase (the user, 2026-11-22; HISTORY.md, "maplestory-automation"):**
  perception, to plan and execute: a scrolling minimap placed by several patches agreeing on one shift (the wide
  maps, below); the Execution rework: key-release locking, and a dead-man release (no tick ended for ~1 s -> every
  key up); the tracker / data model: per mob, on our platform or not, from foothold heights; perception, lower
  priority: any client window over the world -> a stop + "covered by a window".
- **A lost scene camera** releases every key until it is found again, even on a 1-tick miss: to be handled as
  cases come up live (HISTORY.md "The deletion (DONE 2026-11-17)").
- **Found by meowdb (2026-11-25, `docs/game_rules.md` A1, E1-E2):** `Nav.walk_speed` is 125 (Physics.img) where the
  rule is 150 px/s - measure our own walk from the bank's feet tracks before changing it (route costs); meowdb's map
  capacity, 5 s spawn cooldown and 100 px block are checkable on the kept replay - when a job needs spawning.
- **The bank's farming label** still counts only the attack and the plain attack (`Keys().swing_keys`), not `w` / `e`.
- **Found by step 6b:** the scene camera never found The Murky Swamp II (10003111; 1,398 of 1,398 frames, the HUD and
  our tag fine); perception reads no pose of ours, so a cast with no MP cost (the plain attack) cannot be timed.
- **Perception, found by the tracker plan (not in its scope):** the fit sights "mobs" in slivers of players at
  the screen's edge; the play area's bottom two rows (y 698-699) are the HUD's edge and are not masked; our tag
  reader misses our tag when front scenery hides part of it (step 4b takes it by the edge from the tag list).
- **The mob finder's misses** (46 + 5 missed mobs, 6 with feet off the surface): PLAN-tracker "Step 3, 2026-11-24".
- **The bot speed** depends on the machine: 22.2 ms a tick at step 5's close with the game running in front (A/B 20.7
  / 21.9 with the step, 20.9 without); in a worktree without `assets/scene` the bench skips the fit (~3.7 ms, meaningless).
- **When `tracker-build` merges into `dev`:** CLAUDE.md's code map gets `perception/slots.py` (the hotkey reader),
  `perception/meters.py` (the HP meters) and a `track/` row (the new tracker: `graph.py`, `us.py`, `players.py`,
  `mobs.py`, `drops.py`, `spawns.py`, `kinds.py`, `evidence.py`, `state.py`, `facts.py`, `measure.py`, `events.py`).
- **Found by step 4b tries 3-4:** the body question (`ask_columns`) costs ~0.3 ms on any frame that asks one tag or more - a cheaper check must cut the call, not the tags (open, only if the brain's speed budget needs it - step 9 is gone, the user 2026-11-29); a name cut by a rail whose other piece is not in the tag list looks whole ("FreakyRafiki"
  as "Rafiki"); find_tags stretches a box over dark scenery ("FunKneel", perception); a light pillar reads 120 px.
- **`PLAN-moving-scenery.md` is not valid UTF-8** (the Read tool says so; the Edit tool refuses it): to be
  converted on the user's word.
- **Wide maps:** F7 now recognises maps whose minimap scrolls sideways; whether the locator and perception work
  on them is untested. To plan and execute (the user, 2026-11-22), with the other bot's minimap idea above.
- **The scene camera waits ~1 s on every map entry**, and **after a 6.4 s hole in a recording it never came back**
  (Cave of Evil Eye III, `20261118_232410_1#11`: 22 s blind). REPORT-track-before.md, "What surprised me" 1-2.
- **PLAN-data.md:** a walk cut in the wrong place has no `refile` command (a fix by hand); "ONE gate list" on
  the bank instead of four lists of `runs/` paths is agreed as a future plan session.
- **Older items, not re-checked since the perception rework of 2026-11-16/17 - they may be moot:** the "P2"
  accuracy + speed plan A1-A6 and "turning too slowly" (2026-11-08); movement: a rope top read as rope, "air"
  with no way out, ladder 778's tag reading +10 px; the Lie Detector is not looked for while the game is
  unfocused, and there is no capture watchdog; a phone alert on a Lie Detector.

## Branches (2026-11-28)
- `dev` holds everything up to the tracker plan; merged into it and deletable: `rules`, `claude-arch`, `tracker`,
  `data`, `moving-scenery`, `tracker-plan`. `wt64` (detached at 64f9713, in another session's scratchpad) is not this
  layout's worktree - leave it to that session.
- **`tracker-build`** (off `dev` at 8f00b8e): PLAN-tracker's steps; **the main folder is on it** (step 5, 6886b0d,
  pushed). Deletable: `tracker-build-drops` + `.claude/worktrees/drops`, `.claude/worktrees/slots` (an empty leftover),
  `tracker-build-facts` + `.claude/worktrees/facts` (its `runs` is a junction to the main folder's: remove the
  junction first, never by a recursive delete). `utility-plan` and `brain-plan`: other sessions' plans. The main
  folder's untracked `profiles/yoav.toml` and `PLAN-mouse-logger.md` are another session's: their owner decides.
- `main` has not moved since 2026-11-09 (02a639a) and has no CLAUDE.md. Parked: `vnc-keys` (the VM attempt).

## Waiting on the user
- **PLAN-tracker step 5's four decisions** (the plan, "Step 5, 2026-11-28", "For the user to decide"): 1 the two meter
  windows (stop rule 7: take Rush 0.15-0.90 / Slash Blast 0.20-1.00 from the multi-hit footage, or keep step 5a's);
  2 the credit rows against EXP (accept as measured, or `unknown` blows count as ours, or another's lone hit pose does
  not make a death `shared`, or else); 3 L4 88.5 % (accept, or a second witness to measure); 4 the one MP -15 step.
- Beeperz's passive levels (`profiles/Beeperz.toml`: Keen Eyes 15 since 2026-11-29; Claw Mastery, Critical Throw,
  Nimble Body still "?").
- **The utility plan's reference recording** (coming, the user 2026-11-29): 30 minutes of assassin farming on Ant
  Tunnel IV, `record --label assassin --label farming --label reference`; after its analysis the user answers
  PLAN-utility question 2 (rest).
- **The fade-in measured: 0.82 s** (v83 E3: 0.32; PLAN-tracker "Step 3b, try 2") - into game_rules.md E3? (not asked)
- **The tracker plan's footage** ("Footage asked of the user"): welcome - a map with flying mobs, an Ant Tunnel map.
- PLAN-moving-scenery.md's questions (its last section), if any are still open; footage for its steps 6-7.
- The "explained" reading of PLAN-data's stop rule (REPORT-track-before.md 3), to confirm or change.
- More walks for the bank are welcome (`python -m maplebrain record --label NAME`, chat minimized).
