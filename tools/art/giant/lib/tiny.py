"""Felt trees and a cottage, very small: they tell you how big the giant is."""
import math
import numpy as np
from . import geo, mats, look, sdf
from .sdf import F


def frame(up, turn=0.0):
    """columns: right, forward, up"""
    z = np.asarray(up, float)
    z = z / np.linalg.norm(z)
    x = np.array([math.cos(turn), math.sin(turn), 0])
    x -= (x @ z) * z
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def trees(at, up, size, cols, trunk, rng, hairs=520, name='trees'):
    """Pom-poms on sticks. at (n, 3), up (n, 3), size (n,) total height, cols (n, 3) linear."""
    at, up, size = [np.asarray(a, float) for a in (at, up, size)]
    n = len(at)
    u = up / np.linalg.norm(up, axis=1, keepdims=True)
    s = np.linspace(0, 1, 6)[None, :, None]
    lean = rng.normal(0, .05, (n, 3)) * size[:, None]
    P = at[:, None] - u[:, None] * (size * .06)[:, None, None] + u[:, None] * s * (size * .62)[:, None, None] + lean[:, None] * s ** 2
    V, Q, _, _ = geo.tubes(P, size[:, None] * .045 * np.linspace(1.15, .85, 6)[None], 8)
    geo.mesh(name + '_trunk', V, Q, mat=mats.wool(name + '_trunk', trunk, grain=60))
    balls(at + u * (size * .66)[:, None] + lean, size * .30, cols, rng, hairs, name)


def balls(c, r, cols, rng, hairs=520, name='pompom'):
    """Pom-poms. c (n, 3) centres, r (n,) radii, cols (n, 3) linear."""
    c, r, cols = np.asarray(c, float), np.asarray(r, float), np.asarray(cols, float)
    n = len(c)
    th, ph = np.meshgrid(np.linspace(0, math.pi, 13), np.linspace(0, 2 * math.pi, 20, endpoint=False), indexing='ij')
    b = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3)
    W = (c[:, None] + b[None] * (r * .80)[:, None, None]).reshape(-1, 3)
    f = geo.grid_faces(13, 20, wrap_v=True)
    geo.mesh(name + '_core', W, np.concatenate([f + i * len(b) for i in range(n)]), attrs={'Col': np.repeat(cols * .55, len(b), 0)},
             mat=mats.wool(name + '_core', None, grain=60))
    m = n * hairs
    i = np.repeat(np.arange(n), hairs)
    d = rng.normal(0, 1, (m, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d2 = d + rng.normal(0, .35, (m, 3))
    t = np.linspace(0, 1, 4)[None, :, None]
    L = r[i] * rng.uniform(.26, .46, m)
    X = (c[i] + d * (r[i] * .74)[:, None])[:, None] + (d[:, None] * t + (d2 - d)[:, None] * t ** 2 * .6) * L[:, None, None]
    sh = rng.uniform(.75, 1.35, (m, 1))
    geo.curves(name, X, (r[i] * .030)[:, None] * np.array([1, 1, .8, .4])[None], col=np.clip(cols[i] * sh, 0, 1), mat=mats.fibre(name))


def pines(at, size, cols, rng, name='pines', sides=14):
    """Felt fir trees: three skirts on a stick, each one slightly crooked."""
    prof = [(.0, .075), (.12, .075), (.13, .30), (.17, .31), (.40, .15), (.41, .25), (.45, .255), (.66, .11), (.67, .19), (.70, .19), (1.0, .012)]
    h, r = np.array(prof).T
    th = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    n, m = len(at), len(prof)
    at, size = np.asarray(at, float), np.asarray(size, float)
    turn = rng.uniform(0, 6.28, (n, 1, 1))
    wob = 1 + rng.normal(0, .10, (n, m, sides)) * (np.arange(m)[None, :, None] > 1)
    lean = rng.normal(0, .06, (n, 2))
    R = r[None, :, None] * wob * rng.uniform(.85, 1.15, (n, 1, 1))
    x = R * np.cos(th + turn) + lean[:, None, None, 0] * h[None, :, None]
    y = R * np.sin(th + turn) + lean[:, None, None, 1] * h[None, :, None]
    z = np.broadcast_to(h[None, :, None] - .05, x.shape)
    V = np.stack([x, y, z], -1) * size[:, None, None, None] + at[:, None, None]
    f = geo.grid_faces(m, sides, wrap_v=True)
    Q = np.concatenate([f + i * m * sides for i in range(n)])
    shade = (.72 + .45 * np.broadcast_to(h[None, :, None], x.shape)) * np.where(np.arange(m)[None, :, None] < 2, .5, 1)
    C = np.asarray(cols, float)[:, None, None] * shade[..., None]
    return geo.mesh(name, V.reshape(-1, 3), Q, attrs={'Col': np.clip(C, 0, 1).reshape(-1, 3)}, mat=mats.wool(name, None, grain=40, dirt=.3))


def cottage(at, up, size, pal, turn=0.0, light=6.0, name='cottage'):
    """A felt house with one lit window. pal: wall, roof, door, glow. The front looks along -y of its own frame."""
    M = frame(up, turn)
    o = np.asarray(at, float)
    put = lambda V: o + (np.asarray(V, float) * size) @ M.T
    nz = sdf.Noise(5)

    def part(tag, fn, lo, hi, col, h=.012, **kw):
        V, Q = sdf.polygonize(lambda p: fn(p) + F(.006) * nz(p[0] * F(7), p[1] * F(7), p[2] * F(7)), lo, hi, h)
        geo.mesh(name + tag, put(V), Q, mat=mats.wool(name + tag, col, grain=70, **kw))

    def wall(p):
        x, y, z = p
        d = sdf.box(p, (0, 0, .26), (.36, .28, .34), .05)
        gable = sdf.smax(np.abs(x) * F(.78) + (z - F(.96)) * F(.62), np.abs(y) - F(.27), F(.04))
        return sdf.smin(d, sdf.smax(gable, F(.4) - z, F(.03)), F(.03))

    def roof(p):
        x, y, z = p
        q = np.abs(x) * F(.78) + (z - F(1.02)) * F(.62)
        d = np.maximum(np.abs(q) - F(.03), np.maximum(np.abs(y) - F(.33), np.abs(x) - F(.49)))
        return d - F(.035)

    part('_wall', wall, (-.5, -.4, -.12), (.5, .4, 1.05), pal['wall'])
    part('_roof', roof, (-.65, -.45, .3), (.65, .45, 1.2), pal['roof'])
    part('_door', lambda p: sdf.smin(sdf.box(p, (.13, -.29, .16), (.085, .03, .19), .02), sdf.ellipsoid(p, (.13, -.29, .34), (.085, .03, .085)), F(.02)),
         (-.1, -.4, -.1), (.3, -.2, .5), pal['door'])
    part('_frame', lambda p: sdf.smax(sdf.box(p, (-.14, -.29, .36), (.115, .03, .115), .02), -sdf.box(p, (-.14, -.32, .36), (.075, .06, .075), .01), F(.01)),
         (-.3, -.4, .2), (.02, -.2, .52), pal['door'])
    part('_chimney', lambda p: sdf.box(p, (.22, .06, .95), (.075, .075, .22), .025), (.1, -.1, .6), (.35, .2, 1.25), pal['door'])
    part('_window', lambda p: sdf.box(p, (-.14, -.283, .36), (.08, .015, .08), .01), (-.3, -.35, .25), (.02, -.24, .5), pal['glow'], glow=light, dirt=0)
