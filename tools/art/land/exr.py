"""Reads the uncompressed multi-part scan line EXR files that Blender writes. Returns {channel name: float32 array}."""
import struct
import numpy as np


def read(path):
    b = open(path, "rb").read()
    magic, version = struct.unpack("<II", b[:8])
    assert magic == 20000630, "not an EXR"
    multi = bool(version & 0x1000)
    p, parts = 8, []

    def cstr(p):
        e = b.index(b"\0", p)
        return b[p:e].decode(), e + 1

    while True:
        head = {}
        while b[p] != 0:
            name, p = cstr(p)
            _, p = cstr(p)
            size = struct.unpack("<i", b[p:p + 4])[0]
            head[name] = b[p + 4:p + 4 + size]
            p += 4 + size
        p += 1
        parts.append(head)
        if not multi:
            break
        if b[p] == 0:
            p += 1
            break
    out = {}
    for head in parts:
        assert head["compression"][0] == 0, "compressed"
        x0, y0, x1, y1 = struct.unpack("<4i", head["dataWindow"])
        w, h = x1 - x0 + 1, y1 - y0 + 1
        chans, q, raw = [], 0, head["channels"]
        while raw[q] != 0:
            e = raw.index(b"\0", q)
            chans.append((raw[q:e].decode(), struct.unpack("<i", raw[e + 1:e + 5])[0]))
            q = e + 17
        dt = np.dtype(([("part", "<i4")] if multi else []) + [("y", "<i4"), ("n", "<i4")]
                      + [(f"c{i}", {0: "<u4", 1: "<f2", 2: "<f4"}[t], (w,)) for i, (_, t) in enumerate(chans)])
        offs = np.frombuffer(b, "<u8", count=h, offset=p)
        p += 8 * h
        if h == 1 or (np.diff(offs) == dt.itemsize).all():
            a = np.frombuffer(b, dt, count=h, offset=int(offs[0]))
        else:
            a = np.concatenate([np.frombuffer(b, dt, count=1, offset=int(o)) for o in offs])
        for i, (c, _) in enumerate(chans):
            out[c] = a[f"c{i}"].astype(np.float32)
    return out


def combined(d, what="Combined"):
    """(h, w, 4) premultiplied linear rgba."""
    key = [k for k in d if k.endswith(what + ".R")][0][:-1]
    return np.stack([d[key + c] for c in "RGBA"], -1)


def channel(d, name):
    return d[[k for k in d if k.endswith(name)][0]]
