"""Haberdashery that stands around in the landscape. Dusty colours, so that it stays behind the things that matter."""
import math

import bpy
import numpy as np

from mats import *
from play import ring_path, safety_pin
from registry import prop
from shapes import *

S = "sew"
DUST = 0.35
WALNUT, BEECH = "#A9713F", "#D7A870"


# ------------------------------------------------------------------------------------------------ spools

def flange(R, h, z, mat, r=0.05, hole=0.17, up=True):
    """Turned wooden disc with rounded edge, a groove and the hole in the middle."""
    p = [(hole, 0.0), (R - r, 0.0)] + arc(R - r, r, r, -80, 0, 6) + arc(R - r, h - r, r, 0, 80, 6) + \
        [(R * 0.80, h), (R * 0.775, h - 0.016), (R * 0.75, h), (R * 0.42, h + 0.012), (hole + 0.02, h + 0.008), (hole, h - 0.015), (hole, 0.0)]
    if not up:
        p = [(a, h - b) for a, b in p[::-1]]
    return place(lathe("flange", p, mat, seg=160), (0, 0, z))


def loose_end(points, r, mat, n=260):
    return yarn("tail", smooth_path(np.array(points, float), n), r, mat, plies=2, pitch=r * 7, seg=8)


@prop("spool_a", 1.6, 2.0, group=S, pitch=14, dust=DUST)
def spool_a():
    w = wood("beech", lin(BEECH), scale=1.0, ring=7)
    th = wool("thread", lin("#B4533C"), var=0.10, sheen=0.35)
    R, H = 0.74, 1.72
    flange(R, 0.26, 0, w, up=False)
    flange(R, 0.26, H - 0.26, w)
    lathe("core", [(0.168, 0.1), (0.168, H - 0.05)], soft("dark", (0.05, 0.03, 0.03)), seg=48)
    lathe("inner", [(0.40, 0.2), (0.40, H - 0.2)], th, seg=64)
    wound(0.55, 0.26, H - 0.26, 0.030, "thread", th, bulge=0.045, seed=2)
    loose_end([(0.42, -0.42, 1.30), (0.55, -0.36, 1.46), (0.66, -0.30, 1.60), (0.74, -0.24, 1.74), (0.80, -0.22, 1.55), (0.83, -0.24, 1.10), (0.80, -0.30, 0.62),
               (0.83, -0.38, 0.25), (0.80, -0.52, 0.04), (0.62, -0.72, 0.03), (0.40, -0.78, 0.03)], 0.026, th)
    return {"foot": -R * math.sin(math.radians(14)) * 0.6}


@prop("spool_b", 1.6, 2.0, group=S, pitch=14, dust=DUST)
def spool_b():
    w = wood("walnut", lin("#9A6238"), scale=1.0, ring=8)
    th = wool("thread", lin("#3F5F8C"), var=0.10, sheen=0.35)
    R, H = 0.74, 1.72
    # an old turned reel with sloping cheeks, half used up
    cheek = [(0.17, 0.0), (R - 0.05, 0.0)] + arc(R - 0.05, 0.05, 0.05, -80, 0, 6) + [(R, 0.12)] + arc(R - 0.04, 0.13, 0.04, 0, 75, 6) + \
            [(0.52, 0.30), (0.33, 0.44), (0.26, 0.60), (0.17, 0.60), (0.17, 0.0)]
    lathe("lower", cheek, w, seg=160)
    lathe("upper", [(a, H - b) for a, b in cheek[::-1]], w, seg=160)
    lathe("core", [(0.168, 0.1), (0.168, H - 0.05)], soft("dark", (0.05, 0.03, 0.03)), seg=48)
    f = lambda t: 0.40 + 0.06 * np.sin(np.pi * t) + 0.10 * np.abs(2 * t - 1) ** 3
    wound(f, 0.28, H - 0.28, 0.030, "thread", th, seed=5, slope=0.02)
    # a few careless turns across
    for a, b, ph in ((0.45, 1.20, 0.3), (1.28, 0.62, 2.1), (0.62, 1.05, 4.0)):
        tt = np.linspace(0, 1, 120)
        an = ph + tt * 2 * math.pi * 0.95
        z = a + (b - a) * tt
        rr = f((z - 0.28) / (H - 0.56)) + 0.052
        yarn("cross", np.stack([rr * np.cos(an), rr * np.sin(an), z], -1), 0.028, th, plies=2, pitch=0.2, seg=8)
    loose_end([(-0.38, -0.30, 0.78), (-0.50, -0.34, 0.60), (-0.64, -0.36, 0.42), (-0.78, -0.36, 0.22), (-0.78, -0.46, 0.04), (-0.60, -0.62, 0.03), (-0.34, -0.70, 0.03),
               (-0.10, -0.80, 0.03)], 0.026, th)
    return {"foot": -R * math.sin(math.radians(14)) * 0.6}


@prop("spool_c", 1.6, 2.0, group=S, pitch=14, dust=DUST)
def spool_c():
    w = enamel("painted", lin("#E9DDC6"), rough=0.35, wobble=0.10, coat=0.5, edge=0.5, edge_col=lin(BEECH))
    th = wool("thread", lin("#7F6AA8"), var=0.10, sheen=0.35)
    H = 1.72
    flange(0.74, 0.20, 0, w, up=False, r=0.07)
    flange(0.60, 0.20, H - 0.20, w, r=0.07)
    lathe("core", [(0.168, 0.1), (0.168, H - 0.05)], soft("dark", (0.05, 0.03, 0.03)), seg=48)
    f = lambda t: 0.64 - 0.14 * t + 0.07 * np.sin(np.pi * t) ** 0.7
    lathe("inner", [(0.45, 0.15), (0.40, H - 0.15)], th, seg=64)
    wound(f, 0.20, H - 0.20, 0.036, "thread", th, seed=8, jitter=0.22)
    # a needle parked in the thread
    st = steel("needle", (0.75, 0.77, 0.83), rough=0.15)
    a, b = np.array([-0.60, -0.62, 1.60]), np.array([0.46, -0.66, 0.42])
    t = np.linspace(0, 1, 60)
    tube("needle", a + (b - a) * t[:, None], 0.030 * (1 - t ** 5) + 0.002, st, seg=16)
    loose_end([(-0.55, -0.60, 1.54), (-0.66, -0.62, 1.40), (-0.74, -0.62, 1.10), (-0.70, -0.62, 0.80), (-0.76, -0.64, 0.45), (-0.74, -0.64, 0.20), (-0.60, -0.74, 0.03),
               (-0.36, -0.80, 0.03)], 0.024, th)
    return {"foot": -0.74 * math.sin(math.radians(14)) * 0.6}


# ------------------------------------------------------------------------------------------------ metal things

@prop("thimble", 1.2, 1.4, group=S, pitch=11, dust=0.2)
def thimble():
    st = steel("thimble", (0.70, 0.71, 0.76), rough=0.20, wobble=0.03, dirt=0.75, dirt_col=(0.10, 0.08, 0.14))
    nz, nt = 520, 900
    prof = smooth_path(np.array([(0.555, 0.02, 0), (0.535, 0.14, 0), (0.505, 0.40, 0), (0.465, 0.75, 0), (0.435, 1.00, 0), (0.395, 1.14, 0), (0.30, 1.24, 0),
                                 (0.15, 1.285, 0), (0.002, 1.295, 0)]), nz)[:, :2]
    th = np.linspace(0, 2 * math.pi, nt + 1)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    S_, T = np.meshgrid(s, th, indexing="ij")
    Rr = np.interp(S_, s, prof[:, 0])
    Zz = np.interp(S_, s, prof[:, 1])
    nr = np.gradient(prof, axis=0)
    nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    Nr, Nz = np.repeat(nr[:, 1:2], nt + 1, 1), np.repeat(-nr[:, 0:1], nt + 1, 1)
    d = np.zeros_like(Rr)
    # rows of dimples, fewer towards the top so that they stay round
    pit = 0.098
    row = 0
    z = 0.42
    while z < s[-1] - 0.02:
        rr = np.interp(z, s, prof[:, 0])
        n = max(1, int(round(2 * math.pi * rr / pit)))
        a = (T * n / (2 * math.pi) + 0.5 * (row % 2)) % 1.0 - 0.5
        dx = a * 2 * math.pi * np.maximum(Rr, 0.01) / n
        q = np.hypot(dx, S_ - z) / (pit * 0.42)
        d -= 0.026 * np.clip(1 - q ** 2, 0, 1) ** 0.8
        z += pit * 0.87
        row += 1
    # smooth band with two beads above the rim
    for zz, w, h in ((0.12, 0.030, 0.022), (0.345, 0.024, 0.016)):
        d += h * np.exp(-((S_ - zz) / w) ** 2)
    P = np.stack([(Rr + d * Nr) * np.cos(T), (Rr + d * Nr) * np.sin(T), Zz + d * Nz], -1)
    mesh("thimble", P.reshape(-1, 3), grid_quads(nz, nt + 1)[:, ::-1], mat=st)
    tube("rim", ring_path(0.545, 0.045, 200), 0.046, st, seg=24, closed=True)
    return {"foot": -0.58 * math.sin(math.radians(11)) * 0.6}


@prop("bobbin", 1.0, 1.0, group=S, pitch=8, dust=0.2)
def bobbin():
    st = steel("bobbin", (0.74, 0.76, 0.82), rough=0.16, wobble=0.02)
    th = wool("thread", lin("#C9714A"), var=0.10, sheen=0.35)
    R, W = 0.47, 0.42

    def disc(P):
        r = np.hypot(P[:, 0], P[:, 1])
        d = sd_cyl(P, (0, 0, 0), R, 0.026, 0.022)
        d = smin(d, sd_torus(P, (0, 0, 0), R - 0.028, 0.034), 0.015)
        a = np.arctan2(P[:, 1], P[:, 0])
        n = 6
        a = (a + math.pi / n) % (2 * math.pi / n) - math.pi / n
        h = np.hypot(r * np.cos(a) - 0.29, r * np.sin(a)) - 0.066
        d = smax(d, -h, 0.02)
        return smax(d, -(r - 0.085), 0.02)
    e = R + 0.05
    d1 = sdf("disc", disc, (-e, -e, -0.08), (e, e, 0.08), 0.007, st)
    ds = copies(d1, [(0, 0, -W / 2), (0, 0, W / 2)])
    hub = lathe("hub", [(0.085, -W / 2), (0.115, -W / 2), (0.115, W / 2), (0.085, W / 2)], st, seg=64)
    fill = lathe("fill", [(0.30, -W / 2 + 0.02), (0.30, W / 2 - 0.02)], th, seg=64)
    t = wound(0.365, -W / 2 + 0.02, W / 2 - 0.02, 0.026, "thread", th, seed=3, bulge=0.01)
    group(ds + [hub, fill, t], loc=(-0.02, 0, R), rot=(90, 0, 36))
    loose_end([(0.28, -0.25, 0.88), (0.46, -0.30, 0.70), (0.50, -0.34, 0.40), (0.47, -0.38, 0.12), (0.36, -0.46, 0.03), (0.15, -0.52, 0.03), (0.02, -0.46, 0.03)], 0.020, th)
    return {"foot": -0.02}


@prop("safetypin", 2.0, 0.8, group=S, pitch=10, dust=0.15)
def safetypin():
    st = steel("wire", (0.74, 0.76, 0.82), rough=0.14, wobble=0.01)
    group(safety_pin(1.84, st, st, r=0.064), loc=(0, 0, 0.36), rot=(-14, 4, 0))
    return {"foot": -0.02}


@prop("hook", 0.6, 4.0, group=S, pitch=4, dust=0.2)
def hook():
    """A crochet hook, stuck in the ground by its handle."""
    al = steel("alu", (0.50, 0.57, 0.80), rough=0.22, wobble=0.01)
    w = wood("grip", lin("#B9824E"), scale=1.0, ring=6)
    g = [(0.001, -0.05), (0.13, -0.05), (0.145, 0.10), (0.175, 0.45), (0.180, 0.75), (0.160, 1.05), (0.140, 1.22), (0.165, 1.27), (0.165, 1.34), (0.13, 1.40), (0.10, 1.42)]
    lathe("grip", g, w, seg=96, smooth_n=120)
    # outline of the head in the picture plane: round nose, deep throat, barb on the right
    o = np.array([(-0.100, 1.3), (-0.100, 3.0), (-0.105, 3.30), (-0.155, 3.52), (-0.165, 3.72), (-0.115, 3.88), (0.0, 3.95), (0.125, 3.88), (0.205, 3.70), (0.235, 3.50),
                  (0.215, 3.43), (0.165, 3.46), (0.085, 3.555), (0.015, 3.54), (-0.005, 3.44), (0.045, 3.30), (0.095, 3.15), (0.100, 2.9), (0.100, 1.3)])
    F = Field2(smooth_path(np.c_[o, o[:, 0] * 0], 400, True)[:, :2], step=0.005)

    def f(P):
        d = extrude(F(P[:, 0], P[:, 2]), P[:, 1], 0.115, 0.085)
        flat = sd_box(P, (0, -0.185, 2.25), (0.3, 0.11, 0.30), 0.09)
        return smax(d, -flat, 0.03)
    sdf("hook", f, (-0.3, -0.2, 1.32), (0.32, 0.2, 4.05), 0.007, al)
    group(everything(), rot=(0, 2.0, 0))
    return {"foot": 0.0}


@prop("peg", 0.5, 1.1, group=S, pitch=3, dust=0.1, anchor="center", light={"ground": False, "front": 0.5})
def peg():
    """Spring clothes peg, seen from its side, jaws down on the line."""
    peg_model()
    return {"foot": -0.50}


def peg_model(scale=1.0, loc=(0, 0, 0)):
    w = wood("peg", lin("#E0B983"), scale=2.2, ring=5, var=0.8)
    st = steel("wire", (0.72, 0.74, 0.80), rough=0.16)
    obs = []
    for s in (-1, 1):
        out = np.array([(0.012, -0.52), (0.110, -0.50), (0.150, -0.30), (0.155, 0.05), (0.185, 0.30), (0.235, 0.53), (0.155, 0.545), (0.095, 0.35), (0.034, 0.14),
                        (0.012, 0.02), (0.012, -0.16), (0.055, -0.22), (0.055, -0.31), (0.012, -0.37)])
        F = Field2(smooth_path(np.c_[out, np.zeros(len(out))], 160, True)[:, :2], step=0.003)

        def f(P):
            return extrude(F(P[:, 0] * s, P[:, 2]), P[:, 1], 0.115, 0.018)
        obs.append(sdf("leg", f, (-0.29, -0.16, -0.58), (0.29, 0.16, 0.60), 0.005, w))
    for y in (-0.085, 0.085):
        th = np.linspace(0, 2 * math.pi * 1.0, 60, endpoint=False)
        obs.append(tube("coil", np.stack([0.075 * np.cos(th), np.full(60, y * 1.45), 0.02 + 0.075 * np.sin(th)], -1), 0.023, st, seg=12, closed=True))
    for s in (-1, 1):
        obs.append(tube("arm", smooth_path(np.array([(s * 0.068, -0.135, 0.04), (s * 0.125, -0.142, 0.02), (s * 0.168, -0.10, -0.02), (s * 0.172, 0, -0.03)]), 24), 0.021, st, seg=12))
    g = group(obs, loc=loc, scale=scale)
    return g


# ------------------------------------------------------------------------------------------------ measuring tape

DIGITS = {
    "0": [[(.2, .8), (.5, 1), (.8, .8), (.8, .2), (.5, 0), (.2, .2), (.2, .8)]], "1": [[(.3, .8), (.55, 1), (.55, 0)]],
    "2": [[(.2, .75), (.35, 1), (.7, 1), (.8, .7), (.2, 0), (.82, 0)]], "3": [[(.2, .9), (.5, 1), (.8, .8), (.5, .54), (.82, .28), (.5, 0), (.18, .1)]],
    "4": [[(.65, 0), (.65, 1), (.15, .3), (.88, .3)]], "5": [[(.78, 1), (.28, 1), (.22, .58), (.6, .62), (.82, .32), (.55, 0), (.18, .08)]],
    "6": [[(.72, .98), (.3, .6), (.2, .25), (.5, 0), (.8, .25), (.5, .52), (.25, .35)]], "7": [[(.18, 1), (.82, 1), (.4, 0)]],
    "8": [[(.5, .54), (.22, .76), (.5, 1), (.78, .76), (.5, .54), (.18, .26), (.5, 0), (.82, .26), (.5, .54)]],
    "9": [[(.76, .68), (.5, .46), (.22, .72), (.5, 1), (.78, .74), (.68, .3), (.35, 0)]],
}


def draw_strokes(img, strokes, x, y, w, h, t, col, res):
    """Paints thick rounded strokes into a picture; x, y, w, h, t in tiles; first row of img is the top."""
    H, W = img.shape[:2]
    X, Y = np.meshgrid((np.arange(W) + 0.5) / res, (H - np.arange(H) - 0.5) / res)
    d = np.full((H, W), 1e9)
    for s in strokes:
        p = np.array([(x + a * w, y + b * h) for a, b in s])
        p = smooth_path(np.c_[p, np.zeros(len(p))], 40)[:, :2] if len(p) > 3 else p
        for a, b in zip(p[:-1], p[1:]):
            ba = b - a
            k = np.clip(((X - a[0]) * ba[0] + (Y - a[1]) * ba[1]) / (ba @ ba + 1e-12), 0, 1)
            d = np.minimum(d, np.hypot(X - a[0] - k * ba[0], Y - a[1] - k * ba[1]))
    c = np.clip((t / 2 - d) * res + 0.5, 0, 1)[..., None]
    img[:] = img * (1 - c) + np.array(lin(col)) * c


def tape_print(L, W, res=180, unit=0.36):
    """Picture of a tailor's tape, L x W tiles."""
    img = np.ones((int(W * res), int(L * res), 3)) * np.array(lin("#F2E4BF"))
    X = (np.arange(img.shape[1]) + 0.5) / res
    Y = (img.shape[0] - np.arange(img.shape[0]) - 0.5) / res
    n = 0
    k = 0
    while k * unit / 4 < L:
        x = k * unit / 4
        h = W * (0.46 if k % 4 == 0 else 0.30 if k % 2 == 0 else 0.20)
        w = 0.030 if k % 4 == 0 else 0.020
        c = np.clip((w / 2 - np.abs(X - x)) * res + 0.5, 0, 1)[None] * np.clip((h - Y) * res + 0.5, 0, 1)[:, None]
        img = img * (1 - c[..., None]) + np.array(lin("#3A3358")) * c[..., None]
        if k % 4 == 0 and k:
            n += 1
            st = [[(1 - a, 1 - b) for a, b in q] for q in DIGITS[str(n % 10)]]
            draw_strokes(img, st, x + 0.035, W * 0.52, 0.18, W * 0.38, 0.036, "#A23B30" if n % 5 == 0 else "#3A3358", res)
        k += 1
    return img


@prop("tape", 2.4, 1.6, group=S, pitch=16, dust=0.15)
def tape():
    W = 0.58
    r0, dr, turns = 0.16, 0.062, 8.2
    # spiral from the middle outwards, then the tongue
    th = np.linspace(0, 2 * math.pi * turns, 900)
    r = r0 + dr * th / (2 * math.pi)
    R = r[-1]
    # it ends at the bottom, running to the right
    a = th - th[-1] - math.pi / 2
    sp = np.stack([r * np.cos(a), r * np.sin(a)], -1)
    tongue = smooth_path(np.array([(sp[-1, 0], sp[-1, 1], 0), (0.35, -R - 0.004, 0), (0.72, -R + 0.015, 0), (1.02, -R + 0.10, 0), (1.22, -R + 0.22, 0), (1.42, -R + 0.22, 0),
                                   (1.60, -R + 0.11, 0)]), 260)[:, :2]
    p = np.concatenate([sp, tongue[1:]])
    L = length(np.c_[p, p[:, :1] * 0])
    n = 1500
    p = resample(p, n)
    s = np.linspace(0, L, n)
    v = np.linspace(-0.5, 0.5, 9)
    P = np.stack([np.repeat(p[:, :1], 9, 1), np.repeat(v[None] * W, n, 0), np.repeat(p[:, 1:2], 9, 1)], -1)
    vis = 4.6
    img = tape_print(vis, W)
    m = paper("tape", None, img=img[:, ::-1], img_period=(vis, W), rough=0.45, bump=0.1)
    uv = np.stack([np.repeat((L - s)[:, None], 9, 1), np.repeat((v[None] + 0.5) * W, n, 0)], -1)
    uv[..., 0] = vis - uv[..., 0]
    o = mesh("tape", P.reshape(-1, 3), grid_quads(n, 9), mat=m, uv=uv.reshape(-1, 2))
    o.data.materials.append(paper("edge", lin("#D9C79D"), var=0.12))
    mod(o, "SOLIDIFY", thickness=0.030, offset=0, material_offset_rim=1)
    # metal end
    st = steel("end", (0.74, 0.76, 0.82), rough=0.18)
    e, d = p[-1], p[-1] - p[-6]
    an = math.degrees(math.atan2(d[1], d[0]))
    c = sdf("clip", lambda Q: sd_box(Q, (0, 0, 0), (0.060, W / 2 + 0.022, 0.034), 0.025), (-0.12, -0.45, -0.1), (0.12, 0.45, 0.1), 0.008, st)
    place(c, (e[0] - 0.02, 0, e[1]), (0, -an, 0))
    group([o, c], loc=(-0.48, 0, R + 0.015), rot=(0, 0, -33))
    return {"foot": -0.08, "foot_x": 0.0}


# ------------------------------------------------------------------------------------------------ tall things

@prop("scissors", 2.0, 4.0, group=S, pitch=4, dust=0.08, light={"front": 0.2})
def scissors():
    """Tailor's shears, point down in the ground, slightly open."""
    st = steel("blade", (0.84, 0.86, 0.91), rough=0.19, brush=0.18, brush_scale=(40, 2, 2), wobble=0.03)
    en = enamel("handle", lin("#B24A38"), rough=0.14, wobble=0.08, edge=0.35, edge_col=(0.45, 0.45, 0.50))
    zp = 1.72
    for s, y, big in ((1, -0.055, True), (-1, 0.055, False)):
        # blade: straight cutting edge, curved back; it runs on below the ground
        o = np.array([(-0.16, 0.30), (-0.185, -0.10), (-0.17, -0.70), (-0.12, -1.40), (-0.03, -2.2), (0.02, -2.2), (0.10, -1.2), (0.135, -0.5), (0.15, 0.0), (0.13, 0.35), (0.0, 0.48)])
        B = Field2(smooth_path(np.c_[o, o[:, 0] * 0], 300, True)[:, :2], step=0.006)

        def blade(P):
            # hollow-ground: the faces are a little round, so that light runs along them
            lens = 1 - 0.55 * np.clip(((P[:, 0] * s + 0.02) / 0.20) ** 2, 0, 1)
            d = extrude(B(P[:, 0] * s, P[:, 2]), P[:, 1] / lens, 0.058, 0.018) * 0.8
            # ground bevel along the cutting edge
            bev = (P[:, 0] * s - 0.015) * 0.35 + (-P[:, 1] * 1.0 - 0.045)
            return smax(d, np.where(P[:, 2] < -0.12, bev, -1), 0.012)
        b = sdf("blade", blade, (-0.3, -0.1, -2.3), (0.3, 0.1, 0.6), 0.009, st)

        # handle: shank and bow
        c = np.array([0.40, 1.70]) if big else np.array([0.40, 1.63])
        seg = (0.20 if big else 0.10)
        rad = 0.315 if big else 0.300
        an = math.radians(-9 if big else -4)
        ax = np.array([math.sin(-an), math.cos(an)])
        pa, pb = c - ax * seg, c + ax * seg

        def handle(P):
            q = np.stack([P[:, 0] * s, P[:, 1], P[:, 2]], -1)
            e = pb - pa
            x, z = q[:, 0] - pa[0], q[:, 2] - pa[1]
            t = np.clip((x * e[0] + z * e[1]) / (e @ e), 0, 1)
            d2 = np.abs(np.hypot(x - t * e[0], z - t * e[1]) - rad)
            d = np.hypot(d2, q[:, 1] * 0.92) - 0.112
            sh = sd_capsule(q, (0.0, 0, 0.20), (0.22, 0, 0.90), 0.135, 0.10)
            sh = smin(sh, sd_capsule(q, (0.22, 0, 0.90), (0.34, 0, 1.24), 0.10, 0.10), 0.08)
            d = smin(d, sh, 0.12)
            return d
        h = sdf("handle", handle, (-0.95, -0.17, 0.0), (0.95, 0.17, 2.4), 0.012, en)
        group([b, h], loc=(0, y, zp), rot=(0, 6.0 * s, 0))
    scr = lathe("screw", [(0.001, 0)] + [(0.105, 0.0), (0.105, 0.035)] + arc(0.085, 0.040, 0.02, 0, 80, 6) + [(0.03, 0.066), (0.001, 0.068)], steel("screw", (0.80, 0.80, 0.84), rough=0.16), seg=64)
    place(scr, (0, -0.10, zp), (90, 0, 0))
    slot = mesh("slot", [(-0.08, 0, -0.011), (0.08, 0, -0.011), (0.08, 0, 0.011), (-0.08, 0, 0.011)], quads=[(0, 1, 2, 3)], mat=soft("dark", (0.04, 0.035, 0.05)))
    place(slot, (0, -0.1705, zp), (0, 35, 0))
    cut_below(0.0)
    return {"foot": 0.0}


def cut_below(z0):
    """Everything under the ground is gone (things that are stuck into it)."""
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH" or "no_fit" in o:
            continue
        P, _ = coords(o)
        if not len(P) or P[:, 2].min() >= z0:
            continue
        me = o.data
        if len(P) != len(me.vertices):
            continue
        import bmesh
        from mathutils import Vector
        inv = o.matrix_world.inverted()
        bm = bmesh.new()
        bm.from_mesh(me)
        n = (o.matrix_world.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=inv @ Vector((0, 0, z0)), plane_no=n, clear_inner=True)
        bm.to_mesh(me)
        bm.free()


@prop("needle", 1.0, 5.0, group=S, pitch=3, dust=0.0)
def needle():
    st = steel("needle", (0.76, 0.78, 0.84), rough=0.15, wobble=0.01)
    zt = 4.86

    def f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        t = np.clip(z / zt, 0, 1)
        r = 0.088 * np.clip(0.30 + 0.70 * np.sin(np.clip(t * 1.9, 0, 1) * math.pi / 2), 0, 1)
        head = np.exp(-((z - 4.42) / 0.33) ** 4)
        ax, ay = r * (1 + 0.62 * head), r * (1 - 0.10 * head)
        d = (np.hypot(x / ax, y / ay) - 1) * np.minimum(ax, ay)
        d = smax(d, z - zt + 0.5 * (x / 0.10) ** 2 * 0.08, 0.05)
        d = smax(d, -z, 0.0005)
        eye = np.hypot(x, np.maximum(np.abs(z - 4.40) - 0.235, 0)) - 0.056
        return smax(d, -eye, 0.025)
    sdf("needle", f, (-0.2, -0.16, 0.0), (0.2, 0.16, zt + 0.06), 0.008, st)
    th = wool("thread", lin("#8C9CDB"), var=0.08, sheen=0.4)
    p = [(0.10, 0.26, 3.55), (0.06, 0.22, 3.95), (0.02, 0.10, 4.24), (0.0, -0.02, 4.33), (-0.04, -0.14, 4.22), (-0.15, -0.20, 3.85), (-0.27, -0.18, 3.30), (-0.26, -0.16, 2.70),
         (-0.06, -0.20, 2.25), (0.22, -0.20, 1.85), (0.33, -0.18, 1.35), (0.20, -0.20, 0.85), (-0.08, -0.24, 0.50), (-0.30, -0.24, 0.22), (-0.28, -0.26, 0.05), (-0.10, -0.40, 0.045),
         (0.18, -0.42, 0.045), (0.36, -0.36, 0.045)]
    t = yarn("thread", smooth_path(np.array(p), 700), 0.042, th, plies=2, pitch=0.24, seg=10)
    q = [(0.10, 0.26, 3.55), (0.17, 0.26, 3.20), (0.20, 0.22, 2.95), (0.14, 0.20, 2.72)]
    t2 = yarn("thread2", smooth_path(np.array(q), 160), 0.042, th, plies=2, pitch=0.24, seg=10)
    for o in (t, t2):
        fuzz(o, fibre("f", lin("#A9B6EA")), per_tile2=380, length=0.035, r=0.0016, lay=0.7)
    group(everything(), rot=(0, 2.2, 0))
    return {"foot": 0.0}


@prop("signpost", 2.0, 3.0, group=S, pitch=3, dust=0.08, light={"front": 0.5})
def signpost():
    w = wood("needle", lin("#C99A63"), scale=1.0, ring=6)
    tube("needle", np.stack([np.zeros(40), np.zeros(40), np.linspace(-0.05, 2.80, 40)], -1), 0.062, w, seg=32)
    k = enamel("knob", lin("#5B6299"), rough=0.12)
    kb = lathe("knob", [(0.001, -0.16)] + arc(0.0, 0.0, 0.155, -75, 89, 24), k, seg=64)
    place(kb, (0, 0, 2.78))
    fz = [fibre("f1", lin("#F4E8D2")), fibre("f2", lin("#C5CBE8"))]
    cols = ["#FBEFD8", "#B4BCE4"]
    yarns = ["#5B6299", "#FFF4E0"]
    for i, (zc, s, rot) in enumerate(((2.12, 1, -3), (1.28, -1, 4))):
        o = np.array([(-0.78, -0.27), (-0.82, -0.22), (-0.80, 0.0), (-0.82, 0.22), (-0.78, 0.27), (0.38, 0.285), (0.40, 0.36), (0.45, 0.37), (0.88, 0.03), (0.88, -0.03), (0.45, -0.37), (0.40, -0.36),
                      (0.38, -0.285)]) * [s, 1]
        # corners stay, edges wave a little
        o = resample(np.c_[o, o[:, 0] * 0], 260, True)
        o[:, :2] += 0.008 * np.stack([vnoise(o[:, :2], 6, i), vnoise(o[:, :2], 6, i + 9)], -1)
        f = felt("felt%d" % i, lin(cols[i]), var=0.018, bump=0.35)
        a = inflate("arrow", o[:, :2], 0.085, f, step=0.018, power=0.45, flat=0.10, wob=0.1, seed=i, y=0)
        a2 = fuzz(a, fz[i], per_tile2=900, length=0.032, r=0.0014, lay=1.2, seed=i)
        # blanket stitch all round
        th = wool("stitch%d" % i, lin(yarns[i]), rnd=False)
        s_ = Soup()
        L = length(o, True)
        n = int(L / 0.125)
        q = resample(o, n, True)
        T = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        ar = 0.5 * np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1])
        Nn = np.stack([-T[:, 1], T[:, 0]], -1) * (1 if ar > 0 else -1)     # inwards
        r = 0.0135
        for j in range(n):
            e = q[j, :2]
            m = e + Nn[j] * 0.095
            e2 = q[(j + 1) % n, :2]
            s_.tube(np.array([(m[0], -0.070, m[1]), (m[0], -0.094, m[1]), *[((m + (e - m) * t)[0], -0.094 + 0.085 * t ** 3, (m + (e - m) * t)[1]) for t in np.linspace(0.1, 1.04, 8)]]), r, 8)
            c = (e + e2) / 2 - Nn[j] * 0.010
            s_.tube(smooth_path(np.array([(e[0], -0.006, e[1]), (c[0], -0.010, c[1]), (e2[0], -0.006, e2[1])]), 8), r, 8)
        st = s_.done("blanket", th)
        group([a, a2, st], loc=(0.0, -0.10, zc), rot=(0, rot, 0))
    return {"foot": 0.0}


# ------------------------------------------------------------------------------------------------ soft things

@prop("tomato", 2.2, 1.8, group=S, pitch=13, dust=0.12)
def tomato():
    m = cotton("tomato", lin("#C8503A"), weave=24, bump=0.35, sheen=0.35, sss=0.15, mottled=0.08)
    green = wool("green", lin("#4C6B3C"), rnd=False)
    n_seg = 8
    nv, nu = 160, 480
    v = np.linspace(0.0, 1.0, nv)
    u = np.linspace(0, 2 * math.pi, nu + 1)
    V, U = np.meshgrid(v, u, indexing="ij")
    a = (V - 0.5) * math.pi
    R, H = 0.86, 0.60

    def shape(a, U, g=1.0):
        seg = (U * n_seg / (2 * math.pi) + 0.5) % 1.0 - 0.5
        valley = 1 - np.abs(np.cos(seg * math.pi)) ** 0.34
        bul = np.cos(a)
        r = R * np.abs(np.cos(a)) ** 0.66 * (1 - 0.17 * valley * g * np.clip(bul * 1.4, 0, 1) ** 0.5)
        z = H * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.9 * (1 - 0.10 * valley * g)
        # pulled in at the top and at the bottom
        z = z - np.sign(a) * 0.20 * np.exp(-(r / 0.24) ** 1.6)
        # small puckers beside the thread
        pk = 0.012 * np.sin(a * 46 + 3 * np.sin(U * 3)) * np.exp(-((0.5 - np.abs(seg)) / 0.10) ** 2) * np.clip(bul, 0, 1)
        return r + pk, z
    r, z = shape(a, U)
    P = np.stack([r * np.cos(U), r * np.sin(U), z + H - 0.05], -1)
    P += 0.012 * np.stack([vnoise(P.reshape(-1, 3), 2.3, k).reshape(P.shape[:2]) for k in range(3)], -1)
    P[:, -1] = P[:, 0]
    o = mesh("tomato", P.reshape(-1, 3), grid_quads(nv, nu + 1)[:, ::-1], mat=m, uv=np.stack([U * 0.86, V * 2.4], -1).reshape(-1, 2))
    fuzz(o, fibre("tf", lin("#E07A60")), per_tile2=240, length=0.03, r=0.0015, lay=0.8)
    # thread in the valleys
    aa = np.linspace(-0.46 * math.pi, 0.5 * math.pi, 80)
    for k in range(n_seg):
        uu = np.full(80, 2 * math.pi * (k + 0.5) / n_seg)
        rr, zz = shape(aa, uu)
        p = np.stack([(rr + 0.012) * np.cos(uu), (rr + 0.012) * np.sin(uu), zz + H - 0.05 + 0.006], -1)
        yarn("seam", p, 0.028, green, plies=3, pitch=0.17, seg=8)
    # felt leaves
    lf = felt("leaf", lin("#6F8A4E"), var=0.10)
    rng = np.random.default_rng(4)
    obs = []
    nl = 7
    for k in range(nl):
        an = 2 * math.pi * (k + 0.25 + rng.uniform(-0.12, 0.12)) / nl
        L = rng.uniform(0.66, 0.80)
        s = np.linspace(0, 1, 26)
        w = np.linspace(-1, 1, 11)
        SS, WW = np.meshgrid(s, w, indexing="ij")
        wd = 0.185 * np.sin(np.pi * SS ** 0.75) ** 0.8 + 0.03 * (1 - SS)
        x = 0.02 + SS * L
        y = WW * wd
        ta = np.linspace(0, math.pi / 2, 200)
        tr, tz = shape(ta, np.full(200, an * 0))
        hump = np.maximum.accumulate(tz[::-1] * 0 + tz)[::-1]
        zt = np.interp(x, tr[::-1], hump) + H - 0.05 + 0.030 + 0.20 * np.clip(SS - 0.74, 0, 1) - 0.02 * WW ** 2 + 0.010 * np.sin(x * 22 + k)
        zt = np.where(x < 0.36, np.minimum(zt, 1.135 + 0.03 * np.sin(x * 9)), zt)
        c, d = math.cos(an), math.sin(an)
        Q = np.stack([x * c - y * d, x * d + y * c, zt], -1)
        l = mesh("leaf", Q.reshape(-1, 3), grid_quads(26, 11), mat=lf, uv=np.stack([x, y], -1).reshape(-1, 2))
        mod(l, "SOLIDIFY", thickness=0.04, offset=0)
        subsurf(l, 1)
        obs.append(l)
        fuzz(l, fibre("lf", lin("#93AC6E")), per_tile2=1100, length=0.028, r=0.0015, lay=0.9, seed=k)
    tube("stalk", smooth_path(np.array([(0, 0, 1.05), (0.01, 0, 1.20), (0.05, -0.01, 1.31), (0.14, -0.02, 1.38)]), 30), np.linspace(0.055, 0.042, 30), lf, seg=20)
    # pins (heads in cream, blue and lilac: these do not hurt anybody)
    st = steel("pin", (0.78, 0.80, 0.86), rough=0.15)
    for (x, y, z, dx, dy, dz, L, c) in ((-0.50, -0.42, 0.98, -0.55, -0.20, 0.75, 0.42, "#FFF0D2"), (-0.28, -0.50, 1.00, -0.15, -0.30, 0.95, 0.46, "#6C86C9"),
                                        (0.52, -0.34, 0.98, 0.50, -0.15, 0.85, 0.40, "#A58AD0")):
        d = np.array([dx, dy, dz]) / math.sqrt(dx * dx + dy * dy + dz * dz)
        a_ = np.array([x, y, z])
        tube("pin", a_ - d * 0.15 + d * np.linspace(0, L + 0.15, 12)[:, None], 0.014, st, seg=12)
        b = lathe("head", [(0.070 * math.cos(t), 0.070 * math.sin(t)) for t in np.linspace(-1.56, 1.56, 30)], enamel("head" + c, lin(c), rough=0.08), seg=40)
        place(b, a_ + d * (L + 0.04))
    # the little strawberry that keeps the pins sharp
    sb = cotton("berry", lin("#B93A2C"), weave=24, bump=0.35, sheen=0.35, sss=0.15)
    prof = smooth_path(np.array([(0.002, -0.30, 0), (0.07, -0.25, 0), (0.17, -0.06, 0), (0.205, 0.07, 0), (0.17, 0.17, 0), (0.08, 0.205, 0), (0.002, 0.20, 0)]), 50)[:, :2]
    b = lathe("berry", prof, sb, seg=80, uv=(1.2, 1))
    seeds = Soup()
    for k in range(26):
        t = rng.uniform(0.12, 0.80)
        rr, zz = np.interp(t, np.linspace(0, 1, 50), prof[:, 0]), np.interp(t, np.linspace(0, 1, 50), prof[:, 1])
        an = k * 2.399
        d = np.array([math.cos(an), math.sin(an), 0])
        q = d * (rr + 0.004) + [0, 0, zz]
        seeds.tube(np.stack([q - [0, 0, 0.020], q + d * 0.006, q + [0, 0, 0.020]]), 0.009, 8)
    sd = seeds.done("seeds", wool("seed", lin("#F3DDB0"), rnd=False))
    cap = []
    for k in range(6):
        an = 2 * math.pi * k / 6
        s, w = np.linspace(0, 1, 12), np.linspace(-1, 1, 7)
        SS, WW = np.meshgrid(s, w, indexing="ij")
        x = SS * 0.20
        y = WW * 0.062 * np.sin(np.pi * SS ** 0.8) ** 0.8
        zt = 0.215 - 0.10 * (x / 0.18) ** 2.2
        Q = np.stack([x * math.cos(an) - y * math.sin(an), x * math.sin(an) + y * math.cos(an), zt], -1)
        l = mesh("cap", Q.reshape(-1, 3), grid_quads(12, 7), mat=lf)
        mod(l, "SOLIDIFY", thickness=0.025, offset=0)
        cap.append(l)
    group([b, sd] + cap, loc=(0.88, -0.36, 0.20), rot=(62, 28, 0))
    cord = smooth_path(np.array([(0.06, -0.06, 1.20), (0.36, -0.44, 1.16), (0.66, -0.64, 0.92), (0.84, -0.66, 0.60), (0.92, -0.55, 0.38), (0.94, -0.46, 0.30)]), 150)
    yarn("cord", cord, 0.026, green, plies=3, pitch=0.16, seg=8)
    return {"foot": -R * math.sin(math.radians(13)) * 0.55, "foot_x": 0.0}


BALL = [  # axis of the bundle, number of turns; from the inside to the outside
    ((0.10, -0.20, 1.00), 13), ((1.00, -0.20, 0.10), 13), ((0.55, 0.45, 0.70), 12), ((-0.75, -0.25, 0.62), 11), ((0.25, -0.80, 0.52), 11), ((0.80, -0.28, 0.52), 9), ((-0.28, -0.30, 0.90), 6)]


def wool_ball(R, r, mat, seed, loc=(0, 0, 0), plies=2, bundles=BALL):
    rng = np.random.default_rng(seed)
    s = Soup()
    nb = len(bundles)
    R0 = R - (nb - 1) * r * 0.92
    core = lathe("core", [((R0 - r * 0.3) * math.cos(t), (R0 - r * 0.3) * math.sin(t)) for t in np.linspace(-1.56, 1.56, 40)], mat, seg=64)
    for b, (a, loops) in enumerate(bundles):
        a = np.array(a, float) + rng.normal(0, 0.07, 3)
        a /= np.linalg.norm(a)
        e1 = np.cross(a, (0.3, 1, 0.2))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(a, e1)
        Rb = R0 + b * r * 0.92
        shift = rng.uniform(-1.5, 1.5) * r
        for j in range(loops):
            off = shift + (j - (loops - 1) / 2) * r * 2.02
            if abs(off) > Rb * 0.93:
                continue
            rr = math.sqrt(Rb * Rb - off * off)
            th = np.linspace(0, 2 * math.pi, 140, endpoint=False)
            c = np.c_[np.cos(th), np.sin(th)]
            wob = 0.45 * r * vnoise(c * 1.1 + 40, 1.0, seed * 31 + b) + 0.22 * r * vnoise(c * 1.7, 1.0, seed * 57 + b * 13 + j)
            p = a * (off + wob)[:, None] + (e1 * c[:, :1] + e2 * c[:, 1:]) * (rr + 0.22 * r * vnoise(c * 1.7, 1, seed + j * 7 + b))[:, None]
            yarn("", p, r, None, plies=plies, pitch=r * 7, closed=True, seg=8, soup=s, attr=rng.uniform(-0.12, 0.08) - 0.05 * (nb - 1 - b), phase=rng.uniform(0, 6))
    o = s.done("ball", mat)
    for q in (core, o):
        place(q, loc)
    return o


@prop("yarn_a", 2.0, 1.8, group=S, pitch=10, dust=0.10)
def yarn_a():
    c = "#B8604C"
    m = wool("wool", lin(c), var=0.09, sheen=0.55)
    o = wool_ball(0.80, 0.062, m, 3, loc=(-0.06, 0, 0.82))
    fuzz(o, fibre("f", lin("#DB937E")), per_tile2=330, length=0.07, r=0.0017, lay=0.6)
    t = loose_end([(0.50, -0.46, 0.80), (0.66, -0.50, 0.52), (0.72, -0.50, 0.24), (0.60, -0.56, 0.07), (0.34, -0.62, 0.06), (0.20, -0.70, 0.06), (0.44, -0.78, 0.06), (0.74, -0.72, 0.06),
                   (0.90, -0.58, 0.06)], 0.060, m, 300)
    fuzz(t, fibre("f2", lin("#DB937E")), per_tile2=330, length=0.06, r=0.0017, lay=0.6)
    return {"foot": -0.07, "foot_x": -0.06}


@prop("yarn_b", 2.0, 1.8, group=S, pitch=10, dust=0.10)
def yarn_b(seed=31):
    # heather: the colour drifts along the strand
    m = wool("wool", None, var=0.10, sheen=0.55, attr="col")
    o = wool_ball(0.80, 0.070, m, seed, loc=(0.06, 0, 0.82), bundles=[((-x, y, z), n - 1) for (x, y, z), n in BALL])
    a, b = np.array(lin("#5873AE")), np.array(lin("#9AA5D6"))

    def col(P):
        k = np.clip(0.5 + 0.9 * vnoise(P, 2.6, 5), 0, 1)[:, None]
        return a * (1 - k) + b * k
    paint(o, col)
    for q in bpy.context.scene.objects:
        if q.name.startswith("core"):
            paint(q, lambda P: np.repeat(a[None] * 0.8, len(P), 0))
    fuzz(o, fibre("f", lin("#B4BEE6")), per_tile2=330, length=0.07, r=0.0017, lay=0.6)
    t = loose_end([(-0.42, -0.50, 0.86), (-0.62, -0.52, 0.56), (-0.74, -0.50, 0.26), (-0.82, -0.52, 0.07), (-0.66, -0.62, 0.07), (-0.36, -0.68, 0.07), (-0.10, -0.72, 0.07), (0.10, -0.80, 0.07)],
                  0.066, m, 300)
    paint(t, col)
    fuzz(t, fibre("f2", lin("#B4BEE6")), per_tile2=330, length=0.06, r=0.0017, lay=0.6)
    return {"foot": -0.07, "foot_x": 0.06}


def sock_surface(flip=1):
    """S(u, v): v runs from the cuff to the toe, u round the leg (0.25 = towards the camera)."""
    # centre line, half width in the picture, half depth
    k = np.array([(0.00, -0.17, 0.70, 0.275, 0.17), (0.20, -0.17, 0.38, 0.262, 0.17), (0.40, -0.165, 0.04, 0.245, 0.17), (0.52, -0.15, -0.16, 0.250, 0.18), (0.62, -0.085, -0.33, 0.275, 0.19),
                  (0.72, 0.06, -0.43, 0.235, 0.18), (0.84, 0.25, -0.475, 0.205, 0.17), (0.93, 0.385, -0.49, 0.170, 0.14), (1.00, 0.485, -0.495, 0.020, 0.02)])
    tt = np.linspace(0, 1, 400)
    sm = smooth_path(np.c_[k[:, 0] * 2, k[:, 1], k[:, 2]], 400)
    vv = sm[:, 0] / 2
    cx, cz = np.interp(tt, vv, sm[:, 1]), np.interp(tt, vv, sm[:, 2])
    w = np.interp(tt, k[:, 0], k[:, 3])
    d = np.interp(tt, k[:, 0], k[:, 4])
    ker = np.hanning(31)
    ker /= ker.sum()
    for q in (w, d):
        e = np.concatenate([np.full(15, q[0]), q, 2 * q[-1] - q[-2:-17:-1]])
        q[:] = np.convolve(e, ker, "valid")
    w[-12:] = np.maximum(w[-12:] * np.linspace(1, 0.4, 12), 0.01)
    tx, tz = np.gradient(cx), np.gradient(cz)
    l = np.hypot(tx, tz)
    nx, nz = -tz / l, tx / l

    def S_(u, v):
        v = np.clip(v, 0, 1)
        a = 2 * math.pi * u * flip
        C = np.stack([np.interp(v, tt, cx), np.zeros_like(v), np.interp(v, tt, cz)], -1)
        W, D = np.interp(v, tt, w), np.interp(v, tt, d)
        N = np.stack([np.interp(v, tt, nx), np.zeros_like(v), np.interp(v, tt, nz)], -1)
        P = C + N * (W * np.cos(a))[:, None] + np.array([0, -1.0, 0]) * (D * np.sin(a))[:, None]
        # heel
        h = np.exp(-((P[:, 0] + 0.30) / 0.16) ** 2 - ((P[:, 2] + 0.46) / 0.17) ** 2)
        P = P + np.array([-0.07, 0, -0.055]) * h[:, None]
        return P * [flip, 1, 1]
    return S_


def sock(base, stripe, tip, pattern, flip=1, seed=0):
    m = wool("knit", None, var=0.09, sheen=0.5, attr="col")
    Sf = sock_surface(flip)
    nu, nv = 16, 25
    parts = knit(Sf, nu, nv, m, seg=8, per=14, v0=0.02, v1=0.985, seed=seed, jitter=0.05)
    b, s, t = (np.array(lin(c)) for c in (base, stripe, tip))

    def rows(P):
        # nearest row and column of every vertex, found on the surface itself
        v = np.linspace(0.02, 0.985, 260)
        C = (Sf(np.full(260, 0.0), v) + Sf(np.full(260, 0.5), v)) / 2
        i = np.argmin(((P[:, None, [0, 2]] - C[None, :, [0, 2]]) ** 2).sum(-1), 1)
        return v[i]

    def col(P):
        out = np.empty((len(P), 3))
        for a in range(0, len(P), 20000):
            q = P[a:a + 20000]
            v = rows(q)
            c = np.repeat(b[None], len(q), 0)
            if pattern == "stripes":
                c[(v * 25 % 5) < 2] = s
            else:
                c[(v > 0.10) & (v < 0.26) & ((v * 25 % 2) < 1)] = s
            heel = (np.hypot((q[:, 0] * flip + 0.36) / 0.20, (q[:, 2] + 0.46) / 0.20) < 1) & (v > 0.45) & (v < 0.75)
            c[heel | (v > 0.86)] = t
            out[a:a + 20000] = c
        return out
    for o in parts:
        paint(o, col)
        fuzz(o, fibre("f", tuple(np.minimum(b * 1.3 + 0.05, 1))), per_tile2=200, length=0.04, r=0.0015, lay=0.7, seed=seed)
    # dark inside, so that nobody looks through the stitches
    u, v = np.meshgrid(np.linspace(0, 1, 49), np.linspace(0.02, 0.985, 80), indexing="ij")
    Q = Sf(u.ravel(), v.ravel())
    C = (Sf(u.ravel() * 0, v.ravel()) + Sf(u.ravel() * 0 + 0.5, v.ravel())) / 2
    inner = mesh("inner", C + (Q - C) * 0.93, grid_quads(49, 80), mat=wool("in", None, rnd=False, attr="col"))
    paint(inner, lambda P: col(P) * 0.55)
    # ribbed cuff
    cf = wool("cuff", lin(tip), rnd=True, var=0.08)
    rib = Soup()
    for k in range(26):
        uu = (k + 0.5) / 26
        vv = np.linspace(-0.0, 0.135, 14)
        P0 = Sf(np.full(14, uu), np.maximum(vv, 0.001))
        C0 = (Sf(np.zeros(14), np.maximum(vv, 0.001)) + Sf(np.full(14, 0.5), np.maximum(vv, 0.001))) / 2
        P0 = C0 + (P0 - C0) * 1.07
        P0[:, 2] += 0.035
        rib.tube(P0, 0.040 if k % 2 == 0 else 0.030, 10, attr=0.0 if k % 2 == 0 else -0.16)
    rib.done("ribs", cf)
    from_peg = peg_model(0.50, (-0.17 * flip, -0.06, 0.865))
    from_peg.rotation_euler = (0, math.radians(180 + 5 * flip), 0)
    return {"foot": 0.80, "note": "hangs: the pivot is on the line"}


_sock = dict(group=S, pitch=0, anchor="center", light={"ground": False, "front": 0.6}, foot=0.80)


@prop("sock_a", 1.2, 1.8, **_sock)
def sock_a():
    return sock("#5C74AE", "#EBDDC2", "#B8604C", "stripes", 1, 1)


@prop("sock_b", 1.2, 1.8, **_sock)
def sock_b():
    return sock("#E2D3B8", "#7A6BA8", "#7A6BA8", "band", -1, 2)


# ------------------------------------------------------------------------------------------------ the tin

LETTERS = {
    "B": [[(0, 0), (0, 1), (.55, 1), (.75, .78), (.55, .54), (0, .54)], [(.55, .54), (.82, .28), (.58, 0), (0, 0)]], "I": [[(.2, 0), (.2, 1)]],
    "S": [[(.76, .86), (.42, 1), (.10, .80), (.20, .56), (.64, .44), (.78, .20), (.42, 0), (.04, .14)]], "C": [[(.80, .84), (.48, 1), (.10, .76), (.02, .45), (.16, .12), (.50, 0), (.82, .16)]],
    "U": [[(.04, 1), (.04, .30), (.40, 0), (.76, .30), (.76, 1)]], "T": [[(.40, 0), (.40, 1)], [(0, 1), (.80, 1)]],
}


def tin_print(L, H, res=150):
    """The picture on the biscuit tin, L tiles round, H high; the front is in the middle."""
    w, h = int(L * res), int(H * res)
    X, Y = np.meshgrid((np.arange(w) + 0.5) / res - L / 2, (h - np.arange(h) - 0.5) / res)
    blue, cream, pale, tan, brown = (np.array(lin(c)) for c in ("#2F4F9A", "#FFF1D6", "#8FA6DA", "#F0D9BE", "#B8604C"))
    img = np.ones((h, w, 3)) * blue

    def over(m, c):
        img[:] = img * (1 - m[..., None]) + c * m[..., None]

    def aa(d):
        return np.clip(0.5 - d * res, 0, 1)
    # rows of little crosses, like embroidery
    u, v = (X / 0.22) % 1 - 0.5, ((Y - 0.06) / 0.22) % 1 - 0.5
    row = np.floor((Y - 0.06) / 0.22)
    u = ((X / 0.22 + 0.5 * (row % 2)) % 1) - 0.5
    cr = np.minimum(np.abs(u + v), np.abs(u - v)) * 0.22 / 1.414 - 0.011
    cr = np.maximum(cr, np.maximum(np.abs(u), np.abs(v)) * 0.22 - 0.045)
    over(aa(cr), pale)
    # borders
    for y0 in (0.055, H - 0.055):
        over(aa(np.abs(Y - y0) - 0.016), cream)
    # label
    lw, lh = 1.12, 0.36
    q = np.stack([np.abs(X) - (lw - lh), np.abs(Y - H / 2)], -1)
    d = np.hypot(np.maximum(q[..., 0], 0), q[..., 1]) - lh
    sc = 0.020 * np.cos(np.arctan2(Y - H / 2, np.sign(X) * np.maximum(np.abs(X) - (lw - lh), 0) + 1e-6) * 14) * (np.abs(X) > lw - lh) + 0.020 * np.cos(X * 2 * math.pi / 0.16) * (np.abs(X) <= lw - lh)
    over(aa(d - 0.045 - sc), np.array(lin("#22376F")))
    over(aa(d), cream)
    over(aa(np.abs(d + 0.045) - 0.007), np.array(lin("#B8604C")))
    # word
    word = "BISCUITS"
    adv = {"I": 0.085}
    x = -sum(adv.get(c, 0.205) for c in word) / 2 + 0.018
    for c in word:
        draw_strokes(img, LETTERS[c], x + L / 2, H / 2 - 0.115, 0.19, 0.23, 0.046, "#2F4F9A", res)
        x += adv.get(c, 0.205)
    # two biscuits at each side that nobody has ever found inside
    for s in (-1, 1):
        for k, (bx, by, r) in enumerate(((1.42, H / 2 + 0.09, 0.145), (1.66, H / 2 - 0.12, 0.135))):
            a = np.arctan2(Y - by, X - s * bx)
            rr = np.hypot(X - s * bx, Y - by)
            over(aa(rr - r - 0.012 * np.cos(a * 12)), brown)
            over(aa(rr - r + 0.016 - 0.012 * np.cos(a * 12)), tan)
            if k == 0:
                over(aa(np.abs(rr - r * 0.45) - 0.014), brown)
            else:
                for j in range(5):
                    t = j * 2 * math.pi / 5 + 0.4
                    over(aa(np.hypot(X - s * bx - 0.07 * math.cos(t), Y - by - 0.07 * math.sin(t)) - 0.016), brown)
    return img


def lid_print(R, res=170):
    """A folk flower in a wreath, for the lid. Bold, because we see it from low down."""
    n = int(2 * R * res)
    X, Y = np.meshgrid((np.arange(n) + 0.5) / res - R, R - (np.arange(n) + 0.5) / res)
    blue, cream, pale, red, deep = (np.array(lin(c)) for c in ("#2F4F9A", "#FFF1D6", "#8FA6DA", "#B8604C", "#22376F"))
    img = np.ones((n, n, 3)) * blue
    r, a = np.hypot(X, Y), np.arctan2(Y, X)

    def over(d, c):
        m = np.clip(0.5 - d * res, 0, 1)[..., None]
        img[:] = img * (1 - m) + c * m

    def petals(k, r0, r1, w, turn=0.0):
        """k drops between two radii, distance in tiles (roughly)."""
        t = ((a / (2 * math.pi) * k + turn) % 1 - 0.5) * 2 * math.pi / k
        u, v = r * np.cos(t), r * np.sin(t)
        s = np.clip((u - r0) / (r1 - r0), 0, 1)
        return np.maximum(np.abs(v) - w * np.sin(np.pi * s ** 0.8) ** 0.75, np.abs(u - (r0 + r1) / 2) - (r1 - r0) / 2)
    over(np.abs(r - R * 0.945) - 0.020, cream)
    over(petals(28, R * 0.80, R * 0.915, 0.050), pale)
    over(np.abs(r - R * 0.775) - 0.012, cream)
    # leaves, big petals, small petals, heart
    over(petals(8, 0.30, 1.02, 0.125, 0.5), pale)
    over(petals(8, 0.42, 0.94, 0.030, 0.5), deep)
    over(petals(8, 0.26, 1.10, 0.215), cream)
    over(petals(8, 0.30, 0.86, 0.105), red)
    over(r - 0.30, deep)
    over(r - 0.255, cream)
    over(petals(8, 0.05, 0.215, 0.045), red)
    return img


TIN_R, TIN_H = 1.56, 1.10


def tin_body(lid=True):
    """Round enamelled tin standing on z = 0."""
    L = 2 * math.pi * TIN_R
    g = G("print")
    col = g.image(tin_print(L, TIN_H - 0.10), "tinprint", g.map(g.uv(), (1 / L, 1 / (TIN_H - 0.10), 1)))
    nrm = g.bump(g.noise(1.3, 2, 0.4), 0.05, 0.08)
    pm = g.finish(g.pbr(Base_Color=col, Roughness=0.30, Coat_Weight=0.8, Coat_Roughness=0.06, Normal=nrm, Coat_Normal=nrm))
    blue = enamel("blue", lin("#2F4F9A"), rough=0.12, wobble=0.04, edge=0.5, edge_col=(0.55, 0.56, 0.62))
    steel_ = steel("tinsteel", (0.66, 0.67, 0.72), rough=0.28, wobble=0.04)
    n = 360
    th = np.linspace(0, 2 * math.pi, n + 1)
    z = np.linspace(0.05, TIN_H - 0.05, 12)
    T, Z = np.meshgrid(th, z, indexing="ij")
    P = np.stack([TIN_R * np.sin(T), TIN_R * np.cos(T), Z], -1)
    # u grows from left to right in front (-y)
    uv = np.stack([(1 - T / (2 * math.pi)) * L, Z - 0.05], -1)
    mesh("wall", P.reshape(-1, 3), grid_quads(n + 1, 12), mat=pm, uv=uv.reshape(-1, 2))
    tube("foot", ring_path(TIN_R, 0.045, 260), 0.045, blue, seg=20, closed=True)
    lathe("bottom", [(0.001, 0.06), (TIN_R, 0.06)], steel_, seg=96)
    if lid:
        R = TIN_R + 0.045
        zl = TIN_H
        p = [(R - 0.03, zl - 0.30)] + arc(R - 0.005, zl - 0.285, 0.022, -90, 10, 6) + [(R + 0.005, zl - 0.12), (R + 0.005, zl - 0.02)] + arc(R - 0.055, zl, 0.060, 0, 95, 10) + \
            [(R - 0.13, zl + 0.035), (R - 0.20, zl + 0.005), (R - 0.30, zl + 0.010), (R - 0.50, zl + 0.045), (0.5, zl + 0.060), (0.001, zl + 0.062)]
        lathe("lid", p, blue, seg=300)
        g = G("lidprint")
        rp = R - 0.31
        col = g.image(lid_print(rp), "lidprint", g.map(g.obj(), (0.5 / rp, 0.5 / rp, 1), loc=(0.5, 0.5, 0)), ext="CLIP")
        nrm = g.bump(g.noise(1.1, 2, 0.4), 0.05, 0.08)
        lm = g.finish(g.pbr(Base_Color=col, Roughness=0.30, Coat_Weight=0.8, Coat_Roughness=0.06, Normal=nrm, Coat_Normal=nrm))
        lathe("lidpic", [(0.001, zl + 0.0640), (0.5, zl + 0.0620), (R - 0.50, zl + 0.0470), (rp - 0.004, zl + 0.0135)][::-1], lm, seg=200)
        tube("bead", ring_path(R + 0.004, zl - 0.278, 260), 0.026, blue, seg=16, closed=True)
        # cream line on the lid
        cr = enamel("cream", lin("#FFF1D6"), rough=0.15)
        tube("line", ring_path(R + 0.008, zl - 0.145, 260), 0.016, cr, seg=10, closed=True)
    else:
        tube("rim", ring_path(TIN_R - 0.01, TIN_H - 0.03, 260), 0.036, steel_, seg=20, closed=True)
        z = np.linspace(0.06, TIN_H - 0.03, 8)
        lathe("inside", [(TIN_R - 0.03, q) for q in z][::-1], steel_, seg=200)
    return blue


@prop("tin", 3.4, 2.2, group=S, pitch=17, dust=0.15)
def tin():
    tin_body(True)
    group(everything(), scale=(1, 0.95, 1.06))
    return {"foot": -TIN_R * 0.95 * math.sin(math.radians(17)) * 0.75}


def flat_button(R, col, loc, rot, holes=4, name="b"):
    m = enamel(name + col, lin(col), rough=0.12, wobble=0.05, sss=0.1)

    def f(P):
        r = np.hypot(P[:, 0], P[:, 1])
        d = sd_cyl(P, (0, 0, 0), R, R * 0.17, R * 0.14)
        d = smax(d, -(np.hypot(np.maximum(r - R * 0.60, 0), P[:, 2] - R * 0.22) - R * 0.12), R * 0.06)
        for k in range(holes):
            a = 2 * math.pi * (k + 0.5) / holes
            h = np.hypot(P[:, 0] - R * 0.27 * math.cos(a), P[:, 1] - R * 0.27 * math.sin(a)) - R * 0.12
            d = smax(d, -h, R * 0.04)
        return d
    e = R * 1.08
    o = sdf("button", f, (-e, -e, -R * 0.25), (e, e, R * 0.25), R / 26, m)
    return place(o, loc, rot)


@prop("tin_open", 3.4, 2.2, group=S, pitch=17, dust=0.0)
def tin_open():
    tin_body(False)
    top = TIN_H
    # what is inside: a bed of wool and felt, then the treasures
    lathe("bed", [(0.001, top - 0.10), (TIN_R - 0.06, top - 0.20)], felt("bed", lin("#6A5C98")), seg=64)
    w1 = wool("w1", lin("#B8604C"), var=0.09, sheen=0.5)
    w2 = wool("w2", lin("#7C93CE"), var=0.09, sheen=0.5)
    w3 = wool("w3", lin("#EBD9B8"), var=0.07, sheen=0.5)
    small = [(a, n - 4) for a, n in BALL[1:]]
    wool_ball(0.50, 0.052, w1, 4, loc=(-0.80, 0.10, top + 0.10), bundles=small)
    wool_ball(0.42, 0.047, w2, 6, loc=(0.10, 0.50, top + 0.10), bundles=small)
    wool_ball(0.34, 0.043, w3, 9, loc=(-0.16, -0.38, top + 0.04), bundles=small)
    # a reel of thread, tipped over
    beech = wood("beech", lin(BEECH), scale=2.0, ring=6)
    th = wool("plum", lin("#6E5A9E"), var=0.1, sheen=0.35)
    f = [flange(0.32, 0.11, 0, beech, r=0.03, hole=0.07, up=False), flange(0.32, 0.11, 0.62, beech, r=0.03, hole=0.07), wound(0.235, 0.11, 0.62, 0.026, "t", th, bulge=0.02),
         lathe("in", [(0.18, 0.05), (0.18, 0.67)], th, seg=48)]
    group(f, loc=(0.46, -0.20, top + 0.00), rot=(20, 44, 16))
    # buttons
    for c, r, l, rot in (("#E8A07A", 0.25, (1.12, -0.44, top + 0.02), (42, 12, 0)), ("#F4E6CB", 0.28, (1.10, 0.16, top + 0.12), (46, -10, 10)), ("#8FB0E0", 0.20, (0.30, -1.02, top - 0.02), (46, 10, 0)),
                         ("#F4E6CB", 0.20, (-0.66, -0.88, top - 0.02), (46, -10, 0)), ("#C9714A", 0.18, (-0.24, -1.12, top - 0.05), (50, 6, 0)), ("#8E7CC0", 0.22, (0.74, -0.86, top - 0.02), (48, -8, 0)),
                         ("#E3B7A4", 0.17, (-1.14, -0.66, top - 0.02), (44, -10, 0))):
        flat_button(r, c, l, rot)
    # the end of the red ball hangs over the edge
    yarn("redend", smooth_path(np.array([(-0.98, -0.20, top + 0.42), (-1.22, -0.36, top + 0.30), (-1.36, -0.62, top + 0.10), (-1.31, -0.93, top + 0.045), (-1.26, -1.05, top - 0.10), (-1.31, -1.03, top - 0.34),
                                         (-1.19, -1.12, top - 0.56), (-1.29, -1.06, top - 0.80)]), 180), 0.050, w1, plies=2, pitch=0.35, seg=10)
    # loose thread over the edge on the right
    yarn("tail", smooth_path(np.array([(0.62, -0.40, top + 0.34), (0.95, -0.66, top + 0.22), (1.18, -0.98, top + 0.03), (1.20, -1.10, top - 0.20), (1.10, -1.18, top - 0.48), (1.24, -1.10, top - 0.74)]), 160),
         0.024, th, plies=2, pitch=0.14, seg=8)
    # a needle case, a safety pin and a knitting needle
    st = steel("pin", (0.76, 0.78, 0.84), rough=0.14)
    group(safety_pin(0.62, st, st, r=0.024), loc=(0.14, 0.12, top + 0.46), rot=(38, 14, -8))
    group(everything(), scale=(1, 0.95, 1.06))
    return {"foot": -TIN_R * 0.95 * math.sin(math.radians(17)) * 0.75}


# ------------------------------------------------------------------------------------------------ bedside

@prop("lamp", 3.0, 5.0, group=S, pitch=8, dust=0.15)
def lamp():
    en = enamel("lamp", lin("#33627F"), rough=0.12, wobble=0.06, edge=0.25, edge_col=(0.6, 0.6, 0.64))
    st = steel("rod", (0.74, 0.75, 0.80), rough=0.18, wobble=0.02)
    base = [(0.001, 0.0), (0.80, 0.0)] + arc(0.80, 0.06, 0.06, -80, 60, 8) + [tuple(q) for q in smooth_path(np.array([(0.76, 0.14, 0), (0.60, 0.20, 0), (0.36, 0.26, 0), (0.20, 0.34, 0), (0.13, 0.46, 0)]), 30)[:, :2]] + \
        [(0.12, 0.50), (0.001, 0.50)]
    place(lathe("base", base, en, seg=200), (-0.30, 0, 0))
    A, B, C = np.array([-0.30, 0, 0.50]), np.array([-1.08, 0, 2.55]), np.array([0.10, 0, 4.36])

    def arm(a, b, gap=0.085):
        d = (b - a) / np.linalg.norm(b - a)
        for y in (-gap, gap):
            tube("arm", a + (b - a) * np.linspace(0, 1, 12)[:, None] + [0, y, 0], 0.040, st, seg=16)
        return d

    def joint(p, r=0.13):
        j = lathe("joint", [(0.001, -0.15)] + arc(r - 0.03, -0.12, 0.03, -90, 0, 5) + arc(r - 0.03, 0.12, 0.03, 0, 90, 5) + [(0.001, 0.15)], en, seg=64)
        place(j, p, (90, 0, 0))
        k = lathe("nut", [(0.001, 0)] + arc(0.035, 0.0, 0.03, 0, 85, 6) + [(0.001, 0.032)], st, seg=32)
        place(k, p + np.array([0, -0.15, 0]), (90, 0, 0))

    def coil(a, b, r=0.055, turns=17):
        n = 360
        t = np.linspace(0, 1, n)
        d = (b - a) / np.linalg.norm(b - a)
        e1 = np.array([0, 1.0, 0])
        e2 = np.cross(d, e1)
        g = np.clip((t - 0.06) / 0.88, 0, 1)
        R = r * np.clip(np.minimum(t, 1 - t) / 0.06, 0, 1)
        an = 2 * math.pi * turns * g
        tube("coil", a + (b - a) * t[:, None] + (e1 * np.cos(an)[:, None] + e2 * np.sin(an)[:, None]) * R[:, None], 0.013, st, seg=8)
    d1, d2 = arm(A, B), arm(B, C)
    coil(A + d1 * 0.25 + [0.10, 0, 0.04], A + d1 * 1.25 + [0.03, 0, 0])
    coil(B + d2 * 0.20 + [0.07, 0, -0.10], B + d2 * 1.20 + [0.02, 0, -0.02])
    joint(A)
    joint(B, 0.15)
    joint(C, 0.12)
    # shade: opens down to the right and a little towards us
    prof_o = smooth_path(np.array([(0.10, 0.50, 0), (0.17, 0.46, 0), (0.21, 0.34, 0), (0.24, 0.16, 0), (0.34, 0.0, 0), (0.56, -0.26, 0), (0.80, -0.62, 0), (0.86, -0.74, 0)]), 70)[:, :2]
    rim = arc(0.850, -0.755, 0.028, 30, -190, 12)
    inner = [(a - 0.035, b - 0.005) for a, b in prof_o[::-1][4:60]]
    outer_m = en
    g = G("inside")
    gl = g.n("SeparateXYZ", g.obj()).outputs[2]
    k = g.smooth(gl, -0.75, 0.0)
    inside = g.finish(g.pbr(Base_Color=(0.95, 0.86, 0.68), Roughness=0.5, Emission_Color=g.mix(k, (1.0, 0.62, 0.28), (1.0, 0.80, 0.50)), Emission_Strength=g.mad(k, 1.2, 0.55)))
    sh = [lathe("shade", [(0.001, 0.505)] + [tuple(q) for q in prof_o] + rim[:8], outer_m, seg=200), lathe("inside", rim[7:] + inner, inside, seg=160)]
    gb = G("bulb")
    bm = gb.finish(gb.n("Emission", Color=(1.0, 0.80, 0.50), Strength=3.2))
    sh.append(lathe("bulb", [(0.001, -0.62)] + arc(0.0, -0.40, 0.22, -80, 30, 14) + [(0.10, -0.16), (0.08, 0.0)], bm, seg=48))
    for z in (0.40, 0.33, 0.26):
        sh.append(tube("vent", ring_path(np.interp(z, prof_o[::-1, 1], prof_o[::-1, 0]) + 0.003, z, 80), 0.012, st, seg=8, closed=True))
    dirv = np.array([0.50, -0.42, -0.76])
    dirv /= np.linalg.norm(dirv)
    import mathutils
    e = group(sh)
    e.rotation_mode = "QUATERNION"
    e.rotation_quaternion = mathutils.Vector(-dirv).to_track_quat("Z", "Y")
    e.location = C + dirv * 0.42 + np.array([0.02, 0, 0.0])
    # light falls out of the shade
    ld = bpy.data.lights.new("glow", "SPOT")
    ld.energy = 60
    ld.color = (1.0, 0.72, 0.42)
    ld.spot_size = math.radians(95)
    ld.shadow_soft_size = 0.2
    lo = bpy.data.objects.new("glow", ld)
    lo["no_fit"] = 1
    bpy.context.scene.collection.objects.link(lo)
    lo.rotation_mode = "QUATERNION"
    lo.rotation_quaternion = mathutils.Vector(-dirv).to_track_quat("Z", "Y")
    lo.location = C + dirv * 1.0
    # switch
    tube("chain", smooth_path(np.array([C + dirv * 1.0 + [0.25, -0.25, -0.1], C + dirv * 1.0 + [0.27, -0.28, -0.6], C + dirv * 1.0 + [0.26, -0.28, -0.95]]), 40), 0.014, st, seg=8)
    b = lathe("pullknob", [(0.06 * math.cos(t), 0.075 * math.sin(t)) for t in np.linspace(-1.56, 1.56, 30)], enamel("kn", lin("#FFF1D6"), rough=0.1), seg=48)
    place(b, C + dirv * 1.0 + np.array([0.26, -0.28, -1.0]))
    return {"foot": -0.80 * math.sin(math.radians(8)) * 0.6, "foot_x": -0.30}


@prop("book", 4.0, 1.6, group=S, pitch=13, dust=0.12)
def book():
    cloth_ = cotton("cover", lin("#4A4E8C"), weave=34, bump=0.35, sheen=0.25, uv="OBJ")
    cream = cotton("print", lin("#F3E3C2"), weave=34, bump=0.35, uv="OBJ")
    W, D, T = 1.92, 1.02, 1.12            # half width, half depth, thickness
    t = 0.055                              # half thickness of the boards
    # outline of the case seen from the front: two boards and a rounded spine on the left
    def case(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2] - T / 2
        top = sd_box(P, (0.10, 0, T - t), (W - 0.10, D, t), 0.035)
        bot = sd_box(P, (0.10, 0, t), (W - 0.10, D, t), 0.035)
        # spine: part of a cylinder shell
        r = 0.86
        cx = -W + 0.20 + math.sqrt(r * r - (T / 2 - t) ** 2) - 0.02
        sp = np.abs(np.hypot(x - cx, z) - r) - t
        sp = np.maximum(np.maximum(sp, np.abs(z) - T / 2 + t * 0.6), np.maximum(x + W - 0.30, np.abs(y) - D + 0.03))
        d = smin(smin(top, bot, 0.03), sp, 0.07)
        # joint: groove where the boards hinge
        for s in (0.0, T):
            d = smax(d, -(np.hypot(x + W - 0.34, z + T / 2 - s) - 0.032), 0.04)
        return d
    sdf("case", case, (-W - 0.25, -D - 0.06, -0.04), (W + 0.06, D + 0.06, T + 0.04), 0.014, cloth_)
    # pages: a thick block with rounded back, fine lines all the way
    g = G("pages")
    o = g.obj()
    sx = g.n("SeparateXYZ", o)
    ln = g.noise(1.0, 3, 0.7, g.n("CombineXYZ", g.mul(sx.outputs[0], 0.5), g.mul(sx.outputs[1], 0.5), g.mul(sx.outputs[2], 75.0)).outputs[0])
    base = g.mix(g.smooth(ln, 0.30, 0.70), (0.52, 0.40, 0.27), (0.92, 0.82, 0.64))
    pg = g.finish(g.pbr(Base_Color=base, Roughness=0.85, Normal=g.bump(ln, 0.5, 0.02), Subsurface_Weight=0.1, Subsurface_Radius=(1, 0.7, 0.5), Subsurface_Scale=0.04))

    def pages(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2] - T / 2
        d = sd_box(P, (0.05, 0, T / 2), (W - 0.16, D - 0.09, T / 2 - 2 * t + 0.012), 0.015)
        # hollow fore-edge, round back
        d = smax(d, (x - (W - 0.15) + 0.10 * (1 - (z / (T / 2)) ** 2)), 0.02)
        d = smax(d, -(x + W - 0.10 - 0.15 * (z / (T / 2)) ** 2), 0.02)
        # somebody has read it: the block is a bit uneven
        return d + 0.010 * np.sin(z * 9 + x * 1.3)
    sdf("pages", pages, (-W, -D, 0.0), (W, D, T), 0.014, pg)
    # head band: striped
    hb = Soup()
    n = 22
    for k in range(n):
        a = -0.5 + (k + 0.5) / n
        z = T / 2 + a * (T - 4 * t) * 0.97
        x = -W + 0.13 + 0.15 * (2 * a) ** 2
        hb.tube(np.array([(x, -D + 0.075, z), (x + 0.02, -D + 0.02, z), (x + 0.12, -D + 0.015, z), (x + 0.15, -D + 0.07, z)]), 0.024, 8, attr=0.0 if k % 2 else -0.75)
    hb.done("band", wool("band", lin("#F3D9BE"), rnd=True))
    # moon and stars on the lid
    def emb(P):
        x, y, z = P[:, 0] - 0.18, P[:, 1], P[:, 2]
        tall = 1.95         # stretched in depth, so that it looks right from the front
        d2 = np.maximum(np.hypot(x, y / 1.22) - 0.66, -(np.hypot(x - 0.30, (y + 0.12) / 1.22) - 0.57))
        for sx_, sy_, r in ((0.62, 0.36, 0.135), (1.02, -0.36, 0.185), (-1.02, 0.34, 0.160), (-1.22, -0.44, 0.125), (1.34, 0.42, 0.125), (0.38, -0.50, 0.10)):
            v = (y - sy_) / tall
            a = np.arctan2(v, x - sx_) - math.pi / 2
            rr = np.hypot(x - sx_, v)
            m = np.abs((a * 5 / (2 * math.pi)) % 1.0 - 0.5) * 2
            d2 = np.minimum(d2, rr - r * (0.46 + 0.54 * m ** 1.5))
        return np.maximum(d2 * 0.7, np.abs(z - T - 0.002) - 0.010)
    sdf("moon", emb, (-1.6, -1, T - 0.03), (1.8, 1, T + 0.03), 0.010, cream)
    # cream line round the lid
    q = np.array([(-W + 0.44, -D + 0.12), (W - 0.12, -D + 0.12), (W - 0.12, D - 0.12), (-W + 0.44, D - 0.12)])
    q = resample(np.c_[q, q[:, 0] * 0 + T + 0.002], 300, True)
    tube("line", q, 0.014, cream, seg=8, closed=True)
    # ribbon between the pages
    rb = cotton("ribbon", lin("#C0624E"), weave=60, bump=0.15, sheen=0.5, rough=0.45)
    c = smooth_path(np.array([(0.70, -D + 0.30, 0.74), (0.74, -D - 0.00, 0.735), (0.78, -D - 0.075, 0.66), (0.80, -D - 0.085, 0.42), (0.86, -D - 0.11, 0.16), (0.98, -D - 0.20, 0.022), (1.16, -D - 0.34, 0.015)]), 70)
    wv = np.linspace(-0.5, 0.5, 7)
    Q = c[:, None] + np.array([0.15, 0.0, 0.0]) * wv[None, :, None]
    Q[-6:, :, 0] += (np.abs(wv)[None] * 0.16 - 0.08) * np.linspace(0, 1, 6)[:, None] * 1.0
    r_ = mesh("ribbon", Q.reshape(-1, 3), grid_quads(70, 7), mat=rb, uv=np.stack(np.broadcast_arrays(np.linspace(0, 1.5, 70)[:, None], wv[None] * 0.15), -1).reshape(-1, 2))
    mod(r_, "SOLIDIFY", thickness=0.012, offset=0)
    return {"foot": -D * math.sin(math.radians(13)) * 0.75, "y_top": T * math.cos(math.radians(13))}


@prop("tag", 1.6, 2.4, group=S, pitch=0, anchor="center", light={"ground": False, "front": 0.7})
def tag():
    """Blank price tag; it hangs on its string."""
    pm = paper("card", lin("#F2E3C3"), var=0.05, bump=0.35)
    w, h = 0.74, 0.86
    o = np.array([(-w, -h), (w, -h), (w, h - 0.40), (w - 0.36, h), (-w + 0.36, h), (-w, h - 0.40)])
    F = Field2(resample(np.c_[o, o[:, 0] * 0], 200, True)[:, :2], step=0.006)

    def bend(P):
        y = P[:, 1] - 0.10 * (P[:, 0] / w) ** 2 * (0.4 + 0.6 * np.clip(-P[:, 2] / h, -0.3, 1)) + 0.05 * np.clip(-P[:, 2] / h, 0, 1) ** 2
        return y

    def f(P):
        d2 = F(P[:, 0], P[:, 2]) + 0.0
        d2 = smax(d2, -(np.hypot(P[:, 0], P[:, 2] - h + 0.27) - 0.085), 0.01)
        return extrude(d2, bend(P), 0.022, 0.012)
    a = sdf("card", f, (-w - 0.1, -0.25, -h - 0.1), (w + 0.1, 0.25, h + 0.1), 0.0085, pm)
    ring = enamel("eyelet", lin("#B8604C"), rough=0.35, coat=0.3, wobble=0.05)
    th = np.linspace(0, 2 * math.pi, 90, endpoint=False)
    e = tube("eyelet", np.stack([0.125 * np.cos(th), np.full(90, -0.030), h - 0.27 + 0.125 * np.sin(th)], -1), 0.050, ring, seg=20, closed=True, squash=(1.0, 0.55), up=(0, 1, 0))
    group([a, e], loc=(0, 0, -0.24), rot=(0, -3.5, 0))
    # twine: goes through the eye, crosses itself and leaves upwards
    t1, t2 = wool("twine", lin("#F5E9D2"), rnd=False), wool("twine2", lin("#B8604C"), rnd=False)
    z = h - 0.27 - 0.24
    p = smooth_path(np.array([(0.0, 0.0, 1.16), (-0.045, -0.03, 1.02), (0.045, -0.11, 0.84), (0.085, -0.13, 0.62), (0.02, -0.11, z + 0.04), (-0.01, 0.03, z + 0.01), (-0.06, 0.07, z + 0.16), (-0.085, 0.02, 0.66),
                              (-0.02, -0.055, 0.84), (0.055, -0.02, 1.02), (0.01, 0.02, 1.16)]), 420)
    paths, rp = ply_paths(p, 0.034, 2, 0.17)
    for q, m in zip(paths, (t1, t2)):
        tube("twine", q, rp, m, seg=10)
    th = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    for k, (r, zz) in enumerate(((0.050, 1.10), (0.046, 1.135))):
        tube("knot", np.stack([r * np.cos(th), -0.005 + r * np.sin(th) * 0.9, zz + 0.022 * np.cos(th + k * 2)], -1), 0.026, (t1, t2)[k], seg=12, closed=True)
    return {"foot": 1.15, "note": "hangs: the pivot is the end of the string"}


# ------------------------------------------------------------------------------------------------ folded hem

def quilt_print(L, W, seed, res=110):
    """Strip of patchwork, L x W tiles, pale so that it can be tinted: (h, w, 3) linear."""
    rng = np.random.default_rng(seed)
    w, h = int(L * res), int(W * res)
    X, Y = np.meshgrid((np.arange(w) + 0.5) / res, (np.arange(h) + 0.5) / res)
    cols = [np.array(lin(c)) for c in ("#F6ECDB", "#C9C3E0", "#EBD8C6", "#B6C1E2", "#E0D2E4", "#F1E3D0")]
    dark = np.array(lin("#7974AC"))
    img = np.zeros((h, w, 3))
    e = [0]
    while e[-1] < L:
        e.append(e[-1] + rng.uniform(0.42, 0.72))
    ix = np.searchsorted(e, X) - 1
    row = (Y > W * 0.5).astype(int)
    k = ix * 2 + row * 3
    img = np.array(cols)[k % len(cols)]
    kind = (ix + row * 2 + seed) % 5
    aa = lambda d: np.clip(0.5 - d * res, 0, 1)
    st = aa(np.abs((X / 0.13) % 1 - 0.5) * 0.13 - 0.018)
    r2 = np.floor(Y / 0.13)
    dots = aa(np.hypot(((X / 0.15 + 0.5 * (r2 % 2)) % 1 - 0.5) * 0.15, (Y / 0.13 % 1 - 0.5) * 0.13) - 0.034)
    gg = ((np.floor(X / 0.09) % 2) + (np.floor(Y / 0.09) % 2)) / 2
    cr = np.minimum(np.abs((X / 0.2) % 1 - 0.5), np.abs((Y / 0.2) % 1 - 0.5)) * 0.2
    cx = aa(np.maximum(cr - 0.011, np.maximum(np.abs((X / 0.2) % 1 - 0.5), np.abs((Y / 0.2) % 1 - 0.5)) * 0.2 - 0.045))
    f = np.select([kind == 1, kind == 2, kind == 3, kind == 4], [st * 0.8, dots * 0.85, gg * 0.55, cx * 0.8], 0.0)
    return img * (1 - f[..., None]) + dark * f[..., None]


def hem(curve, seed, depth=0.62, thick=0.30):
    """The end of a heavy quilt, folded or rolled up. Seen from its bound edge, so that the binding draws the fold."""
    curve = np.asarray(curve, float)
    L = length(curve)
    W = 2 * depth + 0.4
    m = cotton("quilt", img=quilt_print(L + 1, W, seed), img_period=(L + 1, W), weave=24, bump=0.3, sheen=0.3, sss=0.15, mottled=0.04)
    cell = 0.46

    def puff(s, y):
        a = np.abs((s / cell) % 1 - 0.5) * 2
        b = np.abs(((y + depth) / 0.50) % 1 - 0.5) * 2
        return 0.62 + 0.40 * (np.clip(1 - a ** 5, 0, 1) * np.clip(1 - b ** 5, 0, 1)) ** 0.5
    c = folded("quilt", curve, depth, thick, m, vox=0.013, round_=0.10, puff=puff)[1]
    # the binding runs along the front edge and bulges between the stitches
    bm = cotton("binding", lin("#8C86BF"), weave=30, uv="OBJ", bump=0.4, sheen=0.3)
    n = len(c) * 3
    q = resample(c, n)
    s = np.linspace(0, L, n)
    P = np.stack([q[:, 0], np.full(n, -depth - 0.005), q[:, 1]], -1)
    r = 0.082 * (0.80 + 0.22 * np.abs(np.sin(s / 0.155 * math.pi)) ** 0.5)
    tube("binding", P, r, bm, seg=24, squash=None)
    th = wool("thread", lin("#FFF8EA"), rnd=False)
    so = Soup()
    k = 0
    while (k + 1) * 0.155 < L - 0.05:
        i = np.searchsorted(s, k * 0.155 + 0.045)
        j = np.searchsorted(s, k * 0.155 + 0.130)
        so.tube(stitch_path(P[i] + [0, -0.070, 0], P[j] + [0, -0.070, 0], (0, -1, 0), 0.017, lift=1.2), 0.017, 8)
        k += 1
    so.done("stitches", th)
    return {"foot": -depth * math.sin(math.radians(15)) * 0.75}


@prop("hem_a", 3.0, 1.2, group=S, pitch=15)
def hem_a():
    """Folded in three."""
    c = smooth_path(np.array([(-1.28, 0.15, 0), (-0.60, 0.14, 0), (0.30, 0.15, 0), (0.95, 0.15, 0), (1.22, 0.22, 0), (1.22, 0.40, 0), (0.95, 0.47, 0), (0.20, 0.45, 0), (-0.55, 0.45, 0), (-0.86, 0.50, 0),
                              (-0.90, 0.68, 0), (-0.62, 0.77, 0), (0.00, 0.78, 0), (0.62, 0.74, 0)]), 400)[:, :2]
    return hem(c, 2)


@prop("hem_b", 3.0, 1.2, group=S, pitch=15)
def hem_b():
    """Rolled up."""
    t = np.linspace(0, 1, 300)
    turns = 1.75
    r = 0.10 + (0.475 - 0.10) * t
    a = -math.pi / 2 - 2 * math.pi * turns * (1 - t)
    x0 = -0.98
    roll = np.stack([x0 + r * np.cos(a), 0.625 + r * np.sin(a)], -1)
    tail = smooth_path(np.array([(x0, 0.150, 0), (x0 + 0.42, 0.145, 0), (0.02, 0.20, 0), (0.48, 0.31, 0), (0.90, 0.24, 0), (1.22, 0.15, 0), (1.50, 0.145, 0), (1.72, 0.16, 0)]), 160)[:, :2]
    return hem(np.concatenate([roll, tail[2:]]), 5)
