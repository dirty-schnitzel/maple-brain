"""The card's MJPEG frames as bytes, and the game window's brightness plane out of them (PLAN-card-perception.md,
prototype of step 1 - not the bot's code).

The card's frame: 1920x1080 baseline JPEG, 4:2:2 (one MCU = 16x8 px: two brightness blocks + one of each colour), a
restart marker after EVERY MCU (DRI 1). So every MCU's bytes can be found without decoding (the markers FF D0..D7) and
decoded alone: the window's MCUs are copied into a smaller JPEG (same tables, a new size, the markers renumbered) and
only that is decoded - in bands on several threads, brightness only (cv2.IMREAD_GRAYSCALE = libjpeg's Y plane, no
colour conversion).

    packets(video, start_s, n)     the video's frames as JPEG bytes (ffmpeg -c copy: no decoding)
    Layout(jpeg)                   the header's facts + where the scan starts
    Cropper(layout, x, y, w, h)    .grey(jpeg) -> (h, w) uint8 of the picture's rect; .bgr(jpeg, rect) small colour crops
"""
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np


def packets(video: str, start_s: float = 0.0, n: int | None = None):
    """Yield the video's frames from `start_s` on as JPEG bytes, undecoded (n: at most this many)."""
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start_s:.3f}", "-i", str(video)]
    if n is not None:
        cmd += ["-frames:v", str(n)]
    cmd += ["-c", "copy", "-f", "mjpeg", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=1 << 24)
    buf = b""
    try:
        while True:
            chunk = p.stdout.read(1 << 22)
            if not chunk:
                break
            buf += chunk
            while True:
                e = buf.find(b"\xff\xd9\xff\xd8")           # EOI + the next SOI (neither can be inside a scan)
                if e < 0:
                    break
                yield buf[:e + 2]
                buf = buf[e + 2:]
        if buf.startswith(b"\xff\xd8") and buf.rstrip(b"\x00").endswith(b"\xff\xd9"):
            yield buf
    finally:
        p.stdout.close()
        p.kill()


class Layout:
    """A card frame's header: size, sampling, restart interval, where the scan's bytes start."""

    def __init__(self, jpeg: bytes):
        b = jpeg
        assert b[:2] == b"\xff\xd8"
        i, self.sof_at, self.dri = 2, None, 0
        while True:
            assert b[i] == 0xFF, f"no marker at {i}"
            m = b[i + 1]
            ln = struct.unpack(">H", b[i + 2:i + 4])[0]
            if m == 0xC0:
                self.sof_at = i
                p, self.h, self.w, nc = struct.unpack(">BHHB", b[i + 4:i + 10])
                self.comps = [(b[i + 10 + 3 * k], b[i + 11 + 3 * k] >> 4, b[i + 11 + 3 * k] & 15) for k in range(nc)]
            elif m == 0xDD:
                self.dri = struct.unpack(">H", b[i + 4:i + 6])[0]
            elif m == 0xDA:
                self.scan_at = i + 2 + ln
                break
            i += 2 + ln
        hmax, vmax = max(c[1] for c in self.comps), max(c[2] for c in self.comps)
        self.mw, self.mh = 8 * hmax, 8 * vmax                       # one MCU in px
        self.cols, self.rows = -(-self.w // self.mw), -(-self.h // self.mh)
        self.header = bytes(b[:self.scan_at])

    def head(self, w: int, h: int) -> bytearray:
        """The header for a picture of (w, h) px with the same tables."""
        hd = bytearray(self.header)
        hd[self.sof_at + 5:self.sof_at + 9] = struct.pack(">HH", h, w)
        return hd


def markers(a: np.ndarray, scan_at: int) -> np.ndarray:
    """Positions of the restart markers (FF D0..D7) in the scan of frame bytes `a` (uint8 array)."""
    ff = np.flatnonzero(a[scan_at:-1] == 0xFF) + scan_at
    return ff[(a[ff + 1] & 0xF8) == 0xD0]


class Cropper:
    """The rect (x, y, w, h) of the card's picture, decoded alone. The rect is widened to whole MCUs for the decode
    and cut back after it. `bands`: the rect's MCU rows split into this many JPEGs, decoded on as many threads."""

    def __init__(self, lay: Layout, x: int, y: int, w: int, h: int, bands: int = 4, pool: ThreadPoolExecutor | None = None):
        assert lay.dri == 1, "the crop needs a restart marker after every MCU"
        self.lay, self.rect = lay, (x, y, w, h)
        self.c0, self.c1 = x // lay.mw, -(-(x + w) // lay.mw)
        self.r0, self.r1 = y // lay.mh, -(-(y + h) // lay.mh)
        self.nc, self.nr = self.c1 - self.c0, self.r1 - self.r0
        self.ox, self.oy = x - self.c0 * lay.mw, y - self.r0 * lay.mh
        self.bands = max(1, min(bands, self.nr))
        self.pool = pool or (ThreadPoolExecutor(self.bands, thread_name_prefix="jpeg") if self.bands > 1 else None)
        edges = np.linspace(0, self.nr, self.bands + 1).round().astype(int)
        self.band_rows = [(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:])]
        self.heads = [lay.head(self.nc * lay.mw, (b - a) * lay.mh) for a, b in self.band_rows]
        self.total = lay.cols * lay.rows

    def _bounds(self, a: np.ndarray):
        """Start of every MCU's bytes and the end of the scan: (starts (total,), end)."""
        mk = markers(a, self.lay.scan_at)
        if len(mk) != self.total - 1:
            raise ValueError(f"{len(mk)} restart markers, expected {self.total - 1}")
        starts = np.empty(self.total + 1, np.int64)
        starts[0] = self.lay.scan_at
        starts[1:-1] = mk + 2
        starts[-1] = len(a)                                          # (the last MCU runs to the EOI)
        return starts

    def _band_jpeg(self, a: np.ndarray, starts: np.ndarray, k: int, c0: int | None = None, nc: int | None = None,
                   rows=None, head=None) -> np.ndarray:
        """Band k's JPEG: its header + per MCU row the bytes of MCUs c0..c0+nc, the markers renumbered."""
        lay = self.lay
        c0 = self.c0 if c0 is None else c0
        nc = self.nc if nc is None else nc
        ra, rb = rows if rows is not None else self.band_rows[k]
        head = self.heads[k] if head is None else head
        first = (self.r0 + np.arange(ra, rb)) * lay.cols + c0 if rows is None else np.arange(ra, rb) * lay.cols + c0
        s, e = starts[first], starts[first + nc]                     # each row's run: [s, e) ends with its marker
        ln = e - s
        out = np.empty(len(head) + int(ln.sum()), np.uint8)
        out[:len(head)] = np.frombuffer(bytes(head), np.uint8)
        pos = len(head)
        mpos = []
        for j in range(len(first)):
            out[pos:pos + ln[j]] = a[s[j]:e[j]]
            mpos.append(starts[first[j] + 1:first[j] + nc + 1] - s[j] + pos - 1)   # the 2nd byte of each MCU's marker
            pos += int(ln[j])
        mp = np.concatenate(mpos)
        if first[-1] + nc == self.total:                             # the picture's last MCU: its "marker" is the EOI
            mp = mp[:-1]
        else:
            out[mp[-1] - 1], out[mp[-1]] = 0xFF, 0xD9                # the band's last marker becomes the EOI
            mp = mp[:-1]
        out[mp] = 0xD0 | (np.arange(len(mp)) & 7)
        return out

    def grey(self, jpeg) -> np.ndarray:
        """The rect's brightness plane: (h, w) uint8."""
        a = np.frombuffer(jpeg, np.uint8)
        starts = self._bounds(a)
        x, y, w, h = self.rect

        def one(k):
            return cv2.imdecode(self._band_jpeg(a, starts, k), cv2.IMREAD_GRAYSCALE)
        parts = list(self.pool.map(one, range(self.bands))) if self.pool is not None else [one(0)]
        full = parts[0] if len(parts) == 1 else np.vstack(parts)
        return full[self.oy:self.oy + h, self.ox:self.ox + w]

    def bgr(self, jpeg, rect, starts=None) -> np.ndarray:
        """A small colour crop (x, y, w, h) of the card's picture, decoded alone (the HUD, the minimap)."""
        lay = self.lay
        a = np.frombuffer(jpeg, np.uint8)
        starts = self._bounds(a) if starts is None else starts
        x, y, w, h = rect
        c0, c1, r0, r1 = x // lay.mw, -(-(x + w) // lay.mw), y // lay.mh, -(-(y + h) // lay.mh)
        j = self._band_jpeg(a, starts, 0, c0, c1 - c0, rows=(r0, r1), head=lay.head((c1 - c0) * lay.mw, (r1 - r0) * lay.mh))
        im = cv2.imdecode(j, cv2.IMREAD_COLOR)
        return im[y - r0 * lay.mh:y - r0 * lay.mh + h, x - c0 * lay.mw:x - c0 * lay.mw + w]
