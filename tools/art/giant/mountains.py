"""mountains_asleep.png, 4096 x 1024, tiles sideways: a far range at first light. Look twice: five giants under their own quilts.

blender -b --factory-startup -P tools/art/giant/mountains.py -- [scale=1.0] [samples=128] [fresh] [finish] [only=abcde] [x0=0 x1=60]
fresh: simulate the hair again. finish: no rendering, only haze and the last step from the raw pictures.
keep: do not build again, only new light and a new rendering (for a Blender that still has the scene in it).
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from lib import env, sdf, geo, look, mats, parts, quilt, hair, head, body, foot, tiny, sleeper, finish
from lib.sdf import F, rot, smin, smax, cut
from lib.env import say, cached

A = env.args(globals().get('ARGS'))
W = A['words']
FRESH = 'fresh' in W
SCALE = A.get('scale', 1.0)
SAMPLES = A.get('samples', 128)
ONLY = A.get('only', 'abcdefgt')
BIG = SCALE > .6
# The picture in units. The hills of the game cover its lower 40 percent and a low camera cuts off the uppermost quarter, so all faces lie between. FLOOR is the height of the lower edge.
# EDGE: rendered more on both sides and blended, so that it tiles.
WIDE, HIGH, FLOOR = 72.0, 18.0, -4.5
EDGE = 88 * WIDE / 4096

# ------------------------------------------------------------------ colours
QUILTS = [
    ['#7F8DB8', '#8F9CC6', '#7690B0', '#A4AAD0', '#8C86B8'],
    ['#9AA6CE', '#8795C2', '#A9B2D8', '#7E8AB8', '#B6B4DA'],
    ['#A58FBC', '#B7A0C6', '#9486B4', '#C6B0CE', '#8E94BE'],
    ['#7FA0B4', '#93AEC0', '#7C93B2', '#A8BCCB', '#8AA0B8'],
    ['#9A82AE', '#AF94BA', '#8B84B0', '#C2A8C4', '#A090BC'],
]
SKIN = {k: look.lin(c) for k, c in dict(skin='#C6AEC6', blush='#C592AC', lip='#B283A2', deep='#75588A', freckle='#A688AC', nail='#D6C2D6').items()}
DARK, THREAD, SNOW = '#6A588A', '#DCD6EC', '#F1EDF8'


# ------------------------------------------------------------------ tools
def dashes(sheet, rng, r=.05):
    """running stitches drawn on the sheet, 0..1"""
    M = np.zeros((sheet.nx, sheet.ny), F)
    for a, b in sheet.stitches(rng, off=.22, length=.36, gap=.22):
        lo = np.maximum(((np.minimum(a, b) - r * 2) * sheet.ppu).astype(int), 0)
        hi = np.minimum(((np.maximum(a, b) + r * 2) * sheet.ppu).astype(int) + 2, [sheet.nx, sheet.ny])
        if (hi <= lo).any():
            continue
        x, y = np.meshgrid((np.arange(lo[0], hi[0]) + .5) / sheet.ppu, (np.arange(lo[1], hi[1]) + .5) / sheet.ppu, indexing='ij')
        ab = b - a
        t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1])
        M[lo[0]:hi[0], lo[1]:hi[1]] = np.maximum(M[lo[0]:hi[0], lo[1]:hi[1]], np.clip((r - d) * sheet.ppu + .5, 0, 1))
    return M


def patchwork(name, sheet, rng):
    col = sheet.albedo(QUILTS)
    m = dashes(sheet, rng)[..., None]
    col = col + (look.lin(THREAD) - col) * m
    info = mats.image(name + '_i', np.stack([sheet.height * 0 + .5 + .0 * m[..., 0], sheet.open, sheet.seam], -1))
    return mats.cotton(name, mats.image(name, col), info, grain=16, snow=SNOW)


def snow(V, N, line, soft=1.6, seed=90):
    """0..1 how much snow lies on a point: high up and where it is flat enough"""
    n = sdf.Noise(seed)(V[..., 0], V[..., 1], V[..., 2], f=.55) + .4 * sdf.Noise(seed + 1)(V[..., 0], V[..., 1], V[..., 2], f=1.7)
    return (sdf.smoothstep(line - soft / 2, line + soft / 2, V[..., 2] + n * .9) * sdf.smoothstep(.05, .45, N[..., 2] + n * .18)).astype(F)


def clothe(name, fn, lo, hi, uv, sheet, rng, h=.06, puff=1.0, line=4.0):
    """Cover a shape with patchwork. uv(x, y, z) -> sheet coordinates."""
    V, Q = sdf.polygonize(fn, lo, hi, h if BIG else h * 1.6)
    V = V.astype(float)
    s, t = uv(*V.T)
    N = geo.normals(V, Q)
    b = parts.bilinear(sheet.height, (s * sheet.ppu - .5) / (sheet.nx - 1), (t * sheet.ppu - .5) / (sheet.ny - 1))
    V = V + N * (b * puff)[:, None]
    say(name, len(V), 's', s.min(), s.max(), 'of', sheet.W, 't', t.min(), t.max(), 'of', sheet.H)
    return geo.mesh(name, V, Q, attrs={'Snow': snow(V, N, line)}, uv=np.stack([s / sheet.W, t / sheet.H], -1), mat=patchwork(name, sheet, rng))


def the_head(H, R, at, k, brow, also=None, brow_r=.062, brow_w=.22, h=.016):
    """skin, lashes, brows. also: a field that is welded on (a neck), in world units"""
    hp = sdf.Placed(H.skin, R, at, k)
    fn = hp if also is None else (lambda p: smin(hp(p), also(p), F(.2 * k)))
    lo, hi = [], []
    c = hp.out(np.array([[x, y, z] for x in (head.LO[0], head.HI[0]) for y in (head.LO[1], head.HI[1]) for z in (head.LO[2], head.HI[2])]))
    V, Q = sdf.polygonize(fn, c.min(0) - .1, c.max(0) + .1, h * k if BIG else h * 1.5 * k)
    C = H.paint(hp.into(V), SKIN, freckles=24)
    geo.mesh('skin', V, Q, attrs={'Col': C}, mat=mats.skin('skin', sss=.3, scale=.07 * k, sheen=.25, grain=.5, size=3 / k))
    dark = mats.wool('dark', DARK, sheen=.4, grain=40)
    for s in (-1, 1):
        P, N = H.lash_line(s)
        v, q, _, _ = geo.tubes(hp.out(P + N * .004)[None], (.026 * k * np.sqrt(np.clip(1 - np.linspace(-.97, .97, len(P)) ** 4, .06, 1)))[None], 12)
        geo.mesh('lash_line', v, q, mat=dark)
        P, R_ = H.lashes(s, count=5, length=.16, out=.5)
        v, q, _, _ = geo.tubes(hp.out(P.reshape(-1, 3)).reshape(P.shape), R_ * .027 * k, 12)
        geo.mesh('lashes', v, q, mat=dark)
        P, N = H.brow_path(s, 14, w=brow_w)
        hair.locks('brow', hp.out(P + N * brow_r * .5)[None], [brow_r * k], [look.lin(brow)], mats.wool('brow_core'), mats.fibre('brow_f'), np.random.default_rng(20 + s), per=420,
                   scale=k, thick=.0045, flat=.8, stray=.18, wave=.2, profile=lambda q: np.sqrt(np.clip(1 - (2 * np.clip(q, 0, 1) - 1) ** 2, .03, 1)) * .95, strand_turns=.0)
    return hp


def the_hair(name, H, hp, k, colour, colliders, n=90, seed=5, gravity=(0, 0, -.5), ground=None, **kw):
    def run():
        rng = np.random.default_rng(seed)
        a = dict(length=(.55, .95), r=(.12, .19), N=14, curl=(60, 130), lift=(15, 50), mess=.5, side=32, flick=(.2, 1.1), tufts=8)
        a.update(kw)
        X, Ln, r = hair.mop(H, n, rng, **a)
        Y = hp.out(X.reshape(-1, 3)).reshape(X.shape)
        c = hp.out(np.zeros((1, 3)))[0]
        S = sdf.Sampled(lambda p: np.minimum(hp(p), F(99)) if not colliders else np.minimum.reduce([hp(p)] + [f(p) for f in colliders]), c - 2.6 * k, c + 2.6 * k, .05 * k)
        Y = hair.fall(Y, Ln / (X.shape[1] - 1) * k, r * k * .55, [S], gravity, steps=90, dt=.10, stiff=.3, shape=.35, friction=.3, repel=False)
        ok = (S(Y.astype(F))[0] > -.03 * k).mean(1) > .80
        say(name, ok.sum(), 'of', len(ok))
        return Y[ok], (r * k)[ok]
    X, r = cached('range_' + name, run, FRESH)
    rng = np.random.default_rng(9)
    cols = look.lin(colour) * rng.uniform(.78, 1.2, (len(X), 1)) * rng.uniform(.95, 1.05, (len(X), 3))
    hair.locks('hair', X, r, cols, mats.wool('hair_core', grain=40), mats.fibre('hair_f'), rng, per=260 if BIG else 140, scale=k, thick=.0046 if BIG else .0060, stray=.06)


def pillow(name, at, half, r, dents, cols=('#C9CBE6', '#9AA2CC'), tilt=0.0, stripe=.62):
    """a soft box with dents where heads lie"""
    nz = sdf.Noise(14)
    R = rot('y', tilt)

    def f(p):
        l = sdf.to_local(p, at, R.T)
        q = (np.abs(l[0]) / F(half[0])) ** 2 * F(.22) + (np.abs(l[1]) / F(half[1])) ** 2 * F(.22)
        d = sdf.box((l[0], l[1], l[2] * (1 + q)), (0, 0, 0), half, r)
        for e in dents:
            d = cut(d, e(p) - F(.04), F(.55))
        return d + F(.05) * nz(p[0], p[1], p[2], f=1.1)
    b = np.array(half) + .4
    V, Q = sdf.polygonize(f, np.array(at) - b, np.array(at) + b, .05 if BIG else .08)
    l = (V - np.array(at)) @ R
    q = (l[:, 0] + .06 * nz(V[:, 0], V[:, 1], V[:, 2], f=.8)) / stripe % 1
    bd = lambda c, w: np.clip(.5 + (w / 2 - np.abs((q - c + .5) % 1 - .5)) / .05, 0, 1)[:, None]
    a, b_ = look.lin(cols[0]), look.lin(cols[1])
    C = np.tile(a, (len(V), 1))
    C += (b_ - C) * (bd(.5, .22) + .8 * bd(.22, .06) + .8 * bd(.78, .06)).clip(0, 1) * .8
    geo.mesh(name, V, Q, attrs={'Col': C}, mat=mats.wool(name, None, sheen=.3, strength=.1, grain=30, dirt=.15))
    return f


# ------------------------------------------------------------------ a and e: on the back
def on_back(tag, row, seed, H, cap=None, hair_col=None, brow='#7D6A98', socks=None):
    (P, (U, L)), PP, _ = sleeper.everything()
    rng = np.random.default_rng(seed)
    sheet = quilt.Sheet(U, L, ppu=64 if BIG else 40, seed=seed, zone=lambda s, t: row, small=5.5, big=12, longest=4.8, border=1.4)
    laid = parts.Laid(P, sheet, ups=2 if BIG else 1, flip=True)
    up = laid.N * np.sign(laid.N[laid.N.shape[0] // 2, laid.N.shape[1] // 2, 2])
    laid.mesh('quilt', patchwork('quilt_' + tag, sheet, rng), attrs={'Snow': snow(laid.P / 1.7, up, 3.5).ravel()})
    bind = mats.cotton('bind', '#8C86B4', grain=16)
    parts.binding('hem_low', laid.P[::4, -1], .22, bind)
    parts.binding('hem_feet', laid.P[0, ::4], .22, bind, seed=1)
    # the sheet is folded over the quilt, right under the chin
    nz = sdf.Noise(seed)

    def fold(p):
        d = sdf.tube(p, [(25.0, 5.2, .9), (24.9, 3.6, 4.2), (25.2, 0, 5.4), (25.0, -3.6, 4.4), (24.8, -5.6, 1.0)], [1.2, 1.35, 1.4, 1.35, 1.15])
        n = nz(p[0] * F(.6), p[1] * F(.55), p[2] * F(.55))
        return d + F(.16) * np.exp(-(n / F(.16)) ** 2) - F(.10) * n
    V, Q = sdf.polygonize(lambda p: smax(fold(p), F(.15) - p[2], F(.3)), (22.5, -7.2, -.2), (27.5, 7.2, 7.4), .09 if BIG else .14)
    geo.mesh('fold', V, Q, mat=mats.cotton('fold', '#D2D0E8', grain=16, sheen=.3))
    PQ = parts.cloth.refine(PP, wrap=True)
    m = mats.cotton('pillow', mats.image('pil', parts.flannel('p', 12.9, 24.4, ('#CFD0E8', '#A4AACF', '#B9BCDC'), ppu=40, seed=3, stripe=1.5).transpose(0, 1, 2)), sheen=.3, grain=16)
    parts.tube_mesh('pillow', PQ, m, ups=1 if BIG else 0)
    hp = the_head(H, sleeper.HR, (31.3, 0, 5.35), sleeper.K, brow, also=sleeper.neck)
    if cap:
        cap(hp)
    if hair_col:
        PF = sdf.MeshField(PP.reshape(-1, 3), geo.grid_faces(*PP.shape[:2], wrap_v=True), .12)
        the_hair(tag, H, hp, sleeper.K, hair_col, [lambda p: PF(np.stack(p, -1))[0]], seed=seed, n=110, keep=lambda x, y, z: z > -.22)
    for k, f in enumerate((body.NEAR, body.FAR)):
        R, t, size = body.foot_frame(f)
        FT = foot.Foot(leg=.42, seed=6 + k, curl=.2 * k)
        fn = FT.skin
        if socks:
            fn = lambda p, FT=FT: smin(smin(FT.skin(p), sdf.ellipsoid(p, (.02, .06, .80), (.13, .30, .20)), F(.14)), sdf.roundcone(p, (.17, 0, .17), (.5, 0, .17), .25, .27), F(.1)) - F(.02)
        V, Q = sdf.polygonize(fn, foot.LO, foot.HI, .012 if BIG else .02)
        if socks:
            a, b = look.lin(socks[0]), look.lin(socks[1])
            q = (V[:, 2] * 5.2 + V[:, 0] * 1.5) % 1
            C = a + (b - a) * np.clip(.5 + (.25 - np.abs(q - .5)) / .04, 0, 1)[:, None]
            mat = mats.wool('sock', None, grain=20, dirt=.3)
        else:
            C, mat = FT.paint(V, SKIN), mats.skin('skin_f', sss=.3, scale=.3, sheen=.25, grain=.5)
        geo.mesh('foot', (V * size) @ R.T + t, Q[:, ::-1] if f['side'] < 0 else Q, attrs={'Col': C}, mat=mat)


def nightcap(hp):
    nz = sdf.Noise(3)
    tail = parts.Arm([(0, .10, .75), (0, .34, 1.55), (0, .95, 2.05), (0, 1.62, 2.18), (0, 2.05, 2.02)], [.80, .62, .42, .28, .15], folds=((.35, 1.0), (.7, .7)), depth=.05, seed=4, up=(1, 0, 0))

    def f(p):
        x, y, z = p
        skull = sdf.ellipsoid(p, (0, .08, .20), (1.06, 1.05, 1.00))
        plane = (F(.30) - F(.42) * y - z) * F(.92)
        d = smax(skull, plane, F(.04))
        d = smin(d, tail(p), F(.25))
        roll = np.sqrt(skull ** 2 + plane ** 2) - F(.13) - F(.02) * nz(x, y, z, f=3.0)
        return smin(d, roll, F(.03))
    V, Q = sdf.polygonize(f, (-1.3, -1.3, -.6), (1.3, 2.5, 2.8), .022 if BIG else .035)
    x, y, z = V.T.astype(float)
    d, s, th = tail.where(tuple(V.T))
    plane = (.30 - .42 * y - z) * .92
    q = np.where(s > .02, s * 5.5, (z - .42 * y) * 1.6 + .3) % 1
    a, b = look.lin('#B3A0C6'), look.lin('#E6E0F0')
    C = a + (b - a) * np.clip(.5 + (.22 - np.abs(q - .5)) / .05, 0, 1)[:, None]
    skull = sdf.ellipsoid(tuple(V.T), (0, .08, .20), (1.06, 1.05, 1.00))
    rl = sdf.smoothstep(.20, .14, np.hypot(skull, plane))[:, None]
    C = C + (look.lin('#E8DEEA') - C) * rl
    geo.mesh('cap', hp.out(V), Q, attrs={'Col': C}, mat=mats.wool('cap', None, grain=14, dirt=.25, sheen=.6))
    tiny.balls(hp.out(np.array([[0, 2.12, 1.90]])), [.34 * hp.s], [look.lin('#EDE4EE')], np.random.default_rng(3), hairs=1500, name='bobble')


# ------------------------------------------------------------------ b: sits, the quilt over its head
def sitting(row=1, seed=31):
    nz = sdf.Noise(seed)
    rng = np.random.default_rng(seed)
    look_at = rot('z', 34) @ rot('y', -7) @ rot('x', 15)
    hc, k = np.array([.50, -.14, 9.60]), 1.74

    def base(p):
        d = sdf.roundcone(p, (0, .5, .8), (0, .8, 8.0), 5.2, 2.95)
        d = smin(d, sdf.roundcone(p, (0, .8, 8.0), (.10, .95, 11.2), 2.95, 1.75), F(.8))
        d = smin(d, sdf.tube(p, [(.1, .95, 11.4), (-.15, 1.1, 12.6), (-.75, 1.2, 13.35)], [1.50, .74, .26]), F(.7))      # the tip flops over
        d = smin(d, sdf.sphere(p, (-2.2, -3.0, 2.4), 2.1), F(2.0))
        d = smin(d, sdf.sphere(p, (2.0, -3.1, 2.1), 2.1), F(2.0))
        return smin(d, p[2] + F(.4), F(1.6))

    hole = lambda p: sdf.ellipsoid(sdf.to_local(p, hc + look_at @ np.array([0, -1.0, .04]) * k, look_at.T), (0, 0, 0), (.94 * k, 1.15 * k, 1.10 * k))

    def folded(p):
        x, y, z = p
        th = np.arctan2(x, F(1.8) - y)
        n = nz(th * F(2.4) + 7, z * F(.10), 0) + F(.45) * nz(th * F(5.5), z * F(.16), 5)
        amp = sdf.smoothstep(F(.2), F(5.0), z) * sdf.smoothstep(F(13.2), F(10.0), z)
        return base(p) - F(.36) * n * amp + F(.24) * np.exp(-(nz(th * F(3.2), z * F(.13), 11) / F(.16)) ** 2) * amp

    sheet = quilt.Sheet(26.0, 17.0, ppu=52 if BIG else 34, seed=seed, zone=lambda s, t: row, small=2.8, big=6.0, longest=3.2)
    uv = lambda x, y, z: (np.clip(np.arctan2(x, 2.4 - y) * 5.6 + 13.0, 0, 26), np.clip((13.8 - z) * .96 + np.maximum(-2.5 - y, 0) * .5, 0, 17))
    clothe('quilt_b', lambda p: cut(folded(p), hole(p), F(.35)), (-8, -8, 0), (8, 3.5, 14), uv, sheet, rng, line=8.2)
    V, Q = sdf.polygonize(lambda p: np.sqrt(folded(p) ** 2 + hole(p) ** 2) - F(.36) - F(.08) * nz(p[0] * F(1.2), p[1] * F(1.2), p[2] * F(1.2)), (-3.5, -5, 6.5), (4.5, 2, 13), .05 if BIG else .09)
    geo.mesh('roll', V, Q, mat=mats.cotton('roll', '#D9D6EC', grain=16, sheen=.3))
    H = head.Head(smile=.5, nose=(1.0, 1.35, .95), muzzle=.06, chin=.8, fold=.4, lift=.3, seed=8)
    hp = the_head(H, look_at, hc, k, '#E9E6F4', brow_r=.085, brow_w=.25)
    the_hair('b', H, hp, k, '#EFEDF8', [], n=20, seed=12, length=(.30, .46), r=(.13, .18), curl=(95, 160), lift=(40, 70), tufts=0, keep=lambda x, y, z: (y < -.30) & (z > .55))


# ------------------------------------------------------------------ c and d: on the side, facing us
def side_head(H, at, k, up, turn, brow):
    base = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)                # the crown points to +x, the face at us
    return the_head(H, rot('y', -up) @ rot('x', -turn) @ base, at, k, brow)


def on_side(row=2, seed=41):
    nz = sdf.Noise(seed)
    rng = np.random.default_rng(seed)
    H = head.Head(smile=.9, nose=(1.15, .85, 1.05), muzzle=.04, chin=.5, cheeks=1.0, lift=.4, seed=5)
    hc, k = np.array([5.5, -.7, 2.95]), 2.45

    def base(p):
        d = sdf.tube(p, [(2.4, .3, 2.5), (-.5, .4, 2.1), (-3.8, .2, 2.9), (-7.4, -1.7, 1.5), (-10.2, .0, .9)], [2.35, 1.95, 2.6, 1.55, 1.1], k=1.0)
        d = smin(d, sdf.sphere(p, (.6, -2.0, 1.3), 1.2), F(1.2))                 # the arm under the quilt
        return smin(d, p[2] + F(.3), F(1.4))

    def f(p):
        x, y, z = p
        n = nz(x * F(.42) + z * F(.25), y * F(.3), z * F(.34))
        d = base(p) - F(.22) * n + F(.17) * np.exp(-(nz(x * F(.5) - z * F(.30), y * F(.35), z * F(.22) + 8) / F(.15)) ** 2)
        return smax(d, x - F(3.7) - F(.18) * nz(y * F(.8), z * F(.8), 2), F(.35))

    sheet = quilt.Sheet(18.0, 10.0, ppu=56 if BIG else 36, seed=seed, zone=lambda s, t: row, small=2.6, big=5.5, longest=3.0)
    uv = lambda x, y, z: (np.clip(x + 13.2, 0, 18), np.clip(4.6 - z * .80 - y * .62, 0, 10))
    clothe('quilt_c', f, (-13, -6, 0), (4.3, 4, 6.2), uv, sheet, rng)
    t = np.linspace(-.25 * math.pi, 1.2 * math.pi, 120)
    D = np.stack([np.zeros(120), -np.cos(t), np.sin(t)], 1)
    P, N = sdf.project(lambda p: base(p), np.array([3.35, .3, 2.4]) + D * 5, -D, steps=80)
    parts.binding('edge', P[P[:, 2] > .1] + [.12, 0, 0], .42, mats.cotton('edge', '#D6CCE2', grain=16), flat=1, wobble=.10)
    hp = side_head(H, hc, k, 8, 12, '#6E7AA2')
    pf = pillow('pillow_c', (6.4, .2, .62), (3.7, 2.7, 1.15), .95, [hp], tilt=-3)
    the_hair('c', H, hp, k, '#7883AC', [pf], seed=21, n=105, tufts=9)


def bottom_up(row=3, seed=51):
    nz = sdf.Noise(seed)
    rng = np.random.default_rng(seed)
    H = head.Head(smile=.7, nose=(.95, .8, .95), muzzle=.03, chin=.3, cheeks=1.1, seed=11)
    hc, k = np.array([6.3, -.9, 1.95]), 1.95

    def base(p):
        d = sdf.ellipsoid(p, (-1.5, .2, 3.0), (3.0, 2.7, 3.1))
        d = smin(d, sdf.roundcone(p, (-.8, .3, 3.0), (4.0, .3, 1.5), 2.5, 1.6), F(1.0))
        d = smin(d, sdf.roundcone(p, (-2.0, -1.2, 1.0), (-4.9, -1.0, .7), 1.25, .85), F(.8))
        d = smin(d, sdf.roundcone(p, (-2.0, 1.2, 1.0), (-4.9, 1.2, .7), 1.25, .85), F(.8))
        return smin(d, p[2] + F(.3), F(1.1))

    def f(p):
        x, y, z = p
        n = nz(x * F(.45) + 3, y * F(.35), z * F(.30))
        d = base(p) - F(.18) * n + F(.16) * np.exp(-(nz(x * F(.55) + z * F(.45), y * F(.3), z * F(.2) + 8) / F(.14)) ** 2)
        d = smax(d, x - F(4.7) - F(.16) * nz(y * F(.8), z * F(.8), 2), F(.35))
        return smax(d, F(-5.1) - x, F(.3))

    sheet = quilt.Sheet(13.0, 10.0, ppu=56 if BIG else 36, seed=seed, zone=lambda s, t: row, small=2.3, big=4.8, longest=2.8)
    uv = lambda x, y, z: (np.clip(x + 7.4, 0, 13), np.clip(4.9 - z * .80 - y * .62, 0, 10))
    clothe('quilt_d', f, (-7.2, -5.5, 0), (5.3, 4, 6.8), uv, sheet, rng)
    hp = side_head(H, hc, k, 3, 8, '#8A769C')
    pf = pillow('pillow_d', (6.9, .1, .40), (2.9, 2.3, .85), .75, [hp], cols=('#D6CDE2', '#B7A3C4'))
    the_hair('d', H, hp, k, '#9C86AE', [pf], seed=33, n=95, length=(.45, .80), tufts=6)
    for s, y in ((-1, -1.25), (1, 1.15)):                                                   # soles up in the air
        up = np.array([-.42, .0, .91])
        fwd = np.array([-.91, 0, -.42])
        R = np.stack([-up, np.cross(fwd, -up) * s, fwd], 1)
        FT = foot.Foot(leg=.3, seed=9 + s)
        V, Q = sdf.polygonize(FT.skin, foot.LO, foot.HI, .014 if BIG else .022)
        geo.mesh('foot', (V * 1.9) @ R.T + [-4.6, y, 1.25], Q if np.linalg.det(R) > 0 else Q[:, ::-1], attrs={'Col': FT.paint(V, SKIN)},
                 mat=mats.skin('skin_f', sss=.3, scale=.15, sheen=.25, grain=.5))


# ------------------------------------------------------------------ real mountains behind them, trees in front
def peaks():
    """pinched felt, snow on top"""
    nz = sdf.Noise(61)
    tops = [(26.2, 9.6, 6.6), (41.4, 9.4, 7.0), (69.8, 10.4, 7.0)]

    def f(p, more=None):
        x, y, z = p
        d = z + F(1)
        for i, (c, h, w) in enumerate(tops):
            for o in (-WIDE, 0, WIDE):
                if abs(c + o - WIDE / 2) > WIDE * .7:
                    continue
                a, b = (x - F(c + o)) / F(w), (y - F(18)) / F(5.0)
                q = np.sqrt(a ** 2 + b ** 2 + F(.006)) * (F(1) + F(.16) * nz(x * F(.45), z * F(.35), F(i * 2.3)))
                th = np.arctan2(a, -b)                                              # 0 = towards us
                r = np.abs(nz(th * F(1.9) + F(i * 3.7), q * F(1.1), F(i)))
                ridge = np.exp(-(r / F(.21)) ** 2)
                r2 = np.exp(-(nz(th * F(4.2) + F(i * 5.1), q * F(1.6), F(i + 9)) / F(.2)) ** 2)
                on = sdf.smoothstep(F(.10), F(.55), q) * sdf.smoothstep(F(1.1), F(.65), q) * sdf.smoothstep(F(1.75), F(1.15), np.abs(th))
                lift = (F(1.35) * ridge + F(.40) * r2) * on
                d = smin(d, (z - F(h) * (1 - q) - lift) * F(.50), F(.45))
        return d - F(.10) * nz(x * F(.8), y * F(.8), z * F(.8))
    V, Q = sdf.polygonize(f, (-4, 12, 0), (WIDE + 4, 19.5, 11.2), .07 if BIG else .14)
    N = geo.normals(V, Q)
    n = nz(V[:, 0] * .55, V[:, 1] * .5, V[:, 2] * .3) + .5 * nz(V[:, 0] * 1.7, V[:, 1] * 1.5, V[:, 2] * 1.2)
    a, b = look.lin('#7E7BAE'), look.lin('#F4F0FA')
    C = a + (b - a) * (sdf.smoothstep(4.6, 6.0, V[:, 2] + n * 1.5) * sdf.smoothstep(.02, .30, N[:, 2] + n * .12))[:, None]
    geo.mesh('peaks', V, Q, attrs={'Col': C}, mat=mats.wool('peaks', None, grain=9, dirt=.2))


def top(x, y):
    """height of the snowfields: foothills in front, a shelf for the two that lie on their side, a higher one for the two on their backs"""
    nz = sdf.Noise(63)
    x, y = np.asarray(x, F), np.asarray(y, F)
    u = x * F(2 * math.pi / WIDE)
    c, s = np.cos(u), np.sin(u)
    edge = y + F(1.6) * nz(c * 5 + 8, s * 5 + 8, 4)
    hills = nz(c * 4 + 8, s * 4 + 8, y * F(.30)) + F(.20) * nz(c * 11 + 8, s * 11 + 8, y * F(.75))
    amp = F(.45) + F(.95) * sdf.smoothstep(F(-4.5), F(-8.5), y)
    return F(-5.4) + F(8.1) * sdf.smoothstep(F(-14.5), F(-3.8), edge) + F(1.1) * sdf.smoothstep(F(1.5), F(5.5), edge) + amp * hills


def ground():
    nz = sdf.Noise(64)
    d = .08 if BIG else .12
    x, y = np.meshgrid(np.arange(-4, WIDE + 4, d), np.arange(-15, 16, d), indexing='ij')
    z = top(x, y)
    n = nz((x * .4).ravel(), (y * .4).ravel(), 3)
    a, b = look.lin('#C9C6E2'), look.lin(SNOW)
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    geo.mesh('ground', V, geo.grid_faces(*x.shape)[:, ::-1], attrs={'Col': a + (b - a) * np.clip(.6 + n * .8, 0, 1)[:, None]}, mat=mats.wool('ground', None, grain=9, dirt=.12))


def copies(make, x, y, s, flip=False, z=0.0):
    """build once, place it, and once more on the other side if it crosses the edge of the picture"""
    R = np.diag([-1.0 if flip else 1.0, 1, 1])
    old = set(bpy.data.objects)
    with geo.placed(R, (x, y, z), s):
        make()
    new = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    lo = min((o.matrix_world @ __import__('mathutils').Vector(c)).x for o in new for c in o.bound_box)
    hi = max((o.matrix_world @ __import__('mathutils').Vector(c)).x for o in new for c in o.bound_box)
    say('from', lo, 'to', hi)
    for d in (-WIDE, WIDE):
        if hi + d > -EDGE and lo + d < WIDE + EDGE:
            for o in new:
                c = o.copy()
                c.matrix_world = __import__('mathutils').Matrix.Translation((d, 0, 0)) @ o.matrix_world
                bpy.context.scene.collection.objects.link(c)


# x, y and half the width of every face, for the clearings in the forest
FACES = [(4.9, 8.0, 3.0), (22.5, -3.4, 2.5), (34.0, 4.5, 2.3), (46.6, -2.7, 3.0), (57.9, 9.0, 3.0)]


def build():
    """Everybody who crosses the edge of the picture is there twice."""
    if 'f' in ONLY:
        peaks()
    if 'g' in ONLY:
        ground()
    say('land')
    if 'a' in ONLY:                                                                         # nose up in the air at the left end, the cap hanging down
        H = head.Head(smile=.7, eye=(.60, .01), eye_w=.215, muzzle=.12, cheeks=.4, nose=(.95, 1.0, .90), seed=13)
        copies(lambda: on_back('a', 0, 71, H, cap=nightcap, brow='#8F80AC', socks=('#CBC0DA', '#9D96C0')), 23.3, 9, .56, flip=True, z=3.3)
    if 'b' in ONLY:
        copies(sitting, 34.0, 7.0, .80, z=.3)
    if 'c' in ONLY:
        copies(on_side, 52.0, -2.0, .98, flip=True, z=2.4)
    if 'd' in ONLY:
        copies(bottom_up, 16.3, -2.5, .98, z=2.6)
    if 'e' in ONLY:
        H = head.Head(smile=1.0, eye=(.60, .01), eye_w=.22, muzzle=.10, cheeks=.6, nose=(1.2, 1.15, 1.2), chin=1.2, seed=17)
        copies(lambda: on_back('e', 4, 81, H, hair_col='#8E80AE', brow='#8476A4'), 43.9, 10, .60, z=3.3)
    say('giants')
    if 't' in ONLY:
        forest()


def forest():
    """Fir trees climb the lower slopes, and a few of them climb the giants. No tree stands in front of a face."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    rng = np.random.default_rng(7)
    nz = sdf.Noise(19)
    n = 40000
    x, y = rng.uniform(0, WIDE, n), rng.uniform(-14, 13, n)
    u = x * 2 * math.pi / WIDE
    dense = nz(np.cos(u) * 3.4 + 4, np.sin(u) * 3.4 + 4, y * .30) + .35 * nz(np.cos(u) * 10 + 4, np.sin(u) * 10 + 4, y * .8)
    dense += .5 * np.exp(-((x - 31) / 2.6) ** 2 - ((y + 9) / 4) ** 2)                        # a bare slope there looks empty
    ok = dense > -.30 + .30 * rng.random(n)
    for cx, cy, r in FACES:
        dx = (x - cx + WIDE / 2) % WIDE - WIDE / 2
        ok &= ~((np.abs(dx) < r) & (y < cy + 1) & (y > cy - r * 1.7))
    taken, at, size = {}, [], []
    gap = .36
    for px, py, d in zip(x[ok], y[ok], dense[ok]):
        c = (int(px / gap), int((py + 20) / gap))
        if any((px - q[0]) ** 2 + (py - q[1]) ** 2 < gap ** 2 for i in (-1, 0, 1) for j in (-1, 0, 1) for q in taken.get((c[0] + i, c[1] + j), ())):
            continue
        hit, loc, nor, _, ob, _ = bpy.context.scene.ray_cast(dg, (px, py, 30), (0, 0, -1))
        if not hit or not ob.name.startswith(('quilt', 'ground')) or nor[2] < .40 or loc[2] > 7.4 - 2.8 * rng.random():
            continue
        if ob.name.startswith('quilt') and d < .34:
            continue
        taken.setdefault(c, []).append((px, py))
        at.append(tuple(loc))
        size.append(rng.uniform(.55, 1.05))
    say('trees', len(at))
    if not at:
        return
    at, size = np.array(at), np.array(size)
    c = np.array([look.lin(q) for q in ('#6F7FA8', '#7A86B4', '#6A8CA4', '#8A84B4')])[rng.integers(0, 4, len(at))]
    for d in (-WIDE, 0, WIDE):
        ok = (at[:, 0] + d > -EDGE - 1) & (at[:, 0] + d < WIDE + EDGE + 1)
        if ok.any():
            tiny.pines(at[ok] + [d, 0, 0], size[ok], c[ok], np.random.default_rng(8))


# ------------------------------------------------------------------ light, camera, haze
def light():
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(o)
    look.sky([(-1, '#6A5F92'), (-.1, '#9A8EC6'), (.15, '#A69EDA'), (1, '#90A6EA')], .58)
    look.sun((-.84, .44, -.27), 13.0, '#FF9A62', 3, 'sunrise')
    look.sun((-.75, -.62, -.14), 3.0, '#FF8E80', 6, 'rim')


def render(x0, x1):
    el = math.radians(5)
    D, zc = 80, FLOOR + HIGH / 2
    wide, cx = x1 - x0, (x0 + x1) / 2
    w, h = int(round(wide / WIDE * 4096)), 1024
    look.camera((cx, -D * math.cos(el), zc + D * math.sin(el)), (cx, 0, zc), ortho=wide)
    s = look.setup(w, h, SAMPLES, scale=SCALE)
    tag = '' if (x0, x1) == (-EDGE, WIDE + EDGE) else '_part'
    raw = os.path.join(env.WORK, 'raw', f'mountains{tag}.png')
    look.render(raw)
    say('rendered')
    # where everything is: r = depth, g = height
    m, n, o = look.material('where')
    p = n('SeparateXYZ', _out=None, i0=n('NewGeometry', _out=None).outputs['Position'])
    c = n('CombineXYZ', i0=n.math('MULTIPLY_ADD', p.outputs[1], 1 / 40, .25), i1=n.math('MULTIPLY_ADD', p.outputs[2], 1 / 30, .25), i2=0.0)
    look.surface(n, o, n('Emission', Color=c, Strength=1.0))
    bpy.context.view_layer.material_override = m
    look.setup(w, h, 12, scale=SCALE, view='Raw')
    s.cycles.use_denoising = False
    s.view_settings.look = 'None'
    look.render(raw.replace('.png', '_where.png'))
    bpy.context.view_layer.material_override = None
    return raw


def misty(raw):
    """Haze between us and the mountains: thicker with depth and towards the ground. Straight colours in, straight colours out."""
    a, g = finish.load(raw), finish.load(raw.replace('.png', '_where.png'))
    h, w = a.shape[:2]
    lin = lambda c: np.where(c <= .04045, c / 12.92, ((np.clip(c, 0, None) + .055) / 1.055) ** 2.4)
    al = g[..., 3:4]
    q = g[..., :3]
    y, z = (q[..., 0] - .25) * 40, (q[..., 1] - .25) * 30
    v = (np.arange(h) + .5)[:, None] / h
    up = (1 - v) * HIGH                                                        # height above the lower edge, in units
    far = np.clip((y + 7) / 26, 0, 1)
    k = .13 + .33 * far + .60 * np.exp(-np.clip(z - FLOOR, 0, None) / 2.6) * (1 - .3 * far)
    k = k + .50 * sdf.smoothstep(.42, .60, far) * np.exp(-np.clip(z - 3.8, 0, None) / 1.5) * (1 - k)      # mist in the valley behind the first row
    k = np.clip(k, 0, 1)
    k = np.where(al[..., 0] > 1 / 512, k, 1)
    hz = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], F)
    low, high = hz('#E9C9C6'), hz('#B4AEDB')
    m = sdf.smoothstep(0, 10, up)[..., None]
    fog = (low + (high - low) * m).astype(F)
    # first light: honey in the lights, violet in the shadows
    rgb = a[..., :3]
    L = (rgb @ np.array([.30, .59, .11], F))[..., None]
    t = sdf.smoothstep(.30, .78, L)
    rgb = rgb * (np.array([.90, .90, 1.06], F) * (1 - t) + np.array([1.10, 1.02, .95], F) * t)
    L = (rgb @ np.array([.30, .59, .11], F))[..., None]
    rgb = L + (rgb - L) * F(1.12)
    rgb = np.clip(F(.56) + (rgb - F(.56)) * F(1.12), 0, 1)
    out = rgb * (1 - k[..., None]) + fog * k[..., None]
    alpha = a[..., 3]
    # a bank of mist fills the ground
    n = sdf.Noise(77)
    u = (np.arange(w) + .5)[None, :] / w * (WIDE + 2 * EDGE if w > h * 4.02 else WIDE) - EDGE
    t = u * 2 * math.pi / WIDE
    wave = n(np.cos(t) * 3 + 9, np.sin(t) * 3 + 9, 0) * .55 + n(np.cos(t) * 9 + 9, np.sin(t) * 9 + 9, 5) * .22
    bank = sdf.smoothstep(2.6, .7, up - wave)
    out = out * (1 - bank[..., None]) + low * bank[..., None]
    alpha = 1 - (1 - alpha) * (1 - bank)
    return np.concatenate([out, alpha[..., None]], 2).astype(F)


def seamless(a):
    """blend what was rendered beyond both edges"""
    h, w = a.shape[:2]
    e = int(round(EDGE / (WIDE + 2 * EDGE) * w))
    full = w - 2 * e
    pre = a.copy()
    pre[..., :3] *= pre[..., 3:]
    mid = pre[:, e:e + full].copy()
    t = np.linspace(0, 1, e)[None, :, None]
    t = t * t * (3 - 2 * t)
    # the first columns come slowly out of what lies beyond the right edge
    mid[:, :e] = pre[:, e + full:] * (1 - t) + mid[:, :e] * t
    out = mid.copy()
    out[..., :3] = np.where(mid[..., 3:] > 1e-5, mid[..., :3] / np.maximum(mid[..., 3:], 1e-5), 0)
    return out


X0, X1 = A.get('x0', -EDGE), A.get('x1', WIDE + EDGE)
whole = (X0, X1) == (-EDGE, WIDE + EDGE)
raw = os.path.join(env.WORK, 'raw', 'mountains.png' if whole else 'mountains_part.png')
if 'finish' not in W:
    if 'keep' not in W:
        geo.clear()
        build()
    light()
    say('built')
    render(X0, X1)
b = misty(raw)
if whole:
    b = seamless(b)
finish.save(os.path.join(env.WORK, 'raw', 'mountains_misty.png'), b)
if whole and SCALE == 1.0:
    finish.deliver(os.path.join(env.WORK, 'raw', 'mountains_misty.png'), 'mountains_asleep.png')
