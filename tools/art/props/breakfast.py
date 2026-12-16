"""Breakfast for the dream: the same studio, a little glossier and more colourful. No mint, no hot pink, no gold."""
import math

import bpy
import numpy as np

from mats import *
from play import gingham, ring_path
from registry import prop
from shapes import *

B = "breakfast"
TONE = {"sat": 1.14}
GLAZE, DECOR, DEEP = "#FFF4E0", "#3F62B5", "#27407F"


# ------------------------------------------------------------------------------------------------ bread

def toast_outline(W, D):
    """Slice seen from above; the top of the loaf (two soft bumps) points to the right."""
    w, d = W / 2, D / 2
    p = [(-w, -d * 0.84), (-w * 0.96, -d * 0.96), (-w * 0.80, -d), (w * 0.30, -d * 0.97), (w * 0.52, -d * 1.02), (w * 0.82, -d * 1.0), (w * 0.99, -d * 0.66), (w * 0.985, -d * 0.28), (w * 0.95, 0),
         (w * 0.985, d * 0.28), (w * 0.99, d * 0.66), (w * 0.82, d * 1.0), (w * 0.52, d * 1.02), (w * 0.30, d * 0.97), (-w * 0.80, d), (-w * 0.96, d * 0.96), (-w, d * 0.84), (-w * 1.01, 0)]
    return smooth_path(np.c_[np.array(p), np.zeros(len(p))], 300, True)[:, :2]


def toast_slice(W, D, T, seed, loc=(0, 0, 0), rot=(0, 0, 0), done=0.5):
    """One thick slice. done: how long it was in the toaster."""
    F = Field2(toast_outline(W, D), step=0.01)

    def pores(P):
        q = P * [1, 1, 1.6]
        a = vnoise(q, 9.0, seed)
        b = vnoise(q, 19.0, seed + 3)
        return np.clip(a - 0.28, 0, 1) * 1.1 + np.clip(b - 0.35, 0, 1) * 0.7

    def f(P):
        d2 = F(P[:, 0], P[:, 1]) + 0.012 * vnoise(P[:, :2], 2.2, seed)
        z = P[:, 2] - T / 2
        d = extrude(d2, z, T / 2, 0.055)
        # the crumb sinks a little inside the crust
        inside = np.clip(-(d2 + 0.085) / 0.06, 0, 1)
        d = np.maximum(d, np.where(d2 < -0.04, np.abs(z) - T / 2 + 0.030 * inside + 0.020 * vnoise(P, 1.6, seed + 8) * inside, -1))
        near = np.abs(d) < 0.08
        e = np.zeros(len(P))
        if near.any():
            e[near] = pores(P[near].astype(float)) * (0.055 * inside[near] + 0.006)
        return d + e

    def col(P):
        d2 = F(P[:, 0].astype(np.float32), P[:, 1].astype(np.float32))
        z = P[:, 2] / T
        n = fbm(P, 1.5, seed + 5, 4)
        n2 = fbm(P, 7.0, seed + 6, 3)
        crumb = mixrows("#F6D9A0", "#D9954C", np.clip(done + 0.55 * n + 0.22 * n2, 0, 1))
        crumb = mixr(crumb, np.array(lin("#A8622B")), np.clip((d2 + 0.26) / 0.20, 0, 1) * 0.75 + np.clip(n2 * 0.5 - 0.05, 0, 1) * 0.6)
        crumb = mixr(crumb, np.array(lin("#FBE8C2")), np.clip(pores(P) * 2.2, 0, 1) * 0.55)
        # crust: light where the loaf has torn open on the way up, dark along the two cut edges that touched the toaster
        edge = np.abs(2 * z - 1) ** 2.2
        crust = mixrows("#D9A268", "#9A5B2E", np.clip(0.16 + 0.55 * n + 0.30 * n2 + 0.62 * edge, 0, 1))
        crust = mixr(crust, np.array(lin("#F0CB94")), np.clip(fbm(P * [1.0, 1.0, 5.0], 2.2, seed + 9, 3) * 1.6 - 0.30, 0, 1) * (1 - edge) * 0.75)
        k = np.clip((d2 + 0.085) / 0.030, 0, 1)
        return mixr(crumb, crust, k)
    e = 0.12
    g = G("bread")
    c = g.attr("col").outputs["Color"]
    nrm = g.bump(g.noise(34, 4, 0.7), 0.5, 0.02)
    m = g.finish(g.pbr(Base_Color=c, Roughness=0.78, Normal=nrm, Specular_IOR_Level=0.3, Coat_Weight=0.15, Coat_Roughness=0.35,
                       Subsurface_Weight=0.18, Subsurface_Radius=(1, 0.55, 0.28), Subsurface_Scale=0.08))
    o = sdf("slice", f, (-W / 2 - e, -D / 2 - e, -0.06), (W / 2 + e, D / 2 + e, T + 0.06), 0.016, m)
    paint(o, col)
    return place(o, loc, rot)


def mixr(a, b, k):
    k = np.clip(np.asarray(k), 0, 1)[:, None]
    return a * (1 - k) + b * k


def mixrows(a, b, k):
    k = np.clip(np.asarray(k), 0, 1)[:, None]
    return np.array(lin(a)) * (1 - k) + np.array(lin(b)) * k


def butter_mat():
    g = G("butter")
    n = g.noise(2.5, 3, 0.5)
    base = g.mix(n, lin("#FFEBB0"), lin("#FFDD98"))
    return g.finish(g.pbr(Base_Color=base, Roughness=0.35, Coat_Weight=0.5, Coat_Roughness=0.15, Normal=g.bump(g.noise(5, 3, 0.5), 0.12, 0.05),
                          Subsurface_Weight=0.5, Subsurface_Radius=(1, 0.8, 0.35), Subsurface_Scale=0.15))


def butter_pat(s, m, loc, rot=(0, 0, 0), melt=0.0):
    def f(P):
        z = P[:, 2]
        d = sd_box(P, (0, 0, s * 0.17), (s * 0.5, s * 0.5, s * 0.17), s * 0.07)
        if melt:
            r = np.hypot(P[:, 0], P[:, 1])
            a = np.arctan2(P[:, 1], P[:, 0])
            R = s * melt * (1 + 0.13 * np.sin(3 * a + 1) + 0.08 * np.sin(5 * a))
            q = np.hypot(np.maximum(r - R, 0), z * 1.0) - s * 0.055
            d = smin(d, q, s * 0.14)
        return smax(d, -z, 0.01)
    e = s * max(0.6, melt * 1.4 + 0.15)
    return place(sdf("pat", f, (-e, -e, -0.02), (e, e, s * 0.5), s / 45, m), loc, rot)


@prop("toast", 4.0, 0.8, group=B, pitch=12, tone={"sat": 1.08})
def toast():
    toast_slice(3.92, 1.92, 0.40, 3)
    return {"foot": -0.96 * math.sin(math.radians(12)) * 0.8, "y_top": 0.38 * math.cos(math.radians(12))}


@prop("toast_stack", 4.0, 2.0, group=B, pitch=14, tone={"sat": 1.08})
def toast_stack():
    z = 0
    for dx, dy, r, s, dn in ((0.0, 0.0, 1.5, 3, 0.55), (0.10, -0.06, -2.5, 7, 0.35), (-0.10, 0.04, 2.5, 11, 0.65)):
        toast_slice(3.62, 2.0, 0.44, s, (dx, dy, z), (0, 0, r), dn)
        z += 0.425
    butter_pat(0.56, butter_mat(), (0.06, -0.25, z + 0.0), (0, 0, 24), melt=1.05)
    return {"foot": -1.0 * math.sin(math.radians(14)) * 0.8, "y_top": z * math.cos(math.radians(14))}


# ------------------------------------------------------------------------------------------------ porcelain with painted dots

def dots_tex(nx, ny, r=0.30, res=96):
    """Peacock-eye pattern: big dots with a ring of little ones, as on country pottery. Returns linear rgb, one repeat = nx x ny dots."""
    w, h = nx * res, ny * res
    X, Y = np.meshgrid((np.arange(w) + 0.5) / res, (np.arange(h) + 0.5) / res)
    img = np.ones((h, w, 3)) * np.array(lin(GLAZE))
    row = np.floor(Y)
    u, v = (X + 0.5 * (row % 2)) % 1 - 0.5, Y % 1 - 0.5
    d = np.hypot(u, v)

    def over(m, c):
        img[:] = img * (1 - m[..., None]) + np.array(lin(c)) * m[..., None]
    aa = lambda q: np.clip(0.5 - q * res * 0.7, 0, 1)
    over(aa(d - r), DECOR)
    over(aa(d - r * 0.40), GLAZE)
    over(aa(d - r * 0.20), "#C05A3C")
    # tiny dots between the big ones
    over(aa(np.hypot(((X + 0.5 * (row % 2) + 0.5) % 1) - 0.5, v) - 0.055), DEEP)
    return img


def porcelain(name="porcelain", img=None, rep=(1, 1), col=GLAZE, rough=0.06, attr=None):
    g = G(name)
    if img is not None:
        base = g.image(img, name + "_img", g.map(g.uv(), (rep[0], rep[1], 1)))
    else:
        base = g.n("RGB").outputs[0]
        base.default_value = (*lin(col), 1)
    base = g.mix(g.mul(g.noise(1.6, 2, 0.5), 0.10), base, (0.80, 0.74, 0.70), "MULTIPLY")
    nrm = g.bump(g.noise(2.6, 2, 0.45), 0.05, 0.06)
    return g.finish(g.pbr(Base_Color=base, Roughness=0.30, Coat_Weight=1.0, Coat_Roughness=rough * 0.5, Coat_IOR=1.6, Normal=nrm, Coat_Normal=nrm,
                          Subsurface_Weight=0.12, Subsurface_Radius=(1, 0.8, 0.65), Subsurface_Scale=0.06))


def blue_glaze(name="blueglaze", col=DECOR):
    return enamel(name, lin(col), rough=0.06, wobble=0.04, depth=0.14)


def vessel(outer, wall, mat, inner_mat=None, seg=220, uv=(1, 1), n=90, lip=None):
    """Open pot: outer profile [(r, z)...] from the foot to the lip; the inside follows at distance `wall`. Returns both halves."""
    o = smooth_path(np.c_[np.array(outer, float), np.zeros(len(outer))], n)[:, :2]
    T = np.gradient(o, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    inn = o + np.stack([-T[:, 1], T[:, 0]], -1) * wall
    inn = inn[(inn[:, 0] > 0.02) & (inn[:, 1] > o[0, 1] + wall)]
    c = (o[-1] + inn[-1]) / 2
    r = np.linalg.norm(o[-1] - inn[-1]) / 2
    a0 = math.atan2(o[-1, 1] - c[1], o[-1, 0] - c[0])
    lp = [(c[0] + r * math.cos(a0 + t), c[1] + r * math.sin(a0 + t)) for t in np.linspace(0, math.pi, 12)[1:-1]]
    obs = [lathe("outer", np.concatenate([[(0.001, o[0, 1])], o]), mat, seg=seg, uv=uv)]
    obs.append(lathe("inner", np.concatenate([o[-1:], np.array(lp), inn[::-1], [(0.001, inn[0, 1])]]), inner_mat or mat, seg=seg))
    return obs


def liquid(r, z, mat, loc=(0, 0, 0)):
    """Flat surface with a small meniscus."""
    o = lathe("liquid", [(0.001, 0.0)] + [(q, 0.0) for q in np.linspace(0.02, r - 0.03, 24)] + [(r - 0.012, 0.006), (r + 0.004, 0.022)], mat, seg=160)
    return place(o, (loc[0], loc[1], loc[2] + z))


@prop("teacup", 2.4, 1.6, group=B, pitch=20, tone=TONE)
def teacup():
    p = porcelain("cupdots", dots_tex(2, 2), (7, 2.2))
    plain, blue = porcelain("plain"), blue_glaze()
    # saucer
    sc = smooth_path(np.array([(0.001, 0.05, 0), (0.46, 0.05, 0), (0.56, 0.06, 0), (0.80, 0.12, 0), (1.06, 0.22, 0), (1.14, 0.27, 0)]), 80)[:, :2]
    lathe("saucer", np.concatenate([[(0.40, 0.0), (0.46, 0.0), (0.50, 0.03)], [(1.12, 0.22)], arc(1.135, 0.250, 0.028, -60, 100, 8), sc[::-1]]), porcelain("sd", dots_tex(2, 2), (7, 1.6)), seg=220)
    tube("sline", ring_path(1.135, 0.252, 220), 0.030, blue, seg=16, closed=True)
    z0 = 0.10
    obs = vessel([(0.30, 0.0), (0.34, 0.02), (0.35, 0.07), (0.46, 0.16), (0.62, 0.34), (0.70, 0.58), (0.74, 0.86)], 0.045, p, plain, uv=(1, 1))
    for q in obs:
        place(q, (0, 0, z0))
    tube("lip", ring_path(0.718, z0 + 0.872, 220), 0.034, blue, seg=20, closed=True)
    tube("foot", ring_path(0.33, z0 + 0.02, 160), 0.030, blue, seg=16, closed=True)
    # handle
    a = np.radians(np.linspace(118, -112, 60))
    h = np.stack([0.80 + 0.235 * np.cos(a), np.zeros(60), z0 + 0.50 + 0.245 * np.sin(a)], -1)
    h[:, 0] -= 0.10 * np.clip((a < -1.2) * (-a - 1.2), 0, 1)
    tube("handle", h, 0.055, blue, seg=24)
    g = G("tea")
    rr = g.n("VectorMath", g.obj(), props={"operation": "LENGTH"}).outputs["Value"]
    base = g.mix(g.smooth(rr, 0.35, 0.66), lin("#8A3D12"), lin("#D07A2C"))
    tm = g.finish(g.pbr(Base_Color=base, Roughness=0.06, Specular_IOR_Level=0.5, Normal=g.bump(g.noise(3, 1), 0.08, 0.05)))
    liquid(0.69, z0 + 0.74, tm)
    # tea bag: string over the lip with a paper label
    st = wool("string", lin("#FFF6E6"), rnd=False)
    s = smooth_path(np.array([(-0.30, -0.10, z0 + 0.74), (-0.38, -0.46, z0 + 0.80), (-0.42, -0.61, z0 + 0.905), (-0.46, -0.66, z0 + 0.80), (-0.50, -0.67, z0 + 0.58), (-0.53, -0.70, z0 + 0.44)]), 80)
    yarn("string", s, 0.013, st, plies=2, pitch=0.07, seg=6)
    lb = sdf("label", lambda P: sd_box(P, (0, 0, 0), (0.115, 0.010, 0.135), 0.008), (-0.16, -0.04, -0.18), (0.16, 0.04, 0.18), 0.006, paper("lab", lin("#E9785A")))
    place(lb, (-0.545, -0.74, z0 + 0.31), (14, 8, -22))
    group(everything(), scale=(1, 0.80, 1))
    return {"foot": -0.5 * 0.8 * math.sin(math.radians(20)) * 0.9, "foot_x": 0.0}


@prop("teapot", 4.0, 3.0, group=B, pitch=12, tone=TONE)
def teapot():
    """Round as a hen. Body, spout and handle flow into each other."""
    R, zc, sq = 1.14, 1.10, 0.88

    def body_d(P):
        q = P - np.array([0, 0, zc], np.float32)
        return sd_ellipsoid(q, (0, 0, 0), (R, R, R * sq))
    sp = smooth_path(np.array([(0.80, 0, 0.72), (1.18, 0, 0.92), (1.42, 0, 1.28), (1.56, 0, 1.64), (1.74, 0, 1.86)]), 40)
    sr = np.interp(np.linspace(0, 1, 40), [0, 0.35, 0.8, 1], [0.36, 0.25, 0.155, 0.165])
    hp = smooth_path(np.array([(-0.92, 0, 1.62), (-1.20, 0, 1.90), (-1.58, 0, 1.86), (-1.76, 0, 1.50), (-1.64, 0, 1.06), (-1.30, 0, 0.72), (-1.00, 0, 0.66)]), 50)

    def chain(P, p, r):
        d = np.full(len(P), 1e9, np.float32)
        r = np.broadcast_to(r, (len(p),))
        for i in range(len(p) - 1):
            d = np.minimum(d, sd_capsule(P, p[i], p[i + 1], r[i], r[i + 1]))
        return d

    def pot(P):
        d = body_d(P)
        s = chain(P, sp, sr)
        d = smin(d, s, 0.16)
        # mouth of the spout
        tip, dr = sp[-1], sp[-1] - sp[-4]
        dr = dr / np.linalg.norm(dr)
        up = np.array([-0.35, 0, 0.94])
        cut = (P - (tip - dr * 0.02)) @ up
        d = smax(d, np.where(np.linalg.norm(P - tip, axis=-1) < 0.45, cut, -1.0), 0.03)
        d = smax(d, -sd_capsule(P, tip - dr * 0.35, tip + dr * 0.3, 0.085, 0.115), 0.03)
        # foot and opening
        d = smin(d, sd_cyl(P, (0, 0, 0.12), 0.66, 0.10, 0.05), 0.10)
        return smax(d, -sd_cyl(P, (0, 0, 2.2), 0.55, 0.22, 0.02), 0.03)

    k = 15
    band, along = sp[k], (sp[k + 1] - sp[k - 1]) / np.linalg.norm(sp[k + 1] - sp[k - 1])

    def uvs(P):
        a = np.arctan2(P[:, 0], -P[:, 1]) / (2 * math.pi)
        uv = np.stack([a + 0.5, P[:, 2] / 2.2], -1)
        # beyond the band every point looks at the same bit of plain glaze
        out = ((P - band) @ along > 0) & (P[:, 0] > 1.0)
        uv[out] = (0.25 / 14, 0.0)
        return uv
    dm = porcelain("potdots", dots_tex(2, 2), (7, 3.6))
    blue = blue_glaze()
    sdf("pot", pot, (-1.30, -1.22, -0.02), (2.0, 1.22, 2.2), 0.018, dm, uv=uvs)
    tube("handle", hp, np.interp(np.linspace(0, 1, 50), [0, 0.2, 0.8, 1], [0.15, 0.115, 0.115, 0.15]), blue, seg=28, squash=(1.0, 1.15))
    tube("footline", ring_path(0.665, 0.10, 200), 0.052, blue, seg=20, closed=True)
    th = np.linspace(0, 2 * math.pi, 80, endpoint=False)
    across = np.array([-along[2], 0, along[0]])
    tube("band", band + (np.array([0, 1.0, 0]) * np.cos(th)[:, None] + across * np.sin(th)[:, None]) * (sr[k] + 0.004), 0.034, blue, seg=16, closed=True)
    e = sp[-1] - sp[-4]
    e /= np.linalg.norm(e)
    u1, u2 = np.array([0, 1.0, 0]), np.array([0.94, 0, 0.35])
    tube("spoutline", sp[-1] - e * 0.02 + (u1 * np.cos(th)[:, None] * 0.140 + u2 * np.sin(th)[:, None] * 0.155), 0.040, blue, seg=16, closed=True)
    # lid
    lid = smooth_path(np.array([(0.60, 1.93, 0), (0.60, 1.99, 0), (0.50, 2.07, 0), (0.30, 2.15, 0), (0.12, 2.18, 0)]), 40)[:, :2]
    lathe("lid", np.concatenate([lid, [(0.001, 2.19)]]), porcelain("liddots", dots_tex(2, 1), (5, 2.2)), seg=200)
    tube("lidline", ring_path(0.60, 1.955, 200), 0.045, blue, seg=20, closed=True)
    kn = lathe("knob", [(0.10, 0.0), (0.085, 0.06)] + arc(0.0, 0.20, 0.165, -62, 89, 24), blue, seg=64)
    place(kn, (0, 0, 2.16))
    return {"foot": -0.68 * math.sin(math.radians(12)) * 0.7, "foot_x": 0.0}


@prop("egg", 1.6, 2.4, group=B, pitch=12, tone=TONE)
def egg():
    blue = blue_glaze()
    # cup and saucer in one piece
    sc = smooth_path(np.array([(0.001, 0.060, 0), (0.30, 0.060, 0), (0.46, 0.065, 0), (0.64, 0.110, 0), (0.755, 0.165, 0)]), 60)[:, :2]
    lathe("saucer", np.concatenate([[(0.36, 0.0), (0.42, 0.0), (0.46, 0.02), (0.74, 0.115)], arc(0.760, 0.140, 0.026, -60, 100, 8), sc[::-1]]), porcelain("sd", dots_tex(2, 2), (6, 1.2)), seg=220)
    tube("sline", ring_path(0.765, 0.142, 220), 0.030, blue, seg=16, closed=True)
    cup = [(0.27, 0.055), (0.25, 0.075), (0.185, 0.13), (0.17, 0.20), (0.27, 0.30), (0.47, 0.46), (0.55, 0.70)]
    vessel(cup, 0.05, porcelain("eggcup", dots_tex(2, 2), (6, 2.0)), porcelain("plain"))
    tube("lip", ring_path(0.526, 0.71, 200), 0.036, blue, seg=20, closed=True)
    # egg
    t = np.linspace(-math.pi / 2, math.pi / 2, 90)
    z = np.sin(t)
    r = 0.485 * np.cos(t) * (1 - 0.13 * z)
    g = G("shell")
    n = g.noise(2.0, 3, 0.5)
    v = g.n("TexVoronoi", Vector=g.obj(), Scale=11.0)
    sp = g.math("LESS_THAN", g.add(v.outputs["Distance"], g.mul(g.noise(30, 2), 0.12)), 0.17)
    keep = g.math("GREATER_THAN", g.n("SeparateColor", v.outputs["Color"]).outputs[0], 0.60)
    base = g.mix(n, lin("#F0C49C"), lin("#E3A97C"))
    base = g.mix(g.mul(g.mul(sp, keep), 0.75), base, lin("#A8633C"))
    em = g.finish(g.pbr(Base_Color=base, Roughness=0.42, Coat_Weight=0.35, Coat_Roughness=0.20, Normal=g.bump(g.noise(45, 2), 0.06, 0.01),
                        Subsurface_Weight=0.25, Subsurface_Radius=(1, 0.6, 0.4), Subsurface_Scale=0.1))
    place(lathe("egg", np.stack([np.maximum(r * 1.04, 0.001), z * 0.64], -1), em, seg=120), (0, 0, 1.02))
    # knitted hat, a little crooked
    m1, m2 = wool("red", lin("#CC523B"), var=0.08), wool("white", lin("#FFF1DA"), var=0.06)
    prof_r = np.array([0.455, 0.450, 0.425, 0.375, 0.295, 0.19, 0.095, 0.055])
    prof_z = np.array([0.0, 0.10, 0.21, 0.32, 0.42, 0.50, 0.56, 0.585])
    tt = np.linspace(0, 1, 8)
    q = smooth_path(np.stack([prof_r, prof_z, tt], -1), 200)

    def S_(u, v):
        v = np.clip(v, 0, 1)
        w = np.linspace(0, 1, 200)
        rr, zz = np.interp(v, w, q[:, 0]), np.interp(v, w, q[:, 1])
        a = 2 * math.pi * u
        return np.stack([rr * np.cos(a) + 0.10 * v ** 3, rr * np.sin(a), zz], -1)
    hat = knit(S_, 22, 10, [m1, m2], color=lambda j: 1 if j % 5 in (3, 4) else 0, seg=8, per=14, jitter=0.05, v0=0.10, v1=0.99)
    u, v = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 40), indexing="ij")
    Q = S_(u.ravel(), v.ravel())
    hat.append(mesh("lining", Q * [0.95, 0.95, 0.98], grid_quads(60, 40), mat=wool("lining", tuple(np.array(lin("#CC523B")) * 0.5), rnd=False)))
    # rolled brim: ribs
    rib = Soup()
    for k in range(52):
        a = 2 * math.pi * k / 52
        zz = np.linspace(-0.045, 0.115, 12)
        rr = 0.478 + 0.022 * np.sin(np.linspace(0, math.pi, 12))
        rib.tube(np.stack([rr * np.cos(a), rr * np.sin(a), zz], -1), 0.032 if k % 2 == 0 else 0.026, 10, attr=0.0 if k % 2 == 0 else -0.22)
    hat.append(rib.done("brim", m1))
    for o in list(hat):
        hat.append(fuzz(o, fibre("hf", lin("#FFE3D2")), per_tile2=170, length=0.035, r=0.0015, lay=0.8) if o.name.startswith(("knit", "brim")) else None)
    # pom-pom
    rng = np.random.default_rng(4)
    n = 5200
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    L = 0.205 * rng.uniform(0.86, 1.06, n)
    k = np.linspace(0.15, 1, 6)
    bend = rng.normal(size=(n, 3)) * 0.035
    pp = d[:, None] * (L[:, None] * k)[..., None] + bend[:, None] * (k ** 2)[None, :, None]
    pom = hairs("pom", pp + np.array([0.105, 0, 0.745]), 0.0105, 0.0075, fibre("pomw", (1.0, 0.97, 0.91)))      # never give hairs a material with subsurface light: Cycles hangs
    core = lathe("pcore", [(0.13 * math.cos(t), 0.13 * math.sin(t)) for t in np.linspace(-1.56, 1.56, 20)], m2, seg=32)
    place(core, (0.105, 0, 0.745))
    group([h for h in hat if h] + [pom, core], loc=(-0.02, 0, 1.235), rot=(0, 7, 0))
    return {"foot": -0.60 * math.sin(math.radians(12)) * 0.7, "foot_x": 0.0}


# ------------------------------------------------------------------------------------------------ jars and bottles

def clear_glass(name="glass", tint=(0.80, 0.88, 1.0)):
    """Glass without refraction: reflections on top, a breath of colour where we look along the wall, no black shadows."""
    g = G(name)
    lw = g.n("LayerWeight", Blend=0.35)
    edge = g.math("POWER", lw.outputs["Facing"], 2.2)
    nrm = g.bump(g.noise(1.4, 2, 0.4), 0.06, 0.08)
    body = g.n("MixShader", g.mul(edge, 0.55), g.n("BsdfTransparent", Color=(1, 1, 1)), g.n("BsdfDiffuse", Color=tint))
    fr = g.n("Fresnel", IOR=1.65, Normal=nrm)
    glo = g.n("BsdfGlossy" if hasattr(bpy.types, "ShaderNodeBsdfGlossy") else "BsdfAnisotropic", Color=(1, 1, 1), Roughness=0.02, Normal=nrm)
    sh = g.n("MixShader", fr, body, glo)
    lp = g.n("LightPath").outputs["Is Shadow Ray"]
    return g.finish(g.n("MixShader", lp, sh, g.n("BsdfTransparent", Color=(0.97, 0.98, 1))))


@prop("jam", 2.0, 2.6, group=B, pitch=11, tone={**TONE, "glass": True}, spp=256)
def jam():
    R = 0.86
    out = smooth_path(np.array([(0.001, 0.03, 0), (0.60, 0.02, 0), (0.78, 0.05, 0), (R, 0.20, 0), (R, 0.60, 0), (R, 1.60, 0), (0.83, 1.76, 0), (0.70, 1.88, 0), (0.68, 1.96, 0), (0.68, 2.10, 0)]), 140)[:, :2]
    gl = clear_glass()
    g = G("jam")
    n = g.noise(4.0, 4, 0.6, dist=0.6)
    base = g.mix(g.smooth(n, 0.35, 0.65), lin("#8E1424"), lin("#C42A30"))
    v = g.n("TexVoronoi", Vector=g.obj(), Scale=7.0)
    base = g.mix(g.smooth(v.outputs["Distance"], 0.0, 0.5), lin("#5E0C1C"), base)
    jm = g.finish(g.pbr(Base_Color=base, Roughness=0.16, Coat_Weight=1.0, Coat_Roughness=0.04, Coat_IOR=1.55, Subsurface_Weight=0.35, Subsurface_Radius=(1, 0.12, 0.10), Subsurface_Scale=0.25,
                        Normal=g.bump(n, 0.15, 0.06)))
    # the jam fills the jar right to the glass: draw it as the body and put a thin clear shell round it
    body = [(a * 0.985, 0.03 + b * 0.982) for a, b in out if b < 1.66]
    lathe("jam", body + [(0.80, 1.672), (0.5, 1.667), (0.001, 1.667)], jm, seg=200)
    lathe("jar", out, gl, seg=220)
    # cloth lid with a frill
    img, per = gingham("#FFF6E6", "#C8503A", cell=0.12)
    cm = cotton("cover", img=img, img_period=(per, per), weave=26, bump=0.3, sheen=0.25, sss=0.12)
    nr, nt = 90, 480
    r = np.linspace(0.0, 1, nr)
    th = np.linspace(0, 2 * math.pi, nt + 1)
    S_, T = np.meshgrid(r, th, indexing="ij")
    s = S_ * 1.38
    top, zt = 0.74, 2.25
    ruf = np.clip((s - 1.02) / 0.36, 0, 1)
    wav = np.sin(T * 17 + 1.2 * np.sin(T * 3)) * ruf
    rr = np.where(s < top, s, np.where(s < 1.02, top + 0.04 * np.sin((s - top) / 0.28 * math.pi), top + (s - 1.02) * 0.46))
    zz = np.where(s < top, zt + 0.05 * np.cos(s / top * math.pi / 2), np.where(s < 1.02, zt - (s - top) * 0.95, zt - 0.266 - (s - 1.02) * 0.88))
    rr = rr + wav * 0.055
    zz = zz + 0.035 * np.cos(T * 17 + 1.2 * np.sin(T * 3)) * ruf * 0.6
    # soften the bend at the rim of the lid
    ker = np.hanning(9)
    ker /= ker.sum()
    for q in (rr, zz):
        for j in range(q.shape[1]):
            e = np.concatenate([np.full(4, q[0, j]), q[:, j], 2 * q[-1, j] - q[-2:-6:-1, j]])
            q[:, j] = np.convolve(e, ker, "valid")
    P = np.stack([rr * np.cos(T), rr * np.sin(T), zz], -1)
    P += 0.010 * np.stack([vnoise(P.reshape(-1, 3), 4.0, k).reshape(P.shape[:2]) for k in range(3)], -1)
    P[:, -1] = P[:, 0]
    c = mesh("cover", P.reshape(-1, 3), grid_quads(nr, nt + 1), mat=cm, uv=np.stack([s * np.cos(T + 0.4), s * np.sin(T + 0.4)], -1).reshape(-1, 2))
    mod(c, "SOLIDIFY", thickness=0.016, offset=0)
    # string with a bow
    sm = wool("string", lin("#F3DDB6"), var=0.06)
    yarn("tie", ring_path(0.775, 1.99, 200, wob=0.01), 0.036, sm, plies=3, pitch=0.2, closed=True)
    yarn("tie", ring_path(0.785, 1.955, 200, wob=0.012, seed=3), 0.034, sm, plies=3, pitch=0.2, closed=True)
    for sx in (-1, 1):
        p = smooth_path(np.array([(0.02 * sx, -0.83, 1.97), (0.16 * sx, -0.92, 2.06), (0.33 * sx, -0.92, 2.04), (0.36 * sx, -0.92, 1.93), (0.22 * sx, -0.92, 1.88), (0.0, -0.86, 1.965)]), 80)
        yarn("bow", p, 0.030, sm, plies=3, pitch=0.18)
        p = smooth_path(np.array([(0.0, -0.86, 1.965), (0.10 * sx, -0.93, 1.86), (0.17 * sx, -0.94, 1.72), (0.14 * sx + 0.03, -0.94, 1.56 + 0.04 * sx)]), 60)
        yarn("end", p, 0.030, sm, plies=3, pitch=0.18)
    k = lathe("knot", [(0.055 * math.cos(t), 0.050 * math.sin(t)) for t in np.linspace(-1.56, 1.56, 20)], sm, seg=24)
    place(k, (0, -0.885, 1.965))
    # blank label on the glass
    lm = paper("label", lin("#FFF1D8"), var=0.04, bump=0.15)
    ln = enamel("line", lin("#C8503A"), rough=0.5, coat=0.0)
    lw, lh = 0.58, 0.42

    def on_glass(x, z, off):
        """Flat label coordinates -> bent round the jar."""
        q = R + off
        return np.stack([q * np.sin(x / R), -q * np.cos(x / R), 0.80 + z], -1)
    t = np.linspace(0, 2 * math.pi, 241)
    bx = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.26 * lw
    by = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.26 * lh
    k = np.linspace(0, 1, 24)[:, None]
    mesh("label", on_glass(k * bx, k * by, 0.012).reshape(-1, 3), grid_quads(24, 241), mat=lm)
    tube("line", on_glass(bx[:-1] * 0.86, by[:-1] * 0.80, 0.014), 0.011, ln, seg=8, closed=True)
    return {"foot": -0.80 * math.sin(math.radians(11)) * 0.7}


@prop("milk", 1.4, 3.0, group=B, pitch=9, tone={**TONE, "glass": True}, light={"front": 0.65}, spp=256)
def milk():
    o = smooth_path(np.array([(0.001, 0.05, 0), (0.40, 0.02, 0), (0.56, 0.05, 0), (0.61, 0.20, 0), (0.61, 0.70, 0), (0.61, 1.40, 0), (0.56, 1.68, 0), (0.40, 1.96, 0), (0.32, 2.20, 0), (0.31, 2.50, 0)]), 160)[:, :2]
    lip = arc(0.335, 2.56, 0.065, -60, 90, 10)
    lathe("bottle", np.concatenate([o, np.array(lip), [(0.28, 2.625), (0.26, 2.56), (0.255, 2.40)]]), clear_glass(), seg=200)
    g = G("milk")
    mk = g.finish(g.pbr(Base_Color=lin("#FFFAF0"), Roughness=0.25, Coat_Weight=0.6, Coat_Roughness=0.1, Subsurface_Weight=0.5, Subsurface_Radius=(1, 0.9, 0.75), Subsurface_Scale=0.15,
                        Emission_Color=(1.0, 0.95, 0.88), Emission_Strength=0.16))
    body = [(a * 0.975, 0.03 + b * 0.990) for a, b in o if b < 2.16]
    lathe("milk", body + [(0.20, body[-1][1] - 0.01), (0.001, body[-1][1] - 0.012)], mk, seg=160)
    # crimped foil cap
    g = G("foil")
    fm = g.finish(g.pbr(Base_Color=lin("#5F86D8"), Metallic=1.0, Roughness=0.24, Normal=g.bump(g.noise(9, 4, 0.6), 0.35, 0.03)))
    th = np.linspace(0, 2 * math.pi, 361)
    sv = np.linspace(0, 1, 60)
    S_, T = np.meshgrid(sv, th, indexing="ij")
    r = np.where(S_ < 0.5, S_ / 0.5 * 0.40, 0.40 + 0.035 * np.sin((S_ - 0.5) / 0.5 * math.pi))
    z = np.where(S_ < 0.5, 2.665 - 0.02 * (S_ / 0.5) ** 4 - 0.018 * (np.cos(S_ / 0.5 * 9) * 0.5 + 0.5) * (S_ < 0.42), 2.645 - (S_ - 0.5) / 0.5 * 0.24)
    crimp = np.abs(np.sin(T * 16)) * np.clip((S_ - 0.46) / 0.2, 0, 1)
    r = r + 0.028 * crimp
    P = np.stack([r * np.cos(T), r * np.sin(T), z], -1)
    P[:, -1] = P[:, 0]
    mesh("cap", P.reshape(-1, 3), grid_quads(60, 361), mat=fm)
    # two blue lines
    blue = enamel("line", lin(DECOR), rough=0.10)
    for z, w in ((1.30, 0.030), (1.20, 0.016)):
        tube("line", ring_path(0.612, z, 200), w, blue, seg=12, closed=True)
    return {"foot": -0.58 * math.sin(math.radians(9)) * 0.7}


# ------------------------------------------------------------------------------------------------ on the table

@prop("butter", 3.0, 1.4, group=B, pitch=19, tone=TONE)
def butter():
    blue = blue_glaze()
    o = smooth_path(np.array([(-1.2, -0.62, 0), (1.2, -0.62, 0), (1.42, -0.40, 0), (1.42, 0.40, 0), (1.2, 0.62, 0), (-1.2, 0.62, 0), (-1.42, 0.40, 0), (-1.42, -0.40, 0)]), 260, True)[:, :2]
    F = Field2(o, step=0.008)

    def dish(P):
        d2 = F(P[:, 0], P[:, 1])
        z = P[:, 2]
        # a shallow tray: the floor rises towards the rim
        rise = 0.16 * np.clip((d2 + 0.42) / 0.42, 0, 1) ** 2
        d = np.maximum(np.abs(z - 0.085 - rise) - 0.034, d2 * 0.9)
        d = smin(d, np.maximum(np.abs(d2 + 0.48) - 0.035, np.abs(z - 0.045) - 0.045), 0.03)
        return d * 0.85
    sdf("dish", dish, (-1.5, -0.8, -0.02), (1.5, 0.8, 0.34), 0.011, porcelain("dish", dots_tex(2, 2), (1.7, 1.7)), uv=lambda P: P[:, :2])
    tube("line", np.c_[resample(np.c_[o * [0.995, 0.99], o[:, 0] * 0], 300, True)[:, :2], np.full(300, 0.245)], 0.034, blue, seg=16, closed=True)
    m = butter_mat()
    z0 = 0.115
    H, D = 0.41, 0.40       # half height and depth of the block

    def block(P):
        d = sd_box(P, (0, 0, H), (0.70, D, H), 0.07)
        d = d + 0.010 * np.sin(P[:, 0] * 7 + 1) * np.cos(P[:, 2] * 5)
        # marks of the knife
        for x in (-0.24, 0.12, 0.46):
            d = smax(d, -(np.hypot(P[:, 0] - x, (P[:, 2] - 2 * H - 0.02) * 0.6) - 0.020), 0.02)
        return d
    place(sdf("block", block, (-0.85, -0.55, -0.05), (0.85, 0.55, 0.95), 0.013, m), (-0.40, 0.02, z0), (0, 0, 3))
    sl = lambda P: sd_box(P, (0, 0, H - 0.02), (0.085, D - 0.01, H - 0.02), 0.05) + 0.008 * np.sin(P[:, 1] * 8)
    lo, hi = (-0.2, -0.55, -0.05), (0.2, 0.55, 0.95)
    place(sdf("slice", sl, lo, hi, 0.012, m), (0.49, 0.00, z0 + 0.005), (0, 17, -4))
    place(sdf("slice", sl, lo, hi, 0.012, m), (0.63, -0.05, z0 + 0.085), (0, 66, -9))
    # a curl for the guest of honour
    c = arc(0.0, 0.0, 1.0, 20, 560, 120)
    k = np.linspace(1, 0, 120)
    c = np.array(c) * (0.055 + 0.115 * k)[:, None]
    Q = np.stack([np.array([c[:, 0], np.full(120, y), c[:, 1]]).T for y in np.linspace(-0.26, 0.26, 24)], 1)
    Q[:, :, 1] *= (0.75 + 0.25 * k)[:, None]
    cu = mesh("curl", Q.reshape(-1, 3), grid_quads(120, 24), mat=m)
    mod(cu, "SOLIDIFY", thickness=0.045, offset=0)
    mod(cu, "BEVEL", width=0.012, segments=2)
    place(cu, (-0.44, -0.02, z0 + 2 * H + 0.155), (0, 0, 24))
    return {"foot": -0.040}


def silver(name="silver", rough=0.11):
    return steel(name, (0.82, 0.82, 0.85), rough=rough, wobble=0.02)


@prop("spoon", 4.0, 0.7, group=B, pitch=28, tone={"sat": 0.80})
def spoon():
    st = silver()
    # centre line of the handle, width and height
    k = np.array([(0.66, 0.31, 0.130, 0.060), (0.30, 0.38, 0.095, 0.066), (-0.30, 0.43, 0.095, 0.060), (-0.95, 0.37, 0.130, 0.052), (-1.50, 0.22, 0.200, 0.048), (-1.80, 0.12, 0.230, 0.046), (-1.92, 0.10, 0.19, 0.044)])
    c = smooth_path(k[:, :3], 90)
    h = np.interp(c[:, 0], k[::-1, 0], k[::-1, 3])

    def f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        # bowl: an egg-shaped shell, broader towards the handle
        u = (x - 1.22) / 0.72
        w = 0.50 * (1 - 0.10 * u)
        e = np.hypot(u, y / w)
        fl = 0.27 - 0.225 * np.clip(1 - e ** 2, 0, 1) ** 0.75         # the surface
        d = np.maximum(np.abs(z - fl) * 0.80 - 0.024, (e - 1) * 0.40)
        d = np.where(e > 1, np.hypot(np.maximum((e - 1) * 0.42, 0), z - 0.27) - 0.036, np.minimum(d, np.hypot((e - 1) * 0.42, z - 0.27) - 0.040))
        # handle
        zc = np.interp(x, c[::-1, 0], c[::-1, 1])
        wd = np.interp(x, c[::-1, 0], c[::-1, 2])
        hh = np.interp(x, c[::-1, 0], h[::-1])
        q = np.sqrt((y / wd) ** 2 + ((z - zc) / hh) ** 2)
        hd = (q - 1) * np.minimum(wd, hh)
        hd = np.maximum(hd, np.maximum(x - 0.62, -1.92 - x + 0.35 * (y / 0.2) ** 2 * 0.2))
        d = smin(d, hd, 0.12)
        # engraved line near the end
        g = np.abs(np.hypot((x + 1.52) / 0.30, y / 0.125) - 1) * 0.10 - 0.012
        return smax(d, -np.maximum(g, zc + hh * 0.35 - z), 0.008)
    sdf("spoon", f, (-2.02, -0.60, -0.04), (2.02, 0.60, 0.56), 0.011, st)
    return {"foot": -0.035}


def pancake(R, T, seed, loc):
    def f(P):
        a = np.arctan2(P[:, 1], P[:, 0])
        r = np.hypot(P[:, 0], P[:, 1])
        rr = R * (1 + 0.018 * np.sin(3 * a + seed) + 0.012 * np.sin(5 * a + seed * 2))
        z = P[:, 2] - T / 2 - 0.018 * vnoise(P[:, :2].astype(float), 1.7, seed)
        q = np.hypot(np.maximum(r - (rr - T * 0.52), 0), z) - T * 0.5
        return np.where(r < rr - T * 0.52, np.abs(z) - T * 0.5, q)

    def col(P):
        r = np.hypot(P[:, 0], P[:, 1]) / R
        n = fbm(P, 1.6, seed, 4)
        n2 = fbm(P, 6.0, seed + 4, 3)
        z = (P[:, 2] - T / 2) / (T / 2)
        face = mixrows("#D98A3E", "#A85A22", np.clip(0.40 + 0.7 * n + 0.25 * n2, 0, 1))
        face = mixr(face, np.array(lin("#F2C27A")), np.clip((r - 0.86) / 0.10, 0, 1) * 0.75)
        side = mixrows("#F8DCA4", "#EBBE78", np.clip(0.5 + n2, 0, 1))
        return mixr(side, face, np.clip((np.abs(z) - 0.50 + 0.18 * n) / 0.22, 0, 1))
    g = G("pancake")
    m = g.finish(g.pbr(Base_Color=g.attr("col").outputs["Color"], Roughness=0.62, Normal=g.bump(g.noise(26, 4, 0.7), 0.35, 0.02), Coat_Weight=0.12, Coat_Roughness=0.4, Specular_IOR_Level=0.3,
                       Subsurface_Weight=0.25, Subsurface_Radius=(1, 0.6, 0.3), Subsurface_Scale=0.08))
    e = R * 1.06
    o = sdf("pancake", f, (-e, -e, -0.05), (e, e, T + 0.05), 0.016, m)
    paint(o, col)
    return place(o, loc, (0, 0, seed * 47))


def plate(R, name="plate", reps=(9, 1.5)):
    """Plate with painted border on z = 0; returns the height of its floor."""
    p = smooth_path(np.array([(0.001, 0.075, 0), (R * 0.60, 0.075, 0), (R * 0.70, 0.09, 0), (R * 0.82, 0.16, 0), (R * 0.97, 0.225, 0)]), 70)[:, :2]
    lathe(name, np.concatenate([[(R * 0.52, 0.0), (R * 0.58, 0.0), (R * 0.62, 0.03), (R * 0.97, 0.17)], arc(R * 0.975, 0.197, 0.028, -70, 100, 8), p[::-1]]), porcelain(name, dots_tex(2, 2), reps), seg=260)
    tube("line", ring_path(R * 0.98, 0.20, 260), 0.032, blue_glaze(), seg=16, closed=True)
    return 0.075


@prop("pancakes", 4.0, 2.2, group=B, pitch=17, tone=TONE)
def pancakes():
    z = plate(1.92)
    T = 0.235
    off = [(0.0, 0.0, 1.42), (0.05, -0.04, 1.40), (-0.06, 0.02, 1.38), (0.04, 0.03, 1.37), (-0.02, -0.02, 1.34)]
    for k, (x, y, r) in enumerate(off):
        pancake(r, T, k + 1, (x, y, z + k * T * 0.97))
    top = z + len(off) * T * 0.97
    # maple syrup: a puddle that runs over the edge
    g = G("syrup")
    lw = g.n("LayerWeight", Blend=0.35).outputs["Facing"]
    base = g.mix(lw, lin("#8E3A08"), lin("#D9761F"))
    nrm = g.bump(g.noise(2.2, 2, 0.4), 0.30, 0.10)
    sy = g.finish(g.pbr(Base_Color=base, Roughness=0.25, Specular_IOR_Level=0.0, Coat_Weight=1.0, Coat_Roughness=0.02, Coat_IOR=1.36, Coat_Normal=nrm, Normal=nrm,
                        Subsurface_Weight=0.5, Subsurface_Radius=(1, 0.35, 0.08), Subsurface_Scale=0.18))
    drips = [(-112, 0.52, 0.085), (-88, 0.86, 0.10), (-62, 0.38, 0.075), (-38, 0.66, 0.085), (-140, 0.80, 0.08), (-15, 0.40, 0.07), (-165, 0.42, 0.07)]

    def syr(P):
        x, y, z_ = P[:, 0], P[:, 1], P[:, 2]
        r = np.hypot(x, y)
        a = np.arctan2(y, x)
        R = 0.90 + 0.10 * np.sin(3 * a + 0.5) + 0.06 * np.sin(7 * a + 2)
        for an, l, w in drips:
            da = (a - math.radians(an) + math.pi) % (2 * math.pi) - math.pi
            R = smax(R, 1.30 * np.exp(-(da * 1.3 / (0.15 + 0.9 * w)) ** 4), 0.10)
        d = np.hypot(np.maximum(r - R, 0), z_ - 0.012) - 0.050
        for an, l, w in drips:
            c, s = math.cos(math.radians(an)), math.sin(math.radians(an))
            d = smin(d, sd_capsule(P, (1.22 * c, 1.22 * s, 0.0), (1.365 * c, 1.365 * s, -0.07), 0.05, w * 0.75), 0.06)
            d = smin(d, sd_capsule(P, (1.365 * c, 1.365 * s, -0.07), (1.40 * c, 1.40 * s, -l), w * 0.62, w), 0.05)
        return d
    place(sdf("syrup", syr, (-1.6, -1.6, -1.1), (1.6, 1.0, 0.12), 0.016, sy), (0, 0, top))
    butter_pat(0.50, butter_mat(), (-0.06, -0.32, top + 0.035), (0, 0, 20), melt=0.85)
    # blueberries
    bm = enamel("berry", lin("#3C4C92"), rough=0.45, coat=0.35, wobble=0.1, depth=0.2)
    for x, y, zz, r, rx, ry in ((0.52, -0.55, top + 0.15, 0.135, 35, 25), (0.78, -0.36, top + 0.14, 0.125, 40, -30), (0.56, -0.24, top + 0.32, 0.12, 25, 10)):
        def f(P, r=r):
            d = sd_ellipsoid(P, (0, 0, 0), (r, r, r * 0.92))
            a = np.arctan2(P[:, 1], P[:, 0])
            rr = np.hypot(P[:, 0], P[:, 1])
            cr = np.hypot(rr - r * 0.34 * (1 + 0.22 * np.cos(5 * a)), P[:, 2] - r * 0.90) - r * 0.11
            d = smin(d, cr, r * 0.1)
            return smax(d, -sd_sphere(P, (0, 0, r * 1.0), r * 0.26), r * 0.08)
        e = r * 1.3
        place(sdf("blueberry", f, (-e, -e, -e), (e, e, e), r / 22, bm), (x, y, zz), (rx, ry, 0))
    return {"foot": -1.1 * math.sin(math.radians(17)) * 0.8, "y_top": top * math.cos(math.radians(17))}


@prop("bowl", 3.4, 1.8, group=B, pitch=20, tone=TONE)
def bowl():
    blue = blue_glaze()
    vessel([(0.60, 0.0), (0.64, 0.03), (0.66, 0.10), (0.88, 0.20), (1.22, 0.46), (1.42, 0.80), (1.50, 1.10)], 0.055, porcelain("bowldots", dots_tex(2, 2), (10, 1.9)), porcelain("plain"), seg=260)
    tube("lip", ring_path(1.475, 1.115, 260), 0.042, blue, seg=20, closed=True)
    tube("foot", ring_path(0.63, 0.03, 200), 0.040, blue, seg=16, closed=True)
    mk = soft("milk", lin("#FFF8EA"), rough=0.2, sss=0.4, bump=0.03, bscale=3, coat=0.8, var=0.015, radius=(1, 0.9, 0.75), sscale=0.12)
    zm = 0.94
    liquid(1.435, zm, mk)
    rng = np.random.default_rng(21)
    cols = ["#D98F45", "#E9B878", "#C05A3C", "#6F86CE", "#F3D9A8", "#A87BB8", "#D98F45", "#C9763A"]
    base = {}
    pts = []
    for k in range(900):
        if len(pts) >= 74:
            break
        a, r = rng.uniform(0, 2 * math.pi), 1.24 * math.sqrt(rng.random())
        x, y = r * math.cos(a), r * math.sin(a)
        if all((x - q[0]) ** 2 + (y - q[1]) ** 2 > 0.225 ** 2 for q in pts):
            pts.append((x, y))
    for k, (x, y) in enumerate(pts):
        c = cols[rng.integers(len(cols))]
        if c not in base:
            m = soft("cer" + c, lin(c), rough=0.65, sss=0.15, bump=0.8, bscale=22, var=0.16)
            g = sdf("ring", lambda P: sd_torus(P, (0, 0, 0), 0.090, 0.050) + 0.006 * vnoise(P.astype(float), 22, 3), (-0.16, -0.16, -0.07), (0.16, 0.16, 0.07), 0.007, m)
            base[c] = [g, 0]
        g, used = base[c]
        o_ = g if used == 0 else g.copy()
        if used:
            bpy.context.scene.collection.objects.link(o_)
        base[c][1] += 1
        hump = 0.10 * math.exp(-((x + 0.1) ** 2 + (y - 0.1) ** 2) / 0.7)
        place(o_, (x, y, zm + 0.020 + hump + rng.uniform(-0.01, 0.03)), (rng.normal(0, 22), rng.normal(0, 22), rng.uniform(0, 180)), rng.uniform(0.92, 1.12))
    # a spoon waits in it
    st = silver()
    a, b = np.array([0.55, 0.10, zm - 0.1]), np.array([1.62, 0.02, zm + 0.62])
    t = np.linspace(0, 1, 40)
    p = a + (b - a) * t[:, None] + np.array([0, 0, -0.10]) * np.sin(np.pi * t)[:, None]
    tube("handle", p, np.interp(t, [0, 0.4, 0.85, 1], [0.045, 0.045, 0.085, 0.08]), st, seg=24, squash=(0.42, 1.0), up=(0, 0, 1))
    group(everything(), scale=(1, 0.90, 1))
    return {"foot": -0.62 * 0.9 * math.sin(math.radians(20)) * 0.7, "foot_x": 0.0}


@prop("cloche", 3.4, 2.4, group=B, pitch=12, tone=TONE)
def cloche():
    st = silver("dome", 0.07)
    z = plate(1.66, reps=(8, 1.5))
    prof = smooth_path(np.array([(1.36, 0.0, 0), (1.36, 0.10, 0), (1.34, 0.34, 0), (1.25, 0.72, 0), (1.04, 1.08, 0), (0.72, 1.33, 0), (0.36, 1.46, 0), (0.12, 1.49, 0)]), 120)[:, :2]
    z0 = z + 0.07
    d = lathe("dome", np.concatenate([prof, [(0.001, 1.495)]]), st, seg=260)
    place(d, (0, 0, z0))
    tube("rim", ring_path(1.375, z0 + 0.02, 260), 0.052, st, seg=24, closed=True)
    for zz in (0.20, 0.27):
        tube("band", ring_path(np.interp(zz, prof[:, 1], prof[:, 0]) + 0.002, z0 + zz, 260), 0.016, st, seg=12, closed=True)
    k = [(0.16, 0.0), (0.17, 0.02), (0.10, 0.06), (0.065, 0.12), (0.075, 0.17)] + arc(0.0, 0.30, 0.155, -55, 89, 24)
    place(lathe("knob", k, st, seg=80), (0, 0, z0 + 1.47))
    return {"foot": -1.0 * math.sin(math.radians(12)) * 0.8}


@prop("napkin", 3.0, 1.0, group=B, pitch=16, tone=TONE)
def napkin():
    """Ironed and folded, four layers; one corner did not want to."""
    img, per = gingham("#FFF6E6", "#C8503A", cell=0.145)
    m = cotton("napkin", img=img, img_period=(per, per), weave=30, bump=0.3, sheen=0.25, sss=0.15, mottled=0.04)
    th = 0.135
    h = [0.075, 0.215, 0.355, 0.495]
    w = 1.36
    pts = [(w - 0.04, h[0]), (0, h[0] - 0.005), (-w + 0.10, h[0]), (-w, (h[0] + h[1]) / 2), (-w + 0.10, h[1]), (0, h[1]), (w - 0.12, h[1]), (w - 0.02, (h[1] + h[2]) / 2), (w - 0.12, h[2]), (0, h[2] + 0.005),
           (-w + 0.12, h[2]), (-w + 0.02, (h[2] + h[3]) / 2), (-w + 0.12, h[3]), (0.1, h[3] + 0.012), (w - 0.10, h[3] + 0.03), (w + 0.02, h[3] + 0.06)]
    c = smooth_path(np.c_[np.array(pts), np.zeros(len(pts))], 700)[:, :2]

    def warp(P):
        q = P.copy()
        # soft waves, and the front right corner turns up
        q[:, 2] -= 0.018 * np.sin(P[:, 0] * 2.3 + 0.4) * np.clip(P[:, 2] / 0.5, 0, 1) + 0.012 * np.sin(P[:, 1] * 4 + P[:, 0])
        return q
    c = folded("napkin", c, 0.80, 0.94 * th, m, vox=0.012, round_=0.030, warp=warp)[1]
    # woven border on the front edge of every layer
    bm = wool("edge", lin("#FFF3DE"), rnd=False)
    q = resample(c, 900)
    P = np.stack([q[:, 0], np.full(900, -0.800), q[:, 1] + 0.018 * np.sin(q[:, 0] * 2.3 + 0.4) * np.clip(q[:, 1] / 0.5, 0, 1) + 0.012 * np.sin(-0.8 * 4 + q[:, 0])], -1)
    yarn("edge", P, 0.030, bm, plies=2, pitch=0.13, seg=8)
    return {"foot": -0.8 * math.sin(math.radians(16)) * 0.8, "y_top": 0.56 * math.cos(math.radians(16))}


# ------------------------------------------------------------------------------------------------ the two that came later

@prop("honey", 2.2, 2.9, group=B, pitch=14, tone=TONE)
def honey():
    """Pot-bellied, and somebody has not waited for the toast."""
    blue = blue_glaze()
    prof = [(0.50, 0.0), (0.56, 0.02), (0.60, 0.09), (0.82, 0.32), (0.94, 0.70), (0.88, 1.08), (0.70, 1.34), (0.655, 1.46), (0.71, 1.60)]
    vessel(prof, 0.055, porcelain("honeydots", dots_tex(2, 2), (8, 2.9)), porcelain("plain"), seg=260)
    tube("foot", ring_path(0.565, 0.03, 200), 0.040, blue, seg=16, closed=True)
    tube("lip", ring_path(0.685, 1.615, 220), 0.042, blue, seg=20, closed=True)
    g = G("honey")
    lw = g.n("LayerWeight", Blend=0.35).outputs["Facing"]
    base = g.mix(lw, lin("#B65B0C"), lin("#F2A02E"))
    nrm = g.bump(g.noise(2.0, 2, 0.4), 0.22, 0.10)
    hm = g.finish(g.pbr(Base_Color=base, Roughness=0.20, Specular_IOR_Level=0.0, Coat_Weight=1.0, Coat_Roughness=0.02, Coat_IOR=1.40, Coat_Normal=nrm, Normal=nrm,
                        Subsurface_Weight=0.6, Subsurface_Radius=(1, 0.45, 0.08), Subsurface_Scale=0.22))
    drips = [(-118, 0.62, 0.085), (-96, 0.34, 0.070), (-58, 0.86, 0.095), (-34, 0.40, 0.075), (-150, 0.36, 0.07)]
    pr = smooth_path(np.c_[np.array(prof, float), np.zeros(len(prof))], 120)[:, :2]

    def rad(z):
        return np.interp(z, pr[:, 1], pr[:, 0])

    def hny(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        r = np.hypot(x, y)
        d = np.hypot(np.maximum(r - 0.60, 0), z - 1.62) - 0.075                    # the filling swells over the rim
        for an, l, w in drips:
            c, s = math.cos(math.radians(an)), math.sin(math.radians(an))
            zz = np.linspace(1.66, 1.62 - l, 9)
            rr = np.where(zz > 1.60, 0.66, rad(zz) + 0.015)
            for i in range(8):
                f0, f1 = 0.62 + 0.38 * (i / 8) ** 3, 0.62 + 0.38 * ((i + 1) / 8) ** 3
                d = smin(d, sd_capsule(P, (rr[i] * c, rr[i] * s, zz[i]), (rr[i + 1] * c, rr[i + 1] * s, zz[i + 1]), w * f0, w * f1), 0.05)
        return d
    sdf("honey", hny, (-1.05, -1.05, 0.5), (1.05, 1.0, 1.80), 0.014, hm)
    # the dipper: a turned stick with grooves, up to its neck in it
    wd = wood("dip", lin("#D9A468"), scale=1.2, gloss=0.4)
    k = [(0.001, -0.30), (0.10, -0.29)]
    for i in range(6):
        z = -0.24 + i * 0.095
        r = 0.235 * math.cos((i - 2.4) / 4.6)
        k += [(r - 0.075, z - 0.026), (r, z - 0.016), (r, z + 0.016), (r - 0.075, z + 0.026)]
    k += [(0.085, 0.31), (0.062, 0.36), (0.055, 0.60), (0.060, 1.00), (0.075, 1.12), (0.085, 1.18), (0.075, 1.25), (0.001, 1.28)]
    dip = lathe("dipper", k, wd, seg=80)
    coat = sdf("coat", lambda P: smin(sd_ellipsoid(P, (0, 0, -0.10), (0.245, 0.245, 0.20)), sd_sphere(P, (0.02, -0.05, -0.28), 0.18), 0.12), (-0.4, -0.4, -0.6), (0.4, 0.4, 0.25), 0.012, hm)
    group([dip, coat], loc=(0.10, 0.02, 1.80), rot=(0, 30, 0))
    return {"foot": -0.56 * math.sin(math.radians(14)) * 0.7, "foot_x": 0.0}


@prop("toaster", 3.8, 3.1, group=B, pitch=15, tone=TONE)
def toaster():
    """Round-shouldered, two slots, one slice already on its way: the way out of the dream."""
    red, cream, st = enamel("shell", lin("#C8452F"), rough=0.08, wobble=0.04, depth=0.12), enamel("cream", lin(GLAZE), rough=0.12), silver("trim", 0.10)
    dark = soft("dark", lin("#241820"), rough=0.9, sss=0.0)
    W, D, H, z0 = 1.50, 0.84, 1.66, 0.24
    slots = ((0, -0.29, z0 + H), (0, 0.27, z0 + H))

    def cut(P, d, grow=0.0):
        for c in slots:
            d = smax(d, -sd_box(P, c, (1.10 + grow, 0.125 + grow, 0.62), 0.05), 0.03)
        return d

    def skin(P):
        return smax(sd_box(P, (0, 0, z0 + H / 2), (W, D, H / 2), 0.20), sd_ellipsoid(P, (0, 0, z0 + 0.30), (W * 1.26, D * 1.42, H * 0.93)), 0.22)
    sdf("shell", lambda P: cut(P, skin(P)), (-W - 0.1, -D - 0.1, z0 - 0.05), (W + 0.1, D + 0.1, z0 + H + 0.1), 0.016, red)
    # a silver skin around the slots follows the shoulders
    sdf("plate", lambda P: cut(P, smax(np.abs(skin(P)) - 0.030, sd_box(P, (0, 0, z0 + H), (1.27, 0.55, 0.35), 0.12), 0.02), -0.02), (-1.4, -0.68, z0 + H - 0.5), (1.4, 0.68, z0 + H + 0.08), 0.012, st)
    for c in slots:
        mesh("pit", np.array([(-1.12, c[1] - 0.14, z0 + H - 0.42), (1.12, c[1] - 0.14, z0 + H - 0.42), (1.12, c[1] + 0.14, z0 + H - 0.42), (-1.12, c[1] + 0.14, z0 + H - 0.42)], float), [(0, 1, 2, 3)], mat=dark)
    sdf("base", lambda P: sd_box(P, (0, 0, z0 + 0.06), (W + 0.035, D + 0.035, 0.085), 0.07), (-W - 0.2, -D - 0.2, z0 - 0.1), (W + 0.2, D + 0.2, z0 + 0.25), 0.016, st)
    for x in (-1.14, 1.14):
        for y in (-0.56, 0.56):
            place(lathe("foot", [(0.001, 0.0), (0.13, 0.0), (0.17, 0.04), (0.17, 0.12), (0.13, 0.24), (0.001, 0.25)], cream, seg=48), (x, y, 0))
    # speed lines, a dial and the lever
    for z, a, b in ((0.62, -1.12, 0.58), (0.75, -1.12, 0.40), (0.88, -1.12, 0.22)):
        tube("line", np.array([(a, -D - 0.004, z0 + z), ((a + b) / 2, -D - 0.006, z0 + z), (b, -D - 0.004, z0 + z)]), 0.026, st, seg=14)
    dial = lathe("dial", [(0.001, 0.0), (0.19, 0.0), (0.205, 0.03), (0.195, 0.10), (0.15, 0.135), (0.001, 0.14)], cream, seg=80)
    place(dial, (0.98, -D + 0.01, z0 + 0.74), (90, 0, 0))
    place(sdf("mark", lambda P: sd_box(P, (0, 0, 0), (0.018, 0.012, 0.070), 0.01), (-0.05, -0.04, -0.1), (0.05, 0.04, 0.1), 0.006, red), (1.03, -D - 0.135, z0 + 0.79), (0, 40, 0))
    sdf("slit", lambda P: smax(skin(P) - 0.012, sd_box(P, (W - 0.1, 0, z0 + 0.82), (0.2, 0.045, 0.42), 0.02), 0.01), (W - 0.34, -0.1, z0 + 0.3), (W + 0.05, 0.1, z0 + 1.4), 0.010, dark)
    tube("arm", np.array([(W - 0.05, 0, z0 + 1.08), (W + 0.08, 0, z0 + 1.08), (W + 0.20, 0, z0 + 1.08)]), 0.035, st, seg=14)
    sdf("lever", lambda P: sd_box(P, (W + 0.20, 0, z0 + 1.08), (0.115, 0.22, 0.075), 0.06), (W, -0.3, z0 + 0.9), (W + 0.4, 0.3, z0 + 1.25), 0.010, cream)
    place(toast_slice(3.6, 2.9, 0.36, 5, done=0.45), (-0.02, 0.27 + 0.095, z0 + H - 0.20), (90, 0, 0), 0.54)
    return {"foot": -D * math.sin(math.radians(15)) * 0.8, "foot_x": 0.0, "y_top": (z0 + H) * math.cos(math.radians(15))}
