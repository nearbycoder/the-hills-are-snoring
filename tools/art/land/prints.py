"""Printed cotton: coverage 0..1 of small patterns, anti-aliased.

Every print is a function of metric cloth coordinates (a along the grain, b across it, in world units)
and px, the size of one sample in the same units. `k` scales the motif."""
import numpy as np

TAU = 2 * np.pi


def edge(d, px):
    """1 inside (d < 0), 0 outside, soft over about one sample."""
    return np.clip(.5 - d / (1.5 * px), 0, 1)


def wrap(x, p):
    return (x + .5 * p) % p - .5 * p


def _hex(a, b, p):
    """Half-drop repeat: local coordinates and cell number."""
    row = np.floor(b / (p * .87) + .5)
    aa = a + (row % 2) * p * .5
    col = np.floor(aa / p + .5)
    return aa - col * p, b - row * p * .87, col * 7.13 + row * 3.71


def stripes_thin(a, b, px, k):
    return edge(np.abs(wrap(b, .15 * k)) - .022 * k, px)


def stripes_broad(a, b, px, k):
    return edge(np.abs(wrap(b, .34 * k)) - .085 * k, px)


def stripes_awning(a, b, px, k):
    w = np.abs(wrap(b, .42 * k))
    return np.maximum(edge(w - .1 * k, px), .8 * edge(np.abs(w - .155 * k) - .014 * k, px))


def gingham(a, b, px, k):
    p = .3 * k
    return .5 * (edge(np.abs(wrap(a, p)) - p / 4, px) + edge(np.abs(wrap(b, p)) - p / 4, px))


def dots_small(a, b, px, k):
    x, y, _ = _hex(a, b, .2 * k)
    return edge(np.hypot(x, y) - .042 * k, px)


def dots_big(a, b, px, k):
    x, y, _ = _hex(a, b, .4 * k)
    return edge(np.hypot(x, y) - .105 * k, px)


def flowers(a, b, px, k):
    x, y, c = _hex(a, b, .42 * k)
    t = np.arctan2(y, x) + c
    r = np.hypot(x, y)
    petals = edge(r - k * (.078 + .034 * np.cos(5 * t)), px)
    return np.clip(petals - .9 * edge(r - .028 * k, px), 0, 1)


def crosses(a, b, px, k):
    x, y, _ = _hex(a, b, .27 * k)
    x, y = np.abs(x), np.abs(y)
    return edge(np.minimum(np.maximum(x - .062 * k, y - .017 * k), np.maximum(y - .062 * k, x - .017 * k)), px)


def chevrons(a, b, px, k):
    z = np.abs(wrap(a, .3 * k)) * 1.0
    return edge(np.abs(wrap(b + z, .19 * k)) * .72 - .03 * k, px)


def leaves(a, b, px, k):
    x, y, c = _hex(a, b, .4 * k)
    s = np.where(np.floor(c * 3.3) % 2 == 0, 1., -1.) * .7
    u, v = x * np.cos(s) + y * np.sin(s), -x * np.sin(s) + y * np.cos(s)
    w = .062 * k * np.clip(1 - (u / (.14 * k)) ** 2, 0, 1)
    leaf = edge(np.abs(v) - w, px) * (np.abs(u) < .15 * k)
    return np.clip(leaf - .8 * edge(np.abs(v) - .006 * k, px) * (np.abs(u) < .1 * k), 0, 1)


def plaid(a, b, px, k):
    p = .56 * k
    def lines(t):
        w = wrap(t, p)
        return .55 * edge(np.abs(w) - .1 * k, px) + .45 * edge(np.abs(np.abs(w) - .19 * k) - .012 * k, px)
    return np.clip(lines(a) * .6 + lines(b) * .6, 0, 1)


def stars(a, b, px, k):
    x, y, c = _hex(a, b, .4 * k)
    t = np.arctan2(y, x) + c * .7
    q = np.abs(wrap(t, TAU / 5))
    r = np.hypot(x, y)
    return edge(r * (1 + 1.25 * q) - .092 * k, px)


def waves(a, b, px, k):
    return edge(np.abs(wrap(b + .038 * k * np.sin(a * TAU / (.34 * k)), .17 * k)) - .022 * k, px)


def furrows(a, b, px, k):
    return .5 + .5 * np.cos(b * TAU / (.115 * k))


def sprigs(a, b, px, k):
    x, y, c = _hex(a, b, .21 * k)
    s = np.sin(c * 12.9898) * 3
    u, v = x * np.cos(s) + y * np.sin(s), -x * np.sin(s) + y * np.cos(s)
    return edge(np.maximum(np.abs(u) - .05 * k, np.abs(v) - .013 * k), px)


def plain(a, b, px, k):
    return np.zeros_like(a)


ALL = dict(plain=plain, stripes_thin=stripes_thin, stripes_broad=stripes_broad, stripes_awning=stripes_awning, gingham=gingham,
           dots_small=dots_small, dots_big=dots_big, flowers=flowers, crosses=crosses, chevrons=chevrons, leaves=leaves, plaid=plaid,
           stars=stars, waves=waves, furrows=furrows, sprigs=sprigs)

if __name__ == "__main__":  # a swatch card
    import sys
    from PIL import Image
    n, r = 200, 160
    y, x = np.mgrid[:n, :n] / r
    card = np.concatenate([np.concatenate([f(x, y, 1 / r, 1.) for f in list(ALL.values())[i:i + 8]], 1) for i in (0, 8)])
    Image.fromarray((60 + 150 * card).astype(np.uint8)).save(sys.argv[1])
