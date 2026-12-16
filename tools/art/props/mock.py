"""Puts props into a fake game screen at 54 px per tile to judge how they read (needs Pillow and numpy).

    python mock.py [--draft] [--zoom 2] button pins_a+pins_b+pins_c loose:3 pillow_3 ...      -> .work/art/props/mock.png

a+b+c stands side by side without a gap, name:3 repeats three times. Upper half: the numb world, lower half: awake.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(REPO, ".work", "art", "props")
OUT = os.path.join(REPO, ".work", "art", "full", "props")
PPT = 54


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def sky(w, h, stops):
    c = [hexc(s) for s in stops]
    y = np.linspace(0, len(c) - 1, h)
    i = np.minimum(y.astype(int), len(c) - 2)
    f = (y - i)[:, None]
    col = np.array([c[k] for k in i]) * (1 - f) + np.array([c[k + 1] for k in i]) * f
    return Image.fromarray(np.repeat(col[:, None], w, 1).astype(np.uint8)).convert("RGBA")


def ground(d, w, y, h, pal, rng):
    x = 0
    while x < w:
        b = rng.integers(2, 5) * PPT * rng.uniform(0.7, 1.2)
        c = tuple(int(v) for v in hexc(pal[rng.integers(len(pal))]))
        d.rectangle([x, y, min(x + b, w), y + h], fill=c + (255,))
        d.rectangle([x, y, min(x + b, w), y + 4], fill=tuple(int(min(255, v * 1.25)) for v in c) + (255,))
        x += b
    d.rectangle([0, y - 2, w, y + 2], fill=(255, 242, 216, 110))


def oi(im, x, y):
    """A stand-in for the hero, 1.2 tiles tall, only to judge scale."""
    d = ImageDraw.Draw(im)
    k = PPT
    for g, c in ((0.05, (34, 26, 60, 255)), (0, (255, 242, 216, 255))):
        r = .16 + g
        d.ellipse([x - r * k, y - (.17 + r) * k, x + r * k, y - (.17 - r) * k], fill=c)
        d.polygon([(x - (.24 + g) * k, y - (1.2 + g) * k), (x + (.24 + g) * k, y - (1.2 + g) * k), (x + (.11 + g) * k, y - (.42 - g) * k), (x - (.11 + g) * k, y - (.42 - g) * k)], fill=c)


def main():
    a = sys.argv[1:]
    zoom = int(a[a.index("--zoom") + 1]) if "--zoom" in a else 1
    src = os.path.join(WORK, "draft") if "--draft" in a else OUT
    meta = json.load(open(os.path.join(src, "props.json")))
    W = 1920 // zoom

    def sprite(n):
        s = Image.open(os.path.join(src, n + ".png"))
        tw, th = meta[n]["tiles"]
        return s.convert("RGBa").resize((round(tw * PPT), round(th * PPT)), Image.Resampling.BOX).convert("RGBA")
    x, lines, row = 1.0, [], []
    for i, n in enumerate(a):
        if n.startswith("--") or (i and a[i - 1] == "--zoom"):
            continue
        part = []
        for q in n.split("+"):
            q, _, rep = q.partition(":")
            part += [q] * int(rep or 1)
        w = sum(meta[q]["tiles"][0] for q in part)
        if x + w + 0.4 > W / PPT and row:
            lines.append(row)
            row, x = [], 1.0
        for q in part:
            row.append((q, x))
            x += meta[q]["tiles"][0]
        x += 0.45
    lines.append(row)
    rows = []
    rng = np.random.default_rng(3)
    for awake in (False, True):
        pal = ("#F6B45C", "#F3C98B", "#E98F5A") if awake else ("#2E3A6B", "#40508A", "#55508C")
        for row in lines:
            H = int((max(1.6, max(meta[n]["tiles"][1] for n, _ in row) + 0.5) + 1.0) * PPT)
            im = sky(W, H, ("#26305F", "#C86F8C", "#FFB27A") if awake else ("#26305F", "#7A5B8E", "#C86F8C"))
            gy = H - PPT
            ground(ImageDraw.Draw(im), W, gy, PPT, pal, rng)
            for n, x in row:
                s = sprite(n)
                im.alpha_composite(s, (round(x * PPT), max(round(gy - (1 - meta[n]["pivot"][1]) * s.height), 0)))
            oi(im, 0.45 * PPT, gy)
            rows.append(im)
    s = Image.new("RGBA", (W, sum(i.height for i in rows)))
    y = 0
    for i in rows:
        s.paste(i, (0, y))
        y += i.height
    if zoom > 1:
        s = s.resize((s.width * zoom, s.height * zoom), Image.Resampling.NEAREST)
    p = os.path.join(WORK, "mock.png")
    s.convert("RGB").save(p)
    print(p, s.size)


if __name__ == "__main__":
    main()
