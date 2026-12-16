"""Rasterises patches and stitches: distances to seams, patch-local coordinates, pins and threads."""
import numpy as np
from common import *


def seg_dist(X, Y, A, B):
    """distance from grid points to a polyline given by segment starts A and ends B; returns d, index, t"""
    best = np.full(X.shape, 1e9, F)
    idx = np.zeros(X.shape, np.int16)
    tt = np.zeros(X.shape, F)
    for i in range(len(A)):
        ax, ay = A[i]
        dx, dy = B[i] - A[i]
        L2 = dx * dx + dy * dy + 1e-12
        t = np.clip(((X - F(ax)) * F(dx) + (Y - F(ay)) * F(dy)) / F(L2), 0, 1)
        e = (X - F(ax) - t * F(dx)) ** 2 + (Y - F(ay) - t * F(dy)) ** 2
        m = e < best
        best = np.where(m, e, best)
        idx[m] = i
        tt = np.where(m, t, tt)
    return np.sqrt(best), idx, tt


def inside(X, Y, poly):
    A = poly
    B = np.roll(poly, -1, 0)
    c = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(A, B):
        if ay == by:
            continue
        m = (ay > Y) != (by > Y)
        xi = (bx - ax) * (Y - ay) / (by - ay) + ax
        c ^= m & (X < xi)
    return c


def window(poly, n, pad=.15):
    """pixel window (unwrapped) that contains a polygon; returns X, Y in tiles and wrapped index arrays"""
    s = n / SIZE
    x0, y0 = np.floor((poly.min(0) - pad) * s).astype(int)
    x1, y1 = np.ceil((poly.max(0) + pad) * s).astype(int)
    xs = np.arange(x0, x1)
    ys = np.arange(y0, y1)
    X, Y = np.meshgrid(((xs + .5) / s).astype(F), ((ys + .5) / s).astype(F))
    return X, Y, np.ix_(ys % n, xs % n)


def raster(patches, n):
    """per pixel: patch index, distance to the nearest seam, direction of that seam"""
    lab = np.full((n, n), -1, np.int16)
    dist = np.zeros((n, n), F)
    tx = np.zeros((n, n), F)
    ty = np.zeros((n, n), F)

    def one(k):
        poly = patches[k]['poly']
        X, Y, ix = window(poly, n)
        A, B = poly, np.roll(poly, -1, 0)
        d, i, t = seg_dist(X, Y, A, B)
        m = inside(X, Y, poly)
        D = B - A
        D = D / (np.hypot(D[:, 0], D[:, 1])[:, None] + 1e-9)
        return k, ix, m, d, D[i, 0].astype(F), D[i, 1].astype(F)

    with ThreadPoolExecutor(WORKERS) as ex:
        for k, ix, m, d, ux, uy in ex.map(one, range(len(patches))):
            for dst, src in ((lab, k), (dist, d), (tx, ux), (ty, uy)):
                a = dst[ix]
                a[m] = src if np.isscalar(src) else src[m]
                dst[ix] = a
    # a few pixels may fall between two polygons through rounding
    hole = lab < 0
    it = 0
    while hole.any() and it < 8:
        for ax in (0, 1):
            for s in (1, -1):
                r = np.roll(lab, s, ax)
                f = (lab < 0) & (r >= 0)
                lab[f] = r[f]
        hole = lab < 0
        it += 1
    return lab, dist, tx, ty


# ------------------------------------------------------------------------------------------------
# stitches: (cx, cy, angle, length, width, patch, kind)
# ------------------------------------------------------------------------------------------------

def resample(c, step=.02):
    d = np.hypot(*np.diff(c, axis=0).T)
    s = np.concatenate([[0], np.cumsum(d)])
    n = max(2, int(s[-1] / step))
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, c[:, 0]), np.interp(u, s, c[:, 1])], 1), u


def poly_dist(p, poly):
    """distance of points (k, 2) to a closed polygon"""
    A = poly
    D = np.roll(poly, -1, 0) - A
    L2 = (D ** 2).sum(1) + 1e-12
    v = p[:, None, :] - A[None]
    t = np.clip((v * D[None]).sum(2) / L2, 0, 1)
    e = v - D[None] * t[..., None]
    return np.sqrt((e ** 2).sum(2)).min(1)


def points_inside(p, poly):
    return inside(p[:, 0], p[:, 1], poly)


def dash(rng, c, pid, out_list, dash_len=.35, gap=.2, width=.09, kind=0, min_len=.3):
    """running stitch along a polyline"""
    c, u = resample(c)
    L = u[-1]
    if L < min_len:
        return
    n = max(1, int(round((L) / (dash_len + gap))))
    pitch = L / n
    for i in range(n):
        m = (i + .5 + rng.normal(0, .045)) * pitch
        ln = dash_len * pitch / (dash_len + gap) * rng.uniform(.86, 1.13)
        a, b = m - ln / 2, m + ln / 2
        pa = np.array([np.interp(a, u, c[:, 0]), np.interp(a, u, c[:, 1])])
        pb = np.array([np.interp(b, u, c[:, 0]), np.interp(b, u, c[:, 1])])
        pa = pa + rng.normal(0, .011, 2)
        pb = pb + rng.normal(0, .011, 2)
        ctr = (pa + pb) / 2
        d = pb - pa
        out_list.append((ctr[0], ctr[1], np.arctan2(d[1], d[0]), np.hypot(*d), width * rng.uniform(.92, 1.1), pid, kind))


def runs(ok):
    """start/end indices of True runs"""
    e = np.diff(np.concatenate([[0], ok.astype(int), [0]]))
    return list(zip(np.where(e == 1)[0], np.where(e == -1)[0]))


def outline(rng, P, pid, off, out_list, kind=0, **k):
    """stitches parallel to every side, off tiles inside the seam"""
    poly, cs = P['poly'], P['corners']
    n = len(poly)
    for a, i0 in enumerate(cs):
        i1 = cs[(a + 1) % len(cs)]
        ids = [(i0 + j) % n for j in range(((i1 - i0) % n or n) + 1)]
        c, u = resample(poly[ids])
        t = np.gradient(c, axis=0)
        t /= np.hypot(t[:, 0], t[:, 1])[:, None] + 1e-9
        nrm = np.stack([-t[:, 1], t[:, 0]], 1)      # polygons run clockwise on screen (y down): inside is here
        p = c + nrm * off
        ok = (poly_dist(p, poly) > off * .97 - .004) & points_inside(p, poly)
        for (r0, r1) in runs(ok):
            if r1 - r0 > 8:
                dash(rng, p[r0:r1], pid, out_list, kind=kind, **k)


def clip_dash(rng, c, P, pid, margin, out_list, kind=1, **k):
    """stitches along a free curve where it runs inside a patch, margin tiles away from the seams"""
    c, u = resample(c)
    ok = points_inside(c, P['poly'])
    if not ok.any():
        return
    d = np.zeros(len(c))
    d[ok] = poly_dist(c[ok], P['poly'])
    for (r0, r1) in runs(ok & (d > margin)):
        if r1 - r0 > 20:
            dash(rng, c[r0:r1], pid, out_list, kind=kind, **k)


def capsules(st, n, fn, pad=.25):
    """calls fn(index, window index, along, across) for every stitch; along/across in tiles, along 0 in the middle"""
    s = n / SIZE
    for i, (cx, cy, a, ln, w, pid, kind) in enumerate(st):
        r = ln / 2 + pad
        xs = np.arange(int(np.floor((cx - r) * s)), int(np.ceil((cx + r) * s)))
        ys = np.arange(int(np.floor((cy - r) * s)), int(np.ceil((cy + r) * s)))
        X, Y = np.meshgrid((xs + .5) / s - cx, (ys + .5) / s - cy)
        ca, sa = np.cos(a), np.sin(a)
        fn(i, np.ix_(ys % n, xs % n), (X * ca + Y * sa).astype(F), (-X * sa + Y * ca).astype(F))
