"""skin_shape.png, skin_patch.png: the giant itself, modelled in soft matte clay. Run:  python -I skin.py [--test]

Patch map: R one value everywhere (the shader would draw a hard line between two values) except on the sticking plaster,
G freckles, B occlusion, A closeness to a crease. Shape map: normal, height (waking flows from the hills into the valleys), A = fine hairs."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.spatial import cKDTree
from common import *
import micro
from prints import rnd

R_VALUE = 4 / 15.                       # first palette colour, darker ink, a little lighter than average
PLASTER = 5 / 15.                       # second palette colour, darker ink


def pads(n, seed, count=10, width=5.9, steep=.32, power=3., warp=1.05, soft0=.11, soft1=.44):
    """big lumps of clay pushed against each other and smoothed with a wet thumb: round shoulders, and where two lumps meet
    a soft valley that is nearly a fold in some places and hardly there in others. Returns height and how deep in a valley"""
    rng = np.random.default_rng(seed)
    P = rng.uniform(0, SIZE, (count, 2))
    X, Y = grid(128)
    for _ in range(5):                  # spread them out, but not evenly
        d = np.stack([np.hypot(wrap(X - p[0]), wrap(Y - p[1])) for p in P])
        who = d.argmin(0)
        for i in range(count):
            m = who == i
            P[i] += .85 * np.array([wrap(X - P[i, 0])[m].mean(), wrap(Y - P[i, 1])[m].mean()])
    X, Y = grid(n)
    wx, wy = noise(n, 12, seed + 1, 1) * warp, noise(n, 12, seed + 2, 1) * warp
    soft = soft0 + (soft1 - soft0) * sstep(-.9, .9, noise(n, 11, seed + 3))
    f = []
    for (px, py) in P:
        a, q, big = rng.uniform(0, np.pi), rng.uniform(.76, 1.), rng.uniform(.9, 1.12)
        dx, dy = wrap(X - px + wx), wrap(Y - py + wy)
        u, v = dx * np.cos(a) + dy * np.sin(a), (-dx * np.sin(a) + dy * np.cos(a)) / q
        f.append(steep * width * (big * .5 - (np.hypot(u, v) / (width * big)) ** power / power))
    f = np.stack(f)
    top = f.max(0)
    e = np.exp((f - top) / soft)
    s = e.sum(0)
    p = e / s
    between = ((1 - (p * p).sum(0)) * 2).clip(0, 1)
    return top + soft * np.log(s), between * sstep(.30, .14, soft)


def creases(n, seed):
    """very few soft folds: long shallow arcs that fade in and out, mostly in pairs"""
    rng = np.random.default_rng(seed)
    X, Y = grid(n)
    h, close = np.zeros((n, n), F), np.zeros((n, n), F)
    for (cx, cy, a, pair) in ((5, 7, .25, 2), (19.5, 4.5, -.35, 1), (27.5, 14, .5, 2), (12, 17.5, -.2, 1), (21.5, 24, .15, 2), (4, 27, -.45, 1)):
        a += rng.uniform(-.15, .15)
        L, bend = rng.uniform(1.8, 3.1), rng.uniform(.06, .15) * rng.choice([-1, 1])
        dx, dy = wrap(X - cx - rng.uniform(-.8, .8)), wrap(Y - cy - rng.uniform(-.8, .8))
        u, v0 = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        for k in range(pair):
            v = v0 - bend * u * u - k * .64 - .06 * np.sin(u * 2.1 + k)
            t = np.clip(1 - ((u - .35 * k) / (L * (1 - .28 * k))) ** 2, 0, 1) ** 1.3
            h -= t * (.085 * np.exp(-(v / .10) ** 2) + .085 * np.exp(-(v / .36) ** 2))
            h += t * .045 * (np.exp(-((v - .42) / .27) ** 2) + np.exp(-((v + .42) / .27) ** 2))
            close = np.maximum(close, t * np.clip(1 - np.abs(v) / .5, 0, 1))
    return h, close


def freckles(N, seed, tries=15000):
    """in families round a few big ones, hardly any in between, no two alike. One birthmark has the shape of a heart"""
    rng = np.random.default_rng(seed)
    m = 256
    dens = sstep(.10, 1.7, noise(m, 7.5, seed + 1) * .8 + noise(m, 2.6, seed + 2) * .45)
    G = np.zeros((N, N), F)
    done = np.zeros((0, 3))
    for i in range(tries):
        x, y = rng.uniform(0, SIZE, 2)
        there = dens[int(y / SIZE * m) % m, int(x / SIZE * m) % m]
        if rng.random() > .012 + .75 * there ** 1.6:
            continue
        # the big ones settle first
        r = rng.uniform(.10, .185) if i < tries * .05 else .026 + .085 * rng.random() ** 2.2
        if len(done) and (np.hypot(wrap(done[:, 0] - x), wrap(done[:, 1] - y)) < (done[:, 2] + r) * 1.25 + .035).any():
            continue
        done = np.vstack([done, (x, y, r)])
        ix, X, Y = stamp(N, x, y, r * 1.6 + .04)
        a, q = rng.uniform(0, np.pi), rng.uniform(.74, 1.)
        u, v = X * np.cos(a) + Y * np.sin(a), (-X * np.sin(a) + Y * np.cos(a)) / q
        th = np.arctan2(v, u)
        d = np.hypot(u, v) - r * (1 + .09 * np.sin(2 * th + rng.uniform(0, 6)) + .07 * np.sin(3 * th + rng.uniform(0, 6)))
        soft = .012 + .15 * r
        G[ix] = np.maximum(G[ix], sstep(soft, -soft, d) * rng.uniform(.70, 1.))
    ix, X, Y = stamp(N, 8.6, 21.3, .8)
    a = .3
    u, v = X * np.cos(a) + Y * np.sin(a), X * np.sin(a) - Y * np.cos(a)
    u, v = u / .40, v / .40 + .12
    heart = (u * u + v * v - 1) ** 3 - u * u * v ** 3
    G[ix] = np.maximum(G[ix], sstep(.14, -.14, heart / (1 + np.abs(heart))) * .6)
    return G, len(done)


def goosebumps(N, seed, pitch=.19):
    """tiny domes, evenly spread but never in rows: points that keep pushing each other away. Returns height 0..1 and tops"""
    rng = np.random.default_rng(seed)
    P = rng.uniform(0, SIZE, (int((SIZE / pitch) ** 2 * 1.1), 2))
    for i in range(26):
        d, j = cKDTree(P % SIZE, boxsize=SIZE).query(P % SIZE, k=7, workers=WORKERS)
        d, j = d[:, 1:], j[:, 1:]
        v = wrap(P[:, None] - P[j])
        push = (np.clip(pitch * 1.12 - d, 0, None) / np.maximum(d, 1e-4))[..., None] * v
        P = P + push.sum(1) * .32
    P %= SIZE
    size = .72 + .5 * rng.random(len(P))
    h = np.zeros((N, N), F)
    for (x, y), q in zip(P, size):
        r = .050 * q
        ix, X, Y = stamp(N, x, y, r)
        h[ix] = np.maximum(h[ix], np.clip(1 - (X * X + Y * Y) / (r * r), 0, 1) ** 1.5 * q)
    return h, np.column_stack([P, size])


def hairs(N, tops, seed, share=.055):
    """peach fuzz: fine strokes that grow out of some of the goosebumps, all combed the same way"""
    rng = np.random.default_rng(seed)
    m = 256
    comb, thick = noise(m, 12, seed + 1) * .38, sstep(-.8, 1.1, noise(m, 8, seed + 2))
    A = np.zeros((N, N), F)
    s = N / SIZE
    for (x, y, size) in tops[rng.random(len(tops)) < share * 2]:
        q = int(y / SIZE * m) % m, int(x / SIZE * m) % m
        if rng.random() > .12 + .88 * thick[q]:
            continue
        a = .62 + comb[q] + rng.normal(0, .12)
        L, bend = rng.uniform(.12, .24), rng.normal(.3, .2)
        ix, X, Y = stamp(N, x, y, L * 1.3 + .04)
        u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
        t = np.clip(u / L, 0, 1)
        e = np.hypot(u - t * L, v - bend * L * t * t)
        c = np.clip(.5 - (e - .011 * (1 - .75 * t)) * s / 1.5, 0, 1) * rng.uniform(.35, .8)
        A[ix] = np.maximum(A[ix], c)
    return A


THUMBS = ((10.5, 11.8, .35, .62), (25.2, 8.4, -.5, .56), (16.8, 29.6, .15, .60), (29.4, 20.8, -.2, .64), (2.4, 18.2, .6, .55))


PLASTERS = ((20.4, 15.2, -.42),)


def thumbs(N, seed):
    """somebody made this with their hands: here and there a thumbprint, pressed in flat. Returns height and mask"""
    h, mask = np.zeros((N, N), F), np.zeros((N, N), F)
    for (x, y, a, w) in THUMBS:
        ix, X, Y = stamp(N, x, y, 1.35)
        u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
        r = np.hypot(u / w, v / (w * 1.36))
        uu = u + .05 * np.sin(v * 4 + x) + .02 * np.sin(v * 9 + y)
        loop = np.where(v < .16, np.hypot(uu, (v - .16) * .82), np.abs(uu))     # arches above, straight lines below
        ridge = np.cos(2 * np.pi * (loop / .098 + .12 * np.sin(u * 6 + v * 5)))
        worn = sstep(-1.1, .2, np.sin(u * 13 + v * 6 + x) + np.sin(u * 5 - v * 12 + y) + .5)
        h[ix] += sstep(1.0, .78, r) * ridge * worn * .5 - 3.2 * np.clip(1 - r * r, 0, 1) + 1.1 * np.exp(-((r - 1.1) / .15) ** 2)
        mask[ix] = np.maximum(mask[ix], sstep(1.15, .92, r))
    return h, mask


def plaster(N, x, y, a, L=1.02, w=.31):
    """a sticking plaster, half length L and half width w. Returns window, inside 0..1, height, ink, shadow on the skin"""
    ix, X, Y = stamp(N, x, y, L + .35)
    u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
    shape = lambda u, v: np.hypot(np.maximum(np.abs(u) - (L - w * .86), 0) / .86, v) - w - .010 * np.sin(u * 4 + 1)
    d = shape(u, v)
    m = np.clip(.5 - d * N / SIZE, 0, 1)
    edge = np.sqrt(np.clip(1 - np.clip(1 + d / .045, 0, 1) ** 2, 0, 1))
    pad = sstep(.030, -.030, np.maximum(np.abs(u) - .30, np.abs(v) - w * .80))
    h = .040 * edge + .030 * pad
    ink = .75 * np.exp(-(d / .016) ** 2) + .35 * np.exp(-((np.abs(u) - .33) / .012) ** 2) * (d < 0)
    # rows of little holes on both wings
    g = .118
    hole = np.hypot(np.mod(u, g) - g / 2, np.mod(v + g / 2, g) - g / 2)
    hole = sstep(.030, .018, hole) * (np.abs(u) > .40) * sstep(-.055, -.075, d)
    h -= .020 * hole
    ink = np.clip(np.maximum(ink, hole), 0, 1)
    # shadow on the side away from the light, a little wider where one end has come loose
    far = shape(u + .05 * np.cos(a) - .05 * np.sin(a), v - .05 * np.sin(a) - .05 * np.cos(a))
    dark = 1 - .55 * np.exp(-np.maximum(far, 0) / (.045 + .05 * sstep(.3, -1., u)))
    return ix, m, h, ink, dark


def build(seed=21, n=2048, k=2):
    N = n * k
    h, valley = pads(1024, seed)
    ch, close = creases(1024, seed + 5)
    h = h + ch + .010 * noise(1024, 2.4, seed + 4)
    close = np.maximum(close, valley * .45)
    ao = micro.occlusion(h, reach=1.6) ** 1.5
    H, close, ao = upsample(h, N), upsample(close, N).clip(0, 1), upsample(ao, N).clip(0, 1)
    fr, cnt = freckles(N, seed + 7)
    gb, tops = goosebumps(N, seed + 3)
    th, pressed = thumbs(N, seed + 15)
    A = hairs(N, tops[[pressed[int(t[1] * N / SIZE) % N, int(t[0] * N / SIZE) % N] < .2 for t in tops]], seed + 11)
    print(cnt, 'freckles', len(tops), 'goosebumps', flush=True)
    # the clay itself is never quite smooth; goosebumps come in shivers
    clay = upsample(noise(1024, .7, seed + 9, 2) * .0022 + noise(1024, 1.5, seed + 10) * .006, N)
    shiver = upsample(.45 + .55 * sstep(-1., 1., noise(1024, 5.5, seed + 12)), N) * (1 - .75 * close) * (1 - pressed)
    Hm = H + clay + gb * .0074 * shiver + fr * .003 + A * .004 + th * .0075
    R = np.full((N, N), R_VALUE, F)
    G = fr * .95
    for at in PLASTERS:
        ix, m, ph, ink, dark = plaster(N, *at)
        skin = H[ix] + clay[ix]
        Hm[ix] = Hm[ix] * (1 - m) + (skin + ph) * m
        A[ix] *= 1 - sstep(0, .5, m)
        G[ix] = np.maximum(G[ix] * (1 - m), ink)
        R[ix] = np.where(m > .5, PLASTER, R[ix])
        ao[ix] *= np.where(m > .5, 1., dark)
    sx, sy = micro.slopes(Hm)
    r, g = micro.pack_normals(sx, sy, k)
    lo, hi = np.percentile(h, .5), np.percentile(h, 99.5)
    shape = np.dstack([r, g, down((H - lo) / (hi - lo), k).clip(0, 1), down(A, k) * .8])
    patch = np.dstack([R[k // 2::k, k // 2::k], down(G, k), down(ao * (1 - .10 * gb * shiver), k), down(close * .6, k)])
    return shape, patch


if __name__ == '__main__':
    shape, patch = build()
    where = work if '--test' in sys.argv else out
    save(where('skin_shape.png'), shape)
    save_patch(where('skin_patch.png'), patch)
