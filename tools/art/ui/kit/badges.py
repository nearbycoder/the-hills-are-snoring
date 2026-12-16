"""Merit badges: what Oi has learned. Twill, satin stitch, an overlocked edge. Spent ones are dark, only the outline is left."""
from kit import *
from stand import night


def undo_arrow(R=0.30, w=0.135, x=0.0, z=0.0):
    """Arrow that runs back round: Second Thought."""
    a0, a1 = math.radians(-62), math.radians(168)
    t = np.linspace(a0, a1, 50)
    out = np.stack([(R + w / 2) * np.cos(t), (R + w / 2) * np.sin(t)], -1)
    inn = np.stack([(R - w / 2) * np.cos(t), (R - w / 2) * np.sin(t)], -1)[::-1]
    c, s = math.cos(a1), math.sin(a1)
    tip = np.array([R * c, R * s]) + np.array([-s, c]) * 0.30
    h = 0.255
    head = np.array([[(R + h) * c, (R + h) * s], tip, [(R - h) * c, (R - h) * s]])
    cap = np.stack([R * math.cos(a0) + w / 2 * np.cos(a0 - np.linspace(0, math.pi, 10)[1:-1]), R * math.sin(a0) + w / 2 * np.sin(a0 - np.linspace(0, math.pi, 10)[1:-1])], -1)[::-1]
    p = np.concatenate([out, head, inn, cap])
    return Shape([p]).moved(x, z)


def sign_of(which):
    """The sign on each ability, centred in a circle of radius 0.68."""
    if which == "line":
        e = 0.98
        return [glyph("capra", "U", e, 0, -0.205, center=True), rounded(0.80, 0.135, 0.065, 0, -0.395)], 0
    if which == "lean":
        e = 1.32
        return [glyph("capra", "I", e, -0.105, -0.445, center=True, shear=0.26)], 0
    if which == "bold":
        return [glyph("capra", "B", 1.30, 0.005, -0.440, center=True)], 0
    if which == "back":
        return [undo_arrow(0.315, 0.150, 0.03, -0.03)], 25
    return [glyph("capra", "¡", 1.22, 0, -0.205, center=True)], 0


def badge(which, spent=False, R=0.80):
    if spent:
        cl = quilting("twill_s", lin("#3A3274"), weave=34, twill=True, bump=0.35, wrinkle=0.05, sheen=0.3)
        edge_ = thread("edge_s", lin("#6A609E"))
    else:
        cl = quilting("twill", lin(MINT), weave=34, twill=True, bump=0.35, wrinkle=0.05, sheen=0.25)
        edge_ = thread("edge", lin("#F4FFF8"))
    ink, mint = thread("ink", lin("#1F1848"), shine=0.5), thread("mint", lin("#57C7A2"))
    d = disc(R - 0.06)
    sheet("disc", d, lambda x, z, dd, s, dm: 0.03 + 0.045 * np.sqrt(dm), cl, step=0.02, y=0.0)
    merrow(R - 0.075, 0.078, edge_, r=0.021, y=-0.045)
    shapes_, ang = sign_of(which)
    for i, s in enumerate(shapes_):
        if spent:
            for c in s.c:
                p = dense(c, 0.02)
                yarn("outline", np.stack([p[:, 0], np.full(len(p), -0.098), p[:, 1]], -1), 0.024, mint, plies=2, pitch=0.13, closed=True, seg=8)
        else:
            satin(s, ink, r=0.0165, angle=ang if i == 0 else 90, height=0.055, y=-0.070, seed=i, longest=0.62)


@part
def badges():
    stage(front=0.45, key=1.15)
    t = Tray(gap=0.3, width=11)
    for spent in (False, True):
        for k in ("line", "lean", "bold", "back", "turn"):
            t.cell("badge_" + k + ("_spent" if spent else ""), 1.84, 1.84, lambda: badge(k, spent))
    shoot(t, "badges", spp=64)
