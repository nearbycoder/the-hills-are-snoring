"""Shows a piece of a finished picture over a mid tone: python crop.py <name> <x0> <y0> <x1> <y1> [scale] [#background] -> .work/art/land/crop.png"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quilt import WORK, ROOT

name = sys.argv[1]
x0, y0, x1, y1 = map(int, sys.argv[2:6])
k = float(sys.argv[6]) if len(sys.argv) > 6 else 1.
bg = (sys.argv[7] if len(sys.argv) > 7 else "#7A6BA0").lstrip("#")
where = [os.path.join(ROOT, ".work/art/full/land", name + ".png"), os.path.join(WORK, "draft", name + ".png")]
im = Image.open(max((p for p in where if os.path.exists(p)), key=os.path.getmtime)).convert("RGBA")
a = np.asarray(im, float)
w = a.shape[1]
a = a[y0:y1, np.arange(x0, x1) % w]
c = a[..., :3] * a[..., 3:] / 255 + np.array([int(bg[i:i + 2], 16) for i in (0, 2, 4)]) * (1 - a[..., 3:] / 255)
im = Image.fromarray(c.round().astype(np.uint8))
im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(os.path.join(WORK, "crop.png"))
