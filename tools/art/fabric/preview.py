"""Shows the terrain maps the way the game does. This is a line by line port of game/Assets/Resources/Shaders/Terrain.shader
(state of 15 December), so a picture from here looks like a picture from the engine: level-shaped holes, puffy piped rims,
54 pixels per tile, numb on one side, awake on the other.

   python preview.py quilt [--work] [--course 1] [--state numb|awake|wave] [--map r01.txt x0 y0] [--out name.png] [--full]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw
from common import *

PPT = 54
# game/Assets/Scripts/Game/Look.cs. Courses 1 to 5: the quilt outside, 6 to 10: skin under the covers, 11: flannel in the morning, 0: the dream (quilt)
#        numb                              awake                             sky                               cord numb
PAL = {0: ('E9B7C8 F7E3C6 B9D6EA', 'FFD9A0 FFF4DC FFC0A0', 'BFD9F6 FBE3E6 FFF3D6', 'FFFFFF'),
       1: ('2E3A6B 40508A 55508C', 'F6B45C F3C98B E98F5A', '26305F C86F8C FFB27A', 'C9B9E8'),
       2: ('23486B 2F6A7D 4C5F92', 'F2C14E F7DDA4 E6A15A', '1F3A66 7E6BB0 FFA98F', 'BFD9E8'),
       3: ('3D2F6B 5A3F86 2F4E86', 'F9A56B F6D08A E8845C', '2B2560 A85C9C FF9E7C', 'D9B4E6'),
       4: ('1F4A57 2C6B68 3E5A7C', 'F4B77B F9E0B0 E7926A', '123036 1F5A5C 2F7F7A', 'A9DACB'),
       5: ('33375E 4A4478 6A4A7E', 'FFC56E FFE3AE F09A62', '1B1F4A 6A4C93 E8799A', 'D6BCE4'),
       6: ('7A4A5E 94596A B0727A', 'FFB889 FFD9A8 FF9F7A', 'B04A3C E07A48 FFC97A', 'C98B8B'),
       7: ('7A4A5E 94596A B0727A', 'FFA98F FFD0AE FF8F7A', 'A02F50 E0607A FFB48A', 'C98B8B'),
       8: ('7A4A5E 94596A B0727A', 'FFC489 FFE4B4 FFAE6E', '9A6A2E D9A04A FFE48F', 'C98B8B'),
       9: ('7A4A5E 94596A B0727A', 'FFB889 FFE0B8 FF9F7A', '2E7A80 62B8A0 F7E4A4', 'C98B8B'),
       10: ('7A4A5E 94596A B0727A', 'FFBFA0 FFE0C4 FFA58A', '5A4AA0 A078C8 FFC4B8', 'C98B8B'),
       11: ('4E78C4 DCE6FA 6C93D8', 'FFD08A FFF1CF FFB56E', '6FA8E6 FFD9B8 FFF0C8', 'E6ECFF')}


def look(c):
    n, w, s, cord = PAL[c]
    L = lambda t: [lin(hexc(x)) for x in t.split()]
    v3 = lambda *a: np.array(a, F)
    P = dict(n=L(n), w=L(w), s=L(s), thread=lin(hexc('FFF0D6')), cordN=lin(hexc(cord)), cordW=lin(hexc('FFE2A0')), deep=lin(hexc('0E2A38' if c == 4 else '1B1C46')),
             sun=v3(1.35, .92, .66), fill=v3(.50, .56, .92), ground=v3(.30, .22, .42))
    if c == 0:
        P.update(thread=lin(hexc('FFFFFF')), cordW=lin(hexc('FFE7A8')), deep=lin(hexc('D79AB4')), sun=v3(1.1, .98, .86), fill=v3(.86, .88, 1), ground=v3(.80, .66, .74))
    if 6 <= c <= 10:
        P.update(thread=lin(hexc('FFE2C4')), cordW=lin(hexc('FFD9A8')), deep=lin(hexc('3A1F3C')), sun=v3(1.25, .95, .72), fill=v3(.62, .46, .66), ground=v3(.42, .22, .34))
    if c == 11:
        P.update(thread=lin(hexc('FFF6E4')), cordW=lin(hexc('FFE9B8')), deep=lin(hexc('2B4A86')), sun=v3(1.5, 1.12, .78), fill=v3(.62, .74, 1.02), ground=v3(.46, .36, .46))
    return P


SUN = np.array([.62, .5, .6], F)
SUN /= np.linalg.norm(SUN)

MAP = """
....................................
....................................
....................................
....................................
...................#####............
.................########...........
.........###....##########..........
.......#######..###########.........
......#########..............#####..
#.....#######...............########
##..........................########
####....................############
######.....######...################
########...######...######....######
########..........................##
#########.........................##
############...####............#####
####################################
####################################
####################################
""".strip().split('\n')


def read_map(path, x0, y0, w=36, h=20):
    rows, on = [], False
    for l in open(path):
        l = l.rstrip('\n')
        if l == '@map':
            on = True
        elif l.startswith('@') and on:
            break
        elif on:
            rows.append(l)
    rows = [r[x0:x0 + w].ljust(w, '-') for r in rows[y0:y0 + h]]
    return [''.join('#' if c in '#~X' else '.' for c in r) for r in rows]


def field(rows):
    """the engine's distance field: 8 samples per tile, outer corners rounded by 3, inner by 2 samples"""
    n = 8
    g = np.pad(np.array([[c == '#' for c in r] for r in rows]), 2, mode='edge')
    a = np.kron(g, np.ones((n, n), bool))

    def signed(a):
        return np.where(a, nd.distance_transform_edt(a) - .5, .5 - nd.distance_transform_edt(~a))
    a = signed(a) > 3
    a = signed(a) + 3 > -2
    d = np.clip((signed(a) - 2) / n, -1.6, 8).astype(F)
    k = np.array([.25, .5, .25])
    return nd.convolve1d(nd.convolve1d(d, k, 0), k, 1), 2


def bilinear(t, u, v):
    """t: H x W (x C), u across, v down in texels (centres at .5); wraps"""
    H, W = t.shape[:2]
    x, y = u - .5, v - .5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0).astype(F), (y - y0).astype(F)
    if t.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    a, b, c, d = (t[(y0 + j) % H, (x0 + i) % W] for j in (0, 1) for i in (0, 1))
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def frac(v):
    return v - np.floor(v)


def hash_id(i):
    """the three numbers the shader draws from a patch value: palette choice, ink and waking, lightness"""
    return frac(i * 7.31 + .13), frac(i * 13.7 + .57), frac(i * 29.3)


def background(w, h, sky):
    t = np.linspace(0, 1, h, dtype=F)[:, None] ** 1.1
    col = np.where(t < .55, sky[0] + (sky[1] - sky[0]) * (t / .55), sky[1] + (sky[2] - sky[1]) * ((t - .55) / .45))
    im = np.repeat(col[:, None, :], w, 1)
    x = np.linspace(0, w / PPT, w, dtype=F)
    Y = np.arange(h, dtype=F)[:, None] / PPT
    for k, (base, amp, f) in enumerate(((11.5, 1.6, .23), (14., 1.3, .31))):
        y = base + amp * np.sin(x * f + k * 2.1) + .5 * np.sin(x * f * 2.3 + k)
        m = np.clip((Y - y) * 20, 0, 1)[..., None]
        im = im * (1 - m * .8) + (sky[0] * .9 + sky[1] * .25) * (1 - .25 * k) * m * .8
    return im


def oi(im, x, y, s=PPT):
    """the hero, for scale: cream ! with ink outline, feet at (x, y) in tiles"""
    k = 4
    W = Image.new('RGBA', (int(1.4 * s) * k, int(1.6 * s) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(W)
    cx, by, u = W.width / 2, W.height - .1 * s * k, s * k

    def shape(g, col):
        d.ellipse([cx - (.14 + g) * u, by - .28 * u - g * u, cx + (.14 + g) * u, by + g * u], fill=col)
        d.polygon([(cx - (.21 + g) * u, by - 1.08 * u), (cx + (.21 + g) * u, by - 1.08 * u), (cx + (.085 + g) * u, by - .37 * u + g * u), (cx - (.085 + g) * u, by - .37 * u + g * u)], fill=col)
        d.ellipse([cx - (.21 + g) * u, by - 1.2 * u - g * u, cx + (.21 + g) * u, by - .94 * u + g * u], fill=col)
    shape(.055, (36, 28, 58, 255))
    shape(0, (255, 242, 216, 255))
    for e in (-.045, .085):
        d.ellipse([cx + (e - .028) * u, by - .97 * u, cx + (e + .028) * u, by - .89 * u], fill=(36, 28, 58, 255))
    W = W.resize((W.width // k, W.height // k), Image.LANCZOS)
    im.alpha_composite(W, (int(x * s - W.width / 2), int(y * s - W.height + .1 * s)))


def mix(a, b, t):
    return a + (b - a) * t


def render(shape, patch, course=1, state='numb', rows=None, w=1920, h=1080, ox=0., oy=0., hero=(), full=False, glow=True, soft=False):
    P = look(course)
    n = shape.shape[0]
    X, Y = np.meshgrid((np.arange(w, dtype=F) + .5) / PPT, (np.arange(h, dtype=F) + .5) / PPT)
    u, v = (X + ox) * n / 32, (Y + oy) * n / 32
    sh, pa = bilinear(shape, u, v), bilinear(patch, u, v)
    if full:
        d = np.full((h, w), 2.2, F)
        gx = gy = np.zeros((h, w), F)
    else:
        f, pad = field(rows or MAP)
        D = lambda x, y: bilinear(f, (x + pad) * 8, (y + pad) * 8)
        e = 1.6 / 8
        d = D(X, Y)
        gx, gy = (D(X + e, Y) - D(X - e, Y)) / (2 * e), (D(X, Y - e) - D(X, Y + e)) / (2 * e)     # y up, as in the game
    k = np.maximum(np.hypot(gx, gy), .35)
    ox_, oy_ = -gx / k, -gy / k
    near = patch[np.floor(v).astype(int) % n, np.floor(u).astype(int) % n, 0]
    r1, r2, r3 = hash_id(np.floor(near * 15 + .5) / 15)               # point sampled and snapped, as in the shader
    st = dict(numb=np.zeros_like(X), awake=np.ones_like(X)).get(state)
    if st is None:
        st = np.clip((X - 14 + 1.2 * np.sin(Y * .9)) / 8, 0, 1)
    # quilt wakes patch by patch, skin and flannel from the hills into the valleys
    wake = (sstep(.04, .8, st + (sh[..., 2] - .5) * .3 * (st > .02)) if soft else sstep(.12 + r2 * .5, .3 + r2 * .5, st))[..., None]
    i = np.where(r1 < .42, 0, np.where(r1 < .76, 1, 2))
    numb, warm = np.array(P['n'])[i], np.array(P['w'])[i]
    r2, r3 = r2[..., None], r3[..., None]
    col = mix(numb, warm, wake) * (.86 + .3 * r3)
    ink = np.where(r2 < .5, col * .66, mix(col, np.array([1, .96, .88], F), mix(.22, .5, wake)))
    col = mix(col, ink, pa[..., 1:2] * .75)
    puff = np.exp(-np.maximum(d - .17, 0) * 1.9)
    N = np.dstack([(sh[..., 0] * 2 - 1) * 1.15 + ox_ * puff * 1.05, (sh[..., 1] * 2 - 1) * 1.15 + oy_ * puff * 1.05, np.ones_like(d)])
    N /= np.sqrt((N * N).sum(-1, keepdims=True))
    lit = np.clip(N @ SUN, 0, 1)[..., None]
    light = mix(P['ground'], P['fill'], N[..., 1:2] * .5 + .5) + P['sun'] * (lit * lit * .55 + lit * .6)
    light *= mix(.5, 1, pa[..., 2:3])
    deep = np.clip((d - 1.1) / 4.5, 0, 1)[..., None]
    col = mix(col, P['deep'] * (.8 + .4 * r3), deep * .62 * (1 - wake * .5))
    light *= mix(1, .72, deep)
    c = col * light
    leak = wake * (.55 + .45 * np.sin(-X * .35 + near * 6.3))[..., None]
    thread = P['thread'] * (light * .8 + .1) + np.array([1, .62, .24], F) * leak * 1.5
    c = mix(c, thread, sh[..., 3:4] * mix(.5, .95, wake) * (1 - deep * .6))
    c += np.array([1, .5, .16], F) * pa[..., 3:4] * wake * .34 * (1 - deep * .5)
    if not full:
        tw = np.sin((X * gy + Y * gx) * 15 + (d - .09) * 22)[..., None]
        q = (.09 - d) / .09
        cn = np.dstack([ox_ * q, oy_ * q, np.full_like(d, .75)])
        cn /= np.sqrt((cn * cn).sum(-1, keepdims=True))
        cc = mix(P['cordN'], P['cordW'], wake) * (.82 + .18 * tw) * (mix(P['ground'], P['fill'], cn[..., 1:2] * .5 + .5) + P['sun'] * np.clip(cn @ SUN, 0, 1)[..., None] * 1.15)
        px = 1 / PPT
        inn = 1 - sstep(.185 - px, .185 + px, d)[..., None]
        c = mix(c, c * .62, (1 - sstep(.18, .34, d))[..., None] * (1 - inn))
        c = mix(c, cc, inn)
        a = sstep(-px * .75, px * .75, d)[..., None]
        sd = np.clip(1 + d / .55, 0, 1)
        bg = background(w, h, P['s']) * (1 - (sd * sd * .42)[..., None])
        c = bg * (1 - a) + c * a
    if glow:                                              # the game's bloom, roughly
        b = np.maximum(c - .92, 0)
        c = c + .55 * sum(nd.gaussian_filter(b, (s, s, 0)) for s in (3, 9, 24)) / 3
    img = Image.fromarray(to8(srgb(c))).convert('RGBA')
    for (x, y) in hero:
        oi(img, x, y)
    return img.convert('RGB')


if __name__ == '__main__':
    name = sys.argv[1]
    src = work if '--work' in sys.argv else out
    shape, patch = load(src(name + '_shape.png')), load_patch(src(name + '_patch.png'))
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    course = int(arg('--course', 1))
    state = arg('--state', 'numb')
    rows = None
    if '--map' in sys.argv:
        i = sys.argv.index('--map')
        rows = read_map(sys.argv[i + 1], int(sys.argv[i + 2]), int(sys.argv[i + 3]))
    im = render(shape, patch, course, state, rows, ox=float(arg('--ox', 0)), oy=float(arg('--oy', 0)), hero=[(13.5, 17.), (8.5, 6.4)] if rows is None and '--full' not in sys.argv else [], full='--full' in sys.argv, soft=name != 'quilt')
    im.save(work(arg('--out', f'{name}_{course}_{state}.png')))
