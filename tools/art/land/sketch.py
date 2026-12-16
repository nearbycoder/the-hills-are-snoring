"""Instant preview of a layer without Blender: python sketch.py mid [res]. Column by column hidden surface removal on the height field."""
import math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field, quilt
from layers import LAYERS, CLOTH


def lin(h):
    h = h.lstrip("#")
    v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def sketch(name, res=32):
    L = LAYERS[name]
    f = field.layout(L, res)
    x, y, z, lab, d = (f[k] for k in ("x", "y", "z", "lab", "d"))
    n = lab.max() + 1
    rng = np.random.default_rng(1)
    fat = field.ndi.maximum(d, lab, np.arange(n))[lab]
    h = z + L["puff"] * .8 * np.sqrt(np.clip(1 - (1 - np.clip(d / np.clip(fat, .1, 1.2), 0, 1)) ** 2.2, 0, 1)) * np.clip(fat / .8, .3, 1.1)
    p = math.radians(L["pitch"])
    v = h * math.cos(p) + y * math.sin(p) - L["v0"]
    W = L["W"]
    wpx, hpx = int(W * res), int(W / 4 * res)
    top = np.maximum.accumulate(v, 0)
    rows = (np.arange(hpx) + .5) / res
    img = np.zeros((hpx, wpx, 3))
    nrm = quilt.normals(np.stack([x, y, h]).astype(np.float32), W)
    pal = CLOTH[name]["numb"]["cloth"]
    cols = np.array([lin(c) for c, _ in pal])
    w = np.array([q for _, q in pal], float)
    col = cols[rng.choice(len(pal), n, p=w / w.sum())] * rng.uniform(.8, 1.2, n)[:, None]
    sun = np.array([.93, .2, .3]); sun /= np.linalg.norm(sun)
    s = np.clip((nrm * sun[:, None, None]).sum(0), 0, 1)
    fill = .5 + .5 * np.clip((nrm * np.array([-.5, -.3, .8])[:, None, None]).sum(0), -1, 1)
    ao = np.clip(d / .12, 0, 1) * .6 + .4
    lit = col[lab] * (s[..., None] * np.array([3.2, 1.9, 1.1]) + fill[..., None] * np.array([.5, .62, 1.]) * 1.1) * ao[..., None]
    for i in range(wpx):
        j = np.searchsorted(top[:, i], rows)
        ok = j < len(y)
        img[ok, i] = lit[np.minimum(j, len(y) - 1)[ok], i]
        img[~ok, i] = lin("#7A6BA0")
    img = np.clip(img[::-1], 0, 1) ** (1 / 2.2)
    return Image.fromarray((img * 255).astype(np.uint8))


if __name__ == "__main__":
    im = sketch(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 48)
    im.save(os.path.join(quilt.WORK, f"sketch_{sys.argv[1]}.png"))
