#!/usr/bin/env python3
"""
The pictures of the page that loads the browser version: tools/web/art.py SOURCES OUT

SOURCES holds cover_raw.png (the game's quilt, full frame), logo_raw.png and the zip and Oi in pieces (tools/art/ui/kit/web.py). The two halves of the zip become bands that can be
repeated without a seam, everything is cut to what is in it and saved as WebP.
"""
import json, pathlib, sys
import numpy as np
from PIL import Image

PER, TOOTH, N = 256, 0.27, 25          # pixels per tile, tiles from tooth to tooth, teeth in a band: exactly 1728 pixels


def band(f):
    x = np.asarray(Image.open(f).convert("RGBA")).astype(np.float32); x[..., :3] *= x[..., 3:] / 255; w, a, m = round(PER * TOOTH * N), 179, 96
    o = x[:, a:a + w].copy(); k = np.linspace(0, 1, m)[None, :, None]; o[:, :m] = x[:, a:a + m] * k + x[:, a + w:a + w + m] * (1 - k)
    o[..., :3] = np.where(o[..., 3:] > 0, o[..., :3] * 255 / np.maximum(o[..., 3:], 1), 0); return Image.fromarray(o.clip(0, 255).round().astype(np.uint8), "RGBA")


def oi(src):
    """As in the game: felt, body, cheeks, eyes. He looks to the right, where the zip is going."""
    P = 320; im = Image.open(src / "web_oi_b.png").convert("RGBA"); im.alpha_composite(Image.open(src / "web_oi.png").convert("RGBA")); look = .8
    def put(name, x, y, tall=1.0):
        q = Image.open(src / name).convert("RGBA"); q = q.resize((q.width, round(q.height * tall)), Image.LANCZOS); im.alpha_composite(q, (round((.65 + x) * P - q.width / 2), round(im.height - (.16 + y) * P - q.height / 2)))
    for s in (-1, 1):
        put("web_cheek.png", look * .045 + s * .208, .985); put("web_eye.png", look * .062 + s * .152, 1.165, 1.12)
    return im


if __name__ == "__main__":
    src, out = map(pathlib.Path, sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True); size = {}
    def save(im, name, q): im.save(out / f"{name}.webp", quality=q, method=6, alpha_quality=90); size[name] = [im.width, im.height, (out / f"{name}.webp").stat().st_size // 1024]
    q = np.asarray(Image.open(src / "cover_raw.png").convert("RGB")).astype(np.float32) / 255; h, w = q.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / w * 2 - 1, y / h * 2 - 1
    grey = q.mean(2, keepdims=True); far = np.clip(np.sqrt((u * .86) ** 2 + ((v + .18) * .92) ** 2), 0, 1.4)[..., None]; dark = 1 - .62 * np.clip(far, 0, 1.25) ** 1.7     # lamplight in the middle, night at the corners
    q = (grey + (q - grey) * .92) * dark * np.array([1.02, .96, 1.0]) + np.array([.10, .055, .02]) * np.exp(-(far * 1.5) ** 2); save(Image.fromarray((q.clip(0, 1) * 255).astype(np.uint8)).resize((2200, round(2200 * h / w)), Image.LANCZOS), "quilt", 64)
    l = Image.open(src / "logo_raw.png").convert("RGBA"); l = l.crop(l.getchannel("A").getbbox()); save(l.resize((1500, round(1500 * l.height / l.width)), Image.LANCZOS), "logo", 84)
    save(band(src / "web_zip_up.png"), "up", 84); save(band(src / "web_zip_low.png"), "low", 84); save(oi(src), "oi", 88)
    for n in ("slider", "pull"): save(Image.open(src / f"web_{n}.png").convert("RGBA"), n, 88)
    print(json.dumps(size))
