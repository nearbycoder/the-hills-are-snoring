"""A small position-based cloth solver on regular grids, colliding with sampled distance fields.

The sheet is an array P[nu, nv, 3]. It starts coarse, settles, is refined twofold and settles again, so that big folds
come first and small ones later. Everything is slices of numpy arrays: quick enough for a few hundred thousand points."""
import numpy as np

F = np.float32


def _len(D):
    return np.sqrt(np.einsum('...i,...i->...', D, D) + F(1e-12))


def refine(P, wrap=False):
    """Twice the resolution, cubic interpolation. Open sides: n -> 2n-1. Wrapped v: n -> 2n."""
    def up(A, closed):
        n = len(A)
        if closed:
            a, b, c, d = np.roll(A, 1, 0), A, np.roll(A, -1, 0), np.roll(A, -2, 0)
            out = np.empty((2 * n,) + A.shape[1:], A.dtype)
            out[::2] = A
            out[1::2] = (-a + 9 * b + 9 * c - d) / 16
            return out
        E = np.concatenate([2 * A[:1] - A[1:2], A, 2 * A[-1:] - A[-2:-1]])
        out = np.empty((2 * n - 1,) + A.shape[1:], A.dtype)
        out[::2] = A
        out[1::2] = (-E[:-3] + 9 * E[1:-2] + 9 * E[2:-1] - E[3:]) / 16
        return out
    P = up(P, False)
    return np.swapaxes(up(np.swapaxes(P, 0, 1), wrap), 0, 1)


class Cloth:
    """rest_u, rest_v: rest length between neighbours, scalars or arrays (nu-1, nv) and (nu, nv-1 or nv if wrapped)."""

    def __init__(self, P, rest_u, rest_v, wrap=False, stretch=1.0, squash=.6, shear=.25, bend=.25, reach=(2,),
                 gravity=(0, 0, -1), damp=.97, thick=.1, friction=.4, pressure=0.0, pin=None, taut=()):
        self.P = np.array(P, F)
        self.Q = self.P.copy()
        self.nu, self.nv = self.P.shape[:2]
        self.ru, self.rv = rest_u, rest_v
        self.wrap = wrap
        self.stretch, self.squash, self.shear, self.bend, self.reach = stretch, squash, shear, bend, reach
        self.g = np.asarray(gravity, F)
        self.damp, self.thick, self.friction, self.pressure = damp, thick, friction, pressure
        self.pin = pin                     # (mask, positions)
        self.taut = taut                   # gaps along v that must never be longer than the cloth between them
        self.colliders = []

    # ---------------------------------------------------------------- constraints
    def _solve(self, A, B, rest, k_long, k_short):
        D = B - A
        L = _len(D)
        C = (L - rest) / L
        k = np.where(C > 0, F(k_long * .5), F(k_short * .5))
        return D * (C * k)[..., None]

    def _line(self, axis, gap, rest, kl, ks):
        """distance constraints between points gap apart along an axis, in independent groups"""
        P = self.P if axis == 0 else np.swapaxes(self.P, 0, 1)
        n = P.shape[0]
        closed = self.wrap and axis == 1
        full = np.ndim(rest) == 2
        R = rest if not full else (rest if axis == 0 else rest.T)
        for s in range(2 * gap):
            if s >= n - (0 if closed else gap):
                break
            m = (n - s - 1) // (2 * gap) + 1
            ia = s + 2 * gap * np.arange(m)
            ia = ia[ia + gap < n]
            if len(ia):
                sa = slice(ia[0], ia[-1] + 1, 2 * gap)
                sb = slice(ia[0] + gap, ia[-1] + gap + 1, 2 * gap)
                d = self._solve(P[sa], P[sb], R[sa] if full else R, kl, ks)
                P[sa] += d
                P[sb] -= d
        if closed:
            a = np.arange(n - gap, n)
            b = (a + gap) % n
            d = self._solve(P[a], P[b], R[a] if full else R, kl, ks)
            P[a] += d
            P[b] -= d

    def _diag(self, k):
        P = self.P
        ru = np.mean(self.ru) if np.ndim(self.ru) else self.ru
        rv = np.mean(self.rv) if np.ndim(self.rv) else self.rv
        r = F(np.hypot(ru, rv))
        for su in (0, 1):
            a, b = P[su:-1:2], P[su + 1::2]
            m = min(len(a), len(b))
            a, b = a[:m], b[:m]
            for sv in (0, 1):
                x, y = a[:, sv:-1:2], b[:, sv + 1::2]
                w = min(x.shape[1], y.shape[1])
                d = self._solve(x[:, :w], y[:, :w], r, k, k)
                x[:, :w] += d
                y[:, :w] -= d
                x, y = b[:, sv:-1:2], a[:, sv + 1::2]
                w = min(x.shape[1], y.shape[1])
                d = self._solve(x[:, :w], y[:, :w], r, k, k)
                x[:, :w] += d
                y[:, :w] -= d

    def normals(self, P=None):
        P = self.P if P is None else P
        du = np.gradient(P, axis=0)
        if self.wrap:
            dv = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) * F(.5)
        else:
            dv = np.gradient(P, axis=1)
        n = np.cross(du, dv)
        return n / np.maximum(_len(n)[..., None], 1e-9)

    # ---------------------------------------------------------------- time
    def step(self, n=100, dt=.06, every=1, callback=None):
        for it in range(n):
            V = (self.P - self.Q) * F(self.damp)
            vm = F(.5)
            V = np.clip(V, -vm, vm)
            self.Q = self.P.copy()
            self.P += V + self.g * F(dt * dt)
            if np.ndim(self.pressure) or self.pressure:
                self.P += self.normals() * (self.pressure * F(dt * dt))[..., None] if np.ndim(self.pressure) else \
                    self.normals() * F(self.pressure * dt * dt)
            self._line(0, 1, self.ru, self.stretch, self.squash)
            self._line(1, 1, self.rv, self.stretch, self.squash)
            for r in self.taut:
                if r < self.nv:
                    rv = F(self.rv * r) if np.ndim(self.rv) == 0 else (self.rv[:, :1] * F(r * 1.002)).repeat(self.nv - r, 1)
                    self._line(1, r, rv, 1.0, 0.0)
            if self.shear:
                self._diag(self.shear)
            for r in self.reach:
                ru = np.mean(self.ru) if np.ndim(self.ru) else self.ru
                rv = np.mean(self.rv) if np.ndim(self.rv) else self.rv
                if r < self.nu:
                    self._line(0, r, F(ru * r), 0.0, self.bend)
                if r < self.nv:
                    self._line(1, r, F(rv * r), 0.0, self.bend)
            if self.pin is not None:
                m, X = self.pin
                self.P[m] = X[m]
            if it % every == 0:
                self.collide()
            if callback:
                callback(self, it)
        return self

    def collide(self):
        for c in self.colliders:
            d, g = c(self.P)
            pen = self.thick - d
            hit = pen > 0
            if not hit.any():
                continue
            G = g[hit]
            p = self.P[hit] + G * pen[hit][:, None]
            q = self.Q[hit]
            move = p - q
            t = move - np.einsum('ij,ij->i', move, G)[:, None] * G
            self.P[hit] = p - t * F(self.friction)


def volume(P):
    """Volume inside a grid that is wrapped in v and flat at both ends."""
    a = P[:-1]
    b = P[1:]
    c = np.roll(b, -1, 1)
    d = np.roll(a, -1, 1)
    return abs(float((np.einsum('...i,...i->...', a, np.cross(b, c)) + np.einsum('...i,...i->...', a, np.cross(c, d))).sum())) / 6


def pillow(L, W, at=(0, 0, 0), res=.16, levels=((260, .10), (160, .07)), plump=2.6, colliders=(), thick=.12, gather=.94, bend=.2,
           gravity=.3, stuff=30.0, log=print):
    """Two sheets of cloth sewn together all round and stuffed. plump: volume divided by L * W.
    Returns P[nu, 2 nv, 3], wrapped in v (top first)."""
    V0 = plump * L * W
    nu, nv = int(L / res) | 1, int(W / res)
    x = np.linspace(-L / 2, L / 2, nu)
    y = np.linspace(W / 2, -W / 2, nv + 1)
    P = np.zeros((nu, 2 * nv, 3), F)
    P[..., 0] = x[:, None] + at[0]
    P[:, :nv, 1] = y[:-1] + at[1]
    P[:, nv:, 1] = y[::-1][:-1] + at[1]
    edge = lambda t: np.sqrt(np.clip(1 - np.abs(t) ** 4, 0, 1))
    z = .55 * edge(x / (L / 2))[:, None]
    P[:, :nv, 2] = z * edge(y[:-1] / (W / 2)) + at[2]
    P[:, nv:, 2] = -z * edge(y[::-1][:-1] / (W / 2)) + at[2]
    for lev, (steps, dt) in enumerate(levels):
        if lev:
            P = refine(P, wrap=True)
        nu, nt = P.shape[:2]
        half = nt // 2
        du, dv = L / (nu - 1), W / half
        # the seams all round are gathered a little: that is what makes a pillow look like a pillow
        g = np.ones((nu - 1, nt), F)
        d = np.minimum(np.arange(nt) % half, half - np.arange(nt) % half) * dv
        g *= (1 - (1 - gather) * np.exp(-(d / .5) ** 2))[None]
        e = np.minimum(np.arange(nu), nu - 1 - np.arange(nu)) * du
        gv = np.ones((nu, nt), F) * (1 - (1 - gather) * np.exp(-(e / .5) ** 2))[:, None]
        C = Cloth(P, (du * g).astype(F), (dv * gv).astype(F), wrap=True, stretch=1, squash=.6, shear=.05, bend=bend, reach=(2, 4),
                  gravity=(0, 0, -gravity), damp=.94, thick=thick, friction=.35, pressure=1e-6)
        C.colliders = list(colliders)
        j = np.arange(nt)
        k = (nt - j) % nt

        def sew(c, it):
            for i in (0, -1):
                m = (c.P[i] + c.P[i][k]) / 2
                c.P[i] = m
            c._line(0, 1, c.ru, 1, .6)
            c._line(1, 1, c.rv, 1, .6)
            c.P[..., 0] += F((at[0] - c.P[..., 0].mean()) * .2)                  # the head must not push it away
            c.P[..., 1] += F((at[1] - c.P[..., 1].mean()) * .2)
            c.pressure = sign * float(np.clip(stuff * (V0 / max(volume(c.P), 1e-3) - 1), 0, 4.0))

        sign = -1.0 if C.normals()[nu // 2, half // 2, 2] < 0 else 1.0
        C.step(steps, dt=dt, callback=sew)
        P = C.P
        log('pillow', lev, P.shape, 'z', P[..., 2].min(), P[..., 2].max(), 'volume', volume(P) / V0, 'pressure', C.pressure)
    return P
