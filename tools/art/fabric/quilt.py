"""quilt_shape.png, quilt_patch.png: stuffed patchwork. Run:  python quilt.py [--quick] [--seed 7]"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
import quilt_layout
import dress as D
import fields
import prints
import micro
from drape import Sheet


def pins(n, dist, st, ks, kst, rs, rst, tst):
    """where thread holds the cloth down"""
    pin = (ks * np.exp(-(dist / rs) ** 2)).astype(F)
    targ = np.zeros((n, n), F)

    def f(i, ix, a, b):
        ln = st[i][3]
        d = np.hypot(np.maximum(np.abs(a) - ln / 2 + .03, 0), b)
        g = kst * np.exp(-(d / rst) ** 2)
        p = pin[ix]
        t = targ[ix]
        m = g > p
        t[m] = tst
        pin[ix] = np.maximum(p, g)
        targ[ix] = t
    fields.capsules(st, n, f)
    return pin, targ


def full_height(r, slope=.62, top=.95):
    """how high a patch of inner radius r is stuffed: small pieces are little pads, big ones proper cushions"""
    return top * (1 - np.exp(-np.maximum(r, 0) * slope / top))


def drape_quilt(patches, st, seed, quick, log=True, P=None):
    """gives every patch some slack (its character: smooth or gathered) and then as much stuffing as it needs"""
    P = dict(dict(B=6e-5, g0=.055, gs=.16, ls=.36, hmax=2.5, ks=12., kst=9., rs=.065, rst=.06, tst=.24, off=.25, puff=1.4,
                  hold=6., lo=.45, hi=1.4), **(P or {}))
    rng = np.random.default_rng(seed + 5)
    k = len(patches)
    spread = rng.uniform(.88, 1.14, k)
    pieced = np.array([bool(p['kind']) for p in patches])
    off = np.array([P['off'] if p.get('outline') else 0 for p in patches])
    quilted = np.array([p['quilting'] in ('lines', 'echo', 'cross', 'arcs', 'ties') for p in patches])
    gather = rng.uniform(P['lo'], P['hi'], k)
    gather[pieced] *= .45                        # pieces of blocks would be all wrinkle otherwise
    press = np.full(k, .008)
    press[pieced] = .03
    t0 = time.time()

    def stage(n, S, rs, rst, stiff):
        lab, dist, tx, ty = fields.raster(patches, n)
        pin, targ = pins(n, dist, st, P['ks'] * stiff, P['kst'] * stiff, rs, rst, P['tst'])
        vary = 1 + .25 * noise(n, 3.2, seed + 11)
        edge = np.exp(-dist / P['ls']) * (1 + .35 * noise(n, 1.1, seed + 12))
        hmax = np.full((n, n), P['hmax'], F)
        hold = (pin * F(P['hold'] / P['ks'])).astype(F)

        def go(steps, ramp=1., **kw):
            g0 = (P['g0'] * ramp * gather)[lab] * vary
            gt = (P['gs'] * ramp * gather)[lab] * edge
            g = [a.astype(F) for a in (g0 + gt * tx * tx, gt * tx * ty, g0 + gt * ty * ty)]
            return S.run(steps, g, press[lab].astype(F), hmax, pin, targ, hold, **kw)
        return lab, dist, go

    n = 1024
    S = Sheet(n, B=P['B'])
    S.h = (.02 + .004 * noise(n, .45, seed + 5, 2)).astype(F)
    lab, dist, go = stage(n, S, P['rs'], P['rst'], 1.)
    cnt = np.bincount(lab.ravel(), minlength=k)
    r = np.zeros(k)
    np.maximum.at(r, lab.ravel(), dist.ravel())
    want = full_height(r - .5 * off) * .58 * spread * P['puff']
    want = np.where(quilted, want * .78, want)
    rounds = 9 if quick else 18
    for it in range(rounds):
        h = go(20, min(1., .4 + .12 * it))
        mean = np.bincount(lab.ravel(), weights=h.ravel(), minlength=k) / np.maximum(cnt, 1)
        if it > 0:
            press *= np.clip(want / np.maximum(mean, 1e-3), .4, 2.) ** (1.3 if it < rounds - 4 else .7)
            press = np.clip(press, .0015, .20)
        if log and it % 4 == 3:
            print(f'  drape {it + 1}/{rounds}: max {h.max():.3f}, off target {np.abs(mean / want - 1).mean() * 100:.0f}%, '
                  f'stuffing {press.min():.4f}..{press.max():.3f}, {time.time() - t0:.0f} s', flush=True)
    h = go(60, log=60 if log else 0)
    if quick:
        return h, S.u, S.v, lab, dist
    # finer grid: crisper seams and stitches
    m = 2048
    S2 = Sheet(m, B=P['B'] * .8)
    S2.h, S2.u, S2.v = (upsample(a, m) for a in (S.h, S.u, S.v))
    lab, dist, go = stage(m, S2, P['rs'] * .75, P['rst'] * .85, 1.2)
    h = go(160, log=80)
    print(f'  drape done, {time.time() - t0:.0f} s', flush=True)
    return h, S2.u, S2.v, lab, dist


def build(seed=7, quick=False, params=None):
    t0 = time.time()
    patches, nb, info = quilt_layout.make(seed)
    patches, st = D.dress(patches, nb, seed + 1)
    npl = sum(p['print'] == 'plain' for p in patches)
    print(f'{len(patches)} patches, {npl} plain, {len(st)} stitches', flush=True)
    h, ux, uy, lab, dist = drape_quilt(patches, st, seed, quick, P=params)
    n, k = 2048, 2
    shape, patch = micro.finish(patches, st, h, ux, uy, n, k if not quick else 1, seed)
    print(f'quilt built in {time.time() - t0:.0f} s', flush=True)
    return shape, patch


if __name__ == '__main__':
    quick = '--quick' in sys.argv
    seed = int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 7
    shape, patch = build(seed, quick)
    where = work if quick or '--test' in sys.argv else out
    save(where('quilt_shape.png'), shape)
    save_patch(where('quilt_patch.png'), patch)
