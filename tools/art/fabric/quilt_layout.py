"""The patchwork: which patch lies where, how it is printed and how it is quilted."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from layout import *


def make(seed=7):
    """returns the list of patches (see layout.build) with: tone/R value, print, quilting"""
    rng = np.random.default_rng(seed)
    # pieced blocks first: treats, spread far apart
    fixed = [(3, 2, 5, 5, 'cabin'), (19, 4, 4, 2, 'geese'), (27, 12, 3, 3, 'nine'), (11, 12, 4, 4, 'star'),
             (21, 19, 3, 3, 'pinwheel'), (2, 18, 2, 4, 'geese'), (13, 25, 4, 4, 'nine'), (27, 26, 4, 4, 'cabin')]
    best = None
    for t in range(40):
        r = pack(np.random.default_rng(seed * 1000 + t), fixed)
        if r is None:
            continue
        rects, grid = r
        small = sum(1 for a in rects if a[2] * a[3] <= 6 and a[4] is None)
        score = longest_line(grid) * 1.0 + small * .25
        if best is None or score < best[0]:
            best = (score, rects, grid, t)
    score, rects, grid, t = best
    net = Net()
    g = 0
    for (x, y, w, h, kind) in rects:
        g += 1
        if kind:
            block(net, kind, x, y, w, h, g, rng)
            continue
        c = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        u = rng.random()
        if u < .34 and w * h >= 12:
            # two wedges: a slanted cut through the field
            if w >= h:
                a = rng.uniform(.28, .5) * w
                b = rng.uniform(.5, .72) * w
                if rng.random() < .5:
                    a, b = b, a
                a, b = round(a * 8) / 8, round(b * 8) / 8
                net.add([c[0], (x + a, y), (x + b, y + h), c[3]], kind=None, group=g)
                net.add([(x + a, y), c[1], c[2], (x + b, y + h)], kind=None, group=g)
            else:
                a = rng.uniform(.28, .5) * h
                b = rng.uniform(.5, .72) * h
                if rng.random() < .5:
                    a, b = b, a
                a, b = round(a * 8) / 8, round(b * 8) / 8
                net.add([c[0], c[1], (x + w, y + a), (x, y + b)], kind=None, group=g)
                net.add([(x, y + b), (x + w, y + a), c[2], c[3]], kind=None, group=g)
        else:
            net.add(c, kind=None, group=g)
    orient(net)
    net.insert_joints()
    # big slow sway plus a hand-cut crookedness; pieced blocks were sewn by somebody careful
    ph = rng.uniform(0, 2 * np.pi, 12)
    k = 2 * np.pi / SIZE

    def warp(x, y):
        a = .42 * np.sin(k * (2 * y + x) + ph[0]) + .30 * np.sin(k * (3 * y - 2 * x) + ph[1]) + .16 * np.sin(k * (5 * x + y) + ph[2])
        b = .42 * np.sin(k * (2 * x - y) + ph[3]) + .30 * np.sin(k * (3 * x + 2 * y) + ph[4]) + .16 * np.sin(k * (5 * y - x) + ph[5])
        return a, b

    disp = crook(net, rng, warp, lambda f: .05 if f['kind'] else .30)
    patches = build(net, disp, rng)
    nb = neighbours(net)
    return patches, nb, dict(score=score, tries=t, rects=len(rects), net=net)


if __name__ == '__main__':
    import sys
    from PIL import Image, ImageDraw
    from common import work
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    pts, nb, info = make(seed)
    print('patches', len(pts), 'score', info['score'], 'rects', info['rects'])
    S = 30
    im = Image.new('RGB', (SIZE * S, SIZE * S), (90, 90, 120))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(1)
    for p in pts:
        col = tuple(int(v) for v in rng.integers(90, 235, 3))
        for ox in (-SIZE, 0, SIZE):
            for oy in (-SIZE, 0, SIZE):
                d.polygon([((x + ox) * S, (y + oy) * S) for x, y in p['poly']], fill=col, outline=(20, 20, 40))
    im.save(work('layout.png'))
