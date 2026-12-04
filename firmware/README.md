# firmware

`leonardo_hid/` is the Arduino Leonardo's sketch: a USB keyboard + mouse for the PC its USB plug is in, driven by
6-byte commands (the protocol: the sketch's header; the PC side: `maplebrain/leonardo.py`, `--arduino PORT`).

## The USB identity
The board does not enumerate as an Arduino. `hardware/maplebrain/avr/boards.txt` holds two board entries that
reference Arduino's own core (nothing of the installed core is copied or edited):

| Board | What the PC sees |
|---|---|
| `receiver` | 046D:C52B "Logitech" / "USB Receiver", bcdDevice 2411, no serial string, 98 mA; a USB serial port (interfaces 0-1) + three HID interfaces laid out as a Unifying receiver's (2-4) |
| `receiver_nocdc` | the same without the serial port: device class 00, interfaces 0-2, endpoints 1-3. Commands only on pins 0 / 1 (the USB-to-TTL adapter); every upload needs the reset button |

The values were read from the user's own receiver: `tools/hw/usb_dump.py` (device / configuration / strings) and
`tools/hw/hid_caps.py` (what Windows parsed from the report descriptors; the raw bytes cannot be read on Windows,
so `logi_hid.cpp`'s three descriptors are rebuilt from that list - they have the receiver's lengths, 59 / 148 / 98).
The dumps: `F:\dev\maple-corpus\work\second-pc\usb-identity\`.

What a sketch cannot change and so still differs from the receiver: `bMaxPacketSize0` 64 (32), the
configuration's string index 0 (4), no answers on the vendor (HID++) interface; with `receiver`, everything the
serial port adds (device class EF/02/01, an IAD, two CDC interfaces, endpoints 1-3 before the HID ones).

The keyboard endpoint is polled every 8 ms, as the receiver's (the stock Arduino: 1 ms): a key event reaches the
PC on that grid. `-DKBD_INTERVAL=` in the board entry.

## Build, flash, check
```powershell
firmware\build.ps1                          # compile only -> firmware\build\receiver\ (not in git)
firmware\build.ps1 -Upload -Port COM7       # compile + flash through the board's own serial port
.venv\Scripts\python tools\hw\usb_dump.py 2341 046d      # what the board (and the real receiver) report
.venv\Scripts\python tools\hw\hid_caps.py 046d:c52b      # the HID collections Windows parsed, both devices
```
After a flash that changes the ids, Windows gives the serial port a new COM number: `arduino-cli board list`, or
Device Manager, then `--arduino COMn`.

## Recovery: the board does not enumerate after a flash
The bootloader (Caterina) is not touched by an upload and always works:
1. Press the reset button twice quickly. The LED on pin 13 fades in and out, and for about 8 seconds the board is
   "Arduino Leonardo bootloader" (2341:0036) with its own COM port (`arduino-cli board list` shows it).
2. Within those 8 seconds: `firmware\build.ps1 -Upload -Port COMn -Bootloader` (the bootloader's port), or to go
   back to the stock identity `arduino-cli upload --fqbn arduino:avr:leonardo -p COMn <a stock sketch>` with
   `--upload-property upload.use_1200bps_touch=false --upload-property upload.wait_for_upload_port=false`.

A `receiver_nocdc` board is always flashed this way.
