"""The shared photo studio: scene, light, camera, render. One Blender unit = one tile.

The camera is orthographic and looks along +Y (right = +X, up = +Z), tilted down by `pitch` degrees.
All props are lit by the same painted environment ("dusk in a sewing room") plus one soft low sun from the upper right.
front=0..1 turns that light a little towards the camera, for flat things that face us (zips, patches, tags).
"""
import math
import os
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(REPO, ".work", "art", "props")
RAW = os.path.join(WORK, "raw")
PPT = 128  # final pixels per tile
SS = 2     # we render this many times larger and reduce afterwards
GPU = True


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    if GPU:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != "CPU"
        cy.device = "GPU"
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_prefilter = "ACCURATE"
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.max_bounces = 10
    cy.diffuse_bounces = 5
    cy.glossy_bounces = 5
    cy.transmission_bounces = 10
    cy.transparent_max_bounces = 16
    cy.sample_clamp_indirect = 6
    cy.sample_clamp_direct = 0
    cy.blur_glossy = 0.5
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.01
    cy.pixel_filter_type = "BLACKMAN_HARRIS"
    cy.filter_width = 1.5
    sc.render.film_transparent = True
    sc.render.use_persistent_data = False
    sc.view_settings.view_transform = "Raw"
    sc.display_settings.display_device = "sRGB"
    return sc


# ------------------------------------------------------------------------------------------------ light

def _norm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


KEY_DIR = _norm((0.80, -0.56, 0.78))


def _key_dir(front=0.0):
    return _norm(KEY_DIR * (1 - front) + _norm((0.50, -0.92, 0.78)) * front)


def _env_pixels(gloss, front=0.0, table=0.42, w=1024, h=512):
    """Paint the surroundings as an equirectangular picture (linear light). There are two versions: the one that
    reflections see (gloss) has much brighter lamps than the one that lights the matt surfaces; that gives enamel and
    steel their sparkle without burning out the cloth.

    Below the horizon everything is mirrored and darker (`table`), like a polished table: only reflections see that part,
    because the invisible ground catches all other rays."""
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    phi = (0.5 - U) * 2 * np.pi
    th = (1 - V) * np.pi
    D = np.stack([np.sin(th) * np.cos(phi), np.sin(th) * np.sin(phi), np.cos(th)], -1)
    below = D[..., 2] < 0
    D[..., 2] = np.abs(D[..., 2])

    def ss(a, b, x):
        t = np.clip((x - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    def box(direction, halfw, halfh, soft, bars=0.0):
        """Soft rectangular light, half sizes as tangents; bars: window with a cross in it."""
        d = _norm(direction)
        r = _norm(np.cross(d, (0, 0, 1)))
        up = np.cross(r, d)
        p = D @ d
        pp = np.where(p > 1e-3, p, 1e-3)
        x = np.abs(D @ r) / pp
        y = np.abs(D @ up) / pp
        m = (1 - ss(halfw - soft, halfw + soft, x)) * (1 - ss(halfh - soft, halfh + soft, y))
        if bars:
            m = m * ss(bars * 0.6, bars * 1.4, x) * ss(bars * 0.6, bars * 1.4, y)
        return np.where(p > 0.02, m, 0)[..., None]

    z = D[..., 2]
    key = _key_dir(front)
    col = np.zeros(D.shape)
    # evening sky: cool above and from the left, a warm band low on the right
    sky_top = np.array([0.18, 0.25, 0.52])
    sky_hor = np.array([0.17, 0.16, 0.30])
    k = ss(0.0, 0.85, z)[..., None]
    sky = sky_hor * (1 - k) + sky_top * k
    sky = sky * (0.60 + 0.55 * ss(-0.9, 0.9, -D[..., 0]))[..., None]
    warm = (ss(-0.1, 1.0, D[..., 0]) * np.exp(-((z - 0.10) / 0.30) ** 2))[..., None]
    col += sky + warm * np.array([0.75, 0.38, 0.22]) * 0.75
    # the room behind the camera is dark, so that metal and enamel get contrast
    room = ss(0.30, 0.95, -D[..., 1])[..., None] * (1 - ss(0.35, 0.85, z))[..., None]
    col *= 1 - 0.70 * room * (1 - front)
    if front:
        # a pale wall behind the camera for things that show us their flat side
        col += room * front * (0.25 + 1.5 * z[..., None]) * np.array([0.80, 0.80, 0.95]) * (0.9 if gloss else 0.5)
    # the window, upper right, warm; its reflection in the table is only a soft glow
    win = box(key, 0.52, 0.46, 0.05, bars=0.035) * (9.5 if gloss else 1.1)
    glow = box((0.80, -0.56, 0.45), 0.34, 0.75, 0.28) * 2.6
    col += np.where(below[..., None], glow, win) * np.array([1.0, 0.86, 0.68])
    # tall cool strip on the left
    col += box((-0.84, -0.46, 0.30), 0.17, 0.95, 0.06) * np.array([0.62, 0.78, 1.0]) * (3.2 if gloss else 0.55)
    # soft overhead scoop, slightly cool
    col += box((-0.25, -0.10, 1.0), 0.55, 0.55, 0.30) * np.array([0.78, 0.87, 1.0]) * (1.1 if gloss else 0.45)
    # last sunlight from behind on the right: the warm rim
    col += box((0.80, 0.62, 0.25), 0.22, 0.65, 0.10) * np.array([1.0, 0.64, 0.38]) * (7.0 if gloss else 4.0)
    # a faint cool rim from behind on the left
    col += box((-0.85, 0.55, 0.30), 0.16, 0.6, 0.08) * np.array([0.55, 0.70, 1.0]) * (2.6 if gloss else 1.4)
    col = np.where(below[..., None], col * table + np.array([0.030, 0.022, 0.045]), col)
    out = np.ones((h, w, 4), np.float32)
    out[..., :3] = col
    return out


def light(key=1.0, fill=1.0, front=0.0, sun_angle=8.0, table=0.42, ground=True, ground_z=0.0, ground_col=(0.30, 0.24, 0.38)):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("dusk")
    sc.world = w
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    sock = [i for i in mix.inputs if i.enabled]
    lp = nt.nodes.new("ShaderNodeLightPath")
    nt.links.new(lp.outputs["Is Diffuse Ray"], sock[0])
    for i, gloss in ((1, True), (2, False)):
        px = _env_pixels(gloss, front, table)
        img = bpy.data.images.new("dusk_%d" % gloss, px.shape[1], px.shape[0], float_buffer=True, alpha=False, is_data=True)
        img.pixels.foreach_set(px.ravel())
        img.update()
        img.pack()
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = img
        nt.links.new(env.outputs["Color"], sock[i])
    bg.inputs["Strength"].default_value = fill
    nt.links.new([o for o in mix.outputs if o.enabled][0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    w.cycles.sampling_method = "NONE"       # needed, or the two versions would be mixed up

    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = 2.4 * key
    ld.color = (1.0, 0.85, 0.66)
    ld.angle = math.radians(sun_angle)
    lo = bpy.data.objects.new("sun", ld)
    lo.rotation_mode = "QUATERNION"
    import mathutils
    lo.rotation_quaternion = mathutils.Vector(_key_dir(front)).to_track_quat("Z", "Y")
    lo.visible_glossy = False       # the window already gives the highlight
    sc.collection.objects.link(lo)

    if ground:
        me = bpy.data.meshes.new("ground")
        s = 60.0
        me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        go = bpy.data.objects.new("ground", me)
        go.location.z = ground_z
        m = bpy.data.materials.new("ground")
        n = m.node_tree.nodes
        n.clear()
        o = n.new("ShaderNodeOutputMaterial")
        d = n.new("ShaderNodeBsdfDiffuse")
        d.inputs["Color"].default_value = (*ground_col, 1)
        m.node_tree.links.new(d.outputs[0], o.inputs[0])
        me.materials.append(m)
        go.visible_camera = False
        go.visible_glossy = False
        go.visible_transmission = False
        go["no_fit"] = 1
        sc.collection.objects.link(go)
        return go


# ------------------------------------------------------------------------------------------------ camera

def _axes(pitch):
    p = math.radians(pitch)
    f = np.array([0, math.cos(p), -math.sin(p)])
    up = np.array([0, math.sin(p), math.cos(p)])
    return f, up


def project(P, pitch):
    """World points -> (u, v) in tiles on the picture plane."""
    P = np.asarray(P, float).reshape(-1, 3)
    _, up = _axes(pitch)
    return np.stack([P[:, 0], P @ up], -1)


def bounds(pitch, skip=()):
    """Projected bounding box of everything the camera can see (uv in tiles)."""
    dg = bpy.context.evaluated_depsgraph_get()
    lo = np.array([1e9, 1e9])
    hi = -lo
    for o in bpy.context.scene.objects:
        if o.type not in ("MESH", "CURVES", "CURVE") or "no_fit" in o or o.hide_render or o.name in skip:
            continue
        ev = o.evaluated_get(dg)
        mw = np.array(ev.matrix_world)
        if o.type == "CURVES":
            n = len(ev.data.position_data)
            co = np.empty(n * 3, np.float32)
            ev.data.position_data.foreach_get("vector", co)
        else:
            me = ev.to_mesh() if o.type == "CURVE" else ev.data
            n = len(me.vertices)
            co = np.empty(n * 3, np.float32)
            me.vertices.foreach_get("co", co)
        if n == 0:
            continue
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        uv = project(co, pitch)
        lo = np.minimum(lo, uv.min(0))
        hi = np.maximum(hi, uv.max(0))
    return lo, hi


def camera(w_px, h_px, pitch, left, bottom, scale=1.0):
    """Frame = [left, left + w] x [bottom, bottom + h] on the picture plane, in tiles; `scale` tiles per final tile."""
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.sensor_fit = "HORIZONTAL"
    w = w_px / PPT * scale
    h = h_px / PPT * scale
    cam.ortho_scale = w
    cam.clip_start = 0.1
    cam.clip_end = 300
    ob = bpy.data.objects.new("cam", cam)
    f, up = _axes(pitch)
    c = np.array([1.0, 0, 0]) * (left + w / 2) + up * (bottom + h / 2) - f * 60
    ob.location = c
    ob.rotation_euler = (math.radians(90 - pitch), 0, 0)
    sc.collection.objects.link(ob)
    sc.camera = ob
    return ob


def render(name, w_px, h_px, samples=128, quality=1.0, seed=1, glass=False):
    """Renders to RAW/<name>.npy: float16, linear, premultiplied, top row first."""
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x = w_px * SS
    r.resolution_y = h_px * SS
    r.resolution_percentage = int(round(100 * quality))
    sc.cycles.samples = samples
    sc.cycles.film_transparent_glass = glass
    sc.cycles.film_transparent_roughness = 0.1
    sc.cycles.seed = seed
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "32"
    r.image_settings.exr_codec = "ZIP"
    os.makedirs(RAW, exist_ok=True)
    tmp = os.path.join(RAW, name + ".exr")
    r.filepath = tmp
    t = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t
    import OpenImageIO as oiio
    b = oiio.ImageBuf(tmp)
    a = b.get_pixels(oiio.FLOAT)
    a = np.asarray(a, np.float32)
    if a.shape[-1] == 3:
        a = np.concatenate([a, np.ones(a.shape[:2] + (1,), np.float32)], -1)
    a[..., :3] = np.minimum(np.nan_to_num(a[..., :3]), 500)
    np.save(os.path.join(RAW, name + ".npy"), a.astype(np.float16))
    os.remove(tmp)
    print(f"RENDER {name} {a.shape[1]}x{a.shape[0]} {samples}spp {dt:.1f}s", flush=True)
    return a
