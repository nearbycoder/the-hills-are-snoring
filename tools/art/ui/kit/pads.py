"""Everything that stands in for the buttons of a controller: covered buttons in their four colours, bumpers and triggers as little pillows, sticks, the cross,
the plush controller of the settings page (asleep until one is plugged in), the tabs of the settings, arrows for keys, the pointer of the mouse."""
from kit import *
from glass import arrow_shape, covered, night, _press_on
from pictures import CREAMC, GOLDC, Toy, closed, egg, rod
from stand import cheek, eye_at, eye_mats

COLOURS = {"a": "#4FB947", "b": "#E6402F", "x": "#3887E6", "y": "#FFC414"}
DEEP, RIM, SIGN = "#3B3580", "#FFDDA0", "#FFF6E4"


def solid(s, n=420):
    """Strokes that cross each other become one outline: the letters of the print face are drawn in overlapping strokes, which would leave holes."""
    lo, hi = s.lo - 0.05, s.hi + 0.05
    st = (hi - lo).max() / n
    X, Z = np.meshgrid(np.arange(lo[0], hi[0] + st, st), np.arange(lo[1], hi[1] + st, st), indexing="ij")
    W = np.zeros(X.shape, int)
    for (ax, az), (bx, bz) in zip(s.a, s.b):        # how often the outline winds round every point
        if az == bz:
            continue
        up = (az <= Z) & (bz > Z)
        down = (bz <= Z) & (az > Z)
        left = X < ax + (Z - az) / (bz - az) * (bx - ax)
        W += (up & left).astype(int) - (down & left).astype(int)
    m = (W != 0).astype(float)
    for _ in range(3):
        for k in (0, 1):
            m = (np.roll(m, 1, k) + 2 * m + np.roll(m, -1, k)) / 4
    D = 0.5 - m
    P, _, _, seg = march(X, Z, D.reshape(X.shape))
    nxt, out = dict(map(tuple, seg)), []
    while nxt:
        a, b = nxt.popitem()
        ring = [a, b]
        while b in nxt:
            b = nxt.pop(b)
            ring.append(b)
        if len(ring) > 12:
            out.append(dense(P[ring[:-1]], 0.012))
    return Shape(out)


def lettering(text, size, x=0.0, z=0.0, track=0.02):
    """Capitals of the print face, centred on a point."""
    cap = GLYPHS["nunito"]["cap"]
    s, w = word("nunito", text, size, 0, -cap * size / 2, track)
    return [solid(q).moved(x - (w - track * size) / 2, z) for q in s]


def field(o, step=0.05):
    """How far the front of a mesh stands out, as a function of x and z."""
    P, _ = coords(o)
    lo = P[:, [0, 2]].min(0) - step
    ij = np.round((P[:, [0, 2]] - lo) / step).astype(int)
    h = np.full(ij.max(0) + 3, -9.0)
    np.maximum.at(h, (ij[:, 0], ij[:, 1]), -P[:, 1])
    for _ in range(4):      # gaps between the rows of the mesh
        q = np.stack([np.roll(h, s, a) for a in (0, 1) for s in (-1, 1)]).max(0)
        h = np.where(h < -8, q, h)
    h = np.where(h < -8, 0, h)

    def f(x, z):
        u, v = (np.asarray(x) - lo[0]) / step, (np.asarray(z) - lo[1]) / step
        i, j = np.clip(u.astype(int), 0, h.shape[0] - 2), np.clip(v.astype(int), 0, h.shape[1] - 2)
        a, b = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        return h[i, j] * (1 - a) * (1 - b) + h[i + 1, j] * a * (1 - b) + h[i, j + 1] * (1 - a) * b + h[i + 1, j + 1] * a * b
    return f


def signs(shapes, up, size=0.12, col=SIGN, off=0.07, rim=0.07, back="#1F184C"):
    """Sewn on: little cushions on one piece of dark felt, all of it lying on the surface below."""
    n, p = night("signback", back), plush("sign", lin(col), var=0.02, glow=0.10)
    _press_on(patch("signback", shapes, n, off=off, thick=0.03, y=0.0), up, 0.012)
    for s in shapes:
        _press_on(soap("sign", s, size, p, rim=rim, y=0.0), up, 0.04)


def lump(shape, col, rim, depth=0.26, rimr=0.07, w=0.30, seed=0):
    """A small pillow with a cord round it. Returns its surface."""
    o = stuffed("lump", shape, depth, quilting("lump", lin(col), weave=34, bump=0.3), w=w, plain=0.72, pucker=0.022, seed=seed, step=0.015)
    up = field(o)
    cord(shape, rimr, wool("rim", lin(rim), rnd=False, var=0.05), y=-0.01, pitch=5.2)
    return up


def dome_of(R, high):
    return lambda x, z: high * np.sqrt(np.clip(1 - (np.hypot(x, z) / (R * 1.02)) ** 2.4, 0, 1))


# ------------------------------------------------------------------------------------------------ the small ones, for sentences and for the edge of the screen

def face(ch):
    R = 0.74
    covered(R, COLOURS[ch], RIM, None, high=0.30, rimr=0.078)
    signs(lettering(ch.upper(), 1.26), dome_of(R, 0.30), 0.15, off=0.085)


def small(icon):
    R = 0.66
    covered(R, DEEP, RIM, None, high=0.26, rimr=0.07)
    if icon == "menu":
        s = [rounded(0.66, 0.135, 0.06, 0, z) for z in (0.235, 0.0, -0.235)]
    else:       # two windows, one behind the other
        a = Shape([rounded(0.50, 0.40, 0.07, -0.10, 0.10).c[0], rounded(0.28, 0.18, 0.03, -0.10, 0.10).c[0]])
        s = [a, rounded(0.48, 0.38, 0.07, 0.13, -0.13)]
    signs(s, dome_of(R, 0.26), 0.10, off=0.06, rim=0.05)


def bumper(text):
    """A shoulder button, its outer corner rounder than the others."""
    r = (0.22, 0.22, 0.22, 0.52) if text[0] == "L" else (0.22, 0.22, 0.52, 0.22)
    up = lump(rounded(1.72, 0.98, r), DEEP, RIM)
    signs(lettering(text, 0.82, 0, 0, 0.03), up, 0.11, off=0.065, rim=0.06)


def trigger(text):
    """Taller, with a curved back like something a finger lies on."""
    k = 1 if text[0] == "L" else -1
    p = [(-0.66 * k, -0.58), (0.66 * k, -0.58), (0.70 * k, 0.10), (0.56 * k, 0.52), (0.18 * k, 0.74), (-0.34 * k, 0.70), (-0.70 * k, 0.34)]
    up = lump(polygon(p, r=[0.20, 0.20, 0.35, 0.35, 0.40, 0.40, 0.40], n=12), DEEP, RIM)
    signs(lettering(text, 0.80, 0, -0.04, 0.03), up, 0.11, off=0.065, rim=0.06)


def stick(text=None, R=0.74, arrows=()):
    """Seen from above: a round cap with a hollow, its rim sewn all round."""
    c = quilting("stick", lin(DEEP), weave=34, bump=0.3)

    def h(x, z, d, q, dm):
        r = np.hypot(x, z) / R
        return 0.34 * np.sqrt(np.clip(1 - (r / 1.02) ** 5, 0, 1)) - 0.15 * np.exp(-(r / 0.52) ** 4)
    o = sheet("stick", disc(R), h, c, step=0.015)
    up = field(o)
    cord(disc(R), 0.078, wool("rim", lin(RIM), rnd=False, var=0.05), y=-0.01, pitch=5.2)
    running(disc(R), 0.17, wool("st", lin("#B7AEE8"), rnd=False), r=0.020, dash=0.13, gap=0.09, surface=lambda x, z: -up(x, z) - 0.004)
    if text:
        signs(lettering(text, 0.86), up, 0.11, off=0.065, rim=0.06)
    for a in arrows:
        t = Toy(night(col="#1F184C"), off=0.07)
        t.add(point(a).moved(1.06 * R / 0.74 * math.cos(math.radians(a)), 1.06 * R / 0.74 * math.sin(math.radians(a))), CREAMC, 0.14, rim=0.06).build()


def point(deg, k=0.25):
    """A little triangle that points in a direction."""
    p = np.array([(0.95, 0.0), (-0.55, 0.95), (-0.55, -0.95)]) * k
    a = math.radians(deg)
    return polygon([(x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)) for x, z in p], r=0.09 * k / 0.25, n=8)


def cross(lit=()):
    a, b = 0.27, 0.80
    s = polygon([(-a, -b), (a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a), (-b, a), (-b, -a), (-a, -a)], r=[0.11, 0.11, 0.06] * 4, n=8)
    patch("back", [s], night(col="#1F184C"), off=0.10)
    up = lump(s, DEEP, RIM, 0.22, 0.060, 0.20)
    for k in range(4):
        d = k * 90
        x, z = 0.54 * math.cos(math.radians(d)), 0.54 * math.sin(math.radians(d))
        on = d in lit
        p = plush("sign%d" % on, lin(GOLDC if on else "#9A92DA"), var=0.02, glow=0.14 if on else 0.02)
        _press_on(soap("point", point(d, 0.20 if on else 0.15).moved(x, z), 0.11, p, rim=0.05), up, 0.02)


@part
def pad_glyphs():
    stage(front=0.40, key=1.15)
    t = Tray(gap=0.3, width=14)
    for c in "abxy":
        t.cell("pad_" + c, 1.80, 1.80, lambda: face(c))
    for c in ("view", "menu"):
        t.cell("pad_" + c, 1.62, 1.62, lambda: small(c))
    for c in ("LB", "RB"):
        t.cell("pad_" + c.lower(), 2.06, 1.32, lambda: bumper(c))
    for c in ("LT", "RT"):
        t.cell("pad_" + c.lower(), 1.74, 1.64, lambda: trigger(c), bottom=-0.76)
    for c in "LR":
        t.cell("pad_" + c.lower() + "s", 1.80, 1.80, lambda: stick(c))
    t.cell("pad_run", 3.10, 1.60, lambda: stick(None, 0.62, (0, 180)))
    t.cell("pad_cross", 2.0, 2.0, cross)
    t.cell("pad_down", 2.0, 2.0, lambda: cross((270,)))
    t.cell("pad_up", 2.0, 2.0, lambda: cross((90,)))
    t.cell("pad_side", 2.0, 2.0, lambda: cross((0, 180)))
    shoot(t, "pad_glyphs", spp=64)


# ------------------------------------------------------------------------------------------------ the large one

STICKS = {"ls": (-3.05, 0.72), "cross": (-1.62, -1.16), "rs": (1.62, -1.16), "faces": (3.05, 0.72)}          # the game puts the pieces on these places: keep PadView.cs in step


def body():
    half = [(0.0, 1.98), (1.35, 2.06), (2.45, 2.42), (3.60, 2.36), (4.50, 1.72), (5.02, 0.60), (5.36, -0.85), (5.54, -2.20), (5.30, -3.22), (4.62, -3.55), (3.92, -3.22), (3.30, -2.74), (2.45, -2.58), (1.20, -2.54)]
    pts = half + [(0.0, -2.52)] + [(-x, z) for x, z in half[:0:-1]]
    return closed(pts, 420)


@part
def pad_body():
    """A controller to take to bed."""
    stage(front=0.42, key=1.2)
    t = Tray(gap=0.4, width=14)
    s = body()

    def b():
        n = night(col="#1F184C")
        patch("back", [s], n, off=0.12, y=0.14, step=0.03)
        cloth = quilting("plush", lin("#FFF1D6"), weave=30, bump=0.34, wrinkle=0.16, glow=0.03)

        def h(x, z, d, q, dm):
            g = vnoise(q * 1.9, 1.0, 7) * 0.05 * np.exp(-((d - 0.18) / 0.22) ** 2)
            return np.maximum(0.95 * edge(d, 0.95) * (0.62 + 0.38 * np.sqrt(dm)) * (1 + 0.05 * fbm(np.stack([x, z], -1), 0.8, 2)) - g, 0)
        o = sheet("body", s, h, cloth, step=0.03)
        up = field(o, 0.08)
        # the grips are made of another cotton
        grip = quilting("grip", lin("#7F77D6"), weave=30, bump=0.34, wrinkle=0.16)
        for k in (-1, 1):
            e = egg(k * 4.98, -2.45, 1.50, 2.15, k * -16)
            _press_on(sheet("grip", s, lambda x, z, d, q, dm: 0 * x, grip, step=0.03, y=0, back=0.012, dist=lambda x, z, D: np.maximum(D + 0.05, e(x, z))), up, 0.012)
            c = dense(e.c[0], 0.02)
            inside = s(c[:, 0], c[:, 1]) < -0.04
            i0 = np.flatnonzero(inside & ~np.roll(inside, 1))
            c = np.roll(c, -i0[0], 0)[:inside.sum()] if len(i0) else c
            yarn("seam", np.stack([c[:, 0], -up(c[:, 0], c[:, 1]) - 0.03, c[:, 1]], -1), 0.055, wool("seam", lin(RIM), rnd=False), plies=3, pitch=0.30, seg=10)
        cord(s, 0.11, wool("edge", lin("#F2B46C"), rnd=False, var=0.05), y=-0.03, pitch=5.4)
        running(s, 0.30, wool("stitch", lin("#E9B77C"), rnd=False), r=0.030, dash=0.26, gap=0.18, surface=lambda x, z: -up(x, z) + 0.012)
        # nests for what can be pressed
        for k, R in (("ls", 0.98), ("rs", 0.98), ("cross", 1.04), ("faces", 1.50)):
            x, z = STICKS[k]
            q = disc(R, x, z)
            _press_on(sheet("nest", q, lambda a, c, d, r, dm: 0.03 * edge(d, 0.05), felt("nest", lin("#2E2870"), var=0.07, bump=0.45), step=0.025, back=0.015), up, 0.01)
            running(q, 0.13, wool("nst", lin("#8F87D8"), rnd=False), r=0.022, dash=0.17, gap=0.12, surface=lambda a, c: -up(a, c) - 0.05)
    t.cell("pad_body", 11.6, 6.7, b, bottom=-3.85)
    shoot(t, "pad_body", spp=64)


@part
def pad_faces():
    """Asleep and awake; the same eyes as Oi has."""
    stage(front=0.40, key=1.2)
    t = Tray(gap=0.3, width=10)
    dark = thread("lash", lin("#241C4E"), shine=0.5)

    def shut():
        for k in (-1, 1):
            a = np.linspace(math.radians(196), math.radians(344), 40)
            tube("lid", np.stack([k * 0.40 + 0.27 * np.cos(a), np.full(40, -0.05), 0.16 + 0.24 * np.sin(a)], -1), 0.052, dark, seg=12)
            for b in (-38, 0, 38):
                q = math.radians(270 + b + 8 * k)
                u = np.linspace(0, 1, 8)
                tube("lash", np.stack([k * 0.40 + (0.25 + 0.17 * u) * np.cos(q), np.full(8, -0.05), 0.16 + (0.22 + 0.17 * u) * np.sin(q)], -1), 0.034 - 0.012 * u, dark, seg=8)
            cheek(k * 0.68, -0.02, -0.30)

    def awake():
        e = eye_mats()
        for k in (-1, 1):
            eye_at(k * 0.36, -0.03, 0.04, e, 1.9)
            cheek(k * 0.70, -0.02, -0.28)
    t.cell("pad_asleep", 2.0, 1.1, shut)
    t.cell("pad_awake", 2.0, 1.1, awake)
    shoot(t, "pad_faces", spp=64)


# ------------------------------------------------------------------------------------------------ the rest of the settings

@part
def tabs():
    """Index tabs: felt, stitched on three sides, the fourth goes into the seam below."""
    stage(front=0.45, key=1.15)
    t = Tray(gap=0.4, width=14)
    W, H = 5.0, 1.30

    def b(on):
        def q():
            s = rounded(W, H, (0.03, 0.03, 0.42, 0.42))
            if on:
                stuffed("tab", s, 0.17, quilting("tabon", lin("#FFC13F"), weave=40, bump=0.28, wrinkle=0.16, glow=0.06), w=0.24, plain=0.8, pucker=0.014, step=0.02)
                cord(s, 0.052, wool("tc", lin("#FFE7B4"), rnd=False), y=-0.02, pitch=5.4)
            else:
                cut("tab", s, felt("taboff", lin("#4A429A"), var=0.06, bump=0.4), thick=0.06, round_=0.05, step=0.02)
                running(s, 0.12, wool("ts", lin("#A79FE6"), rnd=False), r=0.022, dash=0.17, gap=0.12, y=-0.075)
        return q
    t.cell("tab_on", W + 0.3, H + 0.3, b(True))
    t.cell("tab_off", W + 0.3, H + 0.3, b(False))
    shoot(t, "tabs", spp=64)


@part
def pointers():
    """The arrow on a key, and the pointer of the mouse: cut out like everything else."""
    stage(front=0.45, key=1.2)
    t = Tray(gap=0.3, width=10)
    ink, n = felt("ink", lin("#241C4E"), var=0.05, bump=0.35), night(col="#1F184C")
    t.cell("key_arrow", 0.8, 0.8, lambda: cut("arrow", arrow_shape(0.46, 0), ink, thick=0.05, round_=0.05))

    def pointer():
        s = polygon([(0, 0), (0, -1.62), (0.40, -1.25), (0.70, -1.92), (1.02, -1.78), (0.72, -1.13), (1.26, -1.10)], r=[0.05, 0.10, 0.05, 0.08, 0.08, 0.05, 0.10], n=8)
        Toy(n, off=0.11).add(s, CREAMC, 0.22, rim=0.10, glow=0.10).build()
    t.cell("pointer", 1.7, 2.3, pointer, left=-0.16, bottom=-2.14)

    def mouse():
        q = Toy(n, off=0.09)
        left = closed([(-0.06, 0.98), (-0.36, 0.92), (-0.60, 0.62), (-0.66, 0.20), (-0.06, 0.20)], 90)
        right = closed([(0.06, 0.98), (0.36, 0.92), (0.60, 0.62), (0.66, 0.20), (0.06, 0.20)], 90)
        low = closed([(-0.66, 0.08), (0.0, 0.06), (0.66, 0.08), (0.68, -0.30), (0.50, -0.72), (0.0, -0.94), (-0.50, -0.72), (-0.68, -0.30)], 120)
        q.add(left, GOLDC, 0.18).add(right, CREAMC, 0.18).add(low, CREAMC, 0.24).build()
    t.cell("mouse_click", 1.7, 2.2, mouse)
    shoot(t, "pointers", spp=64)
