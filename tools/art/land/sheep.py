"""The knitted sheep. It is always asleep, also while it jumps.

    blender -b --factory-startup -P sheep.py -- [--scale 1] [--samples 128] [--only stand,jump,sleep]

512 x 384 pixels, 128 per unit (one unit = one tile), side view, facing right. Writes cache/sheep_*.exr"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bl
import props as P
import yarn as Y
from bl import lin
from yarn import egg, rot_y
from layers import STUDIO

ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=1.)
ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--only", default="stand,jump,sleep")
a = ap.parse_args(bl.argv())
TAU = 2 * math.pi
CREAM, FACE, HOOF, INK = "#fbf3e4", "#bda0a6", "#7d6876", "#3a2f48"


def knitted(f, w, h, yr, rng, wool, per=8, fuzzy=1.):
    """Covers an egg with stockinette. w, h: size of one stitch, yr: yarn radius."""
    for path, nn in Y.knit_egg(f, w, h, yr, rng):
        fib, tone = Y.spin(path, yr, rng, closed=True, per=per)
        wool.add(fib, tone + rng.normal(0, .12), yr * .17)
        n = int(len(path) * 2.6 * fuzzy)
        wool.add(Y.fuzz(path + nn * yr * .8, nn, n, yr * 1.5, rng, 1.1), rng.normal(.3, .4, n), yr * .032, taper=True)


def cord(path, rad, w, h, yr, rng, wool, per=7, fuzzy=1.):
    """A knitted tube along a path, for legs."""
    path = np.asarray(path, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    rows = max(3, int(s[-1] / h))
    t = P.unit(np.gradient(path, axis=0))
    side = np.array([0, 1., 0])
    b = P.unit(np.cross(t, side))
    rad = np.broadcast_to(np.asarray(rad, float), (len(path),))

    def surf(v, th):
        q = np.clip(v / rows, 0, 1) * s[-1]
        c = np.stack([np.interp(q, s, path[:, i]) for i in range(3)], -1)
        u = np.stack([np.interp(q, s, b[:, i]) for i in range(3)], -1)
        rr = np.interp(q, s, rad)
        n = u * np.cos(th)[:, None] + side * np.sin(th)[:, None]
        return c + n * rr[:, None], n
    n = max(6, int(round(TAU * rad.mean() / w)))
    for pth, nn in Y.stockinette(surf, rows, lambda j: n, yr, rng):
        fib, tone = Y.spin(pth, yr, rng, closed=True, per=per)
        wool.add(fib, tone, yr * .17)
        k = int(len(pth) * 2. * fuzzy)
        wool.add(Y.fuzz(pth + nn * yr * .8, nn, k, yr * 1.5, rng, 1.1), rng.normal(.3, .4, k), yr * .034, taper=True)


def arc_thread(points, normal, r, rng, wool):
    """One embroidered line, twisted from dark thread."""
    points = np.asarray(points, float)
    t = np.linspace(0, 1, len(points))
    q = np.linspace(0, 1, 40)
    p = np.stack([np.interp(q, t, points[:, i]) for i in range(3)], 1)
    k = np.ones(7) / 7
    p = np.stack([np.convolve(np.pad(p[:, i], 3, mode="edge"), k, "valid") for i in range(3)], 1)
    p = p + np.asarray(normal, float) * (r * .9 - 2.2 * r * np.abs(q * 2 - 1)[:, None] ** 8)
    fib, tone = Y.spin(p, r, rng, per=7)
    wool.add(fib, tone * .5, r * .2)


def ear(root, aim, droop, length, width, mat, me):
    """Felt ear: a leaf folded lengthwise, hanging from its root."""
    n, m = 15, 9
    t = np.linspace(0, 1, n)
    aim = np.asarray(aim, float)
    path = np.zeros((n, 3))
    d = P.unit(aim[None])[0]
    pos = np.asarray(root, float)
    for i in range(n):
        path[i] = pos
        d = P.unit((d + np.array([0, 0, -droop / n]))[None])[0]
        pos = pos + d * length / n
    tg = P.unit(np.gradient(path, axis=0))
    across = P.unit(np.cross(tg, np.array([0, -1., .25]) * 1.))
    nn = np.cross(across, tg)
    wd = width * np.sin(np.pi * np.clip(t * .93 + .07, 0, 1)) ** .62
    u = np.linspace(-1, 1, m)
    front = path[:, None] + across[:, None] * (u * wd[:, None])[..., None] + nn[:, None] * ((np.abs(u) ** 1.6) * wd[:, None] * .55)[..., None]
    th = .035
    back = front - nn[:, None] * th
    loop = np.concatenate([front, back[:, ::-1]], 1)
    me.add(loop.reshape(-1, 3), P.grid_faces(n, 2 * m, close_m=True), mat)


def build(pose, S):
    rng = np.random.default_rng(12)
    body, face = Y.Wool(), Y.Wool()
    dark = Y.Wool()
    felt = P.Mesh()
    f_face, f_hoof, f_ear = P.felt2(FACE, FACE, .6), P.felt2(HOOF, HOOF, .6), P.felt2("#cbaeb2", "#cbaeb2", .6)
    cfg = dict(stand=dict(z=1.38, turn=0., head=(1.16, 1.50), nod=32.), jump=dict(z=1.62, turn=-13., head=(1.22, 1.98), nod=8.), sleep=dict(z=.92, turn=0., head=(1.18, .66), nod=20.))[pose]
    r = np.array([1.10, .84, .86]) if pose != "sleep" else np.array([1.20, .92, .80])
    c = np.array([-.20, 0, cfg["z"]])
    R = rot_y(cfg["turn"])
    f = egg(c, r, cfg["turn"], 2.25, 1. if pose != "sleep" else .84)
    knitted(f, .172, .128, .043, rng, body)
    co, fa = P.ball((0, 0, 0), r * .955, 40, 24)
    inner = P.Mesh().add(co @ R.T + c, fa, P.felt2(CREAM, CREAM, .6)).build("inner")
    on = lambda x, y, z: np.array([x, y, z]) @ R.T + c  # a point in the frame of the body

    # legs: knitted tubes with felt hooves
    if pose == "stand":
        legs = [((-.62, -.34, -.60), (-.66, -.36, -1.22)), ((-.36, .34, -.60), (-.34, .34, -1.20)), ((.42, -.34, -.62), (.44, -.36, -1.22)), ((.66, .34, -.60), (.70, .34, -1.20))]
    elif pose == "jump":
        legs = [((-.74, -.34, -.42), (-1.34, -.36, -.84)), ((-.60, .34, -.46), (-1.12, .34, -1.02)), ((.62, -.34, -.46), (1.22, -.36, -.80)), ((.48, .34, -.50), (.96, .34, -1.00))]
    else:
        legs = [((.50, -.46, -.54), (1.00, -.54, -.60)), ((.62, .30, -.54), (1.16, .20, -.60))]
    for p0, p1 in legs:
        p0, p1 = on(*p0), on(*p1)
        if pose == "stand":
            p1[2] = .16
        t = np.linspace(0, 1, 12)[:, None]
        bow = np.array([0, 0, -1.]) * (.10 if pose == "jump" else 0) * np.sin(np.pi * t)
        path = p0 + (p1 - p0) * t + bow
        cord(path, .122, .098, .078, .027, rng, face)
        d = P.unit((path[-1] - path[-2])[None])[0]
        felt.add(*P.tube(path[:11] if len(path) > 11 else path, .105, 14), f_face)
        hoof = path[-1] + d * np.linspace(-.05, .15, 8)[:, None]
        rad = np.array([.125, .145, .152, .155, .154, .147, .126, .065])
        felt.add(*P.tube(hoof, rad, 22), f_hoof)

    # head
    hc = np.array([cfg["head"][0], -.06, cfg["head"][1]])
    hr = np.array([.52, .37, .385])
    nod = cfg["nod"]
    H = rot_y(nod)
    h = egg(hc, hr, nod, 2.15)
    knitted(h, .098, .076, .030, rng, face, per=7)
    co, fa = P.ball((0, 0, 0), hr * .95, 30, 18)
    felt.add(co @ H.T + hc, fa, f_face)
    hd = lambda x, y, z: np.array([x, y, z]) @ H.T + hc

    def on_face(x, z):
        """Point of the near cheek at head coordinates x, z."""
        q = 1 - (abs(x) / hr[0]) ** 2.15 - (abs(z) / hr[2]) ** 2.15
        y = -hr[1] * max(q, 0) ** (1 / 2.15)
        return np.array([x, y - .035, z])

    # a closed eye: one curve and three lashes, embroidered
    toward = np.array([0, -1, 0])
    ex, ez = .20, .03
    e = [on_face(ex + .135 * math.cos(t), ez + .105 * math.sin(t)) for t in np.linspace(np.pi * 1.02, np.pi * 1.98, 13)]
    arc_thread([hd(*q) for q in e], toward, .029, rng, dark)
    for t, l in ((1.16, .085), (1.42, .10), (1.70, .085)):
        c0, s0 = math.cos(np.pi * t), math.sin(np.pi * t)
        q = [on_face(ex + (.135 + k) * c0, ez + (.105 + k) * s0) for k in np.linspace(0, l, 5)]
        arc_thread([hd(*v) for v in q], toward, .018, rng, dark)
    # nostril and a contented mouth
    q = [on_face(.45, .03 + .06 * (t - .5)) for t in np.linspace(0, 1, 5)]
    arc_thread([hd(*v) for v in q], toward, .019, rng, dark)
    q = [on_face(.36 + .085 * math.cos(t), -.15 + .05 * math.sin(t)) for t in np.linspace(np.pi * 1.05, np.pi * 1.9, 9)]
    arc_thread([hd(*v) for v in q], toward, .017, rng, dark)

    # ears
    for s in (-1, 1):
        root = hd(-.21, s * .30, .17)
        if pose == "jump":
            ear(root, (-.8, s * .55, .75), .9, .62, .16, f_ear, felt)
        else:
            ear(root, (-.55, s * .9, .18), 2.8, .62, .16, f_ear, felt)

    # a mop of curls between the ears, and the tail
    def curls(centre, rr, n, size, yr):
        p, nn = P.curls(centre, rr, n, size, rng)
        for q, v in zip(p, nn):
            fib, tone = Y.spin(q, yr, rng, per=6)
            body.add(fib, tone + rng.normal(0, .2), yr * .2)
            body.add(Y.fuzz(q, np.repeat(v[None], len(q), 0), 22, yr * 1.8, rng), rng.normal(.3, .4, 22), yr * .05, taper=True)
        inner2.add(*P.ball(centre, np.asarray(rr) * .92, 20, 12), P.felt2(CREAM, CREAM, .6))
    inner2 = P.Mesh()
    curls(hd(-.20, 0, .34), (.27, .29, .17), 46, .078, .034)
    curls(on(-r[0] - .07, 0, .12), (.15, .15, .15), 30, .065, .032)

    wool_c, wool_f = wool_mat(CREAM, .42), wool_mat(FACE, .3)
    obs = [bl.put(S, inner), bl.put(S, inner2.build("inner2")), bl.put(S, felt.build("felt")),
           bl.put(S, body.build("body", wool_c)), bl.put(S, face.build("face", wool_f)), bl.put(S, dark.build("dark", wool_mat(INK, .1)))]
    return obs


def wool_mat(col, through):
    key = ("wm", col)
    if key in P._mats:
        return P._mats[key]
    m, n, out = bl.material("wool_" + col)
    v = n.math("MULTIPLY_ADD", n.attr("tint"), .10, 1.)
    c = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=lin(col))
    n.set(c.inputs["Scale"], v)
    dif = n.add("ShaderNodeBsdfDiffuse", Color=c.outputs[0])
    tr = n.add("ShaderNodeBsdfTranslucent", Color=c.outputs[0])
    n.set(out.inputs[0], n.add("ShaderNodeMixShader", _0=through, _1=dif.outputs[0], _2=tr.outputs[0]).outputs[0])
    P._mats[key] = m
    return m


S = bl.start(int(512 * a.scale), int(384 * a.scale), a.samples)
pitch = 8
up = np.array([0, math.sin(math.radians(pitch)), math.cos(math.radians(pitch))])
fwd = np.array([0, math.cos(math.radians(pitch)), -math.sin(math.radians(pitch))])
bl.ortho(S, up * (1.5 - .12) - fwd * 30, pitch, 4.)
for sn in STUDIO["suns"]:
    bl.sun(S, *sn[:3], lin(sn[3]), sn[4])
bl.sky(S, STUDIO["sky"], STUDIO["glow"], STUDIO["sky_strength"])
sets = {}
for pose in a.only.split(","):
    sets[pose] = build(pose, S)
P.use_state("numb")
for pose, obs in sets.items():
    for k, o in sets.items():
        for ob in o:
            ob.hide_render = k != pose
    S.camera.location = up * (1.38 + (.078 if pose == "sleep" else 0.)) - fwd * 30  # lying or standing, all touch the ground 9 pixels above the lower edge
    bl.render_exr(S, os.path.join(bl.CACHE, f"sheep_{pose}.exr"))
