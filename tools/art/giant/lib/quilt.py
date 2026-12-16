"""Patchwork computed on a flat sheet: fields (crooked pieces), prints, stuffing, puckers, stitches.

Sheet coordinates (s, t) are in world units. Nothing here knows about Blender."""
import math
import numpy as np
from .sdf import Noise, smoothstep

F = np.float32

# the palettes of courses I to V (docs/DESIGN.md), a few lighter neighbours added so that fields stand apart
NUMB = [
    ['#2E3A6B', '#40508A', '#55508C', '#6F79B4', '#3A5C8E'],
    ['#23486B', '#2F6A7D', '#4C5F92', '#5F93A3', '#3B4E86'],
    ['#3D2F6B', '#5A3F86', '#2F4E86', '#7C62A6', '#4A5FA0'],
    ['#1F4A57', '#2C6B68', '#3E5A7C', '#5C9491', '#4D6FA0'],
    ['#33375E', '#4A4478', '#6A4A7E', '#8A78B4', '#48609A'],
]
AWAKE = [
    ['#F6B45C', '#F3C98B', '#E98F5A', '#FBDDA6', '#F2A565'],
    ['#F2C14E', '#F7DDA4', '#E6A15A', '#FCE9C0', '#EFB066'],
    ['#F9A56B', '#F6D08A', '#E8845C', '#FBE2B4', '#F4BC72'],
    ['#F4B77B', '#F9E0B0', '#E7926A', '#FDEBC8', '#F0C06A'],
    ['#FFC56E', '#FFE3AE', '#F09A62', '#FFEFCF', '#F7B27A'],
]


def hex3(c):
    c = np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ------------------------------------------------------------------ pieces
def split(poly, p, n):
    """Cut a convex polygon by the line through p with normal n."""
    a, b = [], []
    d = (poly - p) @ n
    m = len(poly)
    for i in range(m):
        j = (i + 1) % m
        (a if d[i] >= 0 else b).append(poly[i])
        if d[i] * d[j] < 0:
            q = poly[i] + (poly[j] - poly[i]) * d[i] / (d[i] - d[j])
            a.append(q)
            b.append(q)
    return np.array(a), np.array(b)


def pieces(W, H, rng, small=3.4, big=6.6, longest=3.3, slant=.16, pinned=()):
    """Cut the sheet W x H into crooked fields."""
    todo = [np.array([[0, 0], [W, 0], [W, H], [0, H]], float)]
    for x in pinned:                                   # seams that must exist
        nxt = []
        for q in todo:
            if q[:, 0].min() < x - .5 and q[:, 0].max() > x + .5:
                nxt += list(split(q, np.array([x, 0]), np.array([1., 0])))
            else:
                nxt.append(q)
        todo = nxt
    out = []
    while todo:
        q = todo.pop()
        lo, hi = q.min(0), q.max(0)
        w, h = hi - lo
        x, y = q[:, 0], q[:, 1]
        area = .5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
        if (area < big and max(w, h) < longest and (area < small * 1.6 or rng.random() < .55)) or area < small:
            out.append(q)
            continue
        along = 0 if w > h * rng.uniform(.8, 1.15) else 1
        n = np.array([1., 0]) if along == 0 else np.array([0, 1.])
        n = n + n[::-1] * rng.uniform(-slant, slant)
        n /= np.linalg.norm(n)
        c = q.mean(0)
        c = c + (hi - lo) * rng.uniform(-.13, .13, 2)
        a, b = split(q, c, n)
        if len(a) < 3 or len(b) < 3:
            out.append(q)
            continue
        todo += [a, b]
    return out


# ------------------------------------------------------------------ prints: a, b in units, returns coverage 0..1
def _aa(d, w):
    return np.clip(.5 - d / w, 0, 1)


def _cell(a, b, p, shift=True):
    j = np.floor(b / p)
    a = a + (j % 2) * p * .5 if shift else a
    i = np.floor(a / p)
    return a - (i + .5) * p, b - (j + .5) * p, i, j


def print_thin(a, b, w):
    p = .30
    return _aa(np.abs((a / p) % 1 - .5) * p - .045, w)


def print_broad(a, b, w):
    p = .74
    x = np.abs((a / p) % 1 - .5) * p
    return np.maximum(_aa(x - .17, w), .75 * _aa(np.abs(x - .285) - .02, w))


def print_gingham(a, b, w):
    p = .46
    f = lambda x: _aa(np.abs((x / p) % 1 - .5) * p - p / 4, w)
    return .5 * f(a) + .5 * f(b)


def print_dots(a, b, w, p=.66, r=.17):
    x, y, _, _ = _cell(a, b, p)
    return _aa(np.hypot(x, y) - r, w)


def print_smalldots(a, b, w):
    return print_dots(a, b, w, .36, .072)


def print_flowers(a, b, w):
    x, y, i, j = _cell(a, b, .78)
    th = np.arctan2(y, x) + (i * 1.7 + j * 2.3)
    r = np.hypot(x, y)
    pet = _aa(r - (.125 + .065 * np.cos(5 * th)), w)
    return np.clip(pet - 1.0 * _aa(r - .052, w), 0, 1)


def print_crosses(a, b, w):
    x, y, _, _ = _cell(a, b, .56)
    x, y = np.abs(x), np.abs(y)
    return np.maximum(_aa(np.maximum(x - .13, y - .038), w), _aa(np.maximum(y - .13, x - .038), w))


def print_chevron(a, b, w):
    p = .44
    z = b + np.abs((a / .62) % 1 - .5) * .62
    return _aa(np.abs((z / p) % 1 - .5) * p * .75 - .075, w)


def print_leaves(a, b, w):
    x, y, i, j = _cell(a, b, .74)
    t = np.where((i + j) % 2 == 0, .7, -.7)
    u, v = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t)
    d = np.maximum(np.hypot(u, v - .17), np.hypot(u, v + .17)) - .27
    return np.clip(_aa(d, w) - .8 * _aa(np.maximum(np.abs(v) - .014, np.abs(u) - .2), w), 0, 1)


def print_plaid(a, b, w):
    def f(x, p, o, h):
        return _aa(np.abs(((x + o) / p) % 1 - .5) * p - h, w)
    return np.clip(.42 * f(a, .95, 0, .17) + .42 * f(b, .95, 0, .17) + .5 * f(a, .95, .42, .022) + .5 * f(b, .95, .42, .022), 0, 1)


def print_stars(a, b, w):
    x, y, i, j = _cell(a, b, .80)
    th = np.arctan2(y, x) + i * 2.1 + j
    s = (th / (2 * np.pi / 5)) % 1 - .5
    r = np.hypot(x, y)
    return _aa(r - (.075 + .12 * (1 - 2 * np.abs(s))), w)


def print_waves(a, b, w):
    p = .40
    z = b + .075 * np.sin(a * 2 * np.pi / .7)
    return _aa(np.abs((z / p) % 1 - .5) * p - .05, w)


PRINTS = [print_thin, print_broad, print_gingham, print_dots, print_smalldots, print_flowers, print_crosses, print_chevron,
          print_leaves, print_plaid, print_stars, print_waves]


# ------------------------------------------------------------------ the sheet
class Sheet:
    """W x H units at ppu pixels per unit. zone(s, t) -> palette number (float, 0..4) for a patch centre."""

    def __init__(self, W, H, ppu=96, seed=5, zone=lambda s, t: 0, stuffing=.30, border=0.0, pinned=(), **cut):
        rng = np.random.default_rng(seed)
        self.W, self.H, self.ppu = W, H, ppu
        self.polys = pieces(W - border, H, rng, pinned=pinned, **cut)
        self.border = len(self.polys) if border else -1                 # one long plain strip along the upper hem
        if border:
            self.polys.append(np.array([[W - border, 0], [W, 0], [W, H], [W - border, H]], float))
        nx, ny = int(round(W * ppu)), int(round(H * ppu))
        self.nx, self.ny = nx, ny
        s = ((np.arange(nx) + .5) / ppu).astype(F)
        t = ((np.arange(ny) + .5) / ppu).astype(F)
        S, T = np.meshgrid(s, t, indexing='ij')
        n1, n2 = Noise(seed + 1), Noise(seed + 2)
        # seams are sewn by hand: bend the plane a little
        edge = np.minimum(np.minimum(S, W - S), np.minimum(T, H - T))
        ease = smoothstep(0, 1.0, edge)
        self.warp = lambda a, b: (.16 * n1(a, b, 0, f=.55) + .03 * n1(a, b, 4, f=2.0), .16 * n2(a, b, 0, f=.55) + .03 * n2(a, b, 4, f=2.0))
        wx, wy = self.warp(S, T)
        X, Y = S + wx * ease, T + wy * ease
        N = len(self.polys)
        pid = np.zeros((nx, ny), np.int16)
        dist = np.full((nx, ny), -1e3, F)             # to the nearest seam
        soft = np.zeros((nx, ny), F)                  # the same without creases in the corners
        along = np.zeros((nx, ny), F)
        pat = np.zeros((nx, ny), F)
        corner = np.zeros((nx, ny), F)                # 0 on the diagonals, where the nearest seam changes
        self.seams = []
        aa = 1.6 / ppu
        last = [-1, -1]
        self.info = []
        for k, q in enumerate(self.polys):
            lo, hi = q.min(0) - .3, q.max(0) + .3
            a = slice(max(0, int(lo[0] * ppu)), min(nx, int(hi[0] * ppu) + 1))
            b = slice(max(0, int(lo[1] * ppu)), min(ny, int(hi[1] * ppu) + 1))
            x, y = X[a, b], Y[a, b]
            c = q.mean(0)
            m = len(q)
            d = np.full(x.shape, 1e3, F)
            d2 = np.full(x.shape, 1e3, F)
            inv = np.zeros(x.shape, F)
            al = np.zeros(x.shape, F)
            longest = (0, 0)
            for i in range(m):
                p0, p1 = q[i], q[(i + 1) % m]
                e = p1 - p0
                L = np.hypot(*e)
                if L < .05:
                    continue
                e = e / L
                nrm = np.array([-e[1], e[0]])
                if (c - p0) @ nrm < 0:
                    nrm = -nrm
                di = (x - F(p0[0])) * F(nrm[0]) + (y - F(p0[1])) * F(nrm[1])
                ai = (x - F(p0[0])) * F(e[0]) + (y - F(p0[1])) * F(e[1]) + F(37 * k + 11 * i)
                al = np.where(di < d, ai, al)
                d2 = np.minimum(d2, np.maximum(d, di))
                d = np.minimum(d, di)
                inv += 1 / np.maximum(di, F(.004)) ** 3
                self.seams.append((k, p0, p1, nrm, L))
                if L > longest[0]:
                    longest = (L, math.atan2(e[1], e[0]))
            mine = d > dist[a, b]
            sd = np.where(d > 0, inv ** F(-1 / 3), 0)
            pid[a, b] = np.where(mine, k, pid[a, b])
            soft[a, b] = np.where(mine, sd, soft[a, b])
            along[a, b] = np.where(mine, al, along[a, b])
            corner[a, b] = np.where(mine, smoothstep(0, .22, d2 - d), corner[a, b])
            dist[a, b] = np.where(mine, d, dist[a, b])
            # print
            z = int(np.clip(round(zone(*c) + rng.normal(0, .33)), 0, 4))
            kind = int(rng.integers(len(PRINTS))) if rng.random() < .70 and k != self.border else -1
            while kind >= 0 and kind in last:
                kind = int(rng.integers(len(PRINTS)))
            last = [last[1], kind]
            turn = longest[1] + (math.pi / 4 if rng.random() < .15 else 0) + (math.pi / 2 if rng.random() < .4 else 0)
            col = int(rng.integers(5))
            near = [o for o in self.info if np.hypot(*(o['c'] - c)) < 3.2]
            for _ in range(12):
                if not any(o['z'] == z and o['col'] == col for o in near):
                    break
                col = int(rng.integers(5))
            # printed colour: something clearly lighter or darker from the same box
            col2 = int(rng.integers(5))
            while col2 == col:
                col2 = int(rng.integers(5))
            self.info.append(dict(c=c, z=z, kind=kind, turn=turn, col=col, col2=col2, shade=rng.uniform(.9, 1.1)))
            if kind < 0:
                pat[a, b] = np.where(mine, 0, pat[a, b])
            else:
                ca, sa = math.cos(turn), math.sin(turn)
                u, v = (x - c[0]) * F(ca) + (y - c[1]) * F(sa), -(x - c[0]) * F(sa) + (y - c[1]) * F(ca)
                g = PRINTS[kind](u, v, aa).astype(F)
                pat[a, b] = np.where(mine, g, pat[a, b])
        dist = np.maximum(dist, 0)
        self.pid, self.dist, self.pat, self.along = pid, dist, pat, along
        self.S, self.T = S, T
        self.X, self.Y = X, Y
        # stuffing
        r = np.clip(soft / F(.85), 0, 1)
        puff = np.sqrt(np.clip(1 - (1 - r) ** 2, 0, 1))
        big = Noise(seed + 3)
        h = stuffing * puff * (1 + .18 * big(S, T, pid * 7.0, f=.9))
        # puckers: little gathers square to the seam, strongest right next to it
        n3 = Noise(seed + 4)
        g = n3(along * 1.0, dist * .9, pid * 3.1, f=3.2) + .5 * n3(along, dist * .9, pid * 3.1 + 9, f=7.0)
        pk = np.exp(-dist / F(.42)) * (1 - np.exp(-dist / F(.035)))
        h = h + .085 * stuffing / .3 * pk * g * corner
        h = h + .022 * n3(S, T, 50 + pid * 5.0, f=1.7) * r
        # dent under the stitches
        h = h - .022 * np.exp(-((dist - F(.175)) / F(.045)) ** 2)
        self.height = h.astype(F)
        self.seam = np.exp(-(dist / F(.036)) ** 2).astype(F)
        leak = Noise(seed + 9)
        self.seam *= np.clip(.62 + .75 * leak(S, T, 0, f=.55) + .35 * leak(S, T, 5, f=2.2), .12, 1.25)      # light does not leak evenly
        self.open = (.45 + .55 * smoothstep(0, .30, dist)).astype(F)

    # ---------------------------------------------------------------- colours
    def albedo(self, pal, light=0.0, contrast=.75, border=None):
        """linear RGB image (nx, ny, 3)"""
        A = np.zeros((len(self.info), 3), F)
        B = np.zeros((len(self.info), 3), F)
        for k, o in enumerate(self.info):
            a, b = hex3(pal[o['z']][o['col']]) * o['shade'], hex3(pal[o['z']][o['col2']])
            la, lb = a @ [.21, .72, .07], b @ [.21, .72, .07]
            # make sure that the print shows: take the colour of the box that differs most
            if abs(math.log((la + .01) / (lb + .01))) < .40:
                box = [hex3(c) for c in pal[o['z']]]
                b = max(box, key=lambda c: abs(math.log((la + .01) / (c @ [.21, .72, .07] + .01))))
            A[k], B[k] = a, a + (b - a) * contrast
        if border and self.border >= 0:
            A[self.border] = B[self.border] = hex3(border)
        c = A[self.pid] + (B[self.pid] - A[self.pid]) * self.pat[..., None]
        n = Noise(77)
        worn = 1 + .07 * n(self.S, self.T, 0, f=1.3) + .05 * n(self.S, self.T, 3, f=4.0)
        return np.clip(c * worn[..., None].astype(F), 0, 1)

    def stitches(self, rng, off=.175, length=.27, gap=.17, skip=.06, where=None):
        """Sheet coordinates of both ends of every running stitch: (n, 2, 2)."""
        out = []
        for k, p0, p1, nrm, L in self.seams:
            e = (p1 - p0) / L
            mid = (p0 + p1) / 2
            on = [abs(mid[0]) < .02, abs(mid[0] - self.W) < .02, abs(mid[1]) < .02, abs(mid[1] - self.H) < .02]
            if any(on):
                continue
            n = int((L - 2 * off - .05) / (length + gap))
            if n < 1:
                continue
            pitch = (L - 2 * off) / n
            for i in range(n):
                if rng.random() < skip:
                    continue
                a = off + (i + .5) * pitch + rng.normal(0, .02)
                l = length * rng.uniform(.85, 1.15) / 2
                o = off + rng.normal(0, .012)
                tw = rng.normal(0, .03)
                out.append([p0 + e * (a - l) + nrm * (o - tw), p0 + e * (a + l) + nrm * (o + tw)])
        q = np.array(out)
        # undo the bending of the plane (seams were drawn in bent coordinates)
        s = q.copy()
        for _ in range(4):
            x, y = s[..., 0], s[..., 1]
            edge = np.minimum(np.minimum(x, self.W - x), np.minimum(y, self.H - y))
            wx, wy = self.warp(x, y)
            ease = smoothstep(0, 1.0, edge)
            s = q - np.stack([wx * ease, wy * ease], -1)
        return s
