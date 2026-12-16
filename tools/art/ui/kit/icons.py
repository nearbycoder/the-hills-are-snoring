#!/usr/bin/env python3
"""
Every icon from the three pictures that icon.py renders (icon, icon_back, icon_fore): tools/art/ui/kit/icons.py PARTS

Players: game/Assets/Icons (Setup.cs hands them to Unity). The page that plays the game: tools/web/page.
"""
import pathlib, sys
import numpy as np
from PIL import Image, ImageChops, ImageFilter

R = pathlib.Path(__file__).resolve().parents[4]
PARTS = pathlib.Path(sys.argv[1]); GAME = R / "game/Assets/Icons"; PAGE = R / "tools/web/page"
L = Image.LANCZOS


def part(name):
    return Image.open(PARTS / f"{name}.png").convert("RGBA")


def squircle(size, side, power=5.0):
    """the soft square that Macs expect: its edge never goes straight into the corner"""
    n = size * 3; a = np.abs((np.arange(n) + .5) / n * 2 - 1) * size / side
    inside = (a[None, :] ** power + a[:, None] ** power) <= 1
    return Image.fromarray((inside * 255).astype("uint8")).resize((size, size), L)


def cut(picture, size, side, power=5.0):
    out = Image.new("RGBA", (size, size)); at = (size - side) // 2
    out.paste(picture.resize((side, side), L), (at, at)); out.putalpha(squircle(size, side, power)); return out


def shrunk(picture, size, scale):
    out = Image.new("RGBA", (size, size)); side = round(size * scale); at = (size - side) // 2
    out.paste(picture.resize((side, side), L), (at, at)); return out


whole, back, fore = part("icon"), part("icon_back"), part("icon_fore"); GAME.mkdir(parents=True, exist_ok=True)
whole.convert("RGB").save(GAME / "icon.png")
mac = cut(whole, 1024, 824); shade = Image.new("RGBA", mac.size, (10, 8, 30, 255)); shade.putalpha(mac.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 36 // 100))
low = Image.new("RGBA", mac.size); low.paste(shade, (0, 12)); Image.alpha_composite(low, mac).save(GAME / "mac.png")
cut(whole, 1024, 1024, 9).save(GAME / "windows.png")
# Android cuts a circle, a drop or a square out of the middle two thirds of these two, and moves them against each other
back.convert("RGB").save(GAME / "android_back.png"); shrunk(fore, 1024, .68).save(GAME / "android_fore.png")
# the third one is for people who let the phone paint all icons in one colour: only Oi's body, with holes for the eyes
light = fore.convert("RGB").convert("L").point(lambda v: max(0, min(255, (v - 105) * 5))).filter(ImageFilter.GaussianBlur(2)); one = Image.new("RGBA", fore.size, (255, 255, 255, 255)); one.putalpha(ImageChops.multiply(light, fore.getchannel("A").point(lambda v: 255 if v > 200 else 0).filter(ImageFilter.MinFilter(31)))); shrunk(one, 1024, .68).save(GAME / "android_one.png")

# the page: in a tab there is only room for Oi
box = fore.getbbox(); h = box[3] - box[1]; tab = Image.new("RGBA", (h, h)); tab.paste(fore.crop(box), ((h - box[2] + box[0]) // 2, 0)); tab.resize((64, 64), L).save(PAGE / "icon-64.png", optimize=True)
for n in (180, 192, 512): whole.convert("RGB").resize((n, n), L).save(PAGE / f"icon-{n}.png", optimize=True)
Image.alpha_composite(back, shrunk(fore, 1024, .74)).convert("RGB").resize((512, 512), L).save(PAGE / "icon-mask.png", optimize=True)
for f in sorted([*GAME.glob("*.png"), *PAGE.glob("icon*.png")]): print(f.relative_to(R), Image.open(f).size, f.stat().st_size // 1024, "KB")
