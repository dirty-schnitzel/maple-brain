# neuro - handoff: the current state

This file is already in your context: CLAUDE.md imports it, so there is no need to read it again. It holds only
what is true NOW and what comes NEXT. The `handoff` skill rewrites it at the end of a session - it is never
appended to. Everything older is in HISTORY.md (grep it; what left this file on 2026-11-21 is its last
blocks). Rules that stay true: CLAUDE.md and .claude/rules/. Plans and their progress: PLAN-*.md.

## START HERE (2026-12-06): `PLAN-arduino-kick.md` APPROVED, next its step 1 (row 4c); tracker step 5b DONE, row 4a's next is PLAN-motor M1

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
| 4 | **PLAN-tracker.md's steps, one executor session each** (branch `tracker-build`): 1 label sets, 2 the graph and placement, 3 mobs in shadow, 3b spawn points, 4a drops, 4b other players and us, 5a the HP meter, 5 events, 5b the assassin's events, 6 the facts registry + profile + Skill.img, 6b the weapon and the swing, 7 the hotkey reader, 8 the stored tables, ~~9 the switch~~ (replaced by PLAN-utility, row 4a). Beside it, at any time: the viewer (PLAN-livemap.md Session 1: use `dev`). No engine session | Opus (8: medium) | **Steps 1-5b, 6, 6b, 7 DONE. Step 5b (2026-11-29, 4ca4bbb): every gate row MET** (the plan, "Step 5b, 2026-11-29"): Lucky Seven's hit / die poses on the star's flight line (0.353 s + 1.305 ms a px, 0.473 + 1.400, +-0.12 s), its box 0-430 px at the key-down; Haste / Claw Booster confirmed 3 + 5 / 3 + 5 (step 5: Booster 0); HUD steps without a cause 0 / 0 (step 5: 11 / 12); "by us" by chance 0.97 % / 0.88 % (step 5: 3.4 %); corpse 0 / 0 with the check made exact; the warrior 503 / 78 / 10, chance 0.27 %, step 3's rows identical; pytest 612 green, tick 18.9 ms. Left: step 8 (the stored tables, medium), not needed by PLAN-utility - beside row 4a or later | `PLAN-tracker.md`, "Session prompts" (step 8) |
| 4a | **The utility brain and its input, after the tracker:** PLAN-motor M1 the key clock + the Motor's shell, M2 the style file, gestures, likeness score (offline), M3 the gestures live; then PLAN-utility 1 skeleton + Potion, 2 Combat's shot, 3 Combat's where, 4 Loot, 5 Buff + Rest, 6 the long run + the dial, 7 the switch (`world.py`, brain v2 / v3 and the old KeyDriver deleted). Branches `motor-build` off `tracker-build`, then `utility-build` off it with `motor-build` merged in | Opus (effort per step in each plan) | **APPROVED 2026-11-29; NEXT: PLAN-motor M1.** Tracker step 5b (the events "for a ranged class") is done, and capture 2's kept replay exists (`work\20261126_202434_4#0\track\`). Open: utility question 2 (rest) - the user answers after the reference recording is analysed; utility step 5 waits for it | PLAN-motor.md / PLAN-utility.md, "Session prompts" (branch `utility-plan`, rebased onto a33531f: `git show origin/utility-plan:PLAN-motor.md`) |
| 4b | Wide maps: plan, then execute, the scrolling minimap placed by several agreeing patches (Open items, "Ideas from another bot") | Fable, max -> Opus | after the tracker (the user, 2026-11-22) | - |
| 4c | **PLAN-arduino-kick.md: why the game is kicked after the Arduino's keys** (the user, 2026-12-06: every Arduino session was kicked, minutes after the board's keys; SendInput played levels 1-32 with no kick). Step 1: `tools/hw/kick_session.py`, then 6 sessions through the board (a 120 s hunt, then a hands-off wait of up to 15 min), gate 4 of 6 kicked; steps 2-6 scoped (one tap; the key stream; what Windows holds on the board; the stock identity; HID++; Arduino's core - only on the user's explicit OK). Branch `arduino-kick` off `arduino-kick-plan` | Opus, medium; the user at the game ~1-2 h | **APPROVED 2026-12-06; NEXT: step 1.** No kick is on disk yet (the survey of the 20 hunt folders of 12-05 / 06: `F:\dev\maple-corpus\work\arduino-kick\survey\`). Before each session: the board and the adapter plugged in, the old Logitech dongle unplugged, then a new start of the client; the user names each character's hunt spot and wait spot at its first session | the plan's "Session prompt, step 1" (`git show origin/arduino-kick-plan:PLAN-arduino-kick.md`) |
| 5 | **All AI and learning options** (FSM or clone, the clone, the benchmark) | - | **postponed until the utility brain is functional** (the user, 2026-11-29) | - |

### Decided by the user (also in the rules files: `.claude/rules/gamedata.md` - the sources, movement, no server data;
`perception.md` - the graphics settings, a death's credit (question 8); PLAN-tracker - step 5 accepted; earlier: HISTORY.md)
- **Not wanted now:** the two bot hunts for PLAN-data gate (b)'s tick cost; loot scene 3 of PLAN-loot.md section
  13 (windows over drops: "inventory will come much later down the line and is not a part of tracking").

### What the next sessions build on
- **`docs/state_model.md` (OK'd) + `PLAN-tracker.md` (APPROVED 2026-11-24).** The model: the map's graph, the
  facts, per frame us / mobs / drops / players with where each is on the graph and how it is seen, the events.
  The plan's prototypes (`tools/perc/track/proto_*.py`; outputs in `F:\dev\maple-corpus\work\track-plan\`) are the
  reference; their numbers are its measurements. **Built so far** (`tracker-build`; nothing reads it): the graph and
  placement (`track/graph.py`), the hotkey reader (`perception/slots.py` + `track/us.py`'s slots), in the Perceiver's
  shadow the mobs (`track/mobs.py`, `kinds.py`, `evidence.py`, `state.py`), spawn points (`spawns.py`), us and other
  players (`us.py`, `players.py`), the HP meter (`perception/meters.py` -> the mob record's `hp`, `hp_t`), and from
  the kept replay only the drops (`drops.py`) and **the events (`track/events.py`, config `Events`: the warrior's and
  the assassin's - a throw's flight windows and measured box, the buffs, a Booster's tier; it needs our keys, so the
  Perceiver does not run it yet - PLAN-utility wires it; `tools/perc/track/replay_events.py cache | run | l4 | sheet`
  grades it on the real tracker's records, `replay_ranged.py` measures a throw; outputs `...\track-plan\step5\`,
  `step5b\`)**; the facts registry, the profiles and the measurers (`facts.py`, `../profile.py`, `measure.py`; the
  weapon by name from `assets/mcw/weapons.json`; a skill's own action from `attacks.json` `action_frames`).
- **The footage for the tracker:** `20261121_000219_2#0`, Line 1 <Area 1>, 30.6 minutes of the user's farming
  in one stay (110,082 frames at 60 a second, 0 dropped), and `20261120_235747_1#0` (the same map, 4.2 minutes) -
  both at today's graphics settings; **the multi-hit capture `20261128_194822_4#0`** (The Cave of Evil Eye I, 6.1 min);
  **the assassin's `20261126_200826_2#0` and `20261126_202434_4#0`** (Ant Tunnel IV, 7.6 / 6.5 min, Beeperz; kept
  replays with Beeperz's tag picture `work\20261126_200826_2#0\self_tag_gray.npy`). Bank: `corpus.py list`.
- **`docs/game_rules.md`**: the game's rules from our footage, meowdb and v83 code, each with its source (F1 / F2 gained
  step 5b's: the hold at a swing's end, a buff's action, the star's flight); **open = its table 3** (21 questions).
- **The kept replay** (`F:\dev\maple-corpus\work\SESSION#K\track\`, `tools/perc/track/dump.py`): the Perceiver's
  facts + two bitmaps for every frame of 23 captures (+ the multi-hit and the two assassin ones) - the tracker's steps
  run from it with no GPU. A new kept replay goes into its own folder, never over the old one (PLAN-tracker stop rule 5).

### Parked
- **No simulator engine now** (the user, 2026-11-22: "there might be an engine down the line, but after
  tracking and at least full fsm behavior"). A clone learns from recordings (the state + the user's keys); FSM
  and clone are benchmarked in live runs counted by the tracker's events. The viewer stays.
- **REWORKS.md's Execution and Brain reworks are now PLAN-motor.md and PLAN-utility.md** (row 4a; v3 steps 4-6 and
  PLAN-brain.md are only their reference); the code no plan reworks: REWORKS.md, "Left to rework". **Postponed until
  the utility brain is functional:** hours of recordings on one map, the dataset builder, the training code. Parked
  without a date: by-eye validation of every map (PLAN-data Sessions 2-3), the one gate list on the bank, the CPU mode.

## Open items (not scheduled; the detail is in the named file, or in HISTORY.md under the quoted words)
- **Found by step 5b on the assassin's Ant Tunnel IV (PLAN-tracker "Step 5b, 2026-11-29", its report; sheets in
  `...\track-plan\step5b\report\sheets\`):** the mob tracker lets a remembered track be taken by the look-alike other
  kind (Horny / Zombie Mushroom; its kind vote flips seconds later) - found 96.7 / 97.5 % (Line 1 98.9), ids kept
  across a cover 91.4 / 86.6 % (94.7); mobs under the quick-slot bar and the minimap window; pickups drawn behind our
  body end "found gone" (9 / 3 drops; Line 1 5); several deaths fit a drop 15 / 11 % (crowded kill spots); a player's
  tag found 55 / 44 % of its life (68.8); our feet known 95.0 / 94.4 % (97.0: ladder rails over our tag);
  `replay_drops.py` keeps only the keys q / w / e / z and a melee box. Events: chance 0.97 % on capture 1 is a thin
  margin; Claw Booster's 100 s (Skill.img) not confirmed by footage; a buff's action 486 ms bracketed only to 0.47-0.54 s.
- **Found by step 5 (2026-11-28):** the tracker starts a track on a dying body (events.py handles it, the tracker does
  not); Slash Blast's mass kills: some die poses 0.3-0.45 s after the EXP step; Slash Blast's `hold = false` while held
  `w` recast 13 times (holds counted for every skill key); Bubbling's die1 180 ms (file) where the prototype saw 150 / 183.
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
- **Perception, found by the tracker plan (not in its scope):** the fit sights "mobs" in slivers of players at the
  screen's edge; the play area's bottom two rows (y 698-699) are not masked; our tag reader misses our tag when front
  scenery hides part of it; the mob finder's misses (PLAN-tracker "Step 3, 2026-11-24"); step 6b: no pose of ours is
  read (a cast with no MP cost cannot be timed).
- **Found by step 4b tries 3-4:** the body question (`ask_columns`) costs ~0.3 ms on any frame that asks one tag or more - a cheaper check must cut the call, not the tags (open, only if the brain's speed budget needs it - step 9 is gone, the user 2026-11-29); a name cut by a rail whose other piece is not in the tag list looks whole ("FreakyRafiki"
  as "Rafiki"); find_tags stretches a box over dark scenery ("FunKneel", perception); a light pillar reads 120 px.
- **`PLAN-moving-scenery.md` is not valid UTF-8** (Read and Edit refuse it): converted on the user's word.
- **Wide maps:** F7 recognises sideways-scrolling minimaps, but their canvas is not found (HISTORY.md, "minimap canvas
  on its opaque pixels"); locator + perception untested. To plan and execute (the user, 2026-11-22), idea above.
- **The Arduino key path (REPORT-arduino-review.md, in `dev`):** findings 3 (a slow hook dropped by Windows: queue in
  the hook, write on a thread), 5-9; 4 is fixed by 13c84d1; the timings into a config class. Not run live: a wrong port
  at start; the "1-2 dropped keys" (finding 2 likely). **Found by the kick plan's survey (2026-12-06):** serve's console
  is not saved and no hunt log says `--forward-keys`; `docs/arduino.md` still says two C52B receivers (the old dongle is
  unplugged); Windows' System log has `disk 153` (an IO retried) 87 times on 12-05 23:30 - 02:00: the disk not looked up.
- **A recording's logged mouse is 2 frames (33 ms) ahead of its picture** (found 2026-11-28 on the bank's two Lie
  Detector sections: frames.jsonl's `cur` is read after the grab; `tools/perc/ld/cursor_delay.py`, numbers in its
  docstring). To fix when more footage is in (the user); until then pair frame i with the `cur` of frame i - 2.
- **Kept replays beside their recordings** (`maps\<map>\<stay>\replay\`): the user's idea, 2026-11-29, undecided; if wanted, after step 8.
- **The scene camera waits ~1 s on every map entry**, and **after a 6.4 s hole in a recording it never came back**
  (`20261118_232410_1#11`: 22 s blind; REPORT-track-before.md, "What surprised me" 1-2). **PLAN-data.md:** no `refile`
  command for a walk cut in the wrong place; "ONE gate list" on the bank agreed as a future plan session.
- **To delete in the near future (the user, 2026-12-06):** `C:\Users\Yoav\.claude\projects\C--Users-Yoav-dev-maple-work`
  (~270 old transcripts, 4.3 GB; `memory\` already gone) and its 8 `...-claude-worktrees-*` siblings, on the user's day.
- **After the rename:** `gate.py --base` before 70948c6 stops with a git error (accepted by the user, 2026-12-06); old
  pickles naming `maplebrain.*` load through `tools/perc/track/oldpickle.py`; old kept replays say `maplebrain_dirty`.

## Branches (2026-12-06)
- `dev` holds everything up to the tracker plan and the Arduino key path; merged into it and deletable: `rules`,
  `claude-arch`, `tracker`, `data`, `moving-scenery`, `tracker-plan`. `wt64` (detached at 64f9713, in another
  session's scratchpad) is not this layout's worktree - leave it to that session. `.claude/worktrees/`: `arduino-kick-plan`, `tmp-assassin-brain`.
- **`tracker-build`** (off `dev` at 8f00b8e): PLAN-tracker's steps (step 5b, 4ca4bbb + its docs, pushed). Deletable
  on origin: `tracker-build-drops`, `tracker-build-facts`. `utility-plan`: the utility / motor plans.
- **`lie-record` is gone** (here and on origin): f907df9 (serve records every Lie Detector, unmerged) is on no branch -
  `git branch lie-record f907df9` keeps it, on the user's word; `docs/prompts/lie-detector-miss.md` names its worktree.
- **The Arduino key path is in `dev`** (088162e, `docs/arduino.md`). **`arduino-kick-plan`** (off `dev` at 3b6493e; c674882,
  pushed, not in `dev`): PLAN-arduino-kick.md, `tools/hw/kick_power.py`, `survey_hunts.py`, `survey_segments.py`.
- **`tmp-assassin-brain`** (pushed; its worktree at 8315a69): the `[no-merge] brain:` Beginner fixes on top of `dev` -
  for hunts with the Arduino (the kick plan's hunts run from it, on the JenkinsJob profile); never merged.
- `main` has not moved since 2026-11-09 (02a639a) and has no CLAUDE.md. Parked: `vnc-keys` (the VM attempt).

## Waiting on the user
- **The rename's last leftover:** `.idea\maple-work.iml` (the IDE's project file, not in git).
- **A Lie Detector on video** (`record`): hunt `20261129_122124_4` missed one (best score 0.50; failed, Lie Detector
  room) - new kind or GPU look, unknown; no fix without footage (the user, 2026-11-29). Then
  `docs/prompts/lie-detector-miss.md`.
- **Step 5b, to look at** (the plan, "Step 5b, 2026-11-29"): the corpse check made exact (step 5's loose check listed 3
  pairs on the assassin captures - each two mobs on the sheets `...\step5b\sheets\<cap>_corpse.png`); two rules came
  from the first chance run's cases (a meter fall taken back = a misread; no pad around a box measured at the key-down).
- Beeperz's passive levels (`profiles/Beeperz.toml`: Keen Eyes 15 since 2026-11-29; Claw Mastery, Critical Throw,
  Nimble Body still "?").
- **The utility plan's reference recording** (coming, the user 2026-11-29): 30 minutes of assassin farming on Ant
  Tunnel IV, `record --label assassin --label farming --label reference`; after its analysis the user answers
  PLAN-utility question 2 (rest). Not in the bank on 2026-11-29.
- **The fade-in measured: 0.82 s** (v83 E3: 0.32; PLAN-tracker "Step 3b, try 2") - into game_rules.md E3? (not asked)
- Footage welcome: the tracker plan's ("Footage asked of the user": a map with flying mobs), PLAN-moving-scenery's for
  its steps 6-7 (and its last section's questions, if open), more walks (`record --label NAME`, chat minimized).
- The "explained" reading of PLAN-data's stop rule (REPORT-track-before.md 3), to confirm or change.
