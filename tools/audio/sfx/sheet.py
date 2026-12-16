"""Pictures of sounds, drawn with pillow: waveform on top, spectrogram on a logarithmic axis below, the measured numbers beside the name."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import measure as M
from .dsp import SR

SURFACE, INK, DIM, GRID, ACCENT, WAVE = "#191919", "#efefef", "#9c9c9c", "#3a3a3a", "#e76624", "#338ced"
_RAMP = ["#191919", "#12284a", "#0f4a96", "#1b64be", "#338ced", "#6aabf1", "#b6d5f8", "#ffffff"]             # one hue, dark = nothing
_STOPS = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in _RAMP], float)
_LUT = np.stack([np.interp(np.linspace(0, 1, 256), np.linspace(0, 1, len(_STOPS)), _STOPS[:, i]) for i in range(3)], 1).astype(np.uint8)
_FONT = "/System/Library/Fonts/Helvetica.ttc"


def font(size):
    try:
        return ImageFont.truetype(_FONT, size)
    except OSError:
        return ImageFont.load_default(size)


def heat(db, top=None, span=60):
    """(rows, cols) in dB, low frequencies first -> RGB picture with low frequencies at the bottom."""
    top = db.max() if top is None else top
    return Image.fromarray(_LUT[(np.clip((db - top) / span + 1, 0, 1) * 255).astype(int)][::-1])


def wave(d, x, box, color=WAVE, scale=None):
    """Filled min/max waveform, with the axis."""
    x0, y0, x1, y1 = box
    w, mid, h = x1 - x0, (y0 + y1) / 2, (y1 - y0) / 2
    scale = scale or np.max(np.abs(x)) + 1e-9
    e = np.linspace(0, len(x), w + 1).astype(int)
    for i in range(w):
        s = x[e[i]:max(e[i + 1], e[i] + 1)]
        d.line([(x0 + i, mid - h * s.max() / scale), (x0 + i, mid - h * s.min() / scale)], fill=color)
    d.line([(x0, mid), (x1, mid)], fill=GRID)


def cell(name, x, w=380, h=250, lo=40, hi=16000, pitch=False, note="", span=60, size=12):
    """One sound: title line, numbers, waveform, spectrogram."""
    im = Image.new("RGB", (w, h), SURFACE)
    d = ImageDraw.Draw(im)
    f, g = font(size + 3), font(size - 2)
    d.text((6, 3), name, fill=INK, font=f)
    mono = M.two(x).mean(0)
    text = note or f"{len(mono) / SR:.2f} s   {M.momentary(x):.1f} LUFS-M   {M.true_peak(x):.1f} dBTP"
    d.text((w - 6, 6), text, fill=DIM, font=g, anchor="ra")
    L, R, top, split, bot = 34, w - 6, 24, 24 + int((h - 44) * .26), h - 18
    wave(d, mono, (L, top, R, split - 4))
    grid, s = M.scalogram(mono, lo, hi, rows=bot - split, cols=R - L)
    im.paste(heat(s, span=span), (L, split))
    ypos = lambda hz: bot - (bot - split) * np.log(hz / lo) / np.log(hi / lo)
    for hz, lab in ((50, "50"), (100, "100"), (200, "200"), (500, "500"), (1000, "1k"), (2000, "2k"), (5000, "5k"), (10000, "10k")):
        if lo <= hz <= hi:
            d.line([(L - 4, ypos(hz)), (L, ypos(hz))], fill=DIM)
            d.text((L - 6, ypos(hz)), lab, fill=DIM, font=g, anchor="rm")
    dur = len(mono) / SR
    step = next(s for s in (.01, .02, .05, .1, .2, .5, 1, 2, 5) if dur / s <= 6)
    for i in range(int(dur / step) + 1):
        px = L + (R - L) * i * step / dur
        d.line([(px, bot), (px, bot + 3)], fill=DIM)
        if px < R - 16:
            d.text((px + 2, bot + 3), f"{i * step:g}" + (" s" if i == 0 else ""), fill=DIM, font=g)
    if pitch:
        t, p, _ = M.pitch_track(mono, *((60, 2500) if pitch is True else pitch))
        for a, b in zip(t, p):
            if b == b and lo < b < hi:
                px, py = L + (R - L) * a / dur, ypos(b)
                d.ellipse([px - 1.5, py - 1.5, px + 1.5, py + 1.5], fill=ACCENT)
    return im


def vowel(name, x, paths, w=420, h=300, top=6000, win=.011, span=48):
    """A voice on a linear axis and in wide bands, which shows the mouth where the logarithmic picture shows the note. `paths`: the formants it was given (Hz per sample)."""
    im = Image.new("RGB", (w, h), SURFACE)
    d = ImageDraw.Draw(im)
    d.text((6, 3), name, fill=INK, font=font(15))
    L, R, T, B = 34, w - 6, 24, h - 18
    n, size = int(win * SR) // 2 * 2, 4096
    pad = np.pad(np.diff(x, prepend=0), n // 2) * SR / 6000    # +6 dB per octave, as phoneticians look at it
    at = np.linspace(0, len(x) - 1, R - L).astype(int)
    s = np.abs(np.fft.rfft(pad[at[:, None] + np.arange(n)] * np.hanning(n), size, axis=1)) ** 2
    row = (np.linspace(0, top, B - T) * size / SR).round().astype(int)
    im.paste(heat(10 * np.log10(s[:, row].T + 1e-14), span=span), (L, T))
    y = lambda hz: B - (B - T) * hz / top
    for k in range(0, top // 1000 + 1):
        d.line([(L - 4, y(k * 1000)), (L, y(k * 1000))], fill=DIM)
        d.text((L - 6, y(k * 1000)), f"{k}k" if k else "0", fill=DIM, font=font(10), anchor="rm")
    for p in paths:
        for i in range(0, R - L, 9):
            d.ellipse([L + i - 1.5, y(p[at[i]]) - 1.5, L + i + 1.5, y(p[at[i]]) + 1.5], fill=ACCENT)
    for k in range(int(len(x) / SR / .05) + 1):
        d.text((L + (R - L) * k * .05 * SR / len(x) + 2, B + 3), f"{k * .05:g}" + (" s" if k == 0 else ""), fill=DIM, font=font(10))
    return im


def sheet(cells, columns, path, title="", foot=""):
    w, h = cells[0].size
    rows = -(-len(cells) // columns)
    top = 34 if title else 6
    im = Image.new("RGB", (columns * (w + 6) + 6, top + rows * (h + 6) + (22 if foot else 0)), "#0d0d0d")
    d = ImageDraw.Draw(im)
    if title:
        d.text((10, 8), title, fill=INK, font=font(18))
    for i, c in enumerate(cells):
        im.paste(c, (6 + i % columns * (w + 6), top + i // columns * (h + 6)))
    if foot:
        d.text((10, im.height - 18), foot, fill=DIM, font=font(11))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    return path
