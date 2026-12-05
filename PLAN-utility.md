# PLAN-utility: the brain - a two-tier utility AI for an assassin's farming loop

**Status: APPROVED 2026-11-29 (the user: "utility plan is the following plan after tracking, all ai and learning
options are postponed until it is functional"); the answers: "Questions for the user" - question 2 (rest) stays open
until the reference recording is analysed. Proposed 2026-11-28; 2026-11-29: the stronger-mob capture `20261127_235920_1#2` taken into account (the
user: "slightly stronger mobs when compared to ant tunnel, about 2-3 hits" - measurement 6, B5, B6, step 2's gate)** by the utility-brain plan session (branch `utility-plan`, worktree
`.claude/worktrees/utility-plan`, off `tracker-build` at 79e1d02; rebased onto a33531f 2026-11-29). Nothing is built in `maplebrain/`. Written with
`PLAN-motor.md` (the execution layer: how keys are pressed); this file is the brain (which keys, when). The
measurements and prototypes are in `tools/brain/`; their outputs are in `F:\dev\maple-corpus\work\utility-plan\`.
**It is a fresh design, with `PLAN-brain.md` (branch `brain-plan`, PROPOSED 2026-11-27, never OK'd) as its reference**:
what was kept, changed and dropped is in "Against PLAN-brain.md". Like that plan it **replaces PLAN-tracker's step 9**
(the user, 2026-11-27): the brain reads the tracker's state directly; nothing adapts the old brain to it.

**2026-12-06 (the user; PLAN-motor's amendment, "The key path"):** the keys leave through the Arduino Leonardo. Every
live gate of this plan runs on this PC with `--arduino PORT` (PLAN-motor's phase 1). The second PC (its phase 2,
which waits for the capture card's perception) is in no step here. Nothing else changes in this file: the brain talks
to the Motor's verbs, not to the key path.

## The user's goal (2026-11-28, their words)
- "Design a two tier (hierarchical) Utility AI as the project's brain."
- "A few goals to start with are: Combat, Potion, Buff, Loot, Rest." "The main focus is the combat loop within a
  single map."
- "The stated goal for combat is to mimic an assassin character that jump shots similarly (to a point) to the
  recordings." "The behavior should be maximizing exp/hour while remaining humanlike."
- "design the execution part too, humanized input" (PLAN-motor.md).
- "use it [PLAN-brain.md] as a reference for your design, but you can take anything or reject anything, I want a fresh
  look at the problem." "output: one or multiple plan files to be executed in stages by Opus workers."

## In short
- **How you play the assassin, measured on your captures.** 95 % of your casts are made in a jump, chained at one
  every **0.705 s** - the jump's own cycle (0.05 s to the take-off, 0.58 s in the air, about 0.08 s from the landing
  to the next press), not the swing's. On Ant Tunnel IV 65-80 % of your attack presses are **moving** jump-shots (85
  px forward a jump), 13-21 % jump-shots straight up, 3-9 % from the ground. You keep
  shooting the side you already face while a mob is in range there (this rule gives your side on 84 % of casts; "the
  nearest mob's side" on 73 %). **You do one thing at a time with the body:** shooting and looting overlap in 0.3-0.6
  % of the time (the game takes no pickup during an attack), a buff pauses the shooting for about 2 s, a rest is a
  rest - only **potions run beside everything** (pressed late in a flight, at no cost to the rhythm in two captures
  of three). You take 58 % of your drops, with no preference by class, in lulls, a median 24 s after they fall, and
  none on platforms you only cross. In 21.5 minutes of assassin play there is no pause of 2 s; in 41 minutes of
  spearman play there are 14, and the five long ones (8-152 s) are all on a rope with no HP lost.
- **Against stronger mobs you play differently** (Murky Swamp II, 2-3 hits a mob; measurement 6): you shoot from
  farther (the mob hit stands a median 214 px in front, against 146), a quarter of your casts are from the ground
  (against 5 %), and you **hold the attack key** through several casts (22 holds of 0.5 s or more, against 3). The
  rhythm (0.712 s) and the side rule (92 %) stay. So the kind of shot and the distance are chosen by the situation
  - how many casts the mob still needs, how far it is - never by a fixed share per map.
- **The design.** Tier 1 chooses the **goal** that owns the body - Combat, Loot, Buff or Rest - and lets **Potion** run
  beside it. Tier 2 chooses the active goal's **action** among its options (Combat: a moving jump-shot to the left, a
  jump-shot in place, a ground shot, an approach, a hop to another platform, a wait). **Every score is in one
  currency, EXP:** an option is worth what it earns minus what its time costs at our current EXP a second. Beside
  the value stands a **habit**: how often you choose that option in that situation, read from your recordings. One
  **likeness dial** sets how much the habit weighs: at 1 the brain plays like you, at 0 it only maximises EXP. So
  "maximise EXP an hour while remaining humanlike" is one formula with one dial, and the benchmark gets both ends.
- **Combat is the engine.** The rhythm is planned before each landing and placed by the Motor on the landing it
  expects. Where to go next is priced the same way as a shot: a platform's worth (the mobs known there and the spawn
  points due) minus the seconds to reach and clear it. PLAN-brain's measurement stands: looking two platforms ahead
  matches your next platform on 59 % of 39 decisions, the nearest platform on 41 %.
- **Honest baselines from a first prototype** (`proto_tiers.py`): a naive "a drop is near, so loot" rule agrees with
  your goal on 77.7 % of samples - **worse than always saying Combat (79.9 %)**. Loot has to be priced, not
  triggered; the gates are set against these trivial rules. A live mob stood in your hit box with no swing running
  during 26 % of the capture: the room an EXP-only brain has over you.
- **Steps:** 1 the skeleton with the Potion goal; 2 Combat's shot on one platform; 3 Combat's movement and where
  next; 4 Loot; 5 Buff and Rest; 6 the long run, the calibration and the dial; 7 the switch. Each: tests, an
  open-loop check on your footage, a closed-loop check in a test arena, then a live run you watch.

## Words
- **Goal:** what the bot is out to do. **Foreground goal:** one that owns the body (walk keys, jump, attack, loot):
  Combat, Loot, Buff, Rest - one at a time. **Background goal:** one that acts beside the foreground goal with a
  spare finger: Potion.
- **Tier 1:** which foreground goal is active, and when a background goal fires. **Tier 2:** which of the active
  goal's options is done next. **Option:** one concrete action a goal offers now.
- **Net value:** an option's gain in EXP minus its time x **rho**. **rho** = the EXP a second we are making on this
  map (a running average): the price of a second.
- **Urge:** what a goal adds to its best option's value for reasons EXP does not show (HP is low, a buff ran out,
  it is time for a pause), in the same unit.
- **Habit:** the user's share of each option in a given context, from the recordings. **The likeness dial:** 0..1,
  the habit's weight (and the weight of every drawn, user-shaped quantity).
- **Yield point:** a moment an action can be left: not in the air, not in a swing.
- **Commitment:** the active goal stays until another beats it by a margin at a yield point.
- **Hit box:** where a star can hit: up to R px in front (R = 200 + Keen Eyes' range: 400 px at Keen Eyes 15,
  `assets/mcw/skills.json`; the farthest mob that reacted to your casts stood 401 px in front), in a band around the
  floor we stand on or left (measured: the mob that reacted was 12 px above to 40 px below it on p10-p90).
- **Punch zone:** a mob within 65 px in front turns a grounded claw attack into a weak punch; a jump-shot throws at
  any range (the user, 2026-11-28; meowdb).
- **Jump cycle:** jump press -> take-off 0.049 s -> 0.58 s in the air -> the next press about 0.08 s after landing:
  0.705 s. **The steady rhythm** = the median of the cast -> cast gaps that lie in 0.55-0.80 s (the user's: 0.705 s).
- **Moving / in place / ground:** the three kinds of shot: a jump-shot with a walk key held (85 px forward), a
  jump-shot straight up, an attack with no jump.
- **Area:** the platforms (graph nodes) the bot may hunt on: all by default, marked with F9 in platform mode, or
  `--area`. Routes may cross other nodes.
- **Due spawn point:** a spawn point with no live mob of its own known and its last seen spawn at least one round
  (~7.1 s, docs/game_rules.md E2) ago.
- **Open loop:** the brain run over a kept replay of the user's play with the user's keys as ours; its choices are
  compared with the user's at the user's own moments. **The arena:** a closed-loop test world (our physics from
  `nav/sim.py`, mobs respawning on spawn points) for logic tests - a test fixture, not the simulator engine.
- **Class profile / style file:** `profiles/<character>.toml` (keys, skills, levels, weapon: PLAN-tracker step 6) /
  `styles/<name>.json` (the player's distributions, gestures and habits: PLAN-motor E3, extended here).

---

## What was measured (2026-11-28; capture 1 = `20261126_200826_2#0`, Ant Tunnel IV, 7.6 min, level 33, the only assassin capture with a kept replay)

### 1. The jump-shot (`jumpshot.py`, `jumpshot_kinds.py`)
| What | Capture 1 | Note |
|---|---|---|
| casts (an attack press with an MP step) | 287 of 341 presses; 267 pressed with a jump, 7 more in a flight, 13 on the ground | 37.8 casts a minute |
| the attack press against the take-off | p10 -0.07, p50 -0.01, p90 +0.07 s; the MP step 0.14 s after the press | the cast begins about a quarter into the flight |
| cast -> cast | p10 0.64, p30 0.70, p50 0.76, p70 0.90, p90 1.93 s; 134 of 286 gaps lie in 0.55-0.80 s, their median **0.705** (the steady rhythm) | runs of casts (gaps under 1 s): median 2, p90 5, longest 15 |
| landing -> the next jump press | p10 -0.03, p30 0.06, p50 0.12, p70 0.38, p90 1.05 s; 148 of 337 within 0.1 s | in a steady run about 0.08 s (0.705 - 0.049 - 0.58) |
| kinds, by the walk keys (all attack presses) | moving 65 %, in place 21 %, ground 9 %, a turn inside the chord 3 %, a start 2 % | capture 2 (same map): 80 / 13 / 3 / 2 / 2 %; Murky Swamp II: 39 / 25 / 29 / 1 / 6 % - the mix follows the map |
| what follows a shot within 1 s | moving -> moving 131, in place -> in place 27, ground -> ground 14, moving <-> in place 42 | a kind is kept for a run |
| the mob that reacted (191 of 265 casts with our feet known) | 60-260 px in front (p10-p90), median 146, farthest 401; the nearest in the box on 154 of 191 | none reacted on 74: 50 with a mob in the box (a miss, or a reaction not seen), 24 with none |
| the reaction's delay | 0.42 s + 0.57 ms per px | the star flies at ~1,750 px/s |
| a mob within 65 px in front at the cast | 51 casts, all 51 with a jump | the others: 201 of 214 with a jump |
| our flight against the mob we hit | toward it 111, straight up 55, away 9 | no kiting: you advance |

### 2. Which side, and how soon (`proto_tiers.py`)
| Rule for the side faced at a cast (251 casts with a live mob in the box on some side) | Same as the user's |
|---|---|
| the side of the nearest mob | 73.3 % |
| the side with more mobs in the box | 76.9 % |
| **the side faced 0.3 s before when it has a mob, else the nearest's** | **83.7 %** |
| with mobs on both sides (103): the nearest / keep the side | 45.6 % / 70.9 % |
A mob in the box in front and no swing running -> the user's next cast: p50 0.11, p70 0.22, p90 0.70 s (n 123). A
live mob in the box on some side with no swing running: 26.1 % of the capture (a swing was running during 41.9 %).

### 3. The goals over time (`goal_timeline.py`; three assassin captures, and the 30-minute spearman capture for the pauses)
| What | Capture 1 | Capture 2 | Murky Swamp II |
|---|---|---|---|
| shares of the time: shooting / moving / looting / buffing / idle | 48.6 / 35.7 / 13.7 / 1.6 / 0.4 % | 47.5 / 41.2 / 9.6 / 1.4 / 0.2 % | 31.6 / 57.4 / 9.4 / 1.2 / 0.4 % |
| shooting and looting at once | 0.6 % | 0.3 % | 0.0 % |
| loot presses inside a shooting run | 18 of 379 | 8 of 229 | 0 of 230 |
| shooting runs a minute; loot runs a minute (presses in one, median) | 13.6; 5.0 (7) | 14.8; 3.2 (8) | 12.2; 2.6 (11) |
| a loot run begins after the shooting ends by | 0.44 s | 0.19 s | 1.17 s |
| potion presses: inside a shooting run / a move | 13 / 40 of 55 | 16 / 28 of 44 | 24 / 42 of 72 |
| the gap between two attack presses with a potion press inside / without | 0.99 / 0.705 s (n 11) | 0.757 / 0.735 s (n 13) | 0.645 / 0.735 s (n 20) |
| buff episodes: gaps between them; taps in one; the pause in attacks around it | 122 s, 161 s; 4-8; 2.0-2.2 s (once 7.7 s, on a rope) | 5 episodes; 3-4 | 4 episodes; 2-3 |
| pauses with no key down of 2 s or more | 0 | 0 | 0 |
Both buffs last 100 s at your levels (Haste 1, Claw Booster 1: `assets/mcw/skills.json`), so with gaps of 122 and
161 s they were down for 22 and 61 s before you recast them.
**Pauses** (spearman, `20261121_000219_2#0`, 30.6 min): 12 of 2 s or more. Five on a rope: 7.7, 10.5, 21.3, 37.2 and
151.8 s, 0 HP lost in each, MP share at their start 0.09-0.53. Seven standing: 2.3-7.5 s (HP was lost in three).

### 4. What you loot (`loot_policy.py`: the real drop tracker, `track/drops.py`, over capture 1's kept replay)
235 drops in 7.6 min (30.9 a minute). Of the 168 whose end was seen: **taken 97 (58 %) = 12.8 a minute**, 36 lay
their 130 s, 35 were gone otherwise. By class, taken / not: gold mesos 37 / 26, monster parts 30 / 19, bronze mesos
18 / 20, potions 12 / 6 - no class is preferred. A taken drop was a median 24 s old (p10 3, p90 54) and had landed a
median 110 px from you (not taken: 165 px). By platform: 477: 31 / 16, 16: 25 / 8, 468: 19 / 9; on 235 (10 drops) and
the four you only crossed, none. 3.9 loot presses for each drop taken.

### 5. Kept from PLAN-brain.md's measurements (`proto_play.py`, `proto_where.py`; capture 1)
64,363 EXP an hour = 17.9 EXP a second; 26.2 EXP steps a minute; 1.44 casts for each. HP potion pressed at an HP
share of p10 0.13, p50 0.29, p90 0.47 (+160 HP; 15 of 20 presses gave their step); MP potion at p10 0.03, p50 0.17,
p90 0.29. A visit to a platform lasts a median 4.8 s; 36 of 51 end with no live mob left on it. Where next, open
loop on 39 decisions: two platforms ahead 59 %, one ahead 44 %, the nearest 41 % (tuned on those same decisions).
The cluster farmed: nodes 477, 468, 16, 235, 231, 194, 330, 89.

### 6. Stronger mobs: capture 3 = `20261127_235920_1#2` (The Murky Swamp II, 7.3 min; the user: "about 2-3 hits"; its kept replay: `work\<cap>\mmask`, made 2026-11-29)
| What | Capture 1 (Ant Tunnel IV) | Capture 3 (Murky Swamp II) |
|---|---|---|
| EXP an hour; EXP steps a minute; casts for each step | 64,363; 26.2; 1.44 | 45,245; 14.1 (58 EXP x 80, 39 x 22); 1.78 |
| casts a minute; jumps a minute; the steady rhythm | 37.8; 51.9; 0.705 s | 25.0; 29.9; **0.712 s** |
| casts by where: with a jump / in a flight / on the ground | 267 / 7 / 13 of 287 | 133 / 5 / **45** of 183 |
| attack-key holds of 0.5 s or more (the key held through casts) | 3, 5 s in all | **22, 37 s in all** (median 1.1 s, p90 3.5 s: about 53 casts) |
| the mob that reacted: its distance in front, p10 / p50 / p90 | 60 / 146 / 260 px | **131 / 214 / 344 px** (farthest 418) |
| casts with a live mob within 65 px in front | 51 of 265 | 9 of 172 (all 9 with a jump) |
| ground casts: the nearest mob in front, median | 198 px | 255 px |
| our flight against the mob we hit: toward / straight up / away | 111 / 55 / 9 | 36 / 24 / 9 |
| the side faced = keep the side / the nearest mob's | 83.7 % / 73.3 % | **92.3 %** / 81.9 % (mobs on both sides: 80 % / 34 %) |
| a mob in the box in front, no swing -> the next cast, p50 / p70 / p90 | 0.11 / 0.22 / 0.70 s | 0.13 / 0.26 / 0.82 s |
| a mob in the box with no swing running / a swing running | 26.1 % / 41.9 % of the time | 24.3 % / 28.2 % |
| the goal at 10 Hz: "always Combat" / the naive loot rule | 79.9 % / 77.7 % | 84.3 % / 74.4 % |
| potion presses a minute | 7.2 | 9.8 |
The jump itself is the same (0.58 s in the air, apex 80 px, 91 px forward). What changes with a mob that needs
more casts: the distance kept, the share of shots that do not move toward it, and the held key.

---

## The design

### B1. One tick
```
capture -> Perceiver + the tracker (us, mobs, players, spawn points, slots, meters, drops; our sent keys handed in)
        -> Situation.of(state, facts, style, motor.expect, now)                 [brain/utility/situation.py]
        -> TIER 1: every goal's score -> the foreground goal (commitment, yield points); background goals fire
        -> TIER 2: the active goal's options -> one action                       [brain/utility/tiers.py + a file a goal]
        -> Motor.play(intent, anchor) / hold(keys)                               [PLAN-motor.md]
        -> the decision log (ticks.jsonl): every goal's score and terms, every option's value and habit, the choice
Outside the brain (runtime/hunt_utility.py): the Lie Detector, the game not focused, the window, the scene camera
lost (keys up, as today) and the stops of B12.
```
Code: `maplebrain/brain/utility/` (`situation.py`, `value.py`, `tiers.py`, `combat.py`, `loot.py`, `potion.py`,
`buff.py`, `rest.py`, `style.py`); `runtime/hunt_utility.py`; `run` / `serve` take `--brain utility --character
Beeperz`. Brain v2 / v3 stay as they are until step 7. Both tiers are computed every tick (the cost target: Situation
+ both tiers <= 0.5 ms p50, 1.5 ms p90); a change is acted on only at a yield point.

### B2. The Situation: the derived facts, once a tick
Us: feet, node, place, the floor under us (in the air: the floor we left); facing, flight and swing (the Motor's
expectations, corrected by what is seen); HP / MP and shares; potions left per key (the hotkey reader); each buff's
time left (cast seen + its length from the facts). Mobs as arrays: id, kind, feet, node, seen now or remembered, HP
meter; **the box on each side**: the seen live mobs inside it, nearest first. Per node of the area: mobs known, spawn
points due now and by a given arrival, seconds from here (the graph's table + the walk along the floor), other
players on it. Drops: on our floor with their distance, per node, age, class. rho. Events since the last tick: our
kills, hits on us, casts confirmed, potion steps, drops taken, landings.

### B3. One currency: EXP (`value.py`)
- **rho** = our EXP a second on this map: the average over the last 120 s of the HUD's EXP steps, starting from the
  style file's value for the map (17.9 on Ant Tunnel IV) or, with none, half the map's best platform rate. It is
  what a second is worth; it makes every comparison below scale with the map.
- **A cast's worth** on mob m = EXP(kind) / casts left, casts left = the kind's casts a kill (the tracker's `hits`
  fact; 1.44 until measured) x its HP meter's share, rounded up, at least 1: a mob already hit is worth more a cast.
- **The chance a shot lands** on side s = 1 for the nearest seen live mob well inside the box, falling to 0 over a
  margin at the box's far end, at the band's edges and at the punch zone for a ground shot; 0 for a mob that is only
  remembered (PLAN-tracker step 9's rule, kept).
- **A node's worth** at arrival = the EXP of the mobs known there + lam x the EXP of its spawn points due by then.
- **An option's net value** V = gain - rho x time. A habit and an urge are added to it in the tiers (B4, B5).
- Constants (lam, the margins, the clear time a mob) live in the style file, fitted on one capture and graded on
  another.

### B4. Tier 1: the goal
```
for each goal g:   G(g) = max over its options of V  +  urge_g(Situation)        # EXP
foreground: the active goal a stays unless some g has G(g) > G(a) + margin  AND  a's action is at a yield point
            AND a has been active for its minimum stay   (an urgent urge skips the margin and the stay, not the yield)
background: Potion fires when G(Potion) > 0; the Motor plays its tap as an overlay
```
- **Why one foreground goal:** it is what you do (measurement 3) and what the game allows (no pickup during an
  attack). It also makes the log readable: at any moment the bot is doing one named thing.
- **Margin and minimum stay** are drawn per change from ranges in the style file, stored in seconds and turned into
  EXP by rho (first values: 0.2-0.5 s of rho; 0.4-1.0 s). They stop two close goals from alternating.
- **Yield points:** a jump or a jump-shot yields at its landing; a cast at its swing's end; a walk at any tick; a hop
  between two moves on the ground (as `v2/trips.py` replaces a trip today); a loot burst between two presses; a buff
  cast after its HUD step; a rest at any tick.
- **Urges** (each goal's section): Combat and Loot have none - their options' values say everything. Potion's rises
  as HP or MP falls under a line drawn for the episode; Buff's appears when the buff's drawn recast moment has come;
  Rest's grows with the time since the last rest.

### B5. Tier 2: the action
At a decision point of the active goal (its last action ended, or yields and something changed) every option o gets
```
u(o) = V(o) / tau  +  L x kappa x log habit(o | context)
```
and one is chosen: the highest with humanizing off; with it on, drawn in proportion to exp(u) - the multinomial
choice model that is standard for fitting human choices. **tau** (how many EXP of difference matter) and **kappa**
(how much the habit weighs) are fitted per goal by maximum likelihood on the user's own choices in open loop;
**L** is the likeness dial (B11). `habit` is a small table from the recordings (Combat: the shot's kind by the
nearest mob's distance band, **the casts the target still needs (1, or 2 and more)** and whether we were moving;
the side by "already faced"). The table is keyed by the situation, never by the map: fitted on Ant Tunnel IV it must
hold on Murky Swamp II (step 2's gate). An option the game forbids is
never offered (a ground shot with a mob in the punch zone; a moving jump off the floor's end unless the hop wants
it).

### B6. Combat: the options
| Option | Offered when | Gain | Time |
|---|---|---|---|
| **moving jump-shot** to side s | a seen live mob in the box on s; the floor goes on a hop (85 px) + a margin on s, or the chosen hop leaves there | chance x the cast's worth + rho x the approach seconds the 85 px save toward the next mob on s | the jump cycle, 0.705 s |
| **jump-shot in place** to s | a seen live mob in the box on s | chance x the cast's worth | the jump cycle (+ a turn, 0.1 s, when s is not faced) |
| **ground shot** to s | the same, and none within the punch zone + a margin on s | chance x the cast's worth | the swing (the facts: 0.63-0.70 s) (+ a turn) |
| **held ground shot** to s (the attack key kept down: the game casts again with no new press - the profile's `hold`) | as a ground shot, and the target needs 2 casts or more | chance x the cast's worth, for each cast of the hold | the swing a cast; the hold ends when the target dies, leaves the box or comes into the punch zone |
| **approach** mob m on our floor | m outside the box, or no shot offered | the cast's worth on m | the walk or jumps to the shooting distance + one cycle |
| **hop** to node N by way w | N in the area, a route exists | N's worth at arrival + the best next node's (two ahead: measurement 5) | the route's seconds + a clear time a mob, for both |
| **wait** at a spot | always | the worth of this node's spawn points due within the horizon | the horizon (one round) |
- **The side:** shots on the side already faced carry the habit (84 %); a turn costs its time. No left-right-left
  (rules/brain.md): at most one turn a target follows from the cost and the habit, and a test holds it.
- **The rhythm:** 0.2 s before the landing the Motor expects, tier 2 chooses the next option; a jump-shot is handed
  over with the anchor "landing" (PLAN-motor E4), so a run keeps the 0.705 s cycle with your landing-to-press gaps.
  **The legs are held in the air** (kept from PLAN-brain): nothing re-plans a jump before it lands; potions still fire.
- **The shooting distance** of an approach is drawn per approach from the user's distances at their shots, by the
  casts the target needs: one-cast mobs p10 60, p50 146, p90 260 px (capture 1); mobs of 2-3 casts p10 131, p50 214,
  p90 344 px (capture 3); cut to the box (the drawn distance is PLAN-brain D5's).
- **Keeping off a mob that will survive the cast:** a shot option that ends with us inside that mob's reach pays a
  cost - the HP a touch takes, priced as the potion's time and the knockback's (fitted in step 2 from the user's
  HP losses on both captures). It is meant to explain why moving jump-shots fall from 65 % of the attack presses on
  capture 1 to 39 % on capture 3 with no rule per map; step 2's gate says whether it does.
- **The shot after our kill** and **air shots** come from the habit: a run is continued for one more cast at the
  user's rate (their next cast came a median 0.33 s after an EXP step; 24 of 265 casts had no mob in the box).
- **Which way across** (a rope or a jump, a drop or a walk round): each way is its own hop option, so the choice rule
  of B5 covers it (its time, and a habit by the kind of move) with no extra mechanism.
- **Off the area** (knocked, fell, a route through): shots only at a mob in the box, until a leash (36-44 s, as
  v3's HuntArea), then the hop back to the nearest area node.
- **Moving:** `brain/travel.py` and `moves.py` as they are, sending their keys through the Motor.

### B7. Loot (foreground)
- **Options:** *tap here* - a loot burst while a resting drop is within the pickup reach of our feet (the reach is
  measured in step 4 from your picks; H5 of docs/game_rules.md gives a 32 px box); *sweep* to the nearest group of
  drops on our own floor; nothing on another node - you never went for one there.
- **Gain** = the sum of the drops' worth; a drop's worth is stored in seconds (how long you will spend for it) and
  turned into EXP by rho; fitted in step 4 so that taken / not taken matches yours by distance and age, one
  number a class (no class preference showed). **The taken share is under the dial** (the user, 2026-11-29,
  question 3: "dial also if possible start at 72% drops"): the worths are fitted to your 58 %, then scaled so that
  likeness 1 takes **72 %** of our kills' drops (the starting point; the scale is a style-file number); L = 0 takes
  none (drops earn no EXP). **Time** = the walk + presses x 0.172 s (3.9 presses a drop).
- No urge: with mobs in the box a shot is worth more than a tap; when the platform is cleared the hop's time makes
  the drops on it the better option first. That order - shoot, loot, hop - is yours (measurement 3).
- Drops last 130 s; a full inventory is not detected (the user, 2026-11-28: "ignore inventory concerns for now").

### B8. Potion (background)
- **HP:** at each episode a line is drawn from the user's HP shares at their presses (p10 0.13, p50 0.29, p90 0.47);
  under it the urge is positive and grows as HP falls; under the critical line it is urgent (the Motor plays the tap
  at once, hand rules aside). **The critical line is 0.28** (the user, 2026-11-29, question 6: "0.28, but dial
  also"): under 0.28 the potion always wins; the drawn line acts above it and moves with the dial (L = 1: your
  distribution above 0.28; L = 0: narrowed toward 0.28). After the press its HUD step is awaited (0.6 s); none: one more press after a varied gap.
- **MP:** the same with the MP distribution (p50 0.17), and urgent when MP is under one cast. Two keys: the first
  with a count left, at the user's ratio.
- It never takes the body: the tap is an overlay placed in its window of the flight (PLAN-motor E4).

### B9. Buff (foreground, short)
One option a buff of the class profile: a buff cast (the key tapped until the cast's HUD step, at most the user's
count, PLAN-motor's gesture). Its urge appears at the buff's **recast moment**, **on or before its end** (the user,
2026-11-29, question 5: "Recast on or before expiration (humanized)" - not the late recasts of the captures, 22 and
61 s after the end): a lead drawn per cast from a humanized spread (the style file's; first guess 0-10 s before the
end), the cast falling into the first lull from that moment; the urge turns urgent at the end itself, so it is never
late by more than the cast in hand. Not under the dial. A second buff whose moment is within the
pairing window gets the same moment (you cast both within a second). Time = the cast's 1.1 s: with a mob in the box
a shot is worth more, so the cast falls into a lull, as yours do.

### B10. Rest (foreground)
- **Options:** a *pause* (hands off, 1-2.5 s, where we stand, only with no mob in the box) and a *rope rest* (the
  hop to a rope of the area, a climb to its middle, hanging for a length drawn from the user's rests).
- **Urge:** grows with the time since the last rest of that kind, at the user's rate (five rope rests in 30.6
  minutes; question 2), scaled by the likeness dial: at L = 0 the bot never rests. Its value is the time it costs, so
  it wins only when Combat's best option is poor: never between mobs (rules/brain.md).
- Any HP loss ends a rest at once; never a stop with the head above a platform at a ladder's top (rules/brain.md).

### B11. The likeness dial
`--likeness L` (the style file's default 1.0; the user, 2026-11-29, question 4: yes). It multiplies kappa (the
habits), loot's taken share (B7) and Rest's urge, and narrows every drawn spread toward its EXP-best end (the potion
lines toward the critical 0.28, the shooting
distance toward the box's far end, the anticipation gaps toward their fast end). L = 1: the user. L = 0: the best
EXP an hour this design can make with the same hands. Step 6 runs both and reports EXP an hour and the likeness score
for each: the trade the project's second goal asks about.

### B12. Expectations, safety, stops
- **Expectations** (events for the brain, each logged): a cast's MP step within 0.35 s; a mob's reaction within
  0.42 s + 0.57 ms per px + a margin; a landing where and when the jump said. No reaction on two casts running with
  a mob in the box in front -> doubt the facing, turn (v2's rule); no MP step with MP enough, K times -> out of stars.
- **Outside the goals** (as today): the Lie Detector, focus, the window, a lost scene camera.
- **Stops** (a log line and a chirp): HP under the critical line with no HP potion; we died; MP potions gone and MP
  under one cast; out of stars (the user, 2026-11-28); the dead-man release (the board's: PLAN-motor E2) fired twice
  in a minute. **Stuck:** 10 s
  with no kill, no move and no shot while mobs are known in the area -> logged as `stuck` (a gate counts it).

### B13. How it is tested without the game
- **The decision log:** each tick's goal scores with their terms and each decision's options with V, habit and u.
  `tools/brain/scores.py` draws a run's scores over time: "it left a full platform at 2:10" has a picture.
- **Open loop** (`tools/brain/replay_brain.py CAP`): the tiers over a kept replay at the user's own decision
  moments; tables of agreement against the trivial rules of measurements 2, 3 and 5, and a picture sheet of the cases
  where it differs. tau, kappa and the constants are fitted on one capture and graded on another.
- **The arena** (`tests/arena.py`, a test fixture): our character by `nav/sim.py`'s physics driven by the Motor's key
  state on a fake clock; mobs as points on their nodes that walk, die after their hits and respawn on the map's
  spawn points every 7.1 s; a shot hits the nearest in the box. It answers logic questions only - no stuck, no
  alternating, the leash, the rhythm, the tick cost. Its EXP is not a prediction of the game's.

### B14. The profiles
The class profile exists (`profiles/Beeperz.toml`: space Lucky Seven, shift jump, z loot, 1 Haste, 2 Claw Booster,
delete HP, end and home MP; PLAN-tracker step 6). The style file (`styles/<name>.json`) is PLAN-motor's, extended by
`tools/brain/style_fit.py` with the habits, the potion and buff distributions, the drop worths, the where-next
constants, tau and kappa per goal, rho per map. A new player or class = a new pair of files, no code.

### B15. What this plan does not do
Restock, portals and other maps, channel changes, parties, a full inventory, the chair, fatigue over hours, other
classes (the spearman returns later as a class profile and a style file on this brain), wide maps, learning (the
clone: it will be graded by this plan's tools - the decision log, the bot's keys.jsonl, the likeness score, EXP an
hour), the simulator engine.

---

## What must exist first
- **PLAN-tracker step 5** (events: `cast`, `mob_hit` / `mob_died` by us for a ranged class, the HUD steps' causes):
  the kill counts of steps 2-6 and the `hits` fact come from it. Steps 1 and 2 can start without it (a cast = our
  key + its MP step, as the prototypes read it).
- **PLAN-motor M1** before step 1; **M2** before step 2 (the jump-shot is a gesture). Both are its phase 1 (the keys
  through the Arduino board on this PC); its phase 2 (M4-M5, the second PC) is needed by no step here.
- **Captures to grade on.** Capture 3 (`20261127_235920_1#2`, Murky Swamp II) has a kept replay since 2026-11-29
  (`work\<cap>\mmask`; `tools/brain/capload.py` finds it, `BRAIN_KEPT=<folder>` names one): what is fitted on
  capture 1 is graded on it - another map and stronger mobs. Still asked: **a kept replay of capture 2**
  (`20261126_202434_4#0`: `tools/perc/track/dump.py`, a GPU job of about 11 minutes) and **the reference recording**
  (below) with its kept replay, for the same-map grading (where next, loot).
- **The live drop tracker** (today `track/drops.py` runs from a kept replay only): step 4 runs it in the Perceiver's
  shadow first and checks it against the kept-replay run.

---

## Steps (one executor session each: Opus; branch `utility-build` off `motor-build`'s own base with `motor-build` merged in)
(`motor-build`'s base, since 2026-12-06: `dev` with the Arduino key path merged - PLAN-motor, "Steps".)
Every step: its area's tests green and the whole suite when it touches the hunt loop; the `bot speed` line reported;
the numbers written under the step in this file; live runs only with the user watching (they say what they saw),
through the board (`--arduino PORT`), each read afterwards by the `run-analyst` agent; a gate missed: stop (stop rules). "Capture 1 / capture 2 / the
reference" as above. EXP an hour is reported beside the user's with the other players in view, not gated (the user,
2026-11-28: "lets wait on the number for the gate to have measurements").

| # | What | Gate | Effort |
|---|---|---|---|
| **1** | **The skeleton and the Potion goal.** `situation.py`, `value.py` (rho), `tiers.py` (tier 1: scores, commitment, yield points, background; tier 2's choice rule; the decision log), `style.py`, `potion.py`; `runtime/hunt_utility.py` reading the tracker's state; `--brain utility`, `--likeness`; platform marks on graph node ids (F9 / F10, `--area`); `tools/brain/replay_brain.py`, `scores.py` | **Tests:** a goal changes only past the margin, after its stay, at a yield point; an urgent urge skips the first two; a background goal fires beside the foreground one; the choice rule is the highest with humanizing off and follows exp(u) over 10,000 draws with it on; the potion lines drawn per episode; the HUD-step wait and the second press; the log's schema. **Open loop** (capture 1): the drawn MP line's p10 / p50 / p90 within 0.05 of the user's shares at their presses; the drawn HP line's within 0.05 of the user's HP presses above 0.28 (the critical line, question 6), and every user press under 0.28 one the critical rule makes too. **Live** (Ant Tunnel IV, standing on node 16, not attacking, 5 minutes): a HUD step after at least 75 % of HP presses (the user's own 15 of 20), HP never under 0.10 with a potion left, the HP share at our presses reported beside the user's, 0 keys down longer than 3 s, no death; the brain's ms p50 <= 0.5, p90 <= 1.5 | xhigh |
| **2** | **Combat: the shot, on one platform** (B6's three shots and the approach; the side; the rhythm by anchors; the expectations of B12; `tests/arena.py`) | **Tests:** the box and the punch zone on both sides; no moving jump off the floor's end; nothing re-planned in the air; at most one turn a target. **Open loop** (fitted on capture 1, graded on capture 3 - and on capture 2 when its kept replay exists): the side = the user's on >= 83 % of casts with a mob in the box on capture 1 and >= 90 % on capture 3 (the keep-the-side rule: 83.7 % and 92.3 %); a shot is offered on the user's side at >= 90 % of their casts that had a mob in the box in front; the kind (moving, in place, ground, held) = the user's more often than the best single answer on each capture ("always moving": 65 % on capture 1, 80 % on capture 2, 39 % on capture 3); the drawn shooting distance's p10 / p50 / p90 on capture 3 within 30 px of the user's 131 / 214 / 344. **Arena:** the steady rhythm 0.705 +- 0.03 s; no cast with no seen mob in the box beyond the habit's share. **Live** (one platform of the cluster, 10 minutes): casts with their MP step >= 95 %; casts a mob reacted to >= 72 % (the user's 191 of 265); the steady rhythm within 0.03 s of the user's 0.705; 0 ground shots with a mob within 65 px; the kinds' shares and kills a minute reported beside the user's; no death | xhigh |
| **3** | **Combat: where** (hop with its ways, wait, the area, off the area and the leash; `travel.py` / `moves.py` through the Motor) | **Open loop** (fitted on capture 1, graded on capture 2 and the reference): the first choice = the user's next node at least as often as the nearest-node rule on each, and on >= 50 %. **Arena** (Ant Tunnel IV's graph): no target off the area but a mob in the box; back on the area within the leash + the route + 15 s after forced drops; 0 `stuck`; changes of goal and of platform a minute <= 1.5 x the user's. **Live** (the cluster, 10 minutes): EXP an hour beside the user's 64,363; the visits' length and the share ended empty beside the user's (4.8 s; 36 of 51); shooting / moving shares beside the user's (48 % / 36-41 %); 0 `stuck`, 0 deaths | xhigh |
| **4** | **Loot** (the live drop tracker first; `loot.py`; the drop worths fitted) | **Replay:** the live drop tracker's records = the kept-replay run's on capture 1 on >= 99.5 % of drop-frames. **Open loop** (graded on a capture not fitted on): the goal, Combat or Loot at 10 Hz, = the user's more often than "always Combat" by >= 3 points (79.9 % on capture 1; the naive rule: 77.7 %); >= 70 % of the user's loot runs overlap one of ours. **Live** (15 minutes): the taken share of our kills' drops within 0.7-1.3 x 72 % at likeness 1 (question 3; the user's own 58 % and 12.8 drops a minute reported beside it); loot's share of the time 8-16 %; 0 loot presses while a swing runs; presses a drop and EXP an hour reported beside step 3's | high |
| **5** | **Buff and Rest** (`buff.py`, `rest.py`; the lags and the rests' lengths from all captures) | **Tests:** a rest ends within one tick of an HP loss; none starts with a mob in the box; never at a ladder's top. **Live** (20 minutes, likeness 1): every buff cast confirmed by its HUD step with taps inside the user's range; every recast at or before its buff's end (question 5), the leads' spread reported; each buff's share of the time up reported; rests at the rate the user decides (question 2), each on a rope or with no mob in the box; EXP an hour reported beside step 4's | high |
| **6** | **The long run, the calibration, the dial:** reaction delays fitted from the events (a mob into the box -> the cast, a drop landing near -> the first loot press, a platform cleared -> the first key toward the next, HP under the line -> the potion); tau, kappa and the constants refitted on all captures but one; the reference's 5-minute windows read for a drift | **Live, 60 minutes at likeness 1** (the user watches the start and the end): no stop but by potions or the user; 0 deaths; in each 5-minute window casts, jumps, loot presses and potions a minute, the time shares and the kinds' shares inside the band of the reference's windows (p10-p90) on >= 80 % of windows; the keys' likeness as PLAN-motor M2's gate (live, through the board: its E5, last point); EXP an hour beside the user's. **Then 15 minutes at likeness 0:** EXP an hour and the likeness score, both runs in one table. Then the user's look: 2 minutes of the run beside 2 minutes of theirs | high |
| **7** | **The switch:** `--brain utility` and `--motor new` the defaults; `world.py` and what only it needs, brain v2 / v3 and `runtime/keys.py` deleted (question 7: "deleted"); `Fitter.look` removed with `world.py` (PLAN-tracker step 3: no gain, 481 false sightings, ~0.6 ms a frame); `tools/perc/replay/gate.py` and the bench re-based in that commit; CLAUDE.md's code map | pytest green; the bench not slower than the baseline; the whole frame's p50 not above today's + 0.3 ms with `world.py` gone (PLAN-tracker step 3's carry-over 3, taken over from its step 9 - the user, 2026-11-29); the user's live check: 5 minutes as step 6's first 5 | high |

Steps 4 and 5 touch different files and could be built side by side in two worktrees; each needs the game for its
live gate, one at a time. PLAN-motor M2 runs beside step 1.

## Stop rules
1. A gate missed: stop with the numbers. No workaround, no constant changed outside the step's own list, no lowered
   gate.
2. An open-loop agreement under its trivial rule: stop with the cases on a picture sheet.
3. The brain's ms over its line: stop with the profile.
4. Anything that needs a change in perception or the tracker (a missing field, a wrong death credit, a drop not
   seen): stop and ask - the fix goes into PLAN-tracker.
5. A live run with a death, a key left down, a shot at a remembered-only mob, or a stop the plan did not list: stop
   with the run folder, read by the `run-analyst` agent.
6. What is fitted on one capture is graded on another, never on itself.
7. A game rule found otherwise live (the punch zone, the box, a potion during a swing, the swing's length): stop
   with both numbers.
8. One live run at a time; nothing presses keys while the user records or plays.
9. The arena's EXP is never reported as a result: only the game's.

## Against PLAN-brain.md (branch `brain-plan`)
| | PLAN-brain.md | This plan | Why |
|---|---|---|---|
| Structure | every goal proposes actions on four channels (legs, cast, item, pickup); ranks, then scores | one foreground goal owns the body, Potion beside it; the goal's options below | you asked for two tiers; the footage shows one activity at a time but for potions (0.3-0.6 % overlap) |
| Scores | 0..1, hand-set (0.9, 0.85); ranks 0-3 | EXP: gain minus time x rho, + urges; a habit weighed by a dial | one objective you named (EXP an hour), comparable across goals; fitted, not hand-set |
| The shot | at the swing's end | planned before the landing, placed on it: the jump cycle (0.705 s) sets the rhythm | measurement 1 |
| The side | the box in front, else behind | keep the side faced while it has a mob | 84 % against 73 % (measurement 2) |
| Loot | taps under us on its own channel while fighting; a detour in lulls | a foreground goal priced against Combat; never on another node | no pickup during an attack; measurement 4 |
| Rest | not in it | a goal | you named it |
| Input | whole recorded gestures replayed with jitter, through the KeyDriver | PLAN-motor: smoothed draws with a tempo, each key written at its due time to the Arduino board - a real keyboard's grid and repeat (amended 2026-12-06; before: a keyboard-like clock in its own process), a likeness score as the gate | the KeyDriver's 15.6 ms grid; replayed instances repeat |
| Kept | the tracker's state read directly (step 9 replaced); potions as a goal with drawn lines; the Lie Detector and focus outside; class and style profiles; where next two platforms ahead; the legs held in the air; the drawn shooting distance; the area and the leash; open-loop checks; its stop rules; its answers 1-8 and 10 | | |

## Questions for the user
**Answered 2026-11-29** (the user's words in quotes; what they change is written into B7-B11 and steps 1, 4, 5):
1 "yes". 2 open: "will answer later after 30 mins ant iv footage analysis" (the reference recording; step 5 waits for
it, steps 1-4 do not). 3 "dial also if possible start at 72% drops" (B7). 4 "yes" (B11). 5 "Recast on or before
expiration (humanized)" (B9). 6 "0.28, but dial also": 0.28 is the critical line, the drawn line above it under the
dial (B8); the other answers to PLAN-brain.md carried over. 7 "deleted": brain v2 / v3 and the old KeyDriver go at
step 7. 8 "Yes": Keen Eyes 15 in `profiles/Beeperz.toml`. Build branches start from the current `tracker-build`.

The questions as asked:
1. **One foreground goal at a time, potions beside it: is that the hierarchy you meant?** Recommended: yes - it is
   what the footage shows, and it keeps the log to one named activity at a time.
2. **Rest for the assassin.** Your assassin captures hold no pause of 2 s. Recommended: the spearman's pattern - a
   rope rest about every 6 minutes with a length drawn from yours (8-37 s; the 152 s one left out as away from the
   keyboard), and short pauses of 1-2.5 s. Say otherwise, or record a session with your usual breaks (below).
3. **Loot: play like you, or take everything on the platforms farmed?** Recommended: like you (58 % of the drops, in
   lulls, never on a platform only crossed), with the dial's 0 end taking none - drops earn no EXP.
4. **The likeness dial, and the EXP-only run in step 6** (15 minutes at 0): wanted? Recommended: yes - it is the
   number that says what humanlike play costs in EXP.
5. **Buffs: late like you, or on time?** At your levels both last 100 s and you recast 22-61 s after they end.
   Recommended: the dial decides (late at 1, on time at 0).
6. **The answers given to PLAN-brain.md on 2026-11-28 are carried over** unless you say otherwise: the Potion goal
   first; the jump-shot as the default shot; the test area = your Ant Tunnel IV cluster; a full inventory ignored;
   out of stars -> stop; EXP an hour reported, not gated, until measured. Its open point stays open: **the critical
   HP line** - 0.28 as you said, with the drawn line acting only above it (about half of your own presses came
   lower), or 0.28 as the lowest drawn line with the critical line under it (your lowest HP was 0.11)?
7. **At the switch (step 7):** may brain v2 / v3 and the old KeyDriver be deleted (the spearman coming back later as
   a class profile on this brain), or must they stay runnable?
8. **Keen Eyes' level** in `profiles/Beeperz.toml` is "?": set it to 15 (the farthest mob your casts reached stood
   401 px in front = 200 + 200)?

## Footage asked of the user
- **The reference:** 30 minutes of assassin farming on Ant Tunnel IV in your usual area, solo, chat minimized,
  today's graphics settings, playing as you always do - buffs, potions, and your usual breaks if you take any:
  `.venv\Scripts\python -m maplebrain record --label assassin --label farming --label reference`.
  Open since 2026-12-06 (PLAN-motor question 5): whether it is recorded through the board instead
  (`serve --arduino COM8 --forward-keys`, F5 / F6), so that its keys carry the board's grid as the bot's will.
- Later (step 6, optional): 10 minutes on a second map you farm, to check the habits away from their map (Murky
  Swamp II is in already: measurement 6).
- Welcome for step 2: 10 more minutes on Murky Swamp II or another map of 2-3 hit mobs - capture 3 is the only
  footage of that play, so what is learned from it is graded on nothing else yet.

## Session prompts (ready to paste; Opus; each ends with the `handoff` skill)
```text
Utility brain, step 1 (the skeleton and the Potion goal). Needs PLAN-motor M1 merged, the user's answers 1 and 6.
Read PLAN-utility.md - Words, measurements 3 and 5, B1-B5, B8, B12-B14, step 1, the stop rules - docs/state_model.md,
.claude/rules/brain.md, maplebrain/track/state.py and us.py, runtime/hunt_v2.py, tools/brain/capload.py and
proto_tiers.py. Branch utility-build off motor-build's base with motor-build merged (the plan's "Steps"; a worktree if
another session uses the main folder); live runs with `--arduino PORT`. Build maplebrain/brain/utility/ (situation.py, value.py, tiers.py, style.py, potion.py),
runtime/hunt_utility.py, `--brain utility --character Beeperz --likeness`, platform marks on graph ids,
tools/brain/replay_brain.py and scores.py. Tests first. Then the gate in its order: tests, open loop on
20261126_200826_2#0, the live 5 minutes with the user. Numbers into the plan under "Step 1"; a gate missed: stop.
```
```text
Utility brain, step 2 (Combat: the shot on one platform). Needs step 1, PLAN-motor M2 and M3. Read
PLAN-utility.md - measurements 1-2 and 6, B3, B5, B6, B12, B13, step 2, the stop rules -
PLAN-motor.md E4, brain/v2/combat.py's doc (the game's rules for a swing), tools/brain/jumpshot.py and
jumpshot_kinds.py, nav/sim.py and tests/test_v3_area.py (the arena's parts). Branch utility-build. Build
brain/utility/combat.py (the three shots, the approach, the side, the rhythm by anchors, the expectations) and
tests/arena.py. Fit tau, kappa, the habit table and the touch cost on 20261126_200826_2#0 only; grade on 20261127_235920_1#2
(another map, mobs of 2-3 casts). Tests,
the open loop, the arena, then the live 10 minutes with the user. Numbers into the plan under "Step 2"; a gate
missed: stop.
```
```text
Utility brain, step 3 (Combat: where). Needs step 2, PLAN-tracker step 5, the reference recording with its kept
replay. Read PLAN-utility.md - measurement 5, B3, B6, step 3, the stop rules - tools/brain/proto_where.py (the
reference rule), brain/travel.py, brain/moves.py, brain/v3/goals.py (HuntArea's leash). Branch utility-build. Build
the hop (each way its own option), the wait, the area and the leash in brain/utility/combat.py. Fit lam and the clear
time on 20261126_200826_2#0 only; grade on the other captures. The open loop, the arena, then the live 10 minutes.
Numbers into the plan under "Step 3"; a gate missed: stop.
```
```text
Utility brain, step 4 (Loot). Needs step 3 and the user's answer 3. Read PLAN-utility.md - measurements 3-4, B7,
step 4, the stop rules - track/drops.py's docstring and tools/perc/track/replay_drops.py, tools/brain/loot_policy.py
and proto_tiers.py. Branch utility-build. First the drop tracker live in the Perceiver's shadow, checked against its
kept-replay run on 20261126_200826_2#0; then brain/utility/loot.py with the drop worths fitted on that capture and
graded on another. The open loop, then the live 15 minutes. Numbers into the plan under "Step 4"; a gate missed: stop.
```
```text
Utility brain, step 5 (Buff and Rest). Needs step 3 and the user's answers 2 and 5. Read PLAN-utility.md -
measurement 3, B9, B10, step 5, the stop rules - brain/v2/breaks.py, .claude/rules/brain.md (breaks),
tools/brain/goal_timeline.py. Branch utility-build. Build brain/utility/buff.py and rest.py; the buffs' lengths from
the facts registry, the lags and the rests' lengths from every capture. Tests, then the live 20 minutes. Numbers into
the plan under "Step 5"; a gate missed: stop.
```
```text
Utility brain, step 6 (the long run, the calibration, the dial). Needs steps 4 and 5 and the user's answer 4. Read
PLAN-utility.md - B5, B11, step 6, the stop rules - PLAN-motor.md E3 and E5. Branch utility-build. Fit the reaction
delays from the events, refit tau, kappa and the constants on all captures but one and grade on that one, read the
reference's 5-minute windows for a drift (report it). Then the 60 minutes at likeness 1, the 15 minutes at 0, the
table of both, the user's look. Numbers into the plan under "Step 6"; a gate missed: stop.
```
```text
Utility brain, step 7 (the switch). Needs the user's answer 7. Read PLAN-utility.md - step 7 - and PLAN-tracker.md's
step 9 row. Branch utility-build. Make `--brain utility` and `--motor new` the defaults; remove world.py and what
only it needs (Fitter.look with it; brain v2 / v3 and runtime/keys.py deleted: question 7); re-base
tools/perc/replay/gate.py and the bench in that commit; update CLAUDE.md's code map. The whole pytest, the bench, the
whole frame's p50 against today's + 0.3 ms (PLAN-tracker step 3's carry-over 3), the user's 5-minute live check.
Numbers into the plan under "Step 7".
```

## Commands (from the repo root, `.venv\Scripts\python`; no GPU, nothing pressed, safe while the user records)
```powershell
tools\brain\jumpshot.py "20261126_200826_2#0"                     # measurement 1: the jump, the cast, the box
tools\brain\jumpshot_kinds.py CAP [CAP ...] [--show N]            # measurement 1: the kinds of shot (keys; + state)
tools\brain\proto_tiers.py "20261126_200826_2#0"                  # measurement 2 and the tier-1 baselines
tools\brain\goal_timeline.py CAP [CAP ...] [--roles spearman]     # measurement 3: episodes, overlaps, pauses
tools\brain\loot_policy.py "20261126_200826_2#0"                  # measurement 4 (runs the drop tracker once: ~3 min)
# measurement 6: the same tools on "20261127_235920_1#2" (its kept replay is found in work\<cap>\mmask)
tools\brain\proto_play.py CAP ; tools\brain\proto_where.py CAP    # measurement 5 (PLAN-brain's prototypes, unchanged)
```
