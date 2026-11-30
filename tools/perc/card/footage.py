"""Random access to a card recording's frames as JPEG bytes (prototype tooling of PLAN-card-perception.md).

The recording is MJPEG in Matroska, every frame stored whole and in order; all frames carry the same header (one set
of tables), so a frame's start in the file is found by searching for that header. The index (start, length per frame)
is made once and kept beside the outputs:

    footage.py card.mkv INDEX.npy          build the index, print the count
    Footage(card.mkv, INDEX.npy)[i]        frame i's JPEG bytes
"""
import mmap
import sys
from pathlib import Path

import numpy as np


def build(video: str, out: str) -> np.ndarray:
    with open(video, "rb") as fh:
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        first = mm.find(b"\xff\xd8\xff")
        sos = mm.find(b"\xff\xda", first)
        head = mm[first:sos + 14]                    # the header through the scan's own header: the same in every frame
        starts, pos = [], first
        while pos >= 0:
            starts.append(pos)
            pos = mm.find(head, pos + len(head))
        rows = []
        for i, s in enumerate(starts):
            nxt = starts[i + 1] if i + 1 < len(starts) else len(mm)
            e = mm.rfind(b"\xff\xd9", s, nxt)
            rows.append((s, e + 2 - s))
        mm.close()
    idx = np.array(rows, np.int64)
    np.save(out, idx)
    return idx


class Footage:
    def __init__(self, video: str, index: str):
        self.fh = open(video, "rb")
        self.idx = np.load(index)

    def __len__(self):
        return len(self.idx)

    def __getitem__(self, i: int) -> bytes:
        s, n = self.idx[i]
        self.fh.seek(int(s))
        return self.fh.read(int(n))


if __name__ == "__main__":
    Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
    ix = build(sys.argv[1], sys.argv[2])
    print("frames", len(ix), "bytes a frame: mean", int(ix[:, 1].mean()), "min", int(ix[:, 1].min()), "max", int(ix[:, 1].max()))
