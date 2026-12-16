"""From a draped sheet to the finished maps: weave, prints that follow the cloth, sewing thread, occlusion, normals."""
import numpy as np
from common import *
import fields
import prints
from prints import rnd, cov


# ------------------------------------------------------------------------------------------------
# cloth
# ------------------------------------------------------------------------------------------------

def weave(x, y, p, seed=0.):
    """plain weave, height about 0..1; p = distance between threads in tiles"""
    u, v = x / p, y / p
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu - .5, v - iv - .5
    tu = .86 + .22 * rnd(iu, seed, 1.)      # no two threads are equally thick
    tv = .86 + .22 * rnd(iv, seed, 2.)
    a = .5 * np.cos(np.pi * (v - .5 + iu)) + .62 * np.sqrt(np.clip(1 - (fu * 2 / tu) ** 2, 0, 1))
    b = -.5 * np.cos(np.pi * (u - .5 + iv)) + .62 * np.sqrt(np.clip(1 - (fv * 2 / tv) ** 2, 0, 1))
    a = a * tu
    b = b * tv
    return np.clip((np.maximum(a, b) + .1) / 1.2, 0, 1).astype(F)


def vnoise(x, y, seed):
    """smooth value noise on the integer lattice, 0..1"""
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    a = rnd(i, j, seed) * (1 - f) + rnd(i + 1, j, seed) * f
    b = rnd(i, j + 1, seed) * (1 - f) + rnd(i + 1, j + 1, seed) * f
    return (a * (1 - g) + b * g).astype(F)


def cotton(x, y, p, seed=0.):
    """hand-woven cotton: the over and under of the weave comes and goes, single threads run thick or thin for a while"""
    w = weave(x, y, p, seed)
    q = p * .92
    warp = vnoise(x / q, y / (q * 11) + seed, seed + 1.)
    weft = vnoise(y / q, x / (q * 11) + seed, seed + 2.)
    show = .35 + .65 * vnoise(x / .55, y / .55, seed + 3.)
    return np.clip(.5 + (w - .55) * show * .9 + (warp + weft - 1.) * .55, 0, 1).astype(F)


def twill(x, y, p, seed=0.):
    """2/2 twill: soft diagonal ribs, for flannel"""
    u, v = x / p, y / p
    d = (u + v) / 2
    rib = .5 + .5 * np.cos(2 * np.pi * d + .7 * np.sin(np.pi * (u - v)))
    n = .85 + .3 * rnd(np.floor(d), np.floor((u - v) / 2), seed)
    return (rib * n).astype(F)


# ------------------------------------------------------------------------------------------------
# occlusion
# ------------------------------------------------------------------------------------------------

def occlusion(h, reach=.9, dirs=12, steps=9, strength=1.):
    """how much of the sky every point of a height field sees (horizon search on a torus), 1 = all of it"""
    n = h.shape[0]
    s = n / SIZE
    acc = np.zeros_like(h)
    rs = reach * (np.arange(1, steps + 1) / steps) ** 1.8
    rs = np.maximum(rs, np.arange(1, steps + 1) / s)

    def one(d):
        a = 2 * np.pi * (d + .5) / dirs
        best = np.zeros_like(h)
        for r in rs:
            dx, dy = int(round(r * np.cos(a) * s)), int(round(r * np.sin(a) * s))
            if dx == 0 and dy == 0:
                continue
            L = np.hypot(dx, dy) / s
            e = (np.roll(h, (-dy, -dx), (0, 1)) - h) * F(strength / L)
            fade = 1 - .6 * (L / reach) ** 2
            np.maximum(best, e * F(fade), out=best)
        return 1 / (1 + best * best)            # cos^2 of the horizon angle
    with ThreadPoolExecutor(min(6, WORKERS)) as ex:
        for c in ex.map(one, range(dirs)):
            acc += c
    return acc / dirs


# ------------------------------------------------------------------------------------------------
# sewing thread
# ------------------------------------------------------------------------------------------------

def lay_threads(st, H, sx, sy, cover, dark, twist=.085, bulge=1.15):
    """draws every stitch into slope maps (sx, sy), height H, coverage and contact shadow. All N x N, changed in place."""
    N = H.shape[0]
    s = N / SIZE
    for i, (cx, cy, ang, ln, w, pid, kind) in enumerate(st):
        pad = .13
        r = ln / 2 + pad
        xs = np.arange(int(np.floor((cx - r) * s)), int(np.ceil((cx + r) * s)))
        ys = np.arange(int(np.floor((cy - r) * s)), int(np.ceil((cy + r) * s)))
        ix = np.ix_(ys % N, xs % N)
        X, Y = np.meshgrid(((xs + .5) / s - cx).astype(F), ((ys + .5) / s - cy).astype(F))
        ca, sa = np.cos(ang), np.sin(ang)
        a, b = X * ca + Y * sa, -X * sa + Y * ca
        R = w / 2
        # a fat thread: a little thinner where it dives into the cloth, with a slight bow
        bow = .012 * np.sin(i * 2.7)
        b = b - bow * (1 - (2 * a / ln) ** 2)
        q = np.clip(np.abs(a) / (ln / 2), 0, 1)
        Ra = R * (1 - .22 * q ** 4)
        ex = np.maximum(np.abs(a) - (ln / 2 - R * .9), 0)
        d = np.hypot(ex * .95, b)
        t = np.clip(d / Ra, 0, 1)
        prof = np.sqrt(np.clip(1 - t * t, 0, 1))
        # two plies twisted round each other
        ph = (a * np.cos(.62) + b * 1.25) / twist + rnd(i, 3, 1.)
        ply = np.abs(np.sin(np.pi * ph))
        arch = np.sqrt(np.clip(1 - (np.abs(a) / (ln / 2 + .01)) ** 3, 0, 1))
        T = (Ra * bulge * prof * (.80 + .20 * ply) + .035 * arch).astype(F)
        gy, gx = np.gradient(T, 1 / s)
        m = cov(d - Ra, .9 / s)
        c0 = (int(cy * s) % N, int(cx * s) % N)
        h0 = H[c0]
        tx, ty = .45 * sx[c0], .45 * sy[c0]
        lim = 2.6
        gx, gy = np.clip(gx, -lim, lim), np.clip(gy, -lim, lim)
        sx[ix] = sx[ix] * (1 - m) + (gx + tx) * m
        sy[ix] = sy[ix] * (1 - m) + (gy + ty) * m
        H[ix] = H[ix] * (1 - m) + np.maximum(h0 + T, H[ix]) * m
        cover[ix] = np.maximum(cover[ix], m)
        # contact shadow and the little holes at both ends
        sh = .42 * np.exp(-(np.maximum(d - Ra, 0) / .035) ** 2)
        e = np.hypot(np.abs(a) - ln / 2 - .012, b)
        sh = np.maximum(sh, .62 * np.exp(-(e / .042) ** 2))
        inner = 1 - .50 * (1 - prof) ** 1.5 - .22 * (1 - ply) ** 2     # the thread's own shading
        dark[ix] = dark[ix] * ((1 - sh) * (1 - m) + inner * m)


def slopes(H):
    """central differences on the torus, in height per tile; y positive downwards"""
    N = H.shape[0]
    k = F(N / SIZE / 2)
    sx, sy = np.empty_like(H), np.empty_like(H)

    def f(r):
        a = H[r]
        sx[r] = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) * k
        i = np.arange(r.start, r.stop)
        sy[r] = (H[(i + 1) % N] - H[(i - 1) % N]) * k
    threads(f, N)
    return sx, sy


def pack_normals(sx, sy, k, gain=1.):
    """slopes to mean normals on the final grid; returns R, G as 0..1 (right and up are positive)"""
    N = sx.shape[0]
    nx, ny = np.empty_like(sx), np.empty_like(sx)

    def f(r):
        x, y = sx[r] * gain, sy[r] * gain
        i = 1 / np.sqrt(1 + x * x + y * y)
        nx[r] = -x * i
        ny[r] = y * i
    threads(f, N)
    return .5 + .5 * down(nx, k), .5 + .5 * down(ny, k)


def finish(patches, st, h, ux, uy, n, k, seed, weave_pitch=1 / 14., weave_amp=.0042, relief=1.35):
    N = n * k
    lab, dist, _, _ = fields.raster(patches, N)
    H = upsample(h, N)
    mx, my = upsample(ux, N), upsample(uy, N)
    G = np.zeros((N, N), F)
    W = np.zeros((N, N), F)
    aa = .75 / (N / SIZE)

    def one(i):
        p = patches[i]
        X, Y, ix = fields.window(p['poly'], N, .05)
        m = lab[ix] == i
        # the print is fixed to the cloth, and the cloth has moved
        x = X - mx[ix]
        y = Y - my[ix]
        c0 = p['poly'].mean(0)
        x, y = x - F(c0[0]), y - F(c0[1])
        a = p['turn'] if 'turn' in p else 0.
        ca, sa = F(np.cos(a)), F(np.sin(a))
        s = F(1 / p.get('scale', 1.))
        u, v = x * ca + y * sa, -x * sa + y * ca
        off = np.array([rnd(i, 1, 5.), rnd(i, 2, 5.)]) * 7
        g = prints.PRINTS[p['print']](u * s + F(off[0]), v * s + F(off[1]), aa * s, i % 97)
        w = cotton(u, v, weave_pitch, i % 89)
        return ix, m, g, w

    with ThreadPoolExecutor(WORKERS) as ex:
        for ix, m, g, w in ex.map(one, range(len(patches))):
            a = G[ix]
            a[m] = g[m]
            G[ix] = a
            a = W[ix]
            a[m] = w[m]
            W[ix] = a
    # seams are folded edges: a tight crease right on the line, weave and ink vanish in it
    crease = np.exp(-(dist / .028) ** 2)
    calm = 1 - .8 * np.exp(-(dist / .05) ** 2)
    worn = .94 + .06 * noise(N, .5, seed + 31, 2).clip(-1.5, 1)
    G = G * worn * (.82 + .18 * sstep(.15, .75, W))
    # the relief is a little stronger than life: the shader is gentle with it
    # and the stuffing is tucked in towards them
    tuck = np.exp(-(dist / .075) ** 2)
    Hm = H * F(relief) + (W - .5) * calm * F(weave_amp) - .030 * crease - .040 * tuck
    ao = occlusion(down(H - .03 * crease, N // 1024) if N > 1024 else H)
    ao = upsample(ao, N)
    ao = np.clip(ao, 0, 1) ** 1.7 * (1 - .09 * (1 - W) * calm) * (1 - .45 * crease) * (1 - .50 * tuck) * (1 - .30 * np.exp(-(dist / .18) ** 2))
    sx, sy = slopes(Hm)
    cover = np.zeros((N, N), F)
    lay_threads(st, H, sx, sy, cover, ao)
    r, g = pack_normals(sx, sy, k)
    lo, hi = np.percentile(H, .02), np.percentile(H, 99.98)
    shape = np.dstack([r, g, down((H - lo) / (hi - lo), k).clip(0, 1), down(cover, k)])
    R = np.array([p['R'] for p in patches], F)[lab]
    R = R[k // 2::k, k // 2::k]                        # no mixing of two patches in one pixel
    close = np.clip(1 - dist / .5, 0, 1)
    patch = np.dstack([R, down(G, k), down(ao, k), down(close, k)])
    return shape, patch
