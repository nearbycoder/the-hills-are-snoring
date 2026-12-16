"""Shared helpers: paths, periodic noise, image files, periodic resampling."""
import os
import numpy as np
import scipy.fft as sf
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(REPO, 'game', 'Assets', 'Resources', 'Art', 'fabric')
WORK = os.path.join(REPO, '.work', 'art', 'fabric')
for _d in (OUT, WORK):
    os.makedirs(_d, exist_ok=True)

SIZE = 32                      # tiles covered by one terrain texture
WORKERS = int(os.environ.get('FABRIC_WORKERS', '10'))
F = np.float32


def work(name):
    return os.path.join(WORK, name)


def out(name):
    return os.path.join(OUT, name)


def threads(fn, n, workers=WORKERS):
    """fn(row_slice) over n rows in parallel (numpy releases the GIL)"""
    k = max(1, workers)
    cut = np.linspace(0, n, k * 2 + 1).astype(int)
    with ThreadPoolExecutor(k) as ex:
        list(ex.map(lambda i: fn(slice(cut[i], cut[i + 1])), range(len(cut) - 1)))


def rfft2(a):
    return sf.rfft2(a, workers=WORKERS)


def irfft2(a, n):
    return sf.irfft2(a, s=(n, n), workers=WORKERS)


def freqs(n, size=SIZE):
    """angular frequencies per tile for rfft2 layout, ky for rows (down), kx for columns"""
    ky = (2 * np.pi * np.fft.fftfreq(n, size / n)).astype(F)[:, None]
    kx = (2 * np.pi * np.fft.rfftfreq(n, size / n)).astype(F)[None, :]
    return ky, kx


def gauss(a, sigma, size=SIZE):
    """periodic gaussian blur, sigma in tiles"""
    n = a.shape[0]
    ky, kx = freqs(n, size)
    return irfft2(rfft2(a.astype(F)) * np.exp(-.5 * sigma ** 2 * (kx ** 2 + ky ** 2)), n).astype(F)


def noise(n, wavelength, seed, octaves=1, gain=.5, size=SIZE, stretch=(1., 1.)):
    """periodic smooth noise, zero mean, unit variance; wavelength in tiles; stretch = (x, y) elongation"""
    rng = np.random.default_rng(seed)
    ky, kx = freqs(n, size)
    tot = np.zeros((n, n), F)
    for o in range(octaves):
        w = wavelength / 2 ** o
        if w < 2.2 * size / n:
            break
        # white noise is drawn at a fixed resolution so that all texture sizes show the same clouds
        m = min(n, max(16, int(2 ** np.ceil(np.log2(size / w * 6)))))
        z = np.fft.rfft2(rng.standard_normal((m, m)))
        spec = np.zeros((n, n // 2 + 1), np.complex64)
        h = m // 2
        spec[:h, :h] = z[:h, :h]
        spec[n - h + 1:, :h] = z[h + 1:, :h]
        k0 = 2 * np.pi / w
        k2 = ((kx * stretch[0]) ** 2 + (ky * stretch[1]) ** 2) / k0 ** 2
        spec *= np.exp(-1.2 * k2) * k2
        a = irfft2(spec, n)
        a /= a.std() + 1e-12
        tot += a.astype(F) * gain ** o
    return tot / tot.std()


def upsample(a, n):
    """periodic band-limited interpolation to n x n (pixel centres stay where they are in tile units)"""
    m = a.shape[0]
    if m == n:
        return a.astype(F)
    A = sf.rfft2(a.astype(F), workers=WORKERS)
    spec = np.zeros((n, n // 2 + 1), np.complex64)
    h = min(m, n) // 2
    spec[:h, :h] = A[:h, :h]
    spec[n - h + 1:, :h] = A[m - h + 1:, :h]
    # pixel centre shift: sample i of the small grid sits at (i + .5) * size / m
    ky, kx = freqs(n)
    s = .5 * SIZE / n - .5 * SIZE / m
    spec *= np.exp(1j * (kx + ky) * s)
    return (sf.irfft2(spec, s=(n, n), workers=WORKERS) * (n / m) ** 2).astype(F)


def down(a, k):
    """box filter by an integer factor"""
    n = a.shape[0] // k
    if a.ndim == 2:
        return a.reshape(n, k, a.shape[1] // k, k).mean((1, 3), dtype=F)
    return a.reshape(n, k, a.shape[1] // k, k, a.shape[2]).mean((1, 3), dtype=F)


def wrap(d):
    return (d + SIZE / 2) % SIZE - SIZE / 2


def grid(n):
    a = (np.arange(n, dtype=F) + .5) * SIZE / n
    return np.meshgrid(a, a)


def stamp(N, x, y, w):
    """index window of half width w (tiles) around a point on the torus, with local coordinates"""
    s = N / SIZE
    xs = np.arange(int(np.floor((x - w) * s)), int(np.ceil((x + w) * s)) + 1)
    ys = np.arange(int(np.floor((y - w) * s)), int(np.ceil((y + w) * s)) + 1)
    X, Y = np.meshgrid(((xs + .5) / s - x).astype(F), ((ys + .5) / s - y).astype(F))
    return np.ix_(ys % N, xs % N), X, Y


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def to8(a):
    return np.clip(np.rint(a * 255), 0, 255).astype(np.uint8)


def save(path, arr):
    """arr float 0..1 or uint8, HxW, HxWx3 or HxWx4"""
    if arr.dtype != np.uint8:
        arr = to8(arr)
    Image.fromarray(arr).save(path, optimize=False, compress_level=4)
    return path


def load(path):
    return np.asarray(Image.open(path)).astype(F) / 255


def save_patch(path, arr):
    """A _patch map. The scripts work with R = patch number, G = print, B = occlusion, A = closeness to a seam, as in ART.md.
    The file has the first and the last swapped, because that is how the shaders read it (compressed formats keep alpha apart
    from the colours, so the patch numbers survive). The note in the file says so"""
    note = PngInfo()
    note.add_text('packed', 'patch number in alpha, closeness to a seam in red')
    Image.fromarray(to8(arr)[..., [3, 1, 2, 0]]).save(path, optimize=False, compress_level=4, pnginfo=note)
    return path


def load_patch(path):
    """back to the order the scripts use, whichever way the file is stored"""
    im = Image.open(path)
    a = np.asarray(im).astype(F) / 255
    return a[..., [3, 1, 2, 0]] if im.info.get('packed') else a


def hexc(s):
    s = s.lstrip('#')
    return np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def lin(c):
    c = np.asarray(c, F)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(F)


def srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - .055).astype(F)
