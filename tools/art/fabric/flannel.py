"""flannel_shape.png, flannel_patch.png: the giant's pyjamas. Run:  python -I flannel.py [--test] [--quick]

Three long panels, each cut a little off the grain, with flat-felled seams between them, a pocket cut across the stripes
with a moon embroidered on it, a row of buttonholes, two patches, a heart and two darns. The folds are sculpted first and then relaxed
as real cloth (drape.py), so that creases and puckers come out by themselves and the stripes travel with them."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
import fields
import micro
import prints
from prints import rnd
from drape import Sheet

# the patch values the shader turns into palette colours (it snaps to steps of 1/15):
#    blue with lighter ink, white with darker ink, soft blue with lighter ink
# (10, 11, 12 would leave no crumbs along the stripes when the number is read from a smaller mip level, but then both sides of a border
#  have lighter ink, and the stripes get hard edges at full size. Tried, looked worse.)
BLUE, WHITE, SOFT = 8 / 15., 15 / 15., 12 / 15.
SEAMS = ((4.6, 3, .42), (15.2, 4, .36), (25.9, 5, .40))         # x, seed, how much it wanders
CROSS = (8.5, 20.6, 29.4)                                       # every panel is pieced once
ANGLE = (.035, -.055, .02)
PHASE = (0., .7, 1.3)
BAND = .17                                                      # half the width of a flat-felled seam


# ------------------------------------------------------------------------------------------------
# cut and sewn
# ------------------------------------------------------------------------------------------------

def wander(t, seed, amp):
    rng = np.random.default_rng(seed)
    return amp * sum(rng.normal() / k * np.sin(2 * np.pi * k * t / SIZE + rng.uniform(0, 2 * np.pi)) for k in (1, 2, 3))


def cross_y(x, i):
    return CROSS[i] + .20 * np.sin(x * .55 + i * 2)


def panels(n):
    """per pixel: panel, distance to the long seams, distance to the cross seam, how far below the cross seam"""
    X, Y = grid(n)
    c = [x + wander(Y, s, a) for x, s, a in SEAMS]
    right = np.stack([(X - q) % SIZE for q in c])
    lab = right.argmin(0)
    dv = np.minimum(right.min(0), np.stack([(q - X) % SIZE for q in c]).min(0))
    Xu = np.where((lab == 2) & (X < SIZE / 2), X + SIZE, X)          # the third panel runs over the edge of the picture
    hy = np.choose(lab, [cross_y(Xu, i) for i in range(3)])
    down_ = (Y - hy) % SIZE
    return X, Y, lab, dv.astype(F), np.minimum(down_, SIZE - down_).astype(F), down_.astype(F)


def turn(p, a, c=(0, 0)):
    p = np.asarray(p, float)
    ca, sa = np.cos(a), np.sin(a)
    return np.stack([p[:, 0] * ca - p[:, 1] * sa + c[0], p[:, 0] * sa + p[:, 1] * ca + c[1]], 1)


def rounded(p, times=3, q=.18):
    """cuts the corners off a polygon"""
    p = np.asarray(p, float)
    for _ in range(times):
        n = np.roll(p, -1, 0)
        p = np.stack([p * (1 - q) + n * q, p * q + n * (1 - q)], 1).reshape(-1, 2)
    return p


def heart(r):
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    return np.stack([x, y], 1) * r / 16


def make_pieces():
    box = lambda w, h: [(-w, -h), (w, -h), (w, h), (-w, h)]
    P = [dict(name='pocket', at=(10.0, 15.1), a=-.05, poly=[(-1.78, -1.95), (1.80, -1.95), (1.74, 1.42), (0, 2.12), (-1.74, 1.42)], q=.06, thick=.060, bulge=.13, id=None, turn=np.pi / 2),
         dict(name='elbow', at=(19.5, 12.4), a=.17, poly=box(1.30, 1.62), q=.16, thick=.045, bulge=.10, id=checks, turn=.0),
         dict(name='knee', at=(31.4, 17.6), a=-.22, poly=box(1.28, 1.06), q=.14, thick=.045, bulge=.09, id=SOFT, print='dots_big', turn=.0, scale=.9),
         dict(name='heart', at=(9.6, 25.4), a=.10, poly=heart(1.12), q=None, thick=.045, bulge=.16, id=dots, turn=.2)]
    for p in P:
        q = np.array(p['poly'], float)
        if p['q']:
            q = rounded(q, 4, p['q'])
        q = turn(q, p['a'], p['at'])
        if fields_area(q) < 0:
            q = q[::-1]
        p['poly'] = q
    return P


def fields_area(q):
    n = np.roll(q, -1, 0)
    return .5 * (q[:, 0] * n[:, 1] - n[:, 0] * q[:, 1]).sum()


def sew(P, rng):
    """every stitch on the pyjamas: (cx, cy, angle, length, width, piece, kind)"""
    st = []
    fine = dict(dash_len=.205, gap=.105, width=.054)
    t = np.linspace(0, SIZE, 1200)
    for i, (x, s, a) in enumerate(SEAMS):
        c = x + wander(t, s, a)
        for o in (-.095, .095):
            fields.dash(rng, np.stack([c + o, t], 1), -1, st, kind=0, **fine)
        # the cross seam of the panel to the right of it
        x1 = SEAMS[(i + 1) % 3][0] + (SIZE if i == 2 else 0)
        q = np.linspace(x - 1.5, x1 + 1.5, 600)
        y = cross_y(q, i)
        lo = x + wander(y, s, a) + .26
        s1, a1 = SEAMS[(i + 1) % 3][1:]
        hi = x1 + wander(y, s1, a1) - .26
        m = (q > lo) & (q < hi)
        for o in (-.095, .095):
            fields.dash(rng, np.stack([q[m], y[m] + o], 1), -1, st, kind=0, **fine)
    # button band, left of the third seam
    x, s, a = SEAMS[2]
    fields.dash(rng, np.stack([x + wander(t, s, a) - 2.15, t], 1), -1, st, kind=0, **fine)
    holes = []
    for y in (3.3, 8.4, 13.5):
        holes.append((x + wander(y, s, a) - 1.12 + rng.normal(0, .03), y, np.pi / 2 + rng.normal(0, .04), .84))
    for (hx, hy, ha, L) in holes:
        R, per = .115, .062
        along = np.arange(-L / 2, L / 2 + 1e-6, per)
        for side in (-1, 1):
            for u in along:
                q = turn([(u, side * R)], ha, (hx, hy))[0]
                st.append((q[0], q[1], ha + np.pi / 2 + rng.normal(0, .06), .15 * rng.uniform(.9, 1.1), .056, -1, 5))
        for e in (-1, 1):
            for b in np.linspace(-1.2, 1.2, 6):
                q = turn([(e * (L / 2 + np.cos(b) * R), np.sin(b) * R)], ha, (hx, hy))[0]
                st.append((q[0], q[1], ha + (b if e > 0 else np.pi - b), .15, .056, -1, 5))
    for k, p in enumerate(P):
        poly = p['poly']
        if p['name'] == 'pocket':
            n0 = len(st)
            D = dict(poly=poly, corners=[0])
            for o in (.085, .20):
                fields.outline(rng, D, k, o, st, kind=0, **fine)
            local = lambda x, y: turn([(x - p['at'][0], y - p['at'][1])], -p['a'])[0]
            st[n0:] = [q for q in st[n0:] if local(q[0], q[1])[1] > -1.62]
            for v in (-1.36, -1.25):
                fields.dash(rng, turn([(-1.62, v), (0, v + .03), (1.64, v)], p['a'], p['at']), k, st, kind=0, **fine)
            # bar tacks in the upper corners
            for e in (-1, 1):
                for j in range(5):
                    q = turn([(e * (1.66 - .0 * j), -1.80 + j * .055)], p['a'], p['at'])[0]
                    st.append((q[0], q[1], p['a'], .24, .05, k, 5))
            embroider(rng, p, k, st)
        else:
            c, u = fields.resample(np.vstack([poly, poly[:1]]))
            per = .30
            n = int(u[-1] / per)
            for j in range(n):
                i = int((j + .5 + rng.normal(0, .07)) / n * (len(c) - 1))
                d = c[min(i + 5, len(c) - 1)] - c[max(i - 5, 0)]
                g = np.arctan2(d[1], d[0]) + np.pi / 2 + .38 + rng.normal(0, .10)
                st.append((c[i, 0] + rng.normal(0, .012), c[i, 1] + rng.normal(0, .012), g, rng.uniform(.26, .34), rng.uniform(.066, .080), k, 4))
    darns = [(12.5, 3.4, .10, .52, .44), (19.4, 27.6, -.16, .46, .50)]
    for (x, y, a, w, h) in darns:
        darn(rng, x, y, a, w, h, st)
    return st, holes, darns


def embroider(rng, p, k, st):
    """satin stitch: a moon on the pocket, and three stars"""
    c, R, r, o = np.array([-.12, .18]), .66, .56, np.array([.30, -.10])
    th = np.arange(.62, 2 * np.pi - .98, .062 / R)
    for b in th:
        d = np.array([np.cos(b), np.sin(b)])
        q = d @ o                                    # where the ray from the middle leaves the inner circle
        s = q * q - (o @ o - r * r)
        r0 = max(q + np.sqrt(max(s, 0)), 0)
        if R - r0 < .05:
            continue
        a_, b_ = turn([c + d * r0, c + d * (R + rng.normal(0, .008))], p['a'] + .25, p['at'])
        v = b_ - a_
        m = (a_ + b_) / 2
        st.append((m[0], m[1], np.arctan2(v[1], v[0]), np.hypot(*v) + .05, .068, k, 6))
    for (x, y, s) in ((.62, -.28, .15), (.98, .34, .11), (.42, .42, .10)):
        for j in range(3):
            q = turn([(x, y)], p['a'], p['at'])[0]
            st.append((q[0], q[1], j * np.pi / 3 + .3 * x, 2 * s, .052, k, 6))


def darn(rng, x, y, a, w, h, st):
    """a hole closed by weaving: long threads first, then short ones over every other of them"""
    nx, ny = int(2 * w / .115), int(2 * h / .115)
    put = lambda u, v, g, L: st.append((*turn([(u, v)], a, (x, y))[0], a + g + rng.normal(0, .025), L * rng.uniform(.95, 1.08), .098, -1, 7))
    us, vs = np.linspace(-w, w, nx), np.linspace(-h, h, ny)
    for u in us:
        put(u + rng.normal(0, .006), rng.normal(0, .03), np.pi / 2, 2 * h + .22 + rng.normal(0, .04))
    for j, v in enumerate(vs):
        for i in range(-1 + j % 2, nx + 1, 2):
            put(-w + i * 2 * w / (nx - 1), v + rng.normal(0, .005), 0, .175)


# ------------------------------------------------------------------------------------------------
# folds
# ------------------------------------------------------------------------------------------------

def sculpt(n, seed, count=5, warp=1.35, lean=.5, amp=.53):
    """big gentle folds that run down the cloth, wander and fade in and out"""
    X, Y = grid(n)
    w = warp * noise(n, 14, seed + 1, 1, stretch=(1, .8)) + lean * 1.5 * np.sin(2 * np.pi * Y / SIZE + seed) + .42 * noise(n, 5, seed + 2)
    f = (X + w) * count / SIZE
    f = f - np.floor(f)
    f = f + .28 * np.sin(2 * np.pi * f) / 2                      # one flank steeper than the other
    there = .5 + .5 * noise(n, 9, seed + 3, 1, stretch=(1.2, .6))
    return (amp * (.5 - .5 * np.cos(2 * np.pi * f)) ** 1.25 * sstep(-.5, 1.2, there)).astype(F)


def drape(st, P, seed, quick, B=2.2e-4, K=9e-4, more=1.25, gs=.10, ls=.30, hold=5., down_=1.6):
    n = 1024
    X, Y, lab, dv, dh, _ = panels(n)
    h0 = sculpt(n, seed)
    sx, sy = micro.slopes(h0)
    # exactly the slack these folds need, and a little more
    g = [gauss(.5 * a, .45) * more for a in (sx * sx, sx * sy, sy * sy)]
    # seams are gathered: extra cloth along them
    vary = 1 + .5 * noise(n, 2.0, seed + 12)
    g[2] = g[2] + gs * np.exp(-dv / ls) * vary
    g[0] = g[0] + gs * np.exp(-dh / ls) * vary
    for p in P:
        Xw, Yw, ix = fields.window(p['poly'], n, 1.)
        A, C = p['poly'], np.roll(p['poly'], -1, 0)
        d, i, _ = fields.seg_dist(Xw, Yw, A, C)
        D = C - A
        D = (D / np.hypot(D[:, 0], D[:, 1])[:, None]).astype(F)[i]
        e = .85 * gs * np.exp(-d / ls)
        for q, v in zip(g, (D[..., 0] ** 2, D[..., 0] * D[..., 1], D[..., 1] ** 2)):
            q[ix] += e * v
    m = np.zeros((n, n), F)

    def f(i, ix, a, b):
        d = np.hypot(np.maximum(np.abs(a) - st[i][3] / 2 + .03, 0), b)
        m[ix] = np.maximum(m[ix], np.exp(-(d / .05) ** 2))
    fields.capsules(st, n, f)
    S = Sheet(n, B=B)
    S.h = (h0 + .012 * noise(n, 1.6, seed + 9, 2)).astype(F)
    z = np.zeros((n, n), F)
    S.run(90 if quick else 260, [a.astype(F) for a in g], z, np.full((n, n), 1e9, F), (K + down_ * m).astype(F), h0, (hold * m).astype(F), log=80)
    return S.h, S.u, S.v


# ------------------------------------------------------------------------------------------------
# cloth
# ------------------------------------------------------------------------------------------------

def stripes(s, t):
    """the pyjama stripe: broad blue, white, soft blue, white, with pencil lines. s across, t along the stripes in tiles.
    Returns patch value and ink. The shader cannot soften the edge between two patch values, so the ink does it:
    it darkens the white and lightens the blue where they meet"""
    P = 2.10
    e = np.array([0, .94, 1.16, 1.88, P], F)
    s = s + .013 * (rnd(np.floor(t * 22), 3., 1.) - .5) + .02 * np.sin(t * 1.3)       # no thread ends quite where the last one did
    q = np.mod(s, P).astype(F)
    i = np.searchsorted(e, q, side='right').clip(1, 4) - 1
    val = np.array([BLUE, WHITE, SOFT, WHITE], F)[i]
    d = np.abs(q[..., None] - e).min(-1)
    soft = np.exp(-(d / .022) ** 2)
    pencil = np.zeros_like(q)
    for (x, w, a) in ((.15, .036, .75), (.79, .036, .75), (1.52, .10, .9)):
        pencil = np.maximum(pencil, a * np.clip(.5 - (np.abs(q - x) - w / 2) / .016, 0, 1))
    return val, np.maximum(soft, pencil)


def meeting(*d):
    """ink along the lines where patch values change, given distances to them"""
    return np.exp(-(np.minimum.reduce(d) / .020) ** 2)


def checks(s, t, w=.34):
    """woven gingham: white, soft blue where one stripe runs, blue and a little darker where two cross (awake, that blue turns into the
    lightest orange, and only the shade keeps it a gingham). Patch value, ink, shade"""
    a, b = np.mod(s / w, 2), np.mod(t / w, 2)
    two = (a < 1).astype(int) + (b < 1)
    near = lambda q: np.minimum(np.abs(q - 1), np.minimum(q, 2 - q)) * w
    return np.array([WHITE, SOFT, BLUE], F)[two], meeting(near(a), near(b)), np.array([1, 1, .50], F)[two]


def dots(s, t, w=.46, r=.115):
    """blue dots on white"""
    row = np.floor(t / w)
    u, v = np.mod(s / w + .5 * np.mod(row, 2), 1) - .5, np.mod(t / w, 1) - .5
    d = np.hypot(u, v) * w - r
    return np.where(d < 0, F(SOFT), F(WHITE)), meeting(np.abs(d)) * .9, F(1)


def build(seed=5, n=2048, k=2, quick=False):
    t0 = time.time()
    rng = np.random.default_rng(seed)
    P = make_pieces()
    st, holes, darns = sew(P, rng)
    print(len(st), 'stitches', flush=True)
    h, u, v = drape(st, P, seed, quick)
    print(f'  draped, {time.time() - t0:.0f} s', flush=True)
    N = n * k
    X, Y, lab, dv, dh, low = panels(N)
    H, mx, my = upsample(h, N), upsample(u, N), upsample(v, N)
    across = wrap(X - np.array([s[0] for s in SEAMS], F)[lab] - 5.3) - mx + .11 * noise(N, 7, seed + 22)
    along = low - my
    ca, sa = np.cos(np.array(ANGLE, F))[lab], np.sin(np.array(ANGLE, F))[lab]
    val, G = stripes(across * ca + along * sa + np.array(PHASE, F)[lab], along * ca - across * sa)
    dist = np.minimum(dv, dh)
    # flat-felled seam: three layers of cloth under two lines of stitches, rounded edges
    in_band = np.where(dv < BAND + .01, dv, np.where(dh < BAND, dh, 9.))
    band = np.sqrt(np.clip(1 - np.clip((in_band - BAND + .06) / .06, 0, 1) ** 2, 0, 1)).astype(F)
    lift = .055 * band
    dark = 1 - .42 * np.exp(-(np.maximum(np.minimum(dv, dh) - BAND, 0) / .05) ** 2) * (1 - band)
    smooth = gauss(h, .6)
    smooth = upsample(smooth, N)
    close = np.clip(1 - np.maximum(dist - .02, 0) / .5, 0, 1)
    for p in P:
        poly = p['poly']
        Xw, Yw, ix = fields.window(poly, N, .5)
        A, C = poly, np.roll(poly, -1, 0)
        m = fields.inside(Xw, Yw, poly)
        d, _, _ = fields.seg_dist(Xw, Yw, A, C)
        sd = np.where(m, d, -d)
        c = p['at']
        x, y = Xw - F(c[0]) - mx[ix], Yw - F(c[1]) - my[ix]
        a, shade = p['a'] + p['turn'], F(1)
        s_, t_ = x * F(np.cos(a)) + y * F(np.sin(a)), -x * F(np.sin(a)) + y * F(np.cos(a))
        if p['id'] is None:
            va, g = stripes(s_ + .47, t_)
            yy = (-(Xw - c[0]) * np.sin(p['a']) + (Yw - c[1]) * np.cos(p['a']))
            cuff = yy < -1.27
            va = np.where(cuff, F(SOFT), va)
            g = np.where(cuff, 0, g)
            extra = .030 * sstep(-1.20, -1.28, yy)
        elif callable(p['id']):
            (va, g, shade), extra = p['id'](s_, t_), 0
        else:
            va, extra = F(p['id']), 0
            g = prints.PRINTS[p['print']](s_ / p['scale'], t_ / p['scale'], .75 * SIZE / N, 7) * .95
        edge = np.sqrt(np.clip(1 - np.clip(1 - sd / .05, 0, 1) ** 2, 0, 1)) * m
        calm = sstep(.0, .7, sd) * .55
        w = H[ix]
        H[ix] = np.where(m, w * (1 - calm) + smooth[ix] * calm + F(p['bulge']) * (1 - np.exp(-np.maximum(sd, 0) / .55)), w)
        lift[ix] = np.where(m, p['thick'] * edge + extra, lift[ix])
        # a thin shadow on the side away from the light
        far, _, _ = fields.seg_dist(Xw + F(.045), Yw - F(.05), A, C)
        lee = np.where(fields.inside(Xw + F(.045), Yw - F(.05), poly), 1., np.exp(-(far / .03) ** 2))
        dk = dark[ix]
        dark[ix] = np.where(m, 1 - .25 * np.exp(-(sd / .03) ** 2), np.minimum(dk, 1 - .45 * lee * np.exp(sd / .10)) * (1 - .25 * np.exp(-(sd / .05) ** 2)))
        dark[ix] *= np.where(m, shade, 1)
        val[ix] = np.where(m, va, val[ix])
        G[ix] = np.where(m, g, G[ix])
        cl = close[ix]
        close[ix] = np.where(m, np.clip(1 - d / .42, 0, 1) * .8, np.maximum(cl, np.clip(1 - d / .42, 0, 1) * .8))
        band[ix] = np.where(m, 0, band[ix])
        if p['name'] == 'pocket':
            # the pocket gapes a little: a dark smile along its upper edge
            xx = (Xw - c[0]) * np.cos(p['a']) + (Yw - c[1]) * np.sin(p['a'])
            gape = -1.95 + .16 * np.clip(1 - (xx / 1.6) ** 2, 0, 1)
            o = sstep(.02, -.03, yy - gape) * sstep(-2.0, -1.94, yy) * (np.abs(xx) < 1.6)
            dark[ix] *= 1 - .85 * o
            lift[ix] = lift[ix] * (1 - o) - .05 * o
            G[ix] = np.where(o > .5, 0, G[ix])
    for (x, y, a, L) in holes:
        ix, Xl, Yl = stamp(N, x, y, L)
        s_, t_ = Xl * np.cos(a) + Yl * np.sin(a), -Xl * np.sin(a) + Yl * np.cos(a)
        d = np.hypot(np.maximum(np.abs(s_) - L / 2, 0), t_)
        cut = sstep(.050, .020, d * (1 + .25 * np.sin(s_ * 9)))
        dark[ix] *= 1 - .92 * cut
        lift[ix] -= .07 * cut
        lift[ix] += .03 * np.exp(-(np.maximum(d - .17, 0) / .05) ** 2)
    # brushed cloth: a soft nap that lies down along the stripes, and the twill under it
    nap = noise(N, .085, seed + 20, 2, stretch=(.75, 2.0)) * .6 + noise(N, .24, seed + 21, 1, stretch=(.8, 1.7)) * .5
    tw = micro.twill(X - mx, Y - my, 1 / 13., 3)
    fluff = np.clip(.5 + .28 * nap, 0, 1)
    white = val == F(WHITE)
    tint = np.where(white, .02 + .20 * fluff, .20 * sstep(.45, 1., fluff)).astype(F)
    G = 1 - (1 - G * (.88 + .12 * fluff)) * (1 - tint)
    Hm = H * 1.35 + lift + nap * .0016 + (tw - .5) * .0026
    ao = upsample(micro.occlusion(down(H + lift, N // 1024)), N)
    ao = np.clip(ao, 0, 1) ** 1.6 * dark * (1 - .05 * (1 - fluff))
    sx, sy = micro.slopes(Hm)
    cover = np.zeros((N, N), F)
    micro.lay_threads(st, H + lift, sx, sy, cover, ao)
    r, g = micro.pack_normals(sx, sy, k)
    lo, hi = np.percentile(H, .3), np.percentile(H, 99.7)
    shape = np.dstack([r, g, down((H - lo) / (hi - lo), k).clip(0, 1), down(cover, k)])
    patch = np.dstack([val[k // 2::k, k // 2::k], down(G, k).clip(0, 1), down(ao, k).clip(0, 1), down(close, k)])
    print(f'flannel built in {time.time() - t0:.0f} s', flush=True)
    return shape, patch


if __name__ == '__main__':
    quick = '--quick' in sys.argv
    shape, patch = build(quick=quick)
    where = work if quick or '--test' in sys.argv else out
    save(where('flannel_shape.png'), shape)
    save_patch(where('flannel_patch.png'), patch)
