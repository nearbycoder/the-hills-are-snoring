"""Props that the player touches: buttons, pins, springs, pillows, zips, coffee, loose patches, seams."""
import math

import numpy as np

from mats import *
from registry import prop
from shapes import *

MINT = "#5FE0B0"
MINTY = "#66E9B6"      # albedo that photographs as MINT in this light
PINK = "#FF3D7F"
CREAM = "#FFF2D8"
INDIGO = "#3E3A72"


# ------------------------------------------------------------------------------------------------ buttons

def sewing_button(R, T, rim, dish, mat, hole_r, hole_d, vox=0.011, loc=(0, 0, 0)):
    """Fat round button lying on z = 0. R radius, T thickness, rim: width of the raised rim, dish: depth of the plate."""
    e = T * 0.5
    zd = T - dish
    out = [(0, 0), (R - e, 0)] + arc(R - e, e, e, -80, 90, 24)
    inner = smooth_path(np.array([(R - e * 1.15, T, 0), (R - rim * 0.80, T - dish * 0.12, 0), (R - rim, T - dish * 0.55, 0),
                                  (R - rim * 1.16, zd + dish * 0.06, 0), (R - rim * 1.36, zd - 0.012, 0), (R - rim * 1.6, zd, 0),
                                  (R * 0.35, zd + 0.02, 0), (0, zd + 0.025, 0)]), 60)[:, :2]
    fld = Field2(half_profile(np.concatenate([np.array(out), inner])))

    def f(P):
        d = fld(np.hypot(P[:, 0], P[:, 1]), P[:, 2])
        for sx in (-1, 1):
            for sy in (-1, 1):
                h = np.hypot(P[:, 0] - sx * hole_d, P[:, 1] - sy * hole_d) - hole_r
                d = smax(d, -h, 0.05)
        return d
    b = R + 0.06
    return place(sdf("button", f, (-b, -b, -0.05), (b, b, T + 0.06), vox, mat), loc), zd + 0.02


def button_thread(hole_d, z, r, mat, dive=0.16, loc=(0, 0, 0), fz=None, gap=1.15):
    """Two double strands of thick yarn, crossed, going down into the holes."""
    obs = []
    for k, sx in enumerate((1, -1)):
        a, b = np.array([-sx * hole_d, -hole_d, 0.0]), np.array([sx * hole_d, hole_d, 0.0])
        t = np.linspace(-0.10, 1.10, 60)
        p = a + (b - a) * t[:, None]
        prof = 1 - np.clip(np.abs(2 * t - 1) / 1.2, 0, 1) ** 9
        p[:, 2] = z - dive + (dive + r * 0.9) * prof + k * r * 1.9 * np.exp(-((t - 0.5) / 0.16) ** 2)
        side = np.cross(b - a, (0, 0, 1))
        side /= np.linalg.norm(side)
        for off in (-0.5, 0.5):
            obs.append(yarn("thread", p + side * off * r * 2 * gap + np.array(loc), r, mat, plies=3, pitch=r * 6, phase=k + off))
    if fz:
        for o in obs:
            fuzz(o, fz, n=260, length=r * 0.7, r=0.0020, lay=1.6)
    return obs


def ivory(name="ivory", tint="#F3EADC"):
    """Pale bone. Nearly neutral, so that the shop can tint it blue as well as orange."""
    g = G(name)
    o = g.obj()
    c = np.array(lin(tint))
    swirl = g.noise(0.9, 3, 0.5, g.map(o, (1, 1.8, 3)), 1.2)
    base = g.mix(g.smooth(swirl, 0.35, 0.68), tuple(c * 1.06), tuple(c * np.array([0.94, 0.90, 0.84])))
    nrm = g.bump(g.noise(2.2, 2, 0.4, o), 0.06, 0.06)
    p = g.pbr(Base_Color=base, Roughness=0.30, Coat_Weight=1.0, Coat_Roughness=0.035, Coat_IOR=1.75, Normal=nrm, Coat_Normal=nrm,
              Subsurface_Weight=0.20, Subsurface_Radius=(1, 0.72, 0.5), Subsurface_Scale=0.08, Specular_IOR_Level=0.6)
    return g.finish(p)


def lying(R, pitch, part=0.7):
    """Foot line of a round thing: a little behind its front edge, so that it seems to sink into the soft ground."""
    return -R * DEPTH * math.sin(math.radians(pitch)) * part


DEPTH = 0.72      # buttons are squeezed in depth and seen from higher up: same outline, but you look into the dish


@prop("button", 2.8, 1.1, pitch=23)
def button():
    _, z = sewing_button(1.36, 0.36, 0.27, 0.10, ivory(), 0.185, 0.35)
    th = wool("thread", lin("#4B4583"))
    button_thread(0.35, z, 0.042, th, fz=fibre("f", lin("#6A63A8")))
    group(everything(), scale=(1, DEPTH, 1))
    return {"y_top": z * math.cos(math.radians(23)), "foot": lying(1.36, 23)}


@prop("button_down", 2.9, 0.8, pitch=19)
def button_down():
    _, z = sewing_button(1.40, 0.14, 0.24, 0.045, ivory(), 0.185, 0.36)
    th = wool("thread", lin("#4B4583"))
    button_thread(0.36, z, 0.042, th, dive=0.1, fz=fibre("f", lin("#6A63A8")))
    group(everything(), scale=(1, DEPTH, 1))
    return {"y_top": z * math.cos(math.radians(19)), "foot": lying(1.40, 19)}


@prop("button_alarm", 4.0, 2.2, pitch=25)
def button_alarm():
    red = enamel("red", lin("#D92A1C"), rough=0.06, wobble=0.05, depth=0.15)
    st = steel("chrome", (0.80, 0.81, 0.84), rough=0.10, wobble=0.015)
    # steel foot like the base of an alarm bell: flared, with a thick rolled edge
    prof = [(0.001, 0.0), (1.86, 0.0)] + arc(1.86, 0.095, 0.095, -85, 85, 14) + \
        [tuple(q) for q in smooth_path(np.array([(1.82, 0.185, 0), (1.74, 0.20, 0), (1.66, 0.27, 0), (1.60, 0.40, 0), (1.57, 0.50, 0)]), 24)[:, :2]] + [(0.001, 0.50)]
    lathe("foot", prof, st, seg=256)
    _, z = sewing_button(1.66, 0.80, 0.50, 0.19, red, 0.235, 0.43, vox=0.013, loc=(0, 0, 0.42))
    th = wool("thread", lin("#FBEBD0"))
    button_thread(0.43, z, 0.058, th, dive=0.25, loc=(0, 0, 0.42), fz=fibre("f", lin(CREAM)))
    group(everything(), scale=(1, DEPTH, 1))
    return {"y_top": (z + 0.42) * math.cos(math.radians(25)), "foot": lying(1.95, 25)}


# ------------------------------------------------------------------------------------------------ pins

def pin(x, y, h, lean, r=0.068, br=0.125, bz=None, mats=None, seed=0):
    """A pin standing on its glass head, sharp end up. lean in degrees to the right."""
    n = 60
    t = np.linspace(0, 1, n)
    d = np.array([math.sin(math.radians(lean)), 0.0, math.cos(math.radians(lean))])
    p = np.array([x, y, 0.02]) + d * (t * h)[:, None]
    rr = r * (1 - np.clip(t, 0, 1) ** 2.3) ** 0.95 + 0.0015
    V, Q, uv = tube_data(p, rr, 32, caps=False)
    s = mesh("shaft", V, Q, mat=mats[0], uv=uv, attrs={"tip": np.repeat(t, 33)})
    bz = br * 0.96 if bz is None else bz
    b = lathe("bead", [(br * math.cos(a), br * 0.94 * math.sin(a)) for a in np.linspace(-math.pi / 2 + 1e-3, math.pi / 2 - 1e-3, 48)], mats[1], seg=64)
    place(b, np.array([x, y, 0.0]) + d * bz, (0, lean, 0))
    return [s, b]


def pin_steel():
    """Steel that gets whiter towards the point on the side of the window, and stays dark on the other flank: so the
    point shows against the night as well as against a cream morning."""
    g = G("pin_steel")
    t = g.attr("tip").outputs["Fac"]
    nx = g.n("SeparateXYZ", g.n("NewGeometry").outputs["Normal"]).outputs[0]
    lit = g.sub(1.0, g.smooth(nx, 0.30, 0.66))
    k = g.mul(g.smooth(t, 0.25, 0.90), lit)
    base = g.mix(lit, (0.22, 0.21, 0.34), g.mix(k, (0.55, 0.58, 0.70), (0.98, 0.98, 1.0)))
    p = g.pbr(Base_Color=base, Metallic=1.0, Roughness=0.17, Emission_Color=(0.86, 0.93, 1.0), Emission_Strength=g.mul(k, 0.72))
    return g.finish(p)


PINS = {
    # x, depth, height, lean, bead
    "pins_a": [(-0.370, 0.00, 0.68, -9, 0.100), (-0.125, 0.05, 0.875, -3, 0.108), (0.125, -0.03, 0.72, 5, 0.104), (0.365, 0.04, 0.84, 8, 0.102)],
    "pins_b": [(-0.330, 0.04, 0.85, -8, 0.112), (0.000, -0.03, 0.72, 1, 0.118), (0.330, 0.03, 0.880, 7, 0.112)],
    "pins_c": [(-0.370, 0.03, 0.82, -7, 0.102), (-0.125, -0.04, 0.65, -4, 0.104), (0.115, 0.05, 0.875, 3, 0.108), (0.365, -0.02, 0.71, 10, 0.100)],
}


def pins(which):
    m = (pin_steel(), bead("pink", lin("#FF2C66"), glow=0.22))
    for x, y, h, lean, br in PINS[which]:
        pin(x, y, h, lean, br=br, mats=m)
    return {"foot": 0.0}


for _n in PINS:
    prop(_n, 1.0, 0.95, pitch=6, fit=False, bottom=-0.028, light={"table": 0.12}, args=(_n,), spp=256)(pins)


# ------------------------------------------------------------------------------------------------ bed spring

def cushion(R, H, mat, seam=0.5, gathers=26, tuft=0.0, tuft_r=0.12, seed=1, seg=360, n=120, puff=0.62, loc=(0, 0, 0)):
    """Round stuffed cushion, gathered at its seam; tuft: how deep the middle is pulled in."""
    t = np.linspace(0, 1, n)
    th = np.linspace(0, 2 * math.pi, seg + 1)
    a = (t - 0.5) * math.pi
    r0 = R * np.cos(a) ** puff
    z0 = H * 0.5 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.9
    Rr, Th = np.meshgrid(r0, th, indexing="ij")
    Zz = np.repeat(z0[:, None], seg + 1, 1)
    rng = np.random.default_rng(seed)
    ph = np.cumsum(rng.uniform(0.6, 1.4, gathers))
    ph = ph / ph[-1] * 2 * math.pi
    # every gather is a little valley of its own length
    amp = np.zeros(seg + 1)
    for k in range(gathers):
        dd = np.abs((th - ph[k] + math.pi) % (2 * math.pi) - math.pi)
        w = np.exp(-(dd / (2.2 / gathers)) ** 2)
        s = rng.uniform(0.5, 1.2)
        amp = np.maximum(amp, w * s)
    edge = np.clip(Rr / R, 0, 1) ** 6
    Rr2 = Rr * (1 - 0.035 * amp[None] * edge)
    Zz2 = Zz * (1 - 0.28 * amp[None] * np.clip(Rr / R, 0, 1) ** 3)
    if tuft:
        m = max(5, gathers // 3)
        star = 0.5 + 0.5 * np.cos(Th * m + 0.7 * np.sin(Th * 2 + seed))
        fall = np.exp(-(Rr / tuft_r) ** 1.3)
        Zz2 = Zz2 - np.sign(Zz) * (np.abs(Zz) > 0) * tuft * fall
        Zz2 = Zz2 - np.sign(Zz) * 0.18 * tuft * star * np.exp(-((Rr - tuft_r * 1.3) / (tuft_r * 1.2)) ** 2)
    P = np.stack([Rr2 * np.cos(Th), Rr2 * np.sin(Th), Zz2], -1).reshape(-1, 3)
    P += 0.012 * np.stack([vnoise(P, 3.1, seed + k) for k in range(3)], -1)
    P = P.reshape(n, seg + 1, 3)
    P[:, -1] = P[:, 0]
    uv = np.stack([Rr * np.cos(Th) + np.sign(Zz) * 3, Rr * np.sin(Th)], -1).reshape(-1, 2)
    return place(mesh("cushion", P.reshape(-1, 3), grid_quads(n, seg + 1)[:, ::-1], mat=mat, uv=uv), loc)


def ring_path(R, z=0.0, n=160, wob=0.0, seed=0):
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = R * (1 + wob * vnoise(np.c_[np.cos(th), np.sin(th)] * 1.5, 1, seed))
    return np.stack([r * np.cos(th), r * np.sin(th), np.full(n, z) + wob * 0.6 * vnoise(np.c_[np.cos(th), np.sin(th)] * 2, 1, seed + 5)], -1)


SPRING = dict(z0=0.09, z1=0.60, turns=3.5)


def spring_coil():
    st = steel("spring", (0.70, 0.72, 0.78), rough=0.16, wobble=0.02)
    z0, z1, turns = SPRING["z0"], SPRING["z1"], SPRING["turns"]
    n = 420
    t = np.linspace(0, 1, n)
    # bed springs are waisted
    R = 0.245 + 0.115 * np.abs(2 * t - 1) ** 1.7
    th = 2 * math.pi * turns * t - 0.55 * math.pi
    # the end turns lie flat
    zt = np.interp(t, [0, 0.14, 0.86, 1], [0.0, 0.07, 0.93, 1.0])
    p = np.stack([R * np.cos(th), R * np.sin(th), z0 + (z1 - z0) * zt], -1)
    tube("coil", p, 0.043, st, seg=24)


def spring_base():
    st = steel("cup", (0.62, 0.64, 0.70), rough=0.22, wobble=0.03)
    prof = [(0.001, 0.0), (0.40, 0.0)] + arc(0.405, 0.035, 0.035, -85, 0, 6) + [(0.425, 0.08)] + arc(0.415, 0.115, 0.028, -20, 200, 10) \
        + [(0.375, 0.07), (0.34, 0.055), (0.001, 0.05)]
    lathe("cup", prof, st, seg=160)


def spring_top():
    m = cotton("mint", lin(MINTY), weave=26, bump=0.5, sheen=0.35, sss=0.15)
    cushion(0.455, 0.30, m, gathers=22, tuft=0.07, tuft_r=0.09, puff=0.50, loc=(0, 0, 0.690))
    pip = cotton("piping", lin("#E9FFF4"), weave=40, uv="OBJ")
    tube("pipe", ring_path(0.458, 0.688, wob=0.012, seed=4), 0.026, pip, seg=16, closed=True)
    b = lathe("tuft", [(0.001, 0.0)] + arc(0.055, 0.02, 0.02, -80, 70, 8) + [(0.03, 0.042), (0.001, 0.046)], enamel("tuft", lin("#FFF2D8"), rough=0.15), seg=64)
    place(b, (0, 0, 0.765))
    return {}


def spring(parts):
    for f in parts:
        {"coil": spring_coil, "base": spring_base, "top": spring_top}[f]()
    c = math.cos(math.radians(11))
    return {"foot": -0.42 * math.sin(math.radians(11)) * 0.7, "y_coil_from": SPRING["z0"] * c, "y_coil_to": SPRING["z1"] * c, "y_top": 0.82 * c}


for _n, _p in (("spring", ("base", "coil", "top")), ("spring_base", ("base",)), ("spring_coil", ("coil",)), ("spring_top", ("top",))):
    prop(_n, 1.0, 1.0, pitch=11, fit=False, bottom=-0.108, args=(_p,))(spring)


# ------------------------------------------------------------------------------------------------ pillows

def bag(W, D, cell=0.045, corner=0.10, name="bag", mat=None, wob=0.0, seed=0, uv0=(0, 0)):
    """Two layers of cloth, W x D, sewn together along the edge; lies flat on z = 0. Returns object and the edge's vertex loop."""
    nx, ny = int(round(W / cell)) + 1, int(round(D / cell)) + 1
    x, y = np.linspace(-W / 2, W / 2, nx), np.linspace(-D / 2, D / 2, ny)
    X, Y = np.meshgrid(x, y, indexing="ij")
    rng = np.random.default_rng(seed)
    if corner:
        # round the corners a little by pulling them in
        u, v = X / (W / 2), Y / (D / 2)
        k = corner * np.maximum(0, np.abs(u) ** 10 * np.abs(v) ** 4)
        X, Y = X - np.sign(X) * k, Y - np.sign(Y) * corner * np.abs(v) ** 10 * np.abs(u) ** (4 * W / D)
    top = np.stack([X, Y, np.full_like(X, 0.004) + rng.normal(0, 0.002, X.shape)], -1).reshape(-1, 3)
    bot = top * [1, 1, -1]
    idx = np.arange(nx * ny).reshape(nx, ny)
    edge = np.zeros((nx, ny), bool)
    edge[0] = edge[-1] = True
    edge[:, 0] = edge[:, -1] = True
    top[edge.ravel(), 2] = 0
    # the lower layer shares the edge vertices with the upper one
    low = np.full(nx * ny, -1)
    inner = ~edge.ravel()
    low[inner] = nx * ny + np.arange(inner.sum())
    low[~inner] = np.arange(nx * ny)[~inner]
    V = np.concatenate([top, bot[inner]])
    q = grid_quads(nx, ny)
    Q = np.concatenate([q, low[q][:, ::-1]])
    uv = np.concatenate([top[:, :2], bot[inner][:, :2] + [0, 37.0]]) + np.asarray(uv0)
    ob = mesh(name, V, Q, mat=mat, uv=uv)
    loop = np.concatenate([idx[:-1, 0], idx[-1, :-1], idx[:0:-1, -1], idx[0, :0:-1]])
    return ob, loop


def ticking(main=MINTY, line="#2F6F7E", base="#FFF6E2"):
    b, m, l = lin(base), lin(main), lin(line)
    return stripes([b, l, b, m, b, l, b], [0.085, 0.026, 0.030, 0.118, 0.030, 0.026, 0.085])


def pillow(n):
    W, H = n - 0.07, 0.74
    img, per = ticking()
    m = cotton("ticking", img=img, img_period=(per, 1), weave=26, bump=0.45, sheen=0.2, sss=0.12, wrinkle=0.10)
    ob, loop = bag(W * 1.07, 1.30, mat=m, cell=0.045, corner=0.07, seed=n)
    cloth(ob, frames_=80, pressure=8.0, tension=14, compression=4, shear=3, bending=0.12, mass=0.2, quality=8, air=3, gather=(loop, 0.13))
    me = ob.data
    P, _ = coords(ob)
    # a bolster somebody has been standing on: broad flat back, full shoulders
    zm = np.percentile(np.abs(P[:, 2]), 99.8)
    q = np.clip(np.abs(P[:, 2]) / zm, 0, 1.05)
    P[:, 2] = np.sign(P[:, 2]) * q ** 0.72 * (H / 2) / math.cos(math.radians(10)) * 0.93
    P[:, 0] *= (W / 2 - 0.035) / np.abs(P[:, 0]).max()
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.update()
    subsurf(ob, 2)
    mint = cotton("piping", lin(MINTY), weave=34, uv="OBJ")
    e = resample(P[loop], int(length(P[loop], True) / 0.03), True)
    tube("pipe", e, 0.036, mint, seg=16, closed=True)
    return {"foot": 0.0, "y_top": H / 2}


for _k in (2, 3, 4, 5):
    prop("pillow_%d" % _k, _k, 0.8, pitch=10, anchor="center", pivot=(0.5, 0.0), args=(_k,), light={"ground_z": -0.46})(pillow)


# ------------------------------------------------------------------------------------------------ zips

TEETH = 3       # per side and tile


def zip_tooth(side, mat):
    """One chunky tooth; side -1 grows out of the left tape."""
    s = -side
    h = 0.5 / TEETH * 0.5 * 0.97

    def f(P):
        Q = np.stack([P[:, 0] * s, P[:, 1], P[:, 2]], -1)
        d = sd_box(Q, (-0.060, 0, 0), (0.150, 0.080, h * 0.97), 0.034)
        d = smin(d, sd_ellipsoid(Q, (0.066, -0.008, 0), (0.088, 0.100, h * 1.02)), 0.02)
        d = smin(d, sd_box(Q, (-0.180, 0, 0), (0.050, 0.108, h), 0.040), 0.015)
        # dimple in the head
        return smax(d, -sd_ellipsoid(Q, (0.062, -0.098, 0), (0.030, 0.030, h * 0.42)), 0.015)
    return sdf("tooth", f, (-0.27, -0.14, -0.12), (0.27, 0.14, 0.12), 0.006, mat)


def zip_tape(side, cloth_m, thread, cord_m):
    """Woven tape with a turned, stitched outer edge and a cord along the teeth. Several tiles long, repeats every tile."""
    nz, nx = 5 * 64 + 1, 40
    z = np.linspace(-2, 3, nz)
    u = np.linspace(0, 1, nx)
    x = side * (0.008 + u * 0.468)
    # the tape bulges a little and rolls over at the outer edge
    Z, U = np.meshgrid(z, u, indexing="ij")
    X = np.repeat(x[None], nz, 0)
    w = 2 * math.pi
    Y = -0.035 * np.sin(np.pi * np.clip(U * 1.05, 0, 1)) ** 0.6 - 0.02 * np.exp(-((U - 0.86) / 0.10) ** 2)
    Y += 0.010 * np.cos(w * Z * TEETH) * np.exp(-U * 5) + 0.006 * np.sin(w * Z * 2 + 3 * U) * np.sin(np.pi * U)
    Y += 0.10 * np.clip((U - 0.95) / 0.05, 0, 1) ** 2
    ob = mesh("tape", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(nz, nx), mat=cloth_m, uv=np.stack([X, Z], -1).reshape(-1, 2))
    mod(ob, "SOLIDIFY", thickness=0.03, offset=-1 if side > 0 else 1)
    s = Soup()
    n = 4
    for k in range(-2 * n, 3 * n):
        a = (k + 0.18) / n
        b = (k + 0.80) / n
        xs = side * 0.392
        s.tube(stitch_path((xs, -0.048, a), (xs, -0.048, b), (0, -1, 0), 0.018, lift=0.9), 0.018, 10)
    st = s.done("stitches", thread)
    zz = np.linspace(-2, 3, 5 * 60 + 1)
    yarn("cord", np.stack([np.full_like(zz, side * 0.232), np.full_like(zz, -0.035), zz], -1), 0.026, cord_m, plies=2, pitch=1 / 6, seg=12)
    return [ob, st]


def zipper(sides):
    cl = cotton("tape", lin(MINTY), weave=24, bump=0.7, sheen=0.3, sss=0.12)
    th = wool("stitch", lin("#EFFFF6"), rnd=False)
    cord = wool("cord", lin("#3DB58C"), rnd=False)
    st = steel("teeth", (0.80, 0.82, 0.88), rough=0.22, wobble=0.0)
    for side in sides:
        zip_tape(side, cl, th, cord)
        t = zip_tooth(side, st)
        off = 0.25 if side < 0 else 0.75
        copies(t, [(0, -0.050, (k + off) / TEETH) for k in range(-2 * TEETH, 3 * TEETH)])
    return {}


for _n, _s in (("zip_closed", (-1, 1)), ("zip_open_l", (-1,)), ("zip_open_r", (1,))):
    prop(_n, 1.0, 1.0, pitch=0, fit=False, bottom=0.0, tiles=(True, False), loop="z", light={"ground": False, "front": 0.9}, pivot=(0.5, 0.0), args=(_s,),
         note={"tiles_y": True})(zipper)


@prop("pull", 1.0, 1.2, pitch=4, anchor="center", pivot=(0.5, 0.0), light={"ground": False, "front": 0.7})
def pull():
    st = steel("slider", (0.76, 0.78, 0.84), rough=0.13, wobble=0.02)
    mint = enamel("mint", lin("#6BE8BC"), rough=0.05, wobble=0.04, depth=0.08)
    # tab: a long chubby drop with a slot in its foot, like every zip pull you ever held
    pts = []
    for a in np.linspace(0, 2 * math.pi, 160, endpoint=False):
        x, y = math.sin(a), math.cos(a)
        w = 0.325 - 0.125 * max(0, y * 1.1 + 0.1) ** 1.3
        pts.append((w * np.sign(x) * abs(x) ** 0.78, 0.43 * np.sign(y) * abs(y) ** 0.84))
    F = Field2(np.array(pts), step=0.004)

    def holes(x, z, g):
        a = np.hypot(x, z - 0.285) - 0.080
        b = np.hypot(np.maximum(np.abs(x) - 0.075, 0), z + 0.215) - 0.068
        return np.minimum(a, b) - g

    def frame(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        q = F(x, z)
        d = extrude(smax(q - 0.045, -holes(x, z, 0.0), 0.02), y, 0.085, 0.06)
        rec = np.maximum(smax(q + 0.020, -holes(x, z, 0.030), 0.01), y + 0.050)
        return smax(d, -rec, 0.02)

    def tab(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        q = F(x, z)
        e = smax(q + 0.014, -holes(x, z, 0.026), 0.03)
        dome = np.abs(y) - (0.060 + 0.135 * np.clip(-e / 0.20, 0, 1) ** 0.55)
        return smax(e, dome, 0.035)
    b = (0.46, 0.24, 0.54)
    o1 = sdf("frame", frame, [-i for i in b], b, 0.006, st)
    o2 = sdf("tab", tab, [-i for i in b], b, 0.006, mint)
    group([o1, o2], loc=(0.0, -0.03, -0.16), rot=(-7, 0, 5))
    th = np.linspace(0, 2 * math.pi, 90, endpoint=False)
    r = np.stack([0.02 + 0.100 * np.sin(th), -0.05 + 0.10 * np.cos(th + 0.4), 0.245 + 0.125 * np.cos(th)], -1)
    tube("ring", r, 0.034, st, seg=20, closed=True)

    # slider: shield with two shoulders, narrow below, a bridge on top that holds the ring
    sh = smooth_path(np.array([(0, -0.17, 0), (0.12, -0.165, 0), (0.185, -0.10, 0), (0.235, 0.03, 0), (0.27, 0.13, 0), (0.22, 0.185, 0), (0.12, 0.165, 0), (0, 0.115, 0),
                               (-0.12, 0.165, 0), (-0.22, 0.185, 0), (-0.27, 0.13, 0), (-0.235, 0.03, 0), (-0.185, -0.10, 0), (-0.12, -0.165, 0)]), 140, True)[:, :2]
    S = Field2(sh, step=0.004)

    def body(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2] - 0.40
        d = extrude(S(x, z) - 0.01, y, 0.085, 0.055)
        br = np.abs(np.hypot((y + 0.075) * 0.9, (z + 0.005)) - 0.100) - 0.030
        br = smax(br, np.abs(x) - 0.058, 0.02)
        return smin(d, br, 0.03)
    sdf("body", body, (-0.36, -0.30, 0.15), (0.36, 0.16, 0.66), 0.006, st)
    return {"foot": 0.0}


# ------------------------------------------------------------------------------------------------ coffee

@prop("cup", 1.1, 1.0, pitch=29)
def cup():
    body = enamel("cup", lin("#FFF6E4"), rough=0.07, wobble=0.05, depth=0.04, sss=0.15)
    mint = enamel("rim", lin("#6BE8BC"), rough=0.07, wobble=0.04)
    R, H = 0.44, 0.63
    out = smooth_path(np.array([(0.22, 0.0, 0), (0.255, 0.012, 0), (0.262, 0.05, 0), (0.30, 0.085, 0), (0.385, 0.20, 0), (0.425, 0.40, 0), (R, H - 0.03, 0)]), 60)[:, :2]
    lip = arc(R - 0.030, H - 0.02, 0.034, 0, 180, 14)
    inn = smooth_path(np.array([(R - 0.066, H - 0.05, 0), (R - 0.09, 0.40, 0), (0.30, 0.17, 0), (0.18, 0.10, 0), (0.001, 0.09, 0)]), 40)[:, :2]
    lathe("cup", [(0.001, 0.0)] + [tuple(q) for q in out] + lip + [tuple(q) for q in inn], body, seg=200)
    # mint: lip and a band
    tube("lip", ring_path(R - 0.028, H - 0.012, 200), 0.040, mint, seg=24, closed=True)
    z = np.linspace(0.36, 0.45, 12)
    band = [(np.interp(q, out[:, 1], out[:, 0]) + 0.006 * math.sin(math.pi * (q - 0.36) / 0.09) ** 0.5, q) for q in z]
    lathe("band", band, mint, seg=200)
    # handle: an ear
    a = np.radians(np.linspace(112, -100, 60))
    p = np.stack([0.40 + 0.185 * np.cos(a) * (1 + 0.0 * a), np.zeros(60), 0.375 + 0.185 * np.sin(a)], -1)
    tube("handle", p, 0.048, body, seg=24)
    # coffee, with a thin brown edge
    g = G("coffee")
    rr = g.n("VectorMath", g.obj(), props={"operation": "LENGTH"}).outputs["Value"]
    edge = g.smooth(rr, 0.285, 0.365)
    base = g.mix(edge, (0.010, 0.0045, 0.0025), (0.20, 0.075, 0.022))
    nrm = g.bump(g.noise(3.0, 1, 0.4), 0.10, 0.05)
    cm = g.finish(g.pbr(Base_Color=base, Roughness=0.12, Specular_IOR_Level=0.5, Normal=nrm))
    zc = 0.565
    lathe("coffee", [(0.001, 0.0)] + [(r, 0.0) for r in np.linspace(0.02, 0.36, 30)] + [(0.372, 0.008), (0.39, 0.02)], cm, seg=160).location = (0, 0, zc)
    group(everything(), scale=(1, 0.86, 1))
    return {"foot": -0.24 * 0.86 * math.sin(math.radians(29)) * 0.7, "foot_x": 0.0}


@prop("bean", 0.4, 0.4, pitch=0, anchor="center", pivot=(0.5, 0.5), spp=256, light={"ground": False, "front": 0.4})
def bean():
    def f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        d = sd_ellipsoid(P, (0, 0, 0), (0.50, 0.26, 0.35))
        c = 0.055 * np.sin(x * 5.2)
        gr = np.hypot(z - c, (y + 0.26) * 0.55) - 0.050
        return smax(d, -gr, 0.06)
    g = G("bean")
    n = g.noise(5, 4, 0.6)
    y = g.n("SeparateXYZ", g.obj()).outputs[1]
    base = g.mix(n, (0.16, 0.055, 0.022), (0.075, 0.026, 0.012))
    p = g.pbr(Base_Color=base, Roughness=0.35, Coat_Weight=0.8, Coat_Roughness=0.10, Normal=g.bump(g.noise(9, 3, 0.6), 0.15, 0.04))
    o = sdf("bean", f, (-0.6, -0.4, -0.45), (0.6, 0.4, 0.45), 0.01, g.finish(p))
    place(o, rot=(12, -34, 0))


# ------------------------------------------------------------------------------------------------ the loose patch and the seam

def gingham(a, b, cell=0.13, n=64):
    a, b = np.array(lin(a)), np.array(lin(b))
    t = (np.arange(2 * n) // n).astype(float)
    U, V = np.meshgrid(t, t)
    k = (U + V) / 2
    img = a * (1 - k[..., None]) + b * k[..., None]
    return img, 2 * cell


def safety_pin(L, mat, cap, r=0.022, open_=0.0):
    """Closed safety pin along x, centred, cap on the right."""
    h = L * 0.135
    p = [(L * 0.40, 0, -h), (0, 0, -h * 1.05), (-L * 0.36, 0, -h), (-L * 0.47, 0, -h * 0.75), (-L * 0.50, 0, 0), (-L * 0.47, 0, h * 0.75), (-L * 0.36, 0, h), (0, 0, h * 1.02), (L * 0.40, 0, h * 0.9)]
    obs = [tube("wire", smooth_path(np.array(p), 140), r, mat, seg=16)]
    # the coil at the bend
    th = np.linspace(0, 4 * math.pi, 80)
    c = np.stack([-L * 0.44 + h * 0.42 * np.cos(th), -r * 1.2 + th / (4 * math.pi) * r * 2.4 - r * 1.2, h * 0.42 * np.sin(th)], -1)
    obs.append(tube("coil", c, r * 0.9, mat, seg=12))

    def f(P):
        d = sd_ellipsoid(P, (L * 0.40, 0, 0), (L * 0.125, r * 2.6, h * 1.45))
        return smax(d, -(P[:, 0] - L * 0.305), 0.02)
    obs.append(sdf("cap", f, (L * 0.2, -r * 4, -h * 2), (L * 0.6, r * 4, h * 2), 0.005, cap))
    return obs


@prop("loose", 1.0, 0.7, pitch=0, fit=False, bottom=-0.70, pivot=(0.5, 0.0), tiles=(False, True), light={"ground": False, "front": 0.9}, note={"tiles_x": True})
def loose():
    rng = np.random.default_rng(5)
    img, per = gingham("#FFF8EA", "#6E8AD0", cell=0.15)
    m = cotton("patch", img=img, img_period=(per, per), weave=26, bump=0.35, sheen=0.25, sss=0.15, wrinkle=0.05, mottled=0.04)
    W, H = 0.955, 0.56
    nx, nz = 150, 100
    u, v = np.linspace(-0.5, 0.5, nx), np.linspace(0, 1, nz)
    U, V_ = np.meshgrid(u, v, indexing="ij")
    top = -0.040 + 0.012 * np.sin(U * 9) + 0.01 * np.sin(U * 23 + 1)
    side = 1 + 0.012 * np.sin(V_ * 9 + np.sign(U) * 1.3) * np.abs(2 * U) ** 3
    X = U * W * side + 0.006 * np.sin(V_ * 3.1) * V_
    Z = top - V_ * (H + 0.03 * np.sin(U * 7 + 0.6) + 0.03 * np.sin(U * 17 + 2))
    # cloth is held by the pin: folds run away from it
    px, pz = 0.0, -0.17
    r = np.hypot(X - px, (Z - pz) * 1.3)
    an = np.arctan2(Z - pz, X - px)
    Y = -0.05 * np.sin(np.pi * np.clip(V_ * 1.02, 0, 1)) ** 0.7 * np.cos(np.pi * U) ** 0.5
    Y += 0.020 * np.cos(an * 6 + 0.8) * np.exp(-((r - 0.20) / 0.17) ** 2)
    Y += 0.010 * fbm(np.stack([X.ravel(), Z.ravel()], -1), 4.5, 3).reshape(X.shape)
    Y += 0.07 * np.clip((V_ - 0.80) / 0.2, 0, 1) ** 2 * np.sin(U * 6.5 + 0.8)
    P = np.stack([X, Y, Z], -1)
    ob = mesh("patch", P.reshape(-1, 3), grid_quads(nx, nz)[:, ::-1], mat=m, uv=np.stack([U * W * 1.02 + 0.02, -V_ * H], -1).reshape(-1, 2))
    mod(ob, "SOLIDIFY", thickness=0.028, offset=0)
    # frayed edges: loose threads all round
    s = Soup()
    edges = [(P[:, 0], (0, 0, 1), 0.020, 0.030), (P[:, -1], (0, 0, -1), 0.055, 0.075), (P[0], (-1, 0, 0), 0.022, 0.034), (P[-1], (1, 0, 0), 0.022, 0.034)]
    for e, d, l0, l1 in edges:
        e = resample(e, int(length(e) / 0.0135))
        d = np.array(d, float)
        for q in e:
            l = rng.uniform(l0, l1) * (1.5 if rng.random() < 0.06 and d[2] < 0 else 1)
            t = np.linspace(0, 1, 7)[:, None]
            bend = rng.normal(0, 0.25, 3) * l
            p = q - d * 0.02 + (d * (l + 0.02)) * t + bend * t ** 2 + rng.normal(0, 0.004, 3)
            s.tube(p, 0.0052 * (1 - 0.35 * t[:, 0]), 6, attr=rng.uniform(-0.25, 0.1), caps=False)
    s.done("fray", wool("fray", lin("#FFF3DE"), var=0.06))
    # torn running stitch along the top, one end hanging out
    th = wool("thread", lin("#FFF6E4"), rnd=False)
    s = Soup()
    for x in (-0.37, -0.25, 0.25, 0.37):
        yy = np.interp(x + 0.05, X[:, 12], Y[:, 12])
        s.tube(stitch_path((x - 0.042, yy - 0.016, -0.115), (x + 0.042, yy - 0.016, -0.112 + 0.01 * math.sin(x * 30)), (0, -1, 0), 0.017), 0.017, 10)
    s.done("stitch", th)
    st = steel("pin", (0.74, 0.76, 0.82), rough=0.14, wobble=0.0)
    group(safety_pin(0.66, st, st, r=0.026), loc=(0.0, -0.105, -0.235), rot=(0, -9, 0))
    return {"foot": 0.0, "y_top": -0.035}


@prop("xstitch", 1.0, 1.0, pitch=0, anchor="center", pivot=(0.5, 0.0), light={"ground": False, "front": 0.5})
def xstitch():
    m = wool("yarn", lin("#FFF1D4"), var=0.07, bump=0.5, sss=0.18)
    fz = fibre("f", lin("#FFF4DC"))
    for k, s in enumerate((-1, 1)):
        t = np.linspace(0, 1, 90)
        a, b = np.array([-0.40 * s, 0, -0.40]), np.array([0.40 * s, 0, 0.40])
        p = a + (b - a) * t[:, None]
        lift = np.sin(np.pi * t) ** 0.5 * 0.10 + (0.17 * np.exp(-((t - 0.5) / 0.17) ** 2) if k else 0)
        p[:, 1] = 0.16 - lift
        p[:, 2] -= 0.02 * np.sin(np.pi * t)
        o = yarn("strand", p, 0.118, m, plies=3, pitch=0.52, seg=20, phase=0.6 * k)
        fuzz(o, fz, n=2600, length=0.045, r=0.0021, lay=0.9)
    return {}
