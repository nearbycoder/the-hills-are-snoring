"""Lay a quilt over the lying body: height envelope, arc-length grid, then cloth with a little slack."""
import numpy as np
from . import sdf, cloth

F = np.float32


def blur(H, r):
    k = np.exp(-.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2)
    k /= k.sum()
    for a in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[a] = (3 * r, 3 * r)
        E = np.pad(H, pad, mode='edge')
        H = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), a, E)
    return H


def cone(H, fwd, back, axis):
    """Nowhere steeper than fwd (falling with the axis) and back (falling against it) per cell."""
    H = np.moveaxis(H, axis, 0).copy()
    for i in range(1, len(H)):
        H[i] = np.maximum(H[i], H[i - 1] - fwd)
    for i in range(len(H) - 2, -1, -1):
        H[i] = np.maximum(H[i], H[i + 1] - back)
    return np.moveaxis(H, 0, axis)


def drape(body, lo, hi, x0, hem, y0, hem_z, thick=.36, down=(1.25, 2.4), across=2.1, slack=1.03, looser=.0, h=.1, cling=.15,
          levels=((200, .22, (2, 4), .08), (220, .25, (2, 4), .05)), start=(161, 97), flank=-4.0, soft=3, log=print, seed=4, wall=None):
    """A quilt over a body, hanging free at our side. hem(y) -> x of the upper hem; hem_z(x) -> height at which it ends.
    down: steepest slope towards the head and towards the foot end. cling: how closely it hugs the shape.
    Returns P[nu, nv, 3] (u: foot end to hem, v: far side to near side) and the lengths (U, L) of the sheet."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    S = sdf.Sampled(body, lo, hi, h)
    zs = lo[2] + np.arange(S.n[2]) * h
    ins = S.d < thick
    top = ins.shape[2] - 1 - np.argmax(ins[:, :, ::-1], 2)
    H = np.where(ins.any(2), zs[top], -20.0)
    H = cone(cone(H, across * h, across * h, 1), down[0] * h, down[1] * h, 0)
    H = blur(H, soft)

    def Hq(x, y):
        q, r = (np.asarray(x) - lo[0]) / h, (np.asarray(y) - lo[1]) / h
        i = np.clip(np.floor(q).astype(int), 0, H.shape[0] - 2)
        j = np.clip(np.floor(r).astype(int), 0, H.shape[1] - 2)
        a, b = np.clip(q - i, 0, 1), np.clip(r - j, 0, 1)
        return (H[i, j] * (1 - a) + H[i + 1, j] * a) * (1 - b) + (H[i, j + 1] * (1 - a) + H[i + 1, j + 1] * a) * b

    xr = hem(0.0)
    xx = np.linspace(x0, xr, 1200)
    prof = .65 * np.max(np.stack([Hq(xx, np.full_like(xx, y)) for y in np.linspace(-2.5, 2.5, 11)]), 0) + .35 * Hq(xx, np.full_like(xx, flank))
    su = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xx), np.diff(prof)))])
    U = su[-1]
    nu, nv = start
    xs = np.interp(np.linspace(0, U, nu), su, xx)
    P = np.zeros((nu, nv, 3), F)
    L = np.zeros(nu)
    for i in range(nu):
        yi = np.linspace(y0, lo[1] + .2, 1200)
        hy = np.array([hem(y) for y in yi])
        xl = x0 + (xs[i] - x0) * (hy - x0) / (xr - x0)
        z = Hq(xl, yi)
        end = np.nonzero((z < hem_z(xs[i])) & (yi < -1))[0]
        k = end[0] if len(end) else len(yi)
        xl, yi, z = xl[:k], yi[:k], z[:k]
        s = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(xl) ** 2 + np.diff(yi) ** 2 + np.diff(z) ** 2))])
        L[i] = s[-1]
        t = np.linspace(0, s[-1], nv)
        x, y = np.interp(t, s, xl), np.interp(t, s, yi)
        P[i] = np.stack([x, y, Hq(x, y)], 1)
    L = np.convolve(np.pad(L, 3, mode='edge'), np.ones(7) / 7, 'valid')
    log('sheet', U, 'x', L.min(), L.max())
    for lev, (steps, bend, reach, dt) in enumerate(levels):
        if lev:
            P = cloth.refine(P)
        nu, nv = P.shape[:2]
        vv = np.linspace(0, 1, nv)[None, :]
        ru = (np.full((nu - 1, nv), U / (nu - 1)) * slack * (1 - looser * np.clip((vv - .45) / .55, 0, 1))).astype(F)
        rv = (np.interp(np.linspace(0, 1, nu), np.linspace(0, 1, len(L)), L) / (nv - 1) * 1.01)[:, None].repeat(nv - 1, 1).astype(F)
        C = cloth.Cloth(P, ru, rv, stretch=1, squash=.8, shear=.06, bend=bend, reach=reach, gravity=(0, 0, -.7), damp=.96, thick=thick, friction=.25,
                        pressure=cling, taut=(4, 12, 32, 64))
        if C.normals()[nu // 2, nv // 2, 2] > 0:
            C.pressure = -cling
        C.colliders = [S] + ([wall] if wall else [])
        H0, F0 = P[-1].copy(), P[:, 0].copy()

        def hold(c, it):
            c.P[-1] += (H0 - c.P[-1]) * F(.3)
            c.P[:, 0] += (F0 - c.P[:, 0]) * F(.3)
            c.P[0, :, 0] += (x0 - c.P[0, :, 0]) * F(.05)

        C.step(steps, dt=dt, callback=hold)
        P = C.P
        log('drape', lev, P.shape, 'x', P[..., 0].min(), P[..., 0].max(), 'z', P[..., 2].min(), P[..., 2].max())
    # cut the lower hem where we want it
    out = np.empty_like(P)
    LL = []
    for i in range(nu):
        c = P[i]
        want = hem_z(float(c[-1, 0]))
        on = np.nonzero(c[:, 2] > want)[0]
        k = min(on[-1] + 1, nv - 1) if len(on) else nv // 3
        a, b = c[k - 1], c[k]
        f = np.clip((a[2] - want) / max(a[2] - b[2], 1e-6), 0, 1)
        j = min(on[0] if len(on) else 0, nv // 3)                        # the far side hangs no lower than ours
        q = np.concatenate([c[j:k], (a + (b - a) * f)[None]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        LL.append(s[-1])
        t = np.linspace(0, s[-1], nv)
        out[i] = np.stack([np.interp(t, s, q[:, a_]) for a_ in range(3)], 1)
    return out, (float(U), float(np.mean(LL)))
