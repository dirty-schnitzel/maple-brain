# Session prompt: the Leonardo over the USB-to-TTL adapter, then a live serve test

Run as: Opus, medium. Branch `serve-arduino`, worktree `.claude/worktrees/serve-arduino` (work there, not in the
main folder). The user is at the board and the game for every step. Read first: `docs/arduino.md` (the whole
state), `firmware/README.md` (build, flash, recovery).

## The goal
The board, flashed as `receiver_nocdc` (a Logitech Unifying receiver 046D:C52B without a USB serial port), is
commanded through the USB-to-TTL adapter on pins 0 / 1, and `serve --arduino COMn` hunts with every key leaving
through it. Today the board carries the `receiver` build: it enumerates correctly, its USB serial port is dead
under Logitech's driver, and no key has been typed through the new firmware yet.

## Steps, in this order (stop at the first that fails, with what was seen)
1. **The adapter.** Ask the user which adapter it is; read its chip from Device Manager / `arduino-cli board list` /
   `Get-PnpDevice -Class Ports`. Its RX must take the Leonardo's 5 V TX (the jumper, the chip's data sheet): if that
   cannot be confirmed, stop and ask - do not wire. Wiring: adapter TX -> pin 0, adapter RX <- pin 1, GND - GND,
   VCC not connected. Note the adapter's COM port.
2. **Flash `receiver_nocdc`.** Ask before flashing. `firmware\build.ps1 -Board receiver_nocdc` (compile), then the
   user double-taps reset; find the bootloader's port within ~8 s (`arduino-cli board list`, 2341:0036) and run
   `firmware\build.ps1 -Board receiver_nocdc -Upload -Port COMb -Bootloader`. This path has never been run: if the
   script's upload call is wrong, fix the script (the plain arduino-cli call is in firmware/README.md, "Recovery").
3. **The identity.** `tools\hw\usb_dump.py 046d --out F:\dev\maple-corpus\work\second-pc\usb-identity\nocdc.txt` and
   `tools\hw\hid_caps.py 046d:c52b --out ...\nocdc_caps.txt`. Expected: device class 00/00/00, 3 interfaces (0-2),
   endpoints 1-3 at 8 / 8 ms, 8 / 2 ms, 32 / 2 ms, no error-code-10 device, no COM port of the board, the eight HID
   collections identical to the real receiver's. Report the table against `docs/arduino.md`'s.
4. **The link, no game** (Notepad in front, the user's hands off the keyboard): `tools\hw\p2_link.py COMn` on the
   adapter's port - the dead-man and release-all first (a key left held = stop, PLAN-second-pc stop rule 3), then
   command -> answer times, then typed pairs. Then by hand through `tools\hw\link.py`: every key name of
   `leonardo.CODES` arrives as the right key (letters, digits, arrows, shift / ctrl / alt, F1-F10, space, enter,
   the six navigation keys); a mouse move and a click. A wrong key is a firmware bug (`usageOf` in the sketch,
   the report layout in `logi_hid.cpp`): fix, re-flash, repeat.
5. **The live serve test.** Stop any running `serve` / `run` first (by command line). Elevated console, the game
   window as CLAUDE.md "Environment": `.venv\Scripts\python -m maplebrain serve runs\v2 --arduino COMn`, F7, a
   3-minute hunt, F8. The user says what they saw. Then the run folder goes to the `run-analyst` agent: keys sent
   vs answered vs refused, the dead-man count, the link never lost, kills and the hunt's usual numbers against a
   SendInput hunt of the same map. Then once more with `--arduino-tick 7.5`.

## Done means
Steps 1-5 reported with their numbers; `docs/arduino.md` updated ("Not checked yet" emptied or made exact, the
timing section with the measured command -> answer times at the 8 ms poll); tests of anything changed on the PC side
written first and green (`pytest tests/test_leonardo.py`); committed and pushed on `serve-arduino`; the `handoff`
skill.

## Stop rules
- A key or button left held after the bot stops sending: stop.
- The board does not enumerate after a flash: recover it (double-tap reset, firmware/README.md), then stop and report.
- The game or Windows reacts to the device in a way a keyboard would not (a driver prompt, a Logitech pairing
  window, keys doubled or dropped): stop with what was seen - no workaround.
- Do not change the identity's values, the 8 ms poll, or go back to the USB serial port: those are the user's
  decisions (2026-12-05). Do not edit the installed Arduino core.

## Leave alone
The main folder and other worktrees; the `[no-merge] brain:` commits; `serve`'s recording keys (F5 / F6).
