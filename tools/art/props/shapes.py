"""Modelling helpers on top of numpy: lathes, tubes, yarn, stitches, distance-field shapes, fuzz, cloth."""
import math

import bpy
import numpy as np


# ------------------------------------------------------------------------------------------------ meshes

def mesh(name, V, quads=None, tris=None, mat=None, uv=None, smooth=True, attrs=None, loc=(0, 0, 0)):
    V = np.asarray(V, np.float32).reshape(-1, 3)
    q = np.zeros((0, 4), np.int32) if quads is None else np.asarray(quads, np.int32).reshape(-1, 4)
    t = np.zeros((0, 3), np.int32) if tris is None else np.asarray(tris, np.int32).reshape(-1, 3)
    loops = np.concatenate([q.ravel(), t.ravel()])
    starts = np.concatenate([np.arange(len(q)) * 4, len(q) * 4 + np.arange(len(t)) * 3]).astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(starts))
    me.polygons.foreach_set("loop_start", starts)
    me.polygons.foreach_set("use_smooth", np.full(len(starts), bool(smooth)))
    me.update(calc_edges=True)
    if uv is not None:
        l = me.uv_layers.new(name="UVMap")
        l.uv.foreach_set("vector", np.asarray(uv, np.float32).reshape(-1, 2)[loops].ravel())
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            at = me.attributes.new(k, "FLOAT", "POINT")
            at.data.foreach_set("value", a)
        else:
            at = me.attributes.new(k, "FLOAT_COLOR", "POINT")
            if a.shape[1] == 3:
                a = np.concatenate([a, np.ones((len(a), 1), np.float32)], 1)
            at.data.foreach_set("color", a.ravel())
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    return ob


def grid_quads(nu, nv, wrap_u=False, wrap_v=False):
    """Quads for vertices laid out as V[i * nv + j]."""
    i = np.arange(nu if wrap_u else nu - 1)
    j = np.arange(nv if wrap_v else nv - 1)
    I, J = np.meshgrid(i, j, indexing="ij")
    I, J = I.ravel(), J.ravel()
    I2, J2 = (I + 1) % nu, (J + 1) % nv
    return np.stack([I * nv + J, I2 * nv + J, I2 * nv + J2, I * nv + J2], -1)


def coords(ob):
    """World-space vertex positions and normals after modifiers."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    no = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    me.vertex_normals.foreach_get("vector", no)
    mw = np.array(ev.matrix_world)
    return co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3], no.reshape(-1, 3) @ mw[:3, :3].T


def copies(ob, locs, rots=None):
    """Linked copies, the original goes to the first place."""
    out = [ob]
    for i, l in enumerate(locs):
        o = ob if i == 0 else ob.copy()
        if i:
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        place(o, l, rots[i] if rots else (0, 0, 0))
    return out


def mod(ob, kind, **kw):
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def subsurf(ob, n=2):
    return mod(ob, "SUBSURF", levels=n, render_levels=n)


def bevel(ob, w, seg=4, angle=30):
    return mod(ob, "BEVEL", width=w, segments=seg, limit_method="ANGLE", angle_limit=math.radians(angle))


def place(ob, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """rot in degrees, XYZ"""
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return ob


def everything():
    """All top-level objects of the prop (not the ground, not the lamps)."""
    return [o for o in bpy.context.scene.objects if o.parent is None and "no_fit" not in o and o.type in ("MESH", "CURVES", "CURVE", "EMPTY")]


def group(obs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    e = bpy.data.objects.new("grp", None)
    bpy.context.scene.collection.objects.link(e)
    for o in obs:
        if o is not None and o.parent is None:
            o.parent = e
    place(e, loc, rot, scale)
    bpy.context.view_layer.update()
    return e


def paint(ob, fn, name="col"):
    """Vertex colours from a function of the (object space) vertex positions -> linear rgb."""
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    c = np.ones((n, 4), np.float32)
    c[:, :3] = fn(co.reshape(-1, 3))
    at = me.attributes.get(name) or me.attributes.new(name, "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", c.ravel())
    return ob


# ------------------------------------------------------------------------------------------------ noise

def vnoise(P, scale=1.0, seed=0):
    """Smooth value noise in -1..1 for points (N, 2 or 3)."""
    P = np.asarray(P, float) * scale
    if P.ndim == 1:
        P = P[:, None]
    d = P.shape[1]
    i = np.floor(P).astype(np.int64)
    f = P - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = np.zeros(len(P))
    for c in range(2 ** d):
        w = np.ones(len(P))
        h = np.full(len(P), seed * 1013 + 7, np.int64)
        for k in range(d):
            b = (c >> k) & 1
            w = w * (f[:, k] if b else 1 - f[:, k])
            h = (h * 73856093) ^ ((i[:, k] + b) * (19349663, 83492791, 49979687)[k])
        h = (h ^ (h >> 13)) * 1274126177
        h = (h ^ (h >> 16)) & 0x7FFFFFFF
        out += w * ((h % 100003) / 50001.0 - 1)
    return out


def fbm(P, scale=1.0, seed=0, octaves=3, gain=0.5):
    a, s, t = 0, 1, 0
    for o in range(octaves):
        a = a + s * vnoise(P, scale * 2 ** o, seed + o * 17)
        t += s
        s *= gain
    return a / t


# ------------------------------------------------------------------------------------------------ curves

def smooth_path(pts, n=200, closed=False):
    """Centripetal-ish Catmull-Rom through the points, resampled to equal steps."""
    p = np.asarray(pts, float)
    if closed:
        p = np.concatenate([p[-1:], p, p[:2]])
    else:
        p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    m = 24
    t = np.linspace(0, 1, m, endpoint=False)[:, None]
    for k in range(1, len(p) - 2):
        a, b, c, d = p[k - 1], p[k], p[k + 1], p[k + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + ([] if closed else [p[-2:-1]]))
    return resample(out, n, closed)


def resample(p, n, closed=False):
    p = np.asarray(p, float)
    q = np.concatenate([p, p[:1]]) if closed else p
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, s, q[:, k]) for k in range(q.shape[1])], -1)


def length(p, closed=False):
    p = np.asarray(p)
    l = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    return l + (np.linalg.norm(p[0] - p[-1]) if closed else 0)


def frames(p, closed=False, up=None):
    """Tangent and two normals per point, without twist (parallel transport)."""
    p = np.asarray(p, float)
    if closed:
        T = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        T = np.gradient(p, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    N = np.zeros_like(p)
    a = np.array(up if up is not None else ((0, 0, 1) if abs(T[0][2]) < 0.9 else (1, 0, 0)), float)
    n = a - T[0] * (a @ T[0])
    n /= np.linalg.norm(n)
    N[0] = n
    for i in range(1, len(p)):
        n = n - T[i] * (n @ T[i])
        n /= np.linalg.norm(n) + 1e-12
        N[i] = n
    if closed:
        # spread the closing error over the loop
        m = N[-1] - T[0] * (N[-1] @ T[0])
        m /= np.linalg.norm(m)
        B0 = np.cross(T[0], N[0])
        ang = math.atan2(m @ B0, m @ N[0])
        th = -ang * np.arange(len(p)) / len(p)
        B = np.cross(T, N)
        N = N * np.cos(th)[:, None] + B * np.sin(th)[:, None]
    return T, N, np.cross(T, N)


def tube_data(p, r, seg=12, closed=False, caps=True, squash=None, up=None, uvr=1.0):
    """Round tube. r: number or one per point. squash: (a, b) scales along the two normals."""
    p = np.asarray(p, float)
    n = len(p)
    r = np.broadcast_to(np.asarray(r, float), (n,)).copy()
    T, N, B = frames(p, closed, up)
    if caps and not closed:
        # rounded ends: a few extra rings
        k = 5
        a = np.linspace(0, math.pi / 2, k + 1)[:-1]
        def cap(i, sgn):
            c = p[i] + sgn * T[i] * r[i] * np.sin(a)[:, None] * 0.98
            rr = r[i] * np.cos(a)
            return c, rr
        c0, r0 = cap(0, -1)
        c1, r1 = cap(-1, 1)
        c0, r0 = np.concatenate([[p[0] - T[0] * r[0] * 0.98], c0[::-1]]), np.concatenate([[r[0] * 0.02], r0[::-1]])
        c1, r1 = np.concatenate([c1, [p[-1] + T[-1] * r[-1] * 0.98]]), np.concatenate([r1, [r[-1] * 0.02]])
        N = np.concatenate([np.repeat(N[:1], len(c0), 0), N[1:-1], np.repeat(N[-1:], len(c1), 0)])
        B = np.concatenate([np.repeat(B[:1], len(c0), 0), B[1:-1], np.repeat(B[-1:], len(c1), 0)])
        p = np.concatenate([c0, p[1:-1], c1])
        r = np.concatenate([r0, r[1:-1], r1])
        n = len(p)
    th = np.linspace(0, 2 * math.pi, seg + 1)
    sa, sb = squash or (1, 1)
    c, s = np.cos(th) * sa, np.sin(th) * sb
    V = p[:, None] + r[:, None, None] * (N[:, None] * c[None, :, None] + B[:, None] * s[None, :, None])
    sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    if closed:
        V = np.concatenate([V, V[:1]])
        sl = np.concatenate([sl, [sl[-1] + np.linalg.norm(p[0] - p[-1])]])
        n += 1
    uv = np.stack(np.broadcast_arrays(sl[:, None], (th / (2 * math.pi) * uvr)[None]), -1)
    return V.reshape(-1, 3), grid_quads(n, seg + 1), uv.reshape(-1, 2)


class Soup:
    """Collects many small pieces into one mesh."""

    def __init__(self):
        self.V, self.Q, self.U, self.A, self.n = [], [], [], [], 0

    def add(self, V, Q, uv=None, attr=0.0):
        self.V.append(V)
        self.Q.append(Q + self.n)
        self.U.append(np.zeros((len(V), 2)) if uv is None else uv)
        self.A.append(np.broadcast_to(np.asarray(attr, float), (len(V),)))
        self.n += len(V)
        return self

    def tube(self, p, r, seg=10, attr=0.0, **kw):
        return self.add(*tube_data(p, r, seg, **kw), attr=attr)

    def done(self, name, mat, smooth=True):
        return mesh(name, np.concatenate(self.V), np.concatenate(self.Q), mat=mat, uv=np.concatenate(self.U),
                    attrs={"rnd": np.concatenate(self.A)}, smooth=smooth)


def tube(name, p, r, mat=None, seg=16, **kw):
    V, Q, uv = tube_data(p, r, seg, **kw)
    return mesh(name, V, Q, mat=mat, uv=uv)


def ply_paths(p, r, plies=3, pitch=None, closed=False, phase=0.0, wob=0.0, seed=0):
    """Centre lines and radius of the plies of a twisted yarn of outer radius r."""
    p = np.asarray(p, float)
    pitch = pitch or r * 7
    L = length(p, closed)
    n = max(int(L / (r * 0.35)), 12)
    q = resample(p, n, closed)
    _, N, B = frames(q, closed)
    s = np.linspace(0, L, n, endpoint=not closed)
    turns = L / pitch
    if closed:
        turns = max(1, round(turns))
    th = 2 * math.pi * turns * s / L + phase
    rp = {2: 0.52, 3: 0.50, 4: 0.44}.get(plies, 0.4) * r
    off = r - rp
    out = []
    for k in range(plies):
        a = th + 2 * math.pi * k / plies
        o = off * (1 + (wob * vnoise(s[:, None] + 31 * k, 1.5 / r * 0.2, seed) if wob else 0))
        out.append(q + N * (np.cos(a) * o)[:, None] + B * (np.sin(a) * o)[:, None])
    return out, rp


def yarn(name, p, r, mat, plies=3, pitch=None, closed=False, seg=10, soup=None, attr=0.0, phase=0.0, wob=0.0, seed=0):
    s = soup or Soup()
    paths, rp = ply_paths(p, r, plies, pitch, closed, phase, wob, seed)
    for q in paths:
        s.tube(q, rp, seg, closed=closed, attr=attr)
    return None if soup else s.done(name, mat)


def stitch_path(a, b, nrm, r, lift=1.0, n=14, dive=1.2):
    """One stitch from a to b on a surface with normal nrm: rises out of the cloth, lies on it, dives in again."""
    a, b, nrm = (np.asarray(x, float) for x in (a, b, nrm))
    t = np.linspace(0, 1, n)
    h = np.sin(np.pi * t) ** 0.45 * (lift + dive) * r - dive * r
    return a + (b - a) * t[:, None] + nrm * h[:, None]


def knit(S, nu, nv, mat, r=None, u0=0.0, u1=1.0, wrap=True, v0=0.0, v1=1.0, seg=8, per=14, depth=1.0, name="knit", color=None, jitter=0.03, seed=0,
         k_scale=None):
    """Real stocking stitch on a parametric surface S(u, v) -> points. nu stitches per row, nv rows.

    color(row) returns the index of the material for that row; mat may be a list."""
    mats = mat if isinstance(mat, (list, tuple)) else [mat]
    soups = [Soup() for _ in mats]
    rng = np.random.default_rng(seed)
    du = (u1 - u0) / nu
    dv = (v1 - v0) / nv
    e = 1e-3
    # size of a stitch in space, for depth and yarn radius
    c = S(np.array([0.3]), np.array([(v0 + v1) / 2]))
    su = np.linalg.norm(S(np.array([0.3 + du]), np.array([(v0 + v1) / 2])) - c)
    k = k_scale or su / (2 * math.pi)
    r = r or 1.02 * k
    n = nu * per + (0 if wrap else 1)
    t = np.linspace(0, 2 * math.pi * nu, n, endpoint=not wrap)
    for j in range(nv):
        a, h, d = 1.5, 4.0 / 5.0, depth
        x = (t + a * np.sin(2 * t)) / (2 * math.pi)
        y = h * np.cos(t) * 0.5 * 1.30
        z = d * np.cos(2 * t) * k
        u = u0 + x * du
        v = v0 + (j + 0.5 + y) * dv
        v = np.clip(v, v0 + 1e-4, v1 - 1e-4)
        P = S(u, v)
        Pu = S(u + e, v) - S(u - e, v)
        Pv = S(u, v + e) - S(u, v - e)
        N = np.cross(Pu, Pv)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        P = P - N * z[:, None] + rng.normal(0, jitter * k, P.shape)
        i = color(j) if color else 0
        soups[i].tube(P, r, seg, closed=wrap, attr=rng.uniform(-0.06, 0.06), caps=not wrap)
    return [s.done(name, m) for s, m in zip(soups, mats) if s.n]


def inflate(name, outline, depth, mat=None, step=0.03, power=0.5, back=True, uv_scale=1.0, flat=None, wob=0.0, seed=0, y=0.0):
    """Soft stuffed shape from an outline in the x-z plane, facing the camera. depth: half thickness in the middle;
    flat: distance from the edge at which full thickness is reached (default: the middle)."""
    o = np.asarray(outline, float)
    F = Field2(o, step=step / 4)
    lo, hi = o.min(0) - step, o.max(0) + step
    nx, nz = int((hi[0] - lo[0]) / step) + 2, int((hi[1] - lo[1]) / step) + 2
    X, Z = np.meshgrid(lo[0] + np.arange(nx) * step, lo[1] + np.arange(nz) * step, indexing="ij")
    D = F(X.ravel(), Z.ravel()).reshape(X.shape)
    # pull the vertices just outside onto the outline, drop the rest
    e = step * 0.5
    gx = (F(X.ravel() + e, Z.ravel()) - F(X.ravel() - e, Z.ravel())).reshape(X.shape)
    gz = (F(X.ravel(), Z.ravel() + e) - F(X.ravel(), Z.ravel() - e)).reshape(X.shape)
    g = np.hypot(gx, gz) + 1e-9
    near = np.abs(D) < step * 0.72
    X = np.where(near, X - gx / g * D, X)
    Z = np.where(near, Z - gz / g * D, Z)
    D = np.where(near, 0, D)
    keep = D <= 1e-6
    f = flat or float(-D.min())
    t = np.clip(-D / f, 0, 1)
    Y = depth * (1 - (1 - t) ** 2) ** power
    if wob:
        Y = Y * (1 + wob * fbm(np.stack([X.ravel(), Z.ravel()], -1), 2.5, seed).reshape(X.shape))
    q = grid_quads(nx, nz)
    ok = keep.ravel()[q].all(1)
    q = q[ok]
    V = np.stack([X.ravel(), (y - Y).ravel(), Z.ravel()], -1)
    uv = np.stack([X.ravel(), Z.ravel()], -1) * uv_scale
    if back:
        W = np.stack([X.ravel(), (y + Y).ravel(), Z.ravel()], -1)
        n = len(V)
        edge = (D.ravel() >= -1e-6)
        m = np.where(edge, np.arange(n), np.arange(n) + n)
        V, uv = np.concatenate([V, W]), np.concatenate([uv, uv])
        q = np.concatenate([q, m[q][:, ::-1]])
    used = np.unique(q)
    re = np.full(len(V), -1)
    re[used] = np.arange(len(used))
    return mesh(name, V[used], re[q], mat=mat, uv=uv[used])


def wound(R, z0, z1, r, name, mat, seg=8, per=72, layers=1, bulge=0.0, jitter=0.12, seed=0, slope=0.0, loc=(0, 0, 0)):
    """Thread wound on a reel: one long strand. R number or function of height 0..1."""
    rng = np.random.default_rng(seed)
    s = Soup()
    Rf = R if callable(R) else (lambda t: R + bulge * np.sin(np.pi * t))
    for l in range(layers):
        turns = int((z1 - z0) / (r * 1.86))
        n = turns * per
        t = np.linspace(0, 1, n)
        th = 2 * math.pi * turns * t + l * 2.1
        wob = np.interp(t * turns, np.arange(turns + 1), rng.normal(0, jitter, turns + 1))
        z = z0 + r + (z1 - z0 - 2 * r) * t + wob * r * 1.2 + slope * np.sin(th)
        rr = Rf(t) + l * r * 1.5 + np.interp(t * turns, np.arange(turns + 1), rng.normal(0, jitter * 0.8, turns + 1)) * r
        p = np.stack([rr * np.cos(th), rr * np.sin(th), np.clip(z, z0 + r, z1 - r)], -1)
        k = per * 6
        for i in range(0, n - 1, k):
            s.tube(p[i:i + k + 1], r, seg, caps=False, attr=rng.uniform(-0.10, 0.08))
    return place(s.done(name, mat), loc)


# ------------------------------------------------------------------------------------------------ lathe

def lathe(name, prof, mat=None, seg=160, warp=None, uv=(1.0, 1.0), smooth_n=None, close=True, attrs=None):
    """Turn a profile [(r, z), ...] (from bottom centre to top centre) round the z axis."""
    p = np.asarray(prof, float)
    if smooth_n:
        p = smooth_path(np.c_[p, np.zeros(len(p))], smooth_n)[:, :2]
        p[:, 0] = np.maximum(p[:, 0], 0)
    n = len(p)
    th = np.linspace(0, 2 * math.pi, seg + 1)
    R, T = np.meshgrid(p[:, 0], th, indexing="ij")
    Z = np.repeat(p[:, 1:2], seg + 1, 1)
    sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    V = np.stack([R * np.cos(T), R * np.sin(T), Z], -1).reshape(-1, 3)
    if warp is not None:
        V = warp(V)
        # the seam must stay closed
        V = V.reshape(n, seg + 1, 3)
        V[:, -1] = V[:, 0]
        V = V.reshape(-1, 3)
    U = np.stack([T / (2 * math.pi) * uv[0], np.repeat(sl[:, None], seg + 1, 1) * uv[1]], -1).reshape(-1, 2)
    q = grid_quads(n, seg + 1)[:, ::-1]
    return mesh(name, V, q, mat=mat, uv=U, attrs=attrs)


def arc(cx, cz, r, a0, a1, n=12):
    """Arc for profiles, angles in degrees."""
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in a]


# ------------------------------------------------------------------------------------------------ distance fields

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sd_sphere(P, c, r):
    return np.linalg.norm(P - np.asarray(c, np.float32), axis=-1) - r


def sd_ellipsoid(P, c, r):
    q = P - np.asarray(c, np.float32)
    r = np.asarray(r, np.float32)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def sd_box(P, c, h, rad=0.0):
    q = np.abs(P - np.asarray(c, np.float32)) - (np.asarray(h, np.float32) - rad)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - rad


def sd_capsule(P, a, b, r0, r1=None):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    r1 = r0 if r1 is None else r1
    ba = b - a
    t = np.clip(((P - a) @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * ba, axis=-1) - (r0 + (r1 - r0) * t)


def sd_torus(P, c, R, r, axis=2):
    q = P - np.asarray(c, np.float32)
    o = [i for i in range(3) if i != axis]
    d = np.hypot(q[..., o[0]], q[..., o[1]]) - R
    return np.hypot(d, q[..., axis]) - r


def sd_cyl(P, c, r, h, rad=0.0, axis=2):
    """Solid cylinder with rounded edges; h is the half height."""
    q = P - np.asarray(c, np.float32)
    o = [i for i in range(3) if i != axis]
    dx = np.hypot(q[..., o[0]], q[..., o[1]]) - (r - rad)
    dz = np.abs(q[..., axis]) - (h - rad)
    return np.minimum(np.maximum(dx, dz), 0) + np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) - rad


def sd_poly2(x, y, poly):
    """Signed distance to a closed polygon in the plane."""
    poly = np.asarray(poly, np.float32)
    poly = poly[np.linalg.norm(poly - np.roll(poly, 1, 0), axis=1) > 1e-5]
    d = np.full(x.shape, 1e9, np.float32)
    s = np.ones(x.shape, np.float32)
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[i - 1]
        ex, ey = b - a
        wx, wy = x - a[0], y - a[1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1, c2, c3 = y >= a[1], y < b[1], ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)


class Field2:
    """Signed distance to a closed outline, tabulated once and then looked up (fast for revolved and extruded shapes)."""

    def __init__(self, poly, step=0.006, pad=0.25):
        poly = np.asarray(poly, np.float32)
        self.lo = poly.min(0) - pad
        n = np.ceil((poly.max(0) + pad - self.lo) / step).astype(int) + 1
        x = self.lo[0] + np.arange(n[0], dtype=np.float32) * step
        y = self.lo[1] + np.arange(n[1], dtype=np.float32) * step
        X, Y = np.meshgrid(x, y, indexing="ij")
        self.t, self.s, self.n = sd_poly2(X, Y, poly), step, n

    def __call__(self, x, y):
        u, v = (x - self.lo[0]) / self.s, (y - self.lo[1]) / self.s
        out = np.maximum(np.maximum(-u, u - (self.n[0] - 1)), np.maximum(-v, v - (self.n[1] - 1)))
        u = np.clip(u, 0, self.n[0] - 1.001)
        v = np.clip(v, 0, self.n[1] - 1.001)
        i, j = u.astype(np.int32), v.astype(np.int32)
        fu, fv = u - i, v - j
        t = self.t
        d = (t[i, j] * (1 - fu) + t[i + 1, j] * fu) * (1 - fv) + (t[i, j + 1] * (1 - fu) + t[i + 1, j + 1] * fu) * fv
        return d + np.maximum(out, 0) * self.s


def half_profile(pts):
    """Closed outline of a revolved solid from its right half [(r, z) ...] listed from the bottom centre to the top centre."""
    p = np.asarray(pts, float)
    return np.concatenate([p, (p * [-1, 1])[::-1]])


def extrude(d2, z, h, rad=0.0):
    """2D distance -> rounded plate of half thickness h."""
    a, b = d2 + rad, np.abs(z) - (h - rad)
    return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - rad


def sdf(name, fn, lo, hi, vox=0.01, mat=None, project=2, attrs=None, uv=None):
    """Mesh of fn(P) = 0 inside the box lo..hi. fn takes (N, 3) float32 and returns distances (negative inside)."""
    import openvdb
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.ceil((hi - lo) / vox).astype(int) + 1
    ax = [np.arange(n[k], dtype=np.float32) * vox + lo[k] for k in range(3)]
    out = np.empty(n, np.float32)
    step = max(1, int(4e6 / (n[1] * n[2])))
    Y, Z = np.meshgrid(ax[1], ax[2], indexing="ij")
    for i in range(0, n[0], step):
        x = ax[0][i:i + step]
        P = np.empty((len(x), n[1], n[2], 3), np.float32)
        P[..., 0] = x[:, None, None]
        P[..., 1] = Y
        P[..., 2] = Z
        out[i:i + step] = fn(P.reshape(-1, 3)).reshape(len(x), n[1], n[2])
    b = 4 * vox
    out = np.clip(out, -b, b)
    g = openvdb.FloatGrid(b)
    g.copyFromArray(out)
    pts, quads = g.convertToQuads(isovalue=0.0)
    V = (np.asarray(pts, float) * vox + lo).astype(np.float32)
    e = vox * 0.5
    for _ in range(project):
        d = fn(V)
        G = np.stack([fn(V + np.eye(3, dtype=np.float32)[k] * e) - fn(V - np.eye(3, dtype=np.float32)[k] * e) for k in range(3)], -1) / (2 * e)
        g2 = np.maximum((G * G).sum(-1), 0.2)
        V = V - (np.clip(d, -vox, vox) / g2)[:, None] * G
    # outward orientation
    q = np.asarray(quads)
    a, b_, c = V[q[:, 0]], V[q[:, 1]], V[q[:, 2]]
    nn = np.cross(b_ - a, c - a)
    k = np.linspace(0, len(q) - 1, min(len(q), 4000)).astype(int)
    ce = V[q].mean(1)[k]
    nk = nn[k] / (np.linalg.norm(nn[k], axis=1, keepdims=True) + 1e-12)
    if (fn((ce + nk * e).astype(np.float32)) - fn((ce - nk * e).astype(np.float32))).mean() < 0:
        q = q[:, ::-1]
    at = {k_: f(V) for k_, f in (attrs or {}).items()}
    return mesh(name, V, q, mat=mat, attrs=at, uv=uv(V) if uv else None)


def folded(name, curve, depth, thick, mat, vox=0.014, round_=None, puff=None, warp=None):
    """A thick sheet that has been folded: `curve` is its course in the x-z plane (seen from the front), it reaches from
    y = -depth to +depth. puff(s, y) scales the thickness (quilting). UV = (length along the curve, y).
    Returns the object and the curve."""
    c = resample(np.asarray(curve, float), max(80, int(length(np.asarray(curve)) / 0.03)))
    L = length(c)
    s = np.linspace(0, L, len(c))
    lo, hi = c.min(0) - thick, c.max(0) + thick
    st = 0.008
    n = np.ceil((hi - lo) / st).astype(int) + 1
    X, Z = np.meshgrid(lo[0] + np.arange(n[0]) * st, lo[1] + np.arange(n[1]) * st, indexing="ij")
    D = np.full(X.shape, 1e9)
    SS = np.zeros(X.shape)
    for i in range(len(c) - 1):
        a, b = c[i], c[i + 1]
        ba = b - a
        # only look at the neighbourhood of this piece
        i0, j0 = np.maximum(((np.minimum(a, b) - thick * 1.6 - lo) / st).astype(int), 0)
        i1, j1 = np.minimum(((np.maximum(a, b) + thick * 1.6 - lo) / st).astype(int) + 2, n)
        x, z = X[i0:i1, j0:j1] - a[0], Z[i0:i1, j0:j1] - a[1]
        t = np.clip((x * ba[0] + z * ba[1]) / (ba @ ba), 0, 1)
        d = np.hypot(x - t * ba[0], z - t * ba[1])
        m = d < D[i0:i1, j0:j1]
        D[i0:i1, j0:j1] = np.where(m, d, D[i0:i1, j0:j1])
        SS[i0:i1, j0:j1] = np.where(m, s[i] + t * (s[i + 1] - s[i]), SS[i0:i1, j0:j1])
    D = np.minimum(D, thick * 2)
    round_ = round_ or thick * 0.45

    def look(T, P, nearest=False):
        u = np.clip((P[:, 0] - lo[0]) / st, 0, n[0] - 1.001)
        v = np.clip((P[:, 2] - lo[1]) / st, 0, n[1] - 1.001)
        if nearest:
            return T[(u + 0.5).astype(int), (v + 0.5).astype(int)]
        i, j = u.astype(int), v.astype(int)
        fu, fv = u - i, v - j
        return (T[i, j] * (1 - fu) + T[i + 1, j] * fu) * (1 - fv) + (T[i, j + 1] * (1 - fu) + T[i + 1, j + 1] * fu) * fv

    def f(P):
        if warp is not None:
            P = warp(P)
        t = thick / 2
        d = look(D, P)
        if puff is not None:
            t = t * puff(look(SS, P, True), P[:, 1])
        return extrude(d - t, P[:, 1], depth, round_)

    def uv(P):
        if warp is not None:
            P = warp(P)
        return np.stack([look(SS, P, True), P[:, 1]], -1)
    e = thick
    o = sdf(name, f, (lo[0] - 0.02, -depth - e, lo[1] - 0.02), (hi[0] + 0.02, depth + e, hi[1] + 0.02), vox, mat, uv=uv)
    return o, c


# ------------------------------------------------------------------------------------------------ fuzz

def sample_surface(ob, n, rng, mask=None):
    """Random points and normals on the evaluated mesh."""
    P, N = coords(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).data
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    t = t.reshape(-1, 3)
    if mask is not None:
        t = t[mask(P[t].mean(1))]
    a = np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=1)
    k = rng.choice(len(t), n, p=a / a.sum())
    u, v = rng.random(n), rng.random(n)
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    w = np.stack([1 - u - v, u, v], -1)[..., None]
    p = (P[t[k]] * w).sum(1)
    nn = (N[t[k]] * w).sum(1)
    return p, nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9)


def hairs(name, paths, r0, r1, mat):
    """paths: (n, k, 3). Use mats.fibre for them: subsurface light on curves makes Cycles hang on Metal."""
    n, k, _ = paths.shape
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.position_data.foreach_set("vector", paths.astype(np.float32).ravel())
    rad = np.tile(np.linspace(r0, r1, k), n).astype(np.float32)
    at = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    at.data.foreach_set("value", rad)
    ob = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        c.materials.append(mat)
    return ob


def fuzz(ob, mat, per_tile2=2500, length=0.05, r=0.0022, lay=0.8, curl=0.6, seed=0, mask=None, n=None, sink=0.15):
    """Loose fibres on a surface. lay: 0 = standing up, 1+ = lying down."""
    rng = np.random.default_rng(seed)
    if n is None:
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).data
        ar = np.empty(len(me.polygons), np.float32)
        me.polygons.foreach_get("area", ar)
        n = int(ar.sum() * per_tile2)
    n = int(min(max(n, 10), 400000))
    p, nn = sample_surface(ob, n, rng, mask)
    d = rng.normal(size=(n, 3))
    tg = d - nn * (d * nn).sum(1, keepdims=True)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    L = length * rng.gamma(3.0, 1 / 3.0, n).clip(0.25, 2.6)
    k = 5
    t = np.linspace(0, 1, k)
    d0 = nn + tg * lay
    d0 /= np.linalg.norm(d0, axis=1, keepdims=True)
    bend = rng.normal(size=(n, 3)) * curl
    bend -= nn * np.maximum(0, (bend * nn).sum(1, keepdims=True)) * 0.5
    paths = p[:, None] - nn[:, None] * (L * sink)[:, None, None] \
        + d0[:, None] * (L[:, None] * t)[..., None] + bend[:, None] * (L[:, None] * t ** 2)[..., None] * 0.5
    return hairs("fuzz", paths, r, r * 0.35, mat)


# ------------------------------------------------------------------------------------------------ cloth

def cloth(ob, frames_=60, pressure=0.0, gravity=0.0, tension=15, compression=15, shear=5, bending=0.5, mass=0.15,
          sew=0.0, shrink=0.0, gather=None, self_col=False, colliders=(), quality=8, pin=None, air=1.0, col_dist=0.01, self_dist=0.01,
          scale=1.0, friction=15.0):
    """Runs Blender's cloth solver and freezes the result into the mesh."""
    sc = bpy.context.scene
    m = ob.modifiers.new("cloth", "CLOTH")
    s = m.settings
    s.quality = quality
    s.mass = mass
    s.air_damping = air
    s.tension_stiffness = tension
    s.compression_stiffness = compression
    s.shear_stiffness = shear
    s.bending_stiffness = bending
    s.tension_damping = s.compression_damping = s.shear_damping = 8
    s.bending_damping = 2
    s.effector_weights.gravity = gravity
    if pressure:
        s.use_pressure = True
        s.uniform_pressure_force = pressure
    if sew:
        s.use_sewing_springs = True
        s.sewing_force_max = sew
    s.shrink_min = shrink
    if gather is not None:      # (vertex indices, amount): these parts of the cloth shrink, the rest puckers
        g = ob.vertex_groups.new(name="gather")
        g.add([int(i) for i in gather[0]], 1.0, "REPLACE")
        s.vertex_group_shrink = "gather"
        s.shrink_max = gather[1]
    if pin is not None:
        g = ob.vertex_groups.new(name="pin")
        for i, w in pin:
            g.add([int(i)], float(w), "REPLACE")
        s.vertex_group_mass = "pin"
        s.pin_stiffness = 1
    c = m.collision_settings
    c.use_collision = bool(colliders)
    c.distance_min = col_dist
    c.friction = friction
    c.use_self_collision = self_col
    c.self_distance_min = self_dist
    for o in colliders:
        o.modifiers.new("col", "COLLISION")
        o.collision.thickness_outer = col_dist
        o.collision.cloth_friction = friction
    m.point_cache.frame_start = 1
    m.point_cache.frame_end = frames_ + 1
    sc.frame_start = 1
    sc.frame_end = frames_ + 1
    for f in range(1, frames_ + 2):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg).data
    n = len(ev.vertices)
    co = np.empty(n * 3, np.float32)
    ev.vertices.foreach_get("co", co)
    ob.modifiers.remove(m)
    if n == len(ob.data.vertices):
        ob.data.vertices.foreach_set("co", co)
        ob.data.update()
    return co.reshape(-1, 3)
