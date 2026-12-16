"""Python side of quilt.c: compiles it once, runs it from coarse to fine."""
import ctypes, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, ".work", "art", "land")
CACHE = os.path.join(WORK, "cache")


def _lib():
    os.makedirs(CACHE, exist_ok=True)
    src, out = os.path.join(HERE, "quilt.c"), os.path.join(CACHE, "quilt.dylib")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        subprocess.check_call(["cc", "-O3", "-ffast-math", "-mcpu=native", "-shared", "-fPIC", "-o", out, src])
    lib = ctypes.CDLL(out)
    f = ctypes.POINTER(ctypes.c_float)
    lib.inflate.argtypes = [f] * 6 + [ctypes.c_int] * 2 + [ctypes.c_float] + [ctypes.c_int] * 2 + [ctypes.c_float] * 6
    lib.inflate.restype = None
    return lib


def _p(a):
    return a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))


def normals(b, period):
    """Unit normals of a grid of positions (3, ny, nx), periodic in x."""
    ext = np.concatenate([b[:, :, -1:], b, b[:, :, :1]], 2)
    ext[0, :, 0] -= period
    ext[0, :, -1] += period
    dx = ext[:, :, 2:] - ext[:, :, :-2]
    dy = np.gradient(b, axis=1)
    n = np.stack([dx[1] * dy[2] - dx[2] * dy[1], dx[2] * dy[0] - dx[0] * dy[2], dx[0] * dy[1] - dx[1] * dy[0]])
    return (n / np.sqrt((n * n).sum(0) + 1e-20)).astype(np.float32)


def up2(a):
    """Doubles a grid (.., ny, nx), periodic in x, linear."""
    b = np.repeat(a, 2, axis=-1)
    b[..., 1::2] = .5 * (a + np.roll(a, -1, -1))
    c = np.repeat(b, 2, axis=-2)
    c[..., 1:-1:2, :] = .5 * (b[..., :-1, :] + b[..., 1:, :])
    return c


def inflate(base, sewn, excess, loft, period, levels=((4, 60, 12), (2, 40, 10), (1, 24, 8)), noise=.004, seed=1,
            push=.08, damp=.9, shear=.6, bend=.25, squash=.6, floor=-.02, pin=None):
    """base (3, ny, nx) float32; sewn (ny, nx) bool; excess, loft (ny, nx). Returns the positions of the inflated cloth.
    pin: where sewn points sit, as an offset (3, ny, nx) from the base.
    levels: (grid step, time steps, solver sweeps per step), coarse to fine; ny and nx must be divisible by 4 * the coarsest step."""
    lib = _lib()
    rng = np.random.default_rng(seed)
    off = None
    last = None
    for step, steps, iters in levels:
        b = np.ascontiguousarray(base[:, ::step, ::step], np.float32)
        n = np.ascontiguousarray(normals(b, period))
        ny, nx = b.shape[1:]
        if step > 1:  # a seam must survive the thinning
            s = sewn[: ny * step, : nx * step].reshape(ny, step, nx, step)
            w = np.ascontiguousarray(1. - s.any((1, 3)), np.float32)
            if pin is not None:
                held = pin[:, : ny * step, : nx * step].reshape(3, ny, step, nx, step)
                held = held.sum((2, 4)) / np.maximum(s.sum((1, 3)), 1)
        else:
            w = np.ascontiguousarray(1. - sewn, np.float32)
            held = pin
        e = np.ascontiguousarray(excess[::step, ::step], np.float32)
        l = np.ascontiguousarray(loft[::step, ::step], np.float32)
        h = np.zeros((ny, nx), np.float32)
        amp = noise
        for k in (1, 2, 4):
            g = rng.standard_normal((ny // k + 2, nx // k)).astype(np.float32)
            g = np.repeat(np.repeat(g, k, 0), k, 1)[:ny, :nx]
            h += g * amp / 3
        if off is None:
            off = np.zeros_like(b)
            off += n * l * .5
        else:
            while off.shape[-1] < nx:
                off = up2(off)[:, :, :]
            off = off[:, :ny]
        off = off + n * h
        off *= w
        if pin is not None:
            off += held * (1 - w)
        pos = np.ascontiguousarray(b + off, np.float32)
        lib.inflate(_p(b), _p(n), _p(pos), _p(w), _p(e), _p(l), nx, ny, period, steps, iters, push, damp, shear, bend, squash, floor)
        off = pos - b
        last = pos
    return last
