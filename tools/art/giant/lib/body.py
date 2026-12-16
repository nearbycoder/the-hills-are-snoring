"""The giant lying on its back. World units: 1 = 100 pixels of giant_numb.png. Feet at small x, head at large x,
the camera looks along +y, z is up, the ground is z = 0."""
import numpy as np
from .sdf import F, smin, smax, sphere, ellipsoid, tube, rot, Placed, smoothstep


# the feet stick out at the end: the quilt is a little too short
NEAR = dict(at=(3.95, -2.3, 1.02), spin=40, size=5.15, side=-1)
FAR = dict(at=(2.75, 1.9, 1.10), spin=14, size=5.55, side=1)


def foot_frame(f):
    """Rotation (columns = axes of foot space) and place of a foot. side 1: the big toe is on our side."""
    a = np.radians(f['spin'])
    x = np.array([np.cos(a), np.sin(a), 0])                          # the sole looks along -x
    z = np.array([-.10, 0, 1.0])
    z -= (z @ x) * x
    z /= np.linalg.norm(z)
    y = np.cross(z, x) * f['side']
    return np.stack([x, y, z], 1), np.array(f['at'], float), f['size']


def insteps(p):
    """the part of the feet that the quilt lies on: without toes"""
    d = None
    for f in (NEAR, FAR):
        R, t, s = foot_frame(f)
        q = lambda x, y, z: t + R @ (np.array([x, y, z]) * s)
        e = tube(p, [q(.06, 0, .12), q(.07, .02, .40), q(.04, .02, .60)], [.17 * s, .165 * s, .15 * s])
        d = e if d is None else smin(d, e, F(.6))
    return d


def legs(p):
    d = insteps(p)
    d = smin(d, tube(p, [(5.0, -2.0, 1.5), (10.0, -2.6, 3.2), (16.3, -1.9, 2.3)], [1.1, 1.45, 2.0]), F(.7))
    d = smin(d, tube(p, [(4.2, 1.8, 1.5), (12.3, 1.5, 5.35), (16.6, 1.5, 2.5)], [1.1, 1.52, 2.0]), F(.7))
    # lap: a soft saddle instead of a ravine between the thighs and the belly
    return smin(d, tube(p, [(12.6, -.4, 3.5), (17.5, -.6, 3.6)], [2.1, 2.6]), F(1.2))


def torso(p):
    d = ellipsoid(p, (19.5, 0, 3.5), (4.4, 4.5, 4.85))
    d = smin(d, ellipsoid(p, (24.6, 0, 2.8), (3.6, 4.0, 3.0)), F(1.3))
    d = smin(d, sphere(p, (26.6, -2.9, 2.2), 1.7), F(1.0))
    return d


def lying(p):
    return smin(legs(p), torso(p), F(1.0))


def under(p):
    """everything the quilt lies on"""
    return smin(lying(p), p[2] - F(.02), F(.7))
