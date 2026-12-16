"""Trees, cottage and hedge as single pictures in pale, neutral colours, to be tinted by the game.

    blender -b --factory-startup -P single.py -- [--scale 1] [--samples 160] [--only tree_a,tree_b,tree_c,cottage,hedge]

128 pixels per unit (one unit = one tile), seen from the side and a little from above. Everything stands about 10 pixels above the lower edge.
Writes cache/<name>.exr; sprites.py finishes them."""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bl
import props as P
from bl import lin
from layers import STUDIO

SIZE = dict(tree_a=(512, 768), tree_b=(512, 768), tree_c=(512, 768), cottage=(512, 512), hedge=(1024, 256))
ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=1.)
ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--only", default=",".join(SIZE))
a = ap.parse_args(bl.argv())
TAU = 2 * math.pi
WOOL, FELT, WOOD, THREAD = "#fffaf0", "#f1ebe0", "#d9bd9c", "#fffdf6"
pair = lambda c: (c, c)
NEUTRAL = dict(wall=pair("#f4ecdf"), roof=[pair("#cdbfcd"), pair("#d8cbd5"), pair("#c3b5c6"), pair("#d1c4d2")], door=pair("#a9b3c6"), frame=pair("#dfe1ea"),
               thread=pair(THREAD), knob=pair("#fff6e0"), gable=pair("#8b93ab"), chimney=pair(WOOD), glass=pair("#8b93ab"), lamp=("#ffa356", "#ffa356", 1.5, 1.5))
obs = {k: [] for k in SIZE}
MATS = {}


def put(group, data, colour=WOOL, **kw):
    ob = bl.put(S, data, **kw)
    P.tint(ob, colour, colour)
    obs[group].append(ob)
    return ob


def stick(me, path, r0, r1):
    """A wooden peg with a soft lower edge."""
    path = np.asarray(path, float)
    t = np.linspace(0, 1, len(path))
    rad = r0 + (r1 - r0) * t
    rad[0] *= .8
    me.add(*P.tube(path, rad, 28), P.wood(WOOD, WOOD, .28))


def curve(points, n=24):
    """Smooth line through a few points."""
    from numpy.polynomial import polynomial as poly
    p = np.asarray(points, float)
    t = np.linspace(0, 1, len(p))
    q = np.linspace(0, 1, n)
    return np.stack([poly.polyval(q, poly.polyfit(t, p[:, i], len(p) - 1)) for i in range(3)], 1)


def fleece(shine=.5):
    """Soft pale wool for things seen from close by: hardly any darkness between the fibres."""
    m, n, out = bl.material("fleece")
    ob = n.add("ShaderNodeObjectInfo").outputs["Color"]
    t = n.add("ShaderNodeHairInfo").outputs["Intercept"]
    f = n.math("MULTIPLY", n.math("MULTIPLY_ADD", t, .14, .85), n.math("MULTIPLY_ADD", n.attr("tint"), .075, .98))
    c = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=ob)
    n.set(c.inputs["Scale"], f)
    dif, tr = n.add("ShaderNodeBsdfDiffuse", Color=c.outputs[0]), n.add("ShaderNodeBsdfTranslucent", Color=c.outputs[0])
    n.set(out.inputs[0], n.add("ShaderNodeMixShader", _0=shine, _1=dif.outputs[0], _2=tr.outputs[0]).outputs[0])
    return m


def ends(foot, out, length, rng, yarn=.052, per=44, fray=1.):
    """The cut ends of many pieces of yarn: foot, out (n, 3), length (n,). Three plies, twisted, frayed where the scissors went."""
    n = len(foot)
    m = 7
    a = P.unit(np.cross(out, rng.normal(0, 1, out.shape)))
    b = np.cross(out, a)
    t = np.linspace(0, 1, m)
    ply = rng.integers(0, 3, (n, per)) * TAU / 3
    rho, phi = yarn * .5 * np.sqrt(rng.uniform(0, 1, (n, per))), rng.uniform(0, TAU, (n, per))
    turn = (rng.uniform(0, TAU, n)[:, None, None] + ply[..., None]) + t * length[:, None, None] * 9.
    open_ = 1 + fray * t ** 2.5
    u = yarn * .55 * np.cos(turn) * open_ + (rho * np.cos(phi))[..., None] * open_ * 1.15
    v = yarn * .55 * np.sin(turn) * open_ + (rho * np.sin(phi))[..., None] * open_ * 1.15
    long = length[:, None] * (1 + rng.normal(0, .035, (n, per)))
    bend = rng.normal(0, .10, (2, n))[..., None, None] * (t ** 2) * length[:, None, None]
    wild = rng.normal(0, .016, (2, n, per))[..., None] * t ** 3
    p = foot[:, None, None] + out[:, None, None] * (long[..., None] * t)[..., None] + a[:, None, None] * (u + bend[0] + wild[0])[..., None] + b[:, None, None] * (v + bend[1] + wild[1])[..., None]
    tone = np.repeat(rng.normal(0, .6, n), per) + rng.normal(0, .35, n * per)
    return p.reshape(n * per, m, 3), tone


def lawn(me, r):
    """The scrap of felt that a tree is sewn onto. Hides where the wood goes into the ground."""
    turns = 288
    th = np.arange(turns) / turns * TAU
    teeth = np.abs(((th * 22 / TAU) % 1) * 2 - 1)
    t = np.linspace(0, 1, 22)[:, None]
    rad = r * (1 - .075 * teeth * np.clip((t - .6) / .4, 0, 1)) * (1 + .03 * np.sin(3 * th + 1)) * t
    z = .26 * np.cos(t * np.pi / 2) ** 1.5 + .045
    top = np.stack([rad * np.cos(th), rad * np.sin(th) * .8, z * np.ones_like(th)], -1)
    low = np.stack([rad * np.cos(th), rad * np.sin(th) * .8, 0 * rad], -1)
    me.add(np.concatenate([top, low[::-1]]).reshape(-1, 3), P.grid_faces(44, turns, close_m=True), P.felt2(FELT, FELT, .5))


def ball(group, name, centre, r, rng, seed, squash=(1, 1, .97), tone=0., me=None, yarn=.052):
    """One big pom-pom with yarn ends that you can count."""
    n = int(4 * np.pi * r * r / (yarn * 1.62) ** 2)
    u = P.sphere_points(n, rng, .9)
    far = r * (1 + .030 * P.lumps(u, seed) + rng.normal(0, .014, n))
    deep = .34 * r
    q = np.asarray(squash, float)
    p, t = ends(u * (far - deep)[:, None] * q + centre, P.unit(u + rng.normal(0, .07, u.shape)), np.full(n, deep), rng, yarn)
    put(group, P.wool_data(name, p, t + tone, .0050, MATS["fleece"], tip=.8))
    me.add(*P.ball(centre, q * r * .74, 40, 24), P.felt2("#efe7da", "#efe7da", .5))


def felt_fuzz(co, nr, number, rng, length=.045):
    """Short hairs that stand off a felt surface given as a grid of points and normals."""
    n, m, _ = co.shape
    i, j = rng.integers(0, n, number), rng.integers(0, m, number)
    p, d = co[i, j] + rng.normal(0, .012, (number, 3)), P.unit(nr[i, j] + rng.normal(0, .55, (number, 3)))
    side = P.unit(np.cross(d, rng.normal(0, 1, d.shape)))
    l = length * rng.uniform(.4, 1.3, number)[:, None, None]
    t = np.linspace(0, 1, 5)[None, :, None]
    return p[:, None] + d[:, None] * l * np.sin(t * 2.) + side[:, None] * l * t ** 2 * .8, rng.normal(0, .4, number)


def tree_a():
    rng = np.random.default_rng(5)
    me = P.Mesh()
    lawn(me, .74)
    stick(me, curve([(0, 0, .05), (.05, 0, 1.2), (.0, 0, 2.7)]), .15, .12)
    ball("tree_a", "a_ball", (.0, 0, 3.98), 1.56, rng, 11, me=me)
    put("tree_a", me.build("a_rest"))


def skirt(me, r0, r1, z0, z1, teeth, rng, tilt, n=30, turns=420):
    """One tier of the fir: thick felt with a pinked hem and a running stitch above it."""
    a = np.arange(turns) / turns * TAU
    ph = rng.uniform(0, TAU, 3)
    tri = np.abs(((a * teeth / TAU) % 1) * 2 - 1)

    def surf(t, a, tri):
        ripple = .062 * (np.sin(3 * a + ph[0]) + .7 * np.sin(5 * a + ph[1]) + .5 * np.sin(7 * a + ph[2]))
        r = r1 + (r0 - r1) * t ** .82 + ripple * t ** 2
        z = z1 + (z0 - z1) * t - .15 * tri * np.clip((t - .80) / .20, 0, 1) + .4 * ripple * t ** 2
        p = np.stack([r * np.cos(a), r * np.sin(a), z * np.ones_like(a)], -1)
        p[..., 2] += p[..., 0] * tilt[0] + p[..., 1] * tilt[1]
        return p
    t = np.linspace(0, 1, n)[:, None]
    outer = surf(t, a, tri)
    nr = P.unit(np.cross(np.gradient(outer, axis=0), np.gradient(outer, axis=1)))
    inner = outer - nr * .075
    edge = (outer[-1:] + inner[-1:]) / 2 + np.array([0, 0, -.012])
    loop = np.concatenate([outer, edge, inner[::-1]])
    me.add(loop.reshape(-1, 3), P.grid_faces(len(loop), turns, close_m=True), P.felt2(FELT, FELT, .5))
    s = .845
    line = surf(np.array([[s]]), a, 0 * tri)[0]
    k = int(round(s * (n - 1)))
    me.add(*P.stitches(np.concatenate([line, line[:1]]), np.concatenate([nr[k], nr[k][:1]]), .15, .10, .026, rng), P.yarn(THREAD, THREAD))
    return felt_fuzz(outer, nr, int(3600 * r0), rng, .032)


def tree_b():
    rng = np.random.default_rng(8)
    me = P.Mesh()
    lawn(me, .74)
    stick(me, curve([(0, 0, .05), (.02, 0, .6), (.0, 0, 1.5)]), .17, .15)
    tiers = 5
    fuzz = []
    for k in range(tiers):
        f = k / (tiers - 1)
        fuzz.append(skirt(me, 1.58 - 1.05 * f ** .92, .05, .92 + .84 * k, .92 + .84 * k + 1.50 - .34 * f, int(17 - 2. * k), rng, rng.normal(0, .045, 2)))
    me.add(*P.ball((0, 0, 5.50), .15, 32, 20), P.yarn(THREAD, THREAD))  # a round bead instead of a star
    put("tree_b", me.build("b"))
    put("tree_b", P.wool_data("b_fuzz", np.concatenate([f[0] for f in fuzz]), np.concatenate([f[1] for f in fuzz]), .0022, MATS["fleece"], tip=.5), FELT)


def tree_c():
    rng = np.random.default_rng(21)
    me = P.Mesh()
    lawn(me, .80)
    stick(me, curve([(0, 0, .05), (-.06, 0, .9), (.02, 0, 2.4)]), .20, .15)
    stick(me, curve([(-.03, 0, .95), (-.36, .05, 1.6), (-.80, .05, 2.6)]), .12, .08)
    stick(me, curve([(-.02, 0, 1.25), (.40, -.02, 1.8), (.80, -.02, 2.7)]), .11, .08)
    for k, (x, y, z, r, tone) in enumerate([(.10, .35, 4.30, 1.14, .3), (-.88, .0, 3.24, .88, -.5), (.94, -.05, 3.36, .82, .35), (.06, -.62, 2.96, .72, -.15), (-.46, .25, 4.10, .74, .6)]):
        ball("tree_c", f"c_ball{k}", (x, y, z), r, rng, 30 + k, tone=tone, me=me)
    put("tree_c", me.build("c_rest"))


def cottage():
    k = 2.2
    for data in P.cottage("cottage", seed=3, fine=9., look=NEUTRAL, smoke=3):
        put("cottage", data, "#fffaf2", scale=k, rot=(0, 0, math.radians(-18)), loc=(.04, 0, .22))


def hedge():
    """Seven bushes that have grown into one another. Nobody has been awake to clip them."""
    rng = np.random.default_rng(9)
    ground, yarn = -.03, .050
    at = np.array([-3.02, -2.18, -1.22, -.16, .92, 1.94, 2.86])
    big = np.array([.56, .74, .64, .86, .68, .80, .62])
    shade = np.array([-.35, .3, -.15, .25, -.4, .35, -.1])
    long = 3.45

    def radius(x):
        each = np.sqrt(np.clip(big[:, None] ** 2 - (np.ravel(x) - at[:, None]) ** 2, 0, None))
        return np.maximum(.06 * np.log(np.exp(each / .06).sum(0)) - .06 * np.log(len(at)), .02)

    def middle(x):
        """Every bush sits on the ground, the small ones too."""
        return ground + .80 * radius(x)
    x = rng.uniform(-long, long, 40000)
    x = x[rng.uniform(0, 1, len(x)) < radius(x) / big.max()]
    x = x[: int(2 * long * TAU * .64 / (yarn * 1.62) ** 2)]
    n = len(x)
    phi = rng.uniform(0, TAU, n)
    r = radius(x)
    slope = (radius(x + .01) - radius(x - .01)) / .02
    u = np.stack([0 * x, np.cos(phi), np.sin(phi)], 1)
    out = P.unit(u - np.stack([np.clip(slope, -3, 3), 0 * x, 0 * x], 1) + rng.normal(0, .08, (n, 3)))
    tip = np.stack([x, 0 * x, middle(x)], 1) + u * (r * (1 + rng.normal(0, .02, n)))[:, None]
    deep = np.full(n, .26)
    p, t = ends(tip - out * deep[:, None], out, deep, rng, yarn)
    t = t + np.repeat(shade[np.abs(x[:, None] - at).argmin(1)], len(t) // n)
    p[..., 2] = np.where(p[..., 2] < ground, ground - (ground - p[..., 2]) * .12, p[..., 2])
    put("hedge", P.wool_data("hedge", p, t, .0050, MATS["fleece"], tip=.8))
    me = P.Mesh()
    q = np.linspace(-long + .12, long - .12, 160)
    core = np.maximum(radius(q) - .17, .02)
    co, fa = P.tube(np.stack([q, 0 * q, middle(q)], 1), core, 24)
    me.add(co, fa, P.felt2("#efe7da", "#efe7da", .5))
    # knots of cream thread: something is in flower, even now
    for x in np.linspace(-long + .5, long - .5, 17) + rng.uniform(-.2, .2, 17):
        f = math.radians(rng.uniform(100, 190))  # front side, from low to the crest
        d = np.array([0, math.cos(f), math.sin(f)])
        c = np.array([x, 0, middle(x)[0]]) + d * (radius(x)[0] + .012)
        for _ in range(3):
            me.add(*P.ball(c + P.unit(rng.normal(0, 1, 3)) * .046, .046, 14, 9), P.yarn(THREAD, THREAD))
    put("hedge", me.build("hedge_rest"))


pitch = 8.
up = np.array([0, math.sin(math.radians(pitch)), math.cos(math.radians(pitch))])
fwd = np.array([0, math.cos(math.radians(pitch)), -math.sin(math.radians(pitch))])
for name in a.only.split(","):
    w, h = SIZE[name]
    S = bl.start(int(w * a.scale), int(h * a.scale), a.samples)
    S.cycles.max_bounces, S.cycles.diffuse_bounces, S.cycles.transmission_bounces = 16, 14, 14  # pale wool is bright because light gets lost in it
    P._mats.clear()
    P._hooks.clear()
    MATS["fleece"] = fleece()
    bl.ortho(S, up * (h / 256 - .18) - fwd * 30, pitch, w / 128)
    for sn in STUDIO["suns"]:
        bl.sun(S, *sn[:3], lin(sn[3]), sn[4])
    bl.sky(S, STUDIO["sky"], STUDIO["glow"], STUDIO["sky_strength"])
    globals()[name]()
    P.use_state("numb")
    bl.render_exr(S, os.path.join(bl.CACHE, name + ".exr"))
