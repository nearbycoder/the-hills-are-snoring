"""Finishes single pictures: tone, alpha, colour bleed, size check.

    python sprites.py clock_moon clock_bells ...      cache/<name>.exr -> Art/land/<name>.png"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exr, finish
from layers import SPRITES
from quilt import CACHE


def sprite(name):
    g = SPRITES.get(name) or SPRITES.get(name.split("_")[0], {})
    c = exr.combined(exr.read(os.path.join(CACHE, name + ".exr"))).astype(np.float64)
    a = np.clip(c[..., 3], 0, 1)
    rgb = finish.grade(c[..., :3] / np.maximum(a, 1e-4)[..., None], g)
    rgb = finish.srgb(rgb)
    if g.get("halo"):  # a breath of light round the moon
        col, radius, width, amount = g["halo"]
        h, w = a.shape
        y, x = np.mgrid[:h, :w]
        r = np.hypot(x - w / 2 + .5, y - h / 2 + .5) / w
        t = np.clip((r - radius) / width, 0, 1)
        glow = amount * (1 - t) ** 3.2 * (r > radius - .01)
        hc = np.array([int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        out = a + glow * (1 - a)
        rgb = (rgb * a[..., None] + hc * (glow * (1 - a))[..., None]) / np.maximum(out, 1e-4)[..., None]
        a = out
    a = np.where(a > .996, 1, np.where(a < .004, 0, a))
    rgb = finish.bleed(rgb, a if not g.get("halo") else np.clip(a * 20, 0, 1))
    b = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if b.max() > 0:
        print(f"!! {name} touches the border ({b.max():.2f})")
    return np.dstack([np.clip(rgb, 0, 1), a])


if __name__ == "__main__":
    os.makedirs(finish.OUT, exist_ok=True)
    for name in sys.argv[1:]:
        im = sprite(name)
        finish.save(im, os.path.join(finish.OUT, name + ".png"))
        ys, xs = np.nonzero(im[..., 3] > .02)
        print(name, im.shape[1::-1], "content", xs.min(), ys.min(), xs.max(), ys.max())
