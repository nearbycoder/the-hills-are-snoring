"""The zip on the page that loads the browser version: the pieces of the game's zip, twice as sharp and with two halves alike, because on the page they come apart."""
from kit import *
from glass import ZL, ZP, tooth, zip_mats, zip_top

TAPE = 0.46


def halves(m, up):
    x0, x1 = 0.22, ZL - 0.30
    k = np.arange(x0 - 0.1, x1 + 0.12, ZP)
    x = np.linspace(0.08, ZL - 0.10, 800)
    s = 1 if up else -1
    if up:
        zip_top(m, ZL, TAPE)
    else:
        v = np.linspace(0.07, 0.07 + TAPE, 24)
        X, V = np.meshgrid(np.linspace(0, ZL, 700), v, indexing="ij")
        e = np.clip((V - 0.07) / TAPE, 0, 1)
        Y = -0.03 + 0.035 * np.clip((e - 0.85) / 0.15, 0, 1) ** 2 + 0.016 * np.sin(X * 1.7 + 1) * np.sin(np.pi * e)
        a = np.clip((0.018 - np.abs(TAPE + 0.07 - V - 0.085)) / 0.006 + 0.5, 0, 1).reshape(-1, 1)
        o = mesh("low", np.stack([X, Y, -V], -1).reshape(-1, 3), grid_quads(700, 24), mat=m["tape"], uv=np.stack([X, -V], -1).reshape(-1, 2), attrs={"col": m["col"] * (1 - a) + m["line"] * a})
        mod(o, "SOLIDIFY", thickness=0.03, offset=0)
    yarn("cord", np.stack([x, np.full(800, -0.06), np.full(800, 0.105 * s)], -1), 0.030, m["cord"], plies=2, pitch=0.15, seg=8)
    copies(tooth(m["st"]), [(a + (0 if up else ZP / 2), -0.06, 0.0) for a in k], None if up else [(0, 180, 0)] * len(k))


@part
def zip_up():
    stage(front=0.50, key=1.1)
    halves(zip_mats(), True)
    snap("web_zip_up", 8.2, 1.0, left=-0.3, bottom=-0.30, scale=2)


@part
def zip_low():
    stage(front=0.50, key=1.1)
    halves(zip_mats(), False)
    snap("web_zip_low", 8.2, 1.0, left=-0.3, bottom=-0.70, scale=2)


@part
def slider():
    stage(front=0.50, key=1.1)
    m = zip_mats()
    s = polygon([(-0.34, -0.31), (0.30, -0.22), (0.36, 0.0), (0.30, 0.22), (-0.34, 0.31), (-0.27, 0.0)], r=[0.10, 0.10, 0.12, 0.10, 0.10, 0.16])
    sheet("slider", s, lambda a, b, d, q, dm: 0.10 * edge(d, 0.10) + 0.02 * np.sqrt(dm), m["st"], step=0.0075, y=-0.12, back=0.05)
    tube("bridge", np.stack([np.linspace(-0.17, 0.19, 40), -0.22 - 0.13 * np.sin(np.linspace(0, math.pi, 40)) ** 0.5, np.zeros(40)], -1), 0.050, m["st"], seg=20)
    snap("web_slider", 0.9, 0.8, scale=3)


@part
def pull():
    stage(front=0.50, key=1.1)
    m = zip_mats()
    p = polygon([(-0.115, 0.10), (-0.185, -0.74), (0.185, -0.74), (0.115, 0.10)], r=[0.11, 0.17, 0.17, 0.11], n=14)
    hole = lambda a, b, D: smax(np.maximum(D, 0.050 - np.hypot(a, b + 0.015)), 0.060 - np.hypot(np.maximum(np.abs(a) - 0.035, 0), b + 0.55), 0.01)
    sheet("pull", p, lambda a, b, d, q, dm: 0.060 * edge(d, 0.06), m["gold"], step=0.0075, dist=hole, back=0.03)
    snap("web_pull", 0.6, 1.1, bottom=-0.88, scale=3)


@part
def oi_big():
    """Oi, who runs behind the opening: felt, body and one eye, put together by tools/web/art.py."""
    from hero import cheek, eye_at, eye_mats, fibre, mark, night, plush
    s, d = mark()
    frame = dict(w=1.3, h=1.95, left=-0.65, bottom=-0.16, scale=2.5)
    for name in ("web_oi_b", "web_oi"):
        stage(front=0.40, key=1.2)
        if name == "web_oi_b":
            patch("back", [s, d], night(col="#1F184C"), off=0.085, seed=0)
        else:
            cream, f1 = plush("oi", lin("#FFF8EA"), var=0.015, glow=0.10), fibre("f1", lin("#FFFAF0"))
            for n, z, depth, rim in (("top", s, 0.30, 0.11), ("dot", d, 0.22, 0.09)):
                fuzz(soap(n, z, depth, cream, rim=rim, seed=0), f1, per_tile2=4200, length=0.018, r=0.0011, lay=1.0, seed=0)
        snap(name, spp=64, **frame)
    stage(front=0.40, key=1.2)
    eye_at(0, -0.1, 0, eye_mats())
    snap("web_eye", 0.36, 0.36, scale=2.5)
    stage(front=0.40, key=1.2)
    cheek(0, 0, 0)
    snap("web_cheek", 0.2, 0.14, scale=2.5)
