#!/usr/bin/env python3
"""
Sews words from the game's own letters: tools/site/words.py OUT.webp "TEXT" [--px 220] [--parts DIR] [--plain] [--bend 0.06] [--wobble 1]

TEXT may have several lines (\\n). Capitals, figures and . , : + - ! ? only. The picture is transparent and cut to the size of the words. --px is the height of a capital
letter in pixels, --plain leaves the dark felt behind the letters away, --bend lets every line hang in an arc, --wobble sets how much the letters stand out of line.
"""
import argparse, json, math, pathlib, random
from PIL import Image

R = pathlib.Path(__file__).resolve().parents[2]; NAMES = {".": "dot", ",": "comma", ":": "colon", "+": "plus", "–": "minus", "-": "minus", "!": "oi", "?": "query", "¡": "io"}; U = 128; CAP = 1.36      # pixels of a unit in the parts; height of a capital letter in units


def sew(text, parts, plain=False, bend=0.0, wobble=1.0, seed=3):
    m = json.loads((parts / "parts.json").read_text()); rnd = random.Random(seed); lines = text.replace("\\n", "\n").split("\n"); rows = []
    for line in lines:
        w, pos = 0, []
        for ch in line:
            if ch == " ": w += .54; continue
            n = NAMES.get(ch, ch); a = m[f"let_{n}"]["adv"]; pos.append([n, w + a / 2]); w += a
        rows.append((w, pos))
    wide = max(w for w, _ in rows) + 1.8; high = len(rows) * 2.0 + 1.6; im = Image.new("RGBA", (int(wide * U), int(high * U)))
    for layer in ([] if plain else ["letb"]) + ["let"]:
        r = random.Random(seed)
        for k, (w, pos) in enumerate(rows):
            for n, x in pos:
                q = m[f"{layer}_{n}"]; p = Image.open(parts / f"{layer}_{n}.png").convert("RGBA"); t = (x / w - .5) * 2; turn = r.uniform(-2.4, 2.4) * wobble - bend * t * 60; drop = r.uniform(-.03, .03) * wobble + bend * w * .5 * t * t
                ox, oy = q["origin"][0] * p.width, (1 - q["origin"][1]) * p.height; mid = m[f"let_{n}"]["adv"] / 2 * U; cx, cy = ox + mid, oy - CAP / 2 * U
                p = p.rotate(turn, Image.BICUBIC, center=(cx, cy), expand=False) if abs(turn) > .05 else p; X = (x + (wide - w) / 2) * U; Y = (1.9 + k * 2.0 + drop) * U; im.alpha_composite(p, (max(0, int(X - ox - mid)), max(0, int(Y - oy))))
    return im.crop(im.getbbox())


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("out", type=pathlib.Path); p.add_argument("text"); p.add_argument("--px", type=float, default=220); p.add_argument("--parts", type=pathlib.Path, default=R / ".work/ui/kit/parts"); p.add_argument("--plain", action="store_true"); p.add_argument("--bend", type=float, default=0); p.add_argument("--wobble", type=float, default=1)
    a = p.parse_args(); im = sew(a.text, a.parts, a.plain, a.bend, a.wobble); k = a.px / (CAP * U); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); a.out.parent.mkdir(parents=True, exist_ok=True)
    im.save(a.out, **({"quality": 88, "method": 6} if a.out.suffix == ".webp" else {})); print(a.out, im.size, a.out.stat().st_size // 1024, "KB")
