"""ribbon.png (512 x 64, tiles horizontally). Pure numpy.
   python -I small.py [--work]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import scipy.ndimage as nd
from common import *
from prints import rnd, cov

TAU = 2 * np.pi
LIGHT = np.array([.62, .5, .6], F) / np.linalg.norm([.62, .5, .6])


def bleed(rgb, alpha, floor=.004):
    """transparent pixels take the colour of the nearest visible one, so that filtering never shows a fringe"""
    solid = alpha > floor
    d, (iy, ix) = nd.distance_transform_edt(~solid, return_indices=True)
    out = rgb[iy, ix]
    k = .6
    soft = np.dstack([nd.gaussian_filter(out[..., c], 2.5) for c in range(3)])
    return np.where(solid[..., None], rgb, out * k + soft * (1 - k))


def pnoise1(x, period, n, seed):
    """periodic smooth noise along x: n random values per period"""
    t = x / period * n
    i = np.floor(t)
    f = t - i
    f = f * f * (3 - 2 * f)
    return rnd(i % n, 0 * i, seed) * (1 - f) + rnd((i + 1) % n, 0 * i, seed) * f


def ribbon(path, k=6):
    """satin with a folded upper edge, a row of tiny holes and a scalloped lower edge, light from the upper right, neutral grey"""
    W, H = 512 * k, 64 * k
    x, y = np.meshgrid((np.arange(W, dtype=F) + .5) / k, (np.arange(H, dtype=F) + .5) / k)
    top, base, sc = 3.5, 47.0, 32.0                        # upper edge, where the scallops start, width of a scallop
    sway = 1.0 * np.sin(x * TAU / 512 * 2 + 1.1) + .6 * np.sin(x * TAU / 512 * 5 + .4)
    u = np.abs((x / sc) % 1 - .5) * sc                     # distance from the middle of a scallop
    r = sc * .5 + .6
    arc = np.sqrt(np.clip(r * r - u * u, 0, None)) * .80
    low = base + arc - 1.2 + sway * .4                     # lower edge
    sd = np.maximum(top + sway * .35 - y, y - low)         # negative inside
    hole = np.hypot(u, (y - (base + 3.6 + sway * .4))) - 2.5
    sd = np.maximum(sd, -hole)
    a = cov(sd, .75 / 1.0)
    # relief: lazy vertical folds that die out at the upper edge, a rolled hem on top, beaded scallops below
    v = np.clip((y - top) / (base + 8 - top), 0, 1)
    fold = (np.sin(x * TAU / 128 + .9 * np.sin(x * TAU / 512 + 1) + v * .7) * 1.5
            + np.sin(x * TAU / (512 / 9) + 2.1 + v * .8) * .85 + np.sin(x * TAU / (512 / 21) + 4.0 - v) * .30)
    h = fold * (.30 + .70 * v) * 1.9
    hem = np.clip(1 - np.abs(y - top - 4.6) / 4.4, 0, 1)
    h += 3.2 * np.sqrt(np.clip(1 - (1 - hem) ** 2, 0, 1)) * (1 - .0 * v)
    d_low = np.clip(low - y, 0, 99)
    bead = np.clip(1 - np.abs(d_low - 2.1) / 2.1, 0, 1)
    purl = .62 + .38 * np.abs(np.sin((x + (y - base) * .25) * np.pi / 3.2))
    h += 2.3 * np.sqrt(np.clip(1 - (1 - bead) ** 2, 0, 1)) * purl
    ring = np.clip(1 - np.abs(hole - 1.3) / 1.5, 0, 1)
    h += 1.3 * ring
    # running stitch that holds the hem
    s = (x / 16) % 1
    st = cov(np.hypot(np.maximum(np.abs(s - .5) * 16 - 4.0, 0), y - top - 10.6 - sway * .3) - 1.15, .6)
    h += st * 1.2
    gy, gx = np.gradient(nd.gaussian_filter(h, k * .35, mode=('nearest', 'wrap')), 1 / k)
    # satin: long floats run along the ribbon, so the shine spreads up and down
    float_ = (pnoise1(y + 0 * x, 64, 40, 3.) - .5) * .07
    nx, ny = -gx * .62, gy * .62 + float_
    i = 1 / np.sqrt(1 + nx * nx + ny * ny)
    nx, ny, nz = nx * i, ny * i, i
    dif = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    hx, hy, hz = LIGHT[0], LIGHT[1], LIGHT[2] + 1
    L = np.sqrt(hx * hx + hy * hy + hz * hz)
    along = nx * hx / L + .18 * ny * hy / L + nz * hz / L
    shine = np.clip(along, 0, 1) ** 16
    # the ribbon bulges a little between hem and scallops: a band of light that rises and sinks with the folds
    mid = .34 + .09 * np.sin(x * TAU / 128 + .9 * np.sin(x * TAU / 512 + 1) + 1.2) + .05 * np.sin(x * TAU / (512 / 9) + 1)
    band = np.exp(-((v - mid) / .20) ** 2) * (.35 + .65 * np.clip(along, 0, 1) ** 7)
    ao = .90 + .10 * sstep(-2.6, 1.2, h)
    ao *= 1 - .26 * np.exp(-((y - top - 9.6) / 1.5) ** 2)
    ao *= 1 - .26 * np.exp(-((d_low - 5.0) / 1.4) ** 2) * (hole > 2)
    thr = .985 + .015 * rnd(np.floor(y * 1.0), np.floor(x / 23 + rnd(np.floor(y), 1., 4.) * 9) % 22, 8.)
    g = (.50 + .56 * dif ** 1.35 + .38 * shine ** 1.5 * (1 - .5 * bead) + .30 * band * (1 - bead) * (1 - hem)) * ao * thr
    g = g * (1 - .05 * v) + st * .08 + .06 * bead + .05 * ring
    g = np.where(g > .88, .88 + .12 * (1 - np.exp(-(g - .88) / .12)), g)      # soft shoulder: bright satin without burnt patches
    g = np.clip(g, 0, 1)
    # premultiplied reduction
    al = down(a, k)
    c = down(g * a, k) / np.maximum(al, 1e-4)
    rgb = np.dstack([c * 1.0, c * .995, c * .985]).clip(0, 1)
    al = np.where(al < .004, 0, al)
    # bleed with wrap so that the tile edge stays clean
    R = bleed(np.hstack([rgb, rgb, rgb]), np.hstack([al, al, al]))[:, 512:1024]
    save(path, np.dstack([R, al]))


if __name__ == '__main__':
    ribbon((work if '--work' in sys.argv else out)('ribbon.png'))
