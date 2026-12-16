"""Quick look at a raw render: python peek.py <layer> [states] -> .work/art/land/peek_<layer>.png"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exr
from quilt import WORK, CACHE


def tone(x):
    x = np.clip(x, 0, None)
    x = np.where(x > .55, .55 + .4 * (1 - np.exp(-(x - .55) / .4)), x)  # a soft shoulder
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


if __name__ == "__main__":
    bg = np.array([0x7A, 0x6B, 0xA0]) / 255
    ims = []
    for st in (sys.argv[2] if len(sys.argv) > 2 else "numb,awake").split(","):
        c = exr.combined(exr.read(os.path.join(CACHE, f"{sys.argv[1]}_{st}.exr")))
        al = np.clip(c[..., 3:], 0, 1)
        rgb = tone(c[..., :3] / np.maximum(al, 1e-4))
        ims.append(rgb * al + bg * (1 - al))
    Image.fromarray((np.concatenate(ims) * 255 + .5).astype(np.uint8)).save(os.path.join(WORK, f"peek_{sys.argv[1]}.png"))
