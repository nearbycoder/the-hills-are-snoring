"""The one who lies on its back: head, pillow, quilt and hair, simulated once and kept. Units: 1 = 100 pixels of giant_numb.png.
Used by lying.py and, for two of the far giants, by mountains.py."""
import numpy as np
from . import sdf, geo, cloth, hair, head, body, drape
from .sdf import F, rot
from .env import say, cached

TILT = 12
K = 4.25
HEAD = head.Head(smile=.8, eye=(.60, .01), eye_w=.225, muzzle=.16, cheeks=.2)
HR = rot('y', -TILT) @ np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], float)
HP = sdf.Placed(HEAD.skin, HR, (31.3, 0, 5.35), K)


def neck(p):
    return sdf.roundcone(p, (25.6, 0, 3.0), (29.8, 0, 4.7), 2.1, 2.2)


def head_neck(p):
    return sdf.smin(HP(p), neck(p), F(1.0))


def hem(y):
    return 24.1 + .9 * min(max(-y / 7.5, 0), 1) ** 2


def do_quilt():
    nz = sdf.Noise(21)
    low = lambda x: .36 + .26 * float(nz(x, 0, 0, f=.40)) + .10 * float(nz(x, 3, 0, f=1.3))
    return drape.drape(body.lying, (-1, -12, -4), (29, 9, 10.5), 5.25, hem, 5.0, low, log=say)


def do_pillow():
    S = sdf.Sampled(lambda p: np.minimum(head_neck(p), p[2]), (24, -9, -1), (43, 9, 12), .12)
    return cloth.pillow(12.9, 12.2, at=(33.75, 0, 1.3), res=.30, levels=((300, .10), (220, .07), (80, .05)), plump=3.1, colliders=[S], log=say)


def do_hair(P_PILLOW):
    PF = sdf.MeshField(P_PILLOW.reshape(-1, 3), geo.grid_faces(*P_PILLOW.shape[:2], wrap_v=True), .12)
    rng = np.random.default_rng(5)
    HS = sdf.Sampled(HP, (25, -7, -1), (38, 7, 13), .10)
    X, Ln, r = hair.mop(HEAD, 150, rng, length=(.55, .95), r=(.095, .155), N=14, curl=(60, 125), lift=(20, 55), mess=.45, side=28, flick=(.2, 1.1), tufts=12)
    Y = HP.out(X.reshape(-1, 3)).reshape(X.shape)
    Y = hair.fall(Y, Ln / (X.shape[1] - 1) * K, r * K * .55, [HS, PF], (0, 0, -.4), steps=110, dt=.10, stiff=.3, shape=.35, friction=.3, repel=False)
    ok = ((PF(Y.astype(F))[0] > -.12).mean(1) > .85) & (Y[:, :, 2].min(1) > 1.5)
    say('hair', ok.sum(), 'of', len(ok))
    return Y[ok], (r * K)[ok]


def everything(fresh=False, fresh_hair=False):
    """(quilt points, (length, width)), pillow points, (locks, radii)"""
    q = cached('quilt', do_quilt, fresh)
    p = cached('pillow', do_pillow, fresh)
    return q, p, cached('hair', lambda: do_hair(p), fresh or fresh_hair)
