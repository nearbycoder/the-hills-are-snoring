"""giant_numb.png and giant_awake.png, 4096 x 1280: the giant on its back along the horizon.

blender -b --factory-startup -P tools/art/giant/lying.py -- [numb] [awake] [scale=1.0] [samples=160] [fresh] [finish] [view=all|head|feet]
fresh: simulate cloth and hair again. finish: no rendering, only the last step from the raw pictures.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from lib import env, sdf, geo, look, mats, parts, quilt, cloth, hair, hand, body, foot, tiny, sleeper, finish
from lib.sleeper import HEAD, HP, K, head_neck
from lib.sdf import F, rot
from lib.env import say

A = env.args(globals().get('ARGS'))
W = A['words']
MODES = [m for m in ('numb', 'awake') if m in W] or ['numb', 'awake']
FRESH = 'fresh' in W
SCALE = A.get('scale', 1.0)
SAMPLES = A.get('samples', 160)
VIEW = A.get('view', 'all')
ONLY = A.get('only', '')                    # e.g. only=head+pillow for quick looks

# ------------------------------------------------------------------ colours
PAL = dict(
    numb=dict(
        quilt=quilt.NUMB, thread='#B4BEEA', bind='#4C5296', lining='#8791C4', dots='#5C68A6',
        skin=dict(skin='#C4929C', blush='#B4607C', lip='#A2506C', deep='#4A2748', freckle='#8A5570', nail='#CFA3AE'),
        dark='#33234E', hair='#7A5C9C', brow='#5A4280', pillow=('#A4ADD4', '#6B77B2', '#C4CBE8'), pipe='#D5DAF0',
        pyj=('#8E9ACB', '#5562A4', '#D4D8EE'), button='#E4DDF0', glow=0.0,
        trees=('#5E8FA0', '#7A78B8', '#8C6AA6'), trunk='#4A3A5E', house=dict(wall='#B8B4D8', roof='#8A4C74', door='#5A4A80', glow='#FFB070')),
    awake=dict(
        quilt=quilt.AWAKE, thread='#FFF2D8', bind='#E98F5A', lining='#FFE6BC', dots='#F2A765',
        skin=dict(skin='#FFC7A2', blush='#FF8D76', lip='#E8786A', deep='#8C3C3A', freckle='#D98560', nail='#FFDCC4'),
        dark='#4A2338', hair='#9C6A82', brow='#74485E', pillow=('#FFEFD2', '#F6BE7E', '#FFF8E8'), pipe='#F4A868',
        pyj=('#FFE2AE', '#F3A263', '#FFF6E2'), button='#FFF2D8', glow=1.0,
        trees=('#C9B25A', '#E58A5E', '#B88A4A'), trunk='#8A5640', house=dict(wall='#FFF0D4', roof='#D9694E', door='#A8614A', glow='#FFD08A')),
)

# ------------------------------------------------------------------ shapes that stay the same in both lights
(P_QUILT, (U, L)), P_PILLOW, HAIR = sleeper.everything(FRESH, 'hair' in W)

ZONE = lambda s, t: np.interp(s, np.array([0, .2, .42, .62, .80, 1]) * U, [0, .5, 1.5, 2.4, 3.2, 4.2])
SHEET = quilt.Sheet(U, L, ppu=128 if SCALE > .6 else 80, seed=5, zone=ZONE, small=4.2, big=8.5, longest=3.9, border=1.15)
LAID = parts.Laid(P_QUILT, SHEET, ups=3, flip=True)
say('quilt', len(SHEET.polys), 'pieces', LAID.P.shape)

# the hand lies on the hem
at = np.array([23.1, -3.5, 4.75])
g = LAID.P0[::8, ::8].reshape(-1, 3)
i = np.argmin(((g - at) ** 2).sum(1))
hn = parts.smooth_rows(LAID.N[::8, ::8], 4).reshape(-1, 3)[i].astype(float)
hn /= np.linalg.norm(hn)
hp = g[i].astype(float)
f = np.array([-1, .22, .30])
f -= (f @ hn) * hn
f /= np.linalg.norm(f)
HAND = hand.Hand(hand.REST, arm=.30)
KH = 1.85
HM = np.stack([f, np.cross(f, hn), hn], 1)
WRIST = hp + hn * 1.12 - f * .95 * KH
HANDP = sdf.Placed(HAND.skin, HM, WRIST, KH)
SHOULDER = np.array([27.7, -3.3, 3.0])
ELBOW = np.array([28.1, -7.0, 2.05])
DARM = WRIST - ELBOW
DARM /= np.linalg.norm(DARM)
CUFF = WRIST - DARM * .50
ARM = parts.Arm([SHOULDER, SHOULDER * .45 + ELBOW * .55 + [.25, 0, 0], ELBOW + [.0, -.05, -.05], ELBOW * .62 + CUFF * .38, CUFF + DARM * .05],
                [1.35, 1.40, 1.34, 1.22, 1.05], folds=((.50, 1.0), (.97, .8)), up=(0, 0, 1.0))
say('hand at', hp.round(2), 'normal', hn.round(2), 'wrist', WRIST.round(2))


# ------------------------------------------------------------------ building a picture
def chest(pal):
    def f(p):
        d = body.torso(p) - F(.10)
        return sdf.smax(d, F(22.5) - p[0], F(.2))
    V, Q = sdf.polygonize(f, (22, -6, 0), (30, 5.5, 8), .05)
    nz = sdf.Noise(12)
    N = geo.normals(V, Q)
    h = .10 * nz(V[:, 0], V[:, 1], V[:, 2], f=.9) + .05 * nz(V[:, 0] * .5, V[:, 1], V[:, 2], f=2.2)
    V = V + N * h[:, None]
    s = np.arctan2(V[:, 1], V[:, 2] - 2.6) * 3.7
    q = (s / .95) % 1
    g, b, t = [look.lin(c) for c in pal['pyj']]
    bd = lambda c, w: np.clip(.5 + (w / 2 - np.abs((q - c + .5) % 1 - .5)) / .05, 0, 1)[:, None]
    C = np.tile(g, (len(V), 1))
    C += (b - C) * bd(.30, .40)
    C += (t - C) * bd(.72, .08)
    geo.mesh('chest', V, Q, attrs={'Col': C}, mat=mats.wool('flannel_v', None, sheen=.5, strength=.15))
    # collar: a thick soft roll round the neck, sewn from the same cloth
    ax = np.array([29.8 - 25.6, 0, 1.7])
    ax /= np.linalg.norm(ax)
    c = np.array([26.75, 0, 3.55])
    a = np.array([0, 0, 1.0]) - ax[2] * ax
    a /= np.linalg.norm(a)
    b = np.cross(ax, a)
    an = np.linspace(0, 2 * math.pi, 241)
    cs = np.linspace(0, 2 * math.pi, 49)
    nz = sdf.Noise(4)
    ring = lambda q: np.cos(q)[:, None] * a + np.sin(q)[:, None] * b
    R = 2.55 + .07 * nz(np.cos(an) * 2, np.sin(an) * 2, 0) + .05 * nz(np.cos(an) * 5, np.sin(an) * 5, 3)
    tilt = math.radians(24)
    G = []
    for q in cs:
        u, v = .34 * np.sign(np.cos(q)) * abs(np.cos(q)) ** .85, .74 * np.sign(np.sin(q)) * abs(np.sin(q)) ** .85
        r, l = u * math.cos(tilt) - v * math.sin(tilt), u * math.sin(tilt) + v * math.cos(tilt)
        w = .05 * nz(np.cos(an) * 4, np.sin(an) * 4, 7 + np.sin(q)) * max(0, -np.sin(q))
        G.append(c + (R + r + w)[:, None] * ring(an) + l * ax)
    G = np.array(G).transpose(1, 0, 2)
    uu, vv = np.meshgrid(np.linspace(0, 1, 241), np.linspace(0, 1, 49), indexing='ij')
    fl = mats.image('collar', parts.flannel('c', 3.6, 16.0, pal['pyj'], ppu=64, seed=9, stripe=1.0))
    geo.mesh('collar', G.reshape(-1, 3), geo.grid_faces(241, 49), uv=np.stack([vv, uu], -1).reshape(-1, 2), mat=mats.cotton('collar', fl, sheen=.5))
    k = int(np.argmin(G[0] @ ax))
    parts.binding('collar_pipe', G[:, k] + ring(an) * .02, .085, mats.cotton('pipe2', pal['pipe']), flat=1)


def face(pal):
    V, Q = sdf.polygonize(head_neck, (25.5, -6.6, -.6), (38.2, 6.6, 13), .035 if SCALE > .6 else .05)
    H = HP.into(V)
    C = HEAD.paint(H, {k: look.lin(c) for k, c in pal['skin'].items()})
    sk = mats.skin('skin', sss=.30, scale=.30, sheen=.25, grain=.5)
    geo.mesh('head', V, Q, attrs={'Col': C}, mat=sk)
    dark = mats.wool('dark', pal['dark'], sheen=.4)
    for s in (-1, 1):
        P, N = HEAD.lash_line(s)
        v, q, _, _ = geo.tubes(HP.out(P + N * .004)[None], (.023 * K * np.sqrt(np.clip(1 - np.linspace(-.97, .97, len(P)) ** 4, .06, 1)))[None], 12)
        geo.mesh('lash_line', v, q, mat=dark)
        P, R = HEAD.lashes(s, count=5, length=.17)
        v, q, _, _ = geo.tubes(HP.out(P.reshape(-1, 3)).reshape(P.shape), R * .027 * K, 12)
        geo.mesh('lashes', v, q, mat=dark)
        # brow: combed wool
        P, N = HEAD.brow_path(s, 14, w=.24)
        X = HP.out(P + N * .035)
        rng = np.random.default_rng(20 + s)
        t = np.linspace(0, 1, 14)
        hair.locks('brow', X[None] if s > 0 else X[None], [.062 * K], [look.lin(pal['brow'])], mats.wool('brow_core'), mats.fibre('brow_f'), rng, per=900,
                   scale=K, thick=.0024, flat=.8, stray=.18, wave=.2, profile=lambda q: np.sqrt(np.clip(1 - (2 * np.clip(q, 0, 1) - 1) ** 2, .03, 1)) * .95, strand_turns=.0)
    # a bloom of tiny hairs
    rng = np.random.default_rng(3)
    N = geo.normals(V, Q)
    I, Wt = geo.sample_surface(V, Q, 110000 if SCALE > .6 else 50000, rng)
    p, nn = geo.take(V, I, Wt), geo.take(N, I, Wt)
    c = geo.take(C, I, Wt)
    H = geo.fuzz(p, nn, rng, length=.075, lie=.5, curl=.5, pts=4)
    geo.curves('bloom', H, .0022 * np.array([1, .9, .7, .3])[None], col=np.clip(c * 1.6 + .04, 0, 1), mat=mats.fibre('bloom'))


def the_hair(pal):
    X, r = HAIR
    rng = np.random.default_rng(9)
    cols = look.lin(pal['hair']) * rng.uniform(.72, 1.25, (len(X), 1)) * rng.uniform(.94, 1.06, (len(X), 3))
    hair.locks('hair', X, r, cols, mats.wool('hair_core'), mats.fibre('hair_f'), rng, per=520 if SCALE > .6 else 260, scale=K, thick=.0024 if SCALE > .6 else .0034)


def the_hand(pal):
    V, Q = sdf.polygonize(HAND.skin, hand.HLO, hand.HHI, .014 if SCALE > .6 else .02)
    C = HAND.paint(V, {k: look.lin(c) for k, c in pal['skin'].items()})
    geo.mesh('hand', HANDP.out(V), Q[:, ::-1], attrs={'Col': C}, mat=mats.skin('skin_hand', sss=.30, scale=.22, sheen=.25, grain=.5))
    Va, Qa = sdf.polygonize(ARM, ARM.lo, ARM.hi, .035 if SCALE > .6 else .05)
    geo.mesh('sleeve', Va, Qa, attrs={'Col': ARM.colours(Va, pal['pyj'])}, mat=mats.wool('flannel_arm', None, sheen=.5, strength=.12))
    d = DARM
    cm = mats.cotton('cuff', pal['pyj'][1], sheen=.5)
    c = CUFF + d * .10
    parts.band('cuff', c, d, 1.06, .95, .34, cm, seed=2, wobble=.05)
    for o in (-.46, .46):
        an = np.linspace(0, 2 * math.pi, 120)
        a = np.array([0, 0, 1.0]) - d[2] * d
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        parts.binding('cuff_pipe', c + d * o + 1.18 * (np.cos(an)[:, None] * a + np.sin(an)[:, None] * b), .075, mats.cotton('pipe3', pal['pipe']), flat=1)
    side = np.array([.15, -1, .25])
    side -= (side @ d) * d
    side /= np.linalg.norm(side)
    parts.button('cuff_button', c + side * 1.26, side, .30, mats.cotton('button', pal['button'], rough=.35, sheen=0), mats.wool('bt', pal['bind']))


def the_pillow(pal):
    P = cloth.refine(cloth.refine(P_PILLOW, wrap=True), wrap=True)
    nu, nv = P.shape[:2]
    a, b, t = [look.lin(c) for c in pal['pillow']]
    Wd, Hd = 12.9, 24.4
    X, Y = np.meshgrid((np.arange(int(Wd * 72)) + .5) / 72, (np.arange(int(Hd * 72)) + .5) / 72, indexing='ij')
    nz = sdf.Noise(14)
    q = (Y + .05 * nz(X, Y, f=.5)) / 1.05 % 1
    bd = lambda c, w: np.clip(.5 + (w / 2 - np.abs((q - c + .5) % 1 - .5)) / .02, 0, 1)[..., None]
    alb = np.tile(a, X.shape + (1,))
    alb += (b - alb) * bd(.5, .16) * .85
    alb += (b - alb) * (bd(.36, .035) + bd(.64, .035)) * .8
    alb *= (1 + .05 * nz(X, Y, 2, f=1.2))[..., None]
    # puckers along the seams
    half = nv // 2
    u, v = np.meshgrid(np.linspace(0, Wd, nu), np.arange(nv) * (Hd / nv), indexing='ij')
    ds = np.minimum(v % (Hd / 2), Hd / 2 - v % (Hd / 2))
    de = np.minimum(u, Wd - u)
    h = .10 * np.exp(-ds / .55) * (1 - np.exp(-ds / .06)) * nz(u, v * .25, 5, f=2.4) + .10 * np.exp(-de / .55) * (1 - np.exp(-de / .06)) * nz(u * .25, v, 7, f=2.4)
    h += .035 * nz(u, v, 9, f=.8)
    N = cloth.Cloth(P, 1, 1, wrap=True).normals()
    if N[nu // 2, half // 2, 2] < 0:
        N = -N
    P = P + N * h[..., None]
    m = mats.cotton('pillow', mats.image('pillow', alb), sheen=.3)
    parts.tube_mesh('pillow', P.astype(F), m, ups=0)
    seam = np.concatenate([P[:, 0], P[-1, 1:half], P[::-1, half], P[0, half:][1:], P[:1, 0]])
    parts.binding('pillow_pipe', seam, .13, mats.cotton('pipe', pal['pipe']), flat=1, wobble=.04)


def the_feet(pal):
    sk = mats.skin('skin_feet', sss=.30, scale=.25, sheen=.25, grain=.5)
    for k, f in enumerate((body.NEAR, body.FAR)):
        R, t, size = body.foot_frame(f)
        FT = foot.Foot(leg=.42, seed=6 + k, curl=.2 * k)
        V, Q = sdf.polygonize(FT.skin, foot.LO, foot.HI, .0055 if SCALE > .6 else .009)
        C = FT.paint(V, {n: look.lin(c) for n, c in pal['skin'].items()})
        if f['side'] < 0:
            Q = Q[:, ::-1]
        geo.mesh('foot', (V * size) @ R.T + t, Q, attrs={'Col': C}, mat=sk)


def scale_model(pal):
    """A few trees and one cottage on the ridges of the quilt."""
    P, N = LAID.P0, LAID.N
    nu, nv = P.shape[:2]
    ridge = np.argmax(P[..., 2], 1)
    xr = P[np.arange(nu), ridge, 0]
    up0 = np.array([0, -.12, 1.0])

    def spot(x, down):
        """x along the body, down: how far from the ridge towards us, in world units"""
        i = int(np.argmin(np.abs(xr - x)))
        j = ridge[i]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[i, j:], axis=0), axis=1))]) if down >= 0 else None
        k = j + int(np.searchsorted(s, down)) if down >= 0 else max(0, j - int(-down / 18.0 * nv))
        k = min(k, nv - 1)
        return LAID.P[i, k].astype(float), N[i, k].astype(float)

    rng = np.random.default_rng(12)
    spots = [(8.30, .05, .70), (8.85, .30, .54), (9.25, -.25, .80),                                       # shin
             (11.2, .0, .84), (11.75, .35, .62), (12.25, -.3, .94), (12.8, .25, .58),                     # knee
             (17.1, .10, .78), (17.65, .45, .58), (18.15, -.2, .90), (20.75, .15, .70), (21.25, .50, .54)]  # belly
    at, up = [], []
    for x, d, h in spots:
        p, n = spot(x, d)
        at.append(p)
        up.append(up0 + .25 * n)
    cols = np.array([look.lin(pal['trees'][k % 3]) for k in range(len(spots))])
    tiny.trees(at, up, [h for _, _, h in spots], cols, pal['trunk'], rng)
    p, n = spot(19.35, .12)
    tiny.cottage(p, up0 + .15 * n, .90, pal['house'], turn=math.radians(-14), light=2.2)


def light(mode):
    if mode == 'numb':
        look.sky([(-1, '#3A3668'), (-.1, '#8A78B0'), (.12, '#9C96CC'), (1, '#9AA6DA')], 1.25)
        look.sun((-.66, -.75, -.36), 12.0, '#FF9A62', 4, 'rim')
        look.sun((-.80, -.50, -.10), 4.0, '#FF8A70', 6, 'rim2')
        look.sun((.75, .55, -.75), 1.3, '#B4C2FF', 25, 'moon')
    else:
        look.sky([(-1, '#8C5A66'), (-.1, '#E0A090'), (.15, '#F0C0A8'), (1, '#D8C8DC')], .80)
        look.sun((-1, .30, -.50), 5.2, '#FFC878', 5, 'key')
        look.sun((-1, -.55, -.30), 3.0, '#FFB060', 5, 'rim')


def picture(mode):
    pal = PAL[mode]
    geo.clear()
    want = lambda k: not ONLY or k in ONLY.split('+')
    if want('quilt'):
        info = mats.image('info', np.stack([SHEET.height * 0 + .5, SHEET.open, SHEET.seam], -1))
        q = mats.cotton('quilt', mats.image('quilt', SHEET.albedo(pal['quilt'], border=pal['lining'])), info, glow='#FFA63A', glow_strength=4.0 * pal['glow'])
        LAID.mesh('quilt', q)
        rng = np.random.default_rng(1)
        parts.stitches('stitches', LAID, mats.wool('thread', pal['thread'], sheen=.3, dirt=.25, glow=.30 * pal['glow']), rng)
        bind = mats.cotton('bind', pal['bind'])
        parts.binding('hem_low', LAID.P[::4, -1], .19, bind)
        parts.binding('hem_feet', LAID.P[0, ::4], .19, bind, seed=1)
        parts.binding('hem_top', LAID.P[-1, ::4], .23, bind, seed=2)
    if want('tiny'):
        scale_model(pal)
    if want('chest'):
        chest(pal)
    if want('pillow'):
        the_pillow(pal)
    if want('head'):
        face(pal)
    if want('hair'):
        the_hair(pal)
    if want('hand'):
        the_hand(pal)
    if want('feet'):
        the_feet(pal)
    gm, n, o = look.material('ground')
    look.surface(n, o, n('BsdfDiffuse', Color=look.rgba('#3A3C70' if mode == 'numb' else '#E8A070')))
    look.unseen(geo.mesh('ground', [(-60, -60, 0), (110, -60, 0), (110, 60, 0), (-60, 60, 0)], np.array([[0, 1, 2, 3]]), mat=gm, smooth=False))
    light(mode)
    say(mode, 'built')
    el = math.radians(7)
    zc, D = 5.2 / math.cos(el), 80
    cx, wide = 20.95, 40.96
    w, h = 4096, 1280
    if VIEW == 'head':
        cx, wide, w, h, zc = 32.0, 17.0, 1700, 1280, 5.9
    if VIEW == 'feet':
        cx, wide, w, h, zc = 8.0, 17.0, 1700, 1280, 4.2
    look.camera((cx, -D * math.cos(el), zc + D * math.sin(el)), (cx, 0, zc), ortho=wide)
    look.setup(w, h, SAMPLES, scale=SCALE)
    name = f'giant_{mode}' if VIEW == 'all' else f'giant_{mode}_{VIEW}'
    path = os.path.join(env.WORK, 'raw', name + '.png')
    look.render(path)
    say(mode, 'rendered')
    return path


for mode in MODES:
    raw = os.path.join(env.WORK, 'raw', f'giant_{mode}.png') if 'finish' in W else picture(mode)
    if VIEW == 'all' and SCALE == 1.0:
        finish.deliver(raw, f'giant_{mode}.png')
