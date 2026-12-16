"""Small Blender helpers shared by the scripts of this folder."""
import math, os, sys, time
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, ".work", "art", "land")
CACHE = os.path.join(WORK, "cache")
OUT = os.path.join(ROOT, ".work", "art", "full", "land")


def argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def start(width, height, samples=64, transparent=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "METAL"
    c = s.cycles
    c.device = "GPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .01
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_use_gpu = True
    c.max_bounces = 6
    c.diffuse_bounces = 4
    c.transmission_bounces = 4
    c.transparent_max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 8
    s.cycles_curves.shape = "THICK"
    r = s.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.film_transparent = transparent
    r.use_persistent_data = True
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    return s


def ortho(scene, loc, pitch, width, yaw=0., roll=0.):
    """Orthographic camera looking along +y, `pitch` degrees downwards; `width` world units fill the picture."""
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = width if scene.render.resolution_x >= scene.render.resolution_y else width * scene.render.resolution_y / scene.render.resolution_x
    cam.clip_start, cam.clip_end = .1, 400
    ob = bpy.data.objects.new("cam", cam)
    ob.rotation_euler = (math.radians(90 - pitch), math.radians(roll), math.radians(yaw))
    ob.location = loc
    scene.collection.objects.link(ob)
    scene.camera = ob
    return ob


def sun(scene, azimuth, elevation, strength, color, angle=5.):
    """Azimuth 0 = from the right (+x), 90 = from behind the scene (+y), -90 = from the viewer."""
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.color, l.angle = strength, color, math.radians(angle)
    ob = bpy.data.objects.new("sun", l)
    a, e = math.radians(azimuth), math.radians(elevation)
    d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    import mathutils
    ob.rotation_euler = mathutils.Vector(d).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return ob


def sky(scene, stops, glow=(), strength=1.):
    """World light: a vertical gradient, list of (sine of the elevation, #colour, factor), plus soft glows:
    list of (azimuth, elevation, width in degrees, #colour, factor); azimuth 0 = right, 180 = left, 90 = behind."""
    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    n = Nodes(w.node_tree)
    out = n.add("ShaderNodeOutputWorld")
    to = n.add("ShaderNodeVectorMath", dict(operation="SCALE"), _0=n.add("ShaderNodeNewGeometry").outputs["Incoming"])
    to.inputs["Scale"].default_value = -1
    z = n.add("ShaderNodeSeparateXYZ", _0=to.outputs[0]).outputs["Z"]
    ramp = n.add("ShaderNodeValToRGB", _0=n.math("MULTIPLY_ADD", z, .5, .5))
    e = ramp.color_ramp.elements
    while len(e) < len(stops):
        e.new(.5)
    for el, (h, c, f) in zip(e, stops):
        el.position, el.color = (h + 1) / 2, (*(v * f for v in lin(c)), 1)
    col = ramp.outputs[0]
    for az, elv, wide, c, f in glow:
        a, b = math.radians(az), math.radians(elv)
        d = (math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
        dot = n.add("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), _0=to.outputs[0], _1=d).outputs["Value"]
        k = 1 / (1 - math.cos(math.radians(wide)))
        g = n.math("EXPONENT", n.math("MULTIPLY", n.math("SUBTRACT", dot, 1.), k))
        col = n.mix(g, col, tuple(v * f for v in lin(c)), "ADD")
    bg = n.add("ShaderNodeBackground", Color=col, Strength=strength)
    n.set(out.inputs[0], bg.outputs[0])
    return w


def mesh(name, co, faces, smooth=True, **attrs):
    """Mesh from arrays: co (n, 3), faces (m, 4) or (m, 3); attrs: per vertex float or rgb arrays."""
    me = bpy.data.meshes.new(name)
    n, (m, k) = len(co), faces.shape
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
    me.loops.add(m * k)
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(faces, np.int32).ravel())
    me.polygons.add(m)
    me.polygons.foreach_set("loop_start", np.arange(0, m * k, k, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.full(m, smooth))
    for key, a in attrs.items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", a)
        else:
            at = me.attributes.new(key, "FLOAT_VECTOR", "POINT")
            at.data.foreach_set("vector", np.ascontiguousarray(a).ravel())
    me.update(calc_edges=True)
    return me


def put(scene, data, name=None, loc=(0, 0, 0), mat=None, rot=None, scale=None):
    ob = bpy.data.objects.new(name or data.name, data)
    ob.location = loc
    if rot is not None:
        ob.rotation_euler = rot
    if scale is not None:
        ob.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    if mat is not None and not data.materials:
        data.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


def fibres(name, pts, sizes, radius, mat=None, **attrs):
    """Curves object: pts (n, 3) of all fibres one after the other, sizes = points per fibre, radius per point."""
    c = bpy.data.hair_curves.new(name)
    c.add_curves([int(s) for s in sizes])
    c.points.foreach_set("position", np.ascontiguousarray(pts, np.float32).ravel())
    r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.broadcast_to(np.asarray(radius, np.float32), (len(pts),)).copy())
    for key, a in attrs.items():
        a = np.asarray(a, np.float32)
        dom = "POINT" if len(a) == len(pts) else "CURVE"
        if a.ndim == 1:
            c.attributes.new(key, "FLOAT", dom).data.foreach_set("value", a)
        else:
            c.attributes.new(key, "FLOAT_VECTOR", dom).data.foreach_set("vector", np.ascontiguousarray(a).ravel())
    if mat is not None:
        c.materials.append(mat)
    return c


class Nodes:
    """Terse node building: n = Nodes(mat); n.add('Type', input=value or socket, ...)"""

    def __init__(self, tree):
        self.t = tree

    def add(self, kind, _props=None, **inputs):
        node = self.t.nodes.new(kind)
        for k, v in (_props or {}).items():
            setattr(node, k, v)
        for k, v in inputs.items():
            sock = node.inputs[int(k[1:])] if k[0] == "_" and k[1:].isdigit() else node.inputs[k.replace("_", " ")]
            self.set(sock, v)
        return node

    def set(self, sock, v):
        if hasattr(v, "links"):
            self.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def math(self, op, a, b=0., c=0., clamp=False):
        n = self.add("ShaderNodeMath", dict(operation=op, use_clamp=clamp))
        for s, v in zip(n.inputs, (a, b, c)):
            self.set(s, v)
        return n.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        n = self.add("ShaderNodeMix", dict(data_type="RGBA", blend_type=mode))
        self.set(n.inputs["Factor"], f)
        for k, v in (("A", a), ("B", b)):
            s = [i for i in n.inputs if i.name == k and i.type == "RGBA"][0]
            self.set(s, v)
        return [o for o in n.outputs if o.type == "RGBA"][0]

    def attr(self, name, vec=False):
        n = self.add("ShaderNodeAttribute", dict(attribute_name=name))
        return n.outputs["Vector" if vec else "Fac"]


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    n = Nodes(m.node_tree)
    out = n.add("ShaderNodeOutputMaterial")
    return m, n, out


def lin(h):
    """#rrggbb to linear rgb."""
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v)


def render_exr(scene, path, passes=("z",)):
    """Renders to a plain (uncompressed, float) multilayer EXR that exr.py can read."""
    v = scene.view_layers[0]
    v.use_pass_z = "z" in passes
    v.use_pass_position = "position" in passes
    v.use_pass_normal = "normal" in passes
    v.use_pass_emit = "emit" in passes
    im = scene.render.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format = "OPEN_EXR_MULTILAYER"
    im.color_depth = "32"
    im.exr_codec = "NONE"
    scene.render.use_file_extension = False
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {os.path.basename(path)} {time.time() - t:.1f}s")
