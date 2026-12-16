"""Patch layouts on a torus: crooked rectangles and wedges, pieced blocks, shared curved seams.

Units are tiles, x to the right, y DOWN (image rows). The torus is SIZE x SIZE tiles.
A patch is a closed polygon made of shared edges; every edge is a slightly bowed polyline that both
neighbours use, so there are no gaps and stitches can follow the true seam.
"""
import math
import numpy as np

SIZE = 32


def wrap(v):
    return v % SIZE


# ------------------------------------------------------------------------------------------------
# 1. exact packing of a torus with rectangles
# ------------------------------------------------------------------------------------------------

SIZES = {(3, 3): 5, (4, 3): 6, (3, 4): 6, (4, 4): 4, (5, 3): 3.4, (3, 5): 3, (2, 3): 2.2, (3, 2): 2.6,
         (4, 2): 1.8, (2, 4): 1.5, (5, 4): 2.4, (4, 5): 2, (5, 2): 1.0, (2, 5): .6, (2, 2): .35, (5, 5): .8}


def _runs(e):
    """length of the empty run through every empty cell, along axis 1, on a ring"""
    n = e.shape[1]
    out = np.zeros(e.shape, int)
    for r in range(e.shape[0]):
        row = e[r]
        if row.all():
            out[r] = n
            continue
        s = int(np.argmin(row))          # a taken cell: start of the ring
        run = []
        for i in range(1, n + 1):
            c = (s + i) % n
            if row[c]:
                run.append(c)
            elif run:
                out[r, run] = len(run)
                run = []
    return out


def pack(rng, fixed, steps=1500):
    """fixed: list of (x, y, w, h, kind). Returns rectangles (x, y, w, h, kind) that tile the torus exactly.
    Greedy at the tightest spot; when it jams, tear out the neighbourhood and sew again."""
    n = SIZE
    grid = np.full((n, n), -1)
    rects = {}
    count = [0]

    def cells(x, y, w, h):
        return np.ix_(np.arange(y, y + h) % n, np.arange(x, x + w) % n)

    def put(x, y, w, h, kind):
        k = count[0]
        count[0] += 1
        grid[cells(x, y, w, h)] = k
        rects[k] = (int(x) % n, int(y) % n, w, h, kind)

    for f in fixed:
        put(*f)
    sizes = list(SIZES)
    weights = np.array([SIZES[s] for s in sizes], float)
    weights /= weights.sum()
    for _ in range(steps):
        e = grid < 0
        if not e.any():
            return [rects[k] for k in sorted(rects)], grid
        h = _runs(e)
        v = _runs(e.T).T
        m = np.where(e, np.minimum(h, v), 99)
        y, x = np.argwhere(m == m.min())[rng.integers((m == m.min()).sum())]
        done = False
        if m[y, x] >= 2:
            for o in rng.choice(len(sizes), len(sizes), replace=False, p=weights):
                w, hh = sizes[o]
                # the cell may be any corner of the new rectangle
                for c in rng.permutation(4):
                    x0 = x if c % 2 == 0 else x - w + 1
                    y0 = y if c < 2 else y - hh + 1
                    ix = cells(x0, y0, w, hh)
                    if (grid[ix] >= 0).any():
                        continue
                    grid[ix] = 10 ** 6
                    # look only at the surroundings: nothing one cell thin may be left over
                    yy = np.arange(y0 - 2, y0 + hh + 2) % n
                    xx = np.arange(x0 - 2, x0 + w + 2) % n
                    ee = grid[np.ix_(yy, xx)] < 0
                    lone = (ee[1:-1, 1:-1] & ~ee[1:-1, :-2] & ~ee[1:-1, 2:]) | (ee[1:-1, 1:-1] & ~ee[:-2, 1:-1] & ~ee[2:, 1:-1])
                    if lone.any():
                        grid[ix] = -1
                        continue
                    put(x0, y0, w, hh, None)
                    done = True
                    break
                if done:
                    break
        if not done:
            near = np.unique(grid[cells(x - 2, y - 2, 5, 5)])
            for k in near:
                if k >= 0 and rects[k][4] is None:
                    grid[grid == k] = -1
                    del rects[k]
    return None


def longest_line(grid):
    """length of the longest straight seam, which is what makes a packing look like graph paper"""
    n = SIZE
    best = 0
    for g in (grid, grid.T):
        s = g != np.roll(g, 1, 0)
        for r in s:
            if r.all():
                return n
            run = 0
            for v in np.concatenate([r, r]):
                run = run + 1 if v else 0
                best = max(best, run)
    return best


# ------------------------------------------------------------------------------------------------
# 2. from rectangles to a net of shared, crooked, gently bowed seams
# ------------------------------------------------------------------------------------------------

def q(v):
    """hashable torus key of a point"""
    return (int(round((v[0] % SIZE) * 5040)) % (SIZE * 5040), int(round((v[1] % SIZE) * 5040)) % (SIZE * 5040))


class Net:
    """faces are lists of unwrapped corner points; T-joints are found and inserted automatically"""

    def __init__(self):
        self.faces = []   # dict(pts, kind, group, meta)

    def add(self, pts, **meta):
        self.faces.append(dict(pts=[tuple(map(float, p)) for p in pts], **meta))

    def insert_joints(self):
        """a corner of one face that lies on the side of another becomes a vertex of that side too"""
        keys = {}
        for f in self.faces:
            for p in f['pts']:
                keys[q(p)] = p
        allp = np.array([(k[0] / 5040., k[1] / 5040.) for k in keys])
        for f in self.faces:
            out = []
            n = len(f['pts'])
            corner = []
            for i in range(n):
                a = np.array(f['pts'][i])
                b = np.array(f['pts'][(i + 1) % n])
                out.append(tuple(a))
                corner.append(True)
                d = b - a
                L = np.hypot(*d)
                # every joint, in the copy of the torus next to a
                rel = (allp - a + SIZE / 2) % SIZE - SIZE / 2
                t = rel @ d / L ** 2
                off = np.abs(rel[:, 0] * d[1] - rel[:, 1] * d[0]) / L
                hit = np.where((off < 1e-3) & (t > 1e-4) & (t < 1 - 1e-4))[0]
                for j in hit[np.argsort(t[hit])]:
                    out.append(tuple(a + d * t[j]))
                    corner.append(False)
            f['pts'] = out
            f['corner'] = corner


def crook(net, rng, warp, jitter, straight=.82, rounds=6):
    """moves the vertices; a T-joint stays close to the line that runs through it"""
    disp = {}
    through = {}
    for f in net.faces:
        n = len(f['pts'])
        for i, p in enumerate(f['pts']):
            k = q(p)
            if k not in disp:
                w = warp(p[0], p[1])
                r = rng.uniform(-1, 1, 2) * jitter(f)
                disp[k] = np.array([w[0] + r[0], w[1] + r[1]])
            if not f['corner'][i]:
                a, b = f['pts'][i - 1], f['pts'][(i + 1) % n]
                through[k] = (p, a, b)
    for _ in range(rounds):
        new = {}
        for k, (p, a, b) in through.items():
            pa = np.array(a) + disp[q(a)]
            pb = np.array(b) + disp[q(b)]
            pp = np.array(p) + disp[k]
            d = pb - pa
            t = np.clip(((pp - pa) @ d) / (d @ d), .12, .88)
            line = pa + d * t
            new[k] = disp[k] + (line - pp) * straight
        disp.update(new)
    return disp


def build(net, disp, rng, bow=.035, step=.22):
    """turns faces into polylines that share bowed edges. Returns a list of patches."""
    curves = {}
    patches = []
    for f in net.faces:
        n = len(f['pts'])
        poly, side, corner_at = [], [], []
        s = -1
        for i in range(n):
            a, b = f['pts'][i], f['pts'][(i + 1) % n]
            if f['corner'][i]:
                s += 1
            pa = np.array(a) + disp.get(q(a), np.zeros(2))
            pb = np.array(b) + disp.get(q(b), np.zeros(2))
            dkey = (int(round((b[0] - a[0]) * 840)), int(round((b[1] - a[1]) * 840)))
            key = (q(a), q(b), dkey)
            rev = (q(b), q(a), (-dkey[0], -dkey[1]))
            L = np.hypot(*(pb - pa))
            m = max(2, int(math.ceil(L / step)))
            if rev in curves:
                c = curves[rev][::-1]
                c = c - c[0] + pa
            elif key in curves:
                c = curves[key] - curves[key][0] + pa
            else:
                t = np.linspace(0, 1, m + 1)
                nrm = np.array([-(pb - pa)[1], (pb - pa)[0]]) / max(L, 1e-6)
                b1, b2 = rng.normal(0, bow, 2) * min(L, 3.) * f.get('bow', 1.)
                off = b1 * np.sin(np.pi * t) + .45 * b2 * np.sin(2 * np.pi * t)
                c = pa + np.outer(t, pb - pa) + np.outer(off, nrm)
                curves[key] = c
            if f['corner'][i]:
                corner_at.append(len(poly))
            for p in c[:-1]:
                poly.append(p)
                side.append(s)
        poly = np.array(poly)
        side = np.array(side)
        side[side < 0] = side.max()      # only if the first point is no corner
        P = dict(f)
        P.update(poly=poly, side=side, corners=corner_at)
        patches.append(P)
    return patches


def area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return .5 * np.sum(x * np.roll(y, -1) - y * np.roll(x, -1))


def grain(poly, corners):
    """direction of the longest side, folded to -45..45 degrees"""
    c = poly[corners]
    d = np.roll(c, -1, 0) - c
    L = np.hypot(d[:, 0], d[:, 1])
    a = np.arctan2(d[:, 1], d[:, 0])
    k = np.argmax(L)
    g = (a[k] + np.pi / 4) % (np.pi / 2) - np.pi / 4
    return g


# ------------------------------------------------------------------------------------------------
# 3. pieced blocks
# ------------------------------------------------------------------------------------------------

def block(net, kind, x, y, w, h, group, rng):
    """cuts a rectangle into a traditional block. tone: 0..1 hint for the palette value"""
    def P(u, v):
        return (x + u * w, y + v * h)

    def add(pts, tone, **k):
        net.add([P(*p) for p in pts], kind=kind, group=group, tone=tone, small=True, bow=.35, **k)

    if kind == 'nine':
        a = [0, 1 / 3, 2 / 3, 1]
        for j in range(3):
            for i in range(3):
                add([(a[i], a[j]), (a[i + 1], a[j]), (a[i + 1], a[j + 1]), (a[i], a[j + 1])], (i + j) % 2)
    elif kind == 'cabin':
        # log cabin: a small square, then strips laid round it like bricks, light on two sides, dark on two
        n = 2
        c = 1 / (2 * n + 1.0)
        x0 = y0 = n * c
        x1 = y1 = 1 - n * c
        add([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 2)
        for r in range(n):
            add([(x0, y0 - c), (x1, y0 - c), (x1, y0), (x0, y0)], 0, ring=r)
            y0 -= c
            add([(x1, y0), (x1 + c, y0), (x1 + c, y1), (x1, y1)], 0, ring=r)
            x1 += c
            add([(x0, y1), (x1, y1), (x1, y1 + c), (x0, y1 + c)], 1, ring=r)
            y1 += c
            add([(x0 - c, y0), (x0, y0), (x0, y1), (x0 - c, y1)], 1, ring=r)
            x0 -= c
    elif kind == 'geese':
        # flying geese: big triangles one behind the other, small ones in the corners
        along = w >= h
        n = int(round((w / h if along else h / w) * 2))
        flip = rng.random() < .5
        for i in range(n):
            a, b = i / n, (i + 1) / n
            if flip:
                a, b = b, a
            tri = [(a, 0), (b, .5), (a, 1)]
            s1 = [(a, 0), (b, 0), (b, .5)]
            s2 = [(a, 1), (b, .5), (b, 1)]
            for t, pts in ((1, tri), (0, s1), (0, s2)):
                pts = pts if along else [(v, u) for u, v in pts]
                add(pts, t)
    elif kind == 'pinwheel':
        c = (.5, .5)
        q4 = [((0, 0), (.5, 0), (.5, .5), (0, .5)), ((.5, 0), (1, 0), (1, .5), (.5, .5)),
              ((.5, .5), (1, .5), (1, 1), (.5, 1)), ((0, .5), (.5, .5), (.5, 1), (0, 1))]
        for k, (p0, p1, p2, p3) in enumerate(q4):
            if k % 2 == 0:
                add([p0, p1, p2], 0)
                add([p0, p2, p3], 1)
            else:
                add([p0, p1, p3], 1 if k == 1 else 1)
                add([p1, p2, p3], 0)
    elif kind == 'star':
        # sawtooth star: square in the middle, eight points
        a, b = .25, .75
        add([(a, a), (b, a), (b, b), (a, b)], 2)
        for (cx, cy) in ((0, 0), (b, 0), (b, b), (0, b)):
            add([(cx, cy), (cx + a, cy), (cx + a, cy + a), (cx, cy + a)], 0)
        m = .5
        add([(a, 0), (b, 0), (m, a)], 0)
        add([(a, 0), (m, a), (a, a)], 1)
        add([(b, 0), (b, a), (m, a)], 1)
        add([(a, 1), (m, b), (b, 1)], 0)
        add([(a, b), (m, b), (a, 1)], 1)
        add([(m, b), (b, b), (b, 1)], 1)
        add([(0, a), (a, m), (0, b)], 0)
        add([(0, a), (a, a), (a, m)], 1)
        add([(a, m), (a, b), (0, b)], 1)
        add([(1, a), (1, b), (b, m)], 0)
        add([(b, a), (1, a), (b, m)], 1)
        add([(b, m), (1, b), (b, b)], 1)
    else:
        raise ValueError(kind)


def orient(net):
    for f in net.faces:
        p = np.array(f['pts'])
        if area(p) < 0:
            f['pts'] = f['pts'][::-1]


# ------------------------------------------------------------------------------------------------
# 4. neighbours and palette values
# ------------------------------------------------------------------------------------------------

def neighbours(net):
    """pairs of faces that share a piece of seam, with the shared length"""
    edges = {}
    for i, f in enumerate(net.faces):
        n = len(f['pts'])
        for j in range(n):
            a, b = f['pts'][j], f['pts'][(j + 1) % n]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ka, kb = q(a), q(b)
            edges.setdefault((min(ka, kb), max(ka, kb)), []).append((i, L))
    out = {}
    for v in edges.values():
        for a in range(len(v)):
            for b in range(a + 1, len(v)):
                i, j = v[a][0], v[b][0]
                if i != j:
                    k = (min(i, j), max(i, j))
                    out[k] = out.get(k, 0) + v[a][1]
    return out
