# PLAN-arduino-kick: does the Arduino key path get the game kicked, and by which difference

**Status: PROPOSED 2026-12-06** (the plan session; branch `arduino-kick-plan`). Nothing is built. Step 1 is written
out; steps 2-6 are scoped only and are written out (numbers, gate, prompt) after step 1's result. Open: "Questions for
the user" 1-3.

## The goal (the user, 2026-12-06)
"I clearly have a problem when arduino keys are used (no capture); getting kicked shortly after. Injected software keys
(python ctypes) trigger lie detectors but not kick as fast." First decide, with numbers, whether the Arduino key path
really shortens a game session's life. If it does: find which difference between the board and the real Logitech
receiver (046D:C52B), or between its keys and SendInput's, causes it - the cheapest and most reversible check first.

## In short
- **Nothing on disk shows a kick.** The 20 hunt folders of 2026-12-05 / 06 (15 Arduino, 2 SendInput, 3 unknown) all
  ended by F8, Ctrl+C in a focus pause, the HP rule or a Lie Detector; the HUD was read to the last tick of each
  (`F:\dev\maple-corpus\work\arduino-kick\survey\survey.txt`, `tools/hw/survey_hunts.py`). Serve's console is not
  saved, so nothing after an F8 is on record. Windows' Application and System logs hold no game entry in those hours.
- **The kicks come after the keys, not during a hunt** (the user's answers, below). So the unit is not a hunt but a
  **session**: one start of the client, one short hunt, then a hands-off wait. A hunt's length says nothing.
- **Step 1** runs 6 sessions through the board and 6 on SendInput with the board unplugged, interleaved on one day on
  the two test characters, and counts the kicks inside 15 minutes. **If the board's sessions are not kicked more
  often, the plan closes there.**
- **Then the cheapest split first:** is the board being plugged in enough, or must it type (step 2, no firmware)?
  That answer picks the branch: the USB identity (steps 3-6) or the key stream (step 2b). Firmware is touched from
  step 5, Arduino's core only in step 6 and only on the user's explicit OK.

## Words
- **Kick:** the game closes with an error box; the user's words for it: "game closes with error you got kicked" (the
  exact text is read by step 1's tool at the first kick).
- **Session:** one start of the client to its end (a kick, or the user closing it at the cap).
- **Dose:** the keys of one session: one hunt of 120 s (`run --seconds 120`), nothing else from the bot.
- **Wait, cap:** after the dose's last key the character stands with no key and no mouse; the session ends at a kick
  or after 15 minutes (the cap; the user's longest delay: "up to 10 mins approx").
- **Arm A:** the board and its USB-to-TTL adapter plugged in before the client starts, the dose through
  `--arduino COM8`. **Arm S:** both unplugged before the client starts, the dose on SendInput - a SendInput session
  as before 2026-12-05. `--forward-keys` is off in both (the user was kicked with it on and with it off).
- **The board, the adapter, the real receiver:** the Leonardo that enumerates as 046D:C52B; the FT232R (0403:6001,
  COM8) that carries the commands; the user's own Unifying receiver, plugged in at all times unless a step says so.

## What is known (do not re-derive)
**The user's answers (2026-12-06):** every Arduino session was kicked, no SendInput session so far; with
`--forward-keys` on and off; never mid-hunt: after F8 with serve idle, playing by hand through the board, playing by
hand on the own keyboard with the board idle, once shortly after a portal, "other times when AFK with or without serve
(after using serve for a short while)"; the delay "very shortly after keys on a fresh brand new acc, also sometimes a
bit longer (up to 10 mins approx)". Test characters: a newer assassin (level 12) and a fresh Beginner of 2026-12-06.

**Measured (docs/arduino.md, `...\work\second-pc\usb-identity\`):** the board's device and configuration descriptors
equal the real receiver's except `bMaxPacketSize0` 64 (32) and the configuration's string index 0 (4); its three
report descriptors have the receiver's lengths (59 / 148 / 98) and Windows parses the same eight HID collections,
field for field; the firmware does not use Arduino's Keyboard.h. The live hunts through the board were
"indistinguishable from previous serves" in play (217 s, 378 s; counters: 0 refused, dead-man 0).

**What differs, every candidate this plan may test** (D1-D5 from the hand-over, D6-D9 found by this session):
| # | The difference | Reversible without firmware |
|---|---|---|
| D1 | `bMaxPacketSize0` 64 (32) | no: Arduino's core |
| D2 | the configuration's string index 0 (4) | no: Arduino's core |
| D3 | the vendor (HID++) interface is described and answers nothing | no: the sketch |
| D4 | two C52B receivers on this PC while the board is plugged in | yes: pull the real one |
| D5 | the report descriptors' raw bytes are rebuilt, not copied | no, and not readable on Windows |
| D6 | the adapter: an FTDI serial port beside the game, opened by the bot | yes: unplug it (the board then types nothing) |
| D7 | Windows' device history holds the stock Arduino (2341:8036) and its bootloader (2341:0036) | yes: remove the entries |
| D8 | the key stream: an 8 ms grid, and Windows itself repeats a key the board holds (SendInput's holds repeat nothing) | partly: `--arduino-tick`, the PC side |
| D9 | the accounts: the kicks were on fresh accounts, the SendInput experience on older ones | yes: step 1 uses the same characters for both arms |

D9 is why step 1 comes first: the two key paths have not been run on the same account, map and day, with the wait.

## Step 1 - reproduce and count (one executor session, Opus medium; the user at the game for ~3-4 hours)
**Built first (in `tools/hw/`, nothing in `neuro/` or `firmware/`):** `kick_session.py`, one command per session.
- `plan`: prints the 12 sessions' order. Each character gets 3 A + 3 S, in pairs whose order (AS / SA) is drawn from
  seed 1206; the characters alternate pair by pair. The order is fixed before the first session.
- `start --character NAME`: takes the next session of the order. It **refuses** when the plug state does not fit
  the arm (present devices 046D:C52B count and 0403:6001: arm A = 2 receivers + the adapter, arm S = 1 + none) or
  when no game window exists. It writes the "before" files, runs the dose from the hunt worktree
  (`.claude/worktrees/tmp-assassin-brain`, the same code in both arms: `python -m neuro run OUT --seconds 120
  --character NAME [--arduino COM8]`) with its console teed, then watches until the kick or the cap.
- **The watcher** uses only the window list, as the bot's focus guard does (no handle on the game's process, no
  screen grab while the game runs): every 0.5 s the top-level windows whose title or class is the game's. The game
  window gone, or a new dialog of the game = the kick: the time, the dialog's text (its child controls), one
  full-screen PNG. The same watcher runs in both arms.
- **Kept per session**, `F:\dev\maple-corpus\work\arduino-kick\step1\<date_time>_<arm>_<character>\`: `session.json`
  (arm, character, map, the plug state found, the previous session of this character and its outcome, the times of
  the dose's start and last key and of the end, the outcome `kicked | survived | void`, seconds from the last key to
  the kick, the dialog's text), `console.txt`, the hunt's folder (log.txt, ticks.jsonl, the board's counters),
  `kick.png`, `pnp_before.txt` / `pnp_after.txt` (present devices of the classes HIDClass, Keyboard, Mouse, USB,
  Ports), `usb_dump.txt` + `hid_caps.txt` (arm A), `events.txt` (the logs Application, System,
  Microsoft-Windows-Kernel-PnP/Configuration and /Device Management, Microsoft-Windows-UserPnp/DeviceInstall, from
  the session's start to its end + 60 s), `services.txt` (services and drivers running before and after: names, the
  difference), `game_files.txt` (files under the game's folder changed in the session; text files under 1 MB copied).
- `report`: the gate's table and `step1\report.md`.
- Tests (`tests/test_kick_session.py`, no game): the order is balanced and the same for the same seed; the plug
  check refuses each wrong state; the watcher reports a vanished window and a new dialog of a stand-in process
  within 1 s, with the dialog's text.

**One session, the user's part** (the tool prints each line when it is due):
1. Set the plugs for the arm, then start the client (never plug or unplug while it runs). Log in, walk to the
   character's hunt spot, chat minimized, the window as CLAUDE.md asks.
2. `kick_session.py start --character NAME`; the dose runs 120 s. A Lie Detector in the dose: answer it; the session
   is `void` and is run again.
3. At the dose's end walk the character to its wait spot (the own keyboard, the same spot every session, question
   1), then hands off keyboard and mouse until the tool says "kicked" or "cap".
4. At the cap close the client by its own menu. The next session is a new start of the client.

**The pilot:** the first A session of the order. It must end with the kick seen by the tool within 2 s of the
user's own note of it, and `kick.png` or the dialog's text must show the error. If the tool misses it: fix the
watcher and repeat; the pilot counts among the 6 only when the protocol was followed.

**GATE (numbers; `tools/hw/kick_power.py`).** Sessions kicked before the cap, A against S, 6 each:
- **Met** (the board's path is kicked more often; Fisher's exact test, one-sided, p < 0.05): **4 / 0, 5 / 0, 6 / 0,
  5 / 1, 6 / 1 or 6 / 2.** The chance to meet it is 0.89 when the true rates are 0.9 / 0.1, 0.56 at 0.8 / 0.2.
- Reported beside it, not gated: seconds from the last key to the kick per arm (n, min, median, max, each value);
  the same table per character; the S sessions that followed a kicked A session of the same character, apart; what
  `events.txt`, `services.txt` and `game_files.txt` show at a kick that they do not show in a survived session.

**STOP RULES of step 1** (and the plan's rules below):
- **The gate missed with S kicked 3 or more of 6:** the kick does not need the board on these accounts. The plan
  closes; the report says so with every session's row.
- **The gate missed otherwise** (A kicked 3 or fewer; or 4 / 1, 5 / 2, 4 / 2: p 0.12-0.28): no shortening shown at
  n = 6. Stop with the numbers: the user closes the plan or asks for a second block of 6 + 6.
- **S kicked only right after a kicked A session of the same character:** a kick may mark the account. Stop with the
  rows; the user decides (S again on a day with no A session).
- More than 3 void sessions, or the pilot failing twice: stop.

## Steps 2-6, scoped (written out after step 1; each: what is measured, n, where the sessions live, a gate, a stop rule, a prompt)
Every later step adds arms to `kick_session.py` and re-runs A and S as that day's controls (3 each). A step **finds
the cause** when its changed arm is kicked no more often than S while A is still kicked: **the plan ends there**, the
steps after it are not run. A step that changes nothing: the next one.
| Step | What it measures | Needed when | Cost |
|---|---|---|---|
| 2 - there, or typing | arm P: the board and the adapter plugged in, never commanded, the dose on SendInput. Then, only if P is kicked: the board alone, the adapter alone (D6) | step 1's gate met | no firmware, plugs only |
| 2b - the key stream | P survives = the keys' use: the board's keys against SendInput's and the own keyboard's from Raw Input, no game (`rawsrc_probe.py`, `forward_bench.py`): the grid, Windows' repeats, press lengths (D8); each property the PC side can change becomes an arm | P kicked no more than S | PC side only |
| 3 - one receiver | arm A with the real receiver's plug pulled (D4); needs a wired keyboard and mouse (question 3) | P kicked | plugs only |
| 4 - side by side again | the board and the real receiver on one hub, in a session's conditions: the descriptors (`usb_dump.py`, `hid_caps.py`), and what Windows keeps per device - parent, driver stack, ids, descriptions, container, install dates, the history's Arduino entries (D7), the answers to feature and HID++ requests. Each field that differs = a candidate with its cost; the reversible ones (D7) become arms here | step 3 changed nothing | a dump script; registry entries removed (exported first) |
| 5 - the HID++ interface | (a) not described, or (b) a minimal answer copied from what the real receiver answers (read first) (D3) | step 4's reversible arms changed nothing, or its dump points here | a sketch change; the old build stays flashable |
| 6 - the core's two fields | `bMaxPacketSize0` 32 and the string index 4 in a repo-local copy of Arduino's core (D1, D2) | everything above changed nothing | **the user's explicit OK before the copy is made** |

D5 (the raw bytes) has no step: nothing on this PC can read them. If steps 2-6 change nothing, the plan stops there
with that as the open candidate.

## Stop rules (every step)
1. A gate missed: stop with the numbers, no workaround. A step's sessions run on one day, both arms interleaved.
2. An account that cannot log in after a kick (a lock or a ban): stop at once, report the arm and the session; no
   other account without the user's word.
3. A session whose protocol was broken (the wrong plugs, serve in place of `run`, keys of another tool, the wait
   interrupted) is `void`: kept on disk, run again.
4. One change per arm, and only a difference that was measured (D1-D9, or a field step 4 finds). No guess about
   what the client checks: a step's result is a kick count.
5. `neuro/` does not change in any step. `firmware/` changes only in steps 5-6; Arduino's installed core never.
6. Findings 3 and 5-9 of REPORT-arduino-review.md stay out unless a measurement here lands on one.

## Session prompt, step 1 (ready to paste; Opus, medium; ends with the `handoff` skill)
```
Execute PLAN-arduino-kick.md step 1 exactly: read the plan's "Words", "Step 1" and "Stop rules" first. Branch
`arduino-kick` off `dev` with `arduino-kick-plan` merged in, worktree `.claude/worktrees/arduino-kick`.
Build `tools/hw/kick_session.py` (plan, start, report) and `tests/test_kick_session.py` as the step describes; run
only that test file. Nothing in `neuro/` or `firmware/` changes. The dose runs from the hunt worktree
`.claude/worktrees/tmp-assassin-brain` (do not edit it, do not switch its branch). Reuse `tools/hw/usb_dump.py` and
`hid_caps.py` for the "before" files and `neuro/runtime/window.py` to find the game window; the watcher opens no
handle on the game's process and grabs no screen while the game runs.
Then run the 12 sessions with the user at the game, in the order `plan` printed, the pilot first: before each one
say which arm, which plugs and which character; after each one give its row. Do not change the order, the dose
(120 s) or the cap (15 min). Everything goes to F:\dev\maple-corpus\work\arduino-kick\step1\ .
Stop when a stop rule fires. At the end write step1\report.md and the block "Step 1, <date>" into the plan: the
gate's table (A kicked / S kicked of 6, p), last key -> kick per arm (n, min, median, max, each value), the table
per character, the S sessions after a kicked A session, what the event, service and game-file snapshots show at a
kick, the dialog's exact text, and "what surprised me". Lead the report with the decision the user must make.
```

## Questions for the user
1. The two characters' names, whether they are on one account or two, the profile each hunts with
   (`--character`; the level-12 assassin needs its own name tag picture), and for each a hunt spot and a wait spot
   no mob reaches.
2. Step 1's size: 6 + 6 sessions, a 120 s dose, a 15-minute cap - up to ~4 hours on one day, less when the board's
   sessions are kicked early. A 12-minute cap or 5 + 5 is shorter but weaker (5 + 5 meets the gate only at 4 / 0,
   5 / 0 or 5 / 1).
3. Are your keyboard and mouse on the real receiver? Step 3 pulls it and then needs wired ones.

## Commands (from the repo root)
```powershell
.venv\Scripts\python tools\hw\kick_power.py                    # the gate's passing results and its power, n = 4..10
.venv\Scripts\python tools\hw\survey_hunts.py OUT_DIR FOLDER [FOLDER ...]   # the survey of hunt folders (the last ticks)
.venv\Scripts\python tools\hw\kick_session.py plan | start --character NAME | report     # step 1 (not built yet)
```
