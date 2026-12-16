"""Things made of wool, felt and matches. Every builder returns Blender data that can be placed many times.

Colours: a part takes the colour of its object (object.color), so one tree can stand around in many colours and change them
between the two lighting states. `tint(ob, numb=, awake=)` stores both, `use_state(state)` switches the whole scene."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import bl
from bl import lin

TAU = 2 * np.pi
_mats, _hooks = {}, []


def tint(ob, numb, awake):
    ob["numb"], ob["awake"] = list(lin(numb)), list(lin(awake))
    return ob


def use_state(state):
    for ob in bpy.data.objects:
        if state in ob.keys():
            ob.color = (*ob[state], 1)
    for h in _hooks:
        h(state)


def cached(fn):
    def get(*args):
        key = (fn.__name__,) + args
        if key not in _mats:
            _mats[key] = fn(*args)
        return _mats[key]
    return get


# ---------------------------------------------------------------- materials

@cached
def wool(shine=.35):
    """Fibres: dark at the root, light at the tip, sun shines through them."""
    m, n, out = bl.material("wool")
    ob = n.add("ShaderNodeObjectInfo").outputs["Color"]
    hair = n.add("ShaderNodeHairInfo")
    t = n.math("POWER", hair.outputs["Intercept"], 1.2)
    f = n.math("MULTIPLY_ADD", t, .62, .55)
    v = n.math("MULTIPLY_ADD", n.attr("tint"), .22, 1.)
    f = n.math("MULTIPLY", f, v)
    c = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=ob)
    n.set(c.inputs["Scale"], f)
    dif = n.add("ShaderNodeBsdfDiffuse", Color=c.outputs[0])
    tr = n.add("ShaderNodeBsdfTranslucent", Color=c.outputs[0])
    mix = n.add("ShaderNodeMixShader", _0=shine, _1=dif.outputs[0], _2=tr.outputs[0])
    n.set(out.inputs[0], mix.outputs[0])
    return m


def _felt_nodes(n, col, scale, rough=1., sheen=.5, bump=.35):
    tc = n.add("ShaderNodeTexCoord").outputs["Object"]
    fine = n.add("ShaderNodeTexNoise", Vector=tc, Scale=70. * scale, Detail=4., Roughness=.7)
    big = n.add("ShaderNodeTexNoise", Vector=tc, Scale=9. * scale, Detail=3., Roughness=.6)
    h = n.math("ADD", n.math("MULTIPLY", big.outputs[0], .6), n.math("MULTIPLY", fine.outputs[0], .5))
    b = n.add("ShaderNodeBump", Strength=bump, Distance=.03 / scale, Height=h)
    v = n.math("MULTIPLY_ADD", fine.outputs[0], .5, .75)
    c = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=col)
    n.set(c.inputs["Scale"], v)
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=c.outputs[0], Roughness=rough, Normal=b.outputs[0])
    p.inputs["Specular IOR Level"].default_value = .1
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Sheen Roughness"].default_value = .5
    return p


@cached
def felt(scale=1.):
    """Felt in the colour of its object."""
    m, n, out = bl.material("felt")
    p = _felt_nodes(n, n.add("ShaderNodeObjectInfo").outputs["Color"], scale)
    n.set(out.inputs[0], p.outputs[0])
    return m


def _two(n, numb, awake):
    """A colour that follows the lighting state."""
    c = n.add("ShaderNodeRGB").outputs[0]
    v = dict(numb=(*lin(numb), 1), awake=(*lin(awake), 1))
    c.default_value = v["numb"]
    _hooks.append(lambda st: setattr(c, "default_value", v[st]))
    return c


@cached
def felt2(numb, awake, scale=1.):
    m, n, out = bl.material("felt2")
    n.set(out.inputs[0], _felt_nodes(n, _two(n, numb, awake), scale).outputs[0])
    return m


@cached
def wood(numb="#8f88a0", awake="#e9c190", scale=1.):
    m, n, out = bl.material("wood")
    tc = n.add("ShaderNodeTexCoord").outputs["Object"]
    mp = n.add("ShaderNodeMapping", Vector=tc)
    mp.inputs["Scale"].default_value = (30 * scale, 30 * scale, 3 * scale)
    g = n.add("ShaderNodeTexNoise", Vector=mp.outputs[0], Scale=1.5, Detail=4.)
    v = n.math("MULTIPLY_ADD", g.outputs[0], .7, .62)
    c = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=_two(n, numb, awake))
    n.set(c.inputs["Scale"], v)
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=c.outputs[0], Roughness=.65)
    n.set(out.inputs[0], p.outputs[0])
    return m


@cached
def yarn(numb, awake, glow_numb=0., glow_awake=0.):
    """Thread and cord, optionally glowing."""
    m, n, out = bl.material("yarn")
    col = _two(n, numb, awake)
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=.8, Emission_Color=col)
    p.inputs["Sheen Weight"].default_value = .4
    e = p.inputs["Emission Strength"]
    _hooks.append(lambda st: setattr(e, "default_value", glow_numb if st == "numb" else glow_awake))
    n.set(out.inputs[0], p.outputs[0])
    return m


@cached
def lamp(numb, awake, s_numb, s_awake):
    m, n, out = bl.material("lamp")
    e = n.add("ShaderNodeEmission", Color=_two(n, numb, awake))
    _hooks.append(lambda st: setattr(e.inputs[1], "default_value", s_numb if st == "numb" else s_awake))
    n.set(out.inputs[0], e.outputs[0])
    return m


# ---------------------------------------------------------------- geometry helpers

def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def sphere_points(n, rng, jitter=.5):
    k = np.arange(n) + .5
    z = 1 - 2 * k / n
    a = k * 2.399963 + rng.normal(0, jitter * .1, n)
    r = np.sqrt(1 - z * z)
    return unit(np.stack([r * np.cos(a), r * np.sin(a), z], 1) + rng.normal(0, jitter / math.sqrt(n), (n, 3)))


def lumps(d, seed, k=3.):
    """Smooth random function of a direction, about -1..1."""
    rng = np.random.default_rng(seed)
    f = rng.normal(0, k, (7, 3))
    p = rng.uniform(0, TAU, 7)
    return np.sin(d @ f.T + p).mean(-1) * 1.6


class Mesh:
    """Collects pieces and turns them into one Blender mesh with a material per piece."""

    def __init__(self):
        self.co, self.fa, self.ma, self.mats, self.n = [], [], [], [], 0

    def add(self, co, faces, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        faces = np.asarray(faces, np.int32)
        if faces.shape[1] == 3:
            faces = np.concatenate([faces, faces[:, 2:]], 1)
        self.co.append(np.asarray(co, np.float32))
        self.fa.append(faces + self.n)
        self.ma.append(np.full(len(faces), self.mats.index(mat), np.int32))
        self.n += len(co)
        return self

    def build(self, name, smooth=True):
        co, fa, ma = np.concatenate(self.co), np.concatenate(self.fa), np.concatenate(self.ma)
        tri = fa[:, 2] == fa[:, 3]
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(co))
        me.vertices.foreach_set("co", co.ravel())
        q, t = fa[~tri], fa[tri][:, :3]
        me.loops.add(q.size + t.size)
        me.loops.foreach_set("vertex_index", np.concatenate([q.ravel(), t.ravel()]))
        me.polygons.add(len(fa))
        me.polygons.foreach_set("loop_start", np.concatenate([np.arange(len(q)) * 4, q.size + np.arange(len(t)) * 3]).astype(np.int32))
        me.polygons.foreach_set("material_index", np.concatenate([ma[~tri], ma[tri]]))
        me.polygons.foreach_set("use_smooth", np.full(len(fa), smooth))
        for m in self.mats:
            me.materials.append(m)
        me.update(calc_edges=True)
        return me


def grid_faces(n, m, close_n=False, close_m=False):
    i, j = np.meshgrid(np.arange(n if close_n else n - 1), np.arange(m if close_m else m - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    a = lambda i, j: (i % n) * m + j % m
    return np.stack([a(i, j), a(i + 1, j), a(i + 1, j + 1), a(i, j + 1)], 1)


def tube(path, radius, sides=10, caps=True):
    """Tube along a path (n, 3); radius per point."""
    path = np.asarray(path, float)
    n = len(path)
    r = np.broadcast_to(np.asarray(radius, float), (n,))
    t = unit(np.gradient(path, axis=0))
    ref = np.array([0, 1, 0.]) if abs(t[0, 1]) < .9 else np.array([1., 0, 0])
    s = np.zeros((n, 3))
    s[0] = unit(np.cross(t[0], ref))
    for i in range(1, n):  # carry the frame along without twisting
        v = s[i - 1] - t[i] * (s[i - 1] @ t[i])
        s[i] = unit(v)
    b = np.cross(t, s)
    a = np.arange(sides) / sides * TAU
    co = path[:, None] + (s[:, None] * np.cos(a)[None, :, None] + b[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]
    co = co.reshape(-1, 3)
    fa = grid_faces(n, sides, close_m=True)[:, ::-1]
    if caps:
        co = np.concatenate([co, path[:1], path[-1:]])
        k = np.arange(sides)
        c0, c1 = n * sides, n * sides + 1
        e0 = np.stack([k, (k + 1) % sides, np.full(sides, c0), np.full(sides, c0)], 1)
        e1 = np.stack([(n - 1) * sides + (k + 1) % sides, (n - 1) * sides + k, np.full(sides, c1), np.full(sides, c1)], 1)
        fa = np.concatenate([fa, e0, e1])
    return co, fa


def ball(center, r, nu=24, nv=14):
    """Ellipsoid; r is a number or (rx, ry, rz)."""
    r = np.broadcast_to(np.asarray(r, float), (3,))
    u = np.arange(nu) / nu * TAU
    v = np.linspace(0, np.pi, nv)
    co = np.stack([np.sin(v)[:, None] * np.cos(u), np.sin(v)[:, None] * np.sin(u), np.cos(v)[:, None] * np.ones(nu)], -1).reshape(-1, 3)
    return co * r + np.asarray(center, float), grid_faces(nv, nu, close_m=True)


def stitches(line, normal, length, gap, radius, rng, sides=6, proud=.7):
    """Running stitch along a 3d line (n, 3); normal (n, 3) or one vector."""
    line = np.asarray(line, float)
    normal = np.broadcast_to(np.asarray(normal, float), line.shape)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    n = max(1, round(s[-1] / (length + gap)))
    pitch = s[-1] / n
    e = np.linspace(-1, 1, 7)
    at = (np.arange(n) + .5) * pitch + rng.normal(0, .05 * length, n)
    half = .5 * length * rng.uniform(.88, 1.08, n)
    q = np.clip(at[:, None] + half[:, None] * e, 0, s[-1])
    p = np.stack([np.interp(q, s, line[:, i]) for i in range(3)], -1)
    nn = unit(np.stack([np.interp(q, s, normal[:, i]) for i in range(3)], -1))
    return sausages(p, nn, radius, sides, proud)


def sausages(p, nn, radius, sides=6, proud=.7):
    """p, nn: (number, points, 3)."""
    n, m, _ = p.shape
    e = np.linspace(-1, 1, m)
    t = unit(np.gradient(p, axis=1))
    side = unit(np.cross(t, nn))
    rad = radius * np.sqrt(np.clip(1 - (np.abs(e) * .97) ** 6, 0, 1))
    c = p + nn * (radius * (proud - 1.5 * np.abs(e) ** 5))[None, :, None]
    a = np.arange(sides) / sides * TAU
    ring = c[:, :, None] + (side[:, :, None] * np.cos(a)[:, None] + nn[:, :, None] * np.sin(a)[:, None]) * rad[None, :, None, None]
    i, j, k = np.meshgrid(np.arange(n), np.arange(m - 1), np.arange(sides), indexing="ij")
    v = lambda j, k: (i * m + j) * sides + k % sides
    return ring.reshape(-1, 3), np.stack([v(j, k), v(j, k + 1), v(j + 1, k + 1), v(j + 1, k)], -1).reshape(-1, 4)


# ---------------------------------------------------------------- wool

def pompom_fibres(R, strands, per, rng, seed, squash=(1, 1, 1), centre=(0, 0, 0), trim=.05, spread=.16, shaggy=.03):
    """A pom-pom: pieces of yarn that fan out at their cut ends."""
    u = sphere_points(strands, rng)
    L = R * (1 + trim * lumps(u, seed) + rng.normal(0, shaggy, strands))
    u = np.repeat(u, per, 0)
    L = np.repeat(L, per) * (1 + rng.normal(0, .025, len(u)))
    d = unit(u + rng.normal(0, spread, u.shape))
    curl = unit(np.cross(u, rng.normal(0, 1, u.shape))) * rng.normal(0, .07, (len(u), 1)) * R
    hook = unit(rng.normal(0, 1, u.shape)) * R * .06
    t = np.linspace(0, 1, 6)[None, :, None]
    r0 = .2 * R
    p = unit(u[:, None] * (1 - t ** 1.5) + d[:, None] * t ** 1.5) * (r0 + (L[:, None, None] - r0) * t) + curl[:, None] * np.sin(t * np.pi) + hook[:, None] * t ** 5
    tone = np.repeat(rng.normal(0, .6, strands), per) + rng.normal(0, .3, len(u))
    return p * np.asarray(squash) + np.asarray(centre), tone


def wool_data(name, p, tone, radius, mat=None, tip=.45):
    n, m, _ = p.shape
    r = np.tile(radius * np.linspace(1, tip, m), n)
    return bl.fibres(name, p.reshape(-1, 3), np.full(n, m), r, mat or wool(), tint=np.clip(tone, -1.5, 1.5))


def chenille(path, r, density, rng, seed, up=(0, 0, 1), bumpy=.25):
    """Pipe cleaner along a path (n, 3): fibres stick out at right angles. Bumpy makes it a hedge."""
    path = np.asarray(path, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    n = int(s[-1] * density)
    at = rng.uniform(0, s[-1], n)
    c = np.stack([np.interp(at, s, path[:, i]) for i in range(3)], 1)
    tg = unit(np.gradient(path, axis=0))
    tg = unit(np.stack([np.interp(at, s, tg[:, i]) for i in range(3)], 1))
    a = unit(np.cross(tg, np.asarray(up, float)))
    b = np.cross(a, tg)
    phi = rng.uniform(0, TAU, n)
    d = a * np.cos(phi)[:, None] + b * np.sin(phi)[:, None]
    nr = np.random.default_rng(seed)
    ph = nr.uniform(0, TAU, 8)
    fr = nr.uniform(.6, 2.4, 8) / r * .9
    wob = np.sin(at[:, None] * fr + ph + d @ nr.normal(0, 1.5, (3, 8))).mean(1) * 1.6
    ends = np.clip(np.minimum(at, s[-1] - at) / (r * 1.1), 0, 1) ** .5
    L = r * (1 + bumpy * wob + rng.normal(0, .07, n)) * (.35 + .65 * ends)
    lean = tg * rng.normal(0, .28, (n, 1)) + np.cross(tg, d) * rng.normal(0, .2, (n, 1))
    t = np.linspace(0, 1, 4)[None, :, None]
    p = c[:, None] + (d[:, None] * t + lean[:, None] * t ** 2) * L[:, None, None]
    tone = rng.normal(0, .45, n) + wob * .5
    return p, tone


# ---------------------------------------------------------------- trees

def trunk(me, h, r, rng, mat, lean=.04, z0=-.12):
    t = np.linspace(0, 1, 7)
    bend = rng.normal(0, lean, 2)
    path = np.stack([bend[0] * np.sin(t * 2.2), bend[1] * np.sin(t * 2.2), z0 + (h - z0) * t], 1)
    me.add(*tube(path, r * (1.15 - .3 * t), 10), mat)
    return path[-1]


def tree_round(name, R=.46, h=.5, seed=1, strands=700, per=8, radius=.0065, squash=(1, 1, .96)):
    """Pom-pom on a matchstick. Returns (trunk mesh, crown fibres); the foot is the origin."""
    rng = np.random.default_rng(seed)
    me = Mesh()
    top = trunk(me, h, .042, rng, wood())
    p, tone = pompom_fibres(R, strands, per, rng, seed, squash, (top[0], top[1], h + R * .78))
    me.add(*ball((top[0], top[1], h + R * .78), np.array(squash) * R * .55, 16, 10), felt())
    return me.build(name + "_wood"), wool_data(name, p, tone, radius)


def tree_cluster(name, seed=1, strands=420, per=8, radius=.0065, scale=1.):
    """Three or four pom-poms grown together, like an oak."""
    rng = np.random.default_rng(seed)
    me = Mesh()
    h = .42 * scale
    top = trunk(me, h, .05 * scale, rng, wood())
    parts = [(0, 0, .62, .36), (-.33, .02, .40, .30), (.32, -.04, .44, .31), (.06, -.2, .34, .27)]
    ps, ts = [], []
    for k, (x, y, z, r) in enumerate(parts):
        c = np.array([x, y, z]) * scale * rng.uniform(.92, 1.08, 3) + [top[0], top[1], h * .75]
        r = r * scale * rng.uniform(.92, 1.08)
        p, t = pompom_fibres(r, strands, per, rng, seed + k, (1, 1, .95), c)
        ps.append(p); ts.append(t + rng.normal(0, .25))
        me.add(*ball(c, r * .55, 16, 10), felt())
    return me.build(name + "_wood"), wool_data(name, np.concatenate(ps), np.concatenate(ts), radius)


def tree_poplar(name, seed=1, strands=700, per=8, radius=.006):
    """A tall one: pom-pom combed upwards."""
    rng = np.random.default_rng(seed)
    me = Mesh()
    top = trunk(me, .3, .036, rng, wood(), .02)
    p, tone = pompom_fibres(.30, strands, per, rng, seed, (1, 1, 2.35), (top[0], top[1], .3 + .62), trim=.04, spread=.12)
    me.add(*ball((top[0], top[1], .92), (.16, .16, .4), 16, 10), felt())
    return me.build(name + "_wood"), wool_data(name, p, tone, radius)


def felt_cone(r0, r1, z0, z1, teeth, rng, thick=.022, turns=96, deep=.06, wave=.02):
    """A skirt of felt with pinked lower edge; both sides and the rim."""
    a = np.arange(turns) / turns * TAU
    ph = rng.uniform(0, TAU, 3)
    tri = np.abs(((a * teeth / TAU) % 1) * 2 - 1)
    t = np.linspace(0, 1, 9)[:, None]
    ripple = wave * (np.sin(3 * a + ph[0]) + .7 * np.sin(5 * a + ph[1]) + .5 * np.sin(7 * a + ph[2]))
    r = r1 + (r0 - r1) * t ** .85 + ripple * t ** 2
    z = z1 + (z0 - z1) * t - deep * tri * t ** 6 + .4 * ripple * t ** 2
    outer = np.stack([r * np.cos(a), r * np.sin(a), z * np.ones_like(a)], -1)
    ri = np.maximum(r - thick * .7, .001)
    inner = np.stack([ri * np.cos(a), ri * np.sin(a), z * np.ones_like(a) - thick], -1)
    co = np.concatenate([outer, inner[::-1]]).reshape(-1, 3)
    return co, grid_faces(18, turns, close_m=True)


def tree_fir(name, seed=1, layers=4, scale=1.):
    """Felt fir: skirts of felt with pinked edges, a bead on top."""
    rng = np.random.default_rng(seed)
    me = Mesh()
    trunk(me, .4 * scale, .045 * scale, rng, wood(), .01)
    for k in range(layers):
        f = k / (layers - 1)
        r0 = (.46 - .27 * f) * scale
        z0 = (.22 + .30 * k) * scale
        co, fa = felt_cone(r0, .03 * scale, z0, z0 + (.50 - .06 * f) * scale, int(15 - 6 * f), rng, .024 * scale, deep=.06 * scale, wave=.018 * scale)
        tilt = rng.normal(0, .05, 2)
        co = co + np.stack([0 * co[:, 0], 0 * co[:, 0], co[:, 0] * tilt[0] + co[:, 1] * tilt[1]], 1)
        me.add(co, fa, felt())
    return me.build(name)


# ---------------------------------------------------------------- matches, fences

def match(p0, p1, r=.02):
    """Square little stick from p0 to p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    path = p0 + (p1 - p0) * np.linspace(0, 1, 3)[:, None]
    return tube(path, r, 4)


def fence(name, pts, rng, high=.3, gap=.34, r=.017):
    """Matchstick fence on a line of ground points (n, 3), evenly spaced."""
    me = Mesh()
    pts = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    n = max(2, int(s[-1] / gap) + 1)
    at = np.linspace(0, s[-1], n)
    foot = np.stack([np.interp(at, s, pts[:, i]) for i in range(3)], 1)
    tops = foot + np.stack([rng.normal(0, .025, n), rng.normal(0, .02, n), high * rng.uniform(.9, 1.12, n)], 1)
    for a, b in zip(foot, tops):
        me.add(*match(a - [0, 0, .08], b, r * 1.15), wood())
        me.add(*ball(b, (r * 1.7, r * 1.7, r * 2.3), 8, 6), felt2("#4a3350", "#b5623f"))
    for k in range(n - 1):
        for f in (.42, .78):
            a = foot[k] + (tops[k] - foot[k]) * (f + rng.normal(0, .05))
            b = foot[k + 1] + (tops[k + 1] - foot[k + 1]) * (f + rng.normal(0, .05))
            e = unit(b - a) * .05
            me.add(*match(a - e - [0, r * 1.6, 0], b + e - [0, r * 1.6, 0], r * .85), wood())
    return me.build(name, smooth=False)


def garment(kind):
    """Outline (x, z) and middle of something that hangs from a line at z = 0, going round clockwise."""
    middle = None
    if kind == "sock":
        o = [(-.055, 0), (0, 0), (.055, 0), (.055, -.13), (.072, -.17), (.14, -.185), (.16, -.215), (.13, -.25), (.03, -.25), (-.035, -.22), (-.055, -.17), (-.055, -.08)]
        middle = (.005, -.175)
    elif kind == "shirt":
        o = [(-.10, 0), (-.04, -.02), (.04, -.02), (.10, 0), (.185, -.07), (.15, -.125), (.10, -.105), (.105, -.25), (0, -.255), (-.105, -.25), (-.10, -.105), (-.15, -.125), (-.185, -.07)]
        middle = (0, -.035)
    else:
        w, h = dict(towel=(.10, .24), square=(.11, .13), sheet=(.19, .20))[kind]
        o = [(-w, 0), (0, -.004), (w, 0), (w * 1.02, -h * .5), (w * .98, -h), (0, -h * 1.02), (-w * .98, -h), (-w * 1.02, -h * .5)]
    o = np.array(o, float)
    for _ in range(3):  # cut the corners
        nxt = np.roll(o, -1, 0)
        o = np.stack([o * .85 + nxt * .15, o * .15 + nxt * .85], 1).reshape(-1, 2)
    return o, middle


def washing_line(name, p0, p1, rng, high=.70):
    """Two matches, a thread and the laundry of somebody who has gone to sleep."""
    me = Mesh()
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t0, t1 = p0 + [-.04, 0, high], p1 + [.04, 0, high * 1.04]
    for a, b in ((p0, t0), (p1, t1)):
        me.add(*match(a - [0, 0, .1], b, .022), wood())
        me.add(*ball(b, (.032, .032, .042), 10, 8), felt2("#4a3350", "#b5623f"))
    q = np.linspace(0, 1, 60)[:, None]
    line = t0 * (1 - q) + t1 * q - np.array([0, 0, 1]) * (.16 * 4 * q * (1 - q)) - [0, 0, .05]
    me.add(*tube(line, .0075, 6), yarn("#b9c2e2", "#fff1d2"))
    cloths = [("#d3d9f2", "#fff3dc"), ("#b08cc4", "#f09a90"), ("#93c4ca", "#fff0d0"), ("#dde1f6", "#fffaf0"), ("#c9d2f2", "#fff4e4"), ("#b79cc8", "#f6b8ac")]
    things = ["sock", "sock", "shirt", "towel", "sheet", "square"]
    at = np.linspace(.13, .88, len(things))
    for k, (kind, f) in enumerate(zip(things, at)):
        o, middle = garment(kind)
        co, fa = plate(o[::-1], .016, middle)
        sway = rng.uniform(.05, .16)
        co[:, 1] += .030 * np.sin(co[:, 0] * 22 + k) * np.clip(-co[:, 2] / .2, 0, 1) - sway * co[:, 2] * .4
        co[:, 0] -= sway * co[:, 2] * .9
        i = f * (len(line) - 1)
        c = line[int(i)]
        slope = math.atan2(line[int(i) + 1][2] - line[int(i) - 1][2], line[int(i) + 1][0] - line[int(i) - 1][0])
        turn = np.array([[math.cos(slope), 0, -math.sin(slope)], [0, 1, 0], [math.sin(slope), 0, math.cos(slope)]])
        me.add(co @ turn.T + c + [0, 0, .006], fa, felt2(*cloths[k]))
        w = np.abs(o[o[:, 1] > -.015][:, 0]).max() * .8
        for x in (-w, w):
            me.add(*match(c + turn @ np.array([x, -.018, -.028]), c + turn @ np.array([x, -.018, .03]), .0085), wood("#a59db4", "#f3d3a0"))
    return me.build(name)


# ---------------------------------------------------------------- sheep

def curls(center, r, n, size, rng):
    """Boucle: small loops of yarn all over an ellipsoid. Returns (loops, points, 3) and normals."""
    r = np.asarray(r, float)
    u = sphere_points(n, rng, .8)
    c = u * r
    nn = unit(u / r)
    a = unit(np.cross(nn, rng.normal(0, 1, nn.shape)))
    b = np.cross(nn, a)
    t = np.linspace(0, TAU * 1.15, 12)
    s = size * rng.uniform(.8, 1.25, n)[:, None, None]
    p = c[:, None] + (a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None]) * s
    p = p + nn[:, None] * (size * .55 + size * .45 * np.sin(t * .5)[None, :, None])
    return p + np.asarray(center, float), nn


def sheep_small(name, seed=1, asleep=True):
    """Sheep for the hills: about .85 long, facing +x, feet at the origin. Simple and clear: wool, dark face, ears, four legs."""
    rng = np.random.default_rng(seed)
    me = Mesh()
    z = .37
    body = (.31, .235, .235)
    me.add(*ball((0, 0, z), np.array(body) * 1.1, 24, 16), yarn_wool())
    p, _ = curls((0, 0, z), np.array(body), 250, .047, rng)
    for q in p:
        me.add(*tube(q, .026, 5, False), yarn_wool())
    dark = felt2("#4a4a70", "#9a5f48")
    for x, y in ((-.17, -.1), (-.07, .1), (.1, -.1), (.2, .1)):
        me.add(*tube([(x, y, z - .12), (x + rng.normal(0, .01), y, -.04)], .036, 8), dark)
    # the head hangs a little, ears out
    hx, hz = .40, z + (.02 if asleep else .14)
    co, fa = ball((0, 0, 0), (.155, .105, .112), 18, 12)
    an = -.6 if asleep else -.15
    rot = np.array([[math.cos(an), 0, -math.sin(an)], [0, 1, 0], [math.sin(an), 0, math.cos(an)]])
    me.add(co @ rot.T + [hx + .03, 0, hz], fa, dark)
    for s in (-1, 1):
        co, fa = ball((0, 0, 0), (.034, .085, .045), 10, 8)
        c, d = math.cos(.35 * s), math.sin(.35 * s)
        co = co @ np.array([[1, 0, 0], [0, c, -d], [0, d, c]]).T
        me.add(co + [hx - .03, s * .135, hz + .045], fa, dark)
    p, _ = curls((hx - .05, 0, hz + .1), (.085, .085, .055), 24, .042, rng)
    for q in p:
        me.add(*tube(q, .022, 5, False), yarn_wool())
    me.add(*ball((-.36, 0, z + .03), (.065, .055, .065), 10, 8), yarn_wool())
    return me.build(name)


def sheep_knit(name, seed=1):
    """The same sheep for the nearest hills, where you can see that it is knitted. Its eyes are shut."""
    import yarn as Y
    rng = np.random.default_rng(seed)
    me = Mesh()
    z = .385
    closed = lambda q: np.concatenate([q, q[:2]])
    me.add(*ball((0, 0, z), (.325, .245, .245), 32, 20), yarn_wool())
    for path, _ in Y.knit_egg(Y.egg((0, 0, z), (.345, .262, .262), 0., 2.2), .062, .046, .0158, rng):
        me.add(*tube(closed(path), .0158, 6, False), yarn_wool())
    dark, light = felt2("#4a4a70", "#9a5f48"), yarn("#b9bbd8", "#ffe9c8")
    for x, y in ((-.19, -.11), (-.08, .11), (.11, -.11), (.21, .11)):
        me.add(*tube([(x, y, z - .12), (x + rng.normal(0, .01), y, -.04)], .038, 12), dark)
    hx, hz = .43, z + .02
    an = -.6
    rot = np.array([[math.cos(an), 0, -math.sin(an)], [0, 1, 0], [math.sin(an), 0, math.cos(an)]])
    co, fa = ball((0, 0, 0), (.165, .112, .118), 30, 20)
    me.add(co @ rot.T + [hx + .03, 0, hz], fa, dark)
    for s in (-1, 1):  # ears, and one shut eye on each side
        co, fa = ball((0, 0, 0), (.034, .09, .046), 14, 10)
        c, d = math.cos(.35 * s), math.sin(.35 * s)
        co = co @ np.array([[1, 0, 0], [0, c, -d], [0, d, c]]).T
        me.add(co + [hx - .03, s * .145, hz + .05], fa, dark)
        t = np.linspace(np.pi * 1.1, np.pi * 1.9, 9)
        ex, ez = .055 + .036 * np.cos(t), .012 + .030 * np.sin(t)
        ey = s * (.112 * np.sqrt(1 - (ex / .165) ** 2 - (ez / .118) ** 2) + .003)
        me.add(*tube(np.stack([ex, ey, ez], 1) @ rot.T + [hx + .03, 0, hz], .0068, 6), light)
    for centre, r, n, size in (((hx - .05, 0, hz + .105), (.09, .09, .058), 40, .030), ((-.365, 0, z + .04), (.040, .042, .042), 20, .020)):
        me.add(*ball(centre, np.array(r) * .95, 14, 10), yarn_wool())
        for q in curls(centre, r, n, size, rng)[0]:
            me.add(*tube(q, .0135, 6, False), yarn_wool())
    return me.build(name)


@cached
def yarn_wool():
    """Cream wool in the colour of its object."""
    m, n, out = bl.material("yarn_wool")
    c = n.add("ShaderNodeObjectInfo").outputs["Color"]
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=.95)
    p.inputs["Sheen Weight"].default_value = .5
    p.inputs["Subsurface Weight"].default_value = 0
    n.set(out.inputs[0], p.outputs[0])
    return m


# ---------------------------------------------------------------- cottage

def prism(poly, x0, x1):
    """Polygon in the (y, z) plane, counter-clockwise seen from +x, stretched from x0 to x1."""
    poly = np.asarray(poly, float)
    n = len(poly)
    co = np.concatenate([np.c_[np.full(n, x0), poly], np.c_[np.full(n, x1), poly]])
    side = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    side = [s[::-1] for s in side]
    caps = []
    for i in range(1, n - 1):
        caps.append((n, n + i, n + i + 1, n + i + 1))
        caps.append((0, i + 1, i, i))
    return co, np.array(side + caps)


def baked(me, bevel=0., segments=3, subdiv=0):
    """Rounds the edges of a mesh for good."""
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    if bevel:
        m = ob.modifiers.new("b", "BEVEL")
        m.width, m.segments, m.limit_method = bevel, segments, "ANGLE"
        m.angle_limit = math.radians(30)
    if subdiv:
        m = ob.modifiers.new("s", "SUBSURF")
        m.levels = m.render_levels = subdiv
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
    bpy.data.objects.remove(ob)
    new.shade_smooth()
    return new


def plate(outline, thick, centre=None):
    """Flat piece of felt: outline (n, 2) in x, z; its back is at y = 0 and its face at y = -thick.
    The outline has to be visible as a whole from the centre."""
    o = np.asarray(outline, float)
    n = len(o)
    c = o.mean(0) if centre is None else np.asarray(centre, float)
    rings = []
    inset = thick * .45
    d = c - o
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    rings.append(np.c_[o[:, 0], np.zeros(n), o[:, 1]])
    for a in np.linspace(0, np.pi / 2, 4):
        q = o + d * inset * (1 - math.cos(a))
        rings.append(np.c_[q[:, 0], np.full(n, -thick + inset - inset * math.sin(a)), q[:, 1]])
    for f in (.66, .33):
        q = c + (o - c) * f
        rings.append(np.c_[q[:, 0], np.full(n, -thick), q[:, 1]])
    faces = grid_faces(len(rings), n, close_m=True)[:, ::-1]
    last, i = (len(rings) - 1) * n, np.arange(n)
    fan = np.stack([last + i, last + (i + 1) % n, np.full(n, last + n), np.full(n, last + n)], 1)
    return np.concatenate(rings + [[[c[0], -thick, c[1]]]]), np.concatenate([faces, fan])


def arch(x, z, w, h, n=12):
    """Outline of a door or window with a round top."""
    a = np.linspace(0, np.pi, n)
    r = w / 2
    top = np.c_[x + r * np.cos(a), z + h - r + r * np.sin(a)]
    foot = np.array([[x - r, z + (h - r) * .5], [x - r, z], [x - r * .33, z], [x + r * .33, z], [x + r, z], [x + r, z + (h - r) * .5]])
    return np.concatenate([top, foot])


# colours of the cottage, numb and awake
COTTAGE = dict(wall=("#b9b6cc", "#fbe3bd"), roof=[("#5a4a78", "#c8693f"), ("#66548a", "#d67a48"), ("#50456f", "#bf6038"), ("#5f5084", "#d07042")], door=("#3d5f74", "#a9683c"),
               frame=("#7d86ac", "#e8a866"), thread=("#c9cbe6", "#fff1d2"), knob=("#d9d4ea", "#fff0c8"), gable=("#34416b", "#e79a58"), chimney=("#8d86a6", "#dba671"), glass=("#2f3866", "#d08a58"), lamp=("#ffa640", "#ffd98a", 5., 1.5))


def cottage(name, seed=3, smoke=True, fine=1., lit=True, look=COTTAGE):
    """Felt cottage, 1.3 wide and 1.15 high without its smoke. The door looks at the viewer (-y). Returns a list of data blocks."""
    rng = np.random.default_rng(seed)
    wall, door, frame = (felt2(*look[k]) for k in ("wall", "door", "frame"))
    roofs = [felt2(*c) for c in look["roof"]]
    cream = yarn(*look["thread"])
    w, d, h, top = .5, .34, .55, .99
    parts = []
    body = Mesh()
    body.add(*prism([(-d, -.1), (d, -.1), (d, h), (0, top - .03), (-d, h)][::1], -w, w), wall)
    parts.append(baked(body.build(name + "_body", False), .028, 4))
    me = Mesh()
    # blanket stitch up the corners and round the foot
    for x in (-w, w):
        zs = np.linspace(.04, h - .03, 8)
        p = np.stack([np.stack([np.full(5, x) - np.sign(x) * np.linspace(.0, .075, 5), np.full(5, -d - .002), np.full(5, z)], 1) for z in zs])
        me.add(*sausages(p, np.broadcast_to(np.array([0, -1., 0]), p.shape), .0085), cream)
        p = np.stack([np.stack([np.full(5, x + np.sign(x) * .002), np.linspace(-d, -d + .075, 5), np.full(5, z)], 1) for z in zs])
        me.add(*sausages(p, np.broadcast_to(np.array([np.sign(x), 0., 0]), p.shape), .0085), cream)
    # door, with a step
    o = arch(-.16, -.02, .22, .38)
    co, fa = plate(arch(-.16, -.02, .27, .41), .022)
    me.add(co + [0, -d, 0], fa, frame)
    co, fa = plate(o, .022)
    me.add(co + [0, -d - .02, 0], fa, door)
    me.add(*ball((-.09, -d - .055, .15), .014, 10, 8), yarn(*look["knob"]))
    line = np.c_[o[:, 0] * .78 - .16 * .22, np.full(len(o), -d - .042), (o[:, 1] - .16) * .80 + .16]
    me.add(*stitches(np.concatenate([line, line[:1]]), (0, -1, 0), .03, .02, .0055, rng), cream)
    # the window in which somebody has left the light on
    wx, wz, ww, wh = .21, .18, .23, .2
    sq = lambda s: np.array([[wx + ww / 2 * s * a, wz + wh / 2 + wh / 2 * s * b] for a, b in ((1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1))])
    co, fa = plate(sq(1.28), .024)
    me.add(co + [0, -d, 0], fa, frame)
    co, fa = plate(sq(1.), .006)
    me.add(co + [0, -d - .022, 0], fa, lamp(*look["lamp"]) if lit else felt2(*look["glass"]))
    for p0, p1 in (((wx, wz), (wx, wz + wh)), ((wx - ww / 2, wz + wh / 2), (wx + ww / 2, wz + wh / 2))):
        path = np.linspace((p0[0], -d - .032, p0[1]), (p1[0], -d - .032, p1[1]), 5)
        me.add(*tube(path, .010, 6), frame)
    sill = np.linspace((wx - ww * .68, -d - .035, wz - .032), (wx + ww * .68, -d - .035, wz - .032), 7)
    me.add(*tube(sill, .017, 8), cream)
    # a small round one in the gable
    for x in (w,):
        a = np.linspace(0, TAU, 25)
        path = np.c_[np.full(25, x + .008), .075 * np.cos(a), h + .12 + .075 * np.sin(a)]
        me.add(*tube(path, .014, 8), frame)
        me.add(*ball((x - .004, 0, h + .12), (.012, .07, .07), 16, 8), felt2(*look["gable"]))
    # roof: rows of scalloped felt, the lowest first
    over = .13
    run = np.array([d + .10, top - h + .14])  # from the ridge down to the eaves, as y and z
    length = np.linalg.norm(run)
    dn = run / length
    rows = 4
    nx = 97
    for side in (-1, 1):
        nrm = np.array([side * dn[1], dn[0]])
        for k in range(rows):
            t0, t1 = k / rows - .10, (k + 1) / rows
            teeth = 9
            xs = np.linspace(-w - over, w + over, nx)
            ph = (xs + w + over) / (2 * (w + over)) * teeth + (.5 if k % 2 else 0)
            scallop = np.sqrt(np.clip(1 - ((ph % 1) * 2 - 1) ** 2, 0, 1))
            tt = np.linspace(0, 1, 7)[:, None]
            s = (t0 + (t1 - t0 - .075 * (1 - scallop)) * tt) * length
            s = np.maximum(s, 0)
            lift = .018 + .026 * tt + .006 * np.sin(xs * 9 + k * 2) * tt + (rows - k) * .002
            sag = -.018 * np.cos(xs / (w + over) * np.pi / 2) ** 2
            th = .02
            face = np.stack([np.broadcast_to(xs, s.shape), side * (s * dn[0]) + nrm[0] * lift, top - s * dn[1] + nrm[1] * lift + sag], -1)
            back = face - np.array([0, nrm[0], nrm[1]]) * th
            edge = (face + back) / 2 + np.array([0, side * dn[0], -dn[1]]) * th * .4
            loop = np.concatenate([back[:1], face, edge[-1:], back[::-1]], 0)
            fa = grid_faces(len(loop), nx)
            me.add(loop.reshape(-1, 3), fa if side > 0 else fa[:, ::-1], roofs[(k + (side > 0)) % 4])
    ridge = np.stack([np.linspace(-w - over - .02, w + over + .02, 15), np.zeros(15), top + .035 - .018 * np.cos(np.linspace(-1, 1, 15) * np.pi / 2) ** 2], 1)
    me.add(*tube(ridge, .027, 10), cream)
    # chimney: a spool that has lost its thread
    cx, cy = .27, .06
    for z0, z1, r in ((top - .16, top + .20, .058), (top + .19, top + .235, .085)):
        zz = np.linspace(z0, z1, 4)
        me.add(*tube(np.c_[np.full(4, cx), np.full(4, cy), zz], r, 20), wood(*look["chimney"]))
    parts.append(me.build(name + "_parts"))
    if smoke:  # cotton wool
        ps, ts = [], []
        c = np.array([cx, cy, top + .27])
        for k in range(5 if smoke is True else smoke):
            r = .05 + .024 * k
            p, t = pompom_fibres(r, int(150 * fine), 6, rng, seed + k, (1, 1, .9), c, trim=.18, spread=.5, shaggy=.12)
            ps.append(p); ts.append(t * .3 + .4)
            c = c + [-.055 - .02 * k, 0, .085 + .012 * k]
        parts.append(wool_data(name + "_smoke", np.concatenate(ps), np.concatenate(ts), .0026, wool(.5), tip=.6))
    return parts
