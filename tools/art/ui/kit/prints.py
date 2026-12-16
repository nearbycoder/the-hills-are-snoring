"""Printed patterns for cloth and paper, set in the game's fonts (needs Pillow; run before parts.py):

    python prints.py      -> .work/ui/kit/raw/print_*.npy   (linear light, first row = top)
"""
import os

import numpy as np

from comp import BLACK, WORK, col

RAW = os.path.join(WORK, "raw")


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def stamp(img, face, s, size, x, y, color, deg=0):
    """x, y: middle of the figure, in pixels."""
    a, px, base, w = face.mask(s, size)
    if deg:
        a = np.rot90(a, deg // 90)
    ys, xs = np.nonzero(a > 0.5)
    X, Y = int(round(x - (xs.min() + xs.max()) / 2)), int(round(y - (ys.min() + ys.max()) / 2))
    h, w = a.shape
    y0, x0, y1, x1 = max(0, Y), max(0, X), min(img.shape[0], Y + h), min(img.shape[1], X + w)
    q = a[y0 - Y:y1 - Y, x0 - X:x1 - X, None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - q) + lin(color) * q


def tape(L=5.2, W=0.74, res=220):
    """Tailor's measuring tape, hanging: centimetres on both edges, figures in the middle, reading from the top."""
    h, w = int(L * res), int(W * res)
    img = np.ones((h, w, 3)) * lin(col("#FFEBBB"))
    ink, red = col("#2A2150"), col("#C2402B")
    Y, X = np.mgrid[0:h, 0:w] / res
    unit = 0.40
    for k in range(int(L / unit * 5) + 1):
        y = k * unit / 5 + 0.10
        big = k % 5 == 0
        l, t = (0.21, 0.040) if big else (0.115, 0.026)
        m = np.clip((t / 2 - np.abs(Y - y)) * res + 0.5, 0, 1) * np.clip((l - np.minimum(X, W - X)) * res + 0.5, 0, 1)
        img = img * (1 - m[..., None]) + lin(ink) * m[..., None]
        if big and k:
            n = k // 5
            stamp(img, BLACK, str(n), 0.40 * res, w / 2, (y - unit / 2) * res + 0.2 * res, red if n % 5 == 0 else ink)
    np.save(os.path.join(RAW, "print_tape.npy"), img.astype(np.float32))


def race(L=7.7, W=0.86, res=200):
    """The same tape lying on its side, without figures (those are live text): one long line per unit of 0.2 x 5 tiles."""
    h, w = int(W * res), int(L * res)
    img = np.ones((h, w, 3)) * lin(col("#FFEBBB"))
    Y, X = np.mgrid[0:h, 0:w] / res
    for k in range(int(L / 0.19) + 1):
        x = k * 0.19 + 0.095
        l, t = (0.21, 0.034) if k % 5 == 0 else (0.11, 0.024)
        m = np.clip((t / 2 - np.abs(X - x)) * res + 0.5, 0, 1) * np.clip((l - (W - Y)) * res + 0.5, 0, 1)
        img = img * (1 - m[..., None]) + lin(col("#2A2150")) * m[..., None]
    np.save(os.path.join(RAW, "print_race.npy"), img.astype(np.float32))


def name_tape(res=160, W=0.80):
    """Woven name tape: two fine blue lines along the edges; repeats lengthwise."""
    h, w = int(W * res), 64
    img = np.ones((h, w, 3)) * lin(col("#FFF3DC"))
    Y = (np.arange(h) + 0.5)[:, None] / res
    for y, t in ((0.075, 0.022), (W - 0.075, 0.022)):
        m = np.clip((t / 2 - np.abs(Y - y)) * res + 0.5, 0, 1)[..., None]
        img = img * (1 - m) + lin(col("#5C54A8")) * m
    np.save(os.path.join(RAW, "print_name.npy"), img.astype(np.float32))


os.makedirs(RAW, exist_ok=True)
tape()
race()
name_tape()
print("prints done")
