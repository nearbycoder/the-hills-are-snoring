"""The sewing box: oscillators, cloth, strings, bells, bodies. Everything the effects are made of.

Conventions: 48 kHz, float arrays, time in seconds, pitch in Hz, decay as t60 (seconds to fall by 60 dB).
Every random number comes from `rng(name)`, so a sound does not change when another one is added or rendered first.
"""
import zlib

import numpy as np
from scipy import signal
from scipy.interpolate import PchipInterpolator

SR = 48000
TAU = 2 * np.pi

# D major pentatonic, the only notes the effects know (A = 440 Hz)
NOTE = {n: 440.0 * 2 ** ((12 * (o + 1) + s - 69) / 12) for o in range(0, 9)
        for n, s in ((f"D{o}", 2), (f"E{o}", 4), (f"F#{o}", 6), (f"G{o}", 7), (f"A{o}", 9), (f"B{o}", 11))}


def rng(name):
    return np.random.default_rng(zlib.crc32(name.encode()))


def sec(s):
    return int(round(s * SR))


def clock(dur):
    return np.arange(sec(dur)) / SR


# ---------------------------------------------------------------- curves

def curve(dur, *points, kind="smooth"):
    """A line through (time, value) points: 'line', 'smooth' (no overshoot) or 'exp' (smooth in the logarithm, for pitch)."""
    t, v = np.array(points, float).T
    x = clock(dur)
    if kind == "line":
        return np.interp(x, t, v)
    if kind == "exp":
        return np.exp(PchipInterpolator(t, np.log(v))(np.clip(x, t[0], t[-1])))
    return PchipInterpolator(t, v)(np.clip(x, t[0], t[-1]))


def approach(dur, a, b, tau):
    """From a to b like a spring with a lot of felt on it (in the logarithm, so it is even for the ear)."""
    return b * (a / b) ** np.exp(-clock(dur) / tau)


def hit(dur, attack, t60, at=0.0):
    """Soft raised-cosine attack, then an exponential decay."""
    t = clock(dur) - at
    up = np.sin(np.clip(t / max(attack, 1e-4), 0, 1) * np.pi / 2) ** 2
    return np.where(t < 0, 0, up * 10 ** (-3 * np.maximum(t - attack, 0) / t60))


def wander(dur, rate, r, cycles=None):
    """A random curve of about unit size that changes its mind `rate` times a second. With `cycles` it closes into a loop."""
    n = max(4, int(np.ceil(dur * rate)) + 3)
    x = np.arange(sec(dur)) / SR * rate
    if cycles:
        n = cycles
        x = np.arange(sec(dur)) * n / sec(dur)
        k = r.standard_normal(n)
        k = np.concatenate([k[-3:], k, k[:4]])
        return PchipInterpolator(np.arange(-3, n + 4), k)(x)
    return PchipInterpolator(np.arange(n + 1), r.standard_normal(n + 1))(np.clip(x, 0, n))


def smooth(x, seconds):
    n = max(3, sec(seconds) | 1)
    w = signal.windows.hann(n + 2)[1:-1]
    return signal.fftconvolve(np.pad(x, n // 2, mode="edge"), w / w.sum(), mode="valid")


# ---------------------------------------------------------------- filters

def lp(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, hz, "low", fs=SR, output="sos"), x, axis=-1)


def hp(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, hz, "high", fs=SR, output="sos"), x, axis=-1)


def bell(x, hz, db, q=1.0):
    """Parametric equaliser (RBJ)."""
    a = 10 ** (db / 40)
    w = TAU * hz / SR
    al = np.sin(w) / (2 * q)
    return signal.lfilter([1 + al * a, -2 * np.cos(w), 1 - al * a], [1 + al / a, -2 * np.cos(w), 1 - al / a], x, axis=-1)


def hill(f, centre, up=1.5, down=2.0):
    """A spectrum like a real thing has: a soft top and straight slopes (1 = 6 dB per octave) on both sides."""
    q = np.maximum(f, 1.0) / centre
    return 2.0 / (q ** -up + q ** down)


def shape(x, spectrum, size=512):
    """Filter with a moving spectrum: spectrum(f, t) returns gains for frequencies f (1, F) and times t (T, 1). No phase shift."""
    hop = size // 4
    w = signal.windows.hann(size, sym=False) / 2               # four of these on top of each other are exactly one
    n = len(x)
    pad = np.concatenate([np.zeros(size), x, np.zeros(2 * size)])
    frames = np.lib.stride_tricks.sliding_window_view(pad, size)[::hop] * w
    t = (np.arange(len(frames)) * hop - size / 2) / SR         # middle of each frame in the time of x
    f = np.fft.rfftfreq(2 * size, 1 / SR)
    buf = np.zeros((len(frames), 2 * size))
    buf[:, size // 2:size // 2 + size] = frames                # room on both sides for the ringing of the filter
    y = np.fft.irfft(np.fft.rfft(buf, axis=1) * spectrum(f[None, :], np.clip(t, 0, n / SR)[:, None]), axis=1)
    out = np.zeros(len(pad) + 2 * size)
    for i, fr in enumerate(y):
        out[i * hop:i * hop + 2 * size] += fr
    return out[size + size // 2:size + size // 2 + n]


def at(c, t):
    """Read a per-sample curve at times t (s), for use inside `shape` spectra."""
    c = np.asarray(c, float)
    return np.interp(np.ravel(t) * SR, np.arange(len(c)), c).reshape(np.shape(t))


# ---------------------------------------------------------------- cloth, thread, paper

def white(n, r):
    return r.standard_normal(n)


def fibres(n, r, rate, wild=.6):
    """Friction is not hiss: many small catches of different strength. `rate` per second (number or curve), `wild` = how different."""
    p = np.broadcast_to(np.asarray(rate, float) / SR, (n,))
    on = r.random(n) < p
    x = np.where(on, r.lognormal(0, wild, n) * r.choice([-1.0, 1.0], n), 0)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def cloth(dur, r, speed, centre=(350, 1300), up=1.6, down=2.1, grain=.5, rate=(1500, 7000), top=4200, wild=.6, folds=.3, flop=34):
    """Cotton moving over cotton. `speed` (0..1 per sample) opens the sound: louder, brighter, denser. Nothing sizzles above `top`.
    `folds` = how unevenly it goes, `flop` = how many folds a second."""
    n = sec(dur)
    v = np.clip(speed, 0, 1)
    x = (1 - grain) * white(n, r) + grain * fibres(n, r, rate[0] + (rate[1] - rate[0]) * v, wild)
    c = centre[0] * (centre[1] / centre[0]) ** v
    y = shape(x, lambda f, t: hill(f, at(c, t), up, down) / np.sqrt(1 + (f / top) ** 6))
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-12) * v ** 1.4 * np.clip(1 + folds * wander(dur, flop, r), .1, 2.2)


# ---------------------------------------------------------------- things that ring

def ring(dur, modes, attack=0.0, at=0.0, gain=1.0):
    """Modal synthesis: modes = [(hz, amplitude, t60[, phase])]. Starts at `at` with a raised-cosine attack (0 = struck)."""
    t = clock(dur) - at
    m = t >= 0
    u = t[m]
    y = np.zeros(len(t))
    s = np.zeros(len(u))
    for f, a, d, *ph in modes:
        if f < SR * .45:
            s += a * 10 ** (-3 * u / d) * np.sin(TAU * f * u + (ph[0] if ph else 0))
    if attack > 0:
        s *= np.sin(np.clip(u / attack, 0, 1) * np.pi / 2) ** 2
    y[m] = s * gain
    return y


def strike(x, contact):
    """Soften a blow: the hammer stays on for `contact` seconds and everything above 1.6 / contact Hz is lost (felt .005, wood .001, steel .0003)."""
    n = max(3, sec(contact))
    w = signal.windows.hann(n + 2)[1:-1]
    return signal.fftconvolve(x, w / w.sum())[:len(x)]


def glide(f, partials, env=1.0):
    """Additive tone on a moving pitch f (Hz per sample): partials = [(ratio, amplitude, t60 or None[, phase])]."""
    ph = TAU * np.cumsum(f) / SR
    t = np.arange(len(f)) / SR
    y = np.zeros(len(f))
    for k, a, d, *p in partials:
        g = a * np.clip((19000 - k * f) / 5000, 0, 1)
        y += g * (10 ** (-3 * t / d) if d else 1.0) * np.sin(k * ph + (p[0] if p else 0))
    return y * env


def weight(dur, high, low, quick, soft, hold, t60, partials=((2, .45, .5), (3, .2, .3), (4, .08, .17)), sag=.75):
    """Something heavy arriving on something soft: the pitch drops from `high` to `low` while the stuffing gives way (`quick` s) and sags while it dies.
    partials = (ratio, amplitude, length relative to t60[, phase]): what a small loudspeaker hears of it. The right phases keep the sum round, so that it can be louder."""
    t = clock(dur)
    f = low * (high / low) ** np.exp(-t / quick) * 2 ** (-sag * t)
    e = np.sin(np.clip(t / soft, 0, 1) * np.pi / 2) ** 2 * 10 ** (-3 * np.maximum(t - hold, 0) / t60)
    return glide(f, [(1, 1, None)] + [(k, a, d * t60, *p) for k, a, d, *p in partials], e)


def string(dur, f, t60, r, bright=.5, pick=.27, finger=.0):
    """Karplus-Strong string, tuned by solving the loop for its own phase. bright 0..1, pick = where along the string."""
    n = sec(dur)
    a = .25 * (1 - bright) ** 1.5 + .004                       # three-tap loss in the loop: exactly one sample of delay
    w = TAU * f / SR
    need = SR / f - 1.0
    whole = int(np.floor(need - .4))
    lo, hi = -.6, .95
    for _ in range(60):                                        # the all-pass makes up the fraction, exactly at f
        c = (lo + hi) / 2
        z = np.exp(-1j * w)
        late = -np.angle((c + z) / (1 + c * z)) / w > need - whole
        lo, hi = (c, hi) if late else (lo, c)
    g = min(10 ** (-3 / (f * t60)) / (1 - 2 * a + 2 * a * np.cos(w)), .99995)
    num = np.convolve([c, 1], g * np.array([a, 1 - 2 * a, a]))
    den = np.zeros(whole + 4)
    den[:2] = [1, c]
    den[whole:whole + 4] -= num
    m = int(round(SR / f))
    k = np.arange(1, m // 2)[:, None]                          # the string pulled aside and let go, as a sum of its harmonics
    e = np.sum(np.sin(np.pi * k * pick) / k ** (2.1 - .9 * bright) * np.sin(TAU * k * np.arange(m) / m), 0)
    e = e / np.max(np.abs(e)) + finger * r.standard_normal(m)
    x = np.zeros(n)
    x[:min(m, n)] = (e - e.mean())[:n]
    return signal.lfilter([1, c], den, x)


def body(x, bank, dry=1.0):
    """Put it on a table, in a box, in a tin: bank = [(hz, t60, gain)], every resonance at unit gain on its own pitch."""
    y = dry * x
    for f, d, g in bank:
        q = 10 ** (-3 / (d * SR))
        b = (1 - q * q) / 2
        y = y + g * signal.lfilter([b, 0, -b], [1, -2 * q * np.cos(TAU * f / SR), q * q], x)
    return y


BOX = [(212, .09, .5), (338, .07, .6), (468, .06, .5), (655, .05, .35), (930, .035, .22), (1310, .025, .12)]   # small wooden sewing box
TIN = [(610, .12, .3), (905, .16, .45), (1390, .13, .4), (1835, .10, .28), (2480, .07, .14), (3310, .045, .06)]  # the biscuit tin


def china(dur, f, where=.35, hard=1.0, t60=.55):
    """A small bowl that is struck: cup, thimble, bell. It bends in rings, the higher the shorter, and whatever breaks the circle (a handle, a seam) splits every one of them
    into two tones that beat. `where` (0..1) = which of the two the blow finds, `hard` = how much of the top it wakes up."""
    x = np.zeros(sec(dur))
    rings = ((1, 1, 1, 1.0040), (2.668, .46, .50, 1.0075), (4.49, .30, .27, .9890), (6.73, .15, .14, 1.0120), (9.3, .05, .06, 1.0))      # between a hoop and a wine glass
    for q, a, d, split in rings:                               # (ratio, amplitude, length, ratio of the twin)
        a *= hard ** np.log2(q)
        x += ring(dur, [(f * q, a * np.cos(where * np.pi / 2), d * t60), (f * q * split, a * np.sin(where * np.pi / 2), .88 * d * t60)])
    return x


# ---------------------------------------------------------------- tape, room, glue

def warm(x, drive=1.0, lean=0.0):
    """Gentle saturation, oversampled. `lean` makes it one-sided (second harmonic). Quiet things pass unchanged."""
    y = signal.resample_poly(x, 4, 1, axis=-1) * drive
    y = (np.tanh(y + lean) - np.tanh(lean)) / (drive * (1 - np.tanh(lean) ** 2))
    return signal.resample_poly(y, 1, 4, axis=-1)[..., :x.shape[-1]]


def tape(x, speed):
    """Play x at a moving speed (per output sample). Cubic, reading starts at 0."""
    p = np.concatenate([[0], np.cumsum(speed)[:-1]])
    i = np.clip(p.astype(int), 1, len(x) - 3)
    u = p - i
    a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]
    y = b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))
    return np.where(p < len(x) - 3, y, 0)


def room(x, r, t60=.07, mix=.15, dark=2600, near=.004):
    """A very small room with curtains: a few early reflections, then a short soft tail. Keeps the length of x."""
    n = sec(t60 * 1.3)
    t = np.arange(n) / SR
    ir = r.standard_normal(n) * 10 ** (-3 * t / t60) * np.clip(t / near, 0, 1)
    ir = lp(hp(ir, 180, 1), dark, 2)
    g = np.abs(np.fft.rfft(ir, SR))[250:dark]                  # unit gain where the voices and bells are, so that `mix` means what it says
    return x + mix / np.sqrt(np.mean(g ** 2)) * signal.fftconvolve(x, ir)[:len(x)]


def put(total, *parts):
    """Lay (start seconds, array) parts on a table of `total` seconds."""
    out = np.zeros(sec(total))
    for s, x in parts:
        i = sec(s)
        m = min(len(x), len(out) - i)
        if m > 0:
            out[i:i + m] += x[:m]
    return out


def lay(*layers):
    """Add layers up, each the way round (+ or -) that makes the smaller peak. Nobody hears the difference, but the sum gets rounder."""
    n = max(len(x) for x in layers)
    out = np.zeros(n)
    for x in sorted(layers, key=lambda v: -np.max(np.abs(v))):
        x = np.pad(x, (0, n - len(x)))
        out = out + x if np.max(np.abs(out + x)) <= np.max(np.abs(out - x)) else out - x
    return out


def norm(x, peak=1.0):
    return x * (peak / (np.max(np.abs(x)) + 1e-12))


def level(x, rms=.1):
    """Scale to a given RMS over the loudest 50 ms: makes layers comparable when they are put together."""
    n = min(len(x), sec(.05))
    e = np.convolve(x ** 2, np.ones(n) / n, mode="valid").max()
    return x * (rms / (np.sqrt(e) + 1e-12))
