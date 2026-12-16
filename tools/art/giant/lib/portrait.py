"""The giant's face and hair as Blender objects, in head units (see head.py). Used for the close-ups and for the standing giant."""
import math
import numpy as np
from . import sdf, geo, look, mats, parts, hair, head
from .sdf import F
from .env import say, cached

PAL = dict(
    skin=dict(skin='#EDB596', blush='#E4746A', lip='#D2645F', deep='#6E2E3C', freckle='#B9705C', nail='#F2CDB8'),
    dark='#3A1E34', hair='#A87292', brow='#7A4C74', pyj=('#F3E6CE', '#8C9BC6', '#E9A06C'), pipe='#E9A06C', button='#FFF2D8')

LOOKS = dict(
    asleep=dict(smile=.45, eyes='closed'),
    smile=dict(smile=1.15, eyes='closed', lift=1.0, fold=.6),
    blank=dict(smile=-.05, eyes='open', up=.34, low=-.56, gape=.35),
    awake=dict(smile=.95, eyes='open', up=.58, low=-.46, lift=.45, fold=.2),
)
BROW = dict(asleep=(.02, -.03), smile=(.06, -.06), blank=(.11, -.02), awake=(.085, -.06))         # lift, tilt
BASE = dict(eye=(.46, .05), eye_w=.225, muzzle=.05, ball=.24, chin=.35)
head.Head.lips = .5


def do_hair():
    """Centre lines of the locks, combed back and left to fall."""
    H = head.Head(smile=.4, **BASE)
    rng = np.random.default_rng(8)
    HS = sdf.Sampled(H.skin, (-1.6, -1.7, -1.4), (1.6, 1.5, 1.6), .03)
    line = ([-.95, -.60, -.2, .25, .9], [.84, .74, .48, .04, -.20])
    X, Ln, r = hair.mop(H, 150, rng, length=(.50, .80), r=(.125, .185), N=16, curl=(95, 175), lift=(8, 40), mess=.50, side=45, flick=(.35, 1.15), tufts=8,
                        crown=(.12, .25, 1.25), hairline=line)
    Y = hair.fall(X, Ln / (X.shape[1] - 1), r * .55, [HS], (0, 0, -.12), steps=90, dt=.10, stiff=.3, shape=.40, friction=.3, repel=False)
    x, y, z = np.moveaxis(Y, -1, 0)
    face = (np.abs(x) < .80) & (y < -.45) & (z < .60)                     # brows and eyes stay free
    ok = ~face.any(1) & (z.max(1) < 1.62)
    say('hair', ok.sum(), 'of', len(ok))
    return Y[ok], r[ok]


def wig(fresh=False):
    return cached('face_hair', do_hair, fresh)


def ring_frame():
    c0 = np.array([0, .10, -1.10])
    ax = np.array([0, -.10, 1.0])
    ax /= np.linalg.norm(ax)
    a = np.array([0, -1.0, 0])
    a -= (a @ ax) * ax
    a /= np.linalg.norm(a)
    return c0, ax, a, np.cross(ax, a)


def collar():
    """A soft pyjama collar finishes the neck."""
    c0, ax, a, b = ring_frame()
    an = np.linspace(0, 2 * math.pi, 361)
    cs = np.linspace(0, 2 * math.pi, 65)
    nz = sdf.Noise(4)
    ring = np.cos(an)[:, None] * a + np.sin(an)[:, None] * b
    R = .66 + .02 * nz(np.cos(an) * 2, np.sin(an) * 2, 0)
    tilt = math.radians(34)
    G = []
    near = (an + math.pi) % (2 * math.pi) - math.pi                        # 0 in front
    for q in cs:
        u, v = .100 * np.sign(np.cos(q)) * abs(np.cos(q)) ** .9, .215 * np.sign(np.sin(q)) * abs(np.sin(q)) ** .85
        r, l = u * math.cos(tilt) - v * math.sin(tilt), u * math.sin(tilt) + v * math.cos(tilt)
        low = max(0, -np.sin(q))
        w = .030 * nz(np.cos(an) * 5, np.sin(an) * 5, 7) * low
        # the two points of the collar in front
        pt = .11 * np.exp(-((np.abs(near) - .26) / .17) ** 2) * low
        gap = -.17 * np.exp(-(near / .10) ** 2) * low
        G.append(c0 + (R + r + w + pt * .5)[:, None] * ring + (l - pt - gap)[:, None] * ax)
    G = np.array(G).transpose(1, 0, 2)
    uu, vv = np.meshgrid(np.linspace(0, 1, 361), np.linspace(0, 1, 65), indexing='ij')
    fl = mats.image('collar', parts.flannel('c', 1.2, 4.2, PAL['pyj'], ppu=300, seed=9, stripe=.20))
    geo.mesh('collar', G.reshape(-1, 3), geo.grid_faces(361, 65), uv=np.stack([vv, uu], -1).reshape(-1, 2), mat=mats.cotton('collar', fl, sheen=.5, grain=120))
    k = int(round(64 * .75))
    parts.binding('collar_pipe', G[:, k] + ring * .004, .024, mats.cotton('pipe', PAL['pipe'], grain=120), flat=1)


def eyes(H, kind, dark, cam):
    """cam: the place of the camera in head space; the awake giant looks into it, the blank one through it"""
    E = H.lidded
    n1 = sdf.Noise(3)
    for side in (-1, 1):
        c = E.c * np.array([side, 1, 1])
        if kind == 'awake':
            gaze = (cam - c) / np.linalg.norm(cam - c)
            gaze = gaze * .85 + np.array([0, -.15, 0])
            V, Q, m = E.ball(side, gaze, iris=.64, pupil=.32)
        else:
            gaze = (cam - c) / np.linalg.norm(cam - c) * .6 + np.array([side * .10 + .02, -.4, .05])        # through you, not at you
            V, Q, m = E.ball(side, gaze, iris=.56, pupil=.20)
        white = look.lin('#F7EAD6') if kind == 'awake' else look.lin('#E9E0DA')
        C = np.tile(white, (len(V), 1)) * (1 + .05 * n1(V[:, 0], V[:, 1], V[:, 2], f=9))[:, None]
        streak = n1(np.cos(m['ang']) * 4, np.sin(m['ang']) * 4, m['r'] * 1.5, f=2.0)
        if kind == 'awake':
            a, b = look.lin('#9A5B2E'), look.lin('#5A2E1E')
            k = np.clip(.45 + .8 * streak + 1.6 * np.clip(m['r'] - .48, 0, 1) * 4, 0, 1)[:, None]
            ic = a + (b - a) * k
            C += (ic - C) * m['iris'][:, None]
            C += (look.lin('#23121F') - C) * m['pupil'][:, None]
        else:
            a, b = look.lin('#A9B4DA'), look.lin('#7F8CBE')
            k = np.clip(.15 + .5 * streak + 5 * np.clip(m['r'] - .40, 0, 1), 0, 1)[:, None]
            C += (a + (b - a) * k - C) * m['iris'][:, None]
            C += (look.lin('#8A93BE') - C) * (m['pupil'] * .75)[:, None]
        # shade under the upper lid
        l = ((V - c) * np.array([side, 1, 1])) @ E.M / E.r
        e = E.up * np.clip(1 - l[:, 0] ** 2, 0, None) ** .62 - .10 * l[:, 0] - l[:, 2]
        C *= (.62 + .38 * sdf.smoothstep(.02, .42, e))[:, None]
        geo.mesh('eye', V, Q, attrs={'Col': np.clip(C, 0, 1)}, mat=mats.wool('felt_eye', None, grain=140, strength=.10, sheen=.15))
        if kind == 'awake':
            g = gaze / np.linalg.norm(gaze)
            s = np.cross(g, [0, 0, 1.0])
            s /= np.linalg.norm(s)
            u = np.cross(s, g)
            for (dx, dz, r) in ((.24, .24, .105), (-.16, -.20, .045)):
                q = g * math.sqrt(1 - dx * dx - dz * dz) + s * dx + u * dz
                p = c + q * E.r * 1.085
                t = np.linspace(0, 2 * math.pi, 48, endpoint=False)
                aa = np.cross(q, [0, 0, 1.0])
                aa /= np.linalg.norm(aa)
                bb = np.cross(aa, q)
                rings = [(r * k * E.r, h * E.r) for k, h in ((1.0, -.03), (1.0, .015), (.85, .035), (.5, .045), (.001, .048))]
                P = np.array([p + q * h + rr * (np.cos(t)[:, None] * aa + np.sin(t)[:, None] * bb) for rr, h in rings])
                geo.mesh('glint', P.reshape(-1, 3), geo.grid_faces(len(rings), 48, wrap_v=True), mat=mats.wool('glint', '#FFF6E4', grain=140, strength=.1))
        P, N = E.rim(60, True, out=1.01)
        r = .017 * np.sqrt(np.clip(1 - np.linspace(-.97, .97, 60) ** 4, .08, 1))
        v, q, _, _ = geo.tubes(P[None] * np.array([side, 1, 1.0]), r[None], 12)
        geo.mesh('lid_line', v, q, mat=dark)
        P, R = E.lashes(side)
        v, q, _, _ = geo.tubes(P, R * .0185, 12)
        geo.mesh('lashes', v, q, mat=dark)


def face(kind, cam, big, locks, neck=True):
    """Skin, eyes, brows, bloom and hair. big: full detail."""
    H = head.Head(**LOOKS[kind], **BASE)
    nk = lambda p: F(9) if not neck else sdf.roundcone(p, (0, .10, -.75), (0, .12, -1.22), .56, .50)
    V, Q = sdf.polygonize(lambda p: sdf.smin(H.skin(p), nk(p), F(.16)), (-1.55, -1.75, -1.42), head.HI, .0075 if big else .011)
    C = H.paint(V, {k: look.lin(c) for k, c in PAL['skin'].items()}, freckles=44)
    geo.mesh('head', V, Q, attrs={'Col': C}, mat=mats.skin('skin', sss=.30, scale=.07, sheen=.25, grain=.12, size=4.3))
    say(kind, 'head', len(V))
    dark = mats.wool('dark', PAL['dark'], sheen=.4, grain=120)
    rng = np.random.default_rng(3)
    if H.lidded:
        eyes(H, kind, dark, np.asarray(cam, float))
    else:
        for s in (-1, 1):
            P, N = H.lash_line(s)
            r = .0195 * np.sqrt(np.clip(1 - np.linspace(-.97, .97, len(P)) ** 4, .06, 1))
            v, q, _, _ = geo.tubes((P + N * .004)[None], r[None], 12)
            geo.mesh('lash_line', v, q, mat=dark)
            P, R = H.lashes(s, count=5, length=.125, out=.55)
            v, q, _, _ = geo.tubes(P, R * .0200, 12)
            geo.mesh('lashes', v, q, mat=dark)
    lift, tilt = BROW[kind]
    for s in (-1, 1):
        P, N = H.brow_path(s, 14, w=.205, z0=.34, lift=lift, tilt=tilt)
        hair.locks('brow', (P + N * .03)[None], [.046], [look.lin(PAL['brow'])], mats.wool('brow_core', grain=120), mats.fibre('brow_f'), np.random.default_rng(20 + s),
                   per=1400 if big else 700, thick=.0020, flat=.8, stray=.18, wave=.2, strand_turns=0,
                   profile=lambda q: np.sqrt(np.clip(1 - (2 * np.clip(q, 0, 1) - 1) ** 2, .03, 1)) * .95)
    N = geo.normals(V, Q)
    I, Wt = geo.sample_surface(V, Q, 160000 if big else 70000, rng)
    p, nn, c = geo.take(V, I, Wt), geo.take(N, I, Wt), geo.take(C, I, Wt)
    geo.curves('bloom', geo.fuzz(p, nn, rng, length=.011, lie=.5, curl=.5), .0005 * np.array([1, .9, .7, .3])[None], col=np.clip(c * 1.5 + .03, 0, 1), mat=mats.fibre('bloom'))
    X, r = locks
    cols = look.lin(PAL['hair']) * rng.uniform(.75, 1.25, (len(X), 1)) * rng.uniform(.94, 1.06, (len(X), 3))
    hair.locks('hair', X, r, cols, mats.wool('hair_core', grain=120), mats.fibre('hair_f'), np.random.default_rng(9), per=760 if big else 380, thick=.0019 if big else .0026)
