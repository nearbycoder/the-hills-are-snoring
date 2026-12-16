"""Hand and pyjama sleeve as Blender objects. Sizes in hand units (a hand is 2.1 long) times size."""
import math
import numpy as np
from . import sdf, geo, look, mats, parts, hand
from .sdf import F

PAL = dict(
    skin=dict(skin='#EDB596', blush='#E4746A', lip='#D2645F', deep='#8A4650', freckle='#B9705C', nail='#EBB098'),
    pyj=('#F3E6CE', '#8C9BC6', '#E9A06C'), cuff='#8C9BC6', pipe='#E9A06C', button='#FFF2D8')
LEFT = np.diag([1.0, -1.0, 1.0])                     # M @ LEFT is the left hand


def the_hand(H, M, at, size=1.0, big=True):
    """M: columns = where the hand's axes (fingers, thumb, back) point. Returns the field in the world."""
    hp = sdf.Placed(H.skin, M, at, size)
    V, Q = sdf.polygonize(H.skin, hand.HLO, hand.HHI, .0085 if big else .014)
    C = H.paint(V, {k: look.lin(c) for k, c in PAL['skin'].items()})
    if np.linalg.det(M) < 0:
        Q = Q[:, ::-1]
    P = hp.out(V)
    geo.mesh('hand', P, Q, attrs={'Col': C}, mat=mats.skin('skin', sss=.30, scale=.07 * size, sheen=.25, grain=.12, size=4.3 / size))
    rng = np.random.default_rng(3)
    N = geo.normals(P, Q)
    I, Wt = geo.sample_surface(P, Q, 150000 if big else 60000, rng)
    p, nn, c = geo.take(P, I, Wt), geo.take(N, I, Wt), geo.take(C, I, Wt)
    geo.curves('bloom', geo.fuzz(p, nn, rng, length=.0105 * size, lie=.5, curl=.5), .0005 * size * np.array([1, .9, .7, .3])[None], col=np.clip(c * 1.5 + .03, 0, 1),
               mat=mats.fibre('bloom'))
    return hp


def the_sleeve(arm, cuff_at, d, size=1.0, side=(0, -1, 0), radius=.60, big=True):
    """arm: parts.Arm. cuff_at: centre of the cuff, d: direction of the arm there, towards the hand."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    V, Q = sdf.polygonize(arm, arm.lo, arm.hi, .014 * size if big else .024 * size)
    geo.mesh('sleeve', V, Q, attrs={'Col': arm.colours(V, PAL['pyj'], stripe=.36 * size)}, mat=mats.wool('flannel', None, sheen=.5, strength=.15, grain=120 / size, dirt=.18))
    cm = mats.cotton('cuff', PAL['cuff'], sheen=.5, grain=120 / size)
    r, wd, th = radius * size, .52 * size, .17 * size
    c = np.asarray(cuff_at, float)
    parts.band('cuff', c, d, r, wd, th, cm, seed=2, wobble=.04)
    a = np.array([0, 0, 1.0]) if abs(d[2]) < .8 else np.array([0, 1.0, 0])
    a = a - (a @ d) * d
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    an = np.linspace(0, 2 * math.pi, 160)
    for o in (-.255, .255):
        parts.binding('cuff_pipe', c + d * o * size + (r + .060 * size) * (np.cos(an)[:, None] * a + np.sin(an)[:, None] * b), .036 * size,
                      mats.cotton('pipe', PAL['pipe'], grain=120 / size), flat=1)
    s = np.asarray(side, float)
    s = s - (s @ d) * d
    s /= np.linalg.norm(s)
    parts.button('cuff_button', c + s * (r + .105 * size), s, .155 * size, mats.cotton('button', PAL['button'], rough=.35, sheen=0, nap=0), mats.wool('bt', PAL['pipe'], grain=120 / size))
