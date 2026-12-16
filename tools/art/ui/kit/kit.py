"""The haberdasher's workbench: everything the generators in this folder share.

It borrows studio, materials and modelling helpers from tools/art/props (nothing there is changed) and adds what an
interface made of cloth needs: shapes cut out of felt, letters stuffed like cushions, piping, stitches, satin stitch.

One unit = one tile = 54 pixels on a 1080p screen; sprites are made at 128 pixels per unit. x right, z up, the camera looks
along +y, so things that stick out towards us have a negative y.
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.abspath(os.path.join(HERE, "..", "..", "props"))
for p in (PROPS, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import develop  # noqa: E402
import mats  # noqa: E402
import studio  # noqa: E402
from mats import *  # noqa: E402,F401,F403
from shapes import *  # noqa: E402,F401,F403

WORK = os.path.join(studio.REPO, ".work", "ui", "kit")
studio.RAW = os.path.join(WORK, "raw")      # never write into the folder of the props
PARTS = os.path.join(WORK, "parts")
GLYPHS = json.load(open(os.path.join(HERE, "glyphs.json")))
PPT = studio.PPT

# ------------------------------------------------------------------------------------------------ colours
# albedos, chosen so that they photograph as the colour in the comment under this light
NIGHT = "#2A2566"       # night-blue felt, ground of everything that is written       -> about #2B2761
CREAM = "#FFF1D6"       # you can use this
GOLD = "#FFB436"        # tingles and the crowd
PINK = "#FF2F74"        # a debt
MINT = "#62E3B4"        # it helps you move
INK = "#241C4E"
LILAC = "#C9B2F2"       # piping of the numb world
HONEY = "#FFDDA0"       # piping of the waking world


# ------------------------------------------------------------------------------------------------ flat shapes

class Shape:
    """One or several closed outlines in the x-z plane; inside by the even-odd rule. d < 0 inside."""

    def __init__(self, contours):
        self.c = [np.asarray(c, float)[:, :2] for c in contours]
        self.c = [c[np.linalg.norm(c - np.roll(c, 1, 0), axis=1) > 1e-6] for c in self.c]
        a, b, s0, k = [], [], [], 0.0
        self.len = []
        for c in self.c:
            d = np.roll(c, -1, 0) - c
            l = np.hypot(*d.T)
            a.append(c)
            b.append(np.roll(c, -1, 0))
            s0.append(k + np.concatenate([[0], np.cumsum(l)[:-1]]))
            self.len.append(l.sum())
            k += l.sum()
        self.a, self.b, self.s0 = np.concatenate(a), np.concatenate(b), np.concatenate(s0)
        self.lo, self.hi = self.a.min(0), self.a.max(0)

    def __call__(self, x, z, arc=False):
        x, z = np.asarray(x, float).ravel(), np.asarray(z, float).ravel()
        n = len(x)
        D, S = np.empty(n), np.empty(n)
        a, b = self.a, self.b
        e = b - a
        ee = (e ** 2).sum(1) + 1e-18
        step = max(1, int(6e6 / len(a)))
        for i in range(0, n, step):
            px, pz = x[i:i + step, None], z[i:i + step, None]
            wx, wz = px - a[None, :, 0], pz - a[None, :, 1]
            t = np.clip((wx * e[:, 0] + wz * e[:, 1]) / ee, 0, 1)
            d2 = (wx - t * e[:, 0]) ** 2 + (wz - t * e[:, 1]) ** 2
            k = d2.argmin(1)
            r = np.arange(len(k))
            d = np.sqrt(d2[r, k])
            S[i:i + step] = self.s0[k] + t[r, k] * np.sqrt(ee[k])
            up = (a[None, :, 1] <= pz) != (b[None, :, 1] <= pz)
            with np.errstate(divide="ignore", invalid="ignore"):
                xc = a[None, :, 0] + (pz - a[None, :, 1]) / (b[:, 1] - a[:, 1])[None] * e[None, :, 0]
            odd = (up & (px < xc)).sum(1) % 2 == 1
            D[i:i + step] = np.where(odd, -d, d)
        return (D, S) if arc else D

    def moved(self, dx=0.0, dz=0.0, k=1.0, shear=0.0):
        return Shape([np.stack([(c[:, 0] + shear * c[:, 1]) * k + dx, c[:, 1] * k + dz], -1) for c in self.c])

    def plus(self, *others):
        """Several separate shapes in one (they must not overlap)."""
        return Shape(self.c + [c for o in others for c in o.c])


def glyph(font, ch, size=1.0, x=0.0, z=0.0, shear=0.0, center=False):
    """A letter as a Shape. size: height of the em in tiles. center: x is the middle of the advance width."""
    g = GLYPHS[font]["glyphs"][ch]
    if center:
        x = x - g["adv"] * size / 2
    return Shape([np.array(c) for c in g["c"]]).moved(x, z, size, shear)


def word(font, text, size=1.0, x=0.0, z=0.0, track=0.0):
    """List of Shapes, one per letter, and the width."""
    out, x0 = [], x
    for ch in text:
        g = GLYPHS[font]["glyphs"].get(ch)
        if ch == " ":
            x += 0.28 * size
            continue
        out.append(glyph(font, ch, size, x, z))
        x += (g["adv"] + track) * size
    return out, x - x0


def rounded(w, h, r, cx=0.0, cz=0.0, n=14):
    """Rectangle with round corners; r: one radius or four (bottom left, bottom right, top right, top left)."""
    r = (r,) * 4 if np.isscalar(r) else r
    p = []
    for (sx, sz, a0), q in zip(((-1, -1, 180), (1, -1, 270), (1, 1, 0), (-1, 1, 90)), r):
        ox, oz = cx + sx * (w / 2 - q), cz + sz * (h / 2 - q)
        for t in np.radians(np.linspace(a0, a0 + 90, n if q > 0 else 1)):
            p.append((ox + q * math.cos(t), oz + q * math.sin(t)))
    return Shape([np.array(p)])


def polygon(pts, r=0.0, n=8):
    """Polygon with rounded corners (one radius or one per corner)."""
    p = np.asarray(pts, float)
    m = len(p)
    r = np.broadcast_to(r, (m,))
    out = []
    for i in range(m):
        a, b, c = p[i - 1], p[i], p[(i + 1) % m]
        u, v = a - b, c - b
        lu, lv = np.hypot(*u), np.hypot(*v)
        q = min(r[i], lu * 0.48, lv * 0.48)
        if q <= 0:
            out.append(b)
            continue
        s, e = b + u / lu * q, b + v / lv * q
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e)
    return Shape([np.array(out)])


def disc(r, cx=0.0, cz=0.0, n=160):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return Shape([np.stack([cx + r * np.cos(t), cz + r * np.sin(t)], -1)])


def pinked(shape, off=0.10, amp=0.055, pitch=0.15):
    """The outline `off` further out, cut with pinking shears: a whole number of teeth round every contour."""
    out = []
    for c in shape.c:
        p = dense(c, 0.01)
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        n = np.stack([t[:, 1], -t[:, 0]], -1)
        if shape(*(p[:1] + n[:1] * 1e-3).T)[0] < 0:
            n = -n
        q = p + n * off
        for _ in range(6):
            q = (np.roll(q, 2, 0) + 2 * q + np.roll(q, -2, 0)) / 4
        L = length(np.c_[q, q[:, :1] * 0], True)
        m = max(6, int(round(L / pitch)))
        a, b = resample(q, 2 * m, True), resample(n, 2 * m, True)
        sl = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.concatenate([q, q[:1]]), axis=0).T))])
        u = np.arange(2 * m) * L / (2 * m)
        b = np.stack([np.interp(u, sl, np.r_[n[:, k], n[0, k]]) for k in range(2)], -1)
        out.append(a + b * np.where(np.arange(2 * m) % 2, amp, -amp)[:, None])
    return Shape(out)


def dense(c, step, closed=True):
    """Outline with points at equal distances."""
    L = length(np.c_[c, c[:, :1] * 0], closed)
    return resample(c, max(8, int(round(L / step))), closed)


# ------------------------------------------------------------------------------------------------ stuffed shapes

def dome(mask, sweeps=70):
    """Height of a soap film blown up over the mask: smooth, no ridges. Normalised to 1. (Multi-level relaxation.)"""
    m = mask
    if min(m.shape) > 24:
        a, b = (m.shape[0] + 1) // 2, (m.shape[1] + 1) // 2
        q = np.zeros((a * 2, b * 2), bool)
        q[:m.shape[0], :m.shape[1]] = m
        c = dome(q.reshape(a, 2, b, 2).mean((1, 3)) > 0.5, sweeps) if q.any() else np.zeros((a, b))
        u = np.repeat(np.repeat(c, 2, 0), 2, 1)[:m.shape[0], :m.shape[1]] * 1.0
        k = max(m.sum(1).max(), m.sum(0).max()) ** 2 / 8.0
        u = u * k
    else:
        u = np.zeros(m.shape)
    u = np.pad(u * m, 1)
    M = np.pad(m, 1)
    i, j = np.indices(M.shape)
    red = ((i + j) % 2 == 0) & M
    blk = ((i + j) % 2 == 1) & M
    w = 1.75
    for _ in range(sweeps):
        for part in (red, blk):
            s = np.zeros_like(u)
            s[1:-1, 1:-1] = (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:] + 1.0) * 0.25
            u = np.where(part, u + w * (s - u), u)
    u = np.maximum(u[1:-1, 1:-1], 0)
    return u / max(u.max(), 1e-9)


def march(X, Z, D):
    """Cuts the grid along D = 0. Returns points, quads, triangles and the edge segments (index pairs); inside is D < 0."""
    nx, nz = X.shape
    ins = D < 0
    base = np.arange(nx * nz).reshape(nx, nz)
    P = [np.stack([X.ravel(), Z.ravel()], -1)]
    n = nx * nz

    def cross(a, b):
        t = np.clip(D[a] / np.where(np.abs(D[a] - D[b]) < 1e-12, 1e-12, D[a] - D[b]), 0.02, 0.98)
        return np.stack([X[a] + t * (X[b] - X[a]), Z[a] + t * (Z[b] - Z[a])], -1)
    eh = np.full((nx, nz), -1)      # between (i, j) and (i + 1, j)
    i, j = np.nonzero(ins[:-1] != ins[1:])
    eh[i, j] = n + np.arange(len(i))
    P.append(cross((i, j), (i + 1, j)))
    n += len(i)
    ev = np.full((nx, nz), -1)      # between (i, j) and (i, j + 1)
    i, j = np.nonzero(ins[:, :-1] != ins[:, 1:])
    ev[i, j] = n + np.arange(len(i))
    P.append(cross((i, j), (i, j + 1)))
    c = [base[:-1, :-1], base[1:, :-1], base[1:, 1:], base[:-1, 1:]]
    e = [eh[:-1, :-1], ev[1:, :-1], eh[:-1, 1:], ev[:-1, :-1]]      # bottom, right, top, left
    code = sum(ins.ravel()[c[k]].astype(int) << k for k in range(4))
    quads = [np.stack([c[k][code == 15] for k in range(4)], -1)]
    tris, segs = [], []
    T = {1: ["c0 e0 e3"], 2: ["c1 e1 e0"], 4: ["c2 e2 e1"], 8: ["c3 e3 e2"], 3: ["c0 c1 e1", "c0 e1 e3"], 6: ["c1 c2 e2", "c1 e2 e0"], 12: ["c2 c3 e3", "c2 e3 e1"],
         9: ["c3 c0 e0", "c3 e0 e2"], 7: ["c0 c1 c2", "c0 c2 e2", "c0 e2 e3"], 14: ["c1 c2 c3", "c1 c3 e3", "c1 e3 e0"], 13: ["c2 c3 c0", "c2 c0 e0", "c2 e0 e1"],
         11: ["c3 c0 c1", "c3 c1 e1", "c3 e1 e2"], 5: ["c0 e0 e3", "c2 e2 e1"], 10: ["c1 e1 e0", "c3 e3 e2"]}
    S = {1: ["e0 e3"], 2: ["e1 e0"], 4: ["e2 e1"], 8: ["e3 e2"], 3: ["e1 e3"], 6: ["e2 e0"], 12: ["e3 e1"], 9: ["e0 e2"], 7: ["e2 e3"], 14: ["e3 e0"], 13: ["e0 e1"], 11: ["e1 e2"],
         5: ["e0 e3", "e2 e1"], 10: ["e1 e0", "e3 e2"]}
    get = lambda tok, m: (c if tok[0] == "c" else e)[int(tok[1])][m]
    for k in T:
        m = code == k
        if m.any():
            tris += [np.stack([get(t, m) for t in q.split()], -1) for q in T[k]]
            segs += [np.stack([get(t, m) for t in q.split()], -1) for q in S[k]]
    z3, z2 = np.zeros((0, 3), int), np.zeros((0, 2), int)
    return np.concatenate(P), np.concatenate(quads), np.concatenate(tris) if tris else z3, np.concatenate(segs) if segs else z2


def sheet(name, shape, height, mat, off=0.0, step=0.0125, y=0.0, back=0.02, attrs=None, uv_rot=0.0, uv_off=(0, 0), dist=None):
    """The front of a piece of cloth whose outline is `shape` grown by `off`. height(x, z, d, s, dome) -> how far it comes
    towards us; d is the distance from its own edge, s the place along the edge. back: thickness of the rim.
    dist: another distance function instead of the shape's own (negative inside), for cut-outs."""
    # straight edges fall half way between two rows of the grid: no slivers
    lo, hi = shape.lo - off, shape.hi + off
    m = np.maximum(np.ceil((hi - lo) / step), 4).astype(int)
    st = (hi - lo) / m
    nx, nz = int(m[0]) + 5, int(m[1]) + 5
    X, Z = np.meshgrid(lo[0] + (np.arange(nx) - 2.5) * st[0], lo[1] + (np.arange(nz) - 2.5) * st[1], indexing="ij")
    D, S = shape(X, Z, arc=True)
    D = (dist(X.ravel(), Z.ravel(), D) if dist else D - off)
    P, quads, tris, seg = march(X, Z, D.reshape(nx, nz))
    ng = nx * nz
    ext = len(P) - ng
    dm = np.concatenate([dome((D < 0).reshape(nx, nz)).ravel(), np.zeros(ext)])
    d = np.concatenate([np.maximum(-D, 0), np.zeros(ext)])
    S = np.concatenate([S, np.zeros(ext)])
    x, z = P[:, 0], P[:, 1]
    h = height(x, z, d, S, dm)
    h[ng:] = 0
    V = np.stack([x, y - back - h, z], -1)
    c, s_ = math.cos(math.radians(uv_rot)), math.sin(math.radians(uv_rot))
    uv = np.stack([x * c - z * s_ + uv_off[0], x * s_ + z * c + uv_off[1]], -1)
    used = np.unique(np.concatenate([quads.ravel(), tris.ravel()]))
    re = np.full(len(V), -1)
    re[used] = np.arange(len(used))
    quads, tris, seg = re[quads], re[tris], re[seg]
    V, uv = V[used], uv[used]
    n = len(V)
    W = V.copy()
    W[:, 1] = y + back
    Q = np.concatenate([quads, np.stack([seg[:, 1], seg[:, 0], seg[:, 0] + n, seg[:, 1] + n], -1), quads[:, ::-1] + n])
    T = np.concatenate([tris, tris[:, ::-1] + n])
    at = {"rnd": np.zeros(2 * n)}
    for k, f in (attrs or {}).items():
        v = np.asarray(f(V[:, 0], V[:, 2]))
        at[k] = np.concatenate([v, v])
    return mesh(name, np.concatenate([V, W]), Q, T, mat=mat, uv=np.concatenate([uv, uv]), attrs=at)


def edge(d, w):
    """Quarter circle: 0 at the rim, 1 from distance w on."""
    t = np.clip(d / w, 0, 1)
    return np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))


def stuffed(name, shape, depth, mat, w=0.16, pucker=0.012, freq=7.0, seed=0, plain=0.55, wob=0.10, **kw):
    """Cushion in the form of the shape. w: width of the rounded shoulder, plain: how much of the height the whole area has
    (the rest is the swelling towards the middle), pucker: little valleys that run in from the seam."""
    def h(x, z, d, s, dm):
        a = depth * edge(d, w) * (plain + (1 - plain) * np.sqrt(dm))
        if wob:
            a = a * (1 + wob * fbm(np.stack([x, z], -1), 1.7, seed))
        if pucker:
            r = vnoise(s * freq, 1.0, seed + 3) * 0.6 + vnoise(s * freq * 2.3, 1.0, seed + 4) * 0.4
            a = a - pucker * (0.5 + 0.5 * r) * np.exp(-((d - 0.5 * w) / (0.55 * w)) ** 2) * edge(d, w * 0.5)
        return np.maximum(a, 0)
    return sheet(name, shape, h, mat, **kw)


def cut(name, shape, mat, off=0.0, thick=0.05, round_=0.03, y=0.0, wob=0.006, seed=0, **kw):
    """Flat piece cut out of felt: a soft edge and a barely uneven surface."""
    def h(x, z, d, s, dm):
        return thick * edge(d, round_) + wob * (fbm(np.stack([x, z], -1), 2.2, seed) + 0.6)
    return sheet(name, shape, h, mat, off=off, y=y, **kw)


def patch(name, shapes, mat, off=0.085, thick=0.05, y=0.10, seed=0, step=0.0125):
    """One piece of felt behind several shapes, `off` larger than they are (they may overlap)."""
    allc = Shape([c for s in shapes for c in s.c])

    def d(x, z, _):
        return np.min([s(x, z) for s in shapes], 0) - off
    return sheet(name, allc, lambda x, z, dd, s, dm: thick * edge(dd, 0.03) + 0.006 * (fbm(np.stack([x, z], -1), 2.2, seed) + 0.6), mat, off=off, y=y, step=step, dist=d)


def soap(name, shape, depth, mat, rim=0.07, pucker=0.008, freq=7.0, seed=0, wob=0.06, **kw):
    """Stuffed so full that there is no flat part: the height is that of a soap film. Never any ridges."""
    def h(x, z, d, s, dm):
        a = depth * np.sqrt(dm) * (0.35 + 0.65 * edge(d, rim)) * (1 + wob * fbm(np.stack([x, z], -1), 1.7, seed))
        return np.maximum(a - pucker * (0.5 + 0.5 * vnoise(s * freq, 1.0, seed + 3)) * np.exp(-((d - 0.06) / 0.07) ** 2), 0)
    return sheet(name, shape, h, mat, **kw)


def cord(shape, r, mat, y=0.0, off=0.0, plies=3, pitch=6.0, which=None, fz=None):
    """Twisted piping round every outline."""
    out = []
    for i, c in enumerate(shape.c):
        if which is not None and i not in which:
            continue
        p = dense(c, r * 0.5)
        if off:
            t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
            t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
            n = np.stack([t[:, 1], -t[:, 0]], -1)
            if shape(*(p[:1] + n[:1] * 1e-3).T)[0] < 0:
                n = -n
            p = p + n * off
        # soften the corners so that the cord can follow
        k = max(1, int(1.2 * r / (r * 0.5)))
        for _ in range(3):
            p = (np.roll(p, k, 0) + 2 * p + np.roll(p, -k, 0)) / 4
        o = yarn("cord", np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], -1), r, mat, plies=plies, pitch=r * pitch, closed=True, seg=10)
        if fz:
            fuzz(o, fz, per_tile2=260, length=r * 0.9, r=0.0016, lay=0.9)
        out.append(o)
    return out


def running(shape, inset, mat, r=0.022, dash=0.15, gap=0.09, y=-0.05, seed=0, which=None, surface=None, lift=1.0):
    """Running stitches parallel to the outline, `inset` inside it. surface(x, z) -> y of the cloth."""
    rng = np.random.default_rng(seed)
    s = Soup()
    k = 0
    for i, c in enumerate(shape.c):
        if which is not None and i not in which:
            continue
        p = dense(c, 0.01)
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        n = np.stack([t[:, 1], -t[:, 0]], -1)
        if shape(*(p[:1] + n[:1] * 1e-3).T)[0] > 0:
            n = -n
        q = p + n * inset
        ok = np.abs(-shape(q[:, 0], q[:, 1]) - inset) < 0.12 * abs(inset) + 0.004
        for run in _runs(ok):
            a = q[run]
            L = length(np.c_[a, a[:, :1] * 0])
            m = int(round(L / (dash + gap)))
            if m < 1:
                continue
            f = L / m
            sl = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
            for j in range(m):
                u0, u1 = j * f + gap / 2 * f / (dash + gap), (j + 1) * f - gap / 2 * f / (dash + gap)
                u = np.linspace(u0, u1, 9)
                x, z = np.interp(u, sl, a[:, 0]), np.interp(u, sl, a[:, 1])
                jx, jz = rng.normal(0, r * 0.22, 2)
                yy = surface(x, z) if surface else np.full(9, y)
                hgt = np.sin(np.pi * np.linspace(0, 1, 9)) ** 0.45 * (lift + 1.0) * r - 1.0 * r
                s.tube(np.stack([x + jx * np.linspace(-1, 1, 9), yy - hgt, z + jz * np.linspace(-1, 1, 9)], -1), r, 10, attr=rng.uniform(-0.05, 0.05))
                k += 1
    return s.done("stitches", mat) if k else None


def _runs(ok):
    """Index lists of the connected stretches of a closed boolean ring."""
    n = len(ok)
    if ok.all():
        return [np.r_[np.arange(n), 0]]
    if not ok.any():
        return []
    st = np.flatnonzero(~ok)[0]
    o = np.roll(ok, -st)
    out, i = [], 0
    while i < n:
        if o[i]:
            j = i
            while j < n and o[j]:
                j += 1
            if j - i > 3:
                out.append((np.arange(i, j) + st) % n)
            i = j
        else:
            i += 1
    return out


# ------------------------------------------------------------------------------------------------ cloth and thread

def sateen(name, col, rough=0.42, weave=44, bump=0.22, sheen=0.4, glow=0.0):
    """Tightly woven sateen with soft broad highlights: numerals and letters."""
    g = G(name)
    c = g.uv()
    w = g.n("SeparateColor", g.image(weave_tex(), "weave16", g.map(c, weave / 16.0), data=True)).outputs[0]
    t = g.mul(g.mad(w, 0.18, 0.88), g.mad(g.noise(3.0, 3, 0.6, dist=0.4), 0.12, 0.94))
    base = g.mix(1.0, (*col, 1), g.n("CombineColor", t, t, t).outputs[0], "MULTIPLY")
    nrm = g.bump(w, bump, 0.012, g.bump(g.noise(3.2, 4, 0.55, dist=0.8), 0.05, 0.12))
    return g.finish(g.pbr(Base_Color=base, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=0.35, Sheen_Tint=(1, 0.95, 0.85), Subsurface_Weight=0.12,
                          Subsurface_Radius=(1.0, 0.6, 0.3), Subsurface_Scale=0.06, Normal=nrm, Specular_IOR_Level=0.45, Emission_Color=tuple(col), Emission_Strength=glow))


def quilting(name, col=None, weave=30, bump=0.4, sheen=0.25, glow=0.0, glow_col=None, wrinkle=0.10, twill=False, attr=None, mottled=0.08):
    """The cotton the hills are made of. glow: light behind the cloth (things that are awake)."""
    g = G(name)
    c = g.uv()
    if twill:
        s = g.n("SeparateXYZ", g.map(c, weave / 2.0, rot=(0, 0, math.radians(38))))
        w = g.math("ABSOLUTE", g.mad(g.math("FRACT", s.outputs[0]), 2.0, -1.0))
        f = g.n("SeparateColor", g.image(weave_tex(), "weave16", g.map(c, weave / 16.0), data=True)).outputs[0]
        w = g.add(g.mul(w, 0.75), g.mul(f, 0.25))
    else:
        w = g.n("SeparateColor", g.image(weave_tex(), "weave16", g.map(c, weave / 16.0), data=True)).outputs[0]
    t = g.mul(g.mad(w, 0.26, 0.80), g.mad(g.noise(3.0, 3, 0.6, dist=0.4), 2 * mottled, 1 - mottled))
    b = g.attr(attr).outputs["Color"] if attr else (*col, 1)
    base = g.mix(1.0, b, g.n("CombineColor", t, t, t).outputs[0], "MULTIPLY")
    nrm = g.bump(g.noise(3.2, 4, 0.55, dist=0.8), wrinkle, 0.12) if wrinkle else None
    nrm = g.bump(g.add(w, g.mul(g.noise(34, 2, 0.6), 0.3)), bump, 0.018, nrm)
    return g.finish(g.pbr(Base_Color=base, Roughness=0.82, Sheen_Weight=sheen, Sheen_Roughness=0.45, Sheen_Tint=(1, 0.97, 0.94), Subsurface_Weight=0.10,
                          Subsurface_Radius=(1.0, 0.7, 0.5), Subsurface_Scale=0.05, Normal=nrm, Specular_IOR_Level=0.25,
                          Emission_Color=tuple(glow_col or col or (1, 1, 1)), Emission_Strength=glow))


def plush(name, col, var=0.03, bump=0.30, sheen=0.5, glow=0.0):
    """Felt that is a little lighter than its light: for things that have to be seen first."""
    g = G(name)
    o = g.obj()
    n2, n3 = g.noise(30, 4, 0.72, o, 1.6), g.noise(95, 2, 0.6, g.map(o, (1, 0.35, 1), rot=(0.3, 0.6, 0.9)), 2.2)
    f = g.add(g.mul(g.noise(2.6, 3, 0.6, o, 0.5), 0.45), g.add(g.mul(n2, 0.35), g.mul(n3, 0.35)))
    c = np.array(col)
    base = g.mix(g.smooth(f, 0.36, 0.80), tuple(c * (1 - 2.2 * var)), tuple(np.minimum(c * (1 + 1.6 * var), 1)))
    nrm = g.bump(g.add(n2, g.mul(n3, 0.8)), bump, 0.03)
    return g.finish(g.pbr(Base_Color=base, Roughness=0.95, Sheen_Weight=sheen, Sheen_Roughness=0.5, Sheen_Tint=(1, 0.97, 0.94), Subsurface_Weight=0.06,
                          Subsurface_Radius=(1.0, 0.75, 0.6), Subsurface_Scale=0.04, Normal=nrm, Specular_IOR_Level=0.15, Emission_Color=tuple(col), Emission_Strength=glow))


def bentwood(name, col, gloss=0.4):
    """Wood whose grain follows u (bent hoops). UV in tiles."""
    g = G(name)
    m = g.map(g.uv(), (0.55, 7.0, 1))
    n = g.noise(2.0, 3, 0.55, m, 0.5)
    r = g.smooth(g.math("ABSOLUTE", g.mad(g.math("FRACT", g.mul(n, 6.0)), 2, -1)), 0.0, 1.0)
    f = g.noise(9.0, 3, 0.65, g.map(g.uv(), (0.9, 26.0, 1)))
    c = np.array(col)
    base = g.mix(g.mul(r, 0.40), tuple(c), tuple(c * np.array([0.66, 0.55, 0.46])))
    base = g.mix(g.mul(g.smooth(f, 0.5, 0.8), 0.35), base, tuple(c * np.array([0.5, 0.4, 0.33])))
    return g.finish(g.pbr(Base_Color=base, Roughness=0.5, Coat_Weight=gloss, Coat_Roughness=0.22, Normal=g.bump(g.add(g.mul(r, 0.2), f), 0.18, 0.010),
                          Specular_IOR_Level=0.4))


def thread(name, col, shine=0.35, var=0.05):
    """Embroidery thread: silky, each strand its own shade."""
    g = G(name)
    t = g.mad(g.attr("rnd").outputs["Fac"], 1.0, 1.0)
    base = g.mix(1.0, (*col, 1), g.n("CombineColor", t, t, t).outputs[0], "MULTIPLY")
    nrm = g.bump(g.noise(3.0, 2, 0.6, g.map(g.uv(), (18, 4, 1), rot=(0, 0, 0.5))), 0.3, 0.006)
    return g.finish(g.pbr(Base_Color=base, Roughness=0.45, Sheen_Weight=0.4, Sheen_Roughness=0.35, Specular_IOR_Level=0.3 + shine * 0.5, Normal=nrm,
                          Subsurface_Weight=0.06, Subsurface_Radius=(1.0, 0.7, 0.5), Subsurface_Scale=0.02))


def satin(shape, mat, r=0.017, angle=0.0, height=0.05, y=0.0, seed=0, longest=0.75, name="satin", soup=None, over=0.012):
    """Satin stitch: the shape is filled with threads lying side by side, all in the direction `angle`, padded in the middle."""
    rng = np.random.default_rng(seed)
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    a = np.stack([shape.a[:, 0] * c + shape.a[:, 1] * s, -shape.a[:, 0] * s + shape.a[:, 1] * c], -1)
    b = np.stack([shape.b[:, 0] * c + shape.b[:, 1] * s, -shape.b[:, 0] * s + shape.b[:, 1] * c], -1)
    so = soup or Soup()
    pitch = r * 1.75
    v = a[:, 1].min() + pitch * 0.5
    k = 0
    while v < a[:, 1].max():
        m = (a[:, 1] <= v) != (b[:, 1] <= v)
        xs = np.sort(a[m, 0] + (v - a[m, 1]) / (b[m, 1] - a[m, 1]) * (b[m, 0] - a[m, 0]))
        for x0, x1 in zip(xs[::2], xs[1::2]):
            L = x1 - x0
            if L < r:
                continue
            parts = max(1, int(math.ceil(L / longest)))
            cuts = np.linspace(x0, x1, parts + 1)
            if parts > 1:
                cuts[1:-1] += (0.5 if k % 2 else -0.5) * L / parts * 0.45 + rng.normal(0, 0.02, parts - 1)
            for q0, q1 in zip(cuts[:-1], cuts[1:]):
                q0, q1 = q0 - over + rng.normal(0, r * 0.25), q1 + over + rng.normal(0, r * 0.25)
                t = np.linspace(0, 1, 11)
                hh = height * min(1.0, ((q1 - q0) / 0.30) ** 0.5) * np.sin(np.pi * t) ** 0.5 + r * np.sin(np.pi * t) ** 0.3
                u = q0 + (q1 - q0) * t
                vv = v + rng.normal(0, r * 0.10)
                so.tube(np.stack([u * c - vv * s, y - hh + r, u * s + vv * c], -1), r, 8, attr=rng.uniform(-0.07, 0.07))
        v += pitch
        k += 1
    return None if soup else so.done(name, mat)


def merrow(R, tube_r, mat, r=0.020, y=0.0, cx=0.0, cz=0.0, slant=1.6, path=None):
    """Overlocked edge as on a merit badge: thread wound round a ring (or round any closed path)."""
    p = ring_xz(R, cx, cz) if path is None else path
    L = length(p, True)
    n = int(L / (r * 1.75))
    per = 12
    t = np.linspace(0, n, n * per, endpoint=False)
    T, N, B = frames(p, True, up=(0, 1, 0))
    i = (t / n + slant * r * np.sin(2 * math.pi * t) / L) % 1.0 * len(p)
    f = lambda A: np.stack([np.interp(i, np.arange(len(p) + 1), np.r_[A[:, k], A[0, k]]) for k in range(3)], -1)
    a = 2 * math.pi * t
    rng = np.random.default_rng(3)
    jit = np.interp(t, np.arange(n + 1), rng.normal(0, 0.06, n + 1))
    q = f(p) + f(N) * (tube_r * (1 + jit) * np.cos(a))[:, None] + f(B) * (tube_r * (1 + jit) * np.sin(a))[:, None]
    s = Soup()
    k = per * 8
    for j in range(0, len(q), k):
        s.tube(np.take(q, np.arange(j, j + k + 1), axis=0, mode="wrap"), r, 8, caps=False, attr=rng.uniform(-0.04, 0.04))
    o = s.done("merrow", mat)
    o.location.y = y
    return o


def ring_xz(R, cx=0.0, cz=0.0, n=240):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([cx + R * np.cos(t), np.zeros(n), cz + R * np.sin(t)], -1)


# ------------------------------------------------------------------------------------------------ photographing

def snap(name, w, h, left=None, bottom=None, pitch=0.0, spp=48, scale=1.0, tone=None, tiles=(False, False), note=None, ss=1, folder=None):
    """Renders the frame [left, left + w] x [bottom, bottom + h] (tiles) to parts/<name>.png and notes where its origin is."""
    left = -w / 2 if left is None else left
    bottom = -h / 2 if bottom is None else bottom
    W, H = int(round(w * PPT * scale)), int(round(h * PPT * scale))
    studio.camera(W, H, pitch, left, bottom, w * PPT / W)
    raw = studio.render(name, W, H, spp, ss / studio.SS)
    develop.finish(raw, os.path.join(folder or PARTS, name + ".png"), W, H, tiles, **(tone or {}))
    remember({name: {"px": [W, H], "tiles": [round(W / PPT / scale, 4), round(H / PPT / scale, 4)], "origin": [round(-left / w, 4), round(-bottom / h, 4)], **(note or {})}}, folder)


class Tray:
    """Many small pieces in one photograph. cell(name, w, h, build) puts what build() makes into its own frame; shoot() takes
    the picture once and cuts it up. left, bottom: where the origin of the piece sits in its frame."""

    def __init__(self, pitch=0.0, gap=0.5, width=14.0, folder=None):
        self.pitch, self.gap, self.width, self.folder = pitch, gap, width, folder
        self.x = self.z = self.row = 0.0
        self.cells = []

    def cell(self, name, w, h, build, left=None, bottom=None, note=None, tone=None):
        q = lambda v: round(v * PPT) / PPT
        w, h = q(w), q(h)
        left = q(-w / 2 if left is None else left)
        bottom = q(-h / 2 if bottom is None else bottom)
        if self.x and self.x + w > self.width:
            self.x, self.z, self.row = 0.0, self.z + q(self.row + self.gap), 0.0
        before = set(bpy.context.scene.objects)
        build()
        new = [o for o in bpy.context.scene.objects if o not in before]
        up = 1 / math.cos(math.radians(self.pitch))
        group(new, loc=(self.x - left, 0, (self.z - bottom) * up))
        self.cells.append((name, self.x, self.z, w, h, left, bottom, note, tone))
        self.x += q(w + self.gap)
        self.row = max(self.row, h)

    def shoot(self, name, spp=48, ss=1):
        W = max(c[1] + c[3] for c in self.cells)
        H = max(c[2] + c[4] for c in self.cells)
        wp, hp = int(round(W * PPT)), int(round(H * PPT))
        wp, hp = wp + wp % 2, hp + hp % 2
        studio.camera(wp, hp, self.pitch, 0.0, 0.0, 1.0)
        old = os.path.join(WORK, "raw", name + ".npy")
        raw = np.load(old) if os.environ.get("RECUT") and os.path.exists(old) else studio.render(name, wp, hp, spp, ss / studio.SS)      # RECUT=1: only cut the last picture again
        r = raw.shape[0] // hp
        meta = {}
        for n, x, z, w, h, left, bottom, note, tone in self.cells:
            a, b, cw, ch = int(round(x * PPT)), int(round((hp / PPT - z - h) * PPT)), int(round(w * PPT)), int(round(h * PPT))
            develop.finish(raw[b * r:(b + ch) * r, a * r:(a + cw) * r], os.path.join(self.folder or PARTS, n + ".png"), cw, ch, (False, False), **(tone or {}))
            meta[n] = {"px": [cw, ch], "tiles": [w, h], "origin": [-left / w, -bottom / h], **(note or {})}
        remember(meta, self.folder)


def remember(meta, folder=None):
    p = os.path.join(folder or PARTS, "parts.json")
    d = json.load(open(p)) if os.path.exists(p) else {}
    d.update(meta)
    tmp = p + f".{os.getpid()}"
    json.dump(d, open(tmp, "w"), indent=1, sort_keys=True)
    os.replace(tmp, p)


def stage(front=0.5, ground=False, seed=7, **kw):
    """Empty studio with the light on."""
    np.random.seed(seed)
    studio.reset()
    mats.G.loop, mats.G.dust = None, 0.0
    studio.light(front=front, ground=ground, **kw)


TODO = {}
FINE = [False]


def part(fn):
    TODO[fn.__name__] = fn
    return fn


def shoot(t, name, spp=48):
    t.shoot(name, spp=spp, ss=2 if FINE[0] else 1)


def safe(ch):
    return {".": "dot", "+": "plus", "–": "minus", ":": "colon", "!": "oi", "¡": "io"}.get(ch, ch)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return [x for x in a if not x.startswith("--")], {x for x in a if x.startswith("--")}
