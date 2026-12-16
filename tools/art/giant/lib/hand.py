"""A chubby hand. Hand space: wrist at the origin, fingers towards +x, back of the hand +z, palm -z, thumb at +y.
The hand is about 2.1 units long."""
import math
import numpy as np
from . import geo
from .sdf import F, smin, smax, cut, sphere, ellipsoid, roundcone, rot, to_local, smoothstep, Noise, vlen

# base (x, y, z), phalanx lengths, radius
FINGERS = dict(
    index=((1.00, .440, .03), (.34, .25, .20), .212),
    middle=((1.06, .150, .06), (.37, .27, .21), .220),
    ring=((1.02, -.145, .05), (.34, .25, .20), .210),
    little=((.90, -.425, .00), (.27, .19, .17), .185),
)
THUMB = ((.22, .36, -.06), (.36, .33, .25), .232)


class Hand:
    """pose: finger name -> (knuckle bend, middle joint, last joint, spread), degrees. thumb -> (out, down, bend1, bend2)."""

    def __init__(self, pose, seed=2, fat=1.0, wrist=.40, arm=1.0, palm=False):
        self.n = Noise(seed)
        self.bones, self.tips, self.knuckles = [], [], []
        self.fat, self.wrist, self.arm, self.palm = fat, wrist, arm, palm        # palm: sculpt the inside, for an open hand
        self.nail = (-.10, .44) if palm else (.10, .62)                                         # middle and half length; from below no nail may peep out
        for name, (b, ls, r) in FINGERS.items():
            b = np.array(b)
            b1, b2, b3, sp = pose[name]
            M = rot('z', sp) @ rot('y', b1)
            p = b
            chain = [p]
            frames = [M]
            for i, (l, bend) in enumerate(zip(ls, (0, b2, b3))):
                if i:
                    M = M @ rot('y', bend)
                    frames.append(M)
                p = p + M @ np.array([l, 0, 0])
                chain.append(p)
            self.bones.append((name, chain, r * fat))
            self.tips.append((name, chain[-1], frames[-1], r * fat))
            self.knuckles.append(b)
        b, ls, r = THUMB
        out, down, t1, t2 = pose['thumb']
        M = rot('z', out) @ rot('y', down) @ rot('x', pose.get('roll', -50))
        p = np.array(b)
        chain = [p]
        for i, (l, bend) in enumerate(zip(ls, (0, t1, t2))):
            if i:
                M = M @ rot('y', bend)
            p = p + M @ np.array([l, 0, 0])
            chain.append(p)
        self.thumb = (chain, r * fat)
        self.tips.append(('thumb', chain[-1], M, r * fat * .98))

    def skin(self, p):
        k = self.fat
        # palm
        d = ellipsoid(p, (.60, -.01, -.02), (.62, .60, .33))
        d = smin(d, ellipsoid(p, (.52, -.32, -.10), (.50, .28, .26)), F(.16))
        for (name, chain, r) in self.bones:
            b = chain[0]
            d = smin(d, roundcone(p, (.15, b[1] * .55, 0), b - np.array([.10, 0, .01]), .28, r * 1.10), F(.12))
        # thumb with its ball
        ch, r = self.thumb
        t = roundcone(p, ch[0], ch[1], r * 1.30, r * 1.05)
        t = smin(t, roundcone(p, ch[1], ch[2], r * 1.02, r * .98), F(.03))
        t = smin(t, roundcone(p, ch[2], ch[3], r * 1.0, r * .88), F(.03))
        d = smin(d, t, F(.17))
        # fingers: each one soft in itself, with a tighter weld between neighbours
        for (name, c, r) in self.bones:
            f = roundcone(p, c[0], c[1], r * 1.04, r * .98)
            f = smin(f, roundcone(p, c[1], c[2], r * 1.0, r * .95), F(.035))
            f = smin(f, roundcone(p, c[2], c[3], r * .97, r * .84), F(.035))
            d = smin(d, f, F(.055))
        # wrist and arm
        d = smin(d, roundcone(p, (.25, 0, 0), (-1.4 * self.arm, 0, 0), self.wrist * .96, self.wrist * 1.06), F(.20))
        # dimples over the knuckles
        for b in self.knuckles:
            d = cut(d, sphere(p, (b[0] - .02, b[1], b[2] + .315 * k), .085), F(.11))
        if self.palm:
            d = self.inside(d, p)
        # nails: a shallow rim
        for (name, tip, M, r) in self.tips:
            l = to_local(p, tip, M.T)
            e = ellipsoid((l[0] - F(r * self.nail[0]), l[1], l[2] - F(r * .66)), (0, 0, 0), (r * self.nail[1], r * .54, r * .20))
            d = smin(d, e, F(.02))
        d = d + F(.012) * self.n(p[0], p[1], p[2], f=2.2)
        return d

    PADS = [((.40, .30, -.20), (.36, .24, .19)), ((.36, -.34, -.18), (.36, .22, .18)),            # ball of the thumb, heel of the hand
            ((.99, .40, -.10), (.17, .17, .16)), ((1.03, .14, -.10), (.17, .16, .16)), ((.99, -.13, -.10), (.17, .16, .16)), ((.89, -.40, -.10), (.16, .16, .15))]
    LINES = [[(1.06, .34), (.92, .20), (.80, -.02), (.76, -.30), (.80, -.52)],                         # three soft folds across the palm
             [(.98, .52), (.80, .34), (.62, .10), (.50, -.20), (.46, -.44)],
             [(.94, .50), (.74, .40), (.58, .18), (.44, .06), (.22, .00)]]

    def inside(self, d, p):
        """hollow of the palm, soft pads around it, three folds"""
        x, y, z = p
        d = cut(d, ellipsoid(p, (.66, -.04, -.62), (.50, .46, .42)), F(.22))
        for c, r in self.PADS:
            d = smin(d, ellipsoid(p, c, r), F(.12))
        under = np.maximum(z + F(.02), 0)
        for q in self.LINES:
            c = geo.spline(np.array([(*v, 0) for v in q]), 14).astype(F)[:, :2]
            e = None
            for i, (a, b) in enumerate(zip(c[:-1], c[1:])):
                ab = b - a
                t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / F(ab @ ab), 0, 1)
                g = np.sqrt(d ** 2 + (x - a[0] - t * ab[0]) ** 2 + (y - a[1] - t * ab[1]) ** 2)
                g = g + F(.040) * (1 - np.sin((i + t) / F(len(c) - 1) * F(math.pi))) ** 2              # the ends run out
                e = g if e is None else np.minimum(e, g)
            d = cut(d, e - F(.016) + under, F(.045))
        for (_, ch, r) in self.bones:                                     # folds at the joints of the fingers
            for k, (a, b) in enumerate(((ch[0], ch[1]), (ch[1], ch[2]))):
                u = (b - a) / np.linalg.norm(b - a)
                at = a + (b - a) * (.18 if k == 0 else 0)
                s = (x - F(at[0])) * F(u[0]) + (y - F(at[1])) * F(u[1]) + (z - F(at[2])) * F(u[2])
                near = np.sqrt((x - F(at[0])) ** 2 + (y - F(at[1])) ** 2 + (z - F(at[2])) ** 2) - F(r * 1.3)
                low = self.side(p, at, u, r)
                d = cut(d, np.sqrt(d ** 2 + s ** 2) - F(.002) + np.maximum(near + F(r * .5), 0) * F(.5) + low, F(.045))
        return d

    def side(self, p, at, u, r):
        """0 on the palm side of a finger, growing towards its back"""
        n = np.array([0, 0, 1.0]) - u[2] * u
        n /= np.linalg.norm(n)
        h = (p[0] - F(at[0])) * F(n[0]) + (p[1] - F(at[1])) * F(n[1]) + (p[2] - F(at[2])) * F(n[2])
        return np.maximum(h + F(r * .25), 0)

    def paint(self, V, pal):
        x, y, z = V.T.astype(np.float64)
        skin, blush, nail, deep = [np.asarray(pal[k], float) for k in ('skin', 'blush', 'nail', 'deep')]
        n = self.n
        c = np.tile(skin, (len(V), 1)) * (1 + .06 * n(x, y, z, f=1.5) + .03 * n(x, y, z, f=5.0))[:, None]
        b = np.zeros(len(V))
        for (name, tip, M, r) in self.tips:
            b = np.maximum(b, .85 * np.exp(-(np.linalg.norm(V - (tip + M @ np.array([r * .4, 0, 0])), axis=1) / (r * 1.45)) ** 2))
        for q in self.knuckles:
            b = np.maximum(b, .45 * np.exp(-(np.linalg.norm(V - (q + np.array([0, 0, .16])), axis=1) / .17) ** 2))
        for (_, ch, r) in self.bones:
            b = np.maximum(b, .35 * np.exp(-(np.linalg.norm(V - ch[1], axis=1) / (r * 1.2)) ** 2))
        if self.palm:
            for q, r in self.PADS:
                g = (((V - np.array(q) - [0, 0, -.08]) / (np.array(r) * 1.05)) ** 2).sum(1)
                b = np.maximum(b, .62 * np.exp(-g))
            for (_, ch, r) in self.bones:
                for k in (1, 2):
                    m = (ch[k] + ch[k + 1]) / 2 if k < 2 else ch[3]
                    b = np.maximum(b, .40 * np.exp(-(np.linalg.norm(V - m, axis=1) / (r * 1.1)) ** 2))
        c += (blush - c) * np.clip(b, 0, 1)[:, None]
        for (name, tip, M, r) in self.tips:
            l = (V - tip) @ M
            e = np.sqrt(((l[:, 0] - r * self.nail[0]) / (r * (self.nail[1] - .04))) ** 2 + (l[:, 1] / (r * .50)) ** 2)
            k = smoothstep(1.06, .94, e) * (l[:, 2] > r * .45)
            rim = np.exp(-((e - 1.08) / .09) ** 2) * (l[:, 2] > r * .4) * .28
            c += (nail - c) * k[:, None]
            c += (deep - c) * rim[:, None]
        return np.clip(c, 0, 1)


REST = dict(index=(16, 26, 16, 5), middle=(18, 26, 16, 1), ring=(20, 28, 18, -3), little=(22, 30, 18, -9), thumb=(34, 14, 10, 14))
FLAT = dict(index=(2, 4, 2, 13), middle=(1, 4, 2, 2), ring=(2, 4, 2, -10), little=(3, 5, 3, -24), thumb=(52, 4, 2, 2), roll=-25)
OPEN = dict(index=(4, 13, 10, 10), middle=(6, 15, 11, 2), ring=(9, 18, 12, -7), little=(13, 22, 13, -18), thumb=(58, -14, 8, 10), roll=-60)
GRIP1 = dict(index=(6, 15, 10, 10), middle=(8, 15, 10, 2), ring=(11, 17, 11, -7), little=(15, 19, 12, -18), thumb=(44, 20, 10, 10))
GRIP2 = dict(index=(26, 44, 26, 5), middle=(29, 44, 26, 1), ring=(33, 46, 27, -4), little=(38, 48, 28, -10), thumb=(22, 40, 26, 22))
GRIP3 = dict(index=(74, 84, 46, 2), middle=(78, 84, 46, 0), ring=(82, 86, 46, -1), little=(86, 86, 46, -3), thumb=(6, 52, 38, 36))
SLAM = dict(index=(-4, 10, 8, 15), middle=(-4, 10, 8, 3), ring=(-3, 11, 8, -11), little=(-2, 12, 9, -27), thumb=(58, 2, 6, 10), roll=-25)
HLO, HHI = (-1.3, -1.35, -1.35), (2.45, 1.45, .75)
