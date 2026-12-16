"""Hair of thick wool yarn. Strands are chains that fall, lie on the head (and the pillow) and on each other."""
import math
import numpy as np
from . import geo
from .sdf import F, Noise, smoothstep


def spread(P, n, rng, weight=None):
    """Pick n well spread points out of the candidates P (indices), far from each other."""
    P = np.asarray(P, float)
    d = np.full(len(P), 1e9)
    i = int(rng.integers(len(P)))
    out = [i]
    w = np.ones(len(P)) if weight is None else weight
    for _ in range(n - 1):
        d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
        i = int(np.argmax(d * w * rng.uniform(.8, 1.0, len(P))))
        out.append(i)
    return np.array(out)


def fall(X, seg, r, colliders, gravity, steps=300, dt=.05, stiff=.35, damp=.93, push=.5, friction=.35, shape=.0, hold=2, every=2,
         repel=True, log=None):
    """X (S, N, 3) start positions, seg (S,) segment lengths, r yarn radius (scalar or (S,)). The first `hold` points stay put.
    stiff: resistance to bending, shape: pull towards the starting curvature (keeps curls)."""
    X = np.array(X, np.float64)
    S, N, _ = X.shape
    Q = X.copy()
    X0 = X.copy()
    seg = np.broadcast_to(np.asarray(seg, float), (S,))[:, None]
    r = np.broadcast_to(np.asarray(r, float), (S,))
    g = np.asarray(gravity, float)
    off0 = X0[:, 2:] - X0[:, :-2]
    strand = np.repeat(np.arange(S), N)
    place = np.tile(np.arange(N), S)
    rr = np.repeat(r, N)
    far = 2 * r.max()
    stiff = np.broadcast_to(np.asarray(stiff, float), (S,))[:, None]
    for it in range(steps):
        V = np.clip((X - Q) * damp, -.08, .08)
        Q = X.copy()
        X = X + V + g * dt * dt
        X[:, :hold] = X0[:, :hold]
        for _ in range(3):
            for s in (0, 1):
                a, b = X[:, s:-1:2], X[:, s + 1::2]
                m = min(a.shape[1], b.shape[1])
                D = b[:, :m] - a[:, :m]
                l = np.linalg.norm(D, axis=-1) + 1e-9
                c = (D * ((l - seg) / l * .5)[..., None])
                a[:, :m] += c
                b[:, :m] -= c
            # bending: points two apart want to stay two segments apart
            D = X[:, 2:] - X[:, :-2]
            l = np.linalg.norm(D, axis=-1) + 1e-9
            c = D * (np.minimum(l - 2 * seg * .995, 0) / l * .5 * stiff)[..., None]
            X[:, :-2] += c
            X[:, 2:] -= c
            if shape:
                c = (X[:, 2:] - X[:, :-2] - off0) * .5 * shape
                X[:, :-2] += c
                X[:, 2:] -= c
            X[:, :hold] = X0[:, :hold]
        if repel and it % every == 0:
            A = X.reshape(-1, 3).astype(F)
            n2 = (A * A).sum(1)
            D2 = n2[:, None] + n2[None] - 2 * A @ A.T
            i, j = np.nonzero(D2 < far * far)
            ok = (i < j) & ((strand[i] != strand[j]) | (np.abs(place[i] - place[j]) > 4))
            i, j = i[ok], j[ok]
            D = X.reshape(-1, 3)[j] - X.reshape(-1, 3)[i]
            l = np.linalg.norm(D, axis=1) + 1e-6
            pen = rr[i] + rr[j] - l
            hit = pen > 0
            i, j, c = i[hit], j[hit], (D * (pen / l)[:, None])[hit] * push
            acc = np.zeros((S * N, 3))
            cnt = np.bincount(i, minlength=S * N) + np.bincount(j, minlength=S * N)
            for a in range(3):
                acc[:, a] = np.bincount(j, c[:, a], S * N) - np.bincount(i, c[:, a], S * N)
            X += (acc / np.maximum(cnt, 1)[:, None] ** .6).reshape(S, N, 3)
        for col in colliders:
            d, n = col(X.astype(F))
            pen = np.maximum(r[:, None] - d, 0)
            X += n * pen[..., None]
            hit = pen > 0
            mv = X - Q
            t = mv - (mv * n).sum(-1, keepdims=True) * n
            X -= t * (friction * hit)[..., None]
        X[:, :hold] = X0[:, :hold]
        if log and it % 100 == 99:
            log('hair', it + 1)
    return X


def mop(H, n, rng, length=(.65, 1.15), r=(.030, .042), N=18, curl=(90, 190), lift=(5, 45), mess=.9, hairline=None, away=(0, -1.0, .15),
        voxel=.05, tufts=0, side=35, flick=(0, 0), crown=None, keep=None):
    """Curly strands all over the scalp, in head space. Every strand leaves the skin, leans over and curls.
    Returns X (S, N, 3), lengths, radii."""
    from .sdf import polygonize
    from . import head
    V, Q = polygonize(H.skin, head.LO, head.HI, voxel)
    V = V.astype(float)
    nor = geo.normals(V, Q)
    if (nor * V).sum(1).mean() < 0:
        nor = -nor
    x, y, z = V.T
    line = np.interp(y, *(hairline or ([-.95, -.55, -.1, .25, .9], [.66, .56, .34, -.05, -.55])))
    ok = (z > line) & ~((np.abs(x) > .90) & (np.abs(z + .08) < .38) & (y < .35)) & ~((y < .34) & (z < .46) & (np.abs(x) > .5))
    if keep is not None:
        ok &= keep(x, y, z)
    I = np.nonzero(ok)[0]
    pick = I[spread(V[I], n, rng)]
    p, u = V[pick], nor[pick]
    f = p - np.asarray(away if crown is None else crown, float)
    f = f - (f * u).sum(1, keepdims=True) * u
    f /= np.linalg.norm(f, axis=1, keepdims=True)
    w = np.cross(u, f)
    a = rng.normal(0, mess, n)
    f, w = f * np.cos(a)[:, None] + w * np.sin(a)[:, None], w * np.cos(a)[:, None] - f * np.sin(a)[:, None]
    L = rng.uniform(*length, n)
    th0 = np.radians(rng.uniform(*lift, n))
    th1 = np.radians(rng.uniform(*curl, n))
    if tufts:                                                     # some refuse to lie down
        k = rng.choice(n, tufts, replace=False)
        th1[k] *= .35
        L[k] *= 1.1
    sw = np.radians(rng.normal(0, side, n))
    s = (np.arange(N - 1) + .5) / (N - 1)
    th = th0[:, None] + th1[:, None] * s * (1 - rng.uniform(*flick, n)[:, None] * s)      # flick: the tips turn up again
    ph = sw[:, None] * s
    d = u[:, None] * np.cos(th)[..., None] + (f[:, None] * np.cos(ph)[..., None] + w[:, None] * np.sin(ph)[..., None]) * np.sin(th)[..., None]
    X = np.concatenate([np.zeros((n, 1, 3)), np.cumsum(d, 1)], 1) * (L / (N - 1))[:, None, None] + (p - u * .02)[:, None]
    return X, L, rng.uniform(*r, n)


def yarn(name, X, r, mat, cols, plies=3, twist=2.2, sides=8, fuzz_mat=None, fuzz=90, fuzz_len=.06, fuzz_r=.0022, rng=None, scale=1.0,
         samples=14, ends=True, loft=1.06):
    """Build the strands. X (S, N, 3), r (S,) or scalar, cols (S, 3) linear colours. scale: size of one head unit in the world
    (all other lengths are in head units). twist: turns per head unit."""
    rng = rng or np.random.default_rng(0)
    S = len(X)
    r = np.broadcast_to(np.asarray(r, float), (S,))
    L = np.linalg.norm(np.diff(X, axis=1), axis=-1).sum(1)
    n = int(max(24, np.max(L) / scale * twist * samples))
    P = np.stack([geo.spline(x, n) for x in X])
    t = np.linspace(0, 1, n)
    # a little thick and thin
    nz = Noise(int(rng.integers(1000)))
    th = 1 + .10 * nz(t[None] * 9, np.arange(S)[:, None] * 3.7, 0)
    R = r[:, None] * th * (1 - .35 * smoothstep(.75, 1.0, t))[None]
    C, q = geo.ply_paths(P, R, plies=plies, turns=twist / scale, phase=rng.uniform(0, 6.28, S))
    V, Q, tt, sid = geo.tubes(C, q * loft, sides=sides)
    sid = sid % S
    shade = 1 + rng.uniform(-.10, .10, len(C))
    _, _, _, pid = None, None, None, np.repeat(np.arange(len(C)), len(V) // len(C))
    col = np.asarray(cols)[sid] * shade[pid][:, None]
    ob = geo.mesh(name, V, Q, attrs={'Col': col}, mat=mat)
    if fuzz_mat is not None and fuzz:
        N = geo.normals(V, Q)
        cnt = int(fuzz * L.sum() / scale * 2)
        I, W = geo.sample_surface(V, Q, cnt, rng)
        p, nn = geo.take(V, I, W), geo.take(N, I, W)
        T = np.gradient(C, axis=1)
        T /= np.linalg.norm(T, axis=-1, keepdims=True)
        # along the yarn, sticking out a bit
        rings = len(V) // len(C) // sides
        ring = (I[:, 0] // sides) % rings
        k = np.clip(ring - 4, 0, n - 1)
        fl = T[I[:, 0] // (sides * rings), k] * np.where(rng.random(cnt) < .5, 1, -1)[:, None]
        H = geo.fuzz(p - nn * .004 * scale, nn, rng, length=fuzz_len * scale, lie=.72, curl=.8, flow=fl, pts=4)
        hc = np.asarray(cols)[sid[I[:, 0]]] * rng.uniform(1.0, 1.9, (cnt, 1))
        taper = np.array([1, .9, .7, .3])[None]
        geo.curves(name + '_fuzz', H, fuzz_r * scale * taper, col=np.clip(hc, 0, 1), mat=fuzz_mat)
    if ends and fuzz_mat is not None:
        # frayed ends
        m = 26
        e = P[:, -1].repeat(m, 0)
        d = (P[:, -1] - P[:, -4])
        d = (d / np.linalg.norm(d, axis=1, keepdims=True)).repeat(m, 0)
        rr = r.repeat(m)
        o = rng.normal(0, .45, (S * m, 3)) * rr[:, None]
        o -= (o * d).sum(1, keepdims=True) * d
        ln = rng.uniform(1.6, 4.2, S * m) * rr
        s = np.linspace(0, 1, 5)[None, :, None]
        w = rng.normal(0, 1, (S * m, 3))
        H = (e + o)[:, None] + (d[:, None] * s + (o / rr[:, None])[:, None] * s * .35 + w[:, None] * s * s * .16) * ln[:, None, None] - d[:, None] * rr[:, None, None] * .5
        hc = np.asarray(cols).repeat(m, 0) * rng.uniform(.8, 1.4, (S * m, 1))
        geo.curves(name + '_ends', H, rr[:, None] * .05 * np.array([1, 1, .9, .7, .3])[None], col=np.clip(hc, 0, 1), mat=fuzz_mat)
    return ob


def lock_profile(t, fat=.45, root=.62, tip=.10, round=.50):
    """Radius along a lock, 0..1: starts solid, swells, ends in a soft point."""
    a = np.interp(t, [0, fat], [root, 1])
    a = root + (1 - root) * np.sin(np.clip(t / fat, 0, 1) * math.pi / 2)
    b = np.cos(np.clip((t - fat) / (1 - fat), 0, 1) * math.pi / 2) ** round
    return np.where(t < fat, a, tip + (1 - tip) * b)


def locks(name, X, r, cols, core_mat, fibre_mat, rng, per=420, pts=14, thick=.0022, flat=.8, wave=.25, stray=.10, core=.80, scale=1.0,
          flip=None, light=(.75, 1.55), profile=lock_profile, sides=14, strand_turns=.35):
    """Fat locks of combed wool. X (S, N, 3) centre lines, r (S,) largest radius. per: fibres per lock."""
    S = len(X)
    r = np.broadcast_to(np.asarray(r, float), (S,))
    n = 40
    P = np.stack([geo.spline(x, n) for x in X])
    t = np.linspace(0, 1, n)
    R = r[:, None] * profile(t)[None]
    T, A, B = geo.frames(P)
    cols = np.asarray(cols, float)
    if core:
        V, Q, tt, sid = geo.tubes(P, R * core, sides=sides, flat=flat)
        geo.mesh(name + '_core', V, Q, attrs={'Col': cols[sid] * .62}, mat=core_mat)
    m = S * per
    sid = np.repeat(np.arange(S), per)
    th = rng.uniform(0, 2 * math.pi, m)
    q = np.sqrt(rng.uniform(.45, 1.05, m))                         # mostly on the outside
    s0 = rng.uniform(0, .30, m) ** 1.3
    s1 = np.minimum(rng.uniform(.62, 1.08, m), 1.04)
    u = np.linspace(0, 1, pts)[None]
    s = s0[:, None] + (s1 - s0)[:, None] * u                        # place along the lock
    k = np.clip(s, 0, 1) * (n - 1)
    i = np.minimum(k.astype(int), n - 2)
    f = (k - i)[..., None]
    sd = sid[:, None]
    look = lambda M: M[sd, i] * (1 - f) + M[sd, i + 1] * f
    c, a, b = look(P), look(A), look(B)
    rad = r[sd] * profile(np.clip(s, 0, 1))
    nz = Noise(int(rng.integers(1 << 30)), 24)
    ph = th[:, None] + strand_turns * 2 * math.pi * s + wave * 1.6 * nz(s * 5, sid[:, None] * 1.7, th[:, None] * .7)
    qq = q[:, None] * (1 + wave * nz(s * 6, sid[:, None] * 2.3, th[:, None] * 1.1 + 40))
    go = (rng.random(m) < stray)[:, None] * rng.uniform(.2, 1.0, (m, 1)) * np.clip((u - .35) / .65, 0, 1) ** 2
    qq = qq + go * .9
    X2 = c + (a * np.cos(ph)[..., None] + b * np.sin(ph)[..., None] * flat) * (rad * qq + go * r[sd] * .5)[..., None]
    over = np.maximum(s - 1, 0)[..., None] * look(T) * (r[sd] * 4)[..., None]
    X2 = X2 + over
    hc = cols[sid] * rng.uniform(*light, (m, 1)) * (.8 + .35 * q[:, None] ** 2)
    taper = np.interp(u[0], [0, .1, .7, 1], [.7, 1, .9, .25])
    geo.curves(name, X2, thick * scale * taper[None] * rng.uniform(.7, 1.3, (m, 1)), col=np.clip(hc, 0, 1), mat=fibre_mat)
