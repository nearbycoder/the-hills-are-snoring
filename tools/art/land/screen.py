"""Mock-up of a game screen to judge the layers in context: python screen.py <out.png> [course 1-5] [numb|awake|half|morning] [camera x]

Puts the layers where Backdrop.cs puts them (size in tiles, height over the street, parallax) and colours them like Layer.shader:
awake x 1.22, a little haze in the colour of the sky, darker tint for the near layer, everything in linear light. The terrain is a stand-in."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quilt import ROOT

ART = os.path.join(ROOT, ".work", "art", "full")
OUT = os.path.join(ART, "land")
SKY = {1: ("#26305F", "#C86F8C", "#FFB27A"), 2: ("#1F3A66", "#7E6BB0", "#FFA98F"), 3: ("#2B2560", "#A85C9C", "#FF9E7C"), 5: ("#1B1F4A", "#6A4C93", "#E8799A")}
MORNING = ("#6FA8E6", "#FFD9B8", "#FFF0C8")
NUMB = {1: ("#2E3A6B", "#40508A", "#55508C"), 2: ("#23486B", "#2F6A7D", "#4C5F92"), 3: ("#3D2F6B", "#5A3F86", "#2F4E86"), 5: ("#33375E", "#4A4478", "#6A4A7E")}
AWAKE = {1: ("#F6B45C", "#F3C98B", "#E98F5A"), 2: ("#F2C14E", "#F7DDA4", "#E6A15A"), 3: ("#F9A56B", "#F6D08A", "#E8845C"), 5: ("#FFC56E", "#FFE3AE", "#F09A62")}
W, H, T = 1920, 1080, 54


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def linear(v):
    """0..255 as in the picture to light."""
    v = np.asarray(v, float) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def picture(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055) * 255


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sky(colours):
    top, mid, low = map(lambda c: linear(rgb(c)), colours)
    y = np.linspace(1, 0, H)[:, None]
    t = np.clip((y - .28) / .72, 0, 1)
    c = low + (mid - low) * smooth(0, .48, t)
    c = c + (top - c) * smooth(.3, 1, t)
    return np.repeat(c[:, None], W, 1)


def over(img, rgba, x, y):
    """Lays a picture (straight alpha, 0..255) or light (colours already linear, alpha 0..1) over the screen."""
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a


def light(rgba):
    """Picture (0..255) to linear light with alpha 0..1."""
    return np.dstack([linear(rgba[..., :3]), rgba[..., 3] / 255])


def strip(img, path, width, bottom, shift, front, haze, tint, tiled=True):
    """front: x on the screen up to which the layer is awake."""
    if not os.path.exists(path + "_numb.png"):
        return
    pics = []
    for st in ("numb", "awake"):
        im = Image.open(f"{path}_{st}.png").convert("RGBA")
        h = round(im.height * width / im.width)
        pics.append(light(np.asarray(im.resize((width, h), Image.LANCZOS), float)))  # Pillow premultiplies by itself
    pics[1][..., :3] *= 1.22
    for k in range(-1, W // width + 2) if tiled else (0,):
        x = k * width - shift
        t = np.clip((front - (np.arange(width) + x)) / 160 + .5, 0, 1)[None, :, None]
        a = pics[0] * (1 - t) + pics[1] * t
        a[..., :3] = (a[..., :3] * (1 - haze[1]) + haze[0] * haze[1]) * tint
        over(img, a, x, H - h + bottom)


def terrain(course, state, seed=4):
    rng = np.random.default_rng(seed)
    n = 36
    top = np.zeros(n, int)
    h = 4
    for i in range(n):
        if rng.uniform() < .3:
            h = int(np.clip(h + rng.choice([-2, -1, 1, 2]), 2, 7))
        top[i] = h
    solid = np.zeros((20, 37), bool)
    for i in range(n):
        solid[: top[i], i] = True
    solid[9:11, 5:11] = True
    solid[12:14, 15:20] = True
    solid[9:10, 23:29] = True
    solid[0:3, 20:22] = False
    s = np.kron(solid[::-1], np.ones((T, T)))[:H, :W]
    d = ndi.gaussian_filter(s, 7)
    a = np.clip((d - .5) * 10 + .5, 0, 1)
    ids = np.zeros((H, W), int)
    yy, xx = np.mgrid[:H, :W]
    row = ((yy + 10 * np.sin(xx / 90.)) // 120).astype(int)
    col = ((xx + row * 57 + 8 * np.sin(yy / 50.)) // 160).astype(int)
    ids = row * 50 + col
    e = (ids != np.roll(ids, 1, 1)) | (ids != np.roll(ids, 1, 0))
    dist = ndi.distance_transform_edt(~e)
    inner = ndi.distance_transform_edt(a > .5)
    pal = [np.stack([rgb(c) for c in P[course]]) for P in (NUMB, AWAKE)]
    r = rng.integers(0, 3, ids.max() + 1)
    v = rng.uniform(.9, 1.1, ids.max() + 1)[ids][..., None]
    cn, ca = pal[0][r][ids] * v, pal[1][r][ids] * v
    if state == "half":
        k = np.clip((980 - xx + 40 * np.sin(yy / 40.)) / 120, 0, 1)[..., None]
    else:
        k = 0. if state == "numb" else 1.
    c = cn * (1 - k) + ca * k
    puff = .62 + .38 * np.clip(dist / 14, 0, 1) ** .6
    hh = ndi.gaussian_filter(np.minimum(dist, 30.) + 2.4 * np.minimum(inner, 16.), 2)
    gy, gx = np.gradient(hh)
    lit = 1 + .38 * np.clip(-gx * .8 + gy * .9, -1, 1)
    c = c * puff[..., None] * lit[..., None]
    c += (np.clip(1 - np.abs(inner - 5) / 4, 0, 1) * 34)[..., None]
    return np.dstack([np.clip(c, 0, 255), a * 255]), top


def oi(h, fill="#FFF2D8", ink="#1B1F3A"):
    k = 8
    w = int(h * .62)
    m = Image.new("L", (w * k, int(h * k * 1.1)), 0)
    d = ImageDraw.Draw(m)
    cx, b = w * k / 2, h * k * 1.05
    r = h * k * .125
    d.ellipse([cx - r, b - 2 * r, cx + r, b], fill=255)
    t0, t1 = h * k * .12, h * k * .70
    d.polygon([(cx - r * 1.25, t0 + r), (cx + r * 1.25, t0 + r), (cx + r * .62, t1), (cx - r * .62, t1)], fill=255)
    d.ellipse([cx - r * 1.25, t0 - r * .25, cx + r * 1.25, t0 + r * 2.25], fill=255)
    d.ellipse([cx - r * .62, t1 - r * .62, cx + r * .62, t1 + r * .62], fill=255)
    o = m.filter(ImageFilter.MaxFilter(2 * int(h * k * .028) + 1))
    m, o = (np.asarray(i.resize((w, int(h * 1.1)), Image.LANCZOS), float) / 255 for i in (m, o))
    c = rgb(ink) * (1 - m[..., None]) + rgb(fill) * m[..., None]
    return np.dstack([c, np.maximum(o, m) * 255])


# width and height in tiles, height over the street, parallax, as in Backdrop.cs
PLACE = dict(far=(46, 11.5, -3.6, .86), mid=(52, 13, -6.6, .74), near=(58, 14.5, -10.2, .58))
CAMERA = 7.3  # height of the camera over the street in tiles


def up(y, depth):
    """Height over the middle of the screen, in tiles."""
    return (y - CAMERA) * (1 - depth * .8)


def sprite(img, name, x, y, size, angle=0., anchor=.5, tint=(1, 1, 1, 1)):
    """x, y in pixels of the screen, size = width in tiles."""
    p = os.path.join(OUT, name + ".png")
    if not os.path.exists(p):
        return
    im = Image.open(p).convert("RGBA")
    k = size * T / im.width
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    if angle:
        im = im.rotate(angle, Image.BICUBIC)
    over(img, light(np.asarray(im, float)) * [*linear(np.array(tint[:3]) * 255), tint[3]], round(x - im.width / 2), round(y - im.height * (1 - anchor)))


def screen(course, state, camera=40., bells=False):
    colours = MORNING if state == "morning" else SKY[course]
    img = sky(colours)
    top, mid, low = map(lambda c: linear(rgb(c)), colours)
    front = dict(numb=-999, half=980).get(state, 9999)
    mx, my = W / 2 * (1 - .37), H / 2 * (1 - .76)
    if state != "morning":
        for name, angle in (("clock_bells", 0), ("clock_moon", 0), ("clock_hour", -4.2 / 12 * 360), ("clock_minute", -.2 * 360)):
            if bells or name != "clock_bells":
                sprite(img, name, mx, my, 3.7, angle)
    for i in range(6):
        tint = (1, .98, .97, .9) if state == "morning" else (1, .86, .74, .7) if state == "awake" else (.86, .62, .74, .62)
        sprite(img, "cloud_" + "abcd"[i % 4], (i * 13.7 * T + 300) % (W + 700) - 300, H / 2 * (1 - (i * 5 % 7) * 1.1 * .085 - .34), 8 * (.7 + (i * 3 % 5) * .13), anchor=0., tint=tint)
    if state != "morning":  # the sleeper belongs to somebody else, but she decides how the hills look
        w = 35 * T
        strip(img, os.path.join(ART, "giant", "giant"), w, round(up(4.2, .93) * -T - H / 2), -round(W / 2 + ((2 - camera) * .07) * T + w / 2 - W / 2 * .97 - w / 2), front, (top * 0 + mid * .65 + low * .35, .12), 1.)
    for name, (w, _, y, depth) in PLACE.items():
        far = np.clip((depth - .55) / .38, 0, 1)
        tint = 1. if state == "morning" else np.array([.60, .64, .86]) * (1 - far) + far
        strip(img, os.path.join(OUT, "hills_" + name), w * T, round(up(y, depth) * -T - H / 2), round((camera * (1 - depth) - W / T / 2) * T) % (w * T),
              front, (top * (1 - far) + (mid * .65 + low * .35) * far, .10 + .13 * far), tint)
    t, ground = terrain(course, state)
    over(img, light(t), 0, 0)
    for k in range(9):
        i = 2 + k * 4
        over(img, light(oi(60, "#FFC94D", "#7A4A10")), int(i * T + 10), H - ground[min(i, 35)] * T - 62)
    over(img, light(oi(65)), int(13.2 * T), H - ground[13] * T - 150)
    return Image.fromarray((picture(img) + .5).astype(np.uint8))


if __name__ == "__main__":
    c = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    screen(c, sys.argv[3] if len(sys.argv) > 3 else "numb", float(sys.argv[4]) if len(sys.argv) > 4 else 40.).save(sys.argv[1])
