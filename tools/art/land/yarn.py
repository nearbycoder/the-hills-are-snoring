"""Real yarn: plies twisted from single fibres, stockinette laid on any surface. Used where wool is seen from close up."""
import math
import numpy as np
from props import unit, TAU


def frames(path, closed):
    """Tangent and two normals along a path (n, 3); parallel transport in closed form is not needed, a fixed helper axis is enough for rings."""
    if closed:
        t = np.roll(path, -1, 0) - np.roll(path, 1, 0)
    else:
        t = np.gradient(path, axis=0)
    t = unit(t)
    ref = np.zeros_like(t)
    ref[np.arange(len(t)), np.abs(t).argmin(1)] = 1.
    # smooth the helper so that the twist does not jump
    k = max(3, len(t) // 60)
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    ref = np.stack([np.convolve(np.pad(ref[:, i], k, mode="wrap" if closed else "edge"), ker, "valid") for i in range(3)], 1)
    a = unit(np.cross(t, ref))
    return t, a, np.cross(t, a)


def spin(path, r, rng, closed=False, plies=3, per=9, pitch=7., loose=.12):
    """Fibres of one piece of yarn. pitch: length of one twist in yarn radii. Returns (fibres, points, 3) and a tone per fibre."""
    if closed:
        path = np.concatenate([path, path[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    _, a, b = frames(path, False)
    turn = s / (pitch * r) * TAU
    out, tone = [], []
    for p in range(plies):
        base = turn + p * TAU / plies
        c = path + (a * np.cos(base)[:, None] + b * np.sin(base)[:, None]) * (r * .50)
        pt = rng.normal(0, .25)
        for _ in range(per):
            q, w = rng.uniform(0, TAU), r * .52 * math.sqrt(rng.uniform(.05, 1))
            own = -turn * .8 + q + np.interp(s, np.linspace(0, s[-1], 9), rng.normal(0, .6, 9))
            w = w * (1 + loose * np.interp(s, np.linspace(0, s[-1], 13), rng.normal(0, 1, 13)))
            out.append(c + (a * np.cos(own)[:, None] + b * np.sin(own)[:, None]) * np.asarray(w)[:, None])
            tone.append(pt + rng.normal(0, .35))
    return np.array(out), np.array(tone)


def fuzz(points, normals, n, length, rng, curl=.6):
    """Loose ends that stand off the wool and catch the light. Returns (n, 5, 3)."""
    k = rng.integers(0, len(points), n)
    p, nn = points[k], normals[k]
    side = unit(np.cross(nn, rng.normal(0, 1, nn.shape)))
    up = unit(nn + side * rng.normal(0, .9, (n, 1)))
    bend = unit(np.cross(up, rng.normal(0, 1, nn.shape)))
    l = length * rng.uniform(.4, 1.5, n)[:, None, None]
    t = np.linspace(0, 1, 5)[None, :, None]
    return p[:, None] + (up[:, None] * t + bend[:, None] * curl * t ** 2) * l


class Wool:
    """Collects fibres of many pieces with different lengths."""

    def __init__(self):
        self.p, self.n, self.r, self.t = [], [], [], []

    def add(self, fib, tone, radius, taper=False):
        n, m, _ = fib.shape
        self.p.append(fib.reshape(-1, 3))
        self.n.append(np.full(n, m))
        r = np.full(n * m, radius) if not taper else np.tile(radius * np.linspace(1, .4, m), n)
        self.r.append(r)
        self.t.append(np.broadcast_to(np.asarray(tone, float), (n,)))
        return self

    def build(self, name, mat):
        import bl
        return bl.fibres(name, np.concatenate(self.p), np.concatenate(self.n), np.concatenate(self.r), mat, tint=np.clip(np.concatenate(self.t), -1.6, 1.6))


def stockinette(surface, rows, count, r, rng, steps=14, high=.98, deep=.95, waist=.11):
    """Knitting in the round. surface(row position 0..rows, angle) -> position, normal; count(j) -> stitches of row j.
    Returns the list of closed yarn paths with their outward normals."""
    out = []
    for j in range(rows):
        n = count(j)
        t = np.arange(n * steps) / steps * TAU
        ang = (t / TAU + waist * np.sin(2 * t) + .5 * (j % 2) * 0) / n * TAU
        v = j + .5 - high * np.cos(t) * .95
        p, nn = surface(v, ang)
        wob = 1 + .10 * np.interp(np.arange(len(t)), np.linspace(0, len(t), n + 1), np.r_[rng.normal(0, 1, n), 0])
        out.append((p + nn * (-np.cos(2 * t) * r * deep * wob)[:, None], nn))
    return out


def rot_y(deg):
    t = math.radians(deg)
    return np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])


def egg(centre, r, turn=0., loaf=2.3, flat=1.):
    """Ellipsoid, a little loaf-shaped. Returns f(phi, theta) -> position, normal. Its poles are top and bottom."""
    r = np.asarray(r, float)
    R = rot_y(turn)
    c = np.asarray(centre, float)

    def f(phi, th):
        s, k = np.sin(phi), np.cos(phi)
        sg = lambda v: np.sign(v) * np.abs(v) ** (2 / loaf)
        d = np.stack([sg(s) * np.cos(th), sg(s) * np.sin(th), sg(k) * np.where(k < 0, flat, 1.)], -1)
        p = d * r
        n = unit(np.sign(d) * np.abs(d) ** (loaf - 1) / r)
        return p @ R.T + c, n @ R.T
    return f


def knit_egg(f, w, h, r, rng):
    """Stockinette all over an egg, from pole to pole. w, h: size of one stitch, r: radius of the yarn."""
    phi = np.linspace(0, np.pi, 400)
    p, _ = f(phi, np.zeros(400))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    rows = int(s[-1] / h)
    ring = []
    for q in phi:
        c, _ = f(np.full(60, q), np.arange(60) / 60 * TAU)
        ring.append(np.linalg.norm(c - np.roll(c, 1, 0), axis=1).sum())
    at = lambda v: np.interp(np.clip(v, .02, rows - .02) / rows * s[-1], s, phi)
    count = lambda j: max(5, int(round(np.interp(at(j + .5), phi, np.array(ring)) / w)))
    return stockinette(lambda v, t: f(at(v), t), rows, count, r, rng)
