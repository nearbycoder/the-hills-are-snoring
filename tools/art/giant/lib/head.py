"""The giant's head. Head space: the face looks along -y, the crown is +z, x is sideways. About 2 units tall."""
import math
import numpy as np
from . import geo
from .sdf import (F, smin, smax, cut, sphere, ellipsoid, roundcone, torus, to_local, rot, vlen, smoothstep, Noise, tube,
                  project, grad, polygonize)

LO, HI = (-1.55, -1.65, -1.25), (1.55, 1.35, 1.35)


class Head:
    """eye: x, z of the eye centres in front view. muzzle: how far the mouth comes forward."""

    lips = .75                                             # how much colour the lips get

    def __init__(self, smile=.5, eyes='closed', eye=(.44, .02), eye_w=.20, muzzle=.0, cheeks=1.0, seed=3, gape=0.0, ball=.20, up=.5, low=-.62,
                 lift=0.0, fold=0.0, chin=1.0, nose=(1.0, 1.0, 1.0)):
        """eyes: 'closed' or 'open'. up, low: lid edges of open eyes. gape: how far the mouth is open. lift: cheeks pushed up by a smile.
        fold: depth of the smile line from nose to cheek. nose: how wide, long and high it is compared with the giant's."""
        self.ns = nose
        self.smile, self.eyes, self.eye, self.eye_w, self.muzzle, self.cheeks = smile, eyes, eye, eye_w, muzzle, cheeks
        self.gape, self.lift, self.fold, self.chin = gape, lift, fold, chin
        self.lidded = None
        if eyes == 'open':
            from .eyes import Eye
            y = self.eye_y()
            self.lidded = Eye((eye[0], y + ball * .62, eye[1]), ball, up, low)
        self.mw = .25 + .05 * smile
        self.n = Noise(seed)

    # ---- curves on the face, given in front view (x >= 0)
    def mouth_z(self, ax):
        t = ax / self.mw
        return -.585 + (.02 + self.smile * .10) * t * t

    def eye_z(self, ax):
        """lash line of the closed eye"""
        t = (ax - self.eye[0]) / self.eye_w
        return self.eye[1] - .075 + .095 * t * t + .012 * t

    # ---- shape
    def base(self, p):
        x, y, z = p
        ax = np.abs(x)
        q = (ax, y, z)
        m = self.muzzle
        c = self.cheeks
        d = ellipsoid(p, (0, .06, .20), (.97, .96, .90))
        h = self.chin
        d = smin(d, ellipsoid(p, (0, .00, -.36 + .05 * (1 - h)), (1.02 - .04 * (1 - h), .88, .60 - .02 * (1 - h))), F(.45))
        d = smin(d, ellipsoid(p, (0, -.30, .30), (.74, .60, .56)), F(.30))                              # forehead
        d = smin(d, ellipsoid(q, (.50 + .02 * self.lift, -.52 - .03 * self.lift + .10 * (1 - c), -.40 + .07 * self.lift), (.42, .40, .37)), F(.22))            # cheeks
        d = smin(d, ellipsoid(p, (0, -.64 - .9 * m + .10 * (1 - h), -.82 + .06 * (1 - h)), (.24 - .05 * (1 - h), .22 + .2 * m, .165 - .03 * (1 - h))), F(.22))           # chin
        d = smin(d, ellipsoid(p, (0, -.78 - .7 * m, -.48), (.27, .17 + .3 * m, .20)), F(.16))            # muzzle
        return d

    def ear(self, p):
        x, y, z = p
        q = (np.abs(x), y, z)
        R = rot('z', -30) @ rot('y', 8)
        l = to_local(q, (1.04, .10, -.08), R.T)              # l: outwards, backwards, up
        d = ellipsoid(l, (.05, .05, .02), (.10, .22, .29))
        e = np.sqrt((l[1] - F(.05)) ** 2 / F(.185 ** 2) + (l[2] - F(.02)) ** 2 / F(.25 ** 2))
        ring = np.sqrt(((e - 1) * F(.21)) ** 2 + (l[0] - F(.12)) ** 2) - F(.056)
        d = smin(d, ring, F(.06))
        d = cut(d, ellipsoid(l, (.19, .02, .03), (.12, .105, .145)), F(.07))
        d = smin(d, ellipsoid(l, (.07, -.05, -.24), (.08, .095, .10)), F(.07))       # lobe
        return d

    def nose(self, p):
        x, y, z = p
        q = (np.abs(x), y, z)
        m = self.muzzle * .6
        w, l, h = self.ns
        d = ellipsoid(p, (0, -1.10 - m - .30 * (l - 1), -.17 + .10 * (h - 1)), (.315 * w, .30 * l, .285 * h))
        d = smin(d, sphere(q, (.20 * w, -.95 - m, -.25), .14), F(.12))
        return d

    def lids(self, d, p, away):
        x, y, z = p
        ax = np.abs(x)
        ex, ez = self.eye
        y0 = self.eye_y()
        d = smin(d, ellipsoid((ax, y, z), (ex, y0 + .06, ez), (.21, .17, .155)), F(.07))
        t = (ax - F(ex)) / F(self.eye_w)
        over = np.maximum(np.abs(t) - 1, 0) * F(self.eye_w)
        r = F(.016) * np.sqrt(np.clip(1.05 - t * t, 0, 1)) + F(.004)
        return cut(d, np.sqrt(d ** 2 + (z - self.eye_z(ax)) ** 2 + over ** 2) - r + away, F(.03))

    def eye_y(self):
        """depth of the face at the eyes"""
        if not hasattr(self, '_ey'):
            P, _ = project(self.base, [[self.eye[0], -2, self.eye[1]]], (0, 1, 0))
            self._ey = float(P[0, 1])
        return self._ey

    def skin(self, p):
        x, y, z = p
        ax = np.abs(x)
        d = self.base(p)
        front = smoothstep(F(-.15), F(-.35), y)          # 1 on the face, 0 on the back
        away = (1 - front) * 2
        m = self.muzzle
        bridge = roundcone(p, (0, -.80, .22), (0, -1.0 - .5 * m, -.06), .10, .16)
        if self.eyes == 'closed':
            d = self.lids(d, p, away)
        d = smin(d, bridge, F(.18))
        if self.lidded:
            d = self.lidded.lids(d, (ax, y, z), away)
        nose = self.nose(p)
        # lips: two soft ridges that follow the surface on both sides of the mouth line
        d0 = d
        w = F(self.mw)
        mz = self.mouth_z(np.minimum(ax, w * F(1.1)))
        lw = w * F(.80)
        fade = np.sqrt(np.clip(1 - (ax / lw) ** 2, 0, 1))
        over = np.maximum(ax - lw, 0)
        fat = F(1 + 2.2 * m)
        up = np.sqrt(d0 ** 2 + (z - mz - F(.050)) ** 2 + over ** 2) - F(.058) * fade * fat
        lo = np.sqrt(d0 ** 2 + (z - mz + F(.056)) ** 2 + over ** 2) - F(.070) * fade * fat
        d = smin(d, up + away + (1 - fade) * F(.05), F(.05))
        d = smin(d, lo + away + (1 - fade) * F(.05), F(.05))
        # mouth line
        over = np.maximum(ax - w, 0)
        r = F(.022) * np.sqrt(np.clip(1.04 - (ax / w) ** 2, 0, 1)) + F(.006)
        d = cut(d, np.sqrt(d ** 2 + (z - mz) ** 2 + over ** 2) - r + away, F(.03))
        if self.gape:
            g = self.gape
            o = ellipsoid(p, (0, -1.0 - m, self.mouth_z(0) - .012), (.06 + .10 * g, .26, .018 + .055 * g))
            d = cut(d, o, F(.035))
        # dimples at the corners of the mouth
        cz = self.mouth_z(w)
        dim = np.sqrt(d0 ** 2 + (ax - w - F(.02)) ** 2 + ((z - cz - F(.01)) * F(.55)) ** 2) - F(.030)
        d = cut(d, dim + away, F(.07))
        if self.fold:
            # line from the nose round the corner of the mouth
            q = np.sqrt((ax - F(.10)) ** 2 + (z + F(.50)) ** 2)
            band = np.sqrt(d ** 2 + (q - F(.335)) ** 2)
            on = smoothstep(F(-.62), F(-.50), z) * smoothstep(F(-.20), F(-.32), z) * smoothstep(F(.22), F(.30), ax)
            d = cut(d, band - F(.016 * self.fold) * on + (1 - on) * F(.05) + away, F(.06))
        d = smin(d, nose, F(.05))
        n = ellipsoid((ax, y, z), (.11, -1.10 - .6 * m, -.455), (.07, .08, .045))    # nostrils
        d = cut(d, n, F(.06))
        d = smin(d, self.ear(p), F(.07))
        # nothing hand-made is perfectly even
        d = d + F(.012) * self.n(x, y, z, f=1.9) + F(.004) * self.n(x, y, z, f=5.3)
        return d

    # ---- painting. All colours linear.
    def paint(self, V, pal, seed=8, freckles=34):
        """V: points in head space. pal: dict with skin, blush, lip, deep, freckle. Returns colours."""
        x, y, z = V.T.astype(np.float64)
        ax = np.abs(x)
        n = self.n
        skin, blush, lip, deep, fr = [np.asarray(pal[k], float) for k in ('skin', 'blush', 'lip', 'deep', 'freckle')]
        g = lambda c, r: np.exp(-((ax - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) / r ** 2)
        m = self.muzzle
        b = .95 * g((.60, -.80, -.36), .30) + .70 * g((0, -1.40 - m * .6, -.18), .30) + .35 * g((0, -.86 - m, -.82), .22)
        b += .75 * smoothstep(.96, 1.16, ax) * smoothstep(.75, .35, np.abs(z + .08))
        b += .25 * g((0, -.6, .62), .35)
        b = np.clip(b * (1 + .25 * n(x, y, z, f=3.0)), 0, 1)[:, None]
        c = skin * (1 + .06 * n(x, y, z, f=1.2) + .035 * n(x, y, z, f=4.0))[:, None]
        c = c + (blush - c) * b
        w = self.mw
        mz = self.mouth_z(np.minimum(ax, w))
        l = smoothstep(.135, .07, np.abs(z - mz)) * smoothstep(w * .95, w * .7, ax) * smoothstep(-.6, -.8, y)
        c = c + (lip - c) * (self.lips * l)[:, None]
        l = smoothstep(.030, .008, np.abs(z - mz)) * smoothstep(w * 1.12, w * .95, ax) * smoothstep(-.6, -.8, y)
        c = c + (deep - c) * (.8 * l)[:, None]
        if self.gape:
            deepness = -self.base(tuple(V.T.astype(F)))
            ins = smoothstep(.015, .06, deepness) * (np.abs(z - self.mouth_z(0)) < .12) * (ax < .22) * (y < -.4)
            c = c + (deep * .45 - c) * ins[:, None]
        # freckles across nose and cheeks
        r = np.random.default_rng(seed)
        fx = np.concatenate([r.choice([-1, 1], freckles) * r.normal(.60, .13, freckles), r.normal(0, .17, 5)])
        fz = np.concatenate([r.normal(-.20, .09, freckles), r.normal(-.06, .06, 5)])
        P, _ = project(self.skin, np.stack([np.clip(fx, -.86, .86), np.full(len(fx), -2.2), fz], 1), (0, 1, 0))
        rad = r.uniform(.014, .030, len(P))
        f = np.zeros(len(V))
        for q, s in zip(P, rad):
            near = (np.abs(x - q[0]) < .08) & (np.abs(z - q[2]) < .08) & (y < 0)
            dd = np.linalg.norm(V[near] - q, axis=1)
            f[near] = np.maximum(f[near], smoothstep(s * 1.25, s * .55, dd))
        return np.clip(c + (fr - c) * (.62 * f)[:, None], 0, 1)

    def occlusion(self, V, N, reach=(.05, .12, .24)):
        """cheap shade in the folds, taken from the field itself"""
        s = 0
        for r in reach:
            d = self.skin(tuple((V + N * r).T.astype(F)))
            s = s + np.clip(d / r, 0, 1)
        return (s / len(reach)).astype(F)

    # ---- things on the face
    def on_face(self, x, z):
        P, N = project(self.skin, np.stack([x, np.full(len(x), -2.2), z], 1), (0, 1, 0))
        return P, N

    def lash_line(self, side, n=40):
        t = np.linspace(-1, 1, n)
        ax = self.eye[0] + self.eye_w * t
        P, N = self.on_face(side * ax, self.eye_z(ax))
        return P, N

    def lashes(self, side, count=5, length=.17, rng=None, out=.45, curl=.75, fan=.75):
        """Centre lines (count, 12, 3) of the lashes of one closed eye: down the cheek, tips turned out."""
        rng = rng or np.random.default_rng(4)
        P, N = self.lash_line(side, 200)
        lines, rad = [], []
        for k in range(count):
            f = (k + .5) / count
            i = int((.04 + .92 * f) * 199)
            p, nrm = P[i], N[i]
            t = 2 * f - 1
            down = np.array([side * (.10 + fan * t), 0, -1.0])
            down = down - (down @ nrm) * nrm
            down /= np.linalg.norm(down)
            L = length * (1 - .25 * abs(t) ** 2) * rng.uniform(.95, 1.05)
            s = np.linspace(0, 1, 12)[:, None]
            d0 = nrm * out + down
            d0 /= np.linalg.norm(d0)
            c = p - nrm * .010 + d0 * L * s + (nrm * curl - down * .25) * L * .5 * s ** 2
            lines.append(c)
            rad.append(np.interp(s[:, 0], [0, .12, .5, 1], [.85, 1.0, .75, .14]))
        return np.array(lines), np.array(rad)

    def brow_path(self, side, n=30, lift=.0, tilt=.0, z0=.30, w=.235):
        t = np.linspace(-1, 1, n)
        ax = self.eye[0] + .0 + w * t
        z = self.eye[1] + z0 + lift - .07 * t * t + tilt * t
        return self.on_face(side * ax, z)
