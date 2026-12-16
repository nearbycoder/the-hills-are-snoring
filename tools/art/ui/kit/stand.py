"""Things that stand in the world: footstools, Oi and the crowd, price tags, start, finish, signs."""
from kit import *


def night(name="night", col=NIGHT):
    return felt(name, lin(col), var=0.06, bump=0.4, sheen=0.35)


# ------------------------------------------------------------------------------------------------ the footstool

def stool(W=2.72, D=1.9, H=1.60, top=0.30, bulge=0.06, sag=0.0, slump=0.0, cols=("#FFE6BE", "#FFCF94", "#FFF0D8"), cc="#FFF6E2", glow=(0, 0, 0), seed=0, stitch="#FFF6E4", folds=0.0,
          puff=0.17):
    """A stuffed footstool in panels: the one in front is calm, because the picture goes there. Feet at z = 0.
    sag: how deep the seat hangs, slump: 0..1 how little stuffing there is, folds: creases of a squashed one."""
    front, side, seat = (quilting("cloth%d" % i, lin(c), weave=40, bump=0.26, glow=g_, glow_col=lin(c)) for i, (c, g_) in enumerate(zip(cols, glow)))
    cm = wool("cord", lin(cc), rnd=False, var=0.05)
    st = wool("stitch", lin(stitch), rnd=False, var=0.04)
    n = 4.2
    seam = 0.955                        # where the front panel ends
    nu, nv = 900, 90
    th = np.linspace(0, 2 * math.pi, nu + 1)

    def plan(a, b, t):
        c, s = np.cos(t), np.sin(t)
        return a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)
    per = length(np.c_[np.stack(plan(W / 2, D / 2, th), -1), th * 0])
    arc_ = np.cumsum(np.r_[0, np.hypot(*np.diff(np.stack(plan(W / 2, D / 2, th)), axis=1))]) / per * 2 * math.pi

    def around(t, freq, sd):
        """Noise along the wall that closes without a step."""
        a = np.interp(np.mod(t, 2 * math.pi), th, arc_)
        R = per / (2 * math.pi)
        return vnoise(np.stack([np.cos(a) * R + 9, np.sin(a) * R + 9], -1), freq, sd)

    def wall(t, v):
        z = v * H
        k = 1 + bulge * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.75 + slump * 0.05 * np.exp(-((v - 0.25) / 0.22) ** 2)
        tuck = 0.075 * (np.exp(-v / 0.06) + np.exp(-(1 - v) / 0.06))
        x, y = plan(W / 2 * k - tuck, D / 2 * k - tuck, t)
        f_ = (y < 0) * 1.0
        rip = around(t, 4.0, seed + 5) * 0.6 + around(t, 8.0, seed + 6) * 0.4
        g = 0.034 * rip * (np.exp(-(1 - v) * H / 0.20) + 0.8 * np.exp(-v * H / 0.18))
        dist = np.abs(np.abs(x) - seam)
        val = 0.085 * np.exp(-(dist / 0.050) ** 2) * f_ * np.sin(np.pi * np.clip(v, 0.02, 0.98)) ** 0.25
        # the stitches pull little creases out of the panels
        pull = 0.020 * np.sin(z * 21.0 + 1.0 + np.sign(x) * 0.7) * np.exp(-((dist - 0.06) / 0.12) ** 2) * f_
        low = 0.022 * fbm(np.stack([x * 1.0, z, y], -1), 1.4, seed)
        crease = folds * (0.045 * np.sin(v * 17 + 2.6 * around(t, 1.1, seed + 9)) * np.sin(np.pi * v)) + slump * 0.030 * np.sin(v * 13 + 3 * around(t, 1.3, seed + 8)) * np.exp(-v / 0.6)
        f = 1 + (g - val * 0.4 + low + crease) / np.hypot(x, y)
        x, y = x * f, y * f
        u = np.clip(1 - (np.abs(x) / seam) ** 2.3, 0, 1) ** 0.75
        w = np.clip(1 - (np.abs(np.abs(x) - (seam + W / 2) / 2) / ((W / 2 - seam) / 2 + 0.02)) ** 2.3, 0, 1) ** 0.7
        y = y - (puff * u + puff * 0.45 * w) * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.55 * f_ + val + pull
        z = z - slump * 0.10 * v * (1 + 0.6 * np.sin(x * 1.6 + 0.6)) - sag * 0.15 * np.exp(-(x / 0.8) ** 2) * v ** 3
        return np.stack([x, y, z], -1)
    U, V_ = np.meshgrid(th, np.linspace(0, 1, nv), indexing="ij")
    P = wall(U.ravel(), V_.ravel())
    q = grid_quads(nu + 1, nv)
    o = mesh("wall", P, q[:, ::-1], mat=[front, side], uv=np.stack([np.where(np.abs(P[:, 0]) < seam, P[:, 0], P[:, 1] + P[:, 0]), P[:, 2]], -1))
    mid = P[q].mean(1)
    o.data.polygons.foreach_set("material_index", (~((np.abs(mid[:, 0]) < seam) & (mid[:, 1] < 0))).astype(np.int32))
    # the seat
    R, T = np.meshgrid(np.linspace(0, 1, 70), th, indexing="ij")
    rim = wall(th, np.full(len(th), 0.999))
    rx, ry, rz = (np.repeat(rim[None, :, k], 70, 0) for k in range(3))
    k = R ** 0.9
    X, Y = rx * k, ry * k
    Z = rz + top * (1 - R ** 3.0) ** 0.75 - sag * np.exp(-((X / 0.62) ** 2 + (Y / 0.75) ** 2)) * (1 - R ** 4)
    Z += 0.030 * around(T.ravel(), 4.2, seed + 11).reshape(R.shape) * np.clip((R - 0.55) / 0.4, 0, 1) * (1 - R ** 12)
    mesh("seat", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(70, nu + 1)[:, ::-1], mat=seat, uv=np.stack([X, Y], -1).reshape(-1, 2))
    # piping round the seat and the foot
    for v, r, dz in ((0.999, 0.085, 0.0), (0.0, 0.080, 0.060)):
        c = wall(th[:-1:3], np.full(len(th[:-1:3]), v))
        c[:, 2] += dz
        ctr = c.mean(0)
        c[:, :2] = ctr[:2] + (c[:, :2] - ctr[:2]) * 1.02
        yarn("piping", c, r, cm, plies=3, pitch=r * 5.2, closed=True, seg=12)
    # stitches beside the two seams in front
    s = Soup()
    rng = np.random.default_rng(seed)
    m = max(2, int(round((H - 0.36) / 0.30)))
    ft = np.linspace(math.pi + 0.02, 2 * math.pi - 0.02, 600)
    fx = wall(ft, np.full(600, 0.5))[:, 0]
    for sx in (-1, 1):
        for j in range(m):
            v0, v1 = (0.20 + (H - 0.40) * (j + 0.17) / m) / H, (0.20 + (H - 0.40) * (j + 0.83) / m) / H
            p = wall(np.full(9, np.interp(sx * (seam + 0.12), fx, ft)), np.linspace(v0, v1, 9))
            h = np.sin(np.pi * np.linspace(0, 1, 9)) ** 0.45 * 0.056 - 0.028
            p[:, 1] -= h + 0.01
            p[:, 0] += sx * h * 0.3 + rng.normal(0, 0.006)
            s.tube(p, 0.031, 10)
    s.done("stitches", st)


NUMB = dict(cols=("#7681C8", "#525DA6", "#8E98DC"), cc="#CDB9F5", stitch="#D9D0F2")
AWAKE = dict(cols=("#FFF0D4", "#FFC585", "#FFF8E8"), cc="#FFF6E4", glow=(0.20, 0.14, 0.12))
DONE = dict(cols=("#6C5E9C", "#57497F", "#7A6CA8"), cc="#BDA6D8", stitch="#D9CDEB")


@part
def stools():
    stage(front=0.15, ground=True, key=1.15, ground_col=(0.34, 0.26, 0.36))
    t = Tray(pitch=5, gap=0.9, width=14)
    for name, kw in (("stool_awake", dict(AWAKE)), ("stool_numb", dict(NUMB)), ("stool_slack", dict(NUMB, H=1.40, top=0.06, sag=0.16, slump=1.0, seed=3, puff=0.10)),
                     ("stool_pressed", dict(AWAKE, H=0.92, top=0.14, sag=0.18, bulge=0.13, folds=0.8, W=2.78, seed=5)),
                     ("stool_dent", dict(NUMB, H=1.18, top=0.12, sag=0.20, bulge=0.11, folds=0.7, W=2.76, seed=6)), ("stool_done", dict(DONE))):
        t.cell(name, 3.3, 2.2, lambda: stool(**kw), bottom=-0.14)
    shoot(t, "stools")


# ------------------------------------------------------------------------------------------------ Oi and the crowd

DOT = 0.262


def mark(lean=0.0, k=1.0, gap=0.0, stretch=1.0):
    """Outline of the hero: a wedge with a broad flat head, and a dot. Feet at z = 0. (A round head looks like a light bulb.)"""
    w0, w1, z0, z1 = 0.19, 0.44, 0.56 + gap, 1.50 * stretch + gap
    s = polygon([(-w0, z0), (w0, z0), (w1, z1), (-w1, z1)], r=[0.15, 0.15, 0.25, 0.25], n=18)
    return s.moved(0, 0, k, lean), disc(DOT, 0, DOT).moved(0, 0, k, lean)


def hero(m, n, fz=None, eyes=None, ring=False, lean=0.0, gap=0.0, stretch=1.0, look=0.0, seed=0, k=1.0, back=0.085):
    s, d = mark(lean, k, gap, stretch)
    if ring:
        d = Shape([disc(DOT + 0.004, 0, DOT).c[0], disc(0.130, 0, DOT).c[0]]).moved(0, 0, k, lean)
    if n:
        patch("back", [s, d], n, off=back, seed=seed)
    if ring:
        o2 = soap("ring", d, 0.12, m, rim=0.05, seed=seed + 2, step=0.01, pucker=0.0)
    else:
        o2 = soap("dot", d, 0.22 * k, m, rim=0.09, seed=seed + 2)
    o1 = soap("stroke", s, 0.30 * k, m, rim=0.11, seed=seed)
    if fz:
        for o in (o1, o2):
            fuzz(o, fz, per_tile2=4200, length=0.018, r=0.0011, lay=1.0, seed=seed)
    if eyes:
        zt = 1.50 * stretch - 0.335 + gap
        for sx in (-1, 1):
            x, z = look + sx * 0.152, zt
            x += lean * z
            eye_at(x, -0.300, z, eyes)
            cheek(look * 0.7 + sx * 0.208 + lean * z, -0.262, z - 0.180)


def eye_at(x, y, z, eyes, k=1.0):
    place(lathe("eye", [(0.104 * k * math.cos(a), 0.104 * k * math.sin(a)) for a in np.linspace(-1.56, 1.56, 40)], eyes[0], seg=48), (x, y, z), (0, 0, 0), (0.86, 0.75, 1.28))
    place(lathe("spark", [(0.031 * k * math.cos(a), 0.031 * k * math.sin(a)) for a in np.linspace(-1.56, 1.56, 16)], eyes[1], seg=16), (x + 0.028 * k, y - 0.082 * k, z + 0.058 * k))


def cheek(x, y, z):
    place(lathe("cheek", [(0.058 * math.cos(a), 0.058 * math.sin(a)) for a in np.linspace(-1.56, 1.56, 24)], plush("blush", lin("#FF9C86"), var=0.02, glow=0.05), seg=32), (x, y, z), (0, 0, 0), (1.0, 0.30, 0.62))


def eye_mats():
    g = G("spark")
    return enamel("eye", (0.010, 0.008, 0.020), rough=0.05, wobble=0.0), g.finish(g.n("Emission", Color=(1, 1, 1, 1), Strength=1.8))


@part
def heroes():
    stage(front=0.40, key=1.2)
    n = night(col="#1F184C")
    cream, gold = plush("oi", lin("#FFFAF0"), var=0.012, glow=0.22), plush("gold", lin("#FFC341"), var=0.03, glow=0.08)
    f1, f2 = fibre("f1", lin("#FFFAF0")), fibre("f2", lin("#FFD98A"))
    eye = eye_mats()
    t = Tray(gap=0.35, width=12)
    box = dict(w=1.6, h=1.95, left=-0.8, bottom=-0.16)
    thin = 0.062
    t.cell("oi_right", build=lambda: hero(cream, n, f1, eye, look=0.055, back=thin), **box)
    t.cell("oi_left", build=lambda: hero(cream, n, f1, eye, look=-0.055, seed=3, back=thin), **box)
    t.cell("oi_air", build=lambda: hero(cream, n, f1, eye, look=0.055, ring=True, gap=0.05, stretch=1.03, seed=5, back=thin), **box)
    burnt = night("burnt", "#7A2E10")          # the crowd has a burnt edge
    t.cell("reflex", build=lambda: hero(gold, burnt, f2, seed=11), **box)
    t.cell("reflex_b", build=lambda: hero(gold, burnt, f2, gap=0.05, stretch=1.05, seed=13), **box)
    t.cell("reflex_quick", build=lambda: hero(gold, burnt, f2, lean=0.24, seed=17), w=1.9, h=1.95, left=-0.75, bottom=-0.16)
    shoot(t, "heroes", spp=64)


# ------------------------------------------------------------------------------------------------ price tags

def tag_shape(w, h, c=0.30):
    return polygon([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - c), (w / 2 - c * 1.1, h / 2), (-w / 2 + c * 1.1, h / 2), (-w / 2, h / 2 - c)], r=[0.07, 0.07, 0.10, 0.10, 0.10, 0.10])


def swing_tag(w=2.66, h=1.16, string=0.62, col="#FFF0D0", ring="#C9633F", seed=0, c=0.30):
    """Card with an eyelet in the middle of its upper edge and a piece of twisted string. Origin: the middle of the card."""
    card = paper("card", lin(col), var=0.035, bump=0.30)
    s = tag_shape(w, h, c)
    ez = h / 2 - 0.165
    sheet("card", s, lambda x, z, d, a, dm: 0.012 * edge(d, 0.02) + 0.020 * (x / w * 2) ** 2 + 0.012 * fbm(np.stack([x, z], -1), 0.9, seed), card, step=0.0125, back=0.018,
          dist=lambda x, z, D: np.maximum(D, 0.060 - np.hypot(x, z - ez)))
    e = enamel("eyelet", lin(ring), rough=0.30, coat=0.5, wobble=0.04)
    p = ring_xz(0.088, 0, ez, 80)
    p[:, 1] = -0.045
    tube("eyelet", p, 0.036, e, seg=16, closed=True)
    string_up((0, ez), string, ring)


def string_up(at, L, ring="#C9633F"):
    t1, t2 = wool("tw1", lin("#FFF3DC"), rnd=False), wool("tw2", lin(ring), rnd=False)
    x, z = at
    q = smooth_path(np.array([(x, 0.05, z - 0.02), (x + 0.005, -0.06, z + 0.02), (x + 0.012, -0.085, z + 0.10), (x - 0.012, -0.07, z + 0.30), (x + 0.010, -0.05, z + 0.30 + L * 0.5), (x, -0.03, z + 0.30 + L)]), 260)
    paths, rp = ply_paths(q, 0.034, 2, 0.17)
    for pp, m in zip(paths, (t1, t2)):
        tube("string", pp, rp, m, seg=10)


@part
def tags():
    stage(front=0.75, key=1.05)
    t = Tray(gap=0.3, width=12)
    t.cell("tag", 2.80, 2.10, lambda: swing_tag(), bottom=-0.66)
    t.cell("tag_wide", 3.40, 2.10, lambda: swing_tag(w=3.26, seed=2), bottom=-0.66)
    t.cell("tag_big", 3.50, 2.80, lambda: swing_tag(w=3.30, h=1.78, seed=4, c=0.36), bottom=-0.98)
    gold = quilting("goldrib", lin("#FFC247"), weave=40, bump=0.45, wrinkle=0.04)

    def tab():
        s = polygon([(-0.44, -0.33), (0.40, -0.33), (0.40, 0.33), (-0.44, 0.33)], r=[0.02, 0.10, 0.10, 0.02])
        sheet("tab", s, lambda x, z, d, a, dm: 0.05 * edge(d, 0.07) + 0.02 * np.sin(x * 4 + 1), gold, step=0.0125)
    t.cell("tab_gold", 1.0, 0.80, tab)
    shoot(t, "tags")


# ------------------------------------------------------------------------------------------------ the finish: an embroidery hoop

def band(R0, R1, d0, d1, mat, rr=0.035, n=360):
    """Wooden ring facing us, radius R0..R1, depth d0..d1."""
    prof = rounded(R1 - R0, d1 - d0, rr, (R0 + R1) / 2, (d0 + d1) / 2, 5).c[0]
    prof = np.concatenate([prof, prof[:1]])
    m = len(prof)
    t = np.linspace(0, 2 * math.pi, n + 1)
    T, K = np.meshgrid(t, np.arange(m), indexing="ij")
    r, y = prof[K, 0], prof[K, 1]
    sl = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    return mesh("band", np.stack([r * np.cos(T), y, r * np.sin(T)], -1).reshape(-1, 3), grid_quads(n + 1, m), mat=mat, uv=np.stack([T * R1, sl[K]], -1).reshape(-1, 2))


def checks(R, n, ms, r=0.020, y=0.0, pad=0.045, seed=0):
    """Round chequered flag in satin stitch; the squares lie alternately along and across, so that they catch the light in turn."""
    rng = np.random.default_rng(seed)
    cell = 2 * R / n
    soups = [Soup(), Soup()]
    k = int(round(cell / (r * 1.75)))
    for i in range(n):
        for j in range(n):
            c = (i + j) % 2
            a0, b0 = (-R + i * cell, -R + j * cell) if c == 0 else (-R + j * cell, -R + i * cell)     # a runs along the thread
            for q in range(k):
                b = b0 + (q + 0.5) * cell / k
                if abs(b) >= R:
                    continue
                e = math.sqrt(R * R - b * b)
                x0, x1 = max(a0, -e) + 0.004, min(a0 + cell, e) - 0.004
                if x1 - x0 < 0.05:
                    continue
                x0, x1 = x0 + rng.normal(0, r * 0.2), x1 + rng.normal(0, r * 0.2)
                t = np.linspace(0, 1, 9)
                h = pad * min(1, (x1 - x0) / cell) * np.sin(np.pi * t) ** 0.5 + r * np.sin(np.pi * t) ** 0.3
                u = x0 + (x1 - x0) * t
                p = np.stack([u, y - h + r, np.full(9, b)], -1) if c == 0 else np.stack([np.full(9, b), y - h + r, u], -1)
                soups[c].tube(p, r, 8, attr=rng.uniform(-0.06, 0.06))
    for s, m in zip(soups, ms):
        s.done("checks", m)


@part
def hoop():
    stage(front=0.30, key=1.15)
    t = Tray(gap=0.4, width=12)
    wd = bentwood("hoop", lin("#E9BE83"))
    wi = bentwood("hoop_in", lin("#CF9C60"))
    st = steel("screw", (0.80, 0.82, 0.88), rough=0.20)
    linen = quilting("linen", lin("#FFF1D6"), weave=34, bump=0.35)
    g1, g2 = thread("gold", lin("#FFC33F"), shine=0.7), thread("ink", lin("#2A2262"), shine=0.6)

    def build(ms):
        def b():
            band(1.335, 1.50, -0.13, 0.13, wd)
            band(1.255, 1.33, -0.085, 0.10, wi, rr=0.02)
            sheet("cloth", disc(1.29), lambda x, z, d, s, dm: 0.012 * np.sqrt(dm), linen, step=0.03, y=0.02)
            checks(1.17, 5, ms, y=-0.010)
            for sx in (-1, 1):      # the clamp on top
                sdf("lug", lambda P: sd_box(P, (sx * 0.105, 0, 1.585), (0.052, 0.115, 0.125), 0.03), (sx * 0.105 - 0.08, -0.15, 1.43), (sx * 0.105 + 0.08, 0.15, 1.74), 0.012, st)
            tube("bolt", np.stack([np.linspace(-0.24, 0.36, 20), np.zeros(20), np.full(20, 1.60)], -1), 0.036, st, seg=20)
            a = np.linspace(0, 2 * math.pi, 97)
            kn = lathe("knob", [(0.001, 0.0), (0.085, 0.0), (0.098, 0.012), (0.098, 0.165), (0.085, 0.178), (0.001, 0.178)], st, seg=96,
                       warp=lambda V: V * np.stack([1 + 0.06 * np.cos(np.arctan2(V[:, 1], V[:, 0]) * 14)] * 2 + [np.ones(len(V))], -1))
            place(kn, (0.33, 0, 1.60), (0, 90, 0))
        return b
    t.cell("hoop", 3.2, 3.5, build((g1, g2)), bottom=-1.58)
    shoot(t, "hoop", spp=64)


# ------------------------------------------------------------------------------------------------ the start: a measuring tape

@part
def start():
    stage(front=0.45, key=1.1)
    img = np.load(os.path.join(studio.RAW, "print_tape.npy"))
    W, L = 0.74, 5.2
    m = paper("tape", None, img=img, img_period=(W, L), rough=0.55, bump=0.12)
    st = steel("end", (0.80, 0.82, 0.88), rough=0.18)
    bt = enamel("button", lin("#FFF0D2"), rough=0.12, wobble=0.04, sss=0.1)
    th = wool("th", lin("#4B4583"), rnd=False)
    t = Tray(gap=0.5, width=8)

    def build(H, amp):
        def b():
            nu, nv = int(74 * H), 13
            s, v = np.linspace(0, H, nu), np.linspace(-0.5, 0.5, nv)
            S_, V = np.meshgrid(s, v, indexing="ij")
            x = V * W + amp * np.sin(S_ * 1.9 + 0.4) * (S_ / H)
            y = -0.07 * np.sin(S_ * 2.4 + 0.5) * (0.3 + S_ / H) - 0.05 * (V * 2) ** 2 + 0.05 * V * np.sin(S_ * 1.5)
            o = mesh("tape", np.stack([x, y, H - S_], -1).reshape(-1, 3), grid_quads(nu, nv)[:, ::-1], mat=m, uv=np.stack([(V + 0.5) * W, L - S_], -1).reshape(-1, 2))
            mod(o, "SOLIDIFY", thickness=0.025, offset=0)
            e = amp * math.sin(H * 1.9 + 0.4)
            sdf("clip", lambda P: sd_box(P, (e + 0.01, y[-1, 6] - 0.03, 0.075), (W / 2 + 0.035, 0.085, 0.078), 0.04), (e - 0.5, -0.4, -0.03), (e + 0.5, 0.3, 0.2), 0.01, st)
            sew_button(0.17, bt, th, (amp * math.sin(0.4) * 0.0, -0.10, H - 0.17))
        return b
    t.cell("start_tape", 1.10, 3.10, build(2.98, 0.035), bottom=-0.04)
    t.cell("start_tape_long", 1.10, 4.10, build(3.98, 0.040), bottom=-0.04)
    shoot(t, "start")


def sew_button(R, mat, th, at, holes=4, deg=0):
    """Round button facing us, sewn on with a cross."""
    def f(P):
        r = np.hypot(P[:, 0], P[:, 2])
        d = sd_cyl(P, (0, 0, 0), R, R * 0.20, R * 0.16, axis=1)
        d = smax(d, -(np.hypot(np.maximum(r - R * 0.58, 0), P[:, 1] + R * 0.27) - R * 0.15), R * 0.06)
        for k in range(holes):
            a = 2 * math.pi * (k + 0.5) / holes + math.radians(deg)
            d = smax(d, -(np.hypot(P[:, 0] - R * 0.27 * math.cos(a), P[:, 2] - R * 0.27 * math.sin(a)) - R * 0.11), R * 0.04)
        return d
    e = R * 1.08
    o = sdf("button", f, (-e, -R * 0.3, -e), (e, R * 0.3, e), R / 30, mat)
    s = Soup()
    for k in range(holes // 2):
        a = 2 * math.pi * (k + 0.5) / holes + math.radians(deg)
        p = np.array([math.cos(a), 0, math.sin(a)]) * R * 0.27
        for off in (-0.5, 0.5):
            t = np.linspace(-1.05, 1.05, 24)
            q = p * t[:, None] + np.array([-math.sin(a), 0, math.cos(a)]) * off * R * 0.11
            q[:, 1] = -R * 0.11 + R * 0.28 * np.clip(np.abs(t), 0, 1.05) ** 8 - k * R * 0.05
            s.tube(q, R * 0.055, 8)
    h = s.done("thread", th)
    return group([o, h], loc=at)


@part
def numbers_of_courses():
    """Covered button that carries the number of the course (live text)."""
    from glass import covered
    stage(front=0.35, key=1.2)
    t = Tray(gap=0.3, width=8)
    t.cell("disc_no", 1.5, 1.5, lambda: covered(0.56, "#3B3580", "#FFDDA0", high=0.24, rimr=0.06))
    shoot(t, "numbers_of_courses")


# ------------------------------------------------------------------------------------------------ signs: two layers of felt on a knitting needle
# No cords here: cord is the edge of ground you can stand on.

def needle(x, z0, z1, r=0.062, knob=True, y=0.22, lie=False):
    """Knitting needle; lie: it lies across, from x = z0 (knob) to z1 (point) at the height x."""
    w = wood("needle", lin("#E6B67C"), scale=1.0, ring=6, axis="X" if lie else "Z")
    t = np.linspace(0, 1, 60)
    u = z0 + (z1 - z0) * t
    k = enamel("knob", lin("#FFF0D2"), rough=0.12)
    ball = lathe("knob", [(0.001, -0.15)] + arc(0.0, 0.0, 0.150, -75, 89, 24), k, seg=64)
    if lie:
        rr = r * np.clip((1 - t) / 0.06 + 0.12, 0, 1) ** 0.8
        tube("needle", np.stack([u, np.full(60, y), np.full(60, x)], -1), rr, w, seg=32)
        place(ball, (z0, y, x), (0, -90, 0))
    else:
        tube("needle", np.stack([np.full(60, x), np.full(60, y), u], -1), r, w, seg=32)
        if knob:
            place(ball, (x, y, z1))
        else:
            ball.hide_render = True


def layered(shape, top="#2E276C", under="#FFD596", off=0.085, y=0.0, seed=0, wave=None, tooth=0.15, amp=0.042):
    """Night-blue felt on a light piece that was cut with pinking shears. wave(x, z): how far the cloth comes forward."""
    a, b = night("signtop", top), felt("signlow", lin(under), var=0.05, bump=0.35, sheen=0.4)
    wv = wave or (lambda x, z: 0 * x)
    sheet("low", pinked(shape, off, amp, tooth), lambda x, z, d, s, dm: 0.035 * edge(d, 0.03) + wv(x, z), b, step=0.0125, y=y + 0.05)
    sheet("top", shape, lambda x, z, d, s, dm: 0.055 * edge(d, 0.045) + 0.010 * (fbm(np.stack([x, z], -1), 1.1, seed) + 0.6) + wv(x, z), a, step=0.016, y=y - 0.005)


def banner(w, h, seed=0, drop=0.20, wave=None):
    """Cloth hanging from a needle that lies across; its foot is cut in shallow waves. Returns its outline and how far it comes forward."""
    n = 3
    x = np.linspace(-w / 2, w / 2, 121)
    z = -h - drop * np.abs(np.sin(np.pi * n * (x / w + 0.5))) ** 0.8
    s = Shape([np.concatenate([np.stack([x, z], -1), [(w / 2, 0.0), (-w / 2, 0.0)]])])
    f = wave or (lambda a, b: 0.055 * np.sin(a / w * 2 * math.pi * 2.5 + 0.6) * np.clip(0.25 - b / h * 0.75, 0, 1.2))
    layered(s, seed=seed, wave=f, off=0.075)
    # the part that goes round the needle
    nu, nv = 160, 24
    a, t = np.linspace(-w / 2 + 0.02, w / 2 - 0.02, nu), np.linspace(-0.5, 1.0, nv) * math.pi
    A, T = np.meshgrid(a, t, indexing="ij")
    R = 0.125
    mesh("fold", np.stack([A, 0.06 - R * np.cos(T - math.pi / 2 * 0), R * np.sin(T) + 0.02], -1).reshape(-1, 3), grid_quads(nu, nv), mat=night("fold", "#2E276C"), uv=np.stack([A, T * R], -1).reshape(-1, 2))
    return s, f


@part
def signs():
    stage(front=0.42, key=1.2)
    t = Tray(gap=0.6, width=18)

    def focus():
        needle(0, -5.6, 0.30, knob=False, y=0.40)
        needle(0.02, -4.75, 4.90, y=0.06, lie=True)
        banner(8.5, 1.98, seed=1)
    t.cell("sign_focus", 10.2, 4.2, focus, left=-5.05, bottom=-3.7)

    def arrow():
        needle(-0.15, -3.4, 0.5, knob=False)
        layered(polygon([(-2.10, -1.0), (1.36, -1.0), (2.0, 0.0), (1.36, 1.0), (-2.10, 1.0)], r=[0.22, 0.16, 0.14, 0.16, 0.22]), seed=2)
    t.cell("sign_start", 4.6, 4.7, arrow, left=-2.35, bottom=-3.4)

    def flag():
        needle(0, -1.05, 3.66, y=0.14)
        layered(polygon([(-0.10, 1.35), (3.10, 1.35), (2.66, 2.20), (3.10, 3.05), (-0.10, 3.05)], r=[0.05, 0.08, 0.10, 0.08, 0.05]), seed=3, wave=lambda x, z: 0.06 * np.sin(x * 2.3 + 0.8) * np.clip(x, 0, 1))
    t.cell("sign_flag", 3.8, 5.0, flag, left=-0.35, bottom=-1.1)
    shoot(t, "signs", spp=48)
