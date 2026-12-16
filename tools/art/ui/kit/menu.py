"""Rows, the hanging cloth of the pause, the ribbon of an event, the line Oi draws under its feet."""
from kit import *
from glass import night, ribbon, ribbon_shape, satin_cloth
from stand import banner, needle


def row(w, h, on, seed=0, left=0.02):
    """Menu row sewn into the left edge of the screen: a thick cream cushion when it is selected, a flat night ribbon when not."""
    if on:
        s = rounded(w, h, (left, h * 0.42, h * 0.42, left))
        m = quilting("rowon", lin("#FFF3DC"), weave=40, bump=0.28, wrinkle=0.18, glow=0.08)

        def hh(x, z, d, q, dm):
            g = vnoise(q * 3.4, 1.0, seed + 5) * 0.020 * np.exp(-(d / 0.22))
            return 0.20 * edge(d, 0.30) * (0.72 + 0.28 * np.sqrt(dm)) + g * edge(d, 0.05)
        sheet("row", s, hh, m, step=0.02)
        cord(s, 0.052, wool("rowc", lin("#F2A868"), rnd=False), y=-0.02, pitch=5.4)
    else:
        ribbon(w, h, n=5, left=False, wave=0.03, seed=seed, at=0.095, lw=0.034)


@part
def rows():
    stage(front=0.45, key=1.15)
    t = Tray(gap=0.4, width=18)
    t.cell("row_on", 8.4, 1.9, lambda: row(8.0, 1.50, True))
    t.cell("row_off", 8.4, 1.5, lambda: row(8.0, 1.14, False, 1))
    t.cell("row_band", 14.4, 1.9, lambda: row(14.0, 1.52, True, 3, left=0.6))
    shoot(t, "rows")


@part
def panel():
    """The cloth everything stands on that stops the game. It falls in soft folds and has a seam all round."""
    stage(front=0.36, key=1.28)
    t = Tray(gap=0.4, width=30)
    W, H = 16.4, 13.4

    def folds(a, b):
        u, d = a / W + 0.5, np.clip(-b / H, 0, 1)
        f = np.sin(u * 2 * math.pi * 4.2 + 0.9 + 0.7 * np.sin(u * 5.3)) + 0.5 * np.sin(u * 2 * math.pi * 7.7 + 2.1 + d * 0.8)
        return (0.035 + 0.17 * d ** 0.8) * f

    def b():
        needle(0.02, -8.9, 9.1, y=0.06, lie=True, r=0.075)
        s, f = banner(W, H, seed=4, drop=0.30, wave=folds)
        running(s, 0.40, wool("seam", lin("#FFD98F"), rnd=False, var=0.04), r=0.036, dash=0.30, gap=0.20, surface=lambda x, z: -(0.062 + f(x, z)))
    t.cell("panel", 18.4, 14.9, b, left=-9.2, bottom=-14.2)
    shoot(t, "panel", spp=32)


@part
def event_ribbon():
    """As wide as the screen, with soft folds at both ends where it comes in."""
    stage(front=0.30, key=1.25)
    t = Tray(gap=0.4, width=40)
    W, H = 36.0, 3.5
    m = satin_cloth("evr", "col", rough=0.82, sheen=0.35, weave=40, bump=0.20)          # matt: shiny folds look like gift wrap
    c, l = lin("#2E2870"), lin("#FFD98F")

    def b():
        nu, nv = 1100, 70
        x, v = np.linspace(-W / 2, W / 2, nu), np.linspace(-0.5, 0.5, nv)
        X, V = np.meshgrid(x, v, indexing="ij")
        ends = np.clip((np.abs(X) - 7.0) / 9.0, 0, 1) ** 1.2
        Z = V * H * (1 - 0.05 * np.sin(X * 0.9) * ends) + 0.16 * np.sin(X * 0.42 + 0.5)
        Y = -ends * (0.42 * np.sin(X * 1.35 + V * 1.6) + 0.18 * np.sin(X * 2.9 - V * 2.2 + 1.0)) - 0.05 * np.sin(X * 0.8 + V)
        e = (0.5 - np.abs(V)) * H
        a = np.clip((0.034 - np.abs(e - 0.20)) / 0.010 + 0.5, 0, 1).reshape(-1, 1)
        o = mesh("ribbon", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(nu, nv), mat=m, uv=np.stack([X, V * H], -1).reshape(-1, 2), attrs={"col": c * (1 - a) + l * a})
        mod(o, "SOLIDIFY", thickness=0.03, offset=0)
    t.cell("event_ribbon", W - 0.2, 4.2, b)
    shoot(t, "event_ribbon", spp=40)


@part
def drawn():
    """The line that Underline draws: mint thread, one long stitch, still with its needle hole."""
    stage(front=0.40, key=1.2)
    t = Tray(gap=0.4, width=14)
    mint, gold = wool("mintth", lin("#6BEFC0"), rnd=False, var=0.03), wool("goldth", lin("#FFC24E"), rnd=False, var=0.03)

    def line(L, m, r=0.085):
        def b():
            x = np.linspace(-L / 2, L / 2, 260)
            yarn("line", np.stack([x, np.zeros(260), 0.022 * np.sin(x * 2.3 + 0.5)], -1), r, m, plies=3, pitch=0.46, seg=12)
            for s in (-1, 1):       # the ends unravel
                for k in range(3):
                    u = np.linspace(0, 1, 20)
                    a = (k - 1) * 0.16 + 0.05
                    yarn("tail", np.stack([s * (L / 2 + u * 0.24), np.zeros(20), 0.022 * math.sin(s * L / 2 * 2.3 + 0.5) + a * u ** 1.5], -1), r * 0.42, m, plies=2, pitch=0.2, seg=8)
        return b
    t.cell("drawn_line", 3.2, 0.7, line(2.4, mint))
    t.cell("drawn_gold", 3.2, 0.7, line(2.4, gold))
    shoot(t, "drawn")


@part
def stitch():
    """One stitch of the thread a daydreamer leaves behind when it shows the way. Both ends dive into the cloth."""
    stage(front=0.45, key=1.2)
    t = Tray(gap=0.4, width=6)
    blue = wool("dreamth", lin("#BFE0FF"), rnd=False, var=0.03)

    def b():
        u = np.linspace(-1, 1, 90)
        e = np.clip((np.abs(u) - 0.55) / 0.45, 0, 1)
        yarn("stitch", np.stack([u * 0.235, 0.13 * e ** 2, 0 * u], -1), 0.064, blue, plies=3, pitch=0.26, seg=12)
    t.cell("stitch", 0.9, 0.5, b)
    shoot(t, "stitch")
