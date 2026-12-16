"""Pieces that have to move in the game and therefore come apart: the zip, all numerals, the alphabet for headlines, strings, plain thumb buttons.

num_back_* and letb_* are the dark felt behind a letter. The game draws all of the felt first, so that the felt of one letter never covers its neighbour.
"""
from kit import *
from glass import ZL, ZP, covered, night, satin_cloth, tooth, zip_mats, zip_top
from letters import cushions
from pictures import CORAL, CREAMC, GOLDC, SKY, Toy, bang, rod

NUM = 2.73          # height of the em in tiles: figures are 1.7 tiles high
GOLDS = "0123456789.,:+–×/KMBTQaiSxpOcNoDUVge"
CREAMS = GOLDS
NAMES = {".": "dot", ",": "comma", "+": "plus", "–": "minus", "-": "minus", ":": "colon", "×": "times", "/": "slash", "!": "oi", "¡": "io", "?": "query"}


def key(ch):
    """Like Puffs.Key in the game: small letters get an l in front, because some file systems cannot tell them from capitals."""
    return NAMES.get(ch) or ("l" + ch if ch.islower() else ch)


# ------------------------------------------------------------------------------------------------ the zip in pieces

@part
def zipper():
    stage(front=0.50, key=1.1)
    m = zip_mats(lining="#FFF3DC")
    t = Tray(gap=0.5, width=17)
    L, x0, x1 = ZL, 0.22, ZL - 0.30
    k = np.arange(x0 - 0.1, x1 + 0.12, ZP)

    def ends(z0, z1):
        for a in (0.10, L - 0.12):
            sdf("stop", lambda P: sd_box(P, (a, -0.06, (z0 + z1) / 2), (0.055, 0.10, (z1 - z0) / 2), 0.04), (a - 0.1, -0.2, z0 - 0.05), (a + 0.1, 0.1, z1 + 0.05), 0.01, m["st"])

    def upper(h):
        def b():
            zip_top(m, L, h)
            x = np.linspace(0.08, L - 0.10, 800)
            yarn("cord", np.stack([x, np.full(800, -0.05), np.full(800, 0.105)], -1), 0.030, m["cord"], plies=2, pitch=0.15, seg=8)
            copies(tooth(m["st"]), [(a, -0.055, 0.0) for a in k])
            ends(0.0, 0.16)
        return b
    t.cell("zip_top", 8.2, 1.4, upper(0.92), left=-0.3, bottom=-0.22)
    t.cell("zip_slim", 8.2, 0.9, upper(0.40), left=-0.3, bottom=-0.22)

    def lower():
        low = 0.36
        x, v = np.linspace(0, L, 700), np.linspace(0.07, 0.07 + low, 22)
        X, V = np.meshgrid(x, v, indexing="ij")
        e = np.clip((V - 0.07) / low, 0, 1)
        Y = -0.05 - 0.025 * np.sin(np.pi * e) ** 0.6 + 0.035 * np.clip((e - 0.85) / 0.15, 0, 1) ** 2 + 0.018 * np.sin(X * 3.1 + 1) * e
        a = np.clip((0.018 - np.abs(0.07 + low - V - 0.075)) / 0.006 + 0.5, 0, 1).reshape(-1, 1)
        o = mesh("low", np.stack([X, Y, -V], -1).reshape(-1, 3), grid_quads(700, 22), mat=m["tape"], uv=np.stack([X, -V], -1).reshape(-1, 2), attrs={"col": m["col"] * (1 - a) + m["line"] * a})
        mod(o, "SOLIDIFY", thickness=0.03, offset=0)
        q = np.linspace(0.08, L - 0.10, 800)
        yarn("cord", np.stack([q, np.full(800, -0.07), np.full(800, -0.105)], -1), 0.030, m["cord"], plies=2, pitch=0.15, seg=8)
        copies(tooth(m["st"]), [(a + ZP / 2, -0.065, 0.0) for a in k], [(0, 180, 0)] * len(k))
        ends(-0.16, 0.0)
    t.cell("zip_low", 8.2, 0.8, lower, left=-0.3, bottom=-0.60)

    def lining():
        x, v = np.linspace(-0.3, L + 0.3, 500), np.linspace(0, 1, 40)
        A, B = np.meshgrid(x, v, indexing="ij")
        Z = 0.14 - 1.16 * B
        Y = 0.10 - 0.10 * np.sin(np.pi * np.clip(B * 1.15, 0, 1)) + 0.035 * np.sin(A * 7.0 + 1.5 * np.sin(A * 1.3)) * np.sin(np.pi * np.clip(B * 1.1, 0, 1))
        mesh("lining", np.stack([A, Y, Z], -1).reshape(-1, 3), grid_quads(500, 40), mat=m["lin"], uv=np.stack([A, Z], -1).reshape(-1, 2))
    t.cell("zip_lin", 8.2, 1.2, lining, left=-0.3, bottom=-1.04)

    def body():
        s = polygon([(-0.34, -0.31), (0.30, -0.22), (0.36, 0.0), (0.30, 0.22), (-0.34, 0.31), (-0.27, 0.0)], r=[0.10, 0.10, 0.12, 0.10, 0.10, 0.16])
        sheet("slider", s, lambda a, b, d, q, dm: 0.10 * edge(d, 0.10) + 0.02 * np.sqrt(dm), m["st"], step=0.0075, y=-0.12, back=0.05)
        tube("bridge", np.stack([np.linspace(-0.17, 0.19, 40), -0.22 - 0.13 * np.sin(np.linspace(0, math.pi, 40)) ** 0.5, np.zeros(40)], -1), 0.050, m["st"], seg=20)
    t.cell("zip_slider", 0.9, 0.8, body)

    def pull(mat):
        def b():
            p = polygon([(-0.115, 0.10), (-0.185, -0.74), (0.185, -0.74), (0.115, 0.10)], r=[0.11, 0.17, 0.17, 0.11], n=14)
            hole = lambda a, b_, D: smax(np.maximum(D, 0.050 - np.hypot(a, b_ + 0.015)), 0.060 - np.hypot(np.maximum(np.abs(a) - 0.035, 0), b_ + 0.55), 0.01)
            sheet("pull", p, lambda a, b_, d, q, dm: 0.060 * edge(d, 0.06), mat, step=0.0075, dist=hole, back=0.03)
        return b
    t.cell("zip_pull", 0.6, 1.1, pull(m["gold"]), bottom=-0.88)
    t.cell("zip_pull_cream", 0.6, 1.1, pull(enamel("pullc", lin("#FFF0D2"), rough=0.12, wobble=0.04)), bottom=-0.88)
    shoot(t, "zipper")


# ------------------------------------------------------------------------------------------------ numerals and letters

def outer(s):
    """A letter without its holes: the felt behind it is one piece, so that the holes are dark on any ground."""
    def free(c):
        return not any(o is not c and (Shape([o])(c[:, 0], c[:, 1]) < 0).all() for o in s.c)
    return Shape([c for c in s.c if free(c)])


def numeral(ch, m, c, i):
    def b():
        s = glyph("puff", ch, NUM)
        stuffed("num", s, 0.30, m, w=0.22, seed=i, step=0.015)
        cord(s, 0.042, c, y=-0.01)
    return b


@part
def numerals():
    adv = lambda ch: (GLYPHS["puff"]["glyphs"][ch]["adv"] + 0.012) * NUM
    for name, chars, col, cc in (("gold", GOLDS, "#FFC03F", "#FFE0A0"), ("cream", CREAMS, "#FFF0D2", "#FFFDF4")):
        stage(front=0.3, key=1.15)
        t = Tray(gap=0.25, width=20)
        m, c = sateen(name, lin(col)), wool(name + "cord", lin(cc), rnd=False, var=0.05)
        for i, ch in enumerate(chars):
            t.cell(f"num_{name}_{key(ch)}", adv(ch) + 0.30, 2.65 if ch == "/" else 2.40, numeral(ch, m, c, i), left=-0.15, bottom=-0.60, note={"adv": round(adv(ch), 4)})
        shoot(t, "numerals_" + name)
    stage(front=0.3, key=1.15)
    t = Tray(gap=0.25, width=20)
    n = night()
    for i, ch in enumerate(GOLDS):
        s = outer(glyph("puff", ch, NUM))
        t.cell("num_back_" + key(ch), adv(ch) + 0.60, 2.95 if ch == "/" else 2.70, lambda: cut("back", s, n, off=0.15, thick=0.05, seed=i, step=0.02), left=-0.30, bottom=-0.75, note={"adv": round(adv(ch), 4)})
    shoot(t, "numerals_back")


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!¡?.,-×+:"


@part
def letters():
    """Headlines: cream cushions with a golden cord."""
    E = 2.52            # capitals are 1.55 tiles high
    adv = lambda ch: (GLYPHS["puff"]["glyphs"][ch]["adv"] + 0.045) * E
    stage(front=0.45, key=1.2)
    cl, c = quilting("hcloth", lin("#FFF4E0"), weave=40, bump=0.25, wrinkle=0.12, glow=0.10), wool("hc", lin("#FFD98F"), rnd=False, var=0.04)
    t = Tray(gap=0.25, width=24)

    def face(ch, i):
        def b():
            s = glyph("puff", ch, E, 0.0225 * E)
            sheet("cushion", s, lambda x, z, d, q, dm: np.maximum(0.25 * np.sqrt(dm) * (0.35 + 0.65 * edge(d, 0.10)) * (1 + 0.06 * fbm(np.stack([x, z], -1), 1.5, i))
                                                                  - 0.020 * (0.5 + 0.5 * vnoise(q * 5.5, 1.0, i + 3)) * np.exp(-((d - 0.08) / 0.08) ** 2), 0), cl, step=0.015)
            cord(s, 0.044, c, y=-0.02, pitch=5.4)
        return b
    for i, ch in enumerate(LETTERS):
        t.cell("let_" + key(ch), adv(ch) + 0.30, 2.30, face(ch, i), left=-0.15, bottom=-0.50, note={"adv": round(adv(ch), 4)})
    shoot(t, "letters")
    stage(front=0.45, key=1.2)
    n = night(col="#1F184C")
    t = Tray(gap=0.25, width=24)
    for i, ch in enumerate(LETTERS):
        s = outer(glyph("puff", ch, E, 0.0225 * E))
        t.cell("letb_" + key(ch), adv(ch) + 0.60, 2.60, lambda: cut("back", s, n, off=0.15, thick=0.06, seed=i, step=0.02), left=-0.30, bottom=-0.65, note={"adv": round(adv(ch), 4)})
    shoot(t, "letters_back")


# ------------------------------------------------------------------------------------------------ small things

@part
def bits():
    stage(front=0.45, key=1.15)
    t = Tray(gap=0.4, width=12)
    tw1, tw2 = wool("s1", lin("#FFF0D0"), rnd=False), wool("s2", lin("#E8C27E"), rnd=False)
    P = 0.16                # one turn of the string: the piece is eight turns long and repeats

    def string():
        z = np.linspace(-0.4, 8 * P + 0.4, 600)
        paths, rp = ply_paths(np.stack([np.zeros(600), np.zeros(600), z], -1), 0.030, 2, P)
        for pp, m in zip(paths, (tw1, tw2)):
            tube("string", pp, rp, m, seg=10)
    t.cell("string", 0.25, 8 * P, string, left=-0.125, bottom=0.0, note={"border": [1, 1, 1, 1]})      # a repeating piece: the packing must not trim it
    t.cell("thumb_plain", 2.1, 2.1, lambda: covered(0.86, "#3B3580", "#FFDDA0"))
    t.cell("thumb_plain_down", 2.1, 2.1, lambda: covered(0.86, "#3B3580", "#FFDDA0", pressed=True))
    shoot(t, "bits")


@part
def more_pictures():
    """One more of you: a golden one with a smaller one at its side."""
    stage(front=0.40, key=1.2)
    t = Tray(gap=0.3, width=14)
    n = night(col="#1F184C")

    def reflex():
        q = Toy(n)
        a, b = bang(0.74, -0.52, -0.66, lean=-0.06)
        q.add(a, "#FFD98A", 0.18).add(b, "#FFD98A", 0.14)
        a, b = bang(1.08, 0.20, -0.82)
        q.add(a, GOLDC, 0.30).add(b, GOLDC, 0.22)
        q.build()
    t.cell("pic_reflex", 2.7, 2.3, reflex, bottom=-1.15)

    def tin():
        """A needle with its thread."""
        st = steel("needle", (0.90, 0.90, 0.95), rough=0.16)
        a = np.linspace(0, 1, 80)
        p = np.stack([-0.72 + 1.44 * a, np.zeros(80), -0.62 + 1.30 * a], -1)
        patch("back", [rod((-0.72, -0.62), (0.72, 0.68), 0.03, 0.10)], n, off=0.09)
        tube("needle", p, 0.018 + 0.055 * a ** 0.6, st, seg=20)
        u = np.linspace(0, 1, 200)
        yarn("thread", np.stack([0.64 - 1.25 * u + 0.10 * np.sin(u * 9), np.full(200, -0.10), 0.60 - 0.55 * u - 0.42 * np.sin(u * math.pi * 1.6) * (1 - u * 0.3)], -1), 0.052, wool("th", lin(CORAL), rnd=False), plies=2, pitch=0.22, seg=10)
    t.cell("pic_notion_needle", 2.1, 1.9, tin)
    shoot(t, "more_pictures", spp=64)


def union(shapes, half=1.1, n=420):
    """One outline around several shapes that overlap."""
    X = np.linspace(-half, half, n)
    gx, gz = np.meshgrid(X, X, indexing="ij")
    P, _, _, seg = march(gx, gz, np.min([q(gx, gz) for q in shapes], 0).reshape(gx.shape))
    nxt = dict(map(tuple, seg))
    ring = [seg[0, 0]]
    while nxt.get(ring[-1]) not in (None, ring[0]) and len(ring) < len(seg) + 2:
        ring.append(nxt[ring[-1]])
    return Shape([dense(P[ring], 0.012)])


@part
def tingle():
    """What you collect: an asterisk, because everybody here is a punctuation mark. Small (it flies about) and as a button."""
    stage(front=0.40, key=1.2)
    t = Tray(gap=0.3, width=10)
    n = night(col="#1F184C")

    def star(k, c, depth, back=True):
        def b():
            arms = [rod((0, 0), (k * 0.56 * math.sin(a), k * 0.56 * math.cos(a)), 0.135 * k, 0.235 * k) for a in np.arange(5) * 2 * math.pi / 5 + 0.10]
            s = union(arms)
            if back:
                patch("back", [s], n, off=0.10)
            soap("star", s, depth, plush("st", lin(c), var=0.02, glow=0.10), rim=0.13 * k)
        return b
    t.cell("tingle", 2.2, 2.2, star(1.0, GOLDC, 0.30))
    t.cell("tingle_bare", 2.2, 2.2, star(1.0, "#FFD45C", 0.30, back=False))
    shoot(t, "tingle", spp=64)


@part
def arrows():
    """This way: a little cushion, sewn onto things in the courses."""
    from glass import arrow_shape
    stage(front=0.40, key=1.2)
    t = Tray(gap=0.3, width=10)
    n = night(col="#1F184C")
    t.cell("arrow", 2.2, 2.0, lambda: Toy(n, off=0.09).add(arrow_shape(1.25, 0), CREAMC, 0.20, rim=0.10, glow=0.10).build())
    shoot(t, "arrows", spp=64)
