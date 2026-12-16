"""Things that hang in front of the picture: the zip that shows how far you are, ribbons, keys, tapes, labels, buttons."""
from kit import *


def night(name="night", col=NIGHT):
    return felt(name, lin(col), var=0.06, bump=0.4, sheen=0.35)


def satin_cloth(name, attr=None, col=None, rough=0.34, sheen=0.5, weave=60, bump=0.10, glow=0.0):
    """Ribbon: smooth, with broad soft lights in its waves."""
    g = G(name)
    c = g.uv()
    s = g.n("SeparateXYZ", g.map(c, weave))
    rib = g.math("ABSOLUTE", g.mad(g.math("FRACT", s.outputs[0]), 2.0, -1.0))
    b = g.attr(attr).outputs["Color"] if attr else (*col, 1)
    t = g.mul(g.mad(rib, 0.07, 0.95), g.mad(g.noise(2.6, 3, 0.6, dist=0.4), 0.10, 0.95))
    base = g.mix(1.0, b, g.n("CombineColor", t, t, t).outputs[0], "MULTIPLY")
    return g.finish(g.pbr(Base_Color=base, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=0.4, Sheen_Tint=(0.9, 0.88, 1.0), Specular_IOR_Level=0.5,
                          Normal=g.bump(rib, bump, 0.006), **(dict(Emission_Color=tuple(col), Emission_Strength=glow) if glow and col is not None else {})))


# ------------------------------------------------------------------------------------------------ the zip

ZL = 7.6            # its length
ZP = 0.27           # from tooth to tooth: few and fat, so that they can still be seen on a phone


def mouth(x, xs, G=0.66):
    """How far the zip gapes at x when the slider is at xs: sewn shut at the left end, closed from the slider on."""
    G = G * (1 - math.exp(-xs / 1.15)) if xs > 0.02 else 0.0
    w = max(min(1.15, xs / 2), 1e-3)
    d = np.minimum(x, xs - x)
    t = np.clip(d / w, 0, 1)
    return G * (t * t * (3 - 2 * t)) ** 0.72


def tooth(mat):
    """One chunky tooth that points down, its root at z = 0."""
    h = ZP * 0.5 * 0.80

    def f(P):
        d = sd_box(P, (0, 0, 0.000), (h * 0.92, 0.080, 0.125), 0.034)
        d = smin(d, sd_box(P, (0, 0, 0.095), (h, 0.100, 0.040), 0.034), 0.018)
        return smin(d, sd_ellipsoid(P, (0, -0.01, -0.105), (h * 1.0, 0.098, 0.062)), 0.018)
    return sdf("tooth", f, (-0.17, -0.15, -0.20), (0.17, 0.15, 0.17), 0.008, mat)


def zip_slider(x, steel_, gold, tilt=0.0, y=0.0):
    """Body and pull; the pull hangs straight down whatever happens."""
    before = set(bpy.context.scene.objects)
    s = polygon([(-0.34, -0.31), (0.30, -0.22), (0.36, 0.0), (0.30, 0.22), (-0.34, 0.31), (-0.27, 0.0)], r=[0.10, 0.10, 0.12, 0.10, 0.10, 0.16])
    sheet("slider", s, lambda a, b, d, q, dm: 0.10 * edge(d, 0.10) + 0.02 * np.sqrt(dm), steel_, step=0.0075, y=y - 0.12, back=0.05)
    tube("bridge", np.stack([np.linspace(-0.17, 0.19, 40), y - 0.22 - 0.13 * np.sin(np.linspace(0, math.pi, 40)) ** 0.5, np.zeros(40)], -1), 0.050, steel_, seg=20)
    p = polygon([(-0.115, 0.10), (-0.185, -0.74), (0.185, -0.74), (0.115, 0.10)], r=[0.11, 0.17, 0.17, 0.11], n=14)
    hole = lambda a, b, D: smax(np.maximum(D, 0.050 - np.hypot(a, b + 0.015)), 0.060 - np.hypot(np.maximum(np.abs(a) - 0.035, 0), b + 0.55), 0.01)
    o = sheet("pull", p, lambda a, b, d, q, dm: 0.060 * edge(d, 0.06), gold, step=0.0075, dist=hole, back=0.03)
    place(o, (0.02, y - 0.33, -0.03), (0, tilt, 0))
    return group([o for o in bpy.context.scene.objects if o not in before], loc=(x, 0, 0), scale=0.88)


def zip_mats(lining="#FFB42E", tape=NIGHT, line="#FFD98F"):
    return dict(tape=satin_cloth("ztape", "col", rough=0.55, sheen=0.5, weave=34, bump=0.35), st=steel("teeth", (0.86, 0.86, 0.90), rough=0.20),
                gold=enamel("pull", lin("#FFB62E"), rough=0.10, wobble=0.04), lin=satin_cloth("lining", col=lin(lining), rough=0.36, sheen=0.3, weave=40, bump=0.12, glow=0.42),
                cord=wool("zcord", lin(line), rnd=False), col=lin(tape), line=lin(line))


def zip_top(m, L=ZL, h=0.94):
    """Upper half: never moves, carries the writing. The line of the teeth is z = 0."""
    s = rounded(L, h, (0.02, 0.10, 0.16, 0.16), L / 2, 0.07 + h / 2)

    def colour(x, z):
        e = h + 0.07 - z
        a = np.clip((0.018 - np.abs(e - 0.085)) / 0.006 + 0.5, 0, 1)[:, None]
        return m["col"] * (1 - a) + m["line"] * a
    sheet("top", s, lambda x, z, d, q, dm: 0.030 * edge(d, 0.05) + 0.016 * np.sin(x * 1.9 + 0.6) * np.sin(np.pi * (z / h)) + 0.010 * fbm(np.stack([x, z], -1), 1.2, 3), m["tape"], attrs={"col": colour}, step=0.02)


def zipper(p, m, L=ZL, low=0.36, G=0.66, slider=True, h=0.94, tilt=0.0):
    """The whole zip, opened to p (0..1)."""
    x0, x1 = 0.22, L - 0.30
    xs = x0 + p * (x1 - x0)
    zip_top(m, L, h)
    f = lambda x: mouth(np.asarray(x, float) - x0, xs - x0, G)
    x = np.linspace(0, L, 900)
    path = np.stack([x, -f(x)], -1)
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([t[:, 1], -t[:, 0]], -1)           # points down
    sl = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    # lower half
    v = np.linspace(0.07, 0.07 + low, 22)
    I, V = np.meshgrid(np.arange(len(x)), v, indexing="ij")
    X, Z = path[I, 0] + n[I, 0] * V, path[I, 1] + n[I, 1] * V
    e = np.clip((V - 0.07) / low, 0, 1)
    open_ = f(x)[I] / G
    Y = -0.03 - 0.05 * open_ - 0.025 * np.sin(np.pi * e) ** 0.6 + 0.035 * np.clip((e - 0.85) / 0.15, 0, 1) ** 2 + 0.018 * np.sin(X * 3.1 + 1) * e
    a = np.clip((0.018 - np.abs(0.07 + low - V - 0.075)) / 0.006 + 0.5, 0, 1).reshape(-1, 1)
    o = mesh("low", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(len(x), len(v)), mat=m["tape"], uv=np.stack([X, Z], -1).reshape(-1, 2), attrs={"col": m["col"] * (1 - a) + m["line"] * a})
    mod(o, "SOLIDIFY", thickness=0.03, offset=0)
    # cords that carry the teeth
    i = (x > 0.08) & (x < L - 0.10)
    yarn("cord", np.stack([x, np.full(len(x), -0.05), np.full(len(x), 0.105)], -1)[i], 0.030, m["cord"], plies=2, pitch=0.15, seg=8)
    q = path + n * 0.105
    yarn("cord", np.stack([q[:, 0], -0.06 - 0.05 * f(x) / G, q[:, 1]], -1)[i], 0.030, m["cord"], plies=2, pitch=0.15, seg=8)
    # teeth
    up, dn = tooth(m["st"]), tooth(m["st"])
    k = np.arange(x0 - 0.1, x1 + 0.12, ZP)
    copies(up, [(a, -0.055, 0.0) for a in k])
    k = np.arange(x0 - 0.1 + ZP / 2, np.interp(x1 + 0.12, x, sl), ZP)
    px, pz = np.interp(k, sl, x), np.interp(k, sl, path[:, 1])
    ang = np.degrees(np.arctan2(np.interp(k, sl, t[:, 1]), np.interp(k, sl, t[:, 0])))
    copies(dn, [(a, -0.055 - 0.05 * b, c) for a, b, c in zip(px, f(px) / G, pz)], [(0, 180 - w, 0) for w in ang])
    # what shines through
    if p > 0.004:
        xx = np.linspace(x0 - 0.15, xs + 0.1, 400)
        vv = np.linspace(0, 1, 30)
        A, B = np.meshgrid(xx, vv, indexing="ij")
        top, bot = 0.12, -f(xx) - 0.14
        Z = top + (bot[:, None] - top) * B
        Y = 0.12 - 0.05 * np.sin(np.pi * B) + 0.028 * np.sin(A * 7.0 + 1.5 * np.sin(A * 1.3)) * np.sin(np.pi * np.clip(B * 1.1, 0, 1))
        mesh("lining", np.stack([A, Y, Z], -1).reshape(-1, 3), grid_quads(len(xx), len(vv)), mat=m["lin"], uv=np.stack([A, Z], -1).reshape(-1, 2))
    # stops
    for a in (0.10, L - 0.12):
        sdf("stop", lambda P: sd_box(P, (a, -0.06, 0), (0.055, 0.10, 0.16), 0.04), (a - 0.1, -0.2, -0.2), (a + 0.1, 0.1, 0.2), 0.01, m["st"])
    if slider:
        zip_slider(xs, m["st"], m["gold"], tilt)


def hang(xs, z0, z1, mat, r=0.026, y=0.06):
    for x in xs:
        yarn("string", np.stack([np.full(60, x), np.full(60, y), np.linspace(z0, z1, 60)], -1), r, mat, plies=2, pitch=0.16, seg=8)


@part
def zips():
    stage(front=0.50, key=1.1)
    t = Tray(gap=0.5, width=17)
    m = zip_mats()
    box = dict(w=8.2, h=2.46, left=-0.3, bottom=-1.28)
    for n, p in (("zip_0", 0.0), ("zip_10", 0.10), ("zip_35", 0.35), ("zip_40", 0.40), ("zip_74", 0.74), ("zip_100", 1.0)):
        t.cell(n, build=lambda: zipper(p, m), **box)
    shoot(t, "zips")


@part
def zip_parts():
    """The zip in pieces for the game: upper half and lower half are straight strips (the lower one is bent by its mesh), lining, slider."""
    stage(front=0.50, key=1.1)
    t = Tray(gap=0.4, width=10)
    m = zip_mats()
    n = int(round(ZL / ZP))

    def top():
        zip_top(m)
        yarn("cord", np.stack([np.linspace(0.08, ZL - 0.10, 500), np.full(500, -0.05), np.full(500, 0.105)], -1), 0.030, m["cord"], plies=2, pitch=0.15, seg=8)
        copies(tooth(m["st"]), [(0.12 + i * ZP, -0.055, 0.0) for i in range(n)])

    def low(h=0.36):
        s = rounded(ZL, h, 0.02, ZL / 2, -0.07 - h / 2)

        def colour(x, z):
            a = np.clip((0.018 - np.abs(0.07 + h + z - 0.075)) / 0.006 + 0.5, 0, 1)[:, None]
            return m["col"] * (1 - a) + m["line"] * a
        sheet("low", s, lambda x, z, d, q, dm: 0.030 * edge(d, 0.05), m["tape"], attrs={"col": colour}, step=0.02)
        yarn("cord", np.stack([np.linspace(0.08, ZL - 0.10, 500), np.full(500, -0.05), np.full(500, -0.105)], -1), 0.030, m["cord"], plies=2, pitch=0.15, seg=8)
        copies(tooth(m["st"]), [(0.12 + (i + 0.5) * ZP, -0.055, 0.0) for i in range(n)], [(0, 180, 0)] * n)

    def lining():
        x, v = np.linspace(0, ZL, 400), np.linspace(0, 1, 30)
        A, B = np.meshgrid(x, v, indexing="ij")
        mesh("lining", np.stack([A, 0.12 + 0.028 * np.sin(A * 7.0 + 1.5 * np.sin(A * 1.3)) * np.sin(np.pi * np.clip(B * 1.1, 0, 1)), 0.1 - B * 1.1], -1).reshape(-1, 3), grid_quads(400, 30), mat=m["lin"], uv=np.stack([A, B], -1).reshape(-1, 2))
    t.cell("zip_part_top", ZL + 0.2, 1.3, top, left=-0.1, bottom=-0.20)
    t.cell("zip_part_low", ZL + 0.2, 0.8, low, left=-0.1, bottom=-0.60)
    t.cell("zip_part_lining", ZL + 0.2, 1.2, lining, left=-0.1, bottom=-1.05)
    t.cell("zip_part_slider", 1.0, 1.4, lambda: zip_slider(0, m["st"], m["gold"]), left=-0.5, bottom=-0.95)
    shoot(t, "zip_parts")


@part
def zip_sliders():
    """The same zip as a slider in the settings: lined with cream, the pull as well."""
    stage(front=0.50, key=1.1)
    t = Tray(gap=0.5, width=17)
    m = zip_mats(lining="#FFE9C4")
    m["gold"] = enamel("pull", lin("#FFF0D2"), rough=0.12, wobble=0.04)
    for n, p in (("slide_20", 0.20), ("slide_55", 0.55), ("slide_70", 0.70), ("slide_85", 0.85), ("slide_0", 0.0), ("slide_100", 1.0)):
        t.cell(n, 8.2, 1.9, lambda: zipper(p, m, h=0.40, G=0.50, low=0.30), left=-0.3, bottom=-1.22)
    shoot(t, "zip_sliders")


# ------------------------------------------------------------------------------------------------ ribbons and labels

def zigzag(h, n, depth, x, side):
    """Pinked end of a ribbon: points from the bottom up."""
    out = []
    for k in range(2 * n + 1):
        out.append((x + side * (depth if k % 2 else 0.0), -h / 2 + h * k / (2 * n)))
    return out


def ribbon_shape(w, h, n=5, depth=0.10, left=True, right=True):
    a = zigzag(h, n, depth, w / 2, 1) if right else [(w / 2, -h / 2), (w / 2, h / 2)]
    b = zigzag(h, n, depth, -w / 2, -1)[::-1] if left else [(-w / 2, h / 2), (-w / 2, -h / 2)]
    p = a + b
    return polygon(p, r=[0.012] * len(p), n=3)


def ribbon(w, h, col=NIGHT, line="#FFD98F", n=5, wave=0.02, seed=0, left=True, right=True, at=0.075, lw=0.030, mat=None, freq=1.7):
    """Ribbon lying flat, the ends cut with pinking shears, a fine light line woven in along both edges."""
    s = ribbon_shape(w, h, n, 0.10, left, right)
    c, l = lin(col), lin(line)

    def colour(x, z):
        a = np.clip((lw / 2 - np.abs(h / 2 - np.abs(z) - at)) / 0.008 + 0.5, 0, 1)[:, None]
        return c * (1 - a) + l * a
    mt = mat or satin_cloth("ribbon", "col")
    f = lambda x, z, d, q, dm: 0.020 * edge(d, 0.03) + wave * (np.sin(x * freq + 0.5 * z + seed) + 0.5 * np.sin(x * freq * 2.2 + 1.3 * seed - 0.8 * z))
    return sheet("ribbon", s, f, mt, step=0.02, attrs={"col": colour}, back=0.015)


@part
def ribbons():
    stage(front=0.55, key=1.1)
    t = Tray(gap=0.35, width=14)
    t.cell("ribbon", 6.4, 1.0, lambda: ribbon(6.0, 0.76))
    t.cell("ribbon_cream", 6.4, 1.1, lambda: ribbon(6.0, 0.84, col="#FFF1D8", line="#6A62B4", seed=2))
    t.cell("sash", 9.6, 3.3, lambda: ribbon(9.4, 3.06, n=13, wave=0.03, seed=1, right=False, at=0.13, lw=0.045, freq=0.9), left=-4.8)
    cream = satin_cloth("label", "col", rough=0.5, weave=44, bump=0.2)
    th = wool("th", lin("#4B4583"), rnd=False)

    def label(w, h=0.92):
        """Care label: washing instructions for the player."""
        def b():
            s = rounded(w, h, 0.045)
            c, l = lin("#FFF3DC"), lin("#6A62B4")

            def colour(x, z):
                a = np.clip((0.014 - np.abs(h / 2 - np.abs(z) - 0.10)) / 0.008 + 0.5, 0, 1)[:, None]
                return c * (1 - a) + l * a
            # both ends are folded under: they are rounder and thicker than the long edges
            sheet("label", s, lambda x, z, d, q, dm: 0.018 * edge(d, 0.02) + 0.055 * edge(w / 2 - np.abs(x), 0.06) + 0.012 * np.sin(x * 1.6 + 0.4), cream, step=0.02, attrs={"col": colour})
            so = Soup()
            for sx in (-1, 1):
                for k in range(4):
                    z0 = -h / 2 + 0.17 + k * (h - 0.34) / 4 + 0.02
                    z1 = z0 + (h - 0.34) / 4 - 0.04
                    z = np.linspace(z0, z1, 9)
                    so.tube(np.stack([np.full(9, sx * (w / 2 - 0.15)), -0.085 - 0.030 * np.sin(np.pi * np.linspace(0, 1, 9)) ** 0.5, z], -1), 0.022, 8)
            so.done("st", th)
        return b
    t.cell("label", 7.0, 1.2, label(6.7))
    t.cell("label_small", 3.4, 1.2, label(3.1))
    shoot(t, "ribbons")


# ------------------------------------------------------------------------------------------------ keys: little cushions

def key(w, h=0.80, pressed=False, top="#FFF3DC", under="#E8A86C"):
    a = sateen("key", lin(top), rough=0.6, weave=52, bump=0.2, glow=0.05)
    b = felt("under", lin(under), var=0.06, bump=0.4)
    dz = 0.035 if pressed else 0.12
    cut("under", rounded(w, h, 0.24, 0, -0.12), b, thick=0.06, round_=0.06, y=0.05)
    stuffed("key", rounded(w - 0.02, h - 0.02, 0.23, 0, -0.12 + dz), 0.10 if pressed else 0.15, a, w=0.15, plain=0.75, pucker=0.010, seed=int(w * 10), y=0.0)


@part
def keys():
    stage(front=0.50, key=1.1)
    t = Tray(gap=0.35, width=12)
    for n, w in (("key", 0.92), ("key_mid", 1.70), ("key_wide", 1.86)):
        t.cell(n, w + 0.24, 1.14, lambda: key(w), bottom=-0.63)
        t.cell(n + "_down", w + 0.24, 1.14, lambda: key(w, pressed=True), bottom=-0.63)
    shoot(t, "keys")


# ------------------------------------------------------------------------------------------------ the tape of the race

@part
def race():
    stage(front=0.50, key=1.1)
    img = np.load(os.path.join(studio.RAW, "print_race.npy"))
    L, W = 7.7, 0.86
    m = paper("tape", None, img=img, img_period=(L, W), rough=0.55, bump=0.12)
    st = steel("end", (0.84, 0.84, 0.90), rough=0.18)
    t = Tray(gap=0.4, width=10)

    def b():
        nu, nv = 400, 13
        x, v = np.linspace(0, L - 0.02, nu), np.linspace(0, W, nv)
        X, V = np.meshgrid(x, v, indexing="ij")
        y = -0.03 * np.sin(X * 1.5 + 0.4) - 0.04 * np.sin(np.pi * V / W)
        o = mesh("tape", np.stack([X, y, V], -1).reshape(-1, 3), grid_quads(nu, nv), mat=m, uv=np.stack([X, V], -1).reshape(-1, 2))
        mod(o, "SOLIDIFY", thickness=0.025, offset=0)
        for a in (0.05, L - 0.07):
            sdf("clip", lambda P: sd_box(P, (a, -0.02, W / 2), (0.075, 0.055, W / 2 + 0.03), 0.035), (a - 0.12, -0.1, -0.06), (a + 0.12, 0.08, W + 0.06), 0.01, st)
    t.cell("race_tape", 8.0, 1.06, b, left=-0.15, bottom=-0.10)
    shoot(t, "race")


# ------------------------------------------------------------------------------------------------ covered buttons (phones), toggle, rosette, pillow

def covered(R, col, rim, sign=None, pressed=False, seed=0, signcol="#FFF3DC", high=0.52, rimr=0.085):
    """Button covered with cloth: a high dome with gathers at its edge, cord round it, the sign sewn on as a little cushion."""
    c = quilting("cover", lin(col), weave=34, bump=0.3)
    k = wool("rim", lin(rim), rnd=False, var=0.05)
    D = 0.20 if pressed else high
    s = disc(R)
    up = lambda x, z: D * np.sqrt(np.clip(1 - (np.hypot(x, z) / (R * 1.02)) ** 2.4, 0, 1))

    def h(x, z, d, q, dm):
        a = np.arctan2(z, x)
        g = vnoise(np.stack([np.cos(a), np.sin(a)], -1) * 7.0, 1.0, seed) * 0.040 * np.clip(np.hypot(x, z) / R - 0.62, 0, 1) / 0.38
        return np.maximum(up(x, z) + g * edge(d, 0.1), 0)
    sheet("cover", s, h, c, step=0.02)
    cord(s, rimr, k, y=-0.01, pitch=5.2)
    if sign is not None:
        n = night("signback", "#1F184C")
        p = plush("sign", lin(signcol), var=0.02, glow=0.08)
        lift = lambda o, e: _press_on(o, up, e)
        lift(patch("signback", [sign], n, off=0.075, thick=0.03, y=0.0), 0.01)
        lift(soap("sign", sign, 0.15, p, rim=0.08, y=0.0), 0.04)


def _press_on(o, up, e):
    """Lays a flat piece on the dome."""
    P, _ = coords(o)
    P[:, 1] -= up(P[:, 0], P[:, 2]) + e
    o.data.vertices.foreach_set("co", P.astype(np.float32).ravel())
    o.data.update()


def arrow_shape(k=1.0, deg=0.0):
    p = np.array([(0.56, 0.0), (0.02, 0.52), (0.02, 0.21), (-0.52, 0.21), (-0.52, -0.21), (0.02, -0.21), (0.02, -0.52)]) * k
    s = polygon(p, r=[0.06, 0.06, 0.03, 0.07, 0.07, 0.03, 0.06])
    a = math.radians(deg)
    R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    return Shape([s.c[0] @ R])


@part
def phone():
    stage(front=0.35, key=1.15)
    t = Tray(gap=0.3, width=12)
    pause = Shape([rounded(0.24, 0.92, 0.07, -0.24).c[0], rounded(0.24, 0.92, 0.07, 0.24).c[0]])
    from stand import tag_shape  # noqa: F401
    start = Shape([arrow_shape(0.86, 180).moved(0.14, 0).c[0], rounded(0.16, 0.92, 0.05, -0.52).c[0]])
    for n, R, sign in (("thumb_left", 1.18, arrow_shape(1.05, 180)), ("thumb_right", 1.18, arrow_shape(1.05, 0)), ("thumb_jump", 1.34, arrow_shape(1.25, 90)),
                       ("thumb_pause", 0.86, pause.moved(0, 0, 0.86)), ("thumb_start", 0.86, start.moved(0.04, 0, 0.82))):
        t.cell(n, 2 * R + 0.4, 2 * R + 0.4, lambda: covered(R, "#3B3580", "#FFDDA0", sign))
    t.cell("thumb_jump_down", 2 * 1.34 + 0.4, 2 * 1.34 + 0.4, lambda: covered(1.34, "#3B3580", "#FFDDA0", arrow_shape(1.25, 90), pressed=True))
    shoot(t, "phone")


@part
def extras():
    """Rosette of a record, pillow the giant mumbles into, button and buttonhole."""
    from stand import sew_button
    stage(front=0.40, key=1.15)
    t = Tray(gap=0.4, width=14)
    gold = satin_cloth("rgold", col=lin("#FFB833"), rough=0.36, weave=50, bump=0.15, glow=0.04)
    cream = satin_cloth("rcream", col=lin("#FFF1D8"), rough=0.45, weave=50, bump=0.15)
    n_ = night()

    def rosette():
        def ring(R0, R1, n, y, depth, mat, sd):
            a = np.linspace(0, 2 * math.pi, n * 24 + 1)
            r = np.linspace(0, 1, 18)
            A, B = np.meshgrid(a, r, indexing="ij")
            w = A * n / (2 * math.pi)
            f = np.abs((w % 1.0) * 2 - 1)
            f = f ** 0.8
            tw = 0.35 * (w % 1.0) / n * 2 * math.pi * B
            R_ = R0 + (R1 - R0) * B + 0.05 * np.cos(A * n) * B
            Y = y - depth * f * (0.25 + 0.75 * B) - 0.03 * B
            mesh("pleats", np.stack([R_ * np.cos(A + tw), Y, R_ * np.sin(A + tw)], -1).reshape(-1, 3), grid_quads(len(a), len(r)), mat=mat, uv=np.stack([A * R1, R_], -1).reshape(-1, 2))
        for sx, ang in ((-1, 14), (1, -12)):
            s = polygon([(-0.36, 0.0), (-0.40, -2.35), (0.0, -2.02), (0.40, -2.35), (0.36, 0.0)], r=[0.02, 0.03, 0.03, 0.03, 0.02])
            o = sheet("tail", s, lambda x, z, d, q, dm: 0.02 + 0.05 * np.sin(z * 2.4 + sx), gold, step=0.025, y=0.16)
            place(o, (sx * 0.34, 0, -0.55), (0, ang, 0))
        ring(0.55, 1.50, 26, 0.06, 0.17, gold, 1)
        ring(0.50, 1.18, 24, -0.10, 0.12, cream, 2)
        stuffed("centre", disc(0.86), 0.16, n_, w=0.22, plain=0.6, pucker=0.0, y=-0.18)
        cord(disc(0.86), 0.055, wool("rc", lin(HONEY), rnd=False), y=-0.24)
    t.cell("rosette", 3.5, 4.6, rosette, bottom=-2.85)

    def pillow():
        tick = quilting("tick", None, weave=40, bump=0.3, attr="col", wrinkle=0.2)
        W, H = 6.4, 1.75
        # a pillow: long sides bent in, corners pulled out
        u = np.linspace(-1, 1, 60)
        a = lambda x: 0.11 * (1 - x ** 2)
        pts = [(x * W / 2, -H / 2 + a(x)) for x in u] + [(W / 2 - 0.09 * (1 - x ** 2), x * H / 2) for x in u[1:]] + [(-x * W / 2, H / 2 - a(x)) for x in u[1:]] + [(-W / 2 + 0.09 * (1 - x ** 2), -x * H / 2) for x in u[1:-1]]
        s = Shape([np.array(pts)])
        c0, c1 = lin("#FFF3DE"), lin("#F3CFA6")

        def colour(x, z):
            k = np.clip((0.035 - np.abs((x * 1.6) % 1.0 - 0.5) / 1.6) / 0.01 + 0.5, 0, 1)[:, None] * 0.55
            return c0 * (1 - k) + c1 * k

        def hh(x, z, d, q, dm):
            g = vnoise(q * 3.0, 1.0, 5) * 0.030 * np.exp(-(d / 0.35))
            return 0.62 * np.sqrt(dm) * (0.45 + 0.55 * edge(d, 0.45)) + g * 1.6 * edge(d, 0.05) + 0.03 * fbm(np.stack([x, z], -1), 1.2, 4)
        sheet("pillow", s, hh, tick, step=0.02, attrs={"col": colour})
        cord(s, 0.050, wool("pc", lin("#F0B988"), rnd=False), y=-0.02)
    t.cell("pillow", 6.8, 2.2, pillow)

    def hole(on):
        def b():
            s = rounded(2.7, 1.02, 0.44)
            stuffed("strap", s, 0.10, quilting("strap", lin("#FFF1D8" if on else "#4B4591"), weave=40, bump=0.3), w=0.16, plain=0.8)
            x = 0.62
            sl = rounded(0.92, 0.10, 0.05, x if not on else x, 0)
            cut("slit", sl, felt("dark", lin("#171238")), thick=0.004, y=-0.125)
            th = thread("bh", lin("#E39A57" if on else "#9C93DC"), shine=0.4)
            merrow(0, 0.050, th, r=0.018, y=-0.115, path=np.stack([dense(rounded(1.0, 0.20, 0.10, x, 0).c[0], 0.02)[:, 0], np.zeros(len(dense(rounded(1.0, 0.20, 0.10, x, 0).c[0], 0.02))), dense(rounded(1.0, 0.20, 0.10, x, 0).c[0], 0.02)[:, 1]], -1))
            sew_button(0.40, enamel("bt", lin("#62E3B4" if on else "#B9B0E8"), rough=0.12), wool("bth", lin("#2A2566"), rnd=False), (x if on else -0.72, -0.24, 0))
        return b
    t.cell("toggle_on", 3.0, 1.3, hole(True))
    t.cell("toggle_off", 3.0, 1.3, hole(False))
    shoot(t, "extras")
