"""From linear render to finished sprite: tone curve, reduction, colour bleed, PNG. numpy only.

Runs inside Blender (build.py calls finish()) and on its own to re-develop saved renders without rendering again:
    python develop.py            all
    python develop.py button cup only these
"""
import json
import os
import struct
import sys
import zlib

import numpy as np


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def unsrgb(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def tone(c, exposure=1.18, sat=1.08, contrast=1.10, lift=(0.0105, 0.0075, 0.0200)):
    """Straight linear colour -> display-linear colour. Keeps hues clean up into the highlights."""
    c = np.maximum(c, 0) * exposure
    # shoulder on the brightest channel, a little bleaching on top (after Khronos' neutral curve)
    st, des = 0.62, 0.18
    pk = c.max(-1, keepdims=True)
    d = 1 - st
    npk = np.where(pk > st, 1 - d * d / (pk + d - st), pk)
    s = c * (npk / np.maximum(pk, 1e-6))
    g = 1 - 1 / (des * np.maximum(pk - npk, 0) + 1)
    c = s * (1 - g) + npk * g
    # gentle print contrast around middle grey, done on a perceptual scale
    e = srgb(c)
    m = 0.46
    e = np.where(e < m, m * (e / m) ** contrast, 1 - (1 - m) * ((1 - e) / (1 - m)) ** contrast)
    c = unsrgb(np.clip(e, 0, 1))
    y = (c @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    c = np.maximum(y + (c - y) * sat, 0)
    # shadows never go black, they go plum
    l = np.array(lift)
    return np.clip(l + c * (1 - l), 0, 1)


def _kernel(r):
    """Reduction filter for factor r: windowed sinc (Lanczos 2.5), normalised."""
    a = 2.5
    n = int(np.ceil(a * r))
    x = (np.arange(-n, n) + 0.5) / r
    k = np.where(np.abs(x) < a, np.sinc(x) * np.sinc(x / a), 0)
    return k / k.sum()


def reduce(img, r=2, wrap=(False, False)):
    """Separable reduction by an integer factor; wrap = (vertical, horizontal) for tiling pictures."""
    if r == 1:
        return img
    k = _kernel(r)
    n = len(k) // 2
    for ax in (0, 1):
        pad = [(0, 0)] * 3
        pad[ax] = (n, n)
        p = np.pad(img, pad, mode="wrap" if wrap[ax] else "constant")
        m = img.shape[ax] // r
        idx = np.arange(m) * r + r // 2
        out = 0
        for i, w in enumerate(k):
            out = out + w * np.take(p, idx + i, axis=ax)
        img = out
    return img


def bleed(rgb, a, wrap=(False, False), reach=16):
    """Colour for the transparent part, so that filtering and mip maps never show a fringe: the picture grows outwards
    pixel by pixel, what lies further away gets the average of its surroundings."""
    h, w = a.shape

    def box(x):
        p = np.pad(x, ((1, 1), (0, 0), (0, 0)), mode="wrap" if wrap[0] else "constant")
        p = np.pad(p, ((0, 0), (1, 1), (0, 0)), mode="wrap" if wrap[1] else "constant")
        p = p[:-2] + p[1:-1] + p[2:]
        return p[:, :-2] + p[:, 1:-1] + p[:, 2:]
    A = (a > 0.30).astype(float)[..., None]
    C = rgb * A
    for _ in range(reach):
        q = box(A)
        new = (A[..., 0] == 0) & (q[..., 0] > 0)
        C[new] = box(C)[new] / q[new]
        A[new] = 1
    n = 1
    while n < max(h, w):
        n *= 2
    c, q = np.zeros((n, n, 3)), np.zeros((n, n, 1))
    c[:h, :w], q[:h, :w] = C, A
    lv = [(c, q)]
    while lv[-1][0].shape[0] > 1:
        c, q = lv[-1]
        m = c.shape[0] // 2
        lv.append((c.reshape(m, 2, m, 2, 3).sum((1, 3)), q.reshape(m, 2, m, 2, 1).sum((1, 3))))
    up = lv[-1][0] / np.maximum(lv[-1][1], 1e-9)
    for c, q in lv[-2::-1]:
        up = np.repeat(np.repeat(up, 2, 0), 2, 1)
        up = np.where(q > 0, c / np.maximum(q, 1e-9), up)
    up = up[:h, :w]
    # the colour of almost transparent pixels is mostly rounding error: trust it only from a tenth upwards
    t = np.clip((a - 0.10) / 0.20, 0, 1)[..., None]
    return rgb * t + up * (1 - t)


def png(path, arr):
    """8-bit RGBA writer."""
    h, w = arr.shape[:2]
    raw = arr.astype(np.uint8).reshape(h, w * 4)
    prev = np.zeros((1, w * 4), np.uint8)
    up = raw - np.concatenate([prev, raw[:-1]])
    rows = np.concatenate([np.full((h, 1), 2, np.uint8), up], 1).tobytes()

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"sRGB", b"\0") + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def finish(raw, path, w, h, tiles=(False, False), glass=False, **kw):
    """raw: linear premultiplied float picture, any integer multiple of w x h. tiles = (vertically, horizontally)."""
    raw = raw.astype(np.float64)
    a = np.clip(raw[..., 3], 0, 1)
    if glass:       # reflections on clear glass are added light: they need some opacity of their own
        a = np.maximum(a, np.clip(raw[..., :3].max(-1) * 1.1, 0, 1))
    c = raw[..., :3] / np.maximum(a, 1e-4)[..., None]
    c = tone(c, **kw)
    r = raw.shape[0] // h
    x = reduce(np.concatenate([c * a[..., None], a[..., None]], -1), r, tiles)
    a = np.clip(x[..., 3], 0, 1)
    # nothing touches the border, unless it tiles
    m = np.ones_like(a)
    for ax in (0, 1):
        if not tiles[ax]:
            n = a.shape[ax]
            f = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 2.0, 0, 1)
            m = m * (f[:, None] if ax == 0 else f[None])
    rgb = np.clip(x[..., :3] / np.maximum(a, 1e-4)[..., None], 0, 1)
    a = a * m
    a = np.where(a < 1.5 / 255, 0, a)
    rgb = bleed(rgb, a, tiles)
    out = np.concatenate([srgb(rgb), a[..., None]], -1)
    out = np.clip(np.round(out * 255), 0, 255).astype(np.uint8)
    if path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        png(path, out)
    return out


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.abspath(os.path.join(here, "..", "..", ".."))
    raw_dir = os.path.join(repo, ".work", "art", "props", "raw")
    out_dir = os.path.join(repo, ".work", "art", "full", "props")
    meta = json.load(open(os.path.join(raw_dir, "meta.json")))
    names = sys.argv[1:] or list(meta)
    for n in names:
        m = meta[n]
        finish(np.load(os.path.join(raw_dir, n + ".npy")), os.path.join(out_dir, n + ".png"), m["w"], m["h"],
               tuple(m["tiles"]), **m.get("tone", {}))
        print("developed", n)
