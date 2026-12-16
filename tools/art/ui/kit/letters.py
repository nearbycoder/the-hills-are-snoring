"""Big words, stuffed: the logo, the word of a number event, the heading of the pause."""
from kit import *
from stand import night


def bumps(seed=0, pitch=0.21, r=0.055, high=0.040):
    """Goosebumps: how far the cloth stands up at (x, z)."""
    rng = np.random.default_rng(seed)
    J = rng.normal(0, pitch * 0.10, (400, 60, 2))

    def f(x, z):
        h = np.zeros(len(x))
        row = np.round(z / (pitch * 0.866)).astype(int)
        for dr in (-1, 0, 1):
            k = row + dr
            off = (k % 2) * 0.5
            c = np.round(x / pitch - off).astype(int)
            for dc in (-1, 0, 1):
                q = c + dc
                j = J[q % 400, k % 60]
                h = np.maximum(h, np.exp(-(((x - (q + off) * pitch - j[..., 0]) ** 2 + (z - k * pitch * 0.866 - j[..., 1]) ** 2) / r ** 2)))
        return h * high
    return f


def prints(kind, a, b):
    """Two-coloured cloth: colour from the place."""
    a, b = lin(a), lin(b)

    def f(x, z):
        if kind == "stripes":
            k = np.clip((0.055 - np.abs((x * 2.6 + z * 0.9) % 1.0 - 0.5) / 2.75) / 0.01 + 0.5, 0, 1)
        elif kind == "dots":
            q = 0.42
            u, v = x / q, z / (q * 0.866)
            r = np.round(v)
            c = np.round(u - (r % 2) * 0.5) + (r % 2) * 0.5
            k = np.clip((0.085 - np.hypot((u - c) * q, (v - r) * q * 0.866)) / 0.01 + 0.5, 0, 1)
        elif kind == "check":
            g = lambda t: np.clip((np.abs((t * 1.9) % 1.0 - 0.5) - 0.25) / 0.03 + 0.5, 0, 1)
            k = 0.5 * (g(x) + g(z))
        elif kind == "waves":
            t = z * 3.0 + 0.16 * np.sin(x * 7.0)
            k = np.clip((0.050 - np.abs(t % 1.0 - 0.5) / 3.0) / 0.01 + 0.5, 0, 1)
        else:
            k = np.zeros(len(x))
        k = k[:, None]
        return a * (1 - k) + b * k
    return f


def cushions(letters, cloths, corded, backing, depth=0.30, r=0.055, off=0.15, rim=0.13, extra=None, seed=0, pucker=0.022):
    """letters: Shapes, cloths: a material or (material, colour function) for each."""
    patch("back", letters, backing, off=off, thick=0.07, y=0.14, step=0.02)
    for i, (s, c) in enumerate(zip(letters, cloths)):
        m, at = c if isinstance(c, tuple) else (c, None)

        def h(x, z, d, q, dm):
            a = depth * np.sqrt(dm) * (0.35 + 0.65 * edge(d, rim)) * (1 + 0.06 * fbm(np.stack([x, z], -1), 1.5, seed + i))
            a = a - pucker * (0.5 + 0.5 * vnoise(q * 5.5, 1.0, seed + i + 3)) * np.exp(-((d - 0.09) / 0.09) ** 2)
            if extra:
                a = a + extra(x, z) * np.clip((d - 0.10) / 0.10, 0, 1)
            return np.maximum(a, 0)
        sheet("cushion", s, h, m, step=0.0175, attrs={"col": at} if at else None)
        cord(s, r, corded, y=-0.02, pitch=5.4)


def set_word(text, size, x=0.0, z=0.0, track=0.0, font="puff", sizes=None):
    """Letters on one line; sizes: own size for every letter."""
    out = []
    for i, ch in enumerate(text):
        if ch == " ":
            x += 0.30 * size
            continue
        s = sizes[i] if sizes else size
        out.append(glyph(font, ch, s, x, z))
        x += (GLYPHS[font]["glyphs"][ch]["adv"] + track) * s
    return out, x


WARM = [("stripes", "#FFF1D6", "#FFD08A"), ("", "#FFBE5C", "#FFBE5C"), ("dots", "#FFF4E0", "#FF9D6B"), ("check", "#FFD79A", "#FFC06E"), ("", "#FF9A70", "#FF9A70"), ("waves", "#FFF1D6", "#FFC98E"), ("stripes", "#FFC367", "#FFE3B0")]


@part
def logo():
    """SNORING is a hill under a quilt: it swells and sinks."""
    stage(front=0.45, key=1.2)
    n, c = night(col="#1F184C"), wool("lc", lin("#FFF4DE"), rnd=False, var=0.04)
    cloth = quilting("lcloth", None, weave=34, bump=0.35, attr="col", wrinkle=0.2)
    t = Tray(gap=0.5, width=17)
    sz = [4.29, 5.27, 6.16, 6.72, 6.16, 5.27, 4.29]
    ls, w = set_word("SNORING", 0, sizes=sz, track=0.035)
    print("SNORING", round(w, 2))
    t.cell("logo_snoring", w + 0.9, 5.15, lambda: cushions(ls, [(cloth, prints(*p)) for p in WARM], c, n, depth=0.44, r=0.062, off=0.19), left=-0.45, bottom=-0.45, note={"w": w})
    shoot(t, "logo")


@part
def logo_line():
    """The small line of the logo."""
    stage(front=0.45, key=1.2)
    n, c = night(col="#1F184C"), wool("llc", lin("#FFD98F"), rnd=False, var=0.04)
    cl = quilting("llcloth", lin("#FFF4E0"), weave=40, bump=0.25, wrinkle=0.12, glow=0.12)
    t = Tray(gap=0.5, width=20)
    ls, w = set_word("THE HILLS ARE", 1.95, track=0.065)
    print("THE HILLS ARE", round(w, 3))
    t.cell("logo_line", w + 0.7, 2.0, lambda: cushions(ls, [cl] * len(ls), c, n, depth=0.21, r=0.038, off=0.13, rim=0.09), left=-0.35, bottom=-0.40, note={"w": w})
    shoot(t, "logo_line")


@part
def getup():
    """The two words in the ear, sewn from the same cloth as the logo. They are as high as a house, so their stitches are, too: shown at twice this size."""
    stage(front=0.45, key=1.2)
    n, c = night(col="#1F184C"), wool("gc", lin("#FFF4DE"), rnd=False, var=0.04)
    cloth = quilting("gcloth", None, weave=34, bump=0.35, attr="col", wrinkle=0.2)
    t = Tray(gap=0.5, width=20)
    ls, w = set_word("GET UP", 4.50, track=0.045)
    print("GET UP", round(w, 3))
    t.cell("getup", w + 0.9, 3.8, lambda: cushions(ls, [(cloth, prints(*p)) for p in WARM[:5]], c, n, depth=0.40, r=0.062, off=0.16), left=-0.45, bottom=-0.45, note={"w": w})
    shoot(t, "getup")
