"""Contact sheet of everything this folder delivers: .work/art/fabric/sheet.png, 2400 pixels wide, over a mid tone.
   python -I sheet.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import *
import preview

W, GAP = 2400, 24
BACK = (122, 107, 160, 255)


def main():
    sheet = Image.new('RGBA', (W, 4000), BACK)
    d = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(26)
    y = GAP

    def put(im, x, y, text=None):
        im = im.convert('RGBA')
        sheet.alpha_composite(im, (int(x), int(y)))
        if text:
            d.text((x + 2, y + im.height + 6), text, (255, 246, 228, 255), font)

    maps = {m: (load(out(m + '_shape.png')), load_patch(out(m + '_patch.png'))) for m in ('quilt', 'flannel', 'skin')}
    # each material as the game shades it, 54 pixels per tile, half of it awake
    w = (W - 3 * GAP) // 2
    h = round(w * 9 / 16)
    shots = [('quilt', 1, 'course I'), ('quilt', 2, 'course II'), ('flannel', 11, 'in the morning'), ('skin', 6, 'under the covers')]
    for i, (m, c, t) in enumerate(shots):
        im = preview.render(*maps[m], c, 'wave', hero=[(13.5, 17.), (8.5, 6.4)], soft=m != 'quilt').resize((w, h), Image.LANCZOS)
        put(im, GAP + (i % 2) * (w + GAP), y + (i // 2) * (h + 48), f'{m}, {t}, shaded like the engine does it')
    y += 2 * (h + 48) + 10
    # the six maps: colours, and the alpha channel in the corner
    q = (W - 7 * GAP) // 6
    for i, name in enumerate(f'{m}_{k}' for m in maps for k in ('shape', 'patch')):
        im = Image.open(out(name + '.png')).convert('RGBA')
        rgb = im.convert('RGB').resize((q, q), Image.LANCZOS)
        a = im.getchannel('A').convert('RGB').resize((q // 3, q // 3), Image.LANCZOS)
        ImageDraw.Draw(rgb).rectangle([q - q // 3 - 4, q - q // 3 - 4, q, q], fill=BACK[:3])
        rgb.paste(a, (q - q // 3, q - q // 3))
        put(rgb, GAP + i * (q + GAP), y, f'{name}  {im.width}, alpha')
    y += q + 58
    ribbon = Image.open(out('ribbon.png')).convert('RGBA')
    for i in range(4):
        put(ribbon, GAP + 512 * i, y, 'ribbon  512 x 64, four in a row; below, tinted and in game size' if i == 0 else None)
    tint = np.asarray(ribbon.resize((216, 28), Image.LANCZOS)).astype(float) * (.95, .78, .72, 1)
    tint = Image.fromarray(tint.clip(0, 255).astype(np.uint8))
    for i in range(10):
        put(tint, GAP + 216 * i, y + 112)
    y += 112 + 28 + GAP
    sheet.crop((0, 0, W, y)).convert('RGB').save(work('sheet.png'))
    print(work('sheet.png'), (W, y))


if __name__ == '__main__':
    main()
