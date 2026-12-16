"""face_asleep, face_smile, face_blank, face_awake: 1536 x 1536, the same three-quarter view, only the face moves.

blender -b --factory-startup -P tools/art/giant/faces.py -- [asleep] [smile] [blank] [awake] [scale=1.0] [samples=176] [fresh] [finish]
fresh: simulate the hair again. finish: no rendering, only the last step from the raw pictures.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from lib import env, sdf, geo, look, mats, parts, portrait, finish
from lib.sdf import F
from lib.env import say
from lib.portrait import PAL

A = env.args(globals().get('ARGS'))
W = A['words']
KINDS = ['asleep', 'smile', 'blank', 'awake']
WHICH = [m for m in KINDS if m in W] or KINDS
SCALE = A.get('scale', 1.0)
SAMPLES = A.get('samples', 176)
BIG = SCALE > .6
YAW, PITCH = -16, -6                                  # the camera stands to the left of the nose and a little below
HAIR = portrait.wig('fresh' in W)


NZ = sdf.Noise(31)


def bust(p):
    """shoulders in a pyjama jacket; the picture fades out below them"""
    x, y, z = p
    q = (np.abs(x), y, z)
    d = sdf.roundcone(p, (0, .12, -1.45), (0, .16, -2.3), .74, .98)
    d = sdf.smin(d, sdf.roundcone(q, (.42, .20, -1.72), (1.12, .26, -2.12), .44, .47), F(.30))
    # the sleeve is set in with a seam, and the cloth creases a little
    seam = np.abs(q[0] - F(.98) - F(.10) * (z + F(1.7))) - F(.004)
    d = sdf.cut(d, np.sqrt(d ** 2 + np.maximum(seam, 0) ** 2) - F(.012), F(.05))
    n = NZ(x * F(2.2) + z * F(1.1), y * F(1.2), z * F(1.3) - np.abs(x) * F(1.2))
    return d - F(.030) * n - F(.035) * np.exp(-(NZ(x * F(1.7) - z, y, z * F(1.6) + 9) / F(.15)) ** 2) * F(-1)


def jacket():
    V, Q = sdf.polygonize(bust, (-1.9, -1.1, -2.35), (1.9, 1.3, -.95), .010 if BIG else .016)
    x, y, z = V.T.astype(float)
    sl = np.abs(x) > .98 + .10 * (z + 1.7)
    # stripes run down the front; on the sleeves they follow the arm
    s = np.where(sl, (y - .2) * 1.0 + (z + .5 * np.abs(x)) * .75, np.arctan2(x, .62 - y) * 1.02) + .006 * NZ(x * 3, y * 3, z * 3)
    q = s / .205 % 1
    bd = lambda c, w: np.clip(.5 + (w / 2 - np.abs((q - c + .5) % 1 - .5)) / .06, 0, 1)[:, None]
    g, b, t = [look.lin(c) for c in PAL['pyj']]
    C = np.tile(g, (len(V), 1))
    C += (b - C) * bd(.30, .40)
    C += (t - C) * bd(.72, .07)
    C += (t - C) * bd(.86, .05) * .8
    C *= (1 + .05 * NZ(x, y, z, f=3.0) + .05 * NZ(x, y, z, f=11.0))[:, None]
    geo.mesh('jacket', V, Q, attrs={'Col': np.clip(C, 0, 1)}, mat=mats.wool('flannel_v', None, sheen=.5, strength=.15, grain=120, dirt=.18))
    # the edge of the front, with its piping and buttons
    zz = np.linspace(-1.22, -2.1, 60)
    P, N = sdf.project(bust, np.stack([np.full(60, .06), np.full(60, -2.0), zz], 1), (0, 1, 0))
    parts.binding('front', P + N * .006, .022, mats.cotton('pipe_f', PAL['pipe'], grain=120), flat=1)
    for zb in (-1.46, -1.80):
        P, N = sdf.project(bust, np.array([[-.04, -2.0, zb]]), (0, 1, 0))
        parts.button('b', P[0] + N[0] * .014, N[0], .070, mats.cotton('button', PAL['button'], rough=.35, sheen=0, nap=0), mats.wool('bt', PAL['pipe'], grain=120))


def picture(kind):
    geo.clear()
    y, pt = math.radians(YAW), math.radians(PITCH)
    d = np.array([math.sin(y) * math.cos(pt), -math.cos(y) * math.cos(pt), math.sin(pt)])
    portrait.face(kind, d * 9, BIG, HAIR)
    portrait.collar()
    jacket()
    look.sky([(-1, '#4A3C66'), (-.1, '#8C7CB4'), (.2, '#B4ACD4'), (1, '#C4C8E6')], .76)
    right = np.array([math.cos(y), math.sin(y), 0])
    up = np.cross(right, -d)
    up = -up if up[2] < 0 else up
    at = np.array([0, -.10, -.03])
    P = lambda a, b, c_: at + right * a + up * b + d * c_
    look.area(P(4.2, 2.6, 3.0), at, 2.2, 410, '#FFC896', name='key')
    look.area(P(3.2, 1.8, -3.4), at, 1.6, 420, '#FF9E5E', name='rim')
    look.area(P(-4.5, 1.5, 3.0), at, 3.5, 150, '#C2C0F0', name='fill')
    look.area(P(-1.0, .6, 6.5), at, 4.0, 135, '#FFDCC0', name='front')                          # soft light from where we stand: no grey chin
    look.camera(P(0, 0, 11), at, lens=36 * 11 / 3.75, roll=-2)
    look.setup(1536, 1536, SAMPLES, scale=SCALE)
    path = os.path.join(env.WORK, 'raw', f'face_{kind}.png')
    say(kind, 'built')
    look.render(path)
    say(kind, 'rendered')
    return path


def fade(a):
    """the shoulders end in nothing"""
    h = a.shape[0]
    v = (np.arange(h) + .5)[:, None] / h
    a[..., 3] *= sdf.smoothstep(.985, .875, v).astype(np.float32)
    return a


for k in WHICH:
    raw = os.path.join(env.WORK, 'raw', f'face_{k}.png') if 'finish' in W else picture(k)
    if SCALE == 1.0:
        finish.deliver(raw, f'face_{k}.png', fade)
