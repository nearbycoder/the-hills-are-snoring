"""Contact sheets (needs Pillow): looks at finished sprites over mid-tone backgrounds, full size and at 54 px per tile.

    python sheet.py                       all delivered props -> .work/art/props/sheet.png
    python sheet.py --draft a b c         drafts              -> .work/art/props/look.png
    python sheet.py --big a b             only big            -> .work/art/props/look.png
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(REPO, ".work", "art", "props")
OUT = os.path.join(REPO, ".work", "art", "full", "props")
MID = (0x7A, 0x6B, 0xA0)


def font(s):
    try:
        return ImageFont.load_default(s)
    except TypeError:
        return ImageFont.load_default()


def small(im, f):
    """What the engine shows: premultiplied, area-reduced (mip maps)."""
    w, h = max(1, round(im.width * f)), max(1, round(im.height * f))
    return im.convert("RGBa").resize((w, h), Image.Resampling.BOX if f <= 0.5 else Image.Resampling.BILINEAR).convert("RGBA")


def put(sheet, im, x, y):
    sheet.paste(Image.alpha_composite(sheet.crop((x, y, x + im.width, y + im.height)).convert("RGBA"), im), (x, y))


def flow(names, src, width, zoom=1.0, with_small=True, bg=MID, labels=True, pad=14):
    ims = {n: Image.open(os.path.join(src, n + ".png")).convert("RGBA") for n in names if os.path.exists(os.path.join(src, n + ".png"))}
    rows, row, x, hh = [], [], pad, 0
    for n, im in ims.items():
        big = im if zoom == 1 else im.resize((round(im.width * zoom), round(im.height * zoom)), Image.Resampling.LANCZOS if zoom < 1 else Image.Resampling.BICUBIC)
        sm = small(im, 54 / 128) if with_small else None
        w = big.width + (sm.width + 10 if sm else 0)
        if x + w + pad > width and row:
            rows.append((row, hh))
            row, x, hh = [], pad, 0
        row.append((n, big, sm, x))
        x += max(w, 60) + pad * 2
        hh = max(hh, big.height)
    rows.append((row, hh))
    H = sum(h + pad * 2 + (14 if labels else 0) for _, h in rows) + pad
    sheet = Image.new("RGBA", (width, H), bg + (255,))
    d = ImageDraw.Draw(sheet)
    y = pad
    for row, h in rows:
        for n, big, sm, x in row:
            put(sheet, big, x, y + h - big.height)
            if sm:
                put(sheet, sm, x + big.width + 10, y + h - sm.height)
            if labels:
                d.text((x, y + h + 3), n, fill=(255, 242, 216, 255), font=font(11))
        y += h + pad * 2 + (14 if labels else 0)
    return sheet


if __name__ == "__main__":
    a = sys.argv[1:]
    names = [x for x in a if not x.startswith("--")]
    z = 2.0 if "--x2" in a else 1.0
    if "--draft" in a or names:
        src = os.path.join(WORK, "draft") if "--draft" in a else OUT
        s = flow(names, src, 1500 if z == 1 else 1900, z)
        if "--two" in a:     # also over the numb and the awake ground
            t = [flow(names, src, 1500, 1.0, bg=b, labels=False) for b in ((0x2E, 0x3A, 0x6B), (0xF6, 0xB4, 0x5C))]
            H = s.height + sum(i.height for i in t)
            m = Image.new("RGBA", (max(s.width, 1500), H), MID + (255,))
            y = 0
            for i in [s] + t:
                m.paste(i, (0, y))
                y += i.height
            s = m
        p = os.path.join(WORK, "look.png")
    else:
        meta = json.load(open(os.path.join(OUT, "props.json")))
        s = flow(list(meta), OUT, 2400)
        p = os.path.join(WORK, "sheet.png")
    s.convert("RGB").save(p)
    print(p, s.size)
