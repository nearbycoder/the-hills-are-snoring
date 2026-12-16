"""Signed distance functions on numpy arrays, and turning them into meshes.

A field is a function f(p) -> d where p is a tuple (x, y, z) of float32 arrays. Negative is inside.
"""
from concurrent.futures import ThreadPoolExecutor
import math
import os
import numpy as np

F = np.float32
WORKERS = max(4, (os.cpu_count() or 8) - 4)


# ------------------------------------------------------------------ combining
def smin(a, b, k):
    """Union with a soft weld of width k."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * F(.25)


def smax(a, b, k):
    return -smin(-a, -b, k)


def cut(a, b, k):
    """a without b, with a soft lip of width k."""
    return smax(a, -b, k)


def unions(k, *ds):
    d = ds[0]
    for e in ds[1:]:
        d = smin(d, e, k)
    return d


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ shapes
def vlen(x, y, z):
    return np.sqrt(x * x + y * y + z * z)


def sphere(p, c, r):
    return vlen(p[0] - F(c[0]), p[1] - F(c[1]), p[2] - F(c[2])) - F(r)


def ellipsoid(p, c, r):
    x, y, z = p[0] - F(c[0]), p[1] - F(c[1]), p[2] - F(c[2])
    a, b, c_ = F(1 / r[0]), F(1 / r[1]), F(1 / r[2])
    k0 = vlen(x * a, y * b, z * c_)
    k1 = vlen(x * a * a, y * b * b, z * c_ * c_)
    return k0 * (k0 - 1) / np.maximum(k1, F(1e-6))


def capsule(p, a, b, r):
    return roundcone(p, a, b, r, r)


def roundcone(p, a, b, ra, rb):
    """Capsule whose radius changes linearly from a to b (close enough to exact for our use)."""
    a = np.asarray(a, F)
    b = np.asarray(b, F)
    ba = b - a
    L = F(max(float(ba @ ba), 1e-9))
    x, y, z = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    t = np.clip((x * ba[0] + y * ba[1] + z * ba[2]) / L, 0, 1)
    d = vlen(x - t * ba[0], y - t * ba[1], z - t * ba[2])
    return d - (F(ra) + t * F(rb - ra))


def tube(p, pts, radii, k=0.0):
    """Union of round cones along a polyline."""
    pts = np.asarray(pts, F)
    if np.isscalar(radii):
        radii = [radii] * len(pts)
    d = None
    for i in range(len(pts) - 1):
        e = roundcone(p, pts[i], pts[i + 1], radii[i], radii[i + 1])
        d = e if d is None else (np.minimum(d, e) if k <= 0 else smin(d, e, k))
    return d


def box(p, c, half, r):
    """Box with rounded edges (r is part of the half sizes)."""
    x = np.abs(p[0] - F(c[0])) - F(half[0] - r)
    y = np.abs(p[1] - F(c[1])) - F(half[1] - r)
    z = np.abs(p[2] - F(c[2])) - F(half[2] - r)
    o = vlen(np.maximum(x, 0), np.maximum(y, 0), np.maximum(z, 0))
    return o + np.minimum(np.maximum(x, np.maximum(y, z)), 0) - F(r)


def torus(p, c, axis_rows, R, r):
    """Ring in the plane of the first two rows of axis_rows."""
    q = to_local(p, c, axis_rows)
    s = np.sqrt(q[0] ** 2 + q[1] ** 2) - F(R)
    return np.sqrt(s * s + q[2] ** 2) - F(r)


# ------------------------------------------------------------------ moving things about
def to_local(p, origin, rows):
    """Coordinates of p in a frame given by its origin and its axes as rows."""
    m = np.asarray(rows, F)
    x, y, z = p[0] - F(origin[0]), p[1] - F(origin[1]), p[2] - F(origin[2])
    return (x * m[0, 0] + y * m[0, 1] + z * m[0, 2],
            x * m[1, 0] + y * m[1, 1] + z * m[1, 2],
            x * m[2, 0] + y * m[2, 1] + z * m[2, 2])


def rot(axis, deg):
    """Rotation matrix about 'x', 'y', 'z' or any vector."""
    if isinstance(axis, str):
        axis = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * (K @ K)


class Placed:
    """A field living in its own space, moved into the world: world = R @ local * s + t."""

    def __init__(self, fn, R=np.eye(3), t=(0, 0, 0), s=1.0):
        self.fn, self.R, self.t, self.s = fn, np.asarray(R, float), np.asarray(t, float), float(s)

    def __call__(self, p):
        q = to_local(p, self.t, self.R.T / self.s)
        return self.fn(q) * F(self.s)

    def out(self, pts):
        return (np.asarray(pts, float) @ self.R.T) * self.s + self.t

    def into(self, pts):
        return ((np.asarray(pts, float) - self.t) @ self.R) / self.s

    def turn(self, dirs):
        return np.asarray(dirs, float) @ self.R.T


# ------------------------------------------------------------------ noise
class Noise:
    """Smooth value noise in 1 to 3 dimensions, roughly -1..1, deterministic."""

    def __init__(self, seed=0, n=32):
        self.n = n
        self.g = np.random.default_rng(seed).uniform(-1, 1, (n, n, n)).astype(F)

    def __call__(self, x, y=0., z=0., f=1.0):
        n = self.n
        x, y, z = np.broadcast_arrays(np.asarray(x, F) * F(f), np.asarray(y, F) * F(f), np.asarray(z, F) * F(f))
        xi, yi, zi = np.floor(x), np.floor(y), np.floor(z)
        a, b, c = x - xi, y - yi, z - zi
        a, b, c = [t * t * t * (t * (t * 6 - 15) + 10) for t in (a, b, c)]
        xi, yi, zi = [(t.astype(np.int64)) % n for t in (xi, yi, zi)]
        xj, yj, zj = (xi + 1) % n, (yi + 1) % n, (zi + 1) % n
        g = self.g
        l = lambda u, v, t: u + (v - u) * t
        return l(l(l(g[xi, yi, zi], g[xj, yi, zi], a), l(g[xi, yj, zi], g[xj, yj, zi], a), b),
                 l(l(g[xi, yi, zj], g[xj, yi, zj], a), l(g[xi, yj, zj], g[xj, yj, zj], a), b), c)

    def fbm(self, x, y=0., z=0., f=1.0, octaves=4, gain=.5):
        s, amp, tot = 0, 1.0, 0
        for o in range(octaves):
            s = s + amp * self(np.asarray(x) + 17.3 * o, np.asarray(y) + 5.1 * o, np.asarray(z) - 9.7 * o, f=f * 2 ** o)
            tot += amp
            amp *= gain
        return s / tot


# ------------------------------------------------------------------ surfaces
def polygonize(fn, lo, hi, h, block=40, slack=1.7):
    """Mesh of the zero surface of fn inside the box lo..hi with voxels of size h.
    Returns (vertices Nx3 float32, quads Mx4 int32)."""
    import openvdb
    lo = np.asarray(lo, float)
    hi = np.asarray(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 2
    nb = -(-n // block)
    far = F(4 * h)
    cen = [(lo[a] + (np.arange(nb[a]) + .5) * block * h).astype(F) for a in range(3)]
    X, Y, Z = np.meshgrid(*cen, indexing='ij')
    dc = fn((X, Y, Z))
    reach = block * h * math.sqrt(3) / 2 * slack
    dense = np.empty(tuple(n), F)
    ax = [(lo[a] + np.arange(n[a]) * h).astype(F) for a in range(3)]
    jobs = []
    for i, j, k in np.ndindex(*nb):
        sl = tuple(slice(b * block, min((b + 1) * block, m)) for b, m in zip((i, j, k), n))
        if abs(dc[i, j, k]) > reach:
            dense[sl] = far if dc[i, j, k] > 0 else -far
        else:
            jobs.append(sl)

    def work(sl):
        P = np.meshgrid(ax[0][sl[0]], ax[1][sl[1]], ax[2][sl[2]], indexing='ij')
        dense[sl] = np.clip(fn(tuple(P)), -far, far)

    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(work, jobs))
    # close the surface at the box
    for a in range(3):
        for e in (0, -1):
            sl = [slice(None)] * 3
            sl[a] = e
            dense[tuple(sl)] = np.maximum(dense[tuple(sl)], F(.5 * h))
    g = openvdb.FloatGrid(float(far))
    g.copyFromArray(dense)
    pts, quads = g.convertToQuads(0.0)
    V = np.asarray(pts, float) * h + lo
    Q = np.asarray(quads, np.int64)
    return V.astype(F), Q


def grad(fn, P, e=1e-3):
    """Unit gradient at Nx3 points."""
    P = np.asarray(P, np.float64)
    out = np.empty_like(P)
    for a in range(3):
        q = P.copy()
        q[:, a] += e
        r = P.copy()
        r[:, a] -= e
        out[:, a] = fn(tuple(q.T)) - fn(tuple(r.T))
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def project(fn, P, D=None, steps=60, far=4.0):
    """March points along directions D (or down the gradient) onto the surface. Returns points and normals."""
    P = np.array(P, np.float64).reshape(-1, 3)
    if D is not None:
        D = np.broadcast_to(np.asarray(D, np.float64), P.shape)
        D = D / np.linalg.norm(D, axis=1, keepdims=True)
        t = np.zeros(len(P))
        for _ in range(steps):
            d = fn(tuple((P + D * t[:, None]).T))
            t = np.minimum(t + d * .8, far)
        P = P + D * t[:, None]
    else:
        for _ in range(12):
            P = P - grad(fn, P) * np.asarray(fn(tuple(P.T)))[:, None] * .9
    return P, grad(fn, P, 2e-3)


class Sampled:
    """A field sampled on a grid once, then cheap to look up with its gradient (for cloth and yarn)."""

    def __init__(self, fn, lo, hi, h):
        self.lo = np.asarray(lo, F)
        self.h = F(h)
        n = np.ceil((np.asarray(hi, float) - np.asarray(lo, float)) / h).astype(int) + 1
        self.n = n
        self.d = np.empty(tuple(n), F)
        ax = [(self.lo[a] + np.arange(n[a]) * h).astype(F) for a in range(3)]
        step = 24

        def work(i):
            P = np.meshgrid(ax[0][i:i + step], ax[1], ax[2], indexing='ij')
            self.d[i:i + step] = fn(tuple(P))

        with ThreadPoolExecutor(WORKERS) as ex:
            list(ex.map(work, range(0, n[0], step)))

    def __call__(self, P):
        """P: (..., 3). Returns distance and unit gradient."""
        q = (P - self.lo) / self.h
        i = np.clip(np.floor(q).astype(np.int32), 0, self.n - 2)
        f = np.clip(q - i, 0, 1).astype(F)
        ix, iy, iz = i[..., 0], i[..., 1], i[..., 2]
        a, b, c = f[..., 0], f[..., 1], f[..., 2]
        D = self.d
        flat = D.ravel()
        sy, sz = D.shape[1] * D.shape[2], D.shape[2]
        base = ix.astype(np.int64) * sy + iy * sz + iz
        c000, c001 = flat[base], flat[base + 1]
        c010, c011 = flat[base + sz], flat[base + sz + 1]
        c100, c101 = flat[base + sy], flat[base + sy + 1]
        c110, c111 = flat[base + sy + sz], flat[base + sy + sz + 1]
        u0, u1 = c000 + (c100 - c000) * a, c001 + (c101 - c001) * a
        v0, v1 = c010 + (c110 - c010) * a, c011 + (c111 - c011) * a
        w0, w1 = u0 + (v0 - u0) * b, u1 + (v1 - u1) * b
        d = w0 + (w1 - w0) * c
        gz = w1 - w0
        gy = (v0 - u0) * (1 - c) + (v1 - u1) * c
        x0 = (c100 - c000) * (1 - b) + (c110 - c010) * b
        x1 = (c101 - c001) * (1 - b) + (c111 - c011) * b
        gx = x0 * (1 - c) + x1 * c
        g = np.stack([gx, gy, gz], -1)
        g /= np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)
        return d, g


class MeshField(Sampled):
    """Distance field of a closed mesh, looked up like Sampled."""

    def __init__(self, V, Q, h, band=8.0, flip=False):
        import openvdb
        V = np.asarray(V, np.float32)
        lo = V.min(0) - band * h
        hi = V.max(0) + band * h
        n = np.ceil((hi - lo) / h).astype(int) + 1
        Q = np.asarray(Q, np.int32)
        g = openvdb.FloatGrid.createLevelSetFromPolygons(((V - lo) / h).astype(np.float32), quads=Q.astype(np.uint32), halfWidth=float(band - 1))
        d = np.empty(tuple(n), np.float32)
        g.copyToArray(d)
        self.lo, self.h, self.n, self.d = lo.astype(F), F(h), n, d * F(h)
