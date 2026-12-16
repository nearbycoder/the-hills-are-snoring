"""Oi, the crowd and everything that snores, in separate pieces, so that the game can stretch, squash and tilt them.

Names ending in _b show the piece on its dark felt, the same name without it only the piece. The game draws all the dark ones first and the bright ones on top,
so that the felt of one piece never covers the other.
"""
from kit import *
from stand import DOT, cheek, eye_at, eye_mats, mark, night


def pieces(t, prefix, m, n, fz, parts, box, seed=0, off=0.085):
    for name, (shape, depth, rim) in parts.items():
        for felt_ in (True, False):
            def b():
                if felt_:
                    patch("back", [shape], n, off=off, seed=seed)
                o = soap(name, shape, depth, m, rim=rim, seed=seed)
                if fz:
                    fuzz(o, fz, per_tile2=4200, length=0.018, r=0.0011, lay=1.0, seed=seed)
            t.cell(prefix + name + ("_b" if felt_ else ""), build=b, **box)


def zee(w=0.92, h=0.98, t=0.25, r=0.06):
    """A fat Z, its middle in the origin."""
    x, y = w / 2, h / 2
    return polygon([(-x, y), (x, y), (x, y - t * 0.9), (-x + t * 1.45, -y + t), (x, -y + t), (x, -y), (-x, -y), (-x, -y + t * 0.9), (x - t * 1.45, y - t), (-x, y - t)], r=r)


@part
def oi():
    stage(front=0.40, key=1.2)
    n = night(col="#1F184C")
    cream, f1 = plush("oi", lin("#FFF8EA"), var=0.015, glow=0.10), fibre("f1", lin("#FFFAF0"))
    s, d = mark()
    ring = Shape([disc(DOT, 0, DOT).c[0], disc(0.130, 0, DOT).c[0]])
    t = Tray(gap=0.3, width=12)
    box = dict(w=1.3, h=1.95, left=-0.65, bottom=-0.16)
    pieces(t, "oi_", cream, n, f1, {"top": (s, 0.30, 0.11), "dot": (d, 0.22, 0.09), "ring": (ring, 0.12, 0.05)}, box)
    eye = eye_mats()

    t.cell("oi_eye", 0.36, 0.36, lambda: eye_at(0, -0.1, 0, eye))
    t.cell("oi_cheek", 0.2, 0.14, lambda: cheek(0, 0, 0))
    shoot(t, "oi", spp=64)


@part
def crowd():
    stage(front=0.40, key=1.2)
    n = night(col="#7A2E10")              # the crowd has a burnt edge and Oi a dark one, so that Oi is never lost among them
    gold, f2 = plush("gold", lin("#FFC341"), var=0.03, glow=0.08), fibre("f2", lin("#FFD98A"))
    amber, f3 = plush("amber", lin("#FF8A2A"), var=0.03, glow=0.10), fibre("f3", lin("#FFB870"))
    s, d = mark()
    t = Tray(gap=0.3, width=12)
    box = dict(w=1.3, h=1.95, left=-0.65, bottom=-0.16)

    def one(m, f, back):
        def b():
            patch("back", [s, d], n, off=back, seed=4)
            for o in (soap("dot", d, 0.22, m, rim=0.09, seed=6), soap("stroke", s, 0.30, m, rim=0.11, seed=4)):
                fuzz(o, f, per_tile2=4200, length=0.018, r=0.0011, lay=1.0, seed=4)
        return b
    t.cell("re", build=one(gold, f2, 0.060), **box)
    t.cell("re_loud", build=one(amber, f3, 0.060), **box)
    pink = sateen("pink", lin("#FF2F74"), glow=0.10)
    for name, m, f in (("zed_gold", gold, f2), ("zed_pink", pink, None)):
        def b():
            z = zee()
            patch("back", [z], n, off=0.075, seed=2)
            o = soap("z", z, 0.24, m, rim=0.10, seed=2)
            if f:
                fuzz(o, f, per_tile2=4200, length=0.018, r=0.0011, lay=1.0, seed=4)
        t.cell(name, 1.3, 1.4, b)
    sky, f4 = plush("sky", lin("#BFE4FF"), var=0.02, glow=0.12), fibre("f4", lin("#E8F6FF"))
    q = glyph("capra", "?", 2.0, 0, 0, center=True)

    def dream():
        patch("back", [q], n, off=0.070, seed=3)
        fuzz(soap("q", q, 0.22, sky, rim=0.09, seed=3), f4, per_tile2=4200, length=0.018, r=0.0011, lay=1.0, seed=3)
    t.cell("dream", 1.3, 1.95, dream, bottom=-0.16)
    shoot(t, "crowd", spp=64)
