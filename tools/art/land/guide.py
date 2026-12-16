"""Map for placing things: draws the plan coordinates over a raw render. python guide.py mid -> .work/art/land/guide_mid.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exr
from layers import LAYERS
from peek import tone
from quilt import WORK, CACHE

name = sys.argv[1]
L = LAYERS[name]
d = exr.read(os.path.join(CACHE, f"{name}_numb.exr"))
c = exr.combined(d)
x, y = exr.channel(d, "Position.X"), exr.channel(d, "Position.Y")
a = c[..., 3]
im = tone(c[..., :3] * 1.6) * .8 + .1
k = 1 if c.shape[1] > 1500 else 2
im, x, y, a = (np.kron(v, np.ones((k, k) + (1,) * (v.ndim - 2))) for v in (im, x, y, a))
step = L.get("guide", 1.)
line = (np.floor(y / step) != np.floor(np.roll(y, 1, 0) / step)) & (a > .9) & (np.abs(y - np.roll(y, 1, 0)) < step)
im[line] = (1, 1, .3)
im = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))
dr = ImageDraw.Draw(im)
h, w = a.shape
W = L["W"]
for q in np.arange(0, W + .1, step * 2):
    i = int(np.argmin(np.abs(x[-1] - q)))
    dr.line([(i, 0), (i, h)], fill=(120, 255, 255))
    dr.text((i + 2, 2), f"{q:g}", fill=(255, 255, 255))
    col = y[:, min(i + 4, w - 1)]
    for yy in np.arange(np.floor(L["y0"]), L["y1"], step):
        j = np.nonzero((np.floor(col / step) == np.floor(yy / step)) & (a[:, min(i + 4, w - 1)] > .9))[0]
        if len(j) > 12:
            dr.text((i + 2, j[-1] - 11), f"{yy:g}", fill=(255, 160, 120))
im.save(os.path.join(WORK, f"guide_{name}.png"))
print(im.size)
