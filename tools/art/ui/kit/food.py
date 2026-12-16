"""Little pictures for the stools in the dream, cut from the photographs of the props: trimmed, reduced and given an ink outline like the other pictures.

python tools/art/ui/kit/food.py <folder of the parts>"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[4]
PROPS = ROOT / ".work/art/full/props"
TILE, INK = 128, (0x17 / 255, 0x13 / 255, 0x2E / 255)
# picture: prop, width and height it has to fit into (tiles), turned by so many degrees
FOOD = {
    "jam": ("jam", 1.2, 1.18, 0), "toast": ("toast_stack", 1.5, 1.0, 0), "butter": ("butter", 1.5, 1.0, 0), "egg": ("egg", 1.2, 1.2, 0), "tea": ("teacup", 1.45, 1.05, 0), "pancakes": ("pancakes", 1.6, 1.0, 0),
    "honey": ("honey", 1.2, 1.2, 0), "spoon": ("spoon", 1.75, 1.1, 22), "milk": ("milk", 1.2, 1.25, 0), "daydream": ("bowl", 1.5, 1.0, 0), "cloche": ("cloche", 1.5, 1.05, 0),
    "tin1": ("tape", 1.5, 1.0, 0), "tin2": ("yarn_a", 1.3, 1.05, 0), "tin3": ("spring", 1.1, 1.05, 0), "tin4": ("spool_a", 1.1, 1.15, 0), "tin5": ("button", 1.6, 1.0, 0), "tin6": ("safetypin", 1.75, 1.0, 0), "tin7": ("thimble", 1.1, 1.12, 0),
    "tin8": ("bobbin", 1.1, 1.05, 0), "tin9": ("hook", 1.0, 1.35, -38),
}


def load(name):
    a = np.asarray(Image.open(PROPS / f"{name}.png").convert("RGBA"), np.float32) / 255
    return np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)                  # premultiplied


def shrink(p, size):
    return np.clip(np.stack([np.asarray(Image.fromarray(p[..., i]).resize(size, Image.LANCZOS)) for i in range(4)], -1), 0, 1)


def picture(name, w, h, turn):
    p = load(name)
    if turn:
        p = np.clip(np.stack([np.asarray(Image.fromarray(p[..., i]).rotate(turn, Image.BICUBIC, expand=True)) for i in range(4)], -1), 0, 1)
    ys, xs = np.where(p[..., 3] > 0.06)
    p = p[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = min(w * TILE / p.shape[1], h * TILE / p.shape[0])
    p = shrink(p, (max(1, round(p.shape[1] * k)), max(1, round(p.shape[0] * k))))
    r, pad = 4.6, 12
    p = np.pad(p, ((pad, pad), (pad, pad), (0, 0)))
    far = nd.distance_transform_edt(p[..., 3] < 0.5) - 0.5 + (0.5 - np.clip(p[..., 3], 0, 1)) * (p[..., 3] > 0.02)
    line = np.clip(r - far + 0.5, 0, 1)[..., None]
    out = np.concatenate([np.array(INK) * line * (1 - p[..., 3:]) + p[..., :3], np.maximum(p[..., 3:], line)], -1)
    a = out[..., 3:]
    rgb = np.where(a > 0.004, out[..., :3] / np.maximum(a, 0.004), np.array(INK))
    return Image.fromarray((np.clip(np.concatenate([rgb, a], -1), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def main(folder):
    folder = Path(folder)
    meta = json.loads((folder / "parts.json").read_text())
    for key, (name, w, h, turn) in FOOD.items():
        im = picture(name, w, h, turn)
        im.save(folder / f"pic_{key}.png")
        meta["pic_" + key] = {"origin": [0.5, 0.5], "px": list(im.size), "tiles": [im.width / TILE, im.height / TILE]}
    (folder / "parts.json").write_text(json.dumps(meta, indent=1, sort_keys=True))
    print(len(FOOD), "pictures")


if __name__ == "__main__":
    main(sys.argv[1])
