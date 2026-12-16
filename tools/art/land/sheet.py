"""Contact sheet of everything that this folder delivers, and a check of sizes, borders, alpha and tiling: python sheet.py -> .work/art/land/sheet.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quilt import ROOT, WORK

OUT = os.path.join(ROOT, ".work", "art", "full", "land")
W, GAP, BG = 2400, 16, (0x7A, 0x6B, 0xA0)
ROWS = [[f"hills_{l}_{s}" for s in ("numb", "awake")] for l in ("far", "mid", "near")] + [
    [f"cloud_{c}" for c in "abcd"],
    ["clock_moon", "clock_bells", "clock_hour", "clock_minute", "cottage", "hedge"],
    ["sheep_stand", "sheep_jump", "sheep_sleep", "tree_a", "tree_b", "tree_c"]]
SIZE = dict(hills=(4096, 1024), cloud=(1024, 512), clock=(1024, 1024), sheep=(512, 384), tree=(512, 768), cottage=(512, 512), hedge=(1024, 256))


def check(name, im):
    a = np.asarray(im)
    al = a[..., 3].astype(int)
    kind = name.split("_")[0]
    bad = []
    if im.size != SIZE[kind]:
        bad.append(f"size {im.size} instead of {SIZE[kind]}")
    if kind == "hills":
        if al[-1].min() < 255:
            bad.append("holes in the bottom row")
        if al[:4].max() > 0:
            bad.append("touches the upper edge")
        seen = (al[:, 1:] > 0) & (al[:, :-1] > 0)
        step = np.abs(a[:, 0].astype(int) - a[:, -1])[(al[:, 0] > 0) & (al[:, -1] > 0)].mean()
        usual = np.abs(a[:, 1:].astype(int) - a[:, :-1])[seen].mean()
        if step > 2.5 * usual:
            bad.append(f"visible seam: {step:.1f} against {usual:.1f} between ordinary columns")
        other = np.asarray(Image.open(os.path.join(OUT, name.replace("_awake", "_numb") + ".png")))[..., 3]
        if (other != a[..., 3]).any():
            bad.append("alpha differs from _numb")
    elif max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()) > 0:
        bad.append("touches the border")
    ys, xs = np.nonzero(al > 5)
    print(f"{name:18} {im.size[0]} x {im.size[1]}  content {xs.min()}..{xs.max()}, {ys.min()}..{ys.max()}  {'; '.join(bad) or 'ok'}")


def sheet():
    font = ImageFont.load_default(15)
    rows = []
    for row in ROWS:
        ims = []
        for name in row:
            p = os.path.join(OUT, name + ".png")
            if not os.path.exists(p):
                print(f"{name:18} missing")
                continue
            im = Image.open(p)
            check(name, im)
            ims.append((name, im.convert("RGBA")))
        ratio = sum(i.width / i.height for _, i in ims)
        h = round((W - GAP * (len(ims) + 1)) / ratio)
        line = Image.new("RGB", (W, h + GAP + 22), BG)
        d, x = ImageDraw.Draw(line), GAP
        for name, im in ims:
            s = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
            line.paste(s, (x, GAP), s)
            d.text((x + 2, h + GAP + 2), f"{name}  {im.width} x {im.height}", fill=(255, 242, 216), font=font)
            x += s.width + GAP
        rows.append(line)
    out = Image.new("RGB", (W, sum(r.height for r in rows) + GAP), BG)
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    out.save(os.path.join(WORK, "sheet.png"))
    print("sheet", out.size)


if __name__ == "__main__":
    sheet()
