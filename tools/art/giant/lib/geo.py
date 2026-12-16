"""numpy arrays to Blender objects: meshes, swept tubes, plied yarn, fuzz."""
import math
import bpy
import numpy as np

F = np.float32


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


class placed:
    """with placed(R, t, s): everything built inside is moved into the world afterwards."""

    def __init__(self, R=np.eye(3), t=(0, 0, 0), s=1.0):
        self.M = np.eye(4)
        self.M[:3, :3] = np.asarray(R, float) * s
        self.M[:3, 3] = t

    def __enter__(self):
        self.old = set(bpy.data.objects)
        return self

    def __exit__(self, *a):
        from mathutils import Matrix
        for ob in bpy.data.objects:
            if ob not in self.old:
                ob.matrix_world = Matrix(self.M.tolist()) @ ob.matrix_world


def mesh(name, V, faces, attrs=None, uv=None, mat=None, smooth=True, hide=False):
    """faces: array Mx4 or Mx3, or a list of such arrays. attrs: name -> N, Nx3 or Nx4 array per vertex."""
    V = np.asarray(V, F)
    if isinstance(faces, np.ndarray):
        faces = [faces]
    faces = [np.asarray(f, np.int32) for f in faces if len(f)]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.ravel())
    loops = np.concatenate([f.ravel() for f in faces])
    sizes = np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in faces])
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(len(sizes))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    if uv is not None:
        l = me.uv_layers.new(name='UVMap')
        l.data.foreach_set('uv', np.asarray(uv, F)[loops].ravel())
    for k, a in (attrs or {}).items():
        a = np.asarray(a, F)
        if a.ndim == 1:
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a)
        elif a.shape[1] == 3 and k.startswith('v_'):
            me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.ravel())
        else:
            if a.shape[1] == 3:
                a = np.concatenate([a, np.ones((len(a), 1), F)], 1)
            me.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', a.ravel())
    me.update(calc_edges=True)
    if smooth:
        me.shade_smooth()
    if mat:
        me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me))
    if hide:
        ob.visible_camera = False
    return ob


def normals(V, Q):
    """Smooth vertex normals of a quad or triangle mesh."""
    V = np.asarray(V, np.float64)
    if Q.shape[1] == 4:
        n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    else:
        n = np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 2]] - V[Q[:, 0]])
    out = np.zeros_like(V)
    for c in range(Q.shape[1]):
        for a in range(3):
            out[:, a] += np.bincount(Q[:, c], n[:, a], len(V))
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def grid_faces(nu, nv, wrap_v=False, flip=False):
    """Quads of a (nu, nv) grid stored row by row."""
    i = np.arange(nu - 1)[:, None]
    j = np.arange(nv if wrap_v else nv - 1)[None, :]
    k = (j + 1) % nv
    a, b, c, d = i * nv + j, i * nv + k, (i + 1) * nv + k, (i + 1) * nv + j
    q = np.stack(np.broadcast_arrays(a, b, c, d), -1).reshape(-1, 4)
    return q[:, ::-1] if flip else q


# ------------------------------------------------------------------ curves
def resample(P, n):
    """Polyline to n points evenly spaced along its length."""
    P = np.asarray(P, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, P[:, a]) for a in range(3)], 1)


def spline(P, n):
    """Catmull-Rom curve through the points P, n samples evenly spaced along it."""
    P = np.asarray(P, float)
    if len(P) == 2:
        return resample(P, n)
    E = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    m = 24
    t = np.linspace(0, 1, m, endpoint=False)[:, None]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = E[i], E[i + 1], E[i + 2], E[i + 3]
        out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1:])
    return resample(np.concatenate(out), n)


def frames(P, up=None):
    """Tangent and two normals along curves P (S, N, 3), carried along without twisting."""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=1)
    T /= np.maximum(np.linalg.norm(T, axis=-1, keepdims=True), 1e-12)
    S, N, _ = P.shape
    if up is None:
        a = np.where(np.abs(T[:, :1, 2:3]) < .9, np.array([0, 0, 1.]), np.array([1., 0, 0]))[:, 0]
    else:
        a = np.broadcast_to(np.asarray(up, float), (S, 3))
    A = np.empty_like(P)
    n = a - (a * T[:, 0]).sum(-1, keepdims=True) * T[:, 0]
    A[:, 0] = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    for i in range(1, N):
        n = A[:, i - 1] - (A[:, i - 1] * T[:, i]).sum(-1, keepdims=True) * T[:, i]
        A[:, i] = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    return T, A, np.cross(T, A)


def tubes(P, R, sides=10, cap=True, flat=1.0, up=None):
    """Swept tubes. P (S, N, 3), R (S, N) or scalar. Returns V, quads, t (0..1 along), sid (strand number)."""
    P = np.asarray(P, float)
    if P.ndim == 2:
        P = P[None]
    S, N, _ = P.shape
    R = np.broadcast_to(np.asarray(R, float), (S, N)).copy()
    T, A, B = frames(P, up)
    if cap:
        m = 4
        a = np.linspace(0, 1, m + 1)[:-1] * math.pi / 2
        # rounded ends: rings pushed outwards with shrinking radius
        head = P[:, :1] - T[:, :1] * (np.cos(a)[None, :, None] * R[:, :1, None])
        tail = P[:, -1:] + T[:, -1:] * (np.cos(a)[::-1][None, :, None] * R[:, -1:, None])
        P = np.concatenate([head, P, tail], 1)
        R = np.concatenate([np.maximum(np.sin(a)[None] * R[:, :1], 1e-5), R, np.maximum(np.sin(a)[::-1][None] * R[:, -1:], 1e-5)], 1)
        rep = lambda X: np.concatenate([np.repeat(X[:, :1], m, 1), X, np.repeat(X[:, -1:], m, 1)], 1)
        A, B = rep(A), rep(B)
        N = P.shape[1]
    an = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    V = P[:, :, None] + R[:, :, None, None] * (np.cos(an)[None, None, :, None] * A[:, :, None] + flat * np.sin(an)[None, None, :, None] * B[:, :, None])
    q = grid_faces(N, sides, wrap_v=True)
    Q = (q[None] + (np.arange(S) * N * sides)[:, None, None]).reshape(-1, 4)
    t = np.broadcast_to(np.linspace(0, 1, N)[None, :, None], (S, N, sides)).reshape(-1)
    sid = np.broadcast_to(np.arange(S)[:, None, None], (S, N, sides)).reshape(-1)
    return V.reshape(-1, 3).astype(F), Q, t.astype(F), sid


def ply_paths(P, r, plies=3, turns=1.0, phase=None, taper=None):
    """Centre lines of the plies of twisted yarn. P (S, N, 3), r = yarn radius. turns = twists per unit of length."""
    P = np.asarray(P, float)
    S, N, _ = P.shape
    T, A, B = frames(P)
    s = np.concatenate([np.zeros((S, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1)
    rr = np.broadcast_to(np.asarray(r, float), (S, N)) if taper is None else r * taper
    # plies of radius q touching each other fill a yarn of radius r: q = r * k/(1+k)
    k = math.sin(math.pi / plies) if plies > 1 else 1
    q = rr * k / (1 + k) if plies > 1 else rr
    off = rr - q
    ph = np.zeros(S) if phase is None else phase
    out = []
    for j in range(plies):
        th = 2 * math.pi * (turns * s + j / plies) + ph[:, None]
        out.append(P + off[..., None] * (np.cos(th)[..., None] * A + np.sin(th)[..., None] * B))
    return np.concatenate(out, 0), np.concatenate([q] * plies, 0)


def join(parts):
    """[(V, Q), ...] to one mesh."""
    off, VV, QQ = 0, [], []
    for V, Q in parts:
        VV.append(V)
        QQ.append(Q + off)
        off += len(V)
    return np.concatenate(VV), np.concatenate(QQ)


# ------------------------------------------------------------------ fibres
def curves(name, P, R, col=None, mat=None):
    """Hair curves. P (S, N, 3), R (S, N) or scalar, col (S, 3) colour per curve."""
    P = np.asarray(P, F)
    S, N, _ = P.shape
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([N] * S)
    hc.attributes['position'].data.foreach_set('vector', P.ravel())
    a = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.broadcast_to(np.asarray(R, F), (S, N)).astype(F).ravel())
    if col is not None:
        c = np.concatenate([np.asarray(col, F), np.ones((S, 1), F)], 1)
        hc.attributes.new('Col', 'FLOAT_COLOR', 'CURVE').data.foreach_set('color', c.ravel())
    if mat:
        hc.materials.append(mat)
    return link(bpy.data.objects.new(name, hc))


def sample_surface(V, Q, n, rng, weight=None):
    """n random points on a quad mesh: positions, normals, corner indices and weights for interpolation."""
    V = np.asarray(V, float)
    a, b, c, d = V[Q[:, 0]], V[Q[:, 1]], V[Q[:, 2]], V[Q[:, 3]]
    nn = np.cross(c - a, d - b)
    w = np.linalg.norm(nn, axis=1)
    if weight is not None:
        w = w * weight
    cdf = np.cumsum(w)
    f = np.searchsorted(cdf, rng.uniform(0, cdf[-1], n))
    u, v = rng.uniform(0, 1, (2, n))
    W = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)
    I = Q[f]
    return I, W


def take(A, I, W):
    A = np.asarray(A)
    return (A[I] * (W if A.ndim == 1 else W[..., None])).sum(1)


def fuzz(P, N, rng, length=.1, lie=.8, curl=.5, pts=4, flow=None, spread=1.0):
    """Short fibres growing from points P with normals N. lie 0 = standing up, 1 = lying flat."""
    n = len(P)
    r = rng.normal(size=(n, 3)) * spread
    if flow is not None:
        r = r * .35 + flow
    t = r - (r * N).sum(1, keepdims=True) * N
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    L = np.broadcast_to(np.asarray(length, float), (n,)) * rng.uniform(.5, 1.5, n)
    d = N * (1 - lie) + t * lie
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    bend = np.cross(N, t) * rng.normal(0, curl, (n, 1)) + N * rng.normal(0, curl * .4, (n, 1)) - t * (rng.uniform(0, curl, (n, 1)))
    s = np.linspace(0, 1, pts)[None, :, None]
    return P[:, None] + L[:, None, None] * (d[:, None] * s + bend[:, None] * s * s * .5)
