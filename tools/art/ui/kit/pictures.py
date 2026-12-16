"""What a thing does, as a small toy: plush on night-blue felt, like Oi itself. Every one must be understood at 56 pixels."""
from kit import *
from stand import mark, night, sew_button

SKIN, GOLDC, CREAMC, CORAL, SKY, MINTC = "#FFB48C", "#FFC341", "#FFF6E4", "#FF7F57", "#6F86E6", "#62E3B4"


class Toy:
    """Collects cut-outs, puts one piece of felt behind all of them."""

    def __init__(self, n, off=0.085):
        self.n, self.off, self.parts = n, off, []

    def add(self, shape, col, depth=0.16, y=0.0, rim=0.08, glow=0.06, **kw):
        self.parts.append((shape, col, depth, y, rim, glow, kw))
        return self

    def build(self):
        patch("back", [p[0] for p in self.parts], self.n, off=self.off)
        for i, (s, c, d, y, rim, glow, kw) in enumerate(self.parts):
            m = plush("pl%d" % i, lin(c), var=0.02, glow=glow)
            soap("toy%d" % i, s, d, m, rim=rim, y=y, seed=i * 3 + 1, **kw)
        return self


def rod(a, b, r, r1=None, n=14):
    """Flat drop from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    r1 = r if r1 is None else r1
    d = math.atan2(*(b - a)[::-1])
    t0, t1 = np.linspace(d + math.pi / 2, d + 3 * math.pi / 2, n), np.linspace(d - math.pi / 2, d + math.pi / 2, n)
    return Shape([np.concatenate([np.stack([a[0] + r * np.cos(t0), a[1] + r * np.sin(t0)], -1), np.stack([b[0] + r1 * np.cos(t1), b[1] + r1 * np.sin(t1)], -1)])])


def closed(pts, n=160):
    return Shape([smooth_path(np.array([(x, 0, z) for x, z in pts], float), n, closed=True)[:, [0, 2]]])


def turned(s, deg):
    a = math.radians(deg)
    return Shape([c @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) for c in s.c])


def egg(x, z, a, b, deg=0.0, n=60):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c = np.stack([a * np.cos(t), b * np.sin(t)], -1)
    return turned(Shape([c]), deg).moved(x, z)


def bang(k=1.0, x=0.0, z=0.0, lean=0.0):
    a, b = mark(lean, k)
    return a.moved(x, z), b.moved(x, z)


def foot(n):
    sole = closed([(0.02, -0.80), (0.24, -0.68), (0.27, -0.40), (0.19, -0.10), (0.27, 0.16), (0.36, 0.36), (0.24, 0.50), (0.00, 0.55), (-0.24, 0.52), (-0.38, 0.32), (-0.34, 0.04), (-0.29, -0.22), (-0.28, -0.50), (-0.20, -0.72)])
    t = Toy(n)
    t.add(turned(sole, -9), SKIN, 0.24)
    for x, z, a, b, d in ((-0.25, 0.79, 0.160, 0.195, 8), (0.04, 0.83, 0.108, 0.135, 0), (0.235, 0.755, 0.097, 0.120, -10), (0.385, 0.635, 0.088, 0.106, -18), (0.495, 0.485, 0.078, 0.094, -26)):
        t.add(turned(egg(x, z, a, b, d), -9), SKIN, 0.14, rim=0.06)
    t.build()


def groove(n):
    w, top, bot, nw, nd = 0.96, 0.30, -0.62, 0.36, 0.56
    k = np.linspace(0, math.pi, 24)
    notch = [(nw * math.cos(a) * (1 if True else 1), top - nd + 0.30 - 0.30 * math.sin(a)) for a in k]        # from right to left
    pts = [(-w, bot), (w, bot), (w, top), (nw, top)] + notch[1:-1] + [(-nw, top), (-w, top)]
    s = polygon(pts, r=[0.14, 0.14, 0.16, 0.10] + [0.0] * (len(notch) - 2) + [0.10, 0.16], n=8)
    t = Toy(n)
    t.add(s, SKY, 0.16, rim=0.10)
    a, b = bang(0.70, 0, top - nd + 0.05)
    t.add(a, GOLDC, 0.20, y=-0.05)
    t.add(b, GOLDC, 0.16, y=-0.05)
    t.build()


def quick(n):
    t = Toy(n)
    a, b = bang(1.0, 0.06, -0.80, lean=0.30)
    for z, x0, x1 in ((0.40, -0.92, -0.30), (0.02, -1.02, -0.36), (-0.36, -0.86, -0.34)):
        t.add(rod((x0, z), (x1, z), 0.030, 0.082), CORAL, 0.11, rim=0.05)
    t.add(a, GOLDC, 0.28).add(b, GOLDC, 0.20)
    t.build()


def loud(n):
    t = Toy(n)
    for x, k in ((-0.30, 0.86), (0.34, 1.0)):
        a, b = bang(k, x, -0.80)
        t.add(a, GOLDC, 0.26).add(b, GOLDC, 0.19)
    for (x0, z0), (x1, z1) in (((-0.80, 0.30), (-1.02, 0.50)), ((-0.80, -0.04), (-1.08, -0.04)), ((0.88, 0.42), (1.10, 0.62)), ((0.88, 0.06), (1.16, 0.06))):
        t.add(rod((x0, z0), (x1, z1), 0.060, 0.088), CORAL, 0.11, rim=0.05)
    t.build()


def breath(n):
    """A puff that curls up."""
    t = Toy(n)
    s = [disc(0.46, 0.12, 0.10), disc(0.34, -0.42, -0.10), disc(0.36, 0.62, -0.12), rounded(1.55, 0.56, 0.28, 0.08, -0.26)]
    X = np.linspace(-1.2, 1.3, 420)
    # outline of the union, marched on a grid
    gx, gz = np.meshgrid(X, np.linspace(-0.9, 0.9, 300), indexing="ij")
    d = np.min([q(gx, gz) for q in s], 0).reshape(gx.shape)
    P, _, _, seg = march(gx, gz, d)
    nxt = dict(map(tuple, seg))
    k = seg[0, 0]
    ring = [k]
    while nxt.get(ring[-1]) not in (None, ring[0]) and len(ring) < len(seg) + 2:
        ring.append(nxt[ring[-1]])
    puff = Shape([dense(P[ring], 0.015)])
    t.add(puff, CREAMC, 0.34, rim=0.14, glow=0.10)
    for z, x0, x1 in ((-0.66, -0.30, 0.95), (-0.86, 0.15, 0.70)):
        t.add(rod((x0, z), (x1, z), 0.040, 0.075), CREAMC, 0.10, rim=0.05, glow=0.10)
    t.build()
    a = np.linspace(0.2, 4.6 * math.pi / 2 + 2.2, 120)
    r = 0.055 + 0.030 * a
    p = np.stack([0.14 + r * np.cos(a), np.full(len(a), -0.345), 0.06 + r * np.sin(a)], -1)
    yarn("curl", p, 0.042, wool("curl", lin(SKY), rnd=False), plies=2, pitch=0.22, seg=10)


def alarm(n):
    t = Toy(n)
    for sx in (-1, 1):
        t.add(egg(sx * 0.46, 0.56, 0.30, 0.22, -sx * 38), GOLDC, 0.22)
        t.add(rod((sx * 0.40, -0.56), (sx * 0.56, -0.80), 0.085, 0.075), CORAL, 0.12)
    t.add(rod((0, 0.62), (0, 0.80), 0.06, 0.09), CREAMC, 0.12)
    t.add(disc(0.70, 0, -0.04), "#F4513C", 0.22, y=-0.02, rim=0.12)
    t.build()
    f = plush("face", lin("#FFF8EA"), var=0.01, glow=0.10)
    cut("face", disc(0.49, 0, -0.04), f, thick=0.03, y=-0.215)
    ink = enamel("ink", lin("#231B4A"), rough=0.2)
    for a, l, r in ((math.radians(-30), 0.36, 0.040), (math.radians(-120), 0.25, 0.048)):
        x, z = math.sin(-a), math.cos(a)
        tube("hand", np.stack([np.linspace(0, l * math.sin(a), 20), np.full(20, -0.285), -0.04 + np.linspace(0, l * math.cos(a), 20)], -1), r, ink, seg=12)
    place(lathe("pin", [(0.001, 0), (0.055, 0), (0.05, 0.03), (0.001, 0.04)], enamel("pin", lin("#F4513C")), seg=32), (0, -0.30, -0.04), (90, 0, 0))


def tent(n):
    """A quilt held up by somebody."""
    t = Toy(n)
    a, b = bang(0.98, 0, -0.80)
    q = closed([(-1.06, -0.74), (-0.78, -0.30), (-0.46, 0.26), (-0.22, 0.66), (0.0, 0.84), (0.22, 0.66), (0.46, 0.26), (0.78, -0.30), (1.06, -0.74), (0.78, -0.66), (0.46, -0.30), (0.30, 0.16), (0.0, 0.44), (-0.30, 0.16), (-0.46, -0.30), (-0.78, -0.66)], n=300)
    t.add(a, GOLDC, 0.22, y=0.04).add(b, GOLDC, 0.18, y=0.0).add(q, SKY, 0.15, y=-0.10, rim=0.10)
    t.build()


def shudder(n):
    t = Toy(n)
    x = np.linspace(-0.98, 0.98, 120)
    top = -0.10 + 0.30 * np.abs(np.sin((x + 0.98) / 1.96 * math.pi * 4)) ** 0.75
    s = Shape([np.concatenate([np.stack([x, top], -1), [(0.98, -0.62), (-0.98, -0.62)]])])
    t.add(polygon(s.c[0][::2], r=0.02, n=3), SKIN, 0.18, rim=0.10)
    for i in range(4):
        cx = -0.98 + 1.96 * (i + 0.5) / 4
        t.add(rod((cx, 0.30), (cx + 0.10, 0.72), 0.050, 0.030), "#8A5BD0", 0.09, rim=0.04)
    t.build()


def snooze(n):
    t = Toy(n)
    u = np.linspace(-1, 1, 30)
    W, H = 2.0, 1.12
    pts = [(x * W / 2, -H / 2 + 0.07 * (1 - x * x)) for x in u] + [(W / 2 - 0.09 * (1 - x * x), x * H / 2) for x in u[1:]] + [(-x * W / 2, H / 2 - 0.07 * (1 - x * x)) for x in u[1:]] + [(-W / 2 + 0.09 * (1 - x * x), -x * H / 2) for x in u[1:-1]]
    s = Shape([np.array(pts)])
    t.add(s, CREAMC, 0.30, rim=0.16, glow=0.08)
    t.build()
    z = glyph("capra", "z", 1.15, 0, -0.30, center=True)
    satin(z, thread("z", lin("#3B3580"), shine=0.5), r=0.022, height=0.05, y=-0.27)


def wink(n):
    """An eye that has just closed."""
    t = np.linspace(0, 1, 60)
    x = -0.62 + 1.24 * t
    z = 0.16 - 0.42 * np.sin(math.pi * t) ** 0.8
    m = wool("lash", lin("#FFF3DC"), rnd=False)
    yarn("lid", np.stack([x, np.full(60, -0.05), z], -1), 0.075, m, plies=3, pitch=0.42, seg=12)
    for q, dx, dz in ((0.10, -0.20, -0.20), (0.36, -0.10, -0.30), (0.64, 0.10, -0.30), (0.90, 0.20, -0.20)):
        a = np.array([np.interp(q, t, x), np.interp(q, t, z) - 0.03])
        s = np.linspace(0, 1, 20)
        yarn("lash", np.stack([a[0] + dx * s, np.full(20, -0.04), a[1] + dz * s], -1), 0.055 * (1 - 0.35 * 1), m, plies=2, pitch=0.3, seg=10)


def notion(n):
    sew_button(0.60, enamel("btn", lin(CORAL), rough=0.12), wool("th", lin("#FFF3DC"), rnd=False), (0, 0, 0))


@part
def pictures():
    stage(front=0.40, key=1.2)
    n = night(col="#1F184C")
    t = Tray(gap=0.3, width=14)
    for f in (foot, breath, alarm, tent, snooze):          # the others are in seat.py
        t.cell("pic_" + f.__name__, 2.7, 2.3, lambda: f(n), bottom=-1.15)
    t.cell("pic_wink", 1.7, 1.2, lambda: wink(n), bottom=-0.72)
    t.cell("pic_notion", 1.5, 1.5, lambda: notion(n))
    shoot(t, "pictures", spp=64)
