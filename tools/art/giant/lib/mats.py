"""Materials. Everything is cloth, wool, thread or matte clay."""
import bpy
import numpy as np
from .look import material, surface, lin, rgba


def image(name, A, colour=True):
    """(nx, ny, 3 or 4) linear float array to a Blender image; x to the right, y up."""
    A = np.asarray(A, np.float32)
    if A.ndim == 2:
        A = np.repeat(A[..., None], 3, -1)
    if A.shape[2] == 3:
        A = np.concatenate([A, np.ones(A.shape[:2] + (1,), np.float32)], 2)
    im = bpy.data.images.new(name, A.shape[0], A.shape[1], alpha=True, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(A.transpose(1, 0, 2).ravel())
    im.update()
    im.pack()
    return im


def cotton(name, albedo, info=None, glow=None, glow_strength=0.0, rough=.92, sheen=.25, bump=.5, nap=.5, grain=34.0, snow=None):
    """Printed cotton. albedo: image or colour. info: image with R = fine height, G = open (1) to seam (0), B = seam light."""
    m, n, out = material(name)
    uv = n('UVMap')
    if isinstance(albedo, bpy.types.Image):
        col = n('TexImage', _set=dict(image=albedo, interpolation='Cubic'), Vector=uv)
    else:
        col = n('RGB')
        col.node.outputs[0].default_value = rgba(albedo)
    kw = dict(Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.5, Specular_IOR_Level=.2)
    if nap:                                                   # brushed threads
        P = n('NewGeometry', _out=None).outputs['Position']
        fine = n('TexNoise', Vector=P, Scale=grain, Detail=3.0, Roughness=.7)
        col = n.mix(col, n.mix(col, (0, 0, 0, 1), .30), n.ramp(fine, [(.36, nap), (.62, 0.0)]))
        kw['Normal'] = n.bump(fine, .25 * nap, .04 * 34 / grain)
    if info is not None:
        t = n('TexImage', _out=None, _set=dict(image=info, interpolation='Cubic'), Vector=uv)
        sep = n('SeparateColor', _out=None, i0=t.outputs[0])
        col = n.mix((0, 0, 0, 1), col, sep.outputs[1])
        if snow is not None:                                  # vertex attribute Snow: 1 = covered
            col = n.mix(col, rgba(snow), n.attr('Snow', 'Fac'))
        kw['Normal'] = n.bump(sep.outputs[0], bump, .05, kw.get('Normal'))
        if glow is not None:
            kw['Emission_Color'] = rgba(glow)
            kw['Emission_Strength'] = n.math('MULTIPLY', sep.outputs[2], glow_strength)
    surface(n, out, n('BsdfPrincipled', Base_Color=col, **kw))
    return m


def skin(name, sss=.35, scale=.35, radius=(1, .42, .25), sheen=.3, sheen_tint='#FFD9C0', rough=.72, grain=1.0, spec=.25, size=1.0):
    """Matte clay with a felted bloom. Colour comes from the vertex attribute Col."""
    m, n, out = material(name)
    P = n('NewGeometry', _out=None).outputs['Position']
    fine = n('TexNoise', Vector=P, Scale=26.0 * size, Detail=4.0, Roughness=.65)
    lump = n('TexNoise', Vector=P, Scale=1.6 * size, Detail=1.0)
    h = n.math('ADD', n.math('MULTIPLY', fine, .035 * grain), n.math('MULTIPLY', lump, .03 * grain))
    surface(n, out, n('BsdfPrincipled', Base_Color=n.attr('Col'), Roughness=rough, Subsurface_Weight=sss, Subsurface_Radius=radius,
                      Subsurface_Scale=scale, Sheen_Weight=sheen, Sheen_Roughness=.45, Sheen_Tint=sheen_tint, Specular_IOR_Level=spec,
                      Normal=n.bump(h, .55, 1.0)))
    return m


def wool(name, colour=None, rough=.95, sheen=.5, sss=0.0, grain=30.0, tint=None, strength=.5, dirt=.45, glow=0.0):
    """Yarn and felt. colour None: use the vertex attribute Col."""
    m, n, out = material(name)
    P = n('NewGeometry', _out=None).outputs['Position']
    fine = n('TexNoise', Vector=P, Scale=grain, Detail=3.0, Roughness=.7)
    c = n.attr('Col') if colour is None else rgba(colour)
    c = n.mix(c, n.mix(c, (0, 0, 0, 1), dirt), n.ramp(fine, [(.40, 1.0), (.62, 0.0)]))
    kw = dict(Base_Color=c, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Specular_IOR_Level=.15, Normal=n.bump(fine, strength, .05 * 30 / grain))
    if tint:
        kw['Sheen_Tint'] = tint
    if glow:
        kw['Emission_Color'], kw['Emission_Strength'] = c, glow
    if sss:
        kw.update(Subsurface_Weight=sss, Subsurface_Scale=.1)
    surface(n, out, n('BsdfPrincipled', **kw))
    return m


def fibre(name, colour=None, rough=.8, emission=None):
    """For hair curves: soft diffuse fibres that also let light through."""
    m, n, out = material(name)
    c = n.attr('Col') if colour is None else rgba(colour)
    d = n('BsdfDiffuse', Color=c, Roughness=rough)
    t = n('BsdfTranslucent', Color=c)
    surface(n, out, n('MixShader', i0=.45, i1=d, i2=t))
    return m
