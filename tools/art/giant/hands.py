"""hand_slam (2048 x 2048), hand_open (2048 x 1280) and hand_grip_1..3 (1536 x 1024): the same left hand, the same sleeve.

blender -b --factory-startup -P tools/art/giant/hands.py -- [slam] [open] [grip1] [grip2] [grip3] [scale=1.0] [samples=176] [fresh] [finish]
fresh: simulate the cloth again. finish: no rendering, only the last step from the raw pictures.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from lib import env, sdf, geo, look, mats, parts, quilt, cloth, hand, limbs, finish
from lib.sdf import F, rot
from lib.env import say, cached
from lib.limbs import LEFT

A = env.args(globals().get('ARGS'))
W = A['words']
ALL = ['slam', 'open', 'grip1', 'grip2', 'grip3']
WHICH = [m for m in ALL if m in W] or ALL
FRESH = 'fresh' in W
SCALE = A.get('scale', 1.0)
SAMPLES = A.get('samples', 176)
BIG = SCALE > .6

def light(P, at, k=1.0, key=1.0, sky=.62):
    """the same light as on the faces: low sun from the right, cool sky from the left"""
    look.sky([(-1, '#4A3C66'), (-.1, '#8C7CB4'), (.2, '#A9A4D0'), (1, '#B8C0E4')], sky)
    q = k * k
    look.area(P(4.2 * k, 2.6 * k, 3.0 * k), at, 2.2 * k, 330 * q * key, '#FFC48A', name='key')
    look.area(P(3.2 * k, 1.8 * k, -3.4 * k), at, 1.6 * k, 420 * q, '#FF9E5E', name='rim')
    look.area(P(-4.5 * k, 1.5 * k, 3.0 * k), at, 3.5 * k, 120 * q, '#B4B8F4', name='fill')


def view(at, elev, wide, dist=16.0, w=2048, h=2048, yaw=0.0):
    """Camera in front, a little above. wide: width of the picture in world units at the target. Returns P(right, up, towards us)."""
    e, y = math.radians(elev), math.radians(yaw)
    d = np.array([math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)])
    right = np.array([math.cos(y), math.sin(y), 0])
    up = np.cross(d, right)
    at = np.asarray(at, float)
    look.camera(at + d * dist, at, lens=36 * dist / wide)
    look.setup(w, h, SAMPLES, scale=SCALE)
    return lambda a, b, c: at + right * a + up * b + d * c


# ------------------------------------------------------------------ slam
def slam():
    t = math.radians(46)                             # how far the fingers lean towards us
    x = np.array([-.10, -math.sin(t), -math.cos(t)])
    x /= np.linalg.norm(x)
    z = np.array([0, -math.cos(t), math.sin(t)])
    z -= (z @ x) * x
    z /= np.linalg.norm(z)
    M = np.stack([x, np.cross(z, x), z], 1) @ LEFT
    H = hand.Hand(hand.SLAM, arm=.45)
    limbs.the_hand(H, M, (0, 0, 0), big=BIG)
    path = [np.array([1.06, 1.10, 5.4]), np.array([.80, .80, 3.6]), np.array([.48, .46, 2.1]), np.array([.20, .16, .84])]
    arm = parts.Arm(path, [.98, .95, .91, .86, .80, .70, .43], folds=((.60, .8), (.92, 1.0)), depth=.075, seed=7, up=(1, 0, 0), wide=.15)
    d = path[3] - path[2]
    d /= np.linalg.norm(d)
    limbs.the_sleeve(arm, path[3] + d * .20, d, side=(.1, -1, .1), radius=.565, big=BIG)
    at = np.array([.14, 0, .37])
    P = view(at, 8, 4.60)
    light(P, at, key=1.25)


# ------------------------------------------------------------------ the open hand
OPEN_ELEV, OPEN_TURN = 36, -11                                             # the camera looks down on the palm; everything is turned a little in the picture


def offer():
    x = np.array([-.90, -.40, .10])
    x /= np.linalg.norm(x)
    z = np.array([.04, .30, -.95])
    z -= (z @ x) * x
    z /= np.linalg.norm(z)
    M = np.stack([x, np.cross(z, x), z], 1)                             # the other hand, the right one: the thumb stays behind
    e = math.radians(OPEN_ELEV)
    T = rot((0, -math.cos(e), math.sin(e)), OPEN_TURN)
    limbs.the_hand(hand.Hand(hand.OPEN, arm=.45, palm=True), T @ M, (0, 0, 0), big=BIG)
    path = [T @ q for q in (np.array([3.1, 1.55, -3.1]), np.array([2.15, 1.05, -1.90]), np.array([1.35, .62, -.90]), np.array([.66, .26, -.20]))]
    arm = parts.Arm(path, [.98, .95, .91, .87, .80, .70, .43], folds=((.55, .8), (.92, 1.0)), depth=.075, seed=9, up=(0, 0, 1.0), wide=.15)
    d = path[3] - path[2]
    d /= np.linalg.norm(d)
    limbs.the_sleeve(arm, path[3] + d * .12, d, side=(-.2, -1, .35), radius=.565, big=BIG)
    at = np.array([-.16, -.10, -.10])
    P = view(at, OPEN_ELEV, 4.70, w=2048, h=1280)
    light(P, at, key=1.7, sky=.85)
    look.area(P(-1.2, 4.2, 3.4), at, 3.0, 150, '#FFDDB0', name='morning')                    # it is bright day by now


def fade_corner(a):
    """the arm comes out of the light, down on the right"""
    h, w = a.shape[:2]
    v = (np.arange(h) + .5)[:, None] / w
    u = (np.arange(w) + .5)[None, :] / w
    t = (u - .86) * .72 + (v - .38) * .69
    a[..., 3] *= (sdf.smoothstep(.10, -.04, t) * sdf.smoothstep(.994, .95, u) * sdf.smoothstep(.618, .58, v)).astype(np.float32)
    return a


# ------------------------------------------------------------------ the hand on the hem
KH = 1.85                                             # size of the hand in the lying picture, whose units are used here
GRIP = {1: dict(pose=hand.GRIP1, pull=.10, reach=2.2, lift=0.0, tip=17, up=1.66),
        2: dict(pose=hand.GRIP2, pull=.42, reach=2.7, lift=0.0, tip=20, up=1.78),
        3: dict(pose=hand.GRIP3, pull=.68, reach=3.2, lift=.12, tip=22, up=1.84, sink=.42)}


def hill(p):
    d = sdf.ellipsoid(p, (.6, 2.2, -5.4), (6.6, 4.6, 6.0))
    d = sdf.smin(d, sdf.ellipsoid(p, (-4.4, 2.4, -6.0), (3.6, 4.2, 4.9)), F(2.0))
    return sdf.smin(d, p[2] + F(6.0), F(1.5))


def grip_hand(g):
    """where the hand sits: it comes from behind, over the hem"""
    a, e = math.radians(g['tip']), math.radians(6)
    x = np.array([-math.sin(e) * math.cos(a), -math.cos(e) * math.cos(a), -math.sin(a)])
    z = np.array([0, 0, 1.0]) - x[2] * x
    z /= np.linalg.norm(z)
    M = np.stack([x, np.cross(z, x), z], 1) @ LEFT
    return M, np.array([.95, 3.05, g['up']])


def do_grip(level):
    g = GRIP[level]
    M, at = grip_hand(g)
    H = hand.Hand(g['pose'], arm=.30)
    hp = sdf.Placed(H.skin, M, at, KH)
    nu, nv, hem, long = 81, 171, 2.75, 7.6
    x = np.linspace(-8.6, 9.2, nv)
    yy = np.linspace(hem, -3.4, 400)
    Y, X = np.meshgrid(yy, x, indexing='ij')
    P, _ = sdf.project(hill, np.stack([X.ravel(), Y.ravel(), np.full(X.size, 4.0)], 1), (0, 0, -1), far=14.0, steps=90)
    P = P.reshape(len(yy), nv, 3)
    G = np.zeros((nu, nv, 3), F)
    for j in range(nv):                                                # even steps down the slope, from the hem
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, j], axis=0), axis=1))])
        t = np.linspace(min(long, s[-1]), 0, nu)
        G[:, j] = np.stack([np.interp(t, s, P[:, j, a]) for a in range(3)], 1)
    P = G
    S = sdf.Sampled(hill, (-10, -5, -7), (11, 7, 3), .12)
    HS = sdf.Sampled(hp, at + [-3.2, -5.2, -3.4], at + [3.2, 2.5, 1.6], .06)
    c0 = at + M[:, 0] * KH * .90                                       # the middle of the grip
    R0 = P.copy()
    for lev, (steps, dt) in enumerate(((260, .10), (160, .07))):
        if lev:
            P, R0 = cloth.refine(P), cloth.refine(R0)
        ru = np.linalg.norm(np.diff(R0, axis=0), axis=-1).astype(F) * F(1.01)
        rv = np.linalg.norm(np.diff(R0, axis=1), axis=-1).astype(F) * F(1.03)
        C = cloth.Cloth(P, ru, rv, stretch=1, squash=.85, shear=.08, bend=.45, reach=(2, 4) if lev == 0 else (2, 4, 8), gravity=(0, 0, -.7), damp=.95, thick=.16, friction=.12)
        C.colliders = [S]
        rr = np.sqrt(((R0[..., 0] - c0[0]) / g['reach']) ** 2 + ((R0[..., 1] - c0[1]) / (g['reach'] * .8)) ** 2)
        w = np.clip(1 - rr, 0, 1) ** .5
        goal = R0.copy()
        goal[..., 0] += (c0[0] - goal[..., 0]) * F(g['pull'])
        goal[..., 1] += (c0[1] - goal[..., 1]) * F(g['pull'] * .5)
        goal[..., 2] += F(g['lift']) * w
        far = np.clip((np.abs(R0[..., 0] - .3) - 5.6) / 1.2, 0, 1)            # the sides stay where they are

        def hold(c, it, w=w[..., None], far=far[..., None], goal=goal, R0=R0):
            k = min(1.0, (it + 1) / (steps * .6)) if lev == 0 else 1.0
            t = R0 + (goal - R0) * F(k)
            c.P += (t - c.P) * (w * F(.16)) * np.array([1, 1, .35], F)
            c.P += (R0 - c.P) * (far * F(.1))

        C.step(steps, dt=dt, callback=hold)
        P = C.P
        say('grip', level, lev, P.shape, 'z', P[..., 2].min(), P[..., 2].max())
    P = parts.smooth_rows(parts.smooth_rows(P, 1.6, 0), 1.6, 1).astype(F)
    # the hand presses into it: whatever is inside the hand sinks into the hill
    inwards = -S(P)[1]
    for _ in range(40):
        d, _g = HS(P)
        P = P + inwards * (np.clip(F(g.get('sink', .10)) - d, 0, .12) * F(.5))[..., None]
        near = np.exp(-(np.clip(d, 0, None) / F(.28 + g.get('sink', .10))) ** 2)[..., None]                       # and no sharp teeth beside the fist
        P = (P + (parts.smooth_rows(parts.smooth_rows(P, .9, 0), .9, 1) - P) * near * F(.35)).astype(F)
    return P, (float(long), float(np.linalg.norm(np.diff(R0, axis=1), axis=-1).sum(1).mean()))


def grip(level):
    g = GRIP[level]
    P, (U, L) = cached(f'grip{level}', lambda: do_grip(level), FRESH)
    M, at = grip_hand(g)
    limbs.the_hand(hand.Hand(g['pose'], arm=.30), M, at, KH, big=BIG)
    w = at - M[:, 0] * .30 * KH
    path = [np.array([4.6, 9.4, -3.2]), np.array([3.8, 7.9, -1.2]), np.array([2.5, 6.0, .75]), w + [.16, .42, .10]]
    arm = parts.Arm(path, [1.40, 1.38, 1.34, 1.30, 1.22, 1.12, .78], folds=((.55, .8), (.90, 1.0)), depth=.14, seed=7, up=(0, 0, 1.0), wide=.15)
    d = path[3] - path[2]
    d /= np.linalg.norm(d)
    limbs.the_sleeve(arm, path[3] + d * .20, d, size=KH, side=(-.4, -1, .5), radius=.56, big=BIG)
    sheet = quilt.Sheet(U, L, ppu=110 if BIG else 70, seed=11, zone=lambda s, t: 1.0 + .25 * t, small=3.6, big=7.5, longest=3.4, border=1.05)
    laid = parts.Laid(P, sheet, ups=2, flip=True)
    pal = quilt.NUMB
    info = mats.image('info', np.stack([sheet.height * 0 + .5, sheet.open, sheet.seam], -1))
    laid.mesh('quilt', mats.cotton('quilt', mats.image('quilt', sheet.albedo(pal, border='#8791C4')), info))
    parts.stitches('stitches', laid, mats.wool('thread', '#B4BEEA', sheen=.3), np.random.default_rng(1))
    parts.binding('hem', laid.P[-1, ::4], .23, mats.cotton('bind', '#4C5296'), seed=2)
    at = np.array([.55, 1.2, .25])
    V = view(at, 19, 12.4, dist=44, w=1536, h=1024)
    light(V, at, k=2.6)


def fade_hill(a):
    """the hill ends in mist"""
    h, w = a.shape[:2]
    v = (np.arange(h) + .5)[:, None] / h
    u = np.abs((np.arange(w) + .5)[None, :] / w - .5) * 2
    a[..., 3] *= (sdf.smoothstep(.985, .74, v) * sdf.smoothstep(.905, .64, u)).astype(np.float32)
    return a


def fade_top(a):
    h = a.shape[0]
    v = (np.arange(h) + .5)[:, None] / h
    a[..., 3] *= sdf.smoothstep(.012, .10, v).astype(np.float32)
    return a


BUILD = dict(slam=slam, open=offer, grip1=lambda: grip(1), grip2=lambda: grip(2), grip3=lambda: grip(3))
GRADE = dict(slam=fade_top, open=fade_corner, grip1=fade_hill, grip2=fade_hill, grip3=fade_hill)
NAME = dict(slam='hand_slam', open='hand_open', grip1='hand_grip_1', grip2='hand_grip_2', grip3='hand_grip_3')

for k in WHICH:
    if k not in BUILD:
        continue
    raw = os.path.join(env.WORK, 'raw', NAME[k] + '.png')
    if 'finish' not in W:
        geo.clear()
        BUILD[k]()
        say(k, 'built')
        look.render(raw)
        say(k, 'rendered')
    if SCALE == 1.0:
        finish.deliver(raw, NAME[k] + '.png', GRADE.get(k))
