"""giant_standing.png, 2048 x 2048: up at sunrise, fast asleep all the same. The countryside still sticks to the pyjamas.

blender -b --factory-startup -P tools/art/giant/standing.py -- [scale=1.0] [samples=176] [finish]
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from lib import env, sdf, geo, look, mats, parts, hand, foot, limbs, portrait, tiny, finish
from lib.sdf import F, rot, smin, smax, cut
from lib.env import say
from lib.portrait import PAL

A = env.args(globals().get('ARGS'))
W = A['words']
SCALE = A.get('scale', 1.0)
SAMPLES = A.get('samples', 176)
BIG = SCALE > .6

# Figure space: the soles on z = 0, the giant looks along -y, its right side is -x. 1 = half a head.
HEAD_AT, HEAD_R = np.array([0, -.06, 4.74]), rot('z', -15) @ rot('x', -3) @ rot('y', 5)
NZ = sdf.Noise(17)
STRIPE = .205


# ------------------------------------------------------------------ jacket
def body(p):
    x, y, z = p
    q = (np.abs(x), y, z)
    d = sdf.roundcone(p, (0, .05, 3.02), (0, -.13, 2.15), .70, .97)
    d = smin(d, sdf.roundcone(p, (0, -.13, 2.15), (0, -.04, 1.15), .97, 1.00), F(.3))
    d = smin(d, sdf.roundcone(q, (.36, .08, 3.20), (.82, .06, 3.08), .38, .40), F(.30))
    return d


def jacket(p):
    x, y, z = p
    d = body(p)
    an = np.arctan2(x, -y)
    low = sdf.smoothstep(F(2.5), F(1.4), z)
    d = d - F(.055) * low * NZ(np.cos(an) * F(2.6) + 5, np.sin(an) * F(2.6), z * F(.35))                # the skirt of the jacket waves
    n = NZ(x * F(1.6) + z * F(.5), y * F(1.3), z * F(1.5) - np.abs(x) * F(.9))
    d = d + F(.045) * np.exp(-(n / F(.13)) ** 2)                                                          # creases
    hem = F(1.36) + F(.035) * NZ(np.cos(an) * F(1.8), np.sin(an) * F(1.8), 3)
    inner = smax(d + F(.07), z - F(2.0), F(.05))
    d = smax(d, hem - z, F(.05))
    return smax(d, -inner, F(.03))


def stripes(s, V, pal=PAL['pyj']):
    q = s / STRIPE % 1
    bd = lambda c, w: np.clip(.5 + (w / 2 - np.abs((q - c + .5) % 1 - .5)) / .07, 0, 1)[:, None]
    g, b, t = [look.lin(c) for c in pal]
    C = np.tile(g, (len(V), 1))
    C += (b - C) * bd(.30, .40)
    C += (t - C) * bd(.72, .07)
    C += (t - C) * bd(.86, .05) * .8
    x, y, z = V.T
    return np.clip(C * (1 + .05 * NZ(x, y, z, f=3.0) + .05 * NZ(x, y, z, f=11.0))[:, None], 0, 1)


def flannel(name):
    return mats.wool(name, None, sheen=.5, strength=.15, grain=90, dirt=.18)


def ring_on(fn, c, axis, n, r0, inset=0.0):
    """a closed line round a shape, found from outside"""
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = np.array([0, -1.0, 0]) - axis[1] * -axis
    a /= np.linalg.norm(a)
    b = np.cross(axis, a)
    t = np.linspace(0, 2 * math.pi, n)
    d = np.cos(t)[:, None] * a + np.sin(t)[:, None] * b
    P, N = sdf.project(fn, np.asarray(c, float) + d * r0, -d, steps=80)
    return P - N * inset, N


def the_jacket():
    V, Q = sdf.polygonize(jacket, (-1.5, -1.3, 1.2), (1.5, 1.2, 3.75), .012 if BIG else .02)
    V = V.astype(float)
    geo.mesh('jacket', V, Q, attrs={'Col': stripes(np.arctan2(V[:, 0], .10 - V[:, 1]) * .95, V)}, mat=flannel('flannel_j'))
    pipe = mats.cotton('pipe_j', PAL['pipe'], grain=90)
    P, N = ring_on(jacket, (0, -.06, 1.43), (0, 0, 1), 200, 1.6)
    parts.binding('hem', P + N * .004, .030, pipe, flat=1)
    zz = np.linspace(3.45, 1.40, 70)
    P, N = sdf.project(jacket, np.stack([np.full(70, .07), np.full(70, -2.0), zz], 1), (0, 1, 0))
    parts.binding('front', P + N * .006, .024, pipe, flat=1)
    bm, bt = mats.cotton('button', PAL['button'], rough=.35, sheen=0, nap=0), mats.wool('bt', PAL['pipe'], grain=90)
    for zb in (3.14, 2.66, 2.18, 1.72):
        P, N = sdf.project(jacket, np.array([[-.05, -2.0, zb]]), (0, 1, 0))
        parts.button('b', P[0] + N[0] * .016, N[0], .085, bm, bt)
    # a pocket on our side
    u = np.linspace(0, 1, 26)
    edge = np.array([(-.66, 2.74)] + [(-.66 + .02 * math.sin(k), 2.74 - .46 * k) for k in u] + [(-.64 + .40 * k, 2.28 - .03 * math.sin(k * math.pi)) for k in u] + [(-.24, 2.28 + .46 * k) for k in u])
    P, N = sdf.project(jacket, np.stack([edge[:, 0], np.full(len(edge), -2.0), edge[:, 1]], 1), (0, 1, 0))
    parts.binding('pocket', P + N * .004, .014, mats.cotton('pocket', '#8C9BC6', grain=90), flat=1)
    top = np.stack([np.linspace(-.67, -.23, 30), np.full(30, -2.0), np.full(30, 2.745)], 1)
    P, N = sdf.project(jacket, top, (0, 1, 0))
    parts.binding('pocket_top', P + N * .008, .026, pipe, flat=1)


# ------------------------------------------------------------------ trousers and feet
LEGS = [dict(side=-1, y=.50, out=12, lift=24), dict(side=1, y=-.52, out=-6, lift=0)]                      # right one behind with its heel up, left one in front


def the_legs():
    skin = {k: look.lin(c) for k, c in PAL['skin'].items()}
    size = 1.22
    for L in LEGS:
        s, y = L['side'], L['y']
        # the foot first: it turns about its ball when the heel goes up
        up, fwd = np.array([0, 0, 1.0]), rot('z', L['out']) @ np.array([0, -1.0, 0])
        R = np.stack([up, np.cross(fwd, up) * (-s), fwd], 1)
        ball = np.array([-.12, 0, .72])
        at = np.array([.43 * s, y + .20, .135 * size]) + R @ ball * size
        R = rot(np.cross(fwd, up), -L['lift']) @ R
        at = at - R @ ball * size
        ankle = at + R @ np.array([.17, 0, .155]) * size
        FT = foot.Foot(leg=.30, seed=6 + s, curl=.0)
        V, Q = sdf.polygonize(FT.skin, foot.LO, foot.HI, .0085 if BIG else .014)
        C = FT.paint(V, skin)
        geo.mesh('foot', (V.astype(float) * size) @ R.T + at, Q if np.linalg.det(R) > 0 else Q[:, ::-1], attrs={'Col': C},
                 mat=mats.skin('skin_f', sss=.30, scale=.07, sheen=.25, grain=.12, size=4.3))
        # the trouser leg comes down over the ankle
        low = ankle[2] - .02
        path = [(.30 * s, .02, 1.95), (.38 * s, ankle[1] * .45 - .05, 1.25), ankle + [0, 0, .42], ankle + [0, 0, -.10]]
        leg = parts.Arm(path, [.58, .56, .52, .49, .47, .49], folds=((.88, 1.2), (.55, .6)), depth=.085, seed=21 + s, up=(0, -1.0, 0), wide=.15)

        def f(p, leg=leg, s=s, low=low):
            d = leg(p)
            hem = F(low) + F(.03) * NZ(p[0] * F(2.2) + s * 4, p[1] * F(2.2), 8)
            inner = smax(d + F(.06), p[2] - F(low + .26), F(.04))
            return smax(smax(d, hem - p[2], F(.04)), -inner, F(.03))

        V, Q = sdf.polygonize(f, (min(-.3 * s, s * 1.1), -1.3, .05), (max(-.3 * s, s * 1.1), 1.3, 2.1), .012 if BIG else .02)
        V = V.astype(float)
        c = leg.where(tuple(V.T.astype(F)))
        geo.mesh('trouser', V, Q, attrs={'Col': stripes(c[2] * .50, V)}, mat=flannel('flannel_t'))
        P, N = ring_on(f, (ankle[0], ankle[1], low + .05), (0, 0, 1), 140, 1.0)
        parts.binding('trouser_hem', P + N * .004, .028, mats.cotton('pipe_t', PAL['pipe'], grain=90), flat=1)


# ------------------------------------------------------------------ arms
KH = .47
DROOP = dict(index=(8, 16, 10, 8), middle=(10, 17, 10, 1), ring=(14, 19, 11, -6), little=(19, 22, 12, -14), thumb=(44, 14, 10, 12))
ARMS = [dict(side=-1, path=[(-.74, .06, 3.04), (-.92, -.86, 2.92), (-.74, -1.74, 2.98)]),
        dict(side=1, path=[(.74, .06, 3.04), (.84, -.90, 3.12), (.50, -1.84, 3.28)])]


def the_arms():
    out = []
    for a in ARMS:
        s = a['side']
        path = np.array(a['path'], float)
        arm = parts.Arm(path, [.47, .46, .43, .41, .38, .33, .20], folds=((.50, 1.0), (.93, .8)), depth=.050, seed=13 + s, up=(0, 0, 1.0), wide=.15)
        d = path[2] - path[1]
        d /= np.linalg.norm(d)
        limbs.the_sleeve(arm, path[2] + d * .06, d, size=KH, side=(-.9, 0, .2), radius=.565, big=BIG)
        droop = math.radians(30)
        x = d * math.cos(droop) + np.array([0, 0, -1.0]) * math.sin(droop)
        x /= np.linalg.norm(x)
        z = np.array([0, 0, 1.0]) - x[2] * x
        z /= np.linalg.norm(z)
        M = np.stack([x, np.cross(z, x), z], 1)
        if s > 0:
            M = M @ limbs.LEFT
        limbs.the_hand(hand.Hand(DROOP, arm=.45), M, path[2] + d * .14, KH, big=BIG)
        out.append(arm)
    return out


# ------------------------------------------------------------------ the countryside on top of it
def souvenirs(arms):
    """A cottage in the hair, trees on shoulder and sleeve: they went to sleep on a hill, too."""
    def top(fn, x, y, z=9.0):
        P, N = sdf.project(fn, np.array([[x, y, z]]), (0, 0, -1), far=12.0, steps=90)
        return P[0], N[0]

    sh = lambda p: smin(body(p), arms[0](p), F(.05))
    cols = ['#8FB07A', '#D9925A', '#B0789A', '#9DB48A']
    at, up, size, col = [], [], [], []
    for k, (x, y, h) in enumerate([(-.84, .20, .38), (-1.02, .04, .28), (-.80, -.10, .46), (-.95, -.92, .30), (-.88, -1.12, .40)]):
        p, n = top(sh, x, y)
        at.append(p)
        up.append(np.array([0, 0, 1.0]) + .3 * n)
        size.append(h)
        col.append(look.lin(cols[k % 4]))
    tiny.trees(at, up, size, np.array(col), '#7A5246', np.random.default_rng(4))
    return top


def picture():
    geo.clear()
    yaw, elev, dist, wide = -50, -11, 12.5, 7.35
    e, y = math.radians(elev), math.radians(yaw)
    d = np.array([math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)])
    right = np.array([math.cos(y), math.sin(y), 0])
    up = np.cross(d, right)
    at = right * .52 + np.array([0, 0, 3.14])
    P = lambda a, b, c: at + right * a + up * b + d * c
    locks = portrait.wig()
    with geo.placed(HEAD_R, HEAD_AT):
        seen = math.radians(-22)                                                # the gaze goes past the camera, straight on
        portrait.face('blank', np.array([math.sin(seen), -math.cos(seen), 0]) * 9, BIG, locks)
    with geo.placed(rot('z', -5), HEAD_AT + [0, .02, 0]):
        portrait.collar()
    the_jacket()
    say('jacket')
    the_legs()
    say('legs')
    arms = the_arms()
    say('arms')
    souvenirs(arms)
    # the cottage sits where the hair is highest
    X, r = locks
    Y = (X.reshape(-1, 3) @ HEAD_R.T) + HEAD_AT
    rr = np.repeat(r, X.shape[1])
    near = np.hypot(Y[:, 0] + .10, Y[:, 1] + .05) < .34
    k = np.argmax(np.where(near, Y[:, 2] + rr * .6, -9))
    tiny.cottage(np.array([-.10, -.05, Y[k, 2] + rr[k] * .35]), (-.10, .06, 1.0), .36, dict(wall='#FFF0D4', roof='#C9604E', door='#8A5A50', glow='#FFC27A'), turn=math.radians(-38), light=1.1)
    look.sky([(-1, '#4A3C66'), (-.1, '#8C7CB4'), (.2, '#B4A6CE'), (1, '#B8C0E4')], .55)
    k = 2.2
    q = k * k
    look.area(P(4.4 * k, 2.0 * k, 2.6 * k), at, 2.2 * k, 470 * q, '#FFBE80', name='key')
    look.area(P(3.4 * k, 1.4 * k, -3.2 * k), at, 1.6 * k, 1000 * q, '#FF9454', name='rim')
    look.area(P(-4.5 * k, 1.5 * k, 3.0 * k), at, 3.5 * k, 95 * q, '#AEB6F6', name='fill')
    look.area(P(-1.0 * k, .6 * k, 6.5 * k), at, 4.0 * k, 70 * q, '#FFDCC0', name='front')
    look.camera(P(0, 0, dist), at, lens=36 * dist / wide)
    look.setup(2048, 2048, SAMPLES, scale=SCALE)
    say('built')
    raw = os.path.join(env.WORK, 'raw', 'giant_standing.png')
    look.render(raw)
    say('rendered')


if 'finish' not in W:
    picture()
if SCALE == 1.0:
    finish.deliver(os.path.join(env.WORK, 'raw', 'giant_standing.png'), 'giant_standing.png')
