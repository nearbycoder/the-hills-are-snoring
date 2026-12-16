"""The list of props: name, size in tiles, camera pitch and how the object sits in its frame."""

PROPS = {}


class Prop:
    def __init__(self, name, w, h, fn, group, pitch=8, fit=True, margin=3, anchor="bottom", bottom=0.0, foot=0.0, pivot=None,
                 tiles=(False, False), spp=160, light=None, tone=None, args=(), note=None, loop=None, dust=0.0):
        self.name, self.w, self.h, self.fn, self.group = name, w, h, fn, group
        self.pitch, self.fit, self.margin, self.anchor, self.bottom = pitch, fit, margin, anchor, bottom
        self.foot, self.pivot, self.tiles, self.spp = foot, pivot, tiles, spp
        self.loop, self.dust = loop, dust
        self.light, self.tone, self.args, self.note = light or {}, tone or {}, args, note or {}
        self.px = (int(round(w * 128)), int(round(h * 128)))


def prop(name, w, h, group="play", **kw):
    """Decorator. w, h in tiles. One function can serve several names through args=(...)."""
    def deco(fn):
        PROPS[name] = Prop(name, w, h, fn, group, **kw)
        return fn
    return deco
