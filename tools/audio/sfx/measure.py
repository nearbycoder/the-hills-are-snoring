"""Ears made of numbers. Nobody on the team can listen while the sounds are made, so everything that matters is measured here."""
import numpy as np
from scipy import signal

from .dsp import SR, TAU, sec

_PRE = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585])   # ITU-R BS.1770-4 at 48 kHz
_RLB = ([1, -2, 1], [1, -1.99004745483398, .99007225036621])


def two(x):
    """(channels, samples)"""
    return np.atleast_2d(x)


def weighted(x):
    return signal.lfilter(*_RLB, signal.lfilter(*_PRE, two(x), axis=-1), axis=-1)


def momentary_curve(x, window=.4):
    """LUFS of every 400 ms window that touches the sound (silence before and after)."""
    k = sec(window)
    y = weighted(np.pad(two(x), ((0, 0), (k, k))))
    c = np.cumsum(np.pad(np.sum(y ** 2, 0), (1, 0)))
    return -.691 + 10 * np.log10((c[k:] - c[:-k]) / k + 1e-12)


def momentary(x):
    """Maximum momentary loudness (LUFS, 400 ms window, one channel counted once): the number we mix by, files are too short for more."""
    return float(momentary_curve(x).max())


def true_peak(x):
    return float(20 * np.log10(np.max(np.abs(signal.resample_poly(np.pad(two(x), ((0, 0), (64, 64))), 8, 1, axis=-1))) + 1e-9))


def onset(x):
    """Milliseconds until the sound is there: first sample above -60 dBFS, and first sample within 40 dB of its own peak."""
    a = np.max(np.abs(two(x)), 0)
    first = lambda m: 1000 * np.argmax(m) / SR if m.any() else 999.0
    return first(a > .001), first(a > a.max() * .01)


def envelope(x, seconds=.004):
    n = max(3, sec(seconds))
    w = signal.windows.hann(n + 2)[1:-1]
    return np.sqrt(np.maximum(signal.fftconvolve(np.mean(two(x) ** 2, 0), w / w.sum(), mode="same"), 0))


def attack(x):
    """Milliseconds from 10 % to 90 % of the first strong peak: the shorter, the harder."""
    e = envelope(x, .003)
    top = np.argmax(e > .7 * e.max())
    while top + 1 < len(e) and e[top + 1] >= e[top]:
        top += 1
    up = e[:top + 1]
    return 1000 * (np.argmax(up >= .9 * e[top]) - np.argmax(up >= .1 * e[top])) / SR


def ending(x):
    """dBFS of the last 2 ms, and of the biggest step in the last 5 ms."""
    y = two(x)[:, -sec(.005):]
    f = lambda v: 20 * np.log10(v + 1e-9)
    return f(np.sqrt(np.mean(y[:, -sec(.002):] ** 2))), f(np.max(np.abs(np.diff(np.pad(y, ((0, 0), (0, 1))), axis=1))))


def click(x, loop=False):
    """A cut or a step inside the file: how far (dB) and when (s) the top octave sticks out most from the 30 ms around it, and its level there (dBFS).
    A planted step of 2 % of the peak scores 13 to 17 dB."""
    y = signal.sosfiltfilt(signal.butter(4, 9000, "high", fs=SR, output="sos"), np.pad(two(x), ((0, 0), (2000, 2000)), mode="wrap" if loop else "constant"), axis=1)
    e, near = envelope(y, .0005)[2000:-2000], envelope(y, .030)[2000:-2000]
    i = int(np.argmax(e / (near + 2e-5)))
    return float(20 * np.log10(e[i] / (near[i] + 2e-5) + 1e-9)), i / SR, float(20 * np.log10(e[i] + 1e-9))


def spectrum(x, grid, width=1 / 6):
    """Energy density per octave on a frequency grid, smoothed over `width` octaves, in dB."""
    n = 2 ** int(np.ceil(np.log2(x.shape[-1] + SR // 4)))
    p = np.sum(np.abs(np.fft.rfft(two(x), n, axis=-1)) ** 2, 0)
    f = np.fft.rfftfreq(n, 1 / SR)
    c = np.concatenate([[0], np.cumsum(p)])
    lo = np.searchsorted(f, grid * 2 ** (-width / 2))
    hi = np.maximum(np.searchsorted(f, grid * 2 ** (width / 2)), lo + 1)
    return 10 * np.log10((c[hi] - c[lo]) / width + 1e-12)


def centroid(x):
    n = 2 ** int(np.ceil(np.log2(x.shape[-1])))
    p = np.sum(np.abs(np.fft.rfft(two(x), n, axis=-1)) ** 2, 0)
    f = np.fft.rfftfreq(n, 1 / SR)
    return float(np.sum(f * p) / (np.sum(p) + 1e-20))


def bite(x):
    """The harsh band: (energy between 2 and 5 kHz relative to everything, highest third-octave there relative to the highest anywhere), dB."""
    g = np.geomspace(40, 16000, 400)
    s = spectrum(x, g, 1 / 3)
    n = 2 ** int(np.ceil(np.log2(x.shape[-1])))
    p = np.sum(np.abs(np.fft.rfft(two(x), n, axis=-1)) ** 2, 0)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = (f > 2000) & (f < 5000)
    return 10 * np.log10(p[m].sum() / p.sum() + 1e-12), s[(g > 2000) & (g < 5000)].max() - s.max()


_BARK = np.array([0, 100, 200, 300, 400, 510, 630, 770, 920, 1080, 1270, 1480, 1720, 2000, 2320, 2700, 3150, 3700, 4400, 5300, 6400, 7700, 9500, 12000, 15500])
_QUIET = np.array([42, 18.5, 11.5, 8.2, 6.5, 5.2, 4.5, 4, 3.6, 3.4, 3.2, 3, 2, 0, -2.5, -4.5, -5.5, -5, -3, 1, 5, 8, 11, 14])


def sharpness(x, spl=88.0):
    """Zwicker sharpness in acum, simplified (Bark bands, upper slopes, DIN 45692 weighting). 1 is neutral, under 1 is dull and warm,
    over 2 is sharp. `spl` = sound pressure of a full-scale sine at the player's ears."""
    y = np.sum(np.abs(np.fft.rfft(two(x), axis=-1)) ** 2, 0)
    f = np.fft.rfftfreq(x.shape[-1], 1 / SR)
    e = np.sqrt(np.sum(envelope(x, .02) ** 4) / np.sum(envelope(x, .02) ** 2))           # level while it sounds, not averaged with silence
    total = spl + 3 + 20 * np.log10(e + 1e-9)
    band = np.array([y[(f >= a) & (f < b)].sum() for a, b in zip(_BARK[:-1], _BARK[1:])]) / y.sum()
    lev = total + 10 * np.log10(band + 1e-12)
    for i in range(1, 24):
        lev[i] = 10 * np.log10(10 ** (lev[i] / 10) + 10 ** ((lev[i - 1] - 13) / 10))
    n = np.maximum(.08 * 10 ** (.023 * _QUIET) * ((.5 + .5 * 10 ** ((lev - _QUIET) / 10)) ** .23 - 1), 0)
    z = np.arange(24) + .5
    g = np.where(z > 15.8, .15 * np.exp(.42 * (z - 15.8)) + .85, 1)
    return float(.11 * np.sum(n * g * z) / (n.sum() + 1e-9))


def cents(x, f, a=0.0, b=None):
    """How far a steady partial near f is off between a and b seconds, in cents: slope of its phase, weighted with its energy."""
    y = two(x).sum(0)
    t = np.arange(len(y)) / SR
    n = min(sec(6 / f) | 1, len(y) // 3 | 1)
    w = signal.windows.hann(n + 2)[1:-1]
    z = signal.fftconvolve(y * np.exp(-1j * TAU * f * t), w / w.sum(), mode="same")
    m = (t >= a) & (t <= (b or t[-1]))
    z, t = z[m], t[m]
    p, g = np.unwrap(np.angle(z)), np.abs(z) ** 2
    tm, pm = np.sum(g * t) / g.sum(), np.sum(g * p) / g.sum()
    return float(1200 * np.log2(1 + np.sum(g * (t - tm) * (p - pm)) / np.sum(g * (t - tm) ** 2) / TAU / f))


def climb(x, f, early, late):
    """Is it an oi? Semitones by which the middle of its overtones (up to 3.3 kHz, +6 dB per octave) rises from one stretch of time to a later one."""
    def middle(a, b):
        y = np.diff(x, prepend=0)[sec(a):sec(b)]
        p = np.abs(np.fft.rfft(y * np.hanning(len(y)), 2 ** 15)) ** 2
        hz = np.fft.rfftfreq(2 ** 15, 1 / SR)
        m = (hz > max(700, 1.5 * f)) & (hz < 3300)
        return np.sum(np.log2(hz[m]) * p[m]) / p[m].sum()
    return float(12 * (middle(*late) - middle(*early)))


def pitch_track(x, lo=50, hi=2500, hop=.004, size=.03):
    """YIN: (times, Hz or nan where nothing is pitched, how unpitched 0..1)."""
    y = two(x).sum(0)
    w, h = sec(size), sec(hop)
    tmax = min(int(SR / lo), w)
    tmin = max(2, int(SR / hi))
    y = np.pad(y, (w // 2, w + tmax))
    ts, fs, ds = [], [], []
    for i in range(0, len(y) - w - tmax, h):
        a = y[i:i + w]
        b = y[i:i + w + tmax]
        c = signal.fftconvolve(b, a[::-1], mode="valid")[:tmax + 1]
        e = np.cumsum(np.concatenate([[0], b ** 2]))
        d = e[w] + e[np.arange(tmax + 1) + w] - e[np.arange(tmax + 1)] - 2 * c
        d = np.maximum(d, 0)
        m = np.ones(tmax + 1)
        m[1:] = d[1:] * np.arange(1, tmax + 1) / (np.cumsum(d[1:]) + 1e-12)
        cand = np.where(m[tmin:tmax] < .18)[0]
        k = tmin + (cand[0] if len(cand) else np.argmin(m[tmin:tmax]))
        while k + 1 < tmax and m[k + 1] < m[k]:
            k += 1
        if 0 < k < tmax:
            u, v, q = m[k - 1], m[k], m[k + 1]
            off = .5 * (u - q) / (u - 2 * v + q + 1e-12)
        else:
            off = 0
        loud = e[w] / w
        ts.append(i / SR)
        ds.append(min(m[k], 1))
        fs.append(SR / (k + off) if m[k] < .35 and loud > 1e-9 else np.nan)
    return np.array(ts), np.array(fs), np.array(ds)


def scalogram(x, lo=40, hi=16000, rows=160, cols=320, q=13.0, least=28.0):
    """Magnitude in dB on a logarithmic frequency axis. Narrow in pitch where it can be, quick where it must be."""
    y = two(x).mean(0) if x.ndim > 1 else x
    n = 2 ** int(np.ceil(np.log2(len(y) + SR // 8)))
    s = np.fft.rfft(y, n)
    f = np.fft.rfftfreq(n, 1 / SR)
    grid = np.geomspace(lo, hi, rows)
    out = np.empty((rows, cols))
    edge = np.linspace(0, len(y), cols + 1).astype(int)
    full = np.zeros(n, complex)
    for i, c in enumerate(grid):
        b = (c / q + least) / 2.355
        full[:] = 0
        full[:len(s)] = s * np.exp(-.5 * ((f - c) / b) ** 2) * 2
        e = np.abs(np.fft.ifft(full))[:len(y)] ** 2
        cs = np.concatenate([[0], np.cumsum(e)])
        out[i] = (cs[edge[1:]] - cs[edge[:-1]]) / np.maximum(edge[1:] - edge[:-1], 1)
    return grid, 10 * np.log10(out + 1e-14)


def seam(x, seconds=.05):
    """Loop check, worst channel: the step and the bend at the seam, as multiples of the biggest ones nearby (below 1 = nothing sticks out),
    and the change of level from the last to the first 50 ms against the 95th percentile of such changes anywhere else in the loop (dB, dB)."""
    worst = [0.0, 0.0, 0.0, 99.0]
    n = sec(seconds)
    for y in two(x):
        ring_ = np.concatenate([y[-n:], y[:n]])
        d1, d2 = np.abs(np.diff(ring_)), np.abs(np.diff(ring_, 2))
        here1, here2 = d1[n - 1], d2[n - 2:n].max()
        worst[0] = max(worst[0], here1 / np.max(np.delete(d1, n - 1)))
        worst[1] = max(worst[1], here2 / np.max(np.delete(d2, [n - 2, n - 1])))
        p = np.array([np.mean(y[i:i + n] ** 2) for i in range(0, len(y) - n + 1, n // 2)])
        usual = np.percentile(np.abs(10 * np.log10((p[2:] + 1e-12) / (p[:-2] + 1e-12))), 95)
        here = 10 * np.log10((np.mean(y[:n] ** 2) + 1e-12) / (np.mean(y[-n:] ** 2) + 1e-12))
        if abs(here) - usual > abs(worst[2]) - worst[3]:
            worst[2:] = [here, usual]
    return tuple(float(v) for v in worst)


def width(x):
    """(left/right correlation, loss in dB when both are summed to mono)"""
    l, r = two(x)
    c = float(np.sum(l * r) / np.sqrt(np.sum(l * l) * np.sum(r * r)))
    return c, float(10 * np.log10(np.mean(((l + r) / 2) ** 2) / np.mean((l * l + r * r) / 2)))
