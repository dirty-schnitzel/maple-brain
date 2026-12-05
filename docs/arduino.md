# The Arduino key path

Branch `serve-arduino` (worktree `.claude/worktrees/serve-arduino`). State of 2026-12-05. How to build, flash and
recover the board: `firmware/README.md`. The measuring plan this grew out of: `PLAN-second-pc.md`.

## What it is
An Arduino Leonardo (ATmega32U4) is the keyboard + mouse of the PC its USB plug is in. The bot sends it 6-byte
commands over a serial line; the board turns each into a USB HID report. Nothing is injected with SendInput.

```
 maplebrain  --  keyboard._send  --  leonardo.Leonardo(port)  --  serial, 115,200 baud  --  the Leonardo  --  USB HID  --  the game's PC
```

| Piece | Where |
|---|---|
| The PC side: `--arduino PORT [--arduino-tick MS]` on `run` / `serve` / `goto` | `maplebrain/leonardo.py` (the protocol in its docstring), `maplebrain/keyboard.py` (`use_sender`), `maplebrain/__main__.py`; tests `tests/test_leonardo.py` |
| The firmware | `firmware/leonardo_hid/leonardo_hid.ino` (commands, the queue, the 1 s dead-man), `logi_hid.h / .cpp` (the USB HID side) |
| The board entries (the USB identity) | `firmware/hardware/maplebrain/avr/boards.txt`: `receiver`, `receiver_nocdc` |
| Build / flash | `firmware/build.ps1` (arduino-cli 1.6.0 at `C:\Users\Yoav\dev\arduino-cli\`, core `arduino:avr` 1.8.8) |
| Dumps | `tools/hw/usb_dump.py` (device / configuration / strings through the hub), `tools/hw/hid_caps.py` (the HID collections Windows parsed) |
| Bench tools | `tools/hw/link.py`, `p2_link.py`, `p3_grid.py` (PLAN-second-pc P2 / P3) |
| The dumps taken | `F:\dev\maple-corpus\work\second-pc\usb-identity\`: `before.txt`, `after.txt`, `before_caps.txt`, `after_caps.txt`, `c52b_caps.txt` |

The PC side takes the port by name only (`--arduino COM7`); nothing looks the board up by vendor / product id.

## The USB identity (the user, 2026-12-05)
The board enumerates as the user's own Logitech Unifying receiver, 046D:C52B, not as an Arduino. The target was
chosen because the firmware is a keyboard and a mouse, as a receiver is, and because every value could be read from
the real unit on this PC.

| Field | Stock Leonardo | The real receiver | The board, `receiver` (flashed 2026-12-05) | `receiver_nocdc` (built, not flashed) |
|---|---|---|---|---|
| idVendor:idProduct | 2341:8036 | 046D:C52B | 046D:C52B | 046D:C52B |
| bcdDevice | 0100 | 2411 | 2411 | 2411 |
| Strings | "Arduino LLC" / "Arduino Leonardo" | "Logitech" / "USB Receiver" | as the receiver | as the receiver |
| Serial string | "HIDFG" | none | none | none |
| Device class | EF/02/01 | 00/00/00 | EF/02/01 | 00/00/00 |
| bMaxPacketSize0 | 64 | 32 | 64 | 64 |
| Max power | 500 mA | 98 mA | 98 mA | 98 mA |
| Configuration's string index | 0 | 4 | 0 | 0 |
| Interfaces | CDC x2, one HID (mouse + keyboard by report id) | 0 boot keyboard, 1 boot mouse, 2 vendor | CDC x2, then the receiver's three (2-4) | the receiver's three (0-2) |
| HID endpoints: packet / interval | 64 / 1 ms | 8 / 8 ms, 8 / 2 ms, 32 / 2 ms | as the receiver (endpoints 4-6) | as the receiver (endpoints 1-3) |
| Report descriptors | 101 bytes | 59 / 148 / 98 bytes | 59 / 148 / 98 | 59 / 148 / 98 |
| bcdHID | 1.01 | 1.11 | 1.11 | 1.11 |

How it is done without editing the installed core: the ids, strings and power are build flags of a repo-local
board entry that references Arduino's core; the interfaces are a PluggableUSB module of the sketch
(`logi_hid.cpp`) in place of the Keyboard / Mouse / HID libraries; the device descriptor is answered by that same
module, which the core asks before it answers itself (USBCore.cpp, `SendDescriptor`).

**Measured after the flash:** all eight HID collections Windows parsed from the board are identical, field for
field, to the real receiver's (`after_caps.txt`). The raw report-descriptor bytes cannot be read on Windows (the
hub refuses the request, no public dump has them): `logi_hid.cpp`'s are rebuilt from the parsed list and have the
receiver's lengths; a byte-level difference with the same meaning cannot be ruled out.

### What still differs from the real receiver
- `bMaxPacketSize0` 64 (32) and the configuration's string index 0 (4): fixed inside Arduino's core. Matching them
  needs a copy of the core in the repo-local platform - not done, not asked.
- The vendor ("HID++") interface is described but never answers. Logitech's software asks it questions.
- With `receiver` only: everything the USB serial port adds (class EF/02/01, an interface association, two CDC
  interfaces, endpoints 1-3 in front of the HID ones).
- Outside the firmware: a double-tap of reset shows "Arduino Leonardo bootloader" (2341:0036) for ~8 s; Windows
  keeps the old Arduino devices in its history; this PC shows two C52B receivers while the board is plugged in here.

## Found at the first flash: no USB serial port under Logitech's driver
On this PC Logitech's driver package (`oem34.inf`) claims `USB\VID_046D&PID_C52B&MI_00`. On the real receiver
interface 0 is the keyboard; on the `receiver` board it is the serial port's control interface. Result: "Logitech
USB Input Device", error code 10, no COM port. The HID interfaces work. **So the board as flashed today cannot be
commanded and cannot be flashed without the reset button, and no key has yet been typed through the new firmware.**

**Decided (the user, 2026-12-05): the commands move to the USB-to-TTL adapter, the USB serial port goes**
(`receiver_nocdc`). The firmware already reads the same protocol on Serial1 (pins 0 / 1).

## The USB-to-TTL setup
```
 adapter TX  ->  Leonardo pin 0 (RX1)
 adapter RX  <-  Leonardo pin 1 (TX1)
 adapter GND --  Leonardo GND
 adapter VCC     NOT connected (the Leonardo is powered by its own USB plug)
```
- The Leonardo's TX is 5 V: the adapter's RX must take 5 V (its chip and its 3.3 V / 5 V jumper are checked first -
  PLAN-second-pc, wiring; open question 3 there asks which adapter it is).
- 115,200 baud at start (`'S'` switches Serial1 to 500,000 or 1,000,000; `leonardo.py` does not use it).
- `--arduino COMn` then names the ADAPTER's COM port. The adapter is a USB serial device of its own maker (FTDI,
  CH340, CP2102): on one PC it is visible beside the game; with two PCs it sits on the bot's PC only.
- Flashing a board without the USB serial port is always: double-tap reset, then within ~8 s
  `firmware\build.ps1 -Board receiver_nocdc -Upload -Port COMn -Bootloader` with the BOOTLOADER's port
  (`arduino-cli board list`). **This path has not been run yet** (the one flash so far went through the old port).

## Timing: what changed against the stock firmware
- **The keyboard endpoint is polled every 8 ms** (the receiver's value; the user, 2026-12-05: "8ms"); the stock
  Arduino's was 1 ms. A key event reaches the PC on an 8 ms grid. PLAN-motor's key clock is 7.5 ms (the user's own
  keyboard): the two grids beat against each other. USB allows whole milliseconds only. `-DKBD_INTERVAL=` in the
  board entry.
- A second keyboard report within one poll waits in the firmware (`USB_Send` blocks until the host took the first),
  so a command's answer time can now be up to 8 ms after the command.
- Numbers of PLAN-second-pc P2 / P3 taken on the stock firmware (if any) do not describe this one: re-take them.

## Not checked yet
- Keys and the mouse through the new HID module on real hardware: the report layouts (keyboard 8 bytes without a
  report id; mouse report 2 with 16 buttons and 12-bit X / Y) were compiled, never seen typing.
- The dead-man and release-all on the new firmware (PLAN-second-pc stop rule 3: a key left held = stop).
- What the game does with it (the live serve test).
