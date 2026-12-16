"""Turns the raw renders into finished strips: haze, grade, seamless tiling, colour bleed.

    python finish.py mid     reads cache/<layer>_<state>.exr, writes hills_<layer>_<state>.png"""
import argparse, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exr
from layers import GRADE, MARGIN
from quilt import CACHE, ROOT, WORK

OUT = os.path.join(ROOT, ".work", "art", "full", "land")


def lin(h):
    h = h.lstrip("#")
    v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def shoulder(c, knee=.62, top=1., film=.5, pale=.35):
    """Leaves everything below the knee alone and rolls the rest off towards `top`.
    film 1: channel by channel, so that bright orange turns to honey; film 0: keeps the hue and lets very bright things turn pale."""
    def roll(x):
        return np.where(x > knee, knee + (top - knee) * (1 - np.exp(-np.maximum(x - knee, 0) / (top - knee))), x)
    m = c.max(-1, keepdims=True)
    h = c * roll(m) / np.maximum(m, 1e-6)
    t = pale * (1 - np.exp(-np.maximum((m - knee) / (top - knee), 0) * .35))
    h = h * (1 - t) + h.max(-1, keepdims=True) * t
    return roll(c) * film + h * (1 - film)


def bleed(rgb, alpha, reach=48):
    """Extends the colour of the visible pixels under the transparent ones; further out it calms down to one colour."""
    solid = alpha > .5
    dist, idx = ndi.distance_transform_edt(~solid, return_indices=True)
    out = rgb[idx[0], idx[1]]
    edge = (dist > 0) & (dist < 2)
    k = np.clip((dist - reach) / reach, 0, 1)[..., None]
    out = out * (1 - k) + out[edge].mean(0) * k
    w = np.clip(alpha[..., None] * 2, 0, 1)
    return rgb * w + out * (1 - w)


def grade(c, g):
    """c: linear rgb, g: settings."""
    c = c * g.get("exposure", 1.)
    lum = (c * [.2126, .7152, .0722]).sum(-1, keepdims=True)
    c = lum + (c - lum) * g.get("saturation", 1.)
    c = np.clip(c, 0, None)
    if "contrast" in g:  # in log space round a pivot
        p = g.get("pivot", .18)
        c = p * (np.maximum(c, 1e-5) / p) ** g["contrast"]
    if "shadows" in g:
        k = np.clip((c * [.2126, .7152, .0722]).sum(-1, keepdims=True) / .45, 0, 1) ** .6
        c = c * (lin(g["shadows"]) * (1 - k) + lin(g["lights"]) * k)
    c = shoulder(c, g.get("knee", .55), g.get("white", .95), g.get("film", .5))
    if "lift" in g:
        c = c + lin(g["lift"]) * (1 - np.clip(c, 0, 1))
    return c


def settle(rgb, seed=1, high=150, flat=16):
    """The lowest rows sink into ground mist. The game repeats the last row downwards wherever a course lies deeper
    than the strip, and that only looks like mist instead of stripes if there is nothing but mist in it."""
    n, w = rgb.shape[:2]
    u = n / 1024
    low = ndi.gaussian_filter1d(rgb[-round(high * u):].mean(0), 200 * u, axis=0, mode="wrap")
    x = np.arange(w) / w * 2 * np.pi
    drift = sum(np.sin(x * f + seed * f * f) / f ** .5 for f in (5, 8, 13, 21)) * 16 * u
    t = np.clip((np.arange(n)[:, None] - (n - high * u) + drift) / ((high - flat) * u - 30 * u), 0, 1)
    t = np.maximum(t, np.clip((np.arange(n)[:, None] - n + 40 * u) / ((40 - flat) * u), 0, 1))
    k = (t * t * (3 - 2 * t))[..., None]
    return rgb * (1 - k) + low * k


def strip(layer, state):
    G = GRADE[layer][state]
    d = exr.read(os.path.join(CACHE, f"{layer}_{state}.exr"))
    c = exr.combined(d).astype(np.float64)
    a = np.clip(c[..., 3], 0, 1)
    rgb = c[..., :3] / np.maximum(a, 1e-4)[..., None]
    y, z = exr.channel(d, "Position.Y"), exr.channel(d, "Position.Z")
    # position is filtered with the coverage: undo, and fill outside
    ok = a > .995
    idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    y, z = y[idx[0], idx[1]], z[idx[0], idx[1]]
    y0, y1, amount, low, pool = G["haze_depth"]
    h = np.clip((y - y0) / (y1 - y0), 0, 1) * amount
    h = h + pool * np.clip((y - y0) / (y1 - y0), 0, 1) ** .5 * np.exp(-np.maximum(z, 0) / low) * (1 - h)
    h = ndi.gaussian_filter(h, 1.2 * c.shape[0] / 1024)[..., None]
    n, w = c.shape[:2]
    if G.get("bloom"):  # lit windows breathe a little light into the dusk
        amount, limit, size = G["bloom"]
        hot = np.maximum(rgb - limit, 0) * a[..., None]
        hot = sum(ndi.gaussian_filter(hot, (size * k * n / 1024, size * k * n / 1024, 0)) * f for k, f in ((.25, .5), (1., .35), (2.6, .25)))
        rgb = rgb + hot * amount
    rgb = grade(rgb, G)
    rgb = rgb * (1 - h) + lin(G["haze"]) * h
    m = round(MARGIN * n / 1024)
    full = w - 2 * m
    # the margins show the same cloth again: blend them into the other end
    k = np.linspace(0, 1, m)[None, :, None]
    pre = np.concatenate([srgb(rgb) * a[..., None], a[..., None]], -1)
    out = pre[:, m:m + full].copy()
    out[:, :m] = out[:, :m] * (.5 + .5 * k) + pre[:, m + full:m + full + m] * (.5 - .5 * k)
    out[:, -m:] = out[:, -m:] * (1 - .5 * k) + pre[:, :m] * .5 * k
    al = np.clip(out[..., 3], 0, 1)
    al = np.where(al > .996, 1, np.where(al < .004, 0, al))
    wrap = lambda v: np.concatenate([v[:, -200:], v, v[:, :200]], 1)  # the bleed has to tile as well
    col = bleed(wrap(out[..., :3] / np.maximum(out[..., 3:], 1e-4)), wrap(al))[:, 200:-200]
    return np.dstack([np.clip(settle(col), 0, 1), al])


def save(img, path):
    rng = np.random.default_rng(0)
    v = img * 255
    v[..., :3] += rng.uniform(-.4, .4, v.shape[:2])[..., None] * (v[..., 3:] > 0)  # dither the long gradients
    Image.fromarray(np.clip(v + .5, 0, 255).astype(np.uint8), "RGBA").save(path, compress_level=6)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("layer")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    res = {st: strip(a.layer, st) for st in ("numb", "awake")}
    al = res["numb"][..., 3]
    for st, im in res.items():
        im[..., 3] = al
        # only full-size pictures are delivered, drafts stay in .work
        to = OUT if im.shape[1] == 4096 else os.path.join(WORK, "draft")
        os.makedirs(to, exist_ok=True)
        save(im, os.path.join(to, f"hills_{a.layer}_{st}.png"))
        v = im[al > .9][:, :3]
        print(a.layer, st, im.shape, "mean", (v.mean(0) * 255).round(), "5/50/95% luma", (np.percentile(v @ [.299, .587, .114], [5, 50, 95]) * 255).round())
