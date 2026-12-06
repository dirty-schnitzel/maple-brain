# PLAN-arduino-kick: why the game is kicked after the Arduino's keys

**Status: APPROVED by the user 2026-12-06** ("plan ok"; proposed the same day by the plan session, branch
`arduino-kick-plan`). Nothing is built. Step 1 is written out; steps 2-6 are scoped only and are written out (numbers,
gate, prompt) after step 1's result. Next: step 1 ("Session prompt, step 1").

## The goal (the user, 2026-12-06)
"I clearly have a problem when arduino keys are used (no capture); getting kicked shortly after. Injected software keys
(python ctypes) trigger lie detectors but not kick as fast." First put the kick on record with numbers. Then find what
about the board's keys causes it - the cheapest and most reversible check first, firmware last.

## In short
- **Nothing on disk shows a kick.** The 20 hunt folders of 2026-12-05 / 06 (15 Arduino, 2 SendInput, 3 unknown) all
  ended by F8, Ctrl+C in a focus pause, the HP rule or a Lie Detector; the HUD was read to the last tick of each
  (`F:\dev\maple-corpus\work\arduino-kick\survey\survey.txt`, `tools/hw/survey_hunts.py`). Serve's console is not
  saved, so nothing after an F8 is on record. Windows' Application and System logs hold no game entry in those hours.
- **The kick follows the board's keys by minutes** (the user, below): mostly after the hunt, perhaps also inside it.
  So the unit is a **session**: one start of the client, one short hunt through the board, then a hands-off wait.
- **No SendInput arm** (the user): SendInput played levels 1-32 over days with no kick. Step 1 runs 6 sessions through
  the board and counts the kicks against that baseline of none. **Kicked in 1 or none of 6: the plan stops there.**
- **The user's observations already answer two checks:** the board plugged in and typing nothing does not kick, and
  the kicks went on after the real Logitech dongle was unplugged. So what is left is the board's keys themselves.
- **Step 2, no firmware: the smallest dose.** One tap from the board, then the wait. A kick after one tap rules out
  everything about the stream (its grid, repeats, the bot's rhythm) and leaves the device the key came from; no kick
  sends the plan to the stream. Firmware is flashed from step 4, Arduino's core changed only in step 6, on the user's
  explicit OK.

## Words
- **Kick:** the game closes with an error box; the user's words: "game closes with error you got kicked" (the exact
  text is read by step 1's tool at the first kick).
- **Session:** one start of the client to its end (a kick, or the user closing it at the cap).
- **Dose:** the board's keys of one session. Step 1: one hunt of 120 s (`run --seconds 120 --arduino COM8`).
  **Changed by the user after the pilot, 2026-12-06** (the pilot hunted with the Sword's reach, the tmp branch's
  default, and stopped after 54 s of keys at HP 37 % with no potion): "for next run can we run with Beginner's Garnier
  claw weapon (200px range) and keen eyes lv6 (meowdb range data not v83) ... also lets do a 3 min serve before 1h
  wait". So from session 2: `run --seconds 180 --weapon claw --attack-speed 5` from the worktree `kick-hunt`
  (tmp-assassin-brain + one `[no-merge]` commit: Keen Eyes 6 = +100, stars reach 5..300 px in front).
- **Wait, cap:** after the dose's last key the character stands with no key and no mouse; the session ends at a kick
  or **60 minutes** after the last key (the cap). Changed by the user during the pilot, 2026-12-06: "Can we increase
  to 1h wait, keep the 3 mins play time" (was 15 minutes, from their longest delay "up to 10 mins approx"); and
  "so I can keep using the PC instead of hands off, just hands off maple is enough": in the wait the game is left
  alone, not minimized and not in front, and the PC is in use (`kick_session.py` lists only the game's windows,
  dialog boxes and the game's own processes' windows, never the user's).
- **The board, the adapter:** the Leonardo that enumerates as a Logitech receiver (046D:C52B); the FT232R (0403:6001,
  COM8) that carries the commands. Both are plugged in before the client starts. **The old dongle** (the real
  receiver the board copies) stays unplugged in every session. `--forward-keys` is off unless an arm says so.

## What is known (do not re-derive)
**Seen by the user (2026-12-06; none of it captured):**
- SendInput: "I leveled for days 1-32 without a single kick, tons and tons of lie detectors tho." **So the bot's play
  itself is out as the cause** (the user: "we can rule out the human vs bot gameplay"): what is left is how the keys
  arrive.
- JenkinsJob2 (assassin, level 12, its own account): 5-10 kicks since the Arduino work began. JenkinsJob4 (a fresh
  character on another account): kicked after an Arduino hunt; then a SendInput hunt **with the board and the adapter
  still plugged in**, and no kick in the hour after.
- The board plugged in and typing nothing: the spearman AFK a whole night, no kick; other characters AFK for shorter
  times, no kick. And "a few mins after first key input from arduino (no forwarding) got kicked today on a fresh
  account".
- Kicks came with `--forward-keys` on and off, and **after the old dongle was unplugged**.
- Where the kick found the game: after F8 with serve idle, in hand play through the board, in hand play on the own
  keyboard with the board idle, once shortly after a portal, AFK "after using serve for a short while"; "it also might
  have happened mid hunt, not sure". The keyboard is a Keychron (Bluetooth), the mouse a Razer (wired).

**Measured (docs/arduino.md, `...\work\second-pc\usb-identity\`):** the board's device and configuration descriptors
equal the real receiver's except `bMaxPacketSize0` 64 (32) and the configuration's string index 0 (4); its three
report descriptors have the receiver's lengths (59 / 148 / 98) and Windows parses the same eight HID collections,
field for field; the firmware does not use Arduino's Keyboard.h. The board's keys arrive with SendInput's scan codes
and without the "injected" flag (`keys_check.py`). The live hunts through the board were "indistinguishable from
previous serves" in play (217 s, 378 s; 0 refused, dead-man 0).

**The candidates** (D1-D5 from the hand-over, D6-D9 found by this session):
| # | The difference | State |
|---|---|---|
| D1 | `bMaxPacketSize0` 64 (32) | open: step 6 (Arduino's core) |
| D2 | the configuration's string index 0 (4) | open: step 6 |
| D3 | the vendor (HID++) interface is described and answers nothing | open: step 5 (the sketch) |
| D4 | two C52B receivers on this PC | **out** (the user: kicks after the old dongle was unplugged) |
| D5 | the report descriptors' raw bytes are rebuilt, not copied | open, not readable on Windows: no step of its own (step 4 covers it) |
| D6 | the adapter: an FTDI serial port beside the game | being there: **out** (the night AFK, JenkinsJob4's hour). Opened and talking: step 2, arm K0 |
| D7 | Windows' device history holds the stock Arduino (2341:8036) and its bootloader (2341:0036) | open: step 3 |
| D8 | the key stream: an 8 ms grid; Windows itself repeats a key the board holds (SendInput's holds repeat nothing); no "injected" flag | open: step 2 decides whether it matters |
| D9 | the accounts: the kicks are on fresh accounts, the SendInput days on older ones | answered by the user: not tested. One point against it: JenkinsJob4's clean SendInput hour after its kick |

These rest on what the user saw, in small numbers and uncaptured. An arm of step 2 that contradicts one (a kick with
no key sent) puts it back.

## Step 1 - put the kick on record and count it (one executor session, Opus medium; the user at the game ~1-2 hours)
**Built first (in `tools/hw/`, nothing in `neuro/` or `firmware/`):** `kick_session.py`, one command per session.
- `start --arm A --character NAME`: **refuses** when the plug state is not the arm's (present devices: exactly one
  046D:C52B and the adapter 0403:6001) or when no game window exists. It writes the "before" files, starts the
  watcher, runs the dose from the hunt worktree (`.claude/worktrees/tmp-assassin-brain`: `python -m neuro run OUT
  --seconds 120 --character JenkinsJob --arduino COM8`: both characters hunt on the JenkinsJob profile, as the kicked
  sessions did - the user, 2026-12-06) with its console teed, then waits until the kick or the cap. The
  arm is a named recipe (the dose's command, the plug state), so later steps add arms without changing the tool.
- **The watcher** runs from the dose's start (a kick inside the hunt is caught too) and uses only the window list, as
  the bot's focus guard does: no handle on the game's process, no screen grab while the game runs. Every 0.5 s: the
  top-level windows whose title or class is the game's. The game window gone, or a new dialog of the game = the kick:
  the time, the phase (`dose` or `wait`), the dialog's text (its child controls), one full-screen PNG.
- **Kept per session**, `F:\dev\maple-corpus\work\arduino-kick\step1\<date_time>_<arm>_<character>\`: `session.json`
  (arm, character, map, the plug state found, this character's previous session and its outcome, the times of the
  dose's first and last key and of the end, the outcome `kicked | survived | void`, the phase, seconds from the first
  key and from the last key to the kick, the dialog's text), `console.txt`, the hunt's folder (log.txt, ticks.jsonl,
  the board's counters), `kick.png`, `pnp_before.txt` / `pnp_after.txt` (present devices of the classes HIDClass,
  Keyboard, Mouse, USB, Ports), `usb_dump.txt` + `hid_caps.txt`, `events.txt` (the logs Application, System,
  Microsoft-Windows-Kernel-PnP/Configuration and /Device Management, Microsoft-Windows-UserPnp/DeviceInstall, from the
  session's start to its end + 60 s), `services.txt` (services and drivers running before and after: names, the
  difference), `game_files.txt` (files under the game's folder changed in the session; text files under 1 MB copied).
- `report`: the gate's table and `step1\report.md`.
- Tests (`tests/test_kick_session.py`, no game): the plug check refuses each wrong state; the watcher reports a
  vanished window and a new dialog of a stand-in process within 1 s, with the dialog's text and the phase.

**The 6 sessions:** JenkinsJob2 and JenkinsJob4 in turn, 3 each, on one day. **One session, the user's part** (the
tool prints each line when it is due):
1. The board and the adapter are plugged in, the old dongle is not; then start the client (never plug or unplug
   while it runs). Log in, walk to the character's hunt spot, chat minimized, the window as CLAUDE.md asks.
2. `kick_session.py start --arm A --character NAME`; the dose runs 120 s. A Lie Detector in the dose: answer it; the
   session is `void` and is run again. So is a dose that sent no key (our name tag not found on the borrowed
   profile); twice for one character: stop, that character gets its own profile first.
3. At the dose's end walk the character to its wait spot (the own keyboard, the same spot every session, question
   1), then click out of the game and leave it alone (not minimized; the PC is the user's) until the tool says
   "kicked" or "cap" (60 minutes, "Words").
4. At the cap close the client by its own menu. The next session is a new start of the client. The pilot ran with
   the 15-minute cap and was carried on to 60 by `kick_session.py extend --cap-min 60` (the client left open).

**The pilot:** the first session. It must end with the kick seen by the tool within 2 s of the user's own note of
it, and `kick.png` or the dialog's text must show the error. If the tool misses it: fix the watcher and repeat; the
pilot counts among the 6 only when the protocol was followed.

**GATE.** Sessions kicked before the cap, of 6:
- **Met: 4 or more.** The baseline is the user's SendInput days with no kick; were a SendInput session's true kick
  rate even 10 %, 4 of 6 would come up 0.13 % of the time.
- Reported beside it, not gated: seconds from the first key and from the last key to the kick (n, min, median, max,
  each value); the phase of each kick; the table per character; what `events.txt`, `services.txt` and
  `game_files.txt` show at a kick that they do not show in a survived session; the dialog's exact text.

**STOP RULES of step 1** (and the plan's rules below):
- **Kicked in 1 or none of 6:** the kick is not reproduced by a 120 s hunt and a 60-minute wait. The plan stops
  here with every session's row; the user closes it or names what the kicked sessions had that these did not.
- **Kicked in 2 or 3 of 6:** stop with the numbers; the user decides on a second block of 6.
- More than 3 void sessions, or the pilot failing twice: stop.

## Steps 2-6, scoped (written out after step 1; each: what is measured, n, where the sessions live, a gate, a stop rule, a prompt)
Every later step adds arms to `kick_session.py` and runs arm A beside them as that day's control. A step **finds the
cause** when its changed arm is not kicked while A, the same day, still is: **the plan ends there**, the later steps
are not run. A step that changes nothing: the next one.
| Step | What it measures | Needed when | Cost |
|---|---|---|---|
| 2 - the smallest dose | arm K1: the link opened, ONE tap of one walk key from the board, the wait. Kicked -> arm K0: the link opened and its heartbeats for 120 s, no key (D6). Not kicked -> step 2b (no arm of the user's own play through the board: the bot's play is out, above) | step 1's gate met | no firmware, a tool arm |
| 2b - the key stream | only when K1 is not kicked (the stream matters, D8): the board's keys against SendInput's and the own keyboard's from Raw Input, no game (`rawsrc_probe.py`, `forward_bench.py`): the grid, Windows' repeats, press lengths; each property the PC side can change (`--arduino-tick`, no held keys) becomes an arm | K1 not kicked | PC side only |
| 3 - what Windows holds on the board | K1 kicked = one key from this device is enough. A dump in a session's conditions: the descriptors again (`usb_dump.py`, `hid_caps.py`), what Raw Input names as the key's device, and what Windows keeps per device - parent, driver stack (Logitech's package claims the board's interface 0), ids, descriptions, container, install dates, the history's Arduino entries (D7), the answers to feature and HID++ requests. Each field unlike a real keyboard's = a candidate with its cost; the reversible ones (D7's entries removed, exported first) become arms here | K1 kicked | a dump script, registry entries |
| 4 - the other identity | the board under the stock Arduino identity (2341:8036; the earlier sketch from git history, no new code), arm A. Not kicked -> the copied identity is the cause: steps 5-6 narrow it. Kicked too -> no detail of the copy is the cause (D1-D3, D5 out): the plan stops with "any key of this board" | step 3's arms changed nothing | one flash, the current build re-flashable |
| 5 - the HID++ interface | (a) not described, or (b) a minimal answer (D3) | step 4: the stock identity not kicked | a sketch change |
| 6 - the core's two fields | `bMaxPacketSize0` 32 and the string index 4 in a repo-local copy of Arduino's core (D1, D2) | step 5 changed nothing | **the user's explicit OK before the copy is made** |

## Stop rules (every step)
1. A gate missed: stop with the numbers, no workaround. A step's sessions run on one day, its arms in turn.
2. An account that cannot log in after a kick (a lock or a ban): stop at once, report the arm and the session; no
   other account without the user's word.
3. A session whose protocol was broken (the wrong plugs, serve in place of the arm's command, keys of another tool,
   the wait interrupted) is `void`: kept on disk, run again.
4. One change per arm, and only a difference that was measured (D1-D9, or a field step 3 finds). No guess about what
   the client checks: a step's result is a kick count.
5. `neuro/` does not change in any step. `firmware/` changes only in steps 5-6 (step 4 flashes an earlier commit's
   sketch); Arduino's installed core never. **Except kick recording (the user, 2026-12-06: "I allow changing neuro
   for this, logging and analyzing kick messages should be part of the main project"):** branch `kick-watch` (00fc0c5,
   off `dev`) - `neuro/runtime/kick.py`, run / serve record every kick into `<corpus>/kicks/` and serve saves its
   console; merged into `kick-hunt`. The user's reason: "it seems like it is not reproduced in our tests, I had a
   very different experience with serve --arduino".
6. Findings 3 and 5-9 of REPORT-arduino-review.md stay out unless a measurement here lands on one.

## Session prompt, step 1 (ready to paste; Opus, medium; ends with the `handoff` skill)
```
Execute PLAN-arduino-kick.md step 1 exactly: read the plan's "Words", "What is known", "Step 1" and "Stop rules"
first. Branch `arduino-kick` off `arduino-kick-plan`, worktree `.claude/worktrees/arduino-kick`.
Build `tools/hw/kick_session.py` (start, report; an arm is a named recipe) and `tests/test_kick_session.py` as the
step describes; run only that test file. Nothing in `neuro/` or `firmware/` changes. The dose runs from the hunt
worktree `.claude/worktrees/tmp-assassin-brain` (do not edit it, do not switch its branch). Reuse
`tools/hw/usb_dump.py` and `hid_caps.py` for the "before" files and `neuro/runtime/window.py` to find the game
window; the watcher opens no handle on the game's process and grabs no screen while the game runs.
Then run the 6 sessions of arm A with the user at the game, JenkinsJob2 and JenkinsJob4 in turn, the pilot first:
before each one say which character and which plugs; after each one give its row. Both hunt on the JenkinsJob
profile; at a character's first session ask the user for its hunt spot and its wait spot and keep them in session.json. Do not change the dose (120 s)
or the cap (15 min). No SendInput session is run. Everything goes to F:\dev\maple-corpus\work\arduino-kick\step1\ .
Stop when a stop rule fires. At the end write step1\report.md and the block "Step 1, <date>" into the plan: kicked
of 6, first key -> kick and last key -> kick (n, min, median, max, each value), each kick's phase, the table per
character, what the event, service and game-file snapshots show at a kick, the dialog's exact text, and "what
surprised me". Lead the report with the decision the user must make.
```

## Questions for the user (answered 2026-12-06)
1. The profiles: "I was running JenkinsJob2 and 4 on with the JenkinsJob profile, it's a hack that was working, no
   problem creating profiles for them." Step 1 keeps the JenkinsJob profile. The hunt spot and the wait spot of each
   character: asked at its first session.
2. Step 1's size (6 sessions, a 120 s dose, a 15-minute cap): OK'd with the plan.

## Commands (from the repo root)
```powershell
.venv\Scripts\python tools\hw\kick_power.py                    # an A-against-S gate's sample size (the first draft; unused now)
.venv\Scripts\python tools\hw\survey_hunts.py OUT_DIR FOLDER [FOLDER ...]   # the survey of hunt folders (the last ticks)
.venv\Scripts\python tools\hw\kick_session.py start --arm A --character NAME | report     # step 1 (not built yet)
```
