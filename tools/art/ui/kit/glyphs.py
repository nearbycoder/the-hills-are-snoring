"""Takes the outlines of the letters we model out of the game's own fonts (needs fontTools):

    python glyphs.py        -> glyphs.json next to this file

Everything in Blender that is a letter comes from here, so modelled lettering is always the real typeface.
Units: em = 1, y up. Every glyph: advance, closed contours (outer ones and holes, told apart by even-odd filling).
"""
import json
import os

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FONTS = [os.path.join(REPO, "game", "Assets", "Fonts"), os.path.join(REPO, "tools", "fonts")]      # the second one: only for the badges U, I and B
WANT = {
    "capra": ("Caprasimo-Regular.ttf", "0123456789.,:+–×KMBTQaiSxpOcNoDUVGdIBRn!¡?/%szeg"),
    "puff": ("Baloo2-ExtraBold.ttf", "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,:+–×/-!¡?’aiexpcosgz"),
    "nunito": ("Nunito-Black.ttf", "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+−.!z"),
}


class Flat(BasePen):
    """Straightens curves into short lines."""

    def __init__(self, gs, n=14):
        super().__init__(gs)
        self.n, self.out, self.cur = n, [], []

    def _moveTo(self, p): self.cur = [p]
    def _lineTo(self, p): self.cur.append(p)

    def _curveToOne(self, a, b, c):
        p = self.cur[-1]
        for i in range(1, self.n + 1):
            t = i / self.n
            u = 1 - t
            self.cur.append(tuple(u ** 3 * p[k] + 3 * u * u * t * a[k] + 3 * u * t * t * b[k] + t ** 3 * c[k] for k in (0, 1)))

    def _qCurveToOne(self, a, c):
        p = self.cur[-1]
        for i in range(1, self.n + 1):
            t = i / self.n
            u = 1 - t
            self.cur.append(tuple(u * u * p[k] + 2 * u * t * a[k] + t * t * c[k] for k in (0, 1)))

    def _closePath(self):
        c = self.cur
        if len(c) > 2:
            if abs(c[0][0] - c[-1][0]) + abs(c[0][1] - c[-1][1]) < 1e-6:
                c = c[:-1]
            self.out.append(c)
        self.cur = []

    _endPath = _closePath


def main():
    res = {}
    for key, (fn, chars) in WANT.items():
        f = TTFont(next(q for q in (os.path.join(d, fn) for d in FONTS) if os.path.exists(q)))
        gs, cmap, em = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
        os2 = f["OS/2"]
        d = {"cap": getattr(os2, "sCapHeight", 0) / em, "x": getattr(os2, "sxHeight", 0) / em, "glyphs": {}}
        for ch in dict.fromkeys(chars):
            if ord(ch) not in cmap:
                print("no", key, repr(ch))
                continue
            g = gs[cmap[ord(ch)]]
            pen = Flat(gs)
            g.draw(pen)
            d["glyphs"][ch] = {"adv": g.width / em, "c": [[[round(x / em, 5), round(y / em, 5)] for x, y in c] for c in pen.out]}
        res[key] = d
        print(key, "cap", d["cap"], len(d["glyphs"]), "glyphs")
    json.dump(res, open(os.path.join(HERE, "glyphs.json"), "w"), separators=(",", ":"))


main()
