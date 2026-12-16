"""Builds the countryside of one parallax layer as data: hills, patchwork, inflated cloth, stitches and the places where things stand.

    python field.py mid [--res 64] [--no-sim]

Everything is periodic in x with the width of the strip. Writes .work/art/land/cache/<layer>.npz for hills.py (Blender)."""
import argparse, os, sys, time
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prints
import quilt
from layers import LAYERS

TAU = 2 * np.pi
WRAP = ("nearest", "wrap")


# ---------------------------------------------------------------- noise

def periodic_noise(x, y, cell, W, seed):
    """Smooth noise, about -1..1, periodic in x."""
    rng = np.random.default_rng(seed)
    nx = max(1, round(W / cell))
    ny = int((y.max() - y.min()) / cell) + 8
    g = rng.uniform(-1, 1, (ny, nx))
    g = np.concatenate([g[:, -4:], g, g[:, :5]], 1)
    u = (x % W) / W * nx + 4
    v = (y - y.min()) / cell + 2
    return ndi.map_coordinates(g, [v, u], order=3, mode="nearest") * 1.4


# ---------------------------------------------------------------- the ground

def ground(L, x, y):
    """Height of the hills under the quilt: round cushions with a long front and a short back, melted into each other."""
    W = L["W"]
    xx = x + L.get("skew", .5) * periodic_noise(x, y, L.get("skew_cell", 6.), W, L["seed"])
    k = L.get("melt", .22)
    s = np.ones_like(x)  # the plain, height 0
    for cx, cy, ax, front, back, a, turn in L["hills"]:
        dx = (xx - cx + W / 2) % W - W / 2
        dy = y - cy - turn * dx - .03 * dx * dx * (5.5 / ax)
        b = np.where(dy < 0, front, back)
        r2 = (dx / ax) ** 2 + (dy / b) ** 2
        s += np.exp(np.minimum(a * (1 - r2 ** .95), 8) / k)
    z = k * np.log(s)
    z += L.get("lumps", .1) * periodic_noise(x, y, L.get("lump_cell", 3.6), W, L["seed"] + 1)
    # behind the last hills the country falls away, so that no straight horizon shows
    last = max(h[1] for h in L["hills"]) + .6
    return z - .22 * np.maximum(y - last, 0) ** 2


# ---------------------------------------------------------------- the patchwork

PRINTS = [("plain", 9), ("furrows", 3), ("stripes_thin", 2.5), ("stripes_broad", 1.5), ("stripes_awning", .8), ("gingham", 1.6), ("dots_small", 2), ("dots_big", 1.2),
          ("flowers", 1.5), ("crosses", 1.5), ("chevrons", 1.2), ("leaves", 1.4), ("plaid", .9), ("stars", .9), ("waves", 1.2), ("sprigs", 1.6)]


def chance(key, salt):
    """A number 0..1 that belongs to a patch, whatever the resolution."""
    v = np.sin(np.asarray(key, float) * 12.9898 + salt * 78.233) * 43758.5453
    return v - np.floor(v)


def patchwork(L, x, y, z, rng):
    """Cuts the country into fields. Returns the patch number per sample and the cloth coordinates."""
    W, ny, nx = L["W"], *x.shape
    step = W / nx
    zx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * step)
    zy = np.gradient(z, step, axis=0)
    # fields get narrower towards the top of a hill and their rows sag round it
    soft = L.get("soft", .5) / step
    u = x - L.get("pinch", 1.5) * ndi.gaussian_filter(zx, soft, mode=WRAP) + L.get("wander", .35) * periodic_noise(x, y, L.get("wander_cell", 3.1), W, L["seed"] + 2)
    w = y - L.get("sag", .5) * ndi.gaussian_filter(zy, soft, mode=WRAP) + L.get("wander", .35) * .8 * periodic_noise(x, y, L.get("wander_cell", 3.1) * 1.2, W, L["seed"] + 3)

    size, depth = L["patch"]
    rows = [L["y0"] - 6.]
    while rows[-1] < L["y1"] + 8:
        rows.append(rows[-1] + depth * rng.uniform(.72, 1.3))
    rows = np.array(rows)
    ident = np.zeros(x.shape, np.int32)
    un, wn = np.zeros(x.shape, np.float32), np.zeros(x.shape, np.float32)
    r = np.clip(np.searchsorted(rows, w.ravel()) - 1, 0, len(rows) - 2).reshape(x.shape)
    for k in range(len(rows) - 1):
        m = r == k
        n = max(3, round(W / size * rng.uniform(.85, 1.15)))
        gaps = rng.uniform(.55, 1.5, n)
        cut = np.cumsum(gaps) / gaps.sum() * W + rng.uniform(0, W)
        slant = rng.normal(0, .22, n) * size * .5
        if not m.any():
            continue
        t = (w[m] - rows[k]) / (rows[k + 1] - rows[k])
        uu = u[m]
        pos = np.stack([(uu - cut[j] - slant[j] * (t - .5)) % W for j in range(n)]).astype(np.float32)  # distance to the right of cut j
        which = pos.argmin(0)
        left = np.take_along_axis(pos, which[None], 0)[0]
        right = np.take_along_axis((-pos) % W, ((which + 1) % n)[None], 0)[0]
        un[m] = left / np.maximum(left + right, 1e-6)
        wn[m] = t
        ident[m] = (k * 100 + which) * 16
    # cut some of the fields again
    ids, inv = np.unique(ident, return_inverse=True)
    inv = inv.reshape(x.shape)
    cuts = np.searchsorted(np.cumsum(L.get("cuts", [.55, .17, .14, .08, .06])), chance(ids, 1)).clip(0, 4)
    at = .36 + .28 * chance(ids, 2)
    tilt = -.18 + .36 * chance(ids, 3)
    kind, a, b = cuts[inv], at[inv], tilt[inv]
    sub = np.zeros(x.shape, np.int32)
    sub = np.where(kind == 1, (un > a + b * (wn - .5)).astype(np.int32), sub)
    sub = np.where(kind == 2, (wn > a + b * (un - .5)).astype(np.int32), sub)
    sub = np.where(kind == 3, (un - .5 > (wn - .5) * np.sign(b)).astype(np.int32) + 2, sub)
    q = (un > .5).astype(np.int32) + 2 * (wn > .5)
    sub = np.where(kind == 4, q + 4, sub)
    return ident + sub, u, w, rows


def smooth_path(pts, step=.02):
    """Spline through plan points, evenly sampled."""
    p = np.asarray(pts, float)
    t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    s = CubicSpline(t, p, bc_type="natural")
    q = s(np.linspace(0, t[-1], int(t[-1] / step * 2)))
    l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    k = np.arange(0, l[-1], step)
    return np.stack([np.interp(k, l, q[:, i]) for i in (0, 1)], 1)


def layout(L, R):
    """Ground and patches on a grid of R samples per unit."""
    W = L["W"]
    nx = int(W * R)
    ny = int(np.ceil((L["y1"] - L["y0"]) * R / 32) * 32)
    x, y = np.meshgrid(np.arange(nx) / R, L["y0"] + np.arange(ny) / R)
    z = ground(L, x, y)
    ident, u, w, rows = patchwork(L, x, y, z, np.random.default_rng(L["seed"] + 10))
    lane = np.zeros(x.shape, bool)
    for q, (half, pts) in enumerate(L.get("lanes", [])):
        path = smooth_path(pts)
        tree = cKDTree(np.concatenate([path + [k * W, 0] for k in (-1, 0, 1)]))
        m = (y > path[:, 1].min() - 1) & (y < path[:, 1].max() + 1)
        dist, _ = tree.query(np.stack([x[m], y[m]], 1), distance_upper_bound=1.)
        hit = dist < half
        ident[m] = np.where(hit, 10 ** 7 + q, ident[m])
        lane[m] |= hit
    keys, lab = np.unique(ident, return_inverse=True)
    lab = lab.reshape(x.shape).astype(np.int32)
    # crumbs: a patch may only have one piece, and a decent size
    for _ in range(2):
        bad = np.zeros(x.shape, bool)
        objs = ndi.find_objects(lab + 1)
        for k, ob in enumerate(objs):
            if ob is None:
                continue
            m = lab[ob] == k
            c, n = ndi.label(m)
            if n == 0:
                continue
            sizes = ndi.sum_labels(m, c, np.arange(1, n + 1))
            wraps = ob[1].start == 0 and ob[1].stop == nx
            for j, sz in enumerate(sizes):
                small = sz < L.get("crumb", .035) * R * R * L["patch"][0] * L["patch"][1]
                if small or (not wraps and j != sizes.argmax()):
                    bad[ob] |= c == j + 1
        bad &= ~lane
        if not bad.any():
            break
        pad = int(2 * R)
        ext = np.concatenate([bad[:, -pad:], bad, bad[:, :pad]], 1)
        idx = ndi.distance_transform_edt(ext, return_distances=False, return_indices=True)[:, :, pad:-pad]
        lab = lab[idx[0], (idx[1] - pad) % nx]
        left, lab = np.unique(lab, return_inverse=True)
        keys, lab = keys[left], lab.reshape(x.shape).astype(np.int32)
    seam = lab != np.roll(lab, -1, 1)
    seam[:-1] |= lab[:-1] != lab[1:]
    pad = int(2.2 * R)
    wide = np.concatenate([seam[:, -pad:], seam, seam[:, :pad]], 1)
    d = ndi.distance_transform_edt(~wide)[:, pad:-pad] / R
    d = ndi.gaussian_filter(d, .6, mode=WRAP).astype(np.float32)
    lanes = np.unique(lab[lane])
    beside = np.unique(lab[ndi.binary_dilation(np.isin(lab, lanes), iterations=3)]) if len(lanes) else lanes
    return dict(x=x, y=y, z=z, u=u, w=w, rows=rows, lab=lab, seam=seam, d=d, lanes=lanes, beside=beside, keys=keys)


# ---------------------------------------------------------------- stitches

def contours(f, level):
    """Closed and open level lines of a small image, as lists of (row, column) points."""
    a = f - level
    s = a > 0
    links = {}

    def cross(i0, j0, i1, j1):
        t = a[i0, j0] / (a[i0, j0] - a[i1, j1])
        return i0 + (i1 - i0) * t, j0 + (j1 - j0) * t

    code = s[:-1, :-1] * 1 + s[:-1, 1:] * 2 + s[1:, 1:] * 4 + s[1:, :-1] * 8
    # edges of a cell: 0 top, 1 right, 2 bottom, 3 left
    table = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 2), (1, 0)], 6: [(0, 2)], 7: [(3, 2)],
             8: [(2, 3)], 9: [(2, 0)], 10: [(0, 3), (2, 1)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)]}
    pts = {}
    for i, j in zip(*np.nonzero((code > 0) & (code < 15))):
        name = [(i, j, 0), (i, j + 1, 1), (i + 1, j, 0), (i, j, 1)]
        ends = [(i, j, i, j + 1), (i, j + 1, i + 1, j + 1), (i + 1, j, i + 1, j + 1), (i, j, i + 1, j)]
        for p, q in table[int(code[i, j])]:
            for e in (p, q):
                if name[e] not in pts:
                    pts[name[e]] = cross(*ends[e])
            links[name[p]] = name[q]
    out = []
    while links:
        k, line = next(iter(links)), []
        while k in links:
            line.append(pts[k])
            k = links.pop(k)
        line.append(pts[k])
        if len(line) > 12:
            out.append(np.array(line))
    return out


def sample(a, r, c):
    """Bilinear lookup in a grid that is periodic in its columns."""
    ny, nx = a.shape[-2:]
    r = np.clip(r, 0, ny - 1.001)
    i, j = np.floor(r).astype(int), np.floor(c).astype(int)
    fr, fc = r - i, c - j
    j0, j1 = j % nx, (j + 1) % nx
    return (a[..., i, j0] * (1 - fc) + a[..., i, j1] * fc) * (1 - fr) + (a[..., i + 1, j0] * (1 - fc) + a[..., i + 1, j1] * fc) * fr


def stitch_lines(L, f, R):
    """Where needle and thread went: pieces of (row, column, patch) lines, one per stitch, already cut to length."""
    lab, d, base = f["lab"], f["d"], np.stack([f["x"], f["y"], f["z"]])
    ny, nx = lab.shape
    ln, gap, inset = L["stitch"]["length"], L["stitch"]["gap"], L["stitch"]["inset"]
    ext = np.concatenate([lab, lab[:, : nx // 2]], 1)
    dx = np.concatenate([d, d[:, : nx // 2]], 1)
    out = []
    objs = ndi.find_objects(lab + 1)
    for k, ob in enumerate(objs):
        if ob is None:
            continue
        c0, c1 = ob[1].start, ob[1].stop
        if c0 == 0 and c1 == nx:  # over the border: look at it in the extended picture
            cols = np.nonzero((lab == k).any(0)[nx // 4:])[0] + nx // 4
            c0, c1 = cols.min(), nx + np.nonzero((lab == k).any(0)[: nx // 2])[0].max() + 1
        rng = np.random.default_rng(int(chance(f["keys"][k], 7) * 1e9))
        if k in f["lanes"] or rng.uniform() > L["stitch"]["share"]:
            continue
        r0, r1 = max(ob[0].start - 2, 0), min(ob[0].stop + 2, ny)
        c0 = max(c0 - 2, 0)
        m = ext[r0:r1, c0:c1 + 2] == k
        g = np.where(m, dx[r0:r1, c0:c1 + 2], 0)
        g = ndi.gaussian_filter(g, .02 * R)
        top = g.max()
        levels = [inset]
        if top > .55 and rng.uniform() < L["stitch"]["echo"]:
            levels += list(np.arange(inset + .24, top - .12, .24))
        for lv in levels:
            if top < lv * 1.25:
                continue
            for line in contours(g, lv):
                line = line + [r0, c0]
                p = sample(base, line[:, 0], line[:, 1])
                p[0] = line[:, 1] / R  # do not jump at the border
                s = np.concatenate([[0], np.cumsum(np.sqrt((np.diff(p, axis=1) ** 2).sum(0)))])
                if s[-1] < 3 * (ln + gap):
                    continue
                n = max(2, round(s[-1] / (ln + gap)))
                pitch = s[-1] / n
                at = (np.arange(n) + .5) * pitch + rng.normal(0, .07, n) * ln
                half = ln * .5 * rng.uniform(.82, 1.12, n)
                t = np.linspace(-1, 1, 7)
                q = np.clip(at[:, None] + half[:, None] * t, 0, s[-1])
                rr, cc = np.interp(q, s, ndi.gaussian_filter1d(line[:, 0], 2, mode="nearest")), np.interp(q, s, ndi.gaussian_filter1d(line[:, 1], 2, mode="nearest"))
                out += [(rr[a], cc[a], k, False) for a in range(n)]
    # one line of big stitches down the middle of every lane
    for k, (half, pts) in enumerate(L.get("lanes", [])):
        path = smooth_path(pts)
        line = np.stack([(path[:, 1] - L["y0"]) * R, path[:, 0] * R], 1)
        p = sample(base, line[:, 0], line[:, 1])
        p[0] = line[:, 1] / R
        s = np.concatenate([[0], np.cumsum(np.sqrt((np.diff(p, axis=1) ** 2).sum(0)))])
        long = L["stitch"].get("lane", 1.7) * ln
        n = int(s[-1] / (long * 1.75))
        q = np.clip(((np.arange(n) + .5) / n * s[-1])[:, None] + .5 * long * np.linspace(-1, 1, 7), 0, s[-1])
        rr, cc = np.interp(q, s, line[:, 0]), np.interp(q, s, line[:, 1])
        which = lab[np.clip(np.round(rr[:, 3]).astype(int), 0, ny - 1), np.round(cc[:, 3]).astype(int) % nx]
        out += [(rr[a], cc[a], which[a], True) for a in range(n) if 3 < rr[a].min() and rr[a].max() < ny - 4 and which[a] in f["lanes"]]
    rr = np.array([o[0] for o in out]); cc = np.array([o[1] for o in out])
    # nothing longer than a stitch can be
    p = sample(base, rr.ravel(), cc.ravel()).reshape(3, *rr.shape)
    p[0] = cc / R
    size = np.sqrt((np.diff(p, axis=2) ** 2).sum(0)).sum(1)
    ok = (size < 2.6 * ln) & (size > .4 * ln)
    return rr[ok], cc[ok], np.array([o[2] for o in out])[ok], np.array([o[3] for o in out])[ok]


def thread(rr, cc, pos, nrm, R, radius, sides=6, proud=.75):
    """A little sausage of yarn for every stitch; both ends dive into the cloth."""
    n, m = rr.shape
    off = pos.copy()
    off[0] -= np.arange(pos.shape[2]) / R  # sideways shift only: x itself jumps at the border
    p = sample(off, rr.ravel(), cc.ravel()).reshape(3, n, m)
    p[0] += cc / R
    nn = sample(nrm, rr.ravel(), cc.ravel()).reshape(3, n, m)
    nn = nn.mean(2, keepdims=True) * .6 + nn * .4
    nn /= np.linalg.norm(nn, axis=0)
    # pull the line straight a little: thread is stiffer than cloth
    chord = p[:, :, :1] + (p[:, :, -1:] - p[:, :, :1]) * np.linspace(0, 1, m)
    p = .5 * p + .5 * chord
    t = np.gradient(p, axis=2)
    t /= np.linalg.norm(t, axis=0) + 1e-9
    side = np.cross(t, nn, axis=0)
    side /= np.linalg.norm(side, axis=0) + 1e-9
    e = np.linspace(-1, 1, m)
    radius = np.broadcast_to(radius, (n,))[:, None]
    lift = radius * (proud - 1.5 * np.abs(e) ** 5)
    rad = radius * np.sqrt(np.clip(1 - (np.abs(e) * .97) ** 6, 0, 1))
    c = p + nn * lift
    a = np.arange(sides) / sides * TAU
    ring = c[:, :, :, None] + (side[..., None] * np.cos(a) + nn[..., None] * np.sin(a)) * rad[None, :, :, None]
    co = ring.transpose(1, 2, 3, 0).reshape(-1, 3)
    i, j, k = np.meshgrid(np.arange(n), np.arange(m - 1), np.arange(sides), indexing="ij")
    v = lambda j, k: (i * m + j) * sides + k % sides
    faces = np.stack([v(j, k), v(j, k + 1), v(j + 1, k + 1), v(j + 1, k)], -1).reshape(-1, 4)
    return co.astype(np.float32), faces.astype(np.int32)


# ---------------------------------------------------------------- all together

def build(name, res=None, sim=True):
    L = LAYERS[name]
    t0 = time.time()
    R = res or L["res"]
    W = L["W"]
    f = layout(L, R)
    x, y, z, u, w, lab, seam, d = (f[k] for k in ("x", "y", "z", "u", "w", "lab", "seam", "d"))
    n = lab.max() + 1
    ny, nx = x.shape
    print(f"{name}: {nx} x {ny}, {n} patches, {time.time() - t0:.1f}s")
    base = np.stack([x, y, z]).astype(np.float32)
    is_lane = np.isin(np.arange(n), f["lanes"])

    # the width of a patch decides how fat it gets
    fat = ndi.maximum(d, lab, np.arange(n))
    puff = L["puff"]
    reach = np.clip(fat, .12, 1.2)[lab]
    prof = np.clip(d / reach, 0, 1)
    loft = puff * np.clip(reach / .8, .3, 1.15) * np.sqrt(np.clip(1 - (1 - prof) ** 2.2, 0, 1))
    loft = np.where(is_lane[lab], .05 * np.clip(d / .06, 0, 1) ** .5, loft)
    loft = ndi.gaussian_filter(loft, .012 * R, mode=WRAP)
    excess = L["excess"][0] + L["excess"][1] * np.exp(-d / L["excess"][2])
    excess = np.where(is_lane[lab], .01, excess)

    rr, cc, sp, sl = stitch_lines(L, f, R)
    print(f"  {len(rr)} stitches {time.time() - t0:.1f}s")

    # seams run between the samples: move the samples next to a seam onto the line
    s = seam.astype(np.float32)
    sig = 2.2
    den = ndi.gaussian_filter(s, sig, mode=WRAP) + 1e-6
    ii, jj = np.mgrid[:ny, :nx].astype(np.float32)
    gi = ndi.gaussian_filter(s * ii, sig, mode=WRAP) / den - ii
    cj = [ndi.gaussian_filter(s * fn(jj * TAU / nx), sig, mode=WRAP) / den for fn in (np.cos, np.sin)]
    gj = np.arctan2(cj[1], cj[0]) * nx / TAU - jj
    gj = (gj + nx / 2) % nx - nx / 2
    gi, gj = np.clip(gi, -1.5, 1.5), np.clip(gj, -1.5, 1.5)
    zy, zx = np.gradient(z)
    pin = np.stack([gj / R, gi / R, gi * zy + gj * zx]).astype(np.float32) * seam

    if sim:
        # stitches hold the cloth down
        sewn = seam.copy()
        held = np.zeros((ny, nx), np.float32)
        depth = L["stitch"].get("depth", 0)
        if depth:
            t = np.linspace(0, 6, 25)
            a = np.arange(7)
            i = np.round(np.stack([np.interp(t, a, q) for q in rr])).astype(int).clip(0, ny - 1)
            j = np.round(np.stack([np.interp(t, a, q) for q in cc])).astype(int) % nx
            sewn[i, j] = True
            held[i, j] = depth
            held *= ~seam
        nrm = quilt.normals(base, W)
        pin = pin + nrm * (loft * held)
        lv = [(4, 120, 14), (2, 60, 12), (1, 24, 8)]
        if R >= 128:
            lv = [(8, 120, 14), (4, 70, 12), (2, 40, 10), (1, 12, 8)]
        if R >= 256:
            lv = [(16, 120, 14), (8, 80, 12), (4, 50, 10), (2, 24, 8), (1, 6, 6)]
        pos = quilt.inflate(base, sewn, excess.astype(np.float32), loft.astype(np.float32), W, levels=lv, noise=L.get("noise", .01), seed=L["seed"],
                            push=.05, damp=.88, shear=.6, bend=L.get("bend", .35), squash=1., floor=-.01, pin=pin)
    else:
        pos = base + quilt.normals(base, W) * loft
    print(f"  inflated {time.time() - t0:.1f}s")

    nrm = quilt.normals(pos, W)
    st = L["stitch"]
    sco, sfa = thread(rr, cc, pos, nrm, R, st["radius"] * np.where(sl, 1.35, 1.))

    # ------------------------------------------------ which cloth is every patch made of
    names = [p for p, _ in PRINTS]
    pw = np.array([p for _, p in PRINTS]); pw = pw / pw.sum()
    keys = f["keys"]
    kinds = np.searchsorted(np.cumsum(pw), chance(keys, 11)).clip(0, len(names) - 1)
    kinds[is_lane] = 0
    ang = np.array([0, 0, 0, np.pi / 2, np.pi / 2, np.pi / 4])[(chance(keys, 12) * 6).astype(int)] + .1 * (chance(keys, 13) - .5)
    ks = (.85 + .35 * chance(keys, 14)) * L.get("print", 1.)
    slope = np.sqrt(1 + np.gradient(z, 1 / R, axis=0) ** 2)
    ca, sa = np.cos(ang)[lab], np.sin(ang)[lab]
    cw = w * ndi.mean(slope, lab, np.arange(n))[lab]
    ga, gb = u * ca + cw * sa, -u * sa + cw * ca
    cover = np.zeros(x.shape, np.float32)
    for q, nm in enumerate(names):
        m = (kinds == q)[lab]
        if nm != "plain" and m.any():
            cover[m] = prints.ALL[nm](ga[m], gb[m], 1 / R, ks[lab][m])

    out = dict(pos=pos.astype(np.float32), lab=lab, d=d, cover=cover, tone=chance(keys, 15).astype(np.float32), hue=(chance(keys, 16) * (1 << 30)).astype(np.int64), kinds=kinds,
               lanes=is_lane, beside=np.isin(np.arange(n), f["beside"]) & ~is_lane, meta=np.array([W, R, L["y0"]], np.float32), w=w.astype(np.float32), rows=f["rows"],
               thread_co=sco, thread_faces=sfa, thread_patch=sp, thread_lane=sl)
    os.makedirs(quilt.CACHE, exist_ok=True)
    np.savez(os.path.join(quilt.CACHE, name + ".npz"), **out)
    print(f"  saved {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("layer")
    ap.add_argument("--res", type=int)
    ap.add_argument("--no-sim", action="store_true")
    a = ap.parse_args()
    build(a.layer, a.res, not a.no_sim)
