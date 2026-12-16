"""Puts the photographed pieces and real type on top of a frame of the game (needs Pillow, numpy, scipy, fontTools).

Everything works in pixels of the finished picture, y down. A sprite is placed by its origin (parts.json), `k` is the number of
pixels per tile: 54 on a 1080p screen.
"""
import json
import math
import os

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
WORK = os.path.join(REPO, ".work", "ui", "kit")
PARTS = os.path.join(WORK, "parts")
PLATES = os.path.join(REPO, ".work", "ui", "plates")
FONTS = os.path.join(REPO, "game", "Assets", "Fonts")
PPT = 128
SHADOW = (0.055, 0.030, 0.130)      # shadows are plum, never black


def col(h):
    return np.array([int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)])


CREAM, INK, GOLD, PINK, MINT, NIGHT = col("#FFF2D8"), col("#231B4A"), col("#FFC65A"), col("#FF4D88"), col("#6FEABF"), col("#2B2463")


# ------------------------------------------------------------------------------------------------ type

class Face:
    """A font with its kerning (Pillow alone would ignore it)."""
    cache = {}

    def __init__(self, file):
        self.path = os.path.join(FONTS, file)
        self.tt = TTFont(self.path)
        self.cmap, self.gs, self.em = self.tt.getBestCmap(), self.tt.getGlyphSet(), self.tt["head"].unitsPerEm
        self.pairs = []
        gpos = self.tt["GPOS"].table if "GPOS" in self.tt else None
        if gpos:
            want = {i for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "kern" for i in f.Feature.LookupListIndex}
            for i in sorted(want):
                for st in gpos.LookupList.Lookup[i].SubTable:
                    st = getattr(st, "ExtSubTable", st)
                    if st.LookupType == 2:
                        self.pairs.append((st, set(st.Coverage.glyphs)))
        self.k = {}

    def kern(self, a, b):
        key = (a, b)
        if key not in self.k:
            self.k[key] = 0
            for st, cov in self.pairs:
                if a not in cov:
                    continue
                if st.Format == 1:
                    rec = [r for r in st.PairSet[st.Coverage.glyphs.index(a)].PairValueRecord if r.SecondGlyph == b]
                    if rec:
                        self.k[key] = getattr(rec[0].Value1, "XAdvance", 0) or 0
                        break
                else:
                    v = st.Class1Record[st.ClassDef1.classDefs.get(a, 0)].Class2Record[st.ClassDef2.classDefs.get(b, 0)].Value1
                    self.k[key] = (getattr(v, "XAdvance", 0) or 0) if v else 0
                    break
        return self.k[key]

    def layout(self, s, size, track=0.0):
        """[(character, x)], width; in pixels."""
        out, x, prev = [], 0.0, None
        for ch in s:
            g = self.cmap.get(ord(ch))
            if g is None:
                raise ValueError(f"{os.path.basename(self.path)} has no {ch!r}")
            if prev:
                x += self.kern(prev, g) * size / self.em
            out.append((ch, x))
            x += self.gs[g].width * size / self.em + track * size
            prev = g
        return out, x - (track * size if s else 0)

    def mask(self, s, size, track=0.0, ss=4):
        """Coverage 0..1, x of the pen start and y of the baseline inside the picture, width of the line."""
        lay, w = self.layout(s, size, track)
        pad = int(size * 0.45) + 4
        W, H = int(math.ceil(w)) + 2 * pad, int(math.ceil(size * 1.5)) + 2 * pad
        f = Face.cache.setdefault((self.path, round(size * ss, 3)), ImageFont.truetype(self.path, size * ss, layout_engine=ImageFont.Layout.BASIC))
        im = Image.new("L", (W * ss, H * ss), 0)
        d = ImageDraw.Draw(im)
        base = pad + size * 1.08
        for ch, x in lay:
            if ch != " ":
                d.text(((pad + x) * ss, base * ss), ch, fill=255, font=f, anchor="ls")
        a = np.asarray(im, np.float32).reshape(H, ss, W, ss).mean((1, 3)) / 255
        return a, pad, base, w


BLACK = Face("Nunito-Black.ttf")


# ------------------------------------------------------------------------------------------------ sprites

META = {}


def meta(name):
    p = os.path.join(PARTS, "parts.json")
    if META.get("_t") != os.path.getmtime(p):
        META.clear()
        META.update(json.load(open(p)))
        META["_t"] = os.path.getmtime(p)
    if name not in META:
        print("MISSING", name)
        return {"px": [128, 128], "tiles": [1.0, 1.0], "origin": [0.5, 0.5], "adv": 1.0}
    return META[name]


SPR = {}


def sprite(name):
    """Premultiplied float picture."""
    p = os.path.join(PARTS, name + ".png")
    if not os.path.exists(p):
        return np.zeros((128, 128, 4), np.float32)
    t = os.path.getmtime(p)
    if name not in SPR or SPR[name][0] != t:
        a = np.asarray(Image.open(p).convert("RGBA"), np.float32) / 255
        a = a.copy()
        a[..., :3] *= a[..., 3:]
        SPR[name] = (t, a)
    return SPR[name][1]


def fit(a, w, h):
    """Best reduction or enlargement to w x h."""
    if a.shape[1] == w and a.shape[0] == h:
        return a
    return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((w, h), Image.Resampling.LANCZOS if a.shape[1] > w else Image.Resampling.BICUBIC)) for i in range(a.shape[2])], -1)


def turn(a, deg, cx, cy):
    """Turns a picture round (cx, cy); returns the larger picture and the new place of that point. deg > 0 is counter-clockwise."""
    h, w = a.shape[:2]
    r = int(math.ceil(max(math.hypot(x - cx, y - cy) for x in (0, w) for y in (0, h)))) + 2
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = (c, -s, cx - c * r + s * r, s, c, cy - s * r - c * r)
    return np.stack([np.asarray(Image.fromarray(a[..., i]).transform((2 * r, 2 * r), Image.Transform.AFFINE, m, Image.Resampling.BICUBIC)) for i in range(a.shape[2])], -1), r, r


class Canvas:
    def __init__(self, src, size=None, box=None):
        im = Image.open(src).convert("RGB") if isinstance(src, str) else src
        if box:
            im = im.crop(box)
        if size and im.size != size:
            im = im.resize(size, Image.Resampling.LANCZOS)
        self.a = np.asarray(im, np.float32) / 255
        self.a = self.a.copy()
        self.h, self.w = self.a.shape[:2]

    # -------------------------------------------------------------------------------- low level
    def _over(self, p, x, y):
        """p: premultiplied picture whose upper left corner goes to (x, y)."""
        h, w = p.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.w, x + w), min(self.h, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        q = p[y0 - y:y1 - y, x0 - x:x1 - x]
        t = self.a[y0:y1, x0:x1]
        self.a[y0:y1, x0:x1] = q[..., :3] + t * (1 - np.clip(q[..., 3:], 0, 1))

    def _shadow(self, al, x, y, sh):
        dx, dy, blur, op = sh[:4]
        c = np.array(sh[4] if len(sh) > 4 else SHADOW)
        p = int(blur * 3) + 2
        m = gaussian_filter(np.pad(al, p), blur) * op
        self._over(np.concatenate([m[..., None] * c, m[..., None]], -1), int(round(x - p + dx)), int(round(y - p + dy)))

    # -------------------------------------------------------------------------------- pieces
    def put(self, name, x, y, k=54.0, rot=0.0, sx=1.0, sy=1.0, flip=False, tint=None, alpha=1.0, shadow=None, light=1.0, sat=1.0, clip=None, gamma=1.0, only_shadow=False):
        """Sprite with its origin at (x, y). flip mirrors it, clip(X, Y) -> 0..1 cuts it, tint multiplies."""
        a = sprite(name) if isinstance(name, str) else name[0]
        m = meta(name) if isinstance(name, str) else name[1]
        ox, oy = m["origin"][0] * a.shape[1], (1 - m["origin"][1]) * a.shape[0]
        if flip:
            a, ox = a[:, ::-1], a.shape[1] - ox
        ppt = m["px"][0] / m["tiles"][0]
        fx, fy = k / ppt * sx, k / ppt * sy
        if rot:
            if abs(fx / fy - 1) > 1e-3:
                w, h = max(1, round(a.shape[1] * sx)), max(1, round(a.shape[0] * sy))
                a = fit(a, w, h)
                ox, oy, fx, fy = ox * sx, oy * sy, k / ppt, k / ppt
            a, ox, oy = turn(a, rot, ox, oy)
        w, h = max(1, int(round(a.shape[1] * fx))), max(1, int(round(a.shape[0] * fy)))
        p = np.clip(fit(a, w, h), 0, 1)
        X, Y = int(round(x - ox * w / a.shape[1])), int(round(y - oy * h / a.shape[0]))
        if clip is not None:
            gy, gx = np.mgrid[Y:Y + h, X:X + w]
            p = p * clip(gx, gy)[..., None]
        if shadow:
            self._shadow(p[..., 3] * alpha, X, Y, shadow)
        if only_shadow:
            return
        rgb = p[..., :3]
        if sat != 1 or gamma != 1:
            al = np.maximum(p[..., 3:], 1e-4)
            c = np.clip(rgb / al, 0, 1) ** gamma
            g = (c @ np.array([0.30, 0.59, 0.11]))[..., None]
            rgb = np.clip(g + (c - g) * sat, 0, 1) * p[..., 3:]
        if tint is not None:
            rgb = rgb * np.asarray(tint)
        rgb = np.minimum(rgb * light, p[..., 3:])
        self._over(np.concatenate([rgb, p[..., 3:]], -1) * alpha, X, Y)

    def text(self, x, y, s, face=BLACK, size=28, color=CREAM, anchor="m", track=0.0, rot=0.0, shadow=None, alpha=1.0, stitched=0.0, seed=0):
        """Text with its baseline at y. anchor l, m or r. stitched: how much the weave of the cloth shows in the letters."""
        a, px, py, w = face.mask(s, size, track)
        ox = px + {"l": 0, "m": w / 2, "r": w}[anchor]
        a = a[..., None]
        if rot:
            a, ox, py = turn(a, rot, ox, py)
        fx, fy = x - ox, y - py
        X, Y = int(math.floor(fx)), int(math.floor(fy))
        # place it to a fraction of a pixel, so that rows of text line up exactly
        rx, ry = fx - X, fy - Y
        a = np.pad(a[..., 0], ((0, 1), (0, 1)))
        a = a * (1 - rx) + np.roll(a, 1, 1) * rx
        a = a * (1 - ry) + np.roll(a, 1, 0) * ry
        a = np.clip(a, 0, 1)
        if shadow:
            self._shadow(a * alpha, X, Y, shadow)
        c = np.broadcast_to(np.asarray(color, np.float32), a.shape + (3,)).copy()
        if stitched:
            rng = np.random.default_rng(seed)
            n = gaussian_filter(rng.normal(size=a.shape), (0.55, 1.3))
            c = c * (1 - stitched * np.clip(0.5 + n * 1.6, 0, 1))[..., None]
        self._over(np.concatenate([c * a[..., None], a[..., None]], -1) * alpha, X, Y)
        return w

    def glow(self, x, y, r, color, strength=0.5, power=2.0, sy=1.0):
        """Soft light, added like a lamp in the haze (screen)."""
        x0, y0, x1, y1 = (int(v) for v in (max(0, x - r), max(0, y - r * sy), min(self.w, x + r), min(self.h, y + r * sy)))
        if x0 >= x1 or y0 >= y1:
            return
        Y, X = np.mgrid[y0:y1, x0:x1]
        d = np.clip(1 - np.hypot((X - x) / r, (Y - y) / (r * sy)), 0, 1)
        m = (d * d * (3 - 2 * d)) ** (power / 2) * strength
        t = self.a[y0:y1, x0:x1]
        self.a[y0:y1, x0:x1] = 1 - (1 - t) * (1 - m[..., None] * np.asarray(color))

    def shade(self, x, y, rx, ry, strength=0.45):
        """Soft contact shadow on the ground."""
        x0, y0, x1, y1 = (int(v) for v in (max(0, x - rx * 1.5), max(0, y - ry * 1.5), min(self.w, x + rx * 1.5), min(self.h, y + ry * 1.5)))
        Y, X = np.mgrid[y0:y1, x0:x1]
        d = np.clip(1.25 - np.hypot((X - x) / rx, (Y - y) / ry), 0, 1)
        m = (d * d * (3 - 2 * d) * strength)[..., None]
        self.a[y0:y1, x0:x1] = self.a[y0:y1, x0:x1] * (1 - m) + np.array(SHADOW) * m

    def save(self, path):
        Image.fromarray((np.clip(self.a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
        print(path, self.w, "x", self.h)
