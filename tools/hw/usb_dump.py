"""What a USB device tells Windows about itself: its device, configuration and string descriptors, raw and read.

    .venv\\Scripts\\python tools\\hw\\usb_dump.py 2341 046d [--out FILE]      # every plugged device of these vendors

The Leonardo's identity before and after a firmware change (run it, flash, run it again, compare the two files).
It asks the hub the device hangs on (IOCTL_USB_GET_DESCRIPTOR_FROM_NODE_CONNECTION), so nothing is installed and
no driver is replaced. The HID report descriptor is asked for too, but Windows sends that request addressed to the
device, not to the interface: a device that checks the address (the Arduino core's HID.cpp does) refuses it, and
the dump says so - its length is still in the configuration's HID descriptor.
"""
from __future__ import annotations

import argparse
import ctypes
import struct
import sys
from ctypes import wintypes as w

HUB_GUID = "{f18a0e88-c30c-11d0-8815-00a0c906bed8}"
IOCTL_NODE_INFO, IOCTL_CONN_INFO_EX, IOCTL_DESCRIPTOR = 0x220408, 0x220448, 0x220410
SPEED = {0: "low (1.5 Mbit/s)", 1: "full (12 Mbit/s)", 2: "high (480 Mbit/s)", 3: "super"}
CLASS = {0: "per interface", 2: "CDC control", 3: "HID", 9: "hub", 0x0A: "CDC data", 0xEF: "miscellaneous (IAD)",
         0xFF: "vendor"}

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
cfg = ctypes.WinDLL("cfgmgr32")
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
k32.DeviceIoControl.argtypes = [w.HANDLE, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, w.DWORD,
                                ctypes.POINTER(w.DWORD), ctypes.c_void_p]
k32.CloseHandle.argtypes = [w.HANDLE]


class GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]


def hubs() -> list:
    g = GUID()
    ctypes.windll.ole32.CLSIDFromString(HUB_GUID, ctypes.byref(g))
    n = ctypes.c_ulong()
    cfg.CM_Get_Device_Interface_List_SizeW(ctypes.byref(n), ctypes.byref(g), None, 0)
    buf = ctypes.create_unicode_buffer(n.value)
    cfg.CM_Get_Device_Interface_ListW(ctypes.byref(g), None, buf, n.value, 0)
    return [s for s in buf[:n.value].split("\0") if s]


def ioctl(h, code: int, data: bytearray) -> int:
    buf = (ctypes.c_ubyte * len(data)).from_buffer(data)
    got = w.DWORD()
    if not k32.DeviceIoControl(h, code, buf, len(data), buf, len(data), ctypes.byref(got), None):
        return -1
    return got.value


def descriptor(h, port: int, kind: int, index: int = 0, lang: int = 0, length: int = 255) -> bytes | None:
    req = bytearray(12 + length)
    struct.pack_into("<IBBHHH", req, 0, port, 0x80, 6, (kind << 8) | index, lang, length)
    got = ioctl(h, IOCTL_DESCRIPTOR, req)
    if got < 12 + 2:
        return None
    return bytes(req[12:got])


def text(h, port: int, index: int) -> str:
    if not index:
        return "(none: index 0)"
    d = descriptor(h, port, 3, index, 0x0409)
    if not d:
        return f"(index {index}: not answered)"
    return '"' + d[2:d[0]].decode("utf-16-le", "replace") + '"'


def hexs(b: bytes) -> str:
    return " ".join(f"{v:02X}" for v in b)


def dump(h, port: int, dev: bytes, speed: int, say) -> None:
    (_, _, bcd_usb, cls, sub, proto, mps, vid, pid, bcd_dev, i_man, i_prod, i_ser, n_cfg) = struct.unpack("<BBHBBBBHHHBBBB", dev)
    say(f"=== {vid:04X}:{pid:04X}  port {port}, {SPEED.get(speed, speed)}")
    say(f"device descriptor   {hexs(dev)}")
    say(f"  bcdUSB {bcd_usb:04X}   class {cls:02X}/{sub:02X}/{proto:02X} ({CLASS.get(cls, '?')})   bMaxPacketSize0 {mps}")
    say(f"  idVendor {vid:04X}   idProduct {pid:04X}   bcdDevice {bcd_dev:04X}   configurations {n_cfg}")
    say(f"  iManufacturer {i_man} {text(h, port, i_man)}")
    say(f"  iProduct      {i_prod} {text(h, port, i_prod)}")
    say(f"  iSerialNumber {i_ser} {text(h, port, i_ser)}")
    head = descriptor(h, port, 2, length=9)
    if not head:
        say("  configuration descriptor: not answered")
        return
    total = struct.unpack_from("<H", head, 2)[0]
    conf = descriptor(h, port, 2, length=total) or head
    say(f"configuration, {len(conf)} bytes")
    i, hid = 0, []
    iface = -1
    while i + 2 <= len(conf) and conf[i]:
        d = conf[i:i + conf[i]]
        t = d[1]
        if t == 2:
            say(f"  config     {hexs(d)}\n      interfaces {d[4]}, attributes {d[7]:02X} (bus powered"
                + (", remote wakeup" if d[7] & 0x20 else "") + (", self powered" if d[7] & 0x40 else "")
                + f"), max power {d[8] * 2} mA, iConfiguration {d[6]}")
        elif t == 4:
            iface = d[2]
            say(f"  interface  {hexs(d)}\n      number {d[2]}, endpoints {d[4]}, class {d[5]:02X}/{d[6]:02X}/{d[7]:02X} "
                f"({CLASS.get(d[5], '?')}" + (", boot" if d[5] == 3 and d[6] == 1 else "")
                + ({1: " keyboard", 2: " mouse"}.get(d[7], "") if d[5] == 3 else "") + f"), iInterface {d[8]}")
        elif t == 5:
            kind = {0: "control", 1: "isochronous", 2: "bulk", 3: "interrupt"}[d[3] & 3]
            say(f"  endpoint   {hexs(d)}\n      {d[2] & 15} {'IN' if d[2] & 0x80 else 'OUT'} {kind}, "
                f"packet {struct.unpack_from('<H', d, 4)[0]}, bInterval {d[6]}")
        elif t == 0x21:
            n = struct.unpack_from("<H", d, 7)[0]
            hid.append((iface, n))
            say(f"  HID        {hexs(d)}\n      bcdHID {d[3]:02X}{d[2]:02X}, country {d[4]}, report descriptor {n} bytes")
        elif t == 0x0B:
            say(f"  IAD        {hexs(d)}\n      interfaces {d[2]}..{d[2] + d[3] - 1}, class {d[4]:02X}/{d[5]:02X}/{d[6]:02X}")
        else:
            say(f"  type {t:02X}    {hexs(d)}")
        i += conf[i]
    for iface, n in hid:
        req = bytearray(12 + n)
        struct.pack_into("<IBBHHH", req, 0, port, 0x81, 6, 0x2200, iface, n)
        got = ioctl(h, IOCTL_DESCRIPTOR, req)
        if got >= 12 + 2:
            say(f"HID report descriptor, interface {iface}, {got - 12} bytes\n  {hexs(bytes(req[12:got]))}")
        else:
            say(f"HID report descriptor, interface {iface}: {n} bytes, refused through the hub (see the docstring)")
    say("")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("vid", nargs="+", help="vendor ids in hex (2341 = Arduino, 046d = Logitech)")
    ap.add_argument("--out", default=None, help="also write the dump to this file")
    a = ap.parse_args()
    want = {int(v, 16) for v in a.vid}
    lines = []

    def say(s: str) -> None:
        print(s)
        lines.append(s)

    found = 0
    for path in hubs():
        h = k32.CreateFileW(path, 0x40000000, 0x3, None, 3, 0, None)
        if h in (None, w.HANDLE(-1).value):
            continue
        try:
            info = bytearray(76)
            if ioctl(h, IOCTL_NODE_INFO, info) < 0:
                continue
            for port in range(1, info[6] + 1):
                c = bytearray(35 + 30 * 11)
                struct.pack_into("<I", c, 0, port)
                if ioctl(h, IOCTL_CONN_INFO_EX, c) < 0 or not struct.unpack_from("<I", c, 31)[0]:
                    continue
                dev = bytes(c[4:22])
                if struct.unpack_from("<H", dev, 8)[0] in want:
                    found += 1
                    dump(h, port, dev, c[23], say)
        finally:
            k32.CloseHandle(h)
    if not found:
        say("no plugged device of vendor " + ", ".join(a.vid))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
