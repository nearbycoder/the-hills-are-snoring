"""A chubby bare foot. Foot space: heel at the origin, +z runs along the foot to the toes, -x is the way the sole looks,
+y is the side of the little toe. Length about 1 from heel to the tip of the big toe; the leg leaves along +x."""
import numpy as np
from .sdf import F, smin, cut, sphere, ellipsoid, roundcone, smoothstep, Noise, to_local, rot

# y, z, radius of the toe tips, how far they lean forward
TOES = [(-.175, .925, .112, 0.0), (.015, .900, .082, .010), (.130, .850, .076, .015), (.232, .783, .070, .018), (.318, .700, .066, .018)]
LO, HI = (-.40, -.45, -.25), (1.1, .55, 1.15)


class Foot:
    def __init__(self, leg=.9, curl=0.0, spread=1.0, seed=6, leg_r=(.20, .23)):
        self.leg, self.curl, self.spread, self.leg_r = leg, curl, spread, leg_r
        self.n = Noise(seed)

    def toes(self):
        for y, z, r, f in TOES:
            yield np.array([-.015 - f - self.curl * .06, y * self.spread, z]), r

    def skin(self, p):
        d = ellipsoid(p, (.055, 0, .10), (.185, .175, .185))                                           # heel
        d = smin(d, roundcone(p, (.06, -.01, .14), (.005, -.125, .66), .150, .155), F(.10))             # inner edge to the ball
        d = smin(d, roundcone(p, (.07, .03, .14), (.015, .200, .50), .135, .135), F(.10))               # outer edge
        d = smin(d, roundcone(p, (.015, .200, .50), (.0, .285, .60), .125, .075), F(.10))
        d = smin(d, roundcone(p, (.16, 0, .22), (.04, .02, .70), .165, .10), F(.14))                    # instep
        d = smin(d, ellipsoid(p, (.0, .03, .64), (.12, .26, .14)), F(.10))                              # ball
        d = smin(d, roundcone(p, (.17, 0, .17), (self.leg, 0, .17), *self.leg_r), F(.16))               # leg
        d = cut(d, ellipsoid(p, (-.235, -.06, .36), (.13, .12, .20)), F(.12))                           # arch
        for c, r in self.toes():
            root = np.array([.03, c[1] * .86, c[2] - (.27 if r > .1 else .24)])
            t = roundcone(p, root, c, r * .88, r * 1.0)
            t = smin(t, sphere(p, c + np.array([-.012, 0, .005]), r * 1.06), F(.03))
            d = smin(d, t, F(.030))
        for c, r in self.toes():                                                                          # nails
            e = ellipsoid(p, (c[0] + r * .72, c[1], c[2] + r * .30), (r * .24, r * .52, r * .50))
            d = smin(d, e, F(.012))
        return d + F(.005) * self.n(p[0], p[1], p[2], f=5.0)

    def paint(self, V, pal):
        x, y, z = V.T.astype(np.float64)
        skin, blush, nail = [np.asarray(pal[k], float) for k in ('skin', 'blush', 'nail')]
        n = self.n
        c = np.tile(skin, (len(V), 1)) * (1 + .06 * n(x, y, z, f=3.0) + .03 * n(x, y, z, f=9.0))[:, None]
        g = lambda q, r: np.exp(-(((V - np.asarray(q)) ** 2).sum(1)) / r ** 2)
        b = .75 * g((-.08, 0, .07), .16) + .65 * g((-.10, -.10, .66), .13) + .5 * g((-.10, .15, .57), .12)
        for t, r in self.toes():
            b = np.maximum(b, .85 * g(t + np.array([-.02, 0, r * .6]), r * 1.1))
        c += (blush - c) * np.clip(b, 0, 1)[:, None]
        for t, r in self.toes():
            e = np.sqrt(((y - t[1]) / (r * .50)) ** 2 + ((z - t[2] - r * .30) / (r * .48)) ** 2)
            k = smoothstep(1.05, .92, e) * (x > t[0] + r * .4)
            c += (nail - c) * k[:, None]
        return np.clip(c, 0, 1)
