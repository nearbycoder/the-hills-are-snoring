"""Open eyes made of felt: a cream ball, an iris with radial stitches, a pupil and one sewn highlight. Never wet."""
import numpy as np
from . import geo
from .sdf import F, smin, cut, sphere, smoothstep, rot, to_local, Noise


class Eye:
    """The eye on the +x side; the other one is its mirror image. c: centre, r: radius of the ball (head units).
    up, low: edges of the lids as heights on the ball, -1..1. slant: degrees, outer corner down."""

    def __init__(self, c, r=.20, up=.50, low=-.62, slant=4, turn=13, lid=.030):
        self.c, self.r, self.up, self.low, self.lid = np.array(c, float), r, up, low, lid
        self.M = rot('z', turn) @ rot('y', slant)          # columns: right, into the head, up
        self.R = r + lid

    half = .90                                             # where the lids meet, units of the radius

    def edge(self, x, upper=True):
        """height of the lid's edge at sideways position x (units of the radius)"""
        a = np.clip(1 - (x / self.half) ** 2, 0, None)
        return (self.up * a ** .62 - .10 * x) if upper else (self.low * a ** .75 - .06 * x)

    def gap(self, q):
        """negative between the lids, in front of the eye. q: points with x >= 0 side folded"""
        l = to_local(q, self.c, self.M.T / self.R)
        x, y, z = l
        rr = np.sqrt(x * x + y * y + z * z) + F(1e-6)
        xn, zn = x / rr, z / rr
        a = np.clip(1 - (xn / F(self.half)) ** 2, 0, None)
        hi = zn - (F(self.up) * a ** F(.62) - F(.10) * xn)
        lo = (F(self.low) * a ** F(.75) - F(.06) * xn) - zn
        d = np.maximum(np.maximum(hi, lo), np.abs(xn) - F(self.half * .97))
        d = np.maximum(d, y / rr + F(.25))
        return d * F(self.R)

    def lids(self, d, q, away):
        """Weld the lids onto the face d and open them."""
        ball = sphere(q, self.c, self.R)
        d = smin(d, ball + away, F(.060))
        l = to_local(q, self.c, self.M.T / self.R)
        rr = np.sqrt(l[0] ** 2 + l[1] ** 2 + l[2] ** 2) + F(1e-6)
        hole = np.maximum(np.maximum(self.gap(q), F(self.r * .80) - rr * F(self.R)), (rr - F(1.40)) * F(self.R))
        return cut(d, hole + away, F(.018))

    def rim(self, n=40, upper=True, out=1.0, span=.86):
        """points along the edge of a lid, and the direction out of the ball there"""
        x = np.linspace(-span, span, n)
        z = self.edge(x, upper)
        y = -np.sqrt(np.clip(1 - x * x - z * z, 0, 1))
        L = np.stack([x, y, z], 1)
        N = L @ self.M.T
        return self.c + N * self.R * out, N

    def lashes(self, side, count=3, length=.095, upper=True, inner=.46):
        P, N = self.rim(200, upper, out=1.0)
        lines, rad = [], []
        rng = np.random.default_rng(5)
        for k in range(count):
            f = (k + .5) / count
            i = int((inner + (.97 - inner) * f) * 199)
            p, nn = P[i], N[i]
            t = 2 * (inner + (1 - inner) * f) - 1
            up = np.array([.55 * t + .12, 0, 1.0 if upper else -1.0])
            up -= (up @ nn) * nn
            up /= np.linalg.norm(up)
            L = length * (.80 + .30 * f) * rng.uniform(.94, 1.06)
            s = np.linspace(0, 1, 12)[:, None]
            d0 = nn * 1.0 + up * .35
            d0 /= np.linalg.norm(d0)
            lines.append(p - nn * .008 + d0 * L * s + up * L * .70 * s ** 2)
            rad.append(np.interp(s[:, 0], [0, .12, .5, 1], [.9, 1, .75, .14]))
        M = np.array([side, 1, 1.0])
        return np.array(lines) * M, np.array(rad)

    def ball(self, side, gaze, iris=.56, pupil=.30, n=160):
        """Vertices, faces and masks (iris, pupil, angle) of the eyeball. gaze: direction in head space."""
        u = np.linspace(0, np.pi, n)
        v = np.linspace(0, 2 * np.pi, n, endpoint=False)
        g = np.asarray(gaze, float)
        g /= np.linalg.norm(g)
        a = np.cross(g, [0, 0, 1.0])
        a /= np.linalg.norm(a)
        b = np.cross(a, g)
        U, W = np.meshgrid(u, v, indexing='ij')
        N = np.cos(U)[..., None] * g + np.sin(U)[..., None] * (np.cos(W)[..., None] * a + np.sin(W)[..., None] * b)
        rr = np.sin(U) / 1.0
        front = np.cos(U) > 0
        # the iris is a felt disc laid on the ball, the pupil another one on top
        ir = front * smoothstep(iris + .012, iris - .012, rr)
        pu = front * smoothstep(pupil + .012, pupil - .012, rr)
        R = self.r * (1 + .045 * ir + .035 * pu)
        c = self.c * np.array([side, 1, 1.0])
        P = c + N * R[..., None]
        return P.reshape(-1, 3), geo.grid_faces(n, n, wrap_v=True), dict(iris=ir.ravel(), pupil=pu.ravel(), r=rr.ravel(), ang=W.ravel(), front=front.ravel(), n=N.reshape(-1, 3))
