"""Materials shared by all props, and the little numpy textures they use (weave, prints)."""
import math

import bpy
import numpy as np


def lin(c):
    """'#RRGGBB' or sRGB 0..1 triple -> linear triple"""
    if isinstance(c, str):
        c = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = np.asarray(c, float)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def mixc(a, b, t):
    a, b = np.array(lin(a) if isinstance(a, str) else a), np.array(lin(b) if isinstance(b, str) else b)
    return tuple(a * (1 - t) + b * t)


class G:
    """Tiny wrapper that makes node graphs readable."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.nt = self.m.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.Node):
            v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
            return
        if sock.type == "RGBA" and not np.isscalar(v) and len(v) == 3:
            v = (*v, 1.0)
        if sock.type == "VECTOR" and np.isscalar(v):
            v = (v, v, v)
        sock.default_value = v

    def n(self, kind, *args, props=None, **kw):
        nd = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in (props or {}).items():
            setattr(nd, k, v)
        for i, v in enumerate(args):
            self.put(nd.inputs[i], v)
        for k, v in kw.items():
            self.put(nd.inputs[k.replace("_", " ")], v)
        return nd

    # arithmetic
    def math(self, op, a, b=None, c=None, clamp=False):
        return self.n("Math", a, b, c, props={"operation": op, "use_clamp": clamp}).outputs[0]

    def add(self, a, b): return self.math("ADD", a, b)
    def mul(self, a, b): return self.math("MULTIPLY", a, b)
    def sub(self, a, b): return self.math("SUBTRACT", a, b)
    def mad(self, a, b, c): return self.math("MULTIPLY_ADD", a, b, c)

    def mix(self, f, a, b, mode="MIX"):
        nd = self.nt.nodes.new("ShaderNodeMix")
        nd.data_type = "RGBA"
        nd.blend_type = mode
        nd.clamp_result = False
        s = [i for i in nd.inputs if i.enabled]
        self.put(s[0], f)
        self.put(s[1], a)
        self.put(s[2], b)
        return [o for o in nd.outputs if o.enabled][0]

    def ramp(self, f, stops, interp="LINEAR"):
        nd = self.n("ValToRGB", f)
        cr = nd.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = (c, c, c, 1) if np.isscalar(c) else (*c[:3], 1)
        return nd.outputs[0]

    def smooth(self, x, a, b):
        return self.n("MapRange", x, a, b, 0.0, 1.0, props={"interpolation_type": "SMOOTHSTEP"}).outputs[0]

    # inputs
    loop = None     # "z" or "x": noise repeats after one tile in that direction (for sprites that tile)

    def obj(self):
        c = self.n("TexCoord").outputs["Object"]
        if G.loop is None:
            return c
        # wind the axis round a cylinder of circumference 1; world coordinates, so that copies line up
        s = self.n("SeparateXYZ", self.n("NewGeometry").outputs["Position"])
        a, o = (2, 0) if G.loop == "z" else (0, 2)
        t = self.mul(s.outputs[a], 2 * math.pi)
        k = 1 / (2 * math.pi)
        depth = self.add(self.mul(self.math("SINE", t), k), s.outputs[1])
        return self.n("CombineXYZ", s.outputs[o], self.mul(self.math("COSINE", t), k), depth).outputs[0]
    def uv(self): return self.n("TexCoord").outputs["UV"]
    def gen(self): return self.n("TexCoord").outputs["Generated"]
    def attr(self, name): return self.n("Attribute", props={"attribute_name": name})

    def map(self, v, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        return self.n("Mapping", Vector=v, Scale=scale if not np.isscalar(scale) else (scale,) * 3, Location=loc, Rotation=rot).outputs[0]

    def noise(self, scale, detail=2.0, rough=0.5, v=None, dist=0.0, color=False):
        nd = self.n("TexNoise", Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
        self.put(nd.inputs["Vector"], v if v is not None else self.obj())
        return nd.outputs["Color"] if color else nd.outputs[0]

    def image(self, arr, name, v=None, data=False, interp="Cubic", ext="REPEAT"):
        nd = self.n("TexImage", props={"interpolation": interp, "extension": ext})
        nd.image = image(arr, name, data)
        self.put(nd.inputs[0], v if v is not None else self.uv())
        return nd.outputs[0]

    def bump(self, h, strength=1.0, dist=0.01, normal=None):
        nd = self.n("Bump", Strength=strength, Distance=dist, Height=h)
        if normal is not None:
            self.put(nd.inputs["Normal"], normal)
        return nd.outputs[0]

    dust = 0.0      # 0..1: pale dust on everything that faces up (for things that have been standing around)

    def pbr(self, **kw):
        if G.dust:
            z = self.n("SeparateXYZ", self.n("NewGeometry").outputs["Normal"]).outputs[2]
            f = self.mul(self.smooth(z, 0.30, 1.0), self.smooth(self.noise(4.5, 4, 0.7), 0.25, 0.75))
            f = self.mul(f, G.dust)
            kw["Base_Color"] = self.mix(f, kw["Base_Color"], (0.50, 0.47, 0.55))
            if kw.get("Roughness") is not None and np.isscalar(kw["Roughness"]):
                kw["Roughness"] = self.n("MapRange", f, 0.0, 1.0, kw["Roughness"], 0.9).outputs[0]
        return self.n("BsdfPrincipled", **kw)

    def finish(self, shader, disp=None):
        self.put(self.out.inputs["Surface"], shader)
        if disp is not None:
            self.put(self.out.inputs["Displacement"], disp)
        return self.m


def image(arr, name, data=False):
    """numpy (h, w) or (h, w, 3) with the first row at the top -> packed image. Colours are linear."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    a = np.asarray(arr, np.float32)
    if a.ndim == 2:
        a = np.repeat(a[..., None], 3, -1)
    h, w = a.shape[:2]
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = a[::-1, :, :3]
    im = bpy.data.images.new(name, w, h, float_buffer=True, is_data=True)
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    return im


# ------------------------------------------------------------------------------------------------ textures

def weave_tex(n=16, px=24, seed=3):
    """Height of a plain weave, n x n threads, tileable, 0..1."""
    rng = np.random.default_rng(seed)
    s = n * px
    t = (np.arange(s) + 0.5) / px
    U, V = np.meshgrid(t, t)
    iu, iv = np.floor(U).astype(int), np.floor(V).astype(int)
    fu, fv = U - iu, V - iv
    wu, wv = 0.86 + 0.22 * rng.random(n), 0.86 + 0.22 * rng.random(n)
    cu = np.sqrt(np.clip(1 - ((2 * fu - 1) / wu[iu % n]) ** 2, 0, 1))
    cv = np.sqrt(np.clip(1 - ((2 * fv - 1) / wv[iv % n]) ** 2, 0, 1))
    sgn = np.where((iu + iv) % 2 == 0, 1.0, -1.0)
    warp = cu * (0.62 + 0.38 * sgn * np.sin(np.pi * fv))
    weft = cv * (0.62 - 0.38 * sgn * np.sin(np.pi * fu))
    h = np.maximum(warp, weft)
    # twist of the fibres inside each thread
    tw = np.where(warp >= weft, np.sin(2 * np.pi * (fu * 1.0 + V * 2.0)), np.sin(2 * np.pi * (fv * 1.0 - U * 2.0)))
    return np.clip(h + 0.05 * tw, 0, 1)


def knit_tex(nx=4, ny=4, px=64):
    """Height of stocking stitch, nx columns x ny rows, tileable."""
    w, h = nx * px, ny * px
    X, Y = np.meshgrid((np.arange(w) + 0.5) / px, (np.arange(h) + 0.5) / px)
    out = np.zeros((h, w))
    for side in (-1, 1):
        # every loop is a leaning ellipse, rows overlap
        for k in (-1, 0, 1):
            fx = X - np.floor(X) - (0.5 + side * 0.24)
            fy = Y - np.floor(Y) - 0.5 + k
            a = side * 0.52
            u = fx * math.cos(a) + fy * math.sin(a)
            v = -fx * math.sin(a) + fy * math.cos(a)
            e = 1 - (u / 0.25) ** 2 - (v / 0.80) ** 2
            out = np.maximum(out, np.sqrt(np.clip(e, 0, 1)) * (0.86 + 0.1 * np.sin(v * 14 + u * 18)) + 0.08 * (fy * -1) * (e > 0))
    return np.clip(out, 0, 1)


def stripes(colors, widths, px_per_tile=128, height=8):
    """One period of vertical stripes as a linear picture; returns (picture, period in tiles)."""
    per = sum(widths)
    n = int(round(per * px_per_tile)) * 2
    x = (np.arange(n) + 0.5) / n * per
    e = np.cumsum([0] + list(widths))
    c = np.array([lin(k) if isinstance(k, str) else k for k in colors])
    img = np.zeros((n, 3))
    s = per / n * 1.2
    for i in range(len(widths)):
        a = np.clip((x - e[i]) / s + 0.5, 0, 1) * np.clip((e[i + 1] - x) / s + 0.5, 0, 1)
        if i == 0:
            a = np.maximum(a, np.clip((x - per) / s + 0.5, 0, 1))
        if i == len(widths) - 1:
            a = np.maximum(a, np.clip(-x / s + 0.5, 0, 1))
        img += a[:, None] * c[i]
    return np.repeat(img[None], height, 0), per


# ------------------------------------------------------------------------------------------------ materials

def cotton(name, col=None, img=None, img_period=(1, 1), weave=22, bump=0.55, sheen=0.25, sss=0.10, uv="UV", soft=0.0,
           rough=0.85, worn=0.0, attr=None, mottled=0.10, wrinkle=0.0):
    """Woven cotton. UVs are in tiles. Colour: plain, a picture, or the mesh attribute `attr`."""
    g = G(name)
    c = g.uv() if uv == "UV" else g.obj()
    w = g.image(weave_tex(), "weave16", g.map(c, weave / 16.0), data=True)
    w = g.n("SeparateColor", w).outputs[0]
    if img is not None:
        base = g.image(img, name + "_print", g.map(c, (1.0 / img_period[0], 1.0 / img_period[1], 1)))
    elif attr:
        base = g.attr(attr).outputs["Color"]
    else:
        base = g.n("RGB").outputs[0]
        base.default_value = (*col, 1)
    tone = g.mad(w, 0.34, 0.74)
    tone = g.mul(tone, g.mad(g.noise(3.0, 3, 0.6, dist=0.4), 2 * mottled, 1 - mottled))
    base = g.mix(1.0, base, g.n("CombineColor", tone, tone, tone).outputs[0], "MULTIPLY")
    h = g.add(w, g.mul(g.noise(34, 2, 0.6), 0.35))
    nrm = None
    if wrinkle:
        nrm = g.bump(g.noise(3.2, 4, 0.55, dist=0.8), wrinkle, 0.12)
    nrm = g.bump(h, bump, 0.022, nrm)
    p = g.pbr(Base_Color=base, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=0.45, Sheen_Tint=(1, 0.97, 0.94),
              Subsurface_Weight=sss, Subsurface_Radius=(1.0, 0.7, 0.5), Subsurface_Scale=0.05, Normal=nrm,
              Specular_IOR_Level=0.25)
    return g.finish(p)


def felt(name, col, var=0.12, bump=0.6, sheen=0.5, scale=1.0, col2=None, sss=0.06, attr=None):
    """Pressed wool: cloudy colour, tangled short fibres."""
    g = G(name)
    o = g.obj()
    n1 = g.noise(2.6 * scale, 3, 0.6, o, 0.5)
    n2 = g.noise(30 * scale, 4, 0.72, o, 1.6)
    n3 = g.noise(95 * scale, 2, 0.6, g.map(o, (1, 0.35, 1), rot=(0.3, 0.6, 0.9)), 2.2)
    f = g.add(g.mul(n1, 0.45), g.add(g.mul(n2, 0.35), g.mul(n3, 0.35)))
    if attr:
        col = g.attr(attr).outputs["Color"]
        dark = g.mix(1.0, col, (1 - 2.2 * var,) * 3, "MULTIPLY")
        light_ = g.mix(1.0, col, (1 + 1.6 * var,) * 3, "MULTIPLY")
    else:
        c = np.array(col)
        dark, light_ = tuple(c * (1 - 2.2 * var)), tuple(np.minimum(np.array(col2 or c) * (1 + 1.6 * var) + 0.012, 1))
    base = g.mix(g.smooth(f, 0.36, 0.80), dark, light_)
    h = g.add(g.mul(n2, 1.0), g.mul(n3, 0.8))
    nrm = g.bump(h, bump, 0.03)
    p = g.pbr(Base_Color=base, Roughness=0.95, Sheen_Weight=sheen, Sheen_Roughness=0.5, Sheen_Tint=(1, 0.97, 0.94),
              Subsurface_Weight=sss, Subsurface_Radius=(1.0, 0.75, 0.6), Subsurface_Scale=0.04, Normal=nrm,
              Specular_IOR_Level=0.15)
    return g.finish(p)


def wool(name, col=None, var=0.10, sheen=0.5, rnd=True, bump=0.5, sss=0.10, attr=None):
    """Spun yarn; pieces made with Soup carry a random value `rnd`."""
    g = G(name)
    o = g.obj()
    n = g.add(g.mul(g.noise(26, 3, 0.7, o, 1.0), 0.6), g.mul(g.noise(5, 2, 0.5, o), 0.4))
    if attr:
        a = g.attr(attr).outputs["Color"]
        base = g.mix(g.smooth(n, 0.3, 0.72), g.mix(1.0, a, (1 - 2.0 * var,) * 3, "MULTIPLY"), g.mix(1.0, a, (1 + 1.5 * var,) * 3, "MULTIPLY"))
    else:
        c = np.array(col)
        base = g.mix(g.smooth(n, 0.3, 0.72), tuple(c * (1 - 2.0 * var)), tuple(np.minimum(c * (1 + 1.5 * var) + 0.01, 1)))
    if rnd:
        r = g.attr("rnd").outputs["Fac"]
        t = g.mad(r, 1.0, 1.0)
        base = g.mix(1.0, base, g.n("CombineColor", t, t, t).outputs[0], "MULTIPLY")
    # fibres run along the strand (u of the tube)
    u = g.map(g.uv(), (14, 5, 1), rot=(0, 0, 0.5))
    nrm = g.bump(g.noise(3.0, 3, 0.7, u, 0.6), bump, 0.012)
    p = g.pbr(Base_Color=base, Roughness=0.9, Sheen_Weight=sheen, Sheen_Roughness=0.4, Sheen_Tint=(1, 0.97, 0.94),
              Subsurface_Weight=sss, Subsurface_Radius=(1.0, 0.75, 0.6), Subsurface_Scale=0.03, Normal=nrm,
              Specular_IOR_Level=0.2)
    return g.finish(p)


def fibre(name, col, rough=0.8):
    """For loose hairs: plain, soft, a little translucent."""
    g = G(name)
    col = tuple(col)
    p = g.pbr(Base_Color=col, Roughness=rough, Specular_IOR_Level=0.2, Sheen_Weight=0.3)
    t = g.n("BsdfTranslucent", Color=col)
    return g.finish(g.n("MixShader", 0.35, p, t))


def enamel(name, col, rough=0.10, wobble=0.10, edge=0.0, edge_col=(0.9, 0.88, 0.84), coat=1.0, speck=0.0, sss=0.0, attr=None,
           depth=0.10):
    """Thick fired enamel: deep colour, wet gloss, gently uneven surface. depth: darker where the glaze pools."""
    g = G(name)
    o = g.obj()
    c = np.array(col) if col is not None else None
    n = g.noise(2.2, 2, 0.5, o)
    if attr:
        a = g.attr(attr).outputs["Color"]
        base = g.mix(n, a, g.mix(1.0, a, (1 - depth * 2,) * 3, "MULTIPLY"))
    else:
        base = g.mix(n, tuple(np.minimum(c * (1 + depth), 1)), tuple(c * (1 - depth)))
    if edge:
        pt = g.n("NewGeometry").outputs["Pointiness"]
        e = g.smooth(g.add(pt, g.mul(g.sub(g.noise(9, 3, 0.7, o), 0.5), 0.06)), 0.535, 0.60)
        base = g.mix(g.mul(e, edge), base, edge_col)
    if speck:
        v = g.n("TexVoronoi", Vector=o, Scale=16.0, Randomness=1.0)
        s = g.math("LESS_THAN", v.outputs["Distance"], 0.10)
        keep = g.math("GREATER_THAN", g.n("SeparateColor", v.outputs["Color"]).outputs[0], 0.80)
        base = g.mix(g.mul(g.mul(s, keep), speck), base, (0.02, 0.02, 0.03))
    nrm = g.bump(g.noise(3.5, 2, 0.45, o), wobble, 0.06)
    p = g.pbr(Base_Color=base, Roughness=rough + 0.15, Coat_Weight=coat, Coat_Roughness=rough * 0.4, Coat_IOR=1.55,
              Specular_IOR_Level=0.4, Normal=nrm, Coat_Normal=nrm,
              Subsurface_Weight=sss, Subsurface_Radius=(1, 0.8, 0.6), Subsurface_Scale=0.08)
    return g.finish(p)


def steel(name, col=(0.66, 0.68, 0.72), rough=0.20, brush=0.0, brush_scale=(2, 60, 2), dirt=0.0, dirt_col=(0.10, 0.08, 0.12),
          wobble=0.03, coord="OBJ", attr_tint=None):
    g = G(name)
    o = g.obj() if coord == "OBJ" else g.uv()
    r = g.mad(g.noise(5, 3, 0.6, o), 0.16, rough - 0.08)
    base = tuple(col)
    if dirt:
        pt = g.n("NewGeometry").outputs["Pointiness"]
        d = g.sub(1.0, g.smooth(g.add(pt, g.mul(g.sub(g.noise(7, 4, 0.7, o), 0.5), 0.10)), 0.42, 0.52))
        base = g.mix(g.mul(d, dirt), base, dirt_col)
    if attr_tint:
        base = g.mix(1.0, base, g.attr(attr_tint).outputs["Color"], "MULTIPLY")
    nrm = g.bump(g.noise(4, 2, 0.5, o), wobble, 0.05)
    if brush:
        nrm = g.bump(g.noise(4.0, 3, 0.6, g.map(o, brush_scale)), brush, 0.006, nrm)
    p = g.pbr(Base_Color=base, Metallic=1.0, Roughness=r, Normal=nrm, Specular_IOR_Level=0.5)
    return g.finish(p)


def glass(name, col, rough=0.03, ior=1.45, density=0.0):
    g = G(name)
    p = g.pbr(Base_Color=col, Roughness=rough, Transmission_Weight=1.0, IOR=ior)
    if density:
        a = g.n("VolumeAbsorption", Color=col, Density=density)
        g.put(g.out.inputs["Volume"], a.outputs[0])
        g.put(p.inputs["Base Color"], (1, 1, 1))
    return g.finish(p)


def bead(name, col, glow=0.0):
    """Coloured glass bead: candy-like, light seems to collect inside it."""
    g = G(name)
    c = np.array(col)
    lw = g.n("LayerWeight", Blend=0.45).outputs["Facing"]
    base = g.mix(g.smooth(lw, 0.0, 0.9), tuple(np.minimum(c * 1.25 + 0.02, 1)), tuple(c * 0.75))
    p = g.pbr(Base_Color=base, Roughness=0.12, Coat_Weight=1.0, Coat_Roughness=0.02, Coat_IOR=1.6,
              Subsurface_Weight=0.55, Subsurface_Radius=(1.0, 0.35, 0.5), Subsurface_Scale=0.12,
              Emission_Color=tuple(c), Emission_Strength=glow)
    return g.finish(p)


def wood(name, col, dark=None, scale=1.0, axis="Z", gloss=0.5, ring=9.0, rough=0.5, var=1.0):
    """Turned, lightly waxed wood; the grain runs along `axis`."""
    g = G(name)
    o = g.obj()
    s = {"Z": (1, 1, 0.12), "X": (0.12, 1, 1), "Y": (1, 0.12, 1)}[axis]
    m = g.map(o, tuple(np.array(s) * scale), loc=(0.37, 0.21, 0.4))
    n = g.noise(2.0, 3, 0.55, m, 0.6)
    r = g.math("FRACT", g.mul(n, ring))
    r = g.smooth(g.math("ABSOLUTE", g.mad(r, 2, -1)), 0.0, 1.0)
    f = g.noise(60, 3, 0.65, g.map(o, tuple(np.array(s) ** 1.0 * scale * np.where(np.array(s) < 1, 0.4, 1.0))))
    c = np.array(col)
    d = np.array(dark) if dark is not None else c * np.array([0.52, 0.42, 0.36])
    base = g.mix(g.mul(r, 0.55 * var), tuple(c), tuple(d))
    base = g.mix(g.mul(g.smooth(f, 0.50, 0.80), 0.45 * var), base, tuple(d * 0.8))
    nrm = g.bump(g.add(g.mul(r, 0.25), f), 0.22, 0.012)
    p = g.pbr(Base_Color=base, Roughness=rough, Coat_Weight=gloss, Coat_Roughness=0.22, Normal=nrm, Specular_IOR_Level=0.4,
              Subsurface_Weight=0.05, Subsurface_Radius=(1, 0.5, 0.3), Subsurface_Scale=0.03)
    return g.finish(p)


def paper(name, col, var=0.05, rough=0.8, img=None, img_period=(1, 1), bump=0.25):
    g = G(name)
    o = g.obj()
    n = g.add(g.mul(g.noise(3, 3, 0.6, o), 0.5), g.mul(g.noise(48, 3, 0.7, o), 0.5))
    if img is not None:
        col_ = g.image(img, name + "_img", g.map(g.uv(), (1 / img_period[0], 1 / img_period[1], 1)))
        t = g.mad(n, 2 * var, 1 - var)
        base = g.mix(1.0, col_, g.n("CombineColor", t, t, t).outputs[0], "MULTIPLY")
    else:
        c = np.array(col)
        base = g.mix(n, tuple(c * (1 - var)), tuple(np.minimum(c * (1 + var), 1)))
    nrm = g.bump(g.noise(40, 4, 0.7, o), bump, 0.01)
    p = g.pbr(Base_Color=base, Roughness=rough, Normal=nrm, Specular_IOR_Level=0.25, Subsurface_Weight=0.08,
              Subsurface_Radius=(1, 0.8, 0.6), Subsurface_Scale=0.03)
    return g.finish(p)


def soft(name, col, rough=0.6, sss=0.2, bump=0.1, bscale=12, coat=0.0, var=0.08, radius=(1, 0.6, 0.4), sscale=0.08, spec=0.4):
    """Matte clay, rubber, bread, butter and other things without fibres."""
    g = G(name)
    o = g.obj()
    c = np.array(col)
    n = g.noise(bscale * 0.35, 4, 0.6, o)
    base = g.mix(n, tuple(c * (1 - var)), tuple(np.minimum(c * (1 + var), 1)))
    nrm = g.bump(g.noise(bscale, 4, 0.65, o), bump, 0.03)
    p = g.pbr(Base_Color=base, Roughness=rough, Coat_Weight=coat, Coat_Roughness=0.1, Normal=nrm, Specular_IOR_Level=spec,
              Subsurface_Weight=sss, Subsurface_Radius=radius, Subsurface_Scale=sscale)
    return g.finish(p)
