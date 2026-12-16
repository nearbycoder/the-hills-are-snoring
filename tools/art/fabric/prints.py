"""Block-printed cotton. Every print is a function (x, y, aa) -> ink coverage 0..1; x, y in tiles along the grain of the cloth,
aa = half the width of an anti-aliased edge. Motifs sit in cells with a little jitter, as if printed by hand."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import F

TAU = 2 * np.pi


def cov(sd, aa):
    """signed distance (negative inside) to soft coverage"""
    t = np.clip(.5 - sd / (2 * aa), 0, 1)
    return (t * t * (3 - 2 * t)).astype(F)


def tri(v):
    """distance to the nearest integer"""
    return np.abs(v - np.round(v))


def rnd(i, j, s):
    """cheap hash of integer cells, 0..1"""
    v = np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
    return (v - np.floor(v)).astype(F)


def line(v, pitch, w, aa, off=0.):
    return cov(tri(v / pitch - off) * pitch - w / 2, aa)


def cells(x, y, px, py, seed, stagger=True, jit=.03, spin=0., grow=.08):
    """local coordinates in a (staggered) grid of motifs; returns u, v, i, j"""
    j = np.floor(y / py)
    xs = x / px + (.5 * (j % 2) if stagger else 0)
    i = np.floor(xs)
    u = (xs - i - .5) * px - (rnd(i, j, seed) - .5) * 2 * jit
    v = (y / py - j - .5) * py - (rnd(i, j, seed + 1) - .5) * 2 * jit
    if spin:
        a = (rnd(i, j, seed + 2) - .5) * 2 * spin
        c, s = np.cos(a), np.sin(a)
        u, v = u * c + v * s, -u * s + v * c
    if grow:
        k = 1 + (rnd(i, j, seed + 3) - .5) * 2 * grow
        u, v = u / k, v / k
    return u, v, i, j


def sd_seg(u, v, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = np.clip(((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(u - ax - t * dx, v - ay - t * dy)


# ------------------------------------------------------------------------------------------------

def pin_stripe(x, y, aa, s):
    return line(y + .008 * np.sin(x * 2.1 + s), .21, .062, aa)


def broad_stripe(x, y, aa, s):
    return line(y + .012 * np.sin(x * 1.3 + s), .74, .36, aa)


def ticking(x, y, aa, s):
    a = line(y, .62, .15, aa)
    return np.maximum(a, np.maximum(line(y, .62, .035, aa, .24), line(y, .62, .035, aa, -.24)))


def gingham(x, y, aa, s):
    p = .46
    return .5 * line(x, p, p / 2, aa) + .5 * line(y, p, p / 2, aa)


def windowpane(x, y, aa, s):
    p = .52
    return np.maximum(line(x, p, .052, aa), line(y, p, .052, aa))


def plaid(x, y, aa, s):
    def band(v):
        b = .42 * line(v, 1.28, .40, aa)
        b = np.maximum(b, .85 * line(v, 1.28, .055, aa, .30))
        b = np.maximum(b, .85 * line(v, 1.28, .055, aa, -.30))
        return np.maximum(b, .42 * line(v, 1.28, .12, aa, .5))
    a, b = band(x), band(y)
    return np.clip(a + b - .3 * a * b, 0, 1)


def dots_big(x, y, aa, s):
    u, v, i, j = cells(x, y, .60, .40, s, jit=.012, grow=.05)
    return cov(np.hypot(u, v) - .128, aa)


def dots_small(x, y, aa, s):
    u, v, i, j = cells(x, y, .29, .19, s, jit=.008, grow=.1)
    return cov(np.hypot(u, v) - .052, aa)


def rings(x, y, aa, s):
    u, v, i, j = cells(x, y, .66, .46, s, jit=.02, grow=.1)
    r = np.hypot(u, v)
    return np.maximum(cov(np.abs(r - .135) - .026, aa), cov(r - .048, aa))


def flowers(x, y, aa, s):
    u, v, i, j = cells(x, y, .70, .50, s, jit=.035, spin=np.pi, grow=.1)
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    k = np.round(a / (TAU / 5)) * (TAU / 5)
    pu, pv = u - .098 * np.cos(k), v - .098 * np.sin(k)
    # petals: five fat drops around an open centre
    c, n = np.cos(k), np.sin(k)
    lu, lv = pu * c + pv * n, -pu * n + pv * c
    petal = cov(np.hypot(lu / 1.16, lv) - .061, aa)
    eye = cov(r - .036, aa)
    ring = cov(r - .058, aa)
    f = np.maximum(petal * (1 - ring), eye)
    # two little leaves between the flowers
    u2, v2, _, _ = cells(x + .35, y, .70, .50, s + 9, jit=.03, spin=np.pi, grow=.1)
    leaf = cov(np.hypot(u2 / 2.0, np.abs(v2) + .010) - .032, aa)
    return np.maximum(f, .8 * leaf)


def crosses(x, y, aa, s):
    u, v, i, j = cells(x, y, .46, .33, s, jit=.018, spin=.22, grow=.1)
    d = np.minimum(np.maximum(np.abs(u) - .088, np.abs(v) - .027), np.maximum(np.abs(v) - .088, np.abs(u) - .027))
    return cov(d, aa)


def chevron(x, y, aa, s):
    p = .56
    z = tri(x / p) * p * .86
    return line(y + z, .34, .135, aa * 1.2)


def leaves(x, y, aa, s):
    u, v, i, j = cells(x, y, .52, .44, s, jit=.025, spin=.25, grow=.1)
    a = np.where((i + j) % 2 == 0, .72, -.72) + np.pi / 2
    c, n = np.cos(a), np.sin(a)
    lu, lv = u * c + v * n, -u * n + v * c
    # a lens with a rib that stays unprinted
    R = .20
    h = .128
    d = np.hypot(lu, np.abs(lv) + h) - R
    rib = cov(np.abs(lv) - .011, aa) * cov(np.abs(lu + .02) - .11, aa)
    stem = cov(sd_seg(lu, lv, -.145, 0, -.21, .02) - .013, aa)
    return np.maximum(cov(d, aa) * (1 - rib), stem)


def stars(x, y, aa, s):
    u, v, i, j = cells(x, y, .64, .45, s, jit=.03, spin=np.pi, grow=.14)
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    k = TAU / 5
    b = np.abs(a - np.round(a / k) * k)
    # edge line from the tip (R, 0) to the notch (q, k/2)
    R, q = .150, .066
    px, py = r * np.cos(b), r * np.sin(b)
    nx, ny = q * np.cos(k / 2), q * np.sin(k / 2)
    ex, ey = nx - R, ny
    L = np.hypot(ex, ey)
    d = -((px - R) * ey - py * ex) / L
    big = cov(-d, aa)
    u2, v2, _, _ = cells(x + .32, y, .64, .45, s + 5, jit=.04, grow=.3)
    return np.maximum(big, cov(np.hypot(u2, v2) - .024, aa))


def waves(x, y, aa, s):
    return line(y + .060 * np.sin(x * TAU / .66), .27, .085, aa * 1.1)


def moons(x, y, aa, s):
    u, v, i, j = cells(x, y, .72, .52, s, jit=.03, spin=.35, grow=.1)
    m = np.maximum(np.hypot(u, v) - .135, .118 - np.hypot(u - .062, v + .028))
    u2, v2, _, _ = cells(x + .36, y + .0, .72, .52, s + 5, jit=.06, grow=.3)
    return np.maximum(cov(m, aa), cov(np.hypot(u2, v2) - .027, aa))


def sprigs(x, y, aa, s):
    """little dashes thrown in all directions, like grass seed"""
    u, v, i, j = cells(x, y, .30, .27, s, jit=.05, spin=np.pi, grow=.15)
    return cov(sd_seg(u, v, -.055, 0, .055, 0) - .023, aa)


def clams(x, y, aa, s):
    """fish scales: thin concentric arcs"""
    p = .50
    out = None
    for k in range(3):
        j = np.floor(y / (p / 2)) - k
        xs = x / p + .5 * (j % 2)
        u = (xs - np.round(xs)) * p
        v = y - (j + 0.) * p / 2
        r = np.hypot(u, v)
        inside = r < p / 2 + .02
        c = np.maximum(cov(np.abs(r - (p / 2 - .025)) - .020, aa), cov(np.abs(r - p / 4) - .016, aa))
        c = np.where(inside & (v >= 0), c, -1)
        out = c if out is None else np.where(out >= 0, out, c)
    return np.clip(out, 0, 1).astype(F)


def plain(x, y, aa, s):
    return np.zeros_like(x, F)


PRINTS = dict(pin_stripe=pin_stripe, broad_stripe=broad_stripe, ticking=ticking, gingham=gingham, windowpane=windowpane, plaid=plaid,
              dots_big=dots_big, dots_small=dots_small, rings=rings, flowers=flowers, crosses=crosses, chevron=chevron, leaves=leaves,
              stars=stars, waves=waves, moons=moons, sprigs=sprigs, clams=clams, plain=plain)

if __name__ == '__main__':
    from common import save, work, to8
    from PIL import Image, ImageDraw
    n = 384
    tiles = []
    for name, f in PRINTS.items():
        t = np.linspace(0, 3, n, endpoint=False, dtype=F) + .004
        X, Y = np.meshgrid(t, t)
        c = f(X + 3, Y + 5, .006, 3)
        im = Image.fromarray(to8(.25 + .6 * c))
        ImageDraw.Draw(im).text((6, 4), name, fill=255)
        tiles.append(np.asarray(im))
    while len(tiles) % 5:
        tiles.append(np.zeros((n, n), np.uint8))
    save(work('prints.png'), np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]))
