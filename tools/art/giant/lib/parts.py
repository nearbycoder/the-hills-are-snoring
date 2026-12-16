"""Pieces that several pictures share: quilt, thread, pillow, sleeve."""
import math
import numpy as np
from . import geo, cloth, quilt, mats, look
from .sdf import F, Noise, smoothstep


def bilinear(A, u, v):
    """Sample array A (nu, nv, ...) at u, v in 0..1 (edges included)."""
    nu, nv = A.shape[:2]
    x, y = np.clip(u, 0, 1) * (nu - 1), np.clip(v, 0, 1) * (nv - 1)
    i, j = np.minimum(x.astype(int), nu - 2), np.minimum(y.astype(int), nv - 2)
    a, b = x - i, y - j
    if A.ndim == 3:
        a, b = a[..., None], b[..., None]
    return (A[i, j] * (1 - a) + A[i + 1, j] * a) * (1 - b) + (A[i, j + 1] * (1 - a) + A[i + 1, j + 1] * a) * b


class Laid:
    """A patchwork sheet lying on a shape: dense surface plus a way to put things on it."""

    def __init__(self, P, sheet, ups=3, flip=False):
        for _ in range(ups):
            P = cloth.refine(P)
        self.sheet = sheet
        nu, nv = P.shape[:2]
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
        N = cloth.Cloth(P, 1, 1).normals()
        if flip:
            N = -N
        self.P0, self.N = P, N
        h = bilinear(sheet.height, (u * sheet.W * sheet.ppu - .5) / (sheet.nx - 1), (v * sheet.H * sheet.ppu - .5) / (sheet.ny - 1))
        self.P = P + N * h[..., None].astype(F)
        self.uv = np.stack([u, v], -1)
        self.flip = flip

    def at(self, s, t, lift=0.0):
        """World position of sheet coordinates."""
        u, v = s / self.sheet.W, t / self.sheet.H
        p = bilinear(self.P, u, v)
        return p + bilinear(self.N, u, v) * np.asarray(lift)[..., None] if np.ndim(lift) else p + bilinear(self.N, u, v) * lift

    def mesh(self, name, mat, attrs=None):
        nu, nv = self.P.shape[:2]
        return geo.mesh(name, self.P.reshape(-1, 3), geo.grid_faces(nu, nv, flip=not self.flip), attrs=attrs, uv=self.uv.reshape(-1, 2), mat=mat)


def stitches(name, laid, mat, rng, r=.036, lift=.018, where=None, **kw):
    """Running stitches as little threads."""
    st = laid.sheet.stitches(rng, **kw)
    if where is not None:
        st = st[where(st.mean(1))]
    a, b = st[:, 0], st[:, 1]
    k = np.linspace(0, 1, 6)[None, :, None]
    q = a[:, None] * (1 - k) + b[:, None] * k
    arch = np.sin(k[..., 0] * math.pi) * .030 - .012
    P = laid.at(q[..., 0], q[..., 1], lift + np.broadcast_to(arch, q.shape[:2]))
    R = r * rng.uniform(.88, 1.12, (len(P), 1)) * np.array([.80, 1, 1.05, 1.05, 1, .80])[None]
    V, Q, t, sid = geo.tubes(P, R, sides=8)
    return geo.mesh(name, V, Q, mat=mat)


def binding(name, path, r, mat, sides=16, flat=.8, up=None, wobble=.06, seed=0):
    """The strip of cloth that finishes an edge: a soft tube along a path (N, 3)."""
    path = np.asarray(path, float)
    n = max(8, int(np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / .06))
    P = geo.resample(path, n)
    nz = Noise(seed)
    s = np.linspace(0, n * .06, n)
    R = r * (1 + wobble * nz(s, 0, 0, f=2.5) + wobble * .7 * nz(s, 5, 0, f=6.0))
    V, Q, t, _ = geo.tubes(P[None], R[None], sides=sides, flat=flat, up=up)
    return geo.mesh(name, V, Q, mat=mat)


# ------------------------------------------------------------------ pyjamas
def flannel(name, W, H, pal, ppu=64, stripe=.95, seed=0, along=0):
    """Striped flannel. Stripes run along the first axis. pal: ground, broad, thin. Returns a linear RGB array."""
    nx, ny = max(64, int(W * ppu)), max(64, int(H * ppu))
    S, T = np.meshgrid((np.arange(nx) + .5) / ppu, (np.arange(ny) + .5) / ppu, indexing='ij')
    nz = Noise(seed)
    # whole number of stripes, so that a tube closes
    k = max(1, round(H / stripe))
    q = (T / H * k + .02 * nz(S, T, 0, f=.7)) % 1
    aa = k / H / ppu * 1.2
    band = lambda c, w: np.clip(.5 + (w / 2 - np.abs((q - c + .5) % 1 - .5)) / aa, 0, 1)
    g, b, t = [look.lin(c) for c in pal]
    A = np.tile(g, (nx, ny, 1)).astype(F)
    A += (b - A) * band(.30, .40)[..., None]
    A += (t - A) * band(.72, .065)[..., None]
    A += (t - A) * (.8 * band(.86, .05))[..., None]
    m = 1 + .10 * nz(S, T, 1, f=1.1) + .07 * nz(S, T, 2, f=4.5) + .05 * nz(S, T * 3, 3, f=9.0)
    return np.clip(A * m[..., None], 0, 1).astype(F)


def sleeve(path, radii, colliders=(), excess=1.28, res=.22, nv=40, levels=((200, .08), (140, .05)), bend=.30, gravity=(0, 0, -.6),
           pin_ends=True, thick=.06, roomy=1.06, log=print):
    """A cloth tube around a path, longer than the path, so that it settles into folds. P[nu, nv, 3], wrapped in v."""
    path = np.asarray(path, float)
    L = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    nu = int(L * excess / res) | 1
    c = geo.spline(path, nu)
    R = np.interp(np.linspace(0, 1, nu), np.linspace(0, 1, len(radii)), radii) * roomy
    T, A, B = geo.frames(c[None], up=(0, 0, 1.0))
    an = np.linspace(0, 2 * math.pi, nv, endpoint=False)
    rng = np.random.default_rng(3)
    P = c[:, None] + R[:, None, None] * (np.cos(an)[None, :, None] * A[0][:, None] + np.sin(an)[None, :, None] * B[0][:, None])
    P = (P + rng.normal(0, .012, P.shape)).astype(F)
    for lev, (steps, dt) in enumerate(levels):
        if lev:
            P = cloth.refine(P, wrap=True)
        nu, nv = P.shape[:2]
        Rl = np.interp(np.linspace(0, 1, nu), np.linspace(0, 1, len(radii)), radii) * roomy
        rv = np.repeat((2 * math.pi * Rl / nv)[:, None], nv, 1).astype(F)
        C = cloth.Cloth(P, F(L * excess / (nu - 1)), rv, wrap=True, stretch=1, squash=.8, shear=.04, bend=bend, reach=(2, 4),
                        gravity=gravity, damp=.95, thick=thick, friction=.25)
        C.colliders = list(colliders)
        e0, e1 = P[0].copy(), P[-1].copy()

        def hold(c, it):
            if pin_ends:
                c.P[0] += (e0 - c.P[0]) * F(.5)
                c.P[-1] += (e1 - c.P[-1]) * F(.5)

        C.step(steps, dt=dt, callback=hold)
        P = C.P
        log('sleeve', lev, P.shape)
    return P


def tube_mesh(name, P, mat, ups=2, uv_scale=(1, 1), flip=False, puff=None):
    """Smooth mesh of a wrapped grid, with a seam of its own so that the texture closes."""
    for _ in range(ups):
        P = cloth.refine(P, wrap=True)
    nu, nv = P.shape[:2]
    if puff is not None:
        N = cloth.Cloth(P, 1, 1, wrap=True).normals()
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.arange(nv) / nv, indexing='ij')
        P = P + N * puff(u, v)[..., None]
    P = np.concatenate([P, P[:, :1]], 1)
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv + 1), indexing='ij')
    ob = geo.mesh(name, P.reshape(-1, 3), geo.grid_faces(nu, nv + 1, flip=flip), uv=np.stack([u * uv_scale[0], v * uv_scale[1]], -1).reshape(-1, 2), mat=mat)
    return ob


def band(name, c, axis, R, width, thick, mat, up=(0, 0, 1.0), squash=1.0, wobble=.02, seed=0, uv=(1, 1), flare=0.0):
    """A cuff: a soft-edged ring around an axis."""
    axis = np.asarray(axis, float)
    axis /= np.linalg.norm(axis)
    a = np.asarray(up, float) - (np.asarray(up, float) @ axis) * axis
    a /= np.linalg.norm(a)
    b = np.cross(axis, a)
    K, M = 40, 160
    th = np.linspace(0, 2 * math.pi, K, endpoint=False)
    e = .35
    sgn = lambda v, p: np.sign(v) * np.abs(v) ** p
    pr, ps = sgn(np.cos(th), .6) * thick / 2, sgn(np.sin(th), e) * width / 2
    nz = Noise(seed)
    an = np.linspace(0, 2 * math.pi, M, endpoint=False)
    w = 1 + wobble * nz(np.cos(an) * 2 + 9, np.sin(an) * 2 + 9, 0)
    rad = R * w[:, None] + pr[None] + flare * ps[None]
    P = np.asarray(c, float) + rad[..., None] * (np.cos(an)[:, None, None] * a + squash * np.sin(an)[:, None, None] * b) + ps[None, :, None] * axis
    P = np.concatenate([P, P[:1]], 0)
    P = np.concatenate([P, P[:, :1]], 1)
    u, v = np.meshgrid(np.linspace(0, 1, M + 1), np.linspace(0, 1, K + 1), indexing='ij')
    return geo.mesh(name, P.reshape(-1, 3), geo.grid_faces(M + 1, K + 1), uv=np.stack([v * uv[0], u * uv[1]], -1).reshape(-1, 2), mat=mat)


def button(name, at, normal, r, mat, thread, up=(0, 0, 1.0)):
    """A sewing button with four holes and a cross of thread."""
    from .sdf import polygonize, ellipsoid, smax, vlen, smin, cut
    n = np.asarray(normal, float)
    n /= np.linalg.norm(n)
    a = np.asarray(up, float) - (np.asarray(up, float) @ n) * n
    a /= np.linalg.norm(a)
    M = np.stack([a, np.cross(n, a), n], 1)

    def f(p):
        x, y, z = p
        q = np.sqrt(x * x + y * y)
        d = np.sqrt(np.maximum(q - F(.80), 0) ** 2 + np.maximum(np.abs(z) - F(.06), 0) ** 2) - F(.16)
        d = cut(d, vlen(x, y, z - F(1.15)) - F(1.05), F(.08))
        for sx in (-1, 1):
            for sy in (-1, 1):
                d = cut(d, np.sqrt((x - F(sx * .22)) ** 2 + (y - F(sy * .22)) ** 2) - F(.09), F(.04))
        return d
    V, Q = polygonize(f, (-1.1, -1.1, -.35), (1.1, 1.1, .35), .03)
    geo.mesh(name, V @ M.T * r + at, Q, mat=mat)
    s = np.linspace(-1, 1, 14)
    P = [np.stack([s * .24 * i, s * .24 * j, .05 + .13 * (1 - s ** 4)], 1) for i, j in ((1, 1), (1, -1))]
    V, Q, _, _ = geo.tubes(np.array(P), .05, 8)
    geo.mesh(name + '_thread', V @ M.T * r + at, Q, mat=thread)


class Arm:
    """A padded sleeve sculpted as a field: no cloth to tangle, folds are valleys drawn by noise.
    path: control points shoulder to cuff. radii along it. folds: [(place 0..1, strength), ...]"""

    def __init__(self, path, radii, folds=((.45, 1.0), (.95, .6)), depth=.16, seed=5, up=(0, 0, 1.0), n=56, wide=.16):
        self.c = geo.spline(np.asarray(path, float), n)
        self.L = float(np.linalg.norm(np.diff(self.c, axis=0), axis=1).sum())
        self.R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
        self.T, self.A, self.B = [m[0] for m in geo.frames(self.c[None], up=up)]
        self.folds, self.depth, self.nz, self.wide = folds, depth, Noise(seed), wide
        self.lo, self.hi = self.c.min(0) - self.R.max() - .5, self.c.max(0) + self.R.max() + .5

    def where(self, p):
        """distance to the path, place along it (0..1) and angle around it"""
        x, y, z = [np.asarray(a, F) for a in p]
        best = np.full(x.shape, 1e9, F)
        s = np.zeros(x.shape, F)
        c = self.c.astype(F)
        for i in range(len(c) - 1):
            ab = c[i + 1] - c[i]
            l2 = F(ab @ ab)
            px, py, pz = x - c[i, 0], y - c[i, 1], z - c[i, 2]
            t = np.clip((px * ab[0] + py * ab[1] + pz * ab[2]) / l2, 0, 1)
            d2 = (px - t * ab[0]) ** 2 + (py - t * ab[1]) ** 2 + (pz - t * ab[2]) ** 2
            m = d2 < best
            best = np.where(m, d2, best)
            s = np.where(m, i + t, s)
        i = np.minimum(s.astype(int), len(c) - 2)
        f = (s - i)[..., None]
        q = np.stack([x, y, z], -1) - (c[i] * (1 - f) + c[i + 1] * f)
        A, B = self.A.astype(F), self.B.astype(F)
        a = A[i] * (1 - f) + A[i + 1] * f
        b = B[i] * (1 - f) + B[i + 1] * f
        th = np.arctan2((q * b).sum(-1), (q * a).sum(-1))
        return np.sqrt(best), s / (len(c) - 1), th

    def __call__(self, p):
        d, s, th = self.where(p)
        r = np.interp(s, np.linspace(0, 1, len(self.R)), self.R).astype(F)
        u = s * F(self.L)
        cx, sx = np.cos(th) * r, np.sin(th) * r
        amp = F(.25)
        for at, k in self.folds:
            amp = amp + F(k) * np.exp(-((s - F(at)) * F(self.L) / F(1.25)) ** 2)
        n = self.nz(u * F(.85) + cx * F(.35), cx * F(.28), sx * F(.28))
        n2 = self.nz(u * F(1.5) - sx * F(.4), cx * F(.4) + 20, sx * F(.4))
        val = np.exp(-(n / F(self.wide)) ** 2) + F(.45) * np.exp(-(n2 / F(self.wide * .8)) ** 2)
        return d - r * (1 + F(.10) * n) + F(self.depth) * np.minimum(amp, 1.2) * val

    def colours(self, V, pal, stripe=.95):
        d, s, th = self.where(tuple(V.T))
        r = np.interp(s, np.linspace(0, 1, len(self.R)), self.R)
        k = max(3, round(2 * math.pi * self.R.mean() / stripe))
        q = (th / (2 * math.pi) * k + .015 * self.nz(s * self.L, 3, 0)) % 1
        aa = k / (2 * math.pi * r) * .03
        bd = lambda c, w: np.clip(.5 + (w / 2 - np.abs((q - c + .5) % 1 - .5)) / aa, 0, 1)[:, None]
        g, b, t = [look.lin(c) for c in pal]
        C = np.tile(g, (len(V), 1))
        C += (b - C) * bd(.30, .40)
        C += (t - C) * bd(.72, .065)
        C += (t - C) * bd(.86, .05) * .8
        m = 1 + .08 * self.nz(V[:, 0], V[:, 1], V[:, 2], f=1.4) + .05 * self.nz(V[:, 0], V[:, 1], V[:, 2], f=5.0)
        return np.clip(C * m[:, None], 0, 1)


def smooth_rows(A, sigma, axis=1):
    """Gaussian smoothing of a grid of points along one axis."""
    r = int(3 * sigma) + 1
    k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    A = np.moveaxis(np.asarray(A, float), axis, 0)
    E = np.concatenate([2 * A[:1] - A[r:0:-1], A, 2 * A[-1:] - A[-2:-r - 2:-1]])
    out = np.zeros_like(A)
    for i, w in enumerate(k):
        out += w * E[i:i + len(A)]
    return np.moveaxis(out, 0, axis)
