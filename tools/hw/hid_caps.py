"""What Windows parsed out of a HID device's report descriptor: each top-level collection's reports and fields.

    .venv\\Scripts\\python tools\\hw\\hid_caps.py 046d:c52b [--out FILE]

Windows does not hand out the raw report descriptor (and the hub refuses to fetch it: usb_dump.py), but every
program that asks about a HID device sees these parsed capabilities (hid.dll, HidP_GetCaps and the button /
value capabilities). The Leonardo's descriptors are rebuilt from the real device's list and compared with it.
"""
from __future__ import annotations

import argparse
import ctypes
import struct
import sys
from ctypes import wintypes as w

HID_GUID = "{4d1e55b2-f16f-11cf-88cb-001111000030}"
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
cfg = ctypes.WinDLL("cfgmgr32")
hid = ctypes.WinDLL("hid")
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
k32.CloseHandle.argtypes = [w.HANDLE]
hid.HidD_GetPreparsedData.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
for f in (hid.HidP_GetButtonCaps, hid.HidP_GetValueCaps):
    f.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_ushort), ctypes.c_void_p]


class GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]


def paths(match: str) -> list:
    g = GUID()
    ctypes.windll.ole32.CLSIDFromString(HID_GUID, ctypes.byref(g))
    n = ctypes.c_ulong()
    cfg.CM_Get_Device_Interface_List_SizeW(ctypes.byref(n), ctypes.byref(g), None, 0)
    buf = ctypes.create_unicode_buffer(n.value)
    cfg.CM_Get_Device_Interface_ListW(ctypes.byref(g), None, buf, n.value, 0)
    return sorted(s for s in buf[:n.value].split("\0") if s and match in s.lower())


def fields(pp, kind: int, n: int, buttons: bool) -> list:
    """[(report id, line)] of one report type's button or value capabilities."""
    if not n:
        return []
    buf = (ctypes.c_ubyte * (72 * n))()
    cnt = ctypes.c_ushort(n)
    (hid.HidP_GetButtonCaps if buttons else hid.HidP_GetValueCaps)(kind, buf, ctypes.byref(cnt), pp)
    out = []
    for i in range(cnt.value):
        b = bytes(buf[72 * i:72 * i + 72])
        page, rid, _alias, bits, coll, lusage, lpage, is_range, _s, _d, is_abs = struct.unpack_from("<HBBHHHHBBBB", b, 0)
        umin, umax = struct.unpack_from("<HH", b, 56)
        dmin, dmax = struct.unpack_from("<HH", b, 68)
        if not is_range:
            umax, dmax = umin, dmin
        s = (f"page {page:04X} usage {umin:04X}" + (f"..{umax:04X}" if umax != umin else "")
             + f"  flags {bits:03X} ({'abs' if is_abs else 'rel'})  link {coll} ({lpage:04X}:{lusage:04X})"
             + f"  data index {dmin}" + (f"..{dmax}" if dmax != dmin else ""))
        if buttons:
            s = "buttons  " + s + f"  count {struct.unpack_from('<H', b, 16)[0]}"
        else:
            null, _r, size, count = struct.unpack_from("<BBHH", b, 16)
            lmin, lmax, pmin, pmax = struct.unpack_from("<iiii", b, 40)
            s = ("value    " + s + f"  {count} x {size} bits  logical {lmin}..{lmax}  physical {pmin}..{pmax}"
                 + ("  null" if null else ""))
        out.append((rid, dmin, s))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("device", help="vid:pid in hex (046d:c52b)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    vid, pid = a.device.lower().split(":")
    lines = []

    def say(s: str) -> None:
        print(s)
        lines.append(s)

    found = 0
    for path in paths(f"vid_{vid}&pid_{pid}"):
        h = k32.CreateFileW(path, 0, 3, None, 3, 0, None)
        if h in (None, w.HANDLE(-1).value):
            say(f"== {path}\n   cannot be opened (error {ctypes.get_last_error()})")
            continue
        pp = ctypes.c_void_p()
        if hid.HidD_GetPreparsedData(h, ctypes.byref(pp)):
            found += 1
            caps = (ctypes.c_ushort * 32)()
            hid.HidP_GetCaps(pp, caps)
            usage, page, n_in, n_out, n_feat = caps[0], caps[1], caps[2], caps[3], caps[4]
            say(f"== {path.split('#')[1]}   top collection {page:04X}:{usage:04X}   link collections {caps[22]}")
            say(f"   report bytes (with the id byte): input {n_in}, output {n_out}, feature {n_feat}")
            for kind, name, nb, nv in ((0, "input", caps[23], caps[24]), (1, "output", caps[26], caps[27]),
                                       (2, "feature", caps[29], caps[30])):
                got = fields(pp, kind, nb, True) + fields(pp, kind, nv, False)
                for rid, _i, s in sorted(got, key=lambda r: (r[0], r[1])):
                    say(f"   {name:7} id {rid:02X}  {s}")
            hid.HidD_FreePreparsedData(pp)
        k32.CloseHandle(h)
    if not found:
        say(f"no HID collection of {a.device} could be read")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
