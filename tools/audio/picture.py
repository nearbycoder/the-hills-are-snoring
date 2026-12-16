"""Pictures of sound: spectrograms, envelopes, contact sheets. Drawn with pillow, dark surface, one blue ramp for level."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import measure as M
from score import SR, hz, name

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SURFACE, INK, SOFT, GRID = (25, 25, 25), (239, 239, 239), (156, 156, 156), (56, 56, 56)
RAMP = ["#191919", "#122440", "#0e3d7e", "#1757ac", "#257de0", "#519ced", "#84b9f3", "#cce3fd", "#ffffff"]
SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]
_rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
_LUT = np.stack([np.interp(np.linspace(0, 1, 256), np.linspace(0, 1, len(RAMP)), [_rgb(c)[k] for c in RAMP]) for k in range(3)], 1).astype(np.uint8)


def font(size):
    return ImageFont.truetype(os.path.join(ROOT, "game", "Assets", "Fonts", "Nunito-ExtraBold.ttf"), size)


def levels(x, width, height, lo=30., hi=16000., loop=False):
    """Level in dB on a logarithmic frequency axis (height, width). Long windows for low notes, short ones for high ones."""
    y = M.two(x)
    n = y.shape[1]
    pad = 8192
    y = np.concatenate([y[:, -pad:], y, y[:, :pad]], 1) if loop else np.pad(y, ((0, 0), (pad, pad)))
    f = np.geomspace(hi, lo, height)
    at = pad + (np.arange(width) + .5) * n / width
    out = np.zeros((height, width))
    total = np.zeros((height, 1))
    for size, centre in ((16384, 90), (8192, 260), (4096, 800), (2048, 2600), (1024, 8000)):
        w = np.maximum(0, 1 - np.abs(np.log(f / centre)) / np.log(3.1))
        if size == 16384:
            w = np.where(f < centre, 1, w)
        if size == 1024:
            w = np.where(f > centre, 1, w)
        if w.max() <= 0:
            continue
        win = np.hanning(size)
        m = np.zeros((size // 2 + 1, width))
        for ch in y:
            idx = (at[:, None] - size / 2 + np.arange(size)[None]).astype(int)
            m += np.abs(np.fft.rfft(ch[np.clip(idx, 0, len(ch) - 1)] * win, axis=1).T) ** 2
        m = np.sqrt(m / len(y)) / (win.sum() / 2)
        k = f * size / SR
        a = np.clip(k.astype(int), 0, size // 2 - 1)
        t = (k - a)[:, None]
        band = np.maximum(m[a] * (1 - t) + m[a + 1] * t, np.minimum(1, (f[:, None] / 4000)) * m[np.minimum(a + 1, size // 2)])
        out += w[:, None] * band
        total += w[:, None]
    return M.db(out / np.maximum(total, 1e-9))


def spectro(x, width, height, lo=30., hi=16000., top=None, span=66., loop=False):
    d = levels(x, width, height, lo, hi, loop)
    top = d.max() if top is None else top
    v = np.clip((d - top + span) / span, 0, 1) ** 1.1
    return Image.fromarray(_LUT[(v * 255).astype(int)])


def axis_y(f, height, lo, hi):
    return height * np.log(hi / f) / np.log(hi / lo)


def waveform(x, width, height, colour="#519ced", peak=None):
    y = M.two(x)
    im = Image.new("RGB", (width, height), SURFACE)
    d = ImageDraw.Draw(im)
    n = y.shape[1]
    edges = np.linspace(0, n, width + 1).astype(int)
    peak = peak or max(1e-6, np.abs(y).max())
    d.line([(0, height // 2), (width, height // 2)], fill=GRID)
    for i in range(width):
        s = y[:, edges[i]:max(edges[i] + 1, edges[i + 1])]
        a, b = s.min() / peak, s.max() / peak
        r = np.sqrt((s ** 2).mean()) / peak
        d.line([(i, height / 2 - b * height * .48), (i, height / 2 - a * height * .48)], fill=_rgb("#0f4a96"))
        d.line([(i, height / 2 - r * height * .48), (i, height / 2 + r * height * .48)], fill=_rgb(colour))
    return im


def big(x, path, title="", lo=40., hi=12000., width=1800, height=900, loop=False, marks=(), t0=0., t1=None, span=66.):
    """One sound, large, with note names at the side and the bars of 3.2 s. marks = [(time, text)]"""
    y = M.two(x)
    a, b = int(t0 * SR), int((t1 or y.shape[1] / SR) * SR)
    y = y[:, a:b]
    im = Image.new("RGB", (width + 70, height + 150), SURFACE)
    im.paste(spectro(y, width, height, lo, hi, loop=loop and a == 0 and t1 is None, span=span), (60, 34))
    im.paste(waveform(y, width, 90), (60, 34 + height + 8))
    d = ImageDraw.Draw(im)
    f12, f15 = font(13), font(18)
    d.text((60, 6), title, font=f15, fill=INK)
    for m in range(24, 120):
        if m % 12 in (2, 9) and lo < hz(m) < hi:
            yy = 34 + axis_y(hz(m), height, lo, hi)
            d.line([(54, yy), (60, yy)], fill=SOFT)
            d.text((14, yy - 9), name(m), font=f12, fill=SOFT)
    for fr in (100, 200, 500, 1000, 2000, 5000, 10000):
        if lo < fr < hi:
            yy = 34 + axis_y(fr, height, lo, hi)
            d.text((60 + width - 46, yy - 8), f"{fr}", font=f12, fill=SOFT)
    sec_ = y.shape[1] / SR
    step = 3.2 if sec_ > 60 else .8 if sec_ > 4 else .1 if sec_ < 1.2 else .4          # bars, beats, or less
    for i in range(int(sec_ / step) + 1):
        xx = 60 + i * step / sec_ * width
        strong = step >= .8 and (i + round(t0 / step)) % (8 if step > 1 else 4) == 0
        d.line([(xx, 34 + height), (xx, 34 + height + (14 if strong else 6))], fill=INK if strong else SOFT)
        if strong or step < .8:
            d.text((xx + 3, 34 + height + 98), f"{t0 + i * step:.1f}", font=f12, fill=SOFT)
    for t, s in marks:
        d.text((60 + (t - t0) / sec_ * width, 36), s, font=f12, fill=(255, 214, 120))
    im.save(path)
    return path


def sheet(items, path, columns=3, w=620, title=""):
    """Contact sheet. items = [(name, x, loop, [lines of text])]"""
    wave_h, spec_h, head = 52, 170, 62
    th = head + wave_h + spec_h + 22
    rows = -(-len(items) // columns)
    im = Image.new("RGB", (columns * (w + 20) + 20, rows * (th + 14) + 60), SURFACE)
    d = ImageDraw.Draw(im)
    d.text((20, 12), title, font=font(26), fill=INK)
    fa, fb, fc = font(20), font(13), font(11)
    for i, (nm, x, loop, lines) in enumerate(items):
        ox, oy = 20 + (i % columns) * (w + 20), 56 + (i // columns) * (th + 14)
        d.text((ox, oy), nm, font=fa, fill=INK)
        for j, ln in enumerate(lines[:2]):
            d.text((ox, oy + 26 + 16 * j), ln, font=fb, fill=SOFT)
        im.paste(waveform(x, w, wave_h), (ox, oy + head))
        sp = spectro(x, w, spec_h, loop=loop)
        im.paste(sp, (ox, oy + head + wave_h + 2))
        sec_ = M.two(x).shape[1] / SR
        for fr, s in ((100, "100"), (1000, "1k"), (10000, "10k")):
            yy = oy + head + wave_h + 2 + axis_y(fr, spec_h, 30, 16000)
            d.line([(ox, yy), (ox + 5, yy)], fill=SOFT)
            d.text((ox + 7, yy - 7), s, font=fc, fill=SOFT)
        bar = 3.2 if sec_ > 7 else .8 if sec_ > 1.7 else .2
        for k in range(int(sec_ / bar + 1e-6) + 1):
            xx = ox + k * bar / sec_ * (w - 1)
            d.line([(xx, oy + th - 20), (xx, oy + th - 15)], fill=SOFT)
    im.save(path)
    return path


def lines(series, path, title="", width=1500, height=420, seconds=25.6, unit="LUFS", lo=-50, hi=-12):
    """Several curves over time (loudness of layers), named at their right ends."""
    im = Image.new("RGB", (width + 190, height + 70), SURFACE)
    d = ImageDraw.Draw(im)
    d.text((50, 6), title, font=font(18), fill=INK)
    f = font(13)
    for v in range(int(np.ceil(lo / 6) * 6), int(hi) + 1, 6):
        y = 34 + (hi - v) / (hi - lo) * height
        d.line([(50, y), (50 + width, y)], fill=GRID)
        d.text((8, y - 9), str(v), font=f, fill=SOFT)
    for b in range(int(seconds / 3.2 + 1e-6) + 1):
        x = 50 + b * 3.2 / seconds * width
        d.line([(x, 34), (x, 34 + height)], fill=GRID)
    ends = []
    for i, (k, v) in enumerate(series.items()):
        v = np.asarray(v)
        p = [(50 + (j + .5) / len(v) * width, 34 + (hi - min(hi, max(lo, a))) / (hi - lo) * height) for j, a in enumerate(v)]
        d.line(p, fill=_rgb(SERIES[i % 8]), width=2)
        ends.append([p[-1][1], k, _rgb(SERIES[i % 8])])
    ends.sort()
    for a, b in zip(ends, ends[1:]):
        b[0] = max(b[0], a[0] + 16)
    for y, k, c in ends:
        d.rectangle([54 + width, y - 4, 62 + width, y + 4], fill=c)
        d.text((68 + width, y - 9), k, font=f, fill=INK)
    d.text((50, height + 40), unit, font=f, fill=SOFT)
    im.save(path)
    return path
