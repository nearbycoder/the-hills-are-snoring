"""The thing in the sky that everybody takes for the moon.

    blender -b --factory-startup -P clock.py -- [--scale 1] [--samples 128] [--only moon,bells,hour,minute]

Four pictures from one camera, 1024 x 1024, 100 pixels per unit, dial centre = picture centre. Writes cache/clock_*.exr; sprites.py finishes them."""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bl
import props as P
from bl import lin

ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=1.)
ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--only", default="moon,bells,hour,minute")
a = ap.parse_args(bl.argv())
S = bl.start(int(1024 * a.scale), int(1024 * a.scale), a.samples)
bl.ortho(S, (0, -30, 0), 0, 10.24)
TAU = 2 * math.pi
RD = 2.9  # radius of the dial
rng = np.random.default_rng(4)


def lathe(profile, n=160):
    """Turns a profile of (radius, depth) points round the line of sight; depth grows towards the viewer."""
    p = np.asarray(profile, float)
    t = np.arange(n) / n * TAU
    co = np.stack([p[:, :1] * np.cos(t), np.repeat(-p[:, 1:], n, 1), p[:, :1] * np.sin(t)], -1).reshape(-1, 3)
    return co, P.grid_faces(len(p), n, close_m=True)[:, ::-1]


def rounded(points, r, k=6):
    """Polyline with rounded corners."""
    pts = [np.asarray(q, float) for q in points]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        u, v = pts[i - 1] - pts[i], pts[i + 1] - pts[i]
        c = min(r, np.linalg.norm(u) * .5, np.linalg.norm(v) * .5)
        p0, p1 = pts[i] + P.unit(u) * c, pts[i] + P.unit(v) * c
        for t in np.linspace(0, 1, k):
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * pts[i] + t * t * p1)
    out.append(pts[-1])
    return np.array(out)


# ---------------------------------------------------------------- materials

def enamel():
    """Pale enamel that glows by itself. The craters are places where the glaze has pooled and crazed."""
    m, n, out = bl.material("enamel")
    g = n.add("ShaderNodeNewGeometry").outputs["Position"]
    at = n.add("ShaderNodeSeparateXYZ", _0=g).outputs
    warp = n.add("ShaderNodeTexNoise", Vector=g, Scale=.62, Detail=5., Roughness=.5)
    warp2 = n.add("ShaderNodeVectorMath", dict(operation="MULTIPLY_ADD"), _0=warp.outputs["Color"], _1=(.9, .9, .9), _2=g)
    cloud = n.add("ShaderNodeTexNoise", Vector=warp2.outputs[0], Scale=.8, Detail=4., Roughness=.5)
    seas = n.add("ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=cloud.outputs[0])
    seas.inputs["From Min"].default_value, seas.inputs["From Max"].default_value = .47, .66
    seas = seas.outputs[0]
    fine = n.add("ShaderNodeTexNoise", Vector=g, Scale=7., Detail=5., Roughness=.6)
    grain = n.math("SUBTRACT", fine.outputs[0], .5)
    tone = n.math("ADD", n.math("MULTIPLY", seas, .34), n.math("MULTIPLY", grain, .10))
    for x, z, r, deep in CRATERS:
        v = n.add("ShaderNodeVectorMath", dict(operation="SUBTRACT"), _0=g, _1=(x, -DOME(math.hypot(x, z)), z)).outputs[0]
        size = n.add("ShaderNodeVectorMath", dict(operation="LENGTH"), _0=v).outputs["Value"]
        d = n.math("DIVIDE", n.math("ADD", size, n.math("MULTIPLY", grain, .05 + .16 * r)), r)
        side = n.math("DIVIDE", n.add("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), _0=v, _1=(.83, 0, .55)).outputs["Value"], n.math("MAXIMUM", size, .01))  # 1 = towards the light
        bowl = n.add("ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=d)
        bowl.inputs["From Min"].default_value, bowl.inputs["From Max"].default_value = .68, 1.04
        bowl.inputs["To Min"].default_value, bowl.inputs["To Max"].default_value = 1., 0.
        ring = lambda at, wide: n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", d, at), 2.), -1 / wide ** 2))
        wall = n.math("MULTIPLY", n.math("MULTIPLY", ring(.82, .17), side), deep * .75)   # the inner wall turns away from the light on the right
        bank = n.math("MULTIPLY", n.math("MULTIPLY_ADD", side, .7, .35), n.math("MULTIPLY", ring(1.10, .10), -deep * .62))
        for part in (n.math("MULTIPLY", bowl.outputs[0], deep * .72), wall, bank):
            tone = n.math("ADD", tone, part)
    # a moon is a ball: a little brighter towards the light, a little bluer on the other side
    r2 = n.math("ADD", n.math("MULTIPLY", at["X"], at["X"]), n.math("MULTIPLY", at["Z"], at["Z"]))
    limb = n.math("POWER", n.math("DIVIDE", r2, RD * RD), 2.2)
    turn = n.math("ADD", n.math("MULTIPLY", at["X"], -.052), n.math("MULTIPLY", at["Z"], -.034))
    tone = n.math("ADD", tone, n.math("MULTIPLY_ADD", limb, .13, turn))
    tone = n.math("ADD", tone, .04)
    ramp = n.add("ShaderNodeValToRGB", _0=n.math("MINIMUM", n.math("MAXIMUM", tone, 0.), 1.))
    e = ramp.color_ramp.elements
    e.new(.35)
    for el, (q, c) in zip(e, ((0., "#fff6e0"), (.34, "#eddfd9"), (1., "#8b92bd"))):
        el.position, el.color = q, (*lin(c), 1)
    col = ramp.outputs[0]
    b = n.add("ShaderNodeBump", Strength=.25, Distance=.05, Height=n.math("MULTIPLY", tone, -1.))
    dim = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=col)
    dim.inputs["Scale"].default_value = .2
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=dim.outputs[0], Roughness=.5, Normal=b.outputs[0], Emission_Color=col, Emission_Strength=.78)
    p.inputs["Specular IOR Level"].default_value = .2
    p.inputs["Coat Weight"].default_value = .12
    p.inputs["Coat Roughness"].default_value = .22
    n.set(out.inputs[0], p.outputs[0])
    return m


def metal(col, rough=.2, dent=.03):
    m, n, out = bl.material("metal")
    g = n.add("ShaderNodeTexCoord").outputs["Object"]
    t = n.add("ShaderNodeTexNoise", Vector=g, Scale=1.6, Detail=2.)
    f = n.add("ShaderNodeTexNoise", Vector=g, Scale=26., Detail=4.)
    b = n.add("ShaderNodeBump", Strength=dent * 6, Distance=.1, Height=t.outputs[0])
    r = n.math("MULTIPLY_ADD", f.outputs[0], .18, rough - .07)
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=lin(col), Metallic=1., Roughness=r, Normal=b.outputs[0])
    n.set(out.inputs[0], p.outputs[0])
    return m


def lacquer(col, rough=.35):
    m, n, out = bl.material("lacquer")
    g = n.add("ShaderNodeTexCoord").outputs["Object"]
    f = n.add("ShaderNodeTexNoise", Vector=g, Scale=3., Detail=4.)
    c = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=lin(col))
    n.set(c.inputs["Scale"], n.math("MULTIPLY_ADD", f.outputs[0], .3, .85))
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=c.outputs[0], Roughness=rough)
    p.inputs["Coat Weight"].default_value = 1.
    p.inputs["Coat Roughness"].default_value = .12
    n.set(out.inputs[0], p.outputs[0])
    return m


DOME = lambda r: .34 * math.sqrt(max(0., 1 - (r / (RD * 1.12)) ** 2))
CRATERS = [(-1.25, 1.05, .52, .30), (.95, 1.55, .34, .26), (1.45, -.35, .62, .24), (-.55, -1.45, .44, .28), (-1.85, -.55, .28, .24), (.35, .55, .26, .18),
           (.75, -1.75, .22, .22), (-.35, 1.95, .20, .2), (-.95, -.25, .17, .18), (1.95, .75, .18, .2), (.1, -.65, .13, .16), (-1.6, -1.35, .15, .18), (1.35, -1.45, .14, .18)]

steel = metal("#dfe3f2", .16)
dull = metal("#b9bfd6", .3)
blue = metal("#3a4a86", .24)
paint = lacquer("#7f86bd")

groups = {k: [] for k in ("moon", "bells", "hour", "minute")}


def put(group, me, **kw):
    ob = bl.put(S, me, **kw)
    groups[group].append(ob)
    return ob


# ---------------------------------------------------------------- the dial

rr = np.concatenate([np.linspace(.001, RD * .97, 60), RD * .97 + RD * .03 * np.sin(np.linspace(0, np.pi / 2, 8))[1:]])
prof = [(r, DOME(r)) for r in rr]
prof[-7:] = [(r, DOME(RD * .97) * (1 - ((r - RD * .97) / (RD * .03)) ** 3)) for r in rr[-7:]]
m = P.Mesh()
m.add(*lathe(prof, 256), enamel())
# four fine ticks, baked into the enamel
ink = lacquer("#59649a", .45)
for k in range(4):
    t = k * TAU / 4
    l = .42 if k % 2 == 0 else .32
    r = np.linspace(RD * .93 - l, RD * .93, 9)
    path = np.stack([r * math.sin(t), [-DOME(q) - .004 for q in r], r * math.cos(t)], 1)
    m.add(*P.tube(path, .030 if k else .036, 8), ink)
dial = m.build("dial")
put("moon", dial)

# ---------------------------------------------------------------- rim, bells, hammer, feet

m = P.Mesh()
m.add(*lathe(rounded([(RD - .02, -.1), (RD - .02, .14), (RD + .08, .34), (RD + .20, .34), (RD + .26, .18), (RD + .26, -.3)], .09), 256), steel)
m.add(*lathe(rounded([(RD + .20, .10), (RD + .34, .26), (RD + .52, .16), (RD + .62, -.15), (RD + .62, -.7), (RD + .45, -1.2)], .16), 256), paint)
put("bells", m.build("rim"))
put("bells", dial)

for s in (-1, 1):
    tilt = math.radians(33) * s
    m = P.Mesh()
    # a bell like half an egg, mouth towards the clock
    t = np.linspace(0, 1, 30)
    pr = [(1.22 * math.sin(q * np.pi / 2) ** .78, 1.04 * math.cos(q * np.pi / 2) ** .92) for q in t]
    pr = [(max(r, .002), z) for r, z in pr] + [(1.26, -.04), (1.30, -.10), (1.29, -.16), (1.20, -.16), (1.14, .0)]
    n = 128
    th = np.arange(n) / n * TAU
    pa = np.array(pr)
    co = np.stack([pa[:, :1] * np.cos(th), pa[:, :1] * np.sin(th), np.repeat(pa[:, 1:], n, 1)], -1).reshape(-1, 3)
    m.add(co, P.grid_faces(len(pa), n, close_m=True), steel)
    m.add(*P.ball((0, 0, 1.08), (.17, .17, .14), 24, 14), dull)
    m.add(*P.tube([(0, 0, -.6), (0, 0, -.2), (0, 0, .5)], .13, 20), dull)
    c = np.array([math.sin(tilt) * 3.80, .55, math.cos(tilt) * 3.80])
    put("bells", m.build(f"bell{s}"), loc=c, rot=(0, tilt, 0))
    # feet
    f = math.radians(180 - 34 * s)
    m = P.Mesh()
    z = np.linspace(0, 1, 12)
    path = np.stack([0 * z, 0 * z, RD + .50 + z * .72], 1)
    m.add(*P.tube(path, .25 - .10 * z, 24), steel)
    m.add(*P.ball((0, 0, RD + 1.27), .20, 24, 14), dull)
    put("bells", m.build(f"foot{s}"), loc=(0, .4, 0), rot=(0, f, 0))

# the hammer between the bells
m = P.Mesh()
z = np.linspace(0, 1, 12)
m.add(*P.tube(np.stack([-.16 * z ** 2, .45 + 0 * z, RD + .45 + .92 * z], 1), .09, 16), dull)
co, fa = P.tube(np.stack([np.linspace(-.40, .40, 14), 0 * np.arange(14.), 0 * np.arange(14.)], 1), .245 * np.array([.5, .85, .98, 1, 1, .85, .72, .72, .85, 1, 1, .98, .85, .5]), 28)
t = math.radians(-8)
R = np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]])
m.add(co @ R.T + [-.17, .45, RD + 1.42], fa, steel)
put("bells", m.build("hammer"))

# ---------------------------------------------------------------- hands of blued steel, like needles

def hand(group, length, width, tail, hub, y):
    m = P.Mesh()
    z = np.linspace(-tail, length, 60)
    q = np.clip((z - 0) / length, 0, 1)
    w = width * np.where(z < 0, .72 + .28 * (1 + z / tail), (1 - .42 * q) * np.sqrt(np.clip(1 - np.clip((q - .80) / .20, 0, 1) ** 2.2, .02, 1)))
    w[0] *= .6
    co, fa = P.tube(np.stack([0 * z, 0 * z, z], 1), w, 20)
    co[:, 1] *= .55
    m.add(co + [0, y, 0], fa, blue)
    prof = rounded([(.002, .12), (hub * .72, .12), (hub, .06), (hub, -.05)], .05)
    co, fa = lathe(prof, 64)
    m.add(co + [0, y - .03, 0], fa, blue)
    me = m.build(group)
    put(group, me)


hand("hour", 1.60, .205, .42, .31, -.50)
hand("minute", 2.40, .145, .62, .24, -.66)
# the minute hand carries the cap: a small sewing button
m = P.Mesh()
co, fa = lathe(rounded([(.002, .05), (.09, .05), (.115, .09), (.15, .09), (.17, .04), (.17, -.04)], .02), 64)
m.add(co + [0, -.78, 0], fa, lacquer("#f3ead6", .3))
for x, z in ((-.035, -.035), (.035, -.035), (.035, .035), (-.035, .035)):
    m.add(*P.ball((x, -.835, z), (.016, .012, .016), 10, 8), lacquer("#39406e"))
put("minute", m.build("cap"))

# ---------------------------------------------------------------- light: the evening sky all around

bl.sun(S, -38, 28, 2.2, lin("#ffd8b0"), 14)
bl.sky(S, [(-.6, "#5a4a80", .7), (-.12, "#f0a088", 1.1), (.1, "#c890b8", 1.0), (.45, "#7f8ad8", .9), (1., "#3a4890", .7)],
       [(-35, 25, 26, "#ffe6c0", 3.), (-150, 35, 30, "#9fb8ff", 1.2)], 1.)
P.use_state("numb")

for g in a.only.split(","):
    for k, obs in groups.items():
        for ob in obs:
            ob.hide_render = k != g
    if g == "bells":
        for ob in groups["moon"]:
            ob.hide_render = True
    bl.render_exr(S, os.path.join(bl.CACHE, f"clock_{g}.exr"), passes=("z",))
