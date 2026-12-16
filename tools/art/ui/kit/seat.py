"""What can be bought: footstools, each kind in its own cotton, and the few things that are no footstools.

Every piece stands on z = 0 and is 2 tiles high, which is where the game expects the top. `full`: somebody can afford it, `slack`: nobody can, `flat`: somebody stands on it.
The front is plain and deep in colour, because a large picture is sewn onto it; the sides and the seat are printed cotton from the same bag of scraps as the hills.
"""
import os
import sys

from kit import *
from stand import mark, night, string_up, sew_button, swing_tag, tag_shape, layered, needle
from pictures import CORAL, CREAMC, GOLDC, MINTC, SKIN, SKY, Toy, bang, disc, rod, turned, egg
from glass import satin_cloth
from hero import zee

sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "land")))
import importlib.util  # noqa: E402

_s = importlib.util.spec_from_file_location("landprints", os.path.join(HERE, "..", "..", "land", "prints.py"))
landprints = importlib.util.module_from_spec(_s)
_s.loader.exec_module(landprints)

#            front      print           its ink    scale  sides      seat       cord
CLOTH = {
    "teal":  ("#107A7C", "gingham",      "#E9F3DC", 1.00, "#15908E", "#1B9A97", "#FFF1D6"),
    "plum":  ("#642272", "dots_big",     "#FFCE63", 0.70, "#7A2E8A", "#8A3B9C", "#FFF1D6"),
    "brick": ("#BE4524", "stripes_broad", "#FFE2B4", 0.80, "#CF5730", "#E0673C", "#FFF1D6"),
    "green": ("#1F6E3E", "chevrons",     "#D5EDB2", 1.10, "#2C8A50", "#38A060", "#FFF1D6"),
    "wine":  ("#9A1738", "stars",        "#FFD9A0", 0.80, "#B2264A", "#C8365A", "#FFF1D6"),
    "denim": ("#27589E", "waves",        "#E2F0FF", 1.20, "#356CB8", "#467FCC", "#FFF1D6"),
    "rose":  ("#B62A6A", "flowers",      "#FFE3D2", 0.80, "#C93D7C", "#DC5290", "#FFF1D6"),
    "night": ("#2B2468", "stars",        "#FFCB52", 0.90, "#362E80", "#433A98", "#FFC247"),
    "linen": ("#F3DDB8", "gingham",      "#FFF6E6", 1.00, "#E0442F", "#FFF0D6", "#E0442F"),
}
DEEP = 1.9


def printed(name, kind, ground, ink, k, n=384, period=1.2):
    """Cotton with a pattern on it; the repeat is stretched a little so that it closes."""
    q = {"gingham": .3, "dots_big": .4, "stripes_broad": .34, "chevrons": .3, "stars": .4, "waves": .34, "flowers": .42}[kind] * k
    b = {"gingham": .3, "dots_big": .4 * .87 * 2, "stripes_broad": .34, "chevrons": .19, "stars": .4 * .87 * 2, "waves": .17, "flowers": .42 * .87 * 2}[kind] * k
    ra, rb = max(1, round(period / q)), max(1, round(period / b))
    A, B = np.meshgrid((np.arange(n) + .5) / n * ra * q, (np.arange(n) + .5) / n * rb * b)
    c = np.clip(landprints.ALL[kind](A, B, ra * q / n, k), 0, 1)[..., None]
    img = np.array(lin(ground)) * (1 - c) + np.array(lin(ink)) * c
    return cotton(name, img=img, img_period=(period, period), weave=40, bump=0.30, sheen=0.28, mottled=0.06, wrinkle=0.08)


def seat(cloth, H=1.50, top=0.46, W=2.86, bulge=0.055, sag=0.0, slump=0.0, folds=0.0, puff=0.15, seam=1.10, seed=0, glow=0.05):
    """A stuffed footstool with a domed cushion. sag: how deep the cushion hangs, slump: how little stuffing there is, folds: creases of a squashed one."""
    fc, kind, ink, k, sc, tc, cc = CLOTH[cloth]
    front = quilting("front", lin(fc), weave=40, bump=0.26, glow=glow, glow_col=lin(fc))
    side = printed("side_" + cloth, kind, sc, ink, k)
    cushion = quilting("top", lin(tc), weave=40, bump=0.26, glow=glow, glow_col=lin(tc))
    cm, st = wool("cord", lin(cc), rnd=False, var=0.05), wool("stitch", lin("#FFF1D6" if cloth != "linen" else "#E0442F"), rnd=False, var=0.04)
    n, nu, nv, D = 4.2, 900, 90, DEEP
    th = np.linspace(0, 2 * math.pi, nu + 1)

    def plan(a, b, t):
        c, s = np.cos(t), np.sin(t)
        return a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)
    per = length(np.c_[np.stack(plan(W / 2, D / 2, th), -1), th * 0])
    arc_ = np.cumsum(np.r_[0, np.hypot(*np.diff(np.stack(plan(W / 2, D / 2, th)), axis=1))]) / per * 2 * math.pi

    def around(t, freq, sd):
        a = np.interp(np.mod(t, 2 * math.pi), th, arc_)
        R = per / (2 * math.pi)
        return vnoise(np.stack([np.cos(a) * R + 9, np.sin(a) * R + 9], -1), freq, sd)

    def wall(t, v):
        z = v * H
        k_ = 1 + bulge * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.75 + slump * 0.05 * np.exp(-((v - 0.25) / 0.22) ** 2)
        tuck = 0.075 * (np.exp(-v / 0.06) + np.exp(-(1 - v) / 0.06))
        x, y = plan(W / 2 * k_ - tuck, D / 2 * k_ - tuck, t)
        f_ = (y < 0) * 1.0
        rip = around(t, 4.0, seed + 5) * 0.6 + around(t, 8.0, seed + 6) * 0.4
        g = 0.034 * rip * (np.exp(-(1 - v) * H / 0.20) + 0.8 * np.exp(-v * H / 0.18))
        dist = np.abs(np.abs(x) - seam)
        val = 0.080 * np.exp(-(dist / 0.045) ** 2) * f_ * np.sin(np.pi * np.clip(v, 0.02, 0.98)) ** 0.25
        pull = 0.018 * np.sin(z * 21.0 + 1.0 + np.sign(x) * 0.7) * np.exp(-((dist - 0.06) / 0.12) ** 2) * f_
        low = 0.020 * fbm(np.stack([x * 1.0, z, y], -1), 1.4, seed)
        crease = folds * (0.045 * np.sin(v * 17 + 2.6 * around(t, 1.1, seed + 9)) * np.sin(np.pi * v)) + slump * 0.034 * np.sin(v * 12 + 3 * around(t, 1.3, seed + 8)) * np.exp(-v / 0.6)
        f = 1 + (g - val * 0.4 + low + crease) / np.hypot(x, y)
        x, y = x * f, y * f
        u = np.clip(1 - (np.abs(x) / seam) ** 2.3, 0, 1) ** 0.75
        w = np.clip(1 - (np.abs(np.abs(x) - (seam + W / 2) / 2) / ((W / 2 - seam) / 2 + 0.02)) ** 2.3, 0, 1) ** 0.7
        y = y - (puff * u + puff * 0.40 * w) * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.55 * f_ + val + pull
        z = z - slump * 0.07 * v * (1 + 0.6 * np.sin(x * 1.6 + 0.6))
        return np.stack([x, y, z], -1)
    U, V_ = np.meshgrid(th, np.linspace(0, 1, nv), indexing="ij")
    P = wall(U.ravel(), V_.ravel())
    q = grid_quads(nu + 1, nv)
    o = mesh("wall", P, q[:, ::-1], mat=[front, side], uv=np.stack([np.where(np.abs(P[:, 0]) < seam, P[:, 0], P[:, 0] + P[:, 1] * 0.8 * np.sign(P[:, 0])), P[:, 2]], -1))
    mid = P[q].mean(1)
    o.data.polygons.foreach_set("material_index", (~((np.abs(mid[:, 0]) < seam) & (mid[:, 1] < 0))).astype(np.int32))
    # the cushion: it swells over the edge before it curves in, so that it is seen from the side
    R, T = np.meshgrid(np.linspace(0, 1, 90), th, indexing="ij")
    rim = wall(th, np.full(len(th), 0.999))
    rx, ry, rz = (np.repeat(rim[None, :, k_], 90, 0) for k_ in range(3))
    a = (1 - R) * math.pi / 2                                   # 0 at the edge, up to the middle
    out = np.cos(a) ** 0.62
    swell = 1 + 0.045 * np.sin(np.clip(a / 0.9, 0, 1) * math.pi) * (top / 0.46)
    X, Y = rx * out * swell, ry * out * swell
    Z = rz + top * np.sin(a) ** 0.80 - sag * np.exp(-((X / 0.66) ** 2 + (Y / 0.80) ** 2)) * np.sin(a) ** 0.5
    Z += 0.026 * around(T.ravel(), 4.2, seed + 11).reshape(R.shape) * np.clip((R - 0.45) / 0.4, 0, 1) * (1 - R ** 12)
    mesh("cushion", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(90, nu + 1)[:, ::-1], mat=cushion, uv=np.stack([X, Y], -1).reshape(-1, 2))
    for v, r, dz in ((0.999, 0.088, 0.0), (0.0, 0.080, 0.060)):
        c = wall(th[:-1:3], np.full(len(th[:-1:3]), v))
        c[:, 2] += dz
        ctr = c.mean(0)
        c[:, :2] = ctr[:2] + (c[:, :2] - ctr[:2]) * 1.02
        yarn("piping", c, r, cm, plies=3, pitch=r * 5.2, closed=True, seg=12)
    s = Soup()
    rng = np.random.default_rng(seed)
    m = max(2, int(round((H - 0.36) / 0.30)))
    ft = np.linspace(math.pi + 0.02, 2 * math.pi - 0.02, 600)
    fx = wall(ft, np.full(600, 0.5))[:, 0]
    for sx in (-1, 1):
        for j in range(m):
            v0, v1 = (0.20 + (H - 0.40) * (j + 0.17) / m) / H, (0.20 + (H - 0.40) * (j + 0.83) / m) / H
            p = wall(np.full(9, np.interp(sx * (seam - 0.11), fx, ft)), np.linspace(v0, v1, 9))
            h = np.sin(np.pi * np.linspace(0, 1, 9)) ** 0.45 * 0.052 - 0.026
            p[:, 1] -= h + 0.01
            p[:, 0] += rng.normal(0, 0.006)
            s.tube(p, 0.026, 10)
    s.done("stitches", st)


POSE = dict(full=dict(), slack=dict(H=1.30, top=0.22, sag=0.10, slump=0.85, seed=3, puff=0.08, glow=0.0), flat=dict(H=0.86, top=0.22, sag=0.10, bulge=0.13, folds=0.8, W=2.94, seed=5))


def make_seats(names, file):
    stage(front=0.20, ground=True, key=1.2, ground_col=(0.34, 0.26, 0.36))
    t = Tray(pitch=5, gap=0.9, width=14)
    for c in names:
        for pose, kw in POSE.items():
            t.cell(f"seat_{c}_{pose}", 3.4, 2.4, lambda: seat(c, **kw), bottom=-0.14)
    shoot(t, file)


@part
def seats_a():
    make_seats(["teal", "plum", "brick"], "seats_a")


@part
def seats_b():
    make_seats(["green", "wine", "denim"], "seats_b")


@part
def seats_c():
    make_seats(["rose", "night", "linen"], "seats_c")


# ------------------------------------------------------------------------------------------------ what is no footstool

def biscuit_tin(lid=0.0):
    """Everybody has one, and there are never biscuits in it."""
    blue = enamel("tin", lin("#1F4FB0"), rough=0.22, wobble=0.05)
    gold = enamel("trim", lin("#FFC247"), rough=0.20, wobble=0.04)
    cream = paper("label", lin("#FFF3DC"), var=0.02, bump=0.10)
    R, H = 1.40, 1.46 - lid
    lathe("body", [(0.001, 0.0), (R - 0.05, 0.0), (R, 0.05), (R, H), (R - 0.04, H)], blue, seg=220)
    lathe("lid", [(R + 0.035, H - 0.02), (R + 0.055, H + 0.0), (R + 0.055, H + 0.30), (R + 0.02, H + 0.36), (R - 0.05, H + 0.385), (R * 0.80, H + 0.40), (R * 0.74, H + 0.46), (0.001, H + 0.50)][::1], blue, seg=220)
    for z, r in ((0.10, 0.035), (H - 0.10, 0.030)):
        p = ring_xz(R + 0.012, 0, 0, 200)
        tube("trim", np.stack([p[:, 0], p[:, 2], np.full(200, z)], -1), r, gold, seg=12, closed=True)
    p = ring_xz(R + 0.060, 0, 0, 200)
    tube("trim", np.stack([p[:, 0], p[:, 2], np.full(200, H + 0.30)], -1), 0.030, gold, seg=12, closed=True)
    # pearls round the lid
    ball = lathe("pearl", [(0.062 * math.cos(a), 0.062 * math.sin(a)) for a in np.linspace(-1.56, 1.56, 16)], gold, seg=16)
    a = np.linspace(math.pi, 2 * math.pi, 21)
    copies(ball, [((R + 0.05) * math.cos(t), (R + 0.05) * math.sin(t), H + 0.14) for t in a])
    # the label follows the round
    u, v = np.meshgrid(np.linspace(-1, 1, 121), np.linspace(-1, 1, 81), indexing="ij")
    zc, hh, ww = 0.74 - lid * 0.5, 0.62 - lid * 0.3, 0.80
    oval = np.clip(1 - (np.abs(u) ** 2.6 + np.abs(v) ** 2.6), 0, 1)
    ang = u * ww / R
    r = R + 0.022
    V = np.stack([r * np.sin(ang), -r * np.cos(ang), zc + v * hh], -1)
    Q = grid_quads(121, 81)
    keep = oval.ravel()[Q].min(1) > 0
    mesh("label", V.reshape(-1, 3), Q[keep][:, ::-1], mat=cream, uv=np.stack([u * ww, v * hh], -1).reshape(-1, 2))
    t = np.linspace(0, 2 * math.pi, 240, endpoint=False)
    cu, cv = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / 2.6), np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / 2.6)
    tube("frame", np.stack([r * np.sin(cu * ww / R), -r * np.cos(cu * ww / R), zc + cv * hh], -1), 0.034, gold, seg=12, closed=True)


def pillow_shape(W, H, sag=0.07):
    u = np.linspace(-1, 1, 40)
    p = [(x * W / 2, -H / 2 + sag * (1 - x * x)) for x in u] + [(W / 2 - sag * 1.2 * (1 - x * x), x * H / 2) for x in u[1:]] + [(-x * W / 2, H / 2 - sag * 0.4 * (1 - x * x)) for x in u[1:]] + [(-W / 2 + sag * 1.2 * (1 - x * x), -x * H / 2) for x in u[1:-1]]
    return Shape([np.array(p)])


def big_pillow():
    u = np.linspace(-1, 1, 60)
    W, H, dip = 3.62, 2.02, 0.19
    bow = lambda q: dip * (1 - np.abs(q) ** 2.2)
    p = [(x * W / 2, -H / 2 + bow(x) * 0.45) for x in u] + [(W / 2 - bow(z), z * H / 2) for z in u[1:]] + [(-x * W / 2, H / 2 - bow(x) * 0.22) for x in u[1:]] + [(-W / 2 + bow(z), -z * H / 2) for z in u[1:-1]]
    s = polygon(np.array(p), r=0.0).moved(0, 0.98) if False else Shape([np.array(p)]).moved(0, 0.98)
    m = printed("pillow", "stripes_broad", "#FFF4E0", "#8FA6E8", 1.0)

    def puffed(x, z, d, q, dm):
        mid = np.clip(1 - np.abs(x / (W / 2)) ** 2.4, 0, 1) ** 0.55 * np.clip(1 - np.abs((z - 0.98) / (H / 2)) ** 2.4, 0, 1) ** 0.55
        corner = np.clip((np.abs(x) / (W / 2) + np.abs(z - 0.98) / (H / 2) - 1.35) / 0.5, 0, 1)
        ray = np.sin(np.arctan2(np.abs(z - 0.98) - H / 2 * 0.55, np.abs(x) - W / 2 * 0.62) * 9 + 1) * corner
        return 0.95 * mid * (0.25 + 0.75 * edge(d, 0.30)) + 0.030 * ray - 0.035 * (0.5 + 0.5 * np.sin(q * 17 + 2 * np.sin(q * 3))) * np.exp(-((d - 0.12) / 0.11) ** 2) + 0.030 * fbm(np.stack([x, z], -1), 1.1, 4)
    sheet("pillow", s, puffed, m, step=0.016)
    cord(s, 0.070, wool("pc", lin("#FFF6E6"), rnd=False, var=0.04), y=-0.03, pitch=5.4)
    n = night(col="#1F184C")
    for k, x, z in ((1.25, -0.72, 0.40), (0.92, 0.28, 0.72), (0.66, 1.02, 1.02)):
        g_ = zee().moved(x, z + 0.40, k * 0.74)
        patch("zb", [g_], n, off=0.060, y=-0.94)
        soap("z", g_, 0.12, plush("z", lin(GOLDC), var=0.02, glow=0.10), rim=0.06, y=-1.04)


def fort(up=1.0):
    """A quilt over two chairs and a light inside. Somebody is in there already."""
    W, H = 3.50, 1.84 * up
    pc = {k: CLOTH[k] for k in ("teal", "plum", "brick", "green", "wine")}
    x, z = np.meshgrid(np.linspace(-1.2, 1.2, 160), np.linspace(0.0, H - 0.1, 120), indexing="ij")
    k = np.clip(np.exp(-((x / 0.75) ** 2 + ((z - 0.30) / 0.95) ** 2)), 0, 1)[..., None] * (1.0 if up > 0.6 else 0.10)
    g = G("lit%.2f" % up)
    glow = g.finish(g.n("Emission", Color=g.attr("lamp").outputs["Color"], Strength=1.0))
    mesh("back", np.stack([x, np.full_like(x, 0.9), z], -1).reshape(-1, 3), grid_quads(160, 120), mat=glow, attrs={"lamp": (np.array(lin("#2A1233")) * (1 - k) + np.array(lin("#FF8A3C")) * k).reshape(-1, 3)})
    a, b = bang(0.98 * min(1, up + 0.1), 0.0, 0.08)
    patch("back", [a, b], night(col="#1F184C"), off=0.085, y=0.42)
    soap("oi", a, 0.24, plush("in", lin("#FFE3A0"), var=0.02, glow=0.35), rim=0.10, y=0.30)
    soap("oi", b, 0.20, plush("in2", lin("#FFE3A0"), var=0.02, glow=0.35), rim=0.10, y=0.30)
    # the curtain: patches side by side, gathered at the top and drawn back to the sides at the foot
    cl = [quilting("f%d" % i, lin(c), weave=40, bump=0.3, glow=0.04, glow_col=lin(c)) if i % 2 else printed("f%d" % i, kind, sc, ink, k_ * 0.9) for i, (c, kind, ink, k_, sc, _, _) in enumerate(pc.values())]
    cm = wool("cord", lin("#FFF1D6"), rnd=False, var=0.05)
    nv, nu = 80, 130
    for sx in (-1, 1):
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")       # u: from the middle outwards, v: downwards
        inner = 0.02 + 0.92 * np.clip((v - 0.10) / 0.90, 0, 1) ** 0.75
        outer = W / 2 + 0.06 * np.sin(np.pi * v) + 0.05 * v
        X = sx * (inner + (outer - inner) * u)
        fold = 0.075 * np.sin(u * 15 + 1.1 * np.sin(v * 2.2) + sx) * (0.35 + 0.65 * v)
        Y = -0.62 - fold - 0.10 * np.sin(np.pi * u) + 0.10 * (1 - v) * 0 + 0.35 * np.clip(u - 0.86, 0, 1) * 6 * 0.5
        Z = H * (1 - v) + 0.02 + 0.015 * np.sin(u * 15 + sx)
        q = grid_quads(nu, nv)
        o = mesh("drape", np.stack([X, Y, Z], -1).reshape(-1, 3), q if sx < 0 else q[:, ::-1], mat=cl, uv=np.stack([u * 1.7, v * 1.8], -1).reshape(-1, 2))
        cu, cv = u.ravel()[q].mean(1), v.ravel()[q].mean(1)
        o.data.polygons.foreach_set("material_index", ((cu > 0.5).astype(int) + 2 * (cv > 0.52).astype(int) + (1 if sx > 0 else 0)).astype(np.int32) % 5)
        mod(o, "SOLIDIFY", thickness=0.07, offset=0)
        e = np.stack([sx * (0.02 + 0.92 * np.clip((np.linspace(0, 1, 200) - 0.10) / 0.90, 0, 1) ** 0.75), np.interp(np.linspace(0, 1, 200), v[0], Y[0]) - 0.04, H * (1 - np.linspace(0, 1, 200)) + 0.02], -1)
        yarn("edge", e, 0.055, cm, plies=3, pitch=0.28, seg=10)
        low = np.stack([X[:, -1], Y[:, -1] - 0.03, Z[:, -1] + 0.05], -1)
        yarn("hem", resample(low, 160), 0.055, cm, plies=3, pitch=0.28, seg=10)
        st = Soup()
        for k in range(7):          # stitches along the seams between the patches
            vv = np.linspace(0.06 + k * 0.132, 0.06 + k * 0.132 + 0.085, 9)
            pu = np.full(9, int(0.5 * (nu - 1)) + 6)
            iv = np.clip((vv * (nv - 1)).astype(int), 0, nv - 1)
            p = np.stack([X[pu, iv], Y[pu, iv] - 0.065, np.interp(vv, np.linspace(0, 1, nv), Z[pu[0]])], -1)
            st.tube(p, 0.026, 8)
        st.done("st", wool("sw", lin("#FFF1D6"), rnd=False))
    # the roof: a fat quilted edge that you can land on
    n = 260
    x = np.linspace(-W / 2 - 0.06, W / 2 + 0.06, n)
    sag_ = 0.05 * np.cos(x / W * 2 * math.pi)
    prof = np.linspace(0, 2 * math.pi, 40)
    X, T = np.meshgrid(x, prof, indexing="ij")
    ends = np.clip((1 - (np.abs(X) / (W / 2 + 0.06)) ** 10), 0, 1) ** 0.5
    bump_ = 0.025 * np.abs(np.sin(X * 4.2 + 0.4)) ** 0.6
    r1, r2 = 0.17 + bump_, 0.62 + bump_
    Y = -0.06 + r2 * np.cos(T) * ends
    Z = H + 0.06 + np.repeat(sag_[:, None], 40, 1) * 0.6 + r1 * np.sin(T) * ends
    o = mesh("roof", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(n, 40), mat=cl, uv=np.stack([X, T * 0.4], -1).reshape(-1, 2))
    q = grid_quads(n, 40)
    cx = X.ravel()[q].mean(1)
    o.data.polygons.foreach_set("material_index", (np.floor((cx + 3) / 0.75).astype(int) * 2 + 1).astype(np.int32) % 5)
    t = np.linspace(-W / 2 - 0.02, W / 2 + 0.02, 300)
    for zz, yy in ((-0.07, -0.60),):
        yarn("pipe", np.stack([t, np.full(300, yy - 0.05), H + 0.06 + zz + 0.03 * np.cos(t / W * 2 * math.pi)], -1), 0.075, cm, plies=3, pitch=0.40, seg=12)


def clock():
    """An alarm clock with a fat button on top."""
    red = plush("red", lin("#E8402C"), var=0.02, glow=0.08)
    n = night(col="#1F184C")
    gold = plush("gold", lin(GOLDC), var=0.02, glow=0.08)
    body = disc(0.92, 0, 0.98, 200)
    feet = [rod((sx * 0.52, 0.36), (sx * 0.78, 0.10), 0.13, 0.11) for sx in (-1, 1)]
    bells = [turned(egg(0, 0, 0.40, 0.27), -sx * 34).moved(sx * 0.80, 1.62) for sx in (-1, 1)]
    bar = rounded(1.16, 0.30, 0.15, 0, 1.97 - 0.15)
    post = rod((0, 1.70), (0, 1.90), 0.10, 0.10)
    patch("back", [body, *feet, *bells, bar, post], n, off=0.085, y=0.16)
    for i, f in enumerate(feet):
        soap("foot%d" % i, f, 0.20, gold, rim=0.07, seed=i)
    for i, f in enumerate(bells):
        soap("bell%d" % i, f, 0.26, gold, rim=0.12, seed=i + 4)
    soap("post", post, 0.10, gold, rim=0.05)
    soap("bar", bar, 0.26, plush("bar", lin(MINTC), var=0.02, glow=0.08), rim=0.11, y=-0.04)
    soap("body", body, 0.40, red, rim=0.16, y=-0.02)
    f = plush("face", lin("#FFF8EA"), var=0.01, glow=0.12)
    cut("face", disc(0.68, 0, 0.98, 160), f, thick=0.04, y=-0.375)
    ink = enamel("ink", lin("#231B4A"), rough=0.2)
    s = Soup()
    for k in range(12):
        a = k * math.pi / 6
        r0 = 0.50 if k % 3 == 0 else 0.55
        p = np.stack([np.linspace(r0, 0.61, 6) * math.sin(a), np.full(6, -0.43), 0.98 + np.linspace(r0, 0.61, 6) * math.cos(a)], -1)
        s.tube(p, 0.028 if k % 3 == 0 else 0.018, 8)
    s.done("ticks", ink)
    for a, l, r in ((math.radians(-2), 0.46, 0.042), (math.radians(212), 0.32, 0.052)):          # seven o'clock
        tube("hand", np.stack([np.linspace(0, l * math.sin(a), 20), np.full(20, -0.47), 0.98 + np.linspace(0, l * math.cos(a), 20)], -1), r, ink, seg=12)
    place(lathe("pin", [(0.001, 0), (0.07, 0), (0.06, 0.04), (0.001, 0.05)], enamel("pin", lin("#E8402C")), seg=32), (0, -0.48, 0.98), (90, 0, 0))
    cord(disc(0.72, 0, 0.98, 160), 0.045, wool("fc", lin("#FFE0A0"), rnd=False, var=0.04), y=-0.36, pitch=5.2)


@part
def odd2():
    stage(front=0.30, ground=True, key=1.2, ground_col=(0.34, 0.26, 0.36))
    t = Tray(pitch=5, gap=0.9, width=14)
    t.cell("seat_pillow_full", 4.2, 2.6, big_pillow, bottom=-0.20)
    t.cell("seat_fort_full", 4.3, 2.5, fort, bottom=-0.14)
    t.cell("seat_fort_slack", 4.3, 2.5, lambda: fort(0.56), bottom=-0.14)
    shoot(t, "odd2", spp=64)


@part
def odd():
    stage(front=0.30, ground=True, key=1.2, ground_col=(0.34, 0.26, 0.36))
    t = Tray(pitch=5, gap=0.9, width=14)
    t.cell("seat_tin_full", 3.4, 2.4, lambda: biscuit_tin(), bottom=-0.14)
    t.cell("seat_tin_flat", 3.4, 2.4, lambda: biscuit_tin(0.36), bottom=-0.14)
    t.cell("seat_pillow_full", 4.2, 2.5, big_pillow, bottom=-0.16)
    t.cell("seat_fort_full", 4.3, 2.5, fort, bottom=-0.14)
    t.cell("seat_fort_slack", 4.3, 2.5, lambda: fort(0.56), bottom=-0.14)
    t.cell("seat_clock_full", 3.0, 2.5, clock, bottom=-0.14)
    shoot(t, "odd", spp=64)


# ------------------------------------------------------------------------------------------------ prices and counts

def edged(w, h, col, seed=0, c=0.30):
    """Price tag with a dark edge, so that it stands out on any ground."""
    s = tag_shape(w, h, c)
    patch("edge", [s], night(col="#1F184C"), off=0.085, y=0.06, seed=seed)
    swing_tag(w, h, string=0.50, col=col, seed=seed, c=c, ring="#C9633F")


@part
def prices():
    stage(front=0.75, key=1.10)
    t = Tray(gap=0.3, width=14)
    for n, w in (("price", 2.46), ("price_wide", 3.20)):
        for tint, col in (("", "#FFF2D8"), ("_gold", "#FFC23C"), ("_pink", "#FF8AA6")):
            t.cell(n + tint, w + 0.36, 2.16, lambda: edged(w, 1.22, col, seed=2), bottom=-0.76)
    # how many there are already: a round patch
    from stand import night as nt
    for n, w in (("count", 0.0), ("count_wide", 0.34)):
        s = rounded(0.80 + w, 0.80, 0.40, 0, 0, 40)

        def b():
            patch("edge", [s], nt(col="#1F184C"), off=0.075, y=0.06)
            sheet("disc", s, lambda x, z, d, q, dm: 0.10 * edge(d, 0.16), plush("cd", lin("#FFF4DE"), var=0.02, glow=0.10), step=0.0125)
            cord(s, 0.045, wool("cc", lin("#FFB938"), rnd=False, var=0.04), y=-0.02, pitch=4.8)
        t.cell(n, 1.2 + w, 1.2, b)
    shoot(t, "prices", spp=64)


# ------------------------------------------------------------------------------------------------ pictures that were not good enough

@part
def better():
    stage(front=0.40, key=1.2)
    n = night(col="#1F184C")
    t = Tray(gap=0.3, width=14)

    def shudder():
        """A toe that shivers."""
        q = Toy(n)
        toe = closed_([(-0.46, -0.78), (-0.50, -0.20), (-0.52, 0.30), (-0.36, 0.72), (0.0, 0.88), (0.36, 0.72), (0.52, 0.30), (0.50, -0.20), (0.46, -0.78), (0.0, -0.84)])
        q.add(toe, SKIN, 0.34, rim=0.14)
        for sx in (-1, 1):
            for r, h in ((0.74, 0.34), (1.00, 0.50)):
                a = np.linspace(-1, 1, 24)
                arc_ = [(sx * (r + 0.06 - 0.10 * x * x), 0.18 + h * x) for x in a]
                inn = [(sx * (r - 0.055 - 0.10 * x * x), 0.18 + (h - 0.03) * x) for x in a[::-1]]
                q.add(Shape([np.array(arc_ + inn)]), CREAMC, 0.10, rim=0.045)
        q.build()
        nail = closed_([(-0.27, 0.36), (-0.22, 0.64), (0.0, 0.73), (0.22, 0.64), (0.27, 0.36), (0.0, 0.28)])
        soap("nail", nail, 0.07, plush("nail", lin("#FFE3D2"), var=0.01, glow=0.10), rim=0.06, y=-0.30)
    t.cell("pic_shudder", 2.7, 2.3, shudder, bottom=-1.15)

    def reflex():
        q = Toy(n)
        for k, x, z, c, d in ((0.80, -0.66, -0.66, "#FFD98A", 0.18), (0.80, 0.66, -0.66, "#FFD98A", 0.18), (1.10, 0.0, -0.84, GOLDC, 0.30)):
            a, b = bang(k, x, z, lean=0)
            q.add(a, c, d).add(b, c, d * 0.75)
        q.build()
    t.cell("pic_reflex", 2.7, 2.3, reflex, bottom=-1.15)

    def loud():
        q = Toy(n)
        a, b = bang(1.14, 0, -0.86)
        q.add(a, GOLDC, 0.30).add(b, GOLDC, 0.22)
        for sx in (-1, 1):
            for r, h in ((0.62, 0.30), (0.92, 0.50)):
                s_ = np.linspace(-1, 1, 24)
                o = [(sx * (r + 0.075 - 0.13 * x * x), 0.22 + h * x) for x in s_]
                i = [(sx * (r - 0.075 - 0.13 * x * x), 0.22 + (h - 0.05) * x) for x in s_[::-1]]
                q.add(Shape([np.array(o + i)]), CREAMC, 0.12, rim=0.05)
        q.build()
    t.cell("pic_loud", 2.7, 2.3, loud, bottom=-1.15)

    def quick():
        q = Toy(n)
        a, b = bang(1.10, 0.16, -0.84, lean=0.30)
        for z, x0, x1 in ((0.42, -1.02, -0.30), (0.02, -1.16, -0.38), (-0.38, -0.98, -0.36)):
            q.add(rod((x0, z), (x1, z), 0.034, 0.095), CREAMC, 0.12, rim=0.05)
        q.add(a, GOLDC, 0.30).add(b, GOLDC, 0.22)
        q.build()
    t.cell("pic_quick", 2.7, 2.3, quick, bottom=-1.15)

    def groove():
        """A valley that somebody has run into the cloth."""
        w, top, bot = 1.14, 0.42, -0.72
        x = np.linspace(-w, w, 90)
        z = top - 0.80 * np.exp(-(x / 0.42) ** 4)
        s = Shape([np.concatenate([np.stack([x, z], -1), [(w, bot), (-w, bot)]])])
        q = Toy(n)
        q.add(polygon(s.c[0], r=0.03, n=3), "#59C7E8", 0.20, rim=0.12)
        a, b = bang(0.98, 0, -0.40)
        q.add(a, GOLDC, 0.26, y=-0.05).add(b, GOLDC, 0.20, y=-0.05)
        q.build()
    t.cell("pic_groove", 2.7, 2.3, groove, bottom=-1.15)
    shoot(t, "better", spp=64)


def closed_(pts, n=160):
    return Shape([smooth_path(np.array([(x, 0, z) for x, z in pts], float), n, closed=True)[:, [0, 2]]])


# ------------------------------------------------------------------------------------------------ the start: a curtain of ribbons

RIBBON = (("#E8402C", "gingham", "#FFF3DC"), ("#FFC23C", None, None), ("#14908C", "dots_big", "#FFF3DC"), ("#FFF1D6", "stripes_broad", "#E0442F"), ("#8A3B9C", "stars", "#FFD36B"), ("#FF7F57", None, None))


@part
def curtain():
    """Ribbons, one by one; the game lets each of them swing."""
    stage(front=0.45, key=1.15)
    t = Tray(gap=0.35, width=10)
    W, H = 0.42, 3.0
    for i, (c, kind, ink) in enumerate(RIBBON):
        def b():
            m = printed("r%d" % i, kind, c, ink, 0.55, period=0.42) if kind else quilting("r%d" % i, lin(c), weave=44, bump=0.22, glow=0.05, glow_col=lin(c), wrinkle=0.04)
            nu, nv = 240, 17
            s, v = np.linspace(0, H, nu), np.linspace(-0.5, 0.5, nv)
            S_, V = np.meshgrid(s, v, indexing="ij")
            x = V * W * (1 - 0.05 * np.sin(S_ * 2.2 + i) ** 2)
            y = -0.05 * np.sin(S_ * 2.6 + i * 1.3) + 0.07 * V * np.sin(S_ * 2.1 + i * 2.0)
            zc = H - S_ + np.where(S_ > H - 0.001, 0, 0)
            # swallow-tail at the foot
            tail = 0.16 * (1 - np.abs(V) * 2)
            zc = np.where(S_ > H - 0.5, H - S_ + tail * ((S_ - (H - 0.5)) / 0.5), zc)
            o = mesh("ribbon", np.stack([x, y, zc], -1).reshape(-1, 3), grid_quads(nu, nv)[:, ::-1], mat=m, uv=np.stack([V * W, H - S_], -1).reshape(-1, 2))
            mod(o, "SOLIDIFY", thickness=0.02, offset=0)
        t.cell("ribbon_%d" % i, 0.60, 3.14, b, bottom=-0.04)
    shoot(t, "curtain", spp=64)


@part
def rod_():
    """What the ribbons hang from."""
    stage(front=0.45, key=1.15)
    t = Tray(gap=0.35, width=10)

    def b():
        w = wood("rod", lin("#E6B67C"), scale=1.0, ring=6, axis="X")
        x = np.linspace(-1.22, 1.22, 60)
        tube("rod", np.stack([x, np.zeros(60), np.zeros(60)], -1), 0.072, w, seg=32)
        k = enamel("knob", lin("#FFF0D2"), rough=0.12)
        for sx in (-1, 1):
            place(lathe("knob", [(0.001, -0.15)] + arc(0.0, 0.0, 0.150, -75, 89, 24), k, seg=64), (sx * 1.26, 0, 0), (0, sx * 90, 0))
    t.cell("ribbon_rod", 3.0, 0.5, b)
    shoot(t, "rod", spp=64)


@part
def race():
    """The way to the finish: a line of running stitches, and the thread that is pulled through them while you run."""
    stage(front=0.50, key=1.1)
    t = Tray(gap=0.4, width=10)
    L, h = 8.0, 0.92
    s = rounded(L, h, 0.10, L / 2, h / 2 - 0.20)

    def band():
        def colour(x, z):
            a = np.clip((0.016 - np.abs(h / 2 - np.abs(z - h / 2 + 0.20) - 0.075)) / 0.008 + 0.5, 0, 1)[:, None] * ((x > 0.10) & (x < L - 0.10))[:, None]
            return np.array(lin("#352F73")) * (1 - a) + np.array(lin("#FFD98F")) * a
        sheet("band", s, lambda x, z, d, q, dm: 0.030 * edge(d, 0.05) + 0.010 * np.sin(x * 1.9 + 0.6) + 0.008 * fbm(np.stack([x, z], -1), 1.2, 3), satin_cloth("tape", "col", rough=0.55, sheen=0.5, weave=34, bump=0.35), step=0.0125, attrs={"col": colour})
    t.cell("race_band", L + 0.3, 1.25, band, left=-0.15, bottom=-0.36)

    def dashes():
        w = wool("dash", lin("#8E86CC"), rnd=False)
        so = Soup()
        for k in range(26):
            x = 0.24 + k * 0.294
            u = np.linspace(0, 1, 9)
            so.tube(np.stack([x + 0.17 * u, -0.05 - 0.030 * np.sin(np.pi * u), np.zeros(9)], -1), 0.042, 10)
        so.done("dashes", w)
    t.cell("race_dashes", L + 0.3, 0.4, dashes, left=-0.15, bottom=-0.2)

    def line(col):
        def b():
            x = np.linspace(0.16, L - 0.16, 700)
            yarn("line", np.stack([x, np.full(700, -0.08), np.zeros(700)], -1), 0.070, wool("thread", lin(col), rnd=False, var=0.04), plies=3, pitch=0.36, seg=10)
        return b
    t.cell("race_line", L + 0.3, 0.4, line("#6FE9BF"), left=-0.15, bottom=-0.2)
    t.cell("race_line_late", L + 0.3, 0.4, line("#FF7FA6"), left=-0.15, bottom=-0.2)
    t.cell("race_line_gold", L + 0.3, 0.4, line("#FFC545"), left=-0.15, bottom=-0.2)
    shoot(t, "race", spp=64)


@part
def names():
    """Cloth with the name of a thing on it, in three widths."""
    from stand import banner
    stage(front=0.42, key=1.2)
    t = Tray(gap=0.6, width=16)
    for n, w in (("name_s", 4.7), ("name_m", 6.3), ("name_l", 8.5)):
        def b():
            needle(0, -5.6, 0.30, knob=False, y=0.40)
            needle(0.02, -w / 2 - 0.50, w / 2 + 0.64, y=0.06, lie=True)
            banner(w, 1.98, seed=1)
        t.cell(n, w + 1.8, 4.2, b, left=-w / 2 - 0.82, bottom=-3.7)
    shoot(t, "names", spp=48)


@part
def plaster():
    """The name of a course under the quilt, where everything is skin: a sticking plaster. The middle may be stretched."""
    stage(front=0.42, key=1.2)
    t = Tray(gap=0.6, width=16)
    W, H = 7.4, 1.16

    def b():
        s = rounded(W, H, H / 2)
        tape = felt("tape", lin("#F0A878"), var=0.04, bump=0.12, sheen=0.5)
        soft = cotton("pad", lin("#FFF0DC"), weave=46, bump=0.35)
        edge_ = felt("edge", lin("#FFE2C0"), var=0.03, bump=0.12, sheen=0.4)
        cut("rim", s, edge_, off=0.045, thick=0.03, y=0.05)
        sheet("tape", s, lambda x, z, d, q, dm: 0.060 * edge(d, 0.06) + 0.030 * np.clip(1 - (np.abs(x) / (W / 2 - 1.18)) ** 14, 0, 1) + 0.006 * np.sin(x * 34) * np.clip((np.abs(x) - (W / 2 - 1.15)) / 0.2, 0, 1), tape, step=0.0125)
        pad = rounded(W - 2.36, H - 0.20, 0.10)
        sheet("pad", pad, lambda x, z, d, q, dm: 0.055 * edge(d, 0.05) + 0.010 * fbm(np.stack([x, z], -1), 1.6, 3), soft, step=0.0125, y=-0.085)
        hole = enamel("hole", lin("#8E4A34"), rough=0.6)
        for sx in (-1, 1):
            for i in range(4):
                for j in range(5 if i < 2 else 3 if i == 2 else 1):
                    n = 5 if i < 2 else 3 if i == 2 else 1
                    cut("h", disc(0.034, sx * (W / 2 - 1.02 + i * 0.205), (j - (n - 1) / 2) * 0.195, 24), hole, thick=0.012, round_=0.01, y=-0.062)
    t.cell("plaster", W + 0.4, H + 0.4, b)
    shoot(t, "plaster", spp=64)
