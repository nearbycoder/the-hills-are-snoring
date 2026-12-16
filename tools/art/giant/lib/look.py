"""Render settings, light and materials."""
import math
import os
import bpy
import numpy as np


def lin(c):
    """'#RRGGBB' or sRGB triple to linear RGB."""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def rgba(c):
    return (*[float(v) for v in lin(c)], 1.0)


def setup(w, h, samples=64, scale=1.0, view='AgX', look='AgX - Medium High Contrast', exposure=0.0, transparent=True):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    c = s.cycles
    c.device = 'GPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .01
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = True
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.transparent_max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    s.cycles_curves.shape = 'RIBBONS'
    s.render.film_transparent = transparent
    s.render.resolution_x = int(round(w * scale))
    s.render.resolution_y = int(round(h * scale))
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.image_settings.color_depth = '16'
    s.view_settings.view_transform = view
    if view == 'AgX':
        s.view_settings.look = look
    s.view_settings.exposure = exposure
    return s


def render(path):
    s = bpy.context.scene
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def camera(loc, target, lens=85, ortho=None, shift=(0, 0), roll=0):
    from mathutils import Vector, Matrix
    cam = bpy.data.cameras.new('cam')
    ob = bpy.data.objects.new('cam', cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    ob.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')).to_euler()
    cam.lens = lens
    cam.clip_end = 1000
    if ortho:
        cam.type = 'ORTHO'
        cam.ortho_scale = ortho
    cam.shift_x, cam.shift_y = shift
    bpy.context.scene.camera = ob
    return ob


def area(loc, target, size, power, color, shape='DISK', size_y=None, spread=None, name='area'):
    from mathutils import Vector
    l = bpy.data.lights.new(name, 'AREA')
    l.shape = 'RECTANGLE' if size_y else shape
    l.size = size
    if size_y:
        l.size_y = size_y
    if spread:
        l.spread = math.radians(spread)
    l.energy = power
    l.color = lin(color)
    ob = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def sun(direction, power, color, angle=6, name='sun'):
    """direction = where the light travels to."""
    from mathutils import Vector
    l = bpy.data.lights.new(name, 'SUN')
    l.energy = power
    l.angle = math.radians(angle)
    l.color = lin(color)
    ob = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    return ob


# ------------------------------------------------------------------ node helper
class Nodes:
    def __init__(self, tree):
        self.t = tree

    def __call__(self, kind, _out=0, _set=None, **inputs):
        n = self.t.nodes.new('ShaderNode' + kind)
        for k, v in (_set or {}).items():
            setattr(n, k, v)
        for k, v in inputs.items():
            self.put(n, k, v)
        return n if _out is None else n.outputs[_out]

    def put(self, n, key, v):
        if isinstance(key, str) and key.startswith('i') and key[1:].isdigit():
            s = n.inputs[int(key[1:])]
        else:
            s = n.inputs[key.replace('_', ' ') if key.replace('_', ' ') in n.inputs else key]
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        else:
            if isinstance(v, str):
                v = rgba(v)
            try:
                s.default_value = v
            except (TypeError, ValueError):
                s.default_value = (*v, 1.0) if len(v) == 3 else v[:3]

    def math(self, op, a, b=0.0, c=None, clamp=False):
        kw = dict(i0=a, i1=b)
        if c is not None:
            kw['i2'] = c
        return self('Math', _set=dict(operation=op, use_clamp=clamp), **kw)

    def mix(self, a, b, f, mode='MIX'):
        n = self.t.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        n.blend_type = mode
        n.clamp_result = False
        self.put(n, 'i0', f)
        self.put(n, 'i6', a)
        self.put(n, 'i7', b)
        return n.outputs[2]

    def ramp(self, x, stops, interp='LINEAR'):
        n = self.t.nodes.new('ShaderNodeValToRGB')
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (pos, c) in zip(e, stops):
            el.position = pos
            el.color = rgba(c) if isinstance(c, str) else ((c, c, c, 1) if np.isscalar(c) else (*c, 1)[:4])
        n.color_ramp.interpolation = interp
        self.put(n, 'i0', x)
        return n.outputs[0]

    def attr(self, name, out='Color'):
        n = self.t.nodes.new('ShaderNodeAttribute')
        n.attribute_name = name
        return n.outputs[out]

    def bump(self, height, strength=.3, distance=.02, normal=None):
        kw = dict(Strength=strength, Distance=distance, Height=height)
        if normal is not None:
            kw['Normal'] = normal
        return self('Bump', **kw)


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    n = Nodes(t)
    out = t.nodes.new('ShaderNodeOutputMaterial')
    return m, n, out


def surface(n, out, shader):
    n.t.links.new(shader, out.inputs['Surface'])


def sky(stops, strength=1.0):
    """World light by direction: stops = [(height -1..1, colour), ...]"""
    s = bpy.context.scene
    w = bpy.data.worlds.new('sky')
    s.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    n = Nodes(t)
    c = n('TexCoord', _out=None).outputs['Generated']
    z = n('SeparateXYZ', _out=None, i0=c).outputs[2]
    r = n.ramp(n.math('MULTIPLY_ADD', z, .5, .5), [((h + 1) / 2, col) for h, col in stops])
    o = t.nodes.new('ShaderNodeOutputWorld')
    t.links.new(n('Background', Color=r, Strength=strength), o.inputs['Surface'])
    return w


def unseen(ob):
    """Takes part in the light, not in the picture."""
    ob.visible_camera = False
    return ob
