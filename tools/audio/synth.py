"""The instruments: everything the orchestra in the sewing box is made of. No samples, only small models of things that are plucked, struck, blown, rubbed and sung.

Conventions: 48 kHz; pitch as a MIDI number or in Hz; times in seconds; decays as t60 (seconds to fall by 60 dB). An instrument returns one mono note
with a peak of about `vel`; `Tape` puts notes in their place, wraps the tails of loops round to the beginning and adds the room.
Every random number comes from rng(name), so a render is always the same and one part does not change when another one does."""
import zlib

import numpy as np
from scipy import signal
from scipy.fft import irfft, next_fast_len, rfft
from scipy.ndimage import maximum_filter1d

import measure as M
from score import SR, hz

TAU = 2 * np.pi


def rng(*key):
    return np.random.default_rng(zlib.crc32("/".join(map(str, key)).encode()))


def ns(seconds):
    return int(round(seconds * SR))


def clock(seconds):
    return np.arange(ns(seconds)) / SR


def db(x):
    return 10 ** (x / 20)


# ================================================================ the tape: placing notes, panning, rooms

def hand(x, most, ahead=.005, back=.07, hop=24):
    """A hand on the fader: the gain that keeps |x| below `most`. It knows the next 5 ms, moves without a jerk and is in no hurry on the way back."""
    m = x.shape[1] // hop
    peaks = np.abs(x[:, :m * hop]).max(0).reshape(m, hop).max(1)
    w = round(ahead * SR / hop)
    down = maximum_filter1d(np.maximum(0, 20 * np.log10(peaks / most + 1e-12)), 2 * w + 1)
    for i in range(1, m):
        down[i] = max(down[i], down[i - 1] * np.exp(-hop / SR / back))
    soft = np.hanning(2 * w + 3)
    return db(-np.interp(np.arange(x.shape[1]), (np.arange(m) + .5) * hop, np.convolve(down, soft / soft.sum(), "same")))


class Tape:
    """A stereo recording of fixed length. A looping tape wraps: what rings on past the end is heard at the beginning, as in every later round."""

    def __init__(self, seconds, loop=True):
        self.n, self.loop = ns(seconds), loop
        self.x = np.zeros((2, self.n))

    def add(self, sound, at, gain=1., pan=0.):
        """pan -1 left .. 1 right, constant power. A stereo sound (2, n) is only balanced."""
        if -.035 < at < 0:                                     # a hair too early for the first beat: wait, so that the very first round starts cleanly, too
            at = 0.
        s = np.asarray(sound, float)
        a = (pan + 1) * np.pi / 4
        g = np.array([np.cos(a), np.sin(a)]) * np.sqrt(2) * gain
        s = s[None] * g[:, None] if s.ndim == 1 else s * g[:, None]
        i = int(round(at * SR))
        if self.loop:
            i %= self.n
            while s.shape[1]:
                m = min(s.shape[1], self.n - i)
                self.x[:, i:i + m] += s[:, :m]
                s, i = s[:, m:], 0
        else:
            if i < 0:
                s, i = s[:, -i:], 0
            m = min(s.shape[1], self.n - i)
            if m > 0:
                self.x[:, i:i + m] += s[:, :m]
        return self

    def stem(self):
        """An empty tape of the same length, for a group of instruments that is balanced on its own."""
        return Tape(self.n / SR, self.loop)

    def level(self, lufs):
        """As loud as `lufs` while it plays."""
        self.x *= db(lufs - M.lufs(self.x, self.loop))
        return self

    def peak(self, dbfs):
        """For big slow things, whose loudness says little."""
        self.x *= db(dbfs - M.true_peak(self.x, self.loop))
        return self

    def soften(self, above):
        """Tape: whatever sticks out more than `above` dB over the loudness is rounded off, the rest stays as it is (four times oversampled).
        Two decibels of that are warm, six of them crackle: what is higher still is turned down by hand before it gets onto the tape."""
        top = db(M.lufs(self.x, self.loop) + above)
        pad = SR
        y = np.concatenate([self.x[:, -pad:], self.x, self.x[:, :pad]], 1) if self.loop else np.pad(self.x, ((0, 0), (pad, pad)))
        y = signal.resample_poly(y * hand(y, top * db(2)), 4, 1, axis=1) / top
        knee = .55
        over = np.abs(y) > knee
        y[over] = np.sign(y[over]) * (knee + (1 - knee) * np.tanh((np.abs(y[over]) - knee) / (1 - knee)))
        self.x = signal.resample_poly(y * top, 1, 4, axis=1)[:, pad:pad + self.n]
        return self

    def mix(self, other, gain=1.):
        self.x += gain * (other.x if isinstance(other, Tape) else other)
        return self

    def room(self, kind="room", wet=.3, low=0.):
        """`low` keeps everything below that frequency out of the reverb (for drums)."""
        dry = self.x
        if low:
            dry = signal.sosfilt(signal.butter(2, low, "high", fs=SR, output="sos"), np.concatenate([dry, dry], 1) if self.loop else dry, axis=1)[:, -self.n:]
        self.x = self.x + wet * reverb(dry, kind, self.loop)
        return self

    def eq(self, *curve):
        """Gentle zero-phase equaliser: (Hz, dB) points on a logarithmic axis. Nothing is left at 0 Hz."""
        n = self.n if self.loop else next_fast_len(self.n + SR // 2)
        f = np.maximum(np.arange(n // 2 + 1) * SR / n, 1)
        g = db(np.interp(np.log(f), np.log([c[0] for c in curve]), [c[1] for c in curve]))
        g[0] = 0
        self.x = irfft(rfft(self.x, n) * g, n)[:, :self.n]
        return self


_LOUD = signal.butter(2, 90, "high", fs=SR, output="sos"), signal.butter(1, 1600, "high", fs=SR, output="sos")


def even(x, vel, seconds=.25):
    """Makes notes of one instrument equally loud: what counts is the ear's impression of the first moment, not the highest sample."""
    y = signal.sosfilt(_LOUD[0], x[:ns(seconds)])
    y = y + .6 * signal.sosfilt(_LOUD[1], y)
    return x * vel * .22 / np.sqrt((y ** 2).mean() + 1e-12)


_ROOMS = {
    # name: (t60 per octave from 125 Hz to 16 kHz), seconds of early reflections, low cut, level of the early part
    "room": ((.8, 1.1, 1.2, 1.15, .95, .7, .42, .25), .045, 170, .55),          # a wooden room with a carpet, everything is played in here
    "quilt": ((.35, .42, .45, .4, .3, .2, .14, .1), .018, 130, .8),             # under the covers: close, soft, no air
    "hills": ((1.6, 2.2, 2.6, 2.6, 2.1, 1.4, .7, .35), .12, 200, .35),          # far away over the fields
    "morning": ((.8, 1.1, 1.25, 1.3, 1.15, .9, .6, .35), .055, 180, .5),        # the same room with the windows open
}
_IR = {}


def impulse_response(kind):
    if kind not in _IR:
        t60s, early, low, share = _ROOMS[kind]
        r = rng("room", kind)
        n = ns(max(t60s) * 1.15)
        t = np.arange(n) / SR
        f = np.fft.rfftfreq(n, 1 / SR)
        octave = np.log2(np.maximum(f, 1) / 125)
        ir = np.zeros((2, n))
        for k, t60 in enumerate(t60s):
            w = np.clip(1 - np.abs(octave - k), 0, 1)
            if k == 0:
                w = np.where(octave < 0, 1, w)
            if k == len(t60s) - 1:
                w = np.where(octave > k, 1, w)
            x = np.fft.irfft(np.fft.rfft(r.standard_normal((2, n))) * np.sin(w * np.pi / 2), n)
            ir += x * 10 ** (-3 * t / t60)
        ir *= 1 - np.exp(-np.maximum(t - .004, 0) / (early * .5))
        ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
        first = np.zeros((2, n))
        for ch in range(2):                                    # a dozen single reflections, each duller than the one before
            for k in range(13):
                d = ns(.0045 + early * ((k + r.uniform(.1, .9)) / 13) ** 1.3)
                first[ch, d] += r.choice([1, 1, 1, -1]) * .8 ** k
        first = signal.sosfilt(signal.butter(1, 5200, fs=SR, output="sos"), first, axis=1)
        first /= np.sqrt((first ** 2).sum(1, keepdims=True))
        ir = np.sqrt(1 - share ** 2) * ir + share * first
        ir = signal.sosfilt(signal.butter(2, low, "high", fs=SR, output="sos"), ir, axis=1)
        ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
        _IR[kind] = tuned(ir, lambda m: np.interp(np.log2(hz(m) / 125), np.arange(len(t60s)), t60s), early * .5)
    return _IR[kind]


SCALE = [m for m in range(50, 101) if m % 12 in (0, 1, 2, 4, 6, 7, 9, 11)]             # D3 to E7: whatever is played in this piece


def tuned(ir, t60, build, lean=45., reach=4):
    """A room that is kind to the notes of the piece. In any room a held note meets its own echo: here it doubles, there it is cancelled, and
    on one ear more than on the other, so that a tune jumps from side to side. This room answers every note of SCALE with a single clean echo of
    average strength, as loud on the left as on the right, `lean` degrees ahead on one side and as much behind on the other: wide, but in the middle."""
    n, size = ir.shape[1], 1 << 19
    H = rfft(ir, size)                                         # the answer of the room every .09 Hz
    bin_ = size / SR
    rows = []
    for i, m in enumerate(SCALE):
        a = np.log(1000) / t60(m)                              # an echo that dies like this is a / TAU Hz wide; `reach` times as far on both sides is cleared
        wide = min(reach, .4 * .0595 * hz(m) / (a / TAU))      # ... but not as far as the next semitone
        mean = np.sqrt((np.abs(H[:, int(hz(m - 2) * bin_):int(hz(m + 2) * bin_)]) ** 2).mean())
        turn = np.exp(1j * np.radians(lean) * (1 if i % 2 else -1))
        rows += [(hz(m) + off * a / TAU, a, mean / (1 + 1j * off) * turn, mean / (1 + 1j * off) / turn) for off in np.linspace(-wide, wide, 2 * int(np.ceil(wide / .55)) + 1)]
    f, a = np.array([r[:2] for r in rows]).T
    want = np.array([r[2:] for r in rows])
    x = f * bin_
    have = (H[:, x.astype(int)] * (1 - x % 1) + H[:, x.astype(int) + 1] * (x % 1)).T
    start = ns(.004)

    def reply(sign):                                           # how single echoes (columns) answer at the frequencies f (rows): two geometric series
        out = 0
        for share, extra in ((1, 0), (-np.exp(.004 / build), 1 / build)):
            z = np.exp((-a[None] - extra + 1j * TAU * (sign * f[None] - f[:, None])) / SR)
            out = out + share * (z ** start - z ** n) / (1 - z)
        return out
    up, down = reply(1), reply(-1)
    cos, sin = (up + down) / 2, (up - down) / 2j
    A = np.block([[cos.real, sin.real], [cos.imag, sin.imag]])
    miss = want - have
    c = np.linalg.solve(A.T @ A + 1e-5 * np.trace(A.T @ A) / len(A) * np.eye(len(A)), A.T @ np.concatenate([miss.real, miss.imag]))
    t = np.arange(start, n) / SR
    for k in range(len(f)):
        e = (1 - np.exp(-(t - .004) / build)) * np.exp((-a[k] + 1j * TAU * f[k]) * t)
        ir[:, start:] += c[k][:, None] * e.real + c[k + len(f)][:, None] * e.imag
    return ir


def comb_ir():
    """The other teeth of the music box: they are tuned to the same five notes and sing along, very softly. A partial that hits a tooth
    exactly comes back as loud as it was sent, on both sides."""
    if "comb" not in _IR:
        r = rng("comb")
        teeth = [m for m in range(88, 108) if m % 12 in (2, 4, 6, 9, 11)]             # E6 to B7
        parts = [(hz(m) * 2 ** (r.normal(0, 2) / 1200), r.uniform(.6, 1) * (hz(m) / hz(90)) ** .5, 1.1 * (hz(90) / hz(m)) ** .5) for m in teeth]
        turn = r.uniform(0, TAU, len(teeth))
        ir = np.stack([modes(1.3, parts, phase=p) for p in (turn, np.pi - turn)])
        _IR["comb"] = ir / np.abs(np.fft.rfft(ir, axis=1)).max()
    return _IR["comb"]


def reverb(x, kind="room", loop=True):
    """Only the room, without the direct sound. Left hears a bit of right and the other way round."""
    ir = comb_ir() if kind == "comb" else impulse_response(kind)
    n = x.shape[1]
    send = np.stack([.82 * x[0] + .57 * x[1], .57 * x[0] + .82 * x[1]])
    if loop:
        m = ir.shape[1]
        if m > n:                                              # wrap a room that is longer than the loop
            ir = np.pad(ir, ((0, 0), (0, -m % n))).reshape(2, -1, n).sum(1)
        return irfft(rfft(send, n) * rfft(ir, n), n)
    m = next_fast_len(n + ir.shape[1])
    return irfft(rfft(send, m) * rfft(ir, m), m)[:, :n]


# ================================================================ small tools

def rise(x, seconds):
    """Soft start: raised cosine over the first moment, in place."""
    m = min(len(x), max(2, ns(seconds)))
    x[:m] *= .5 - .5 * np.cos(np.pi * np.arange(m) / m)
    return x


def fall(x, seconds):
    m = min(len(x), max(2, ns(seconds)))
    x[-m:] *= .5 + .5 * np.cos(np.pi * np.arange(1, m + 1) / m)
    return x


def modes(seconds, parts, phase=None):
    """Sum of dying sines: parts = (Hz, amplitude, t60). phase: None = all start at 0 like something that is struck."""
    n = ns(seconds)
    out = np.zeros(n)
    for i, (f, a, t60) in enumerate(parts):
        if f > 18000 or a == 0:
            continue
        m = min(n, ns(t60 * 1.5) + 8)
        t = np.arange(m) / SR
        s = a * 10 ** (-3 * t / t60) * np.sin(TAU * f * t + (0 if phase is None else phase[i]))
        out[:m] += fall(s, .004) if m < n else s
    return out


def noise(seconds, r, lo=None, hi=None, order=2):
    x = r.standard_normal(ns(seconds))
    if lo:
        x = signal.sosfilt(signal.butter(order, lo, "high", fs=SR, output="sos"), x)
    if hi:
        x = signal.sosfilt(signal.butter(order, hi, "low", fs=SR, output="sos"), x)
    return x


def wander(n, rate, r, knots=None):
    """Smooth random curve around 0 with a standard deviation of 1; `rate` = how many turns per second."""
    k = max(4, int(n / SR * rate) + 4)
    v = r.standard_normal(k) if knots is None else knots
    x = np.linspace(0, k - 1.001, n)
    i = x.astype(int)
    u = x - i
    u = u * u * (3 - 2 * u)
    return v[i] * (1 - u) + v[i + 1] * u


def curve(n, points):
    """Smooth line through (seconds, value) points (no overshoot)."""
    t, v = np.array(points, float).T
    x = np.arange(n) / SR
    i = np.clip(np.searchsorted(t, x, "right") - 1, 0, len(t) - 2)
    u = np.clip((x - t[i]) / (t[i + 1] - t[i]), 0, 1)
    u = u * u * (3 - 2 * u)
    return v[i] * (1 - u) + v[i + 1] * u


def warm(x, drive=1.):
    """Gentle tape-like saturation; the level of small signals stays the same."""
    return np.tanh(drive * x) / drive


def air(n, shape, r, width=.75, size=2048, loop=True):
    """Noise with a spectrum that moves: shape(f, t) -> magnitude, f (1, bins) in Hz, t (frames, 1) in seconds. Stereo; width 0 = mono."""
    hop = size // 2
    frames = -(-n // hop)
    f = np.maximum(np.fft.rfftfreq(size, 1 / SR), 1)[None]
    mag = shape(f, (np.arange(frames)[:, None] * hop) / SR)
    win = np.sin(np.pi * (np.arange(size) + .5) / size) * np.sqrt(SR / size)
    out = []
    for _ in range(3):
        z = (r.standard_normal((frames, size // 2 + 1)) + 1j * r.standard_normal((frames, size // 2 + 1))) * mag
        y = np.fft.irfft(z, size, axis=1) * win
        x = np.zeros((frames + 1) * hop)
        for k in range(2):
            x[k * hop:k * hop + frames * hop] += y[:, k * hop:(k + 1) * hop].ravel()
        if loop:
            x[:hop] += x[frames * hop:]
        out.append(x[:n])
    m = np.sqrt(1 - width ** 2)
    return np.stack([m * out[0] + width * out[1], m * out[0] + width * out[2]])


def bump(f, centre, octaves):
    """A soft hill in the spectrum, as wide as `octaves` at half power."""
    return np.exp(-.5 * (np.log2(f / centre) / (octaves * .6)) ** 2)


def chord_of(phase, amps):
    """Harmonics: sum of amps[k] * sin((k + 1) * phase). An amplitude may be an array, and complex (then it turns the phase)."""
    z = np.exp(1j * phase)
    w = z.copy()
    out = np.zeros(len(phase))
    for k, a in enumerate(amps):
        out += (a * w).imag
        if k + 1 < len(amps):
            w *= z
    return out


HOP = 192                                                      # control rate: 250 values per second


def slow(n):
    """Number of control points for n samples."""
    return n // HOP + 2


def fast(c, n):
    """Control curve -> one value per sample."""
    i = np.arange(n) // HOP
    u = (np.arange(n) % HOP) / HOP
    return c[i] * (1 - u) + c[i + 1] * u


# ================================================================ plucked and struck

def music_box(m, vel=1., r=None, blanket=0., seconds=3.2):
    """A steel tooth of the comb, let go by a pin. `blanket` 0..1 wraps the box up."""
    f = hz(m) * 2 ** (r.normal(0, .6) / 1200)
    t60 = 2.5 * (600 / f) ** .55
    split = r.uniform(.5, .9)                                  # two teeth per note, never quite the same: slow shimmer, about one beat per second
    d = 2 ** (split / 1200)
    hard = (1 - .72 * blanket) * (.75 + .25 * vel)
    lid = 1 - .45 * blanket                                    # what the wood gives back: a tooth alone is nearly a bare sine, the box it stands in is not
    parts = [(f / d, .62, t60), (f * d, .42, t60 * .85), (1.9985 * f, .13 * lid, t60 * .75), (2.003 * f, .13 * lid, t60 * .6),
             (3.008 * f, .11 * lid, t60 * .55), (4.02 * f, .050 * lid, t60 * .42), (5.03 * f, .022 * lid, t60 * .3),
             (6.27 * f * r.uniform(.99, 1.01), .27 * hard ** 1.5, .34 * (700 / f) ** .3), (6.31 * f, .09 * hard ** 1.5, .16),
             (17.5 * f, .03 * hard ** 2, .06)]
    x = rise(modes(seconds, parts), .0012 + .002 * blanket)
    k = ns(.10)
    click = noise(.10, r, 2200, 7500) * np.exp(-np.arange(k) / SR / .0022) * .06 * hard ** 2
    wood = modes(.22, [(212, .045, .10), (348, .075, .085), (505, .065, .07), (742, .055, .055), (1120, .035, .04), (1690, .022, .03)])
    x[:k] += click
    x[:len(wood)] += rise(wood, .001)[:len(x)]
    return fall(even(x, vel), .05)


def kalimba(m, vel=1., r=None, seconds=1.6):
    """A flat steel tongue on a hollow piece of wood, played with the thumb."""
    f = hz(m) * 2 ** (r.normal(0, 2) / 1200)
    n = ns(seconds)
    t = np.arange(n) / SR
    t60 = 1.25 * (300 / f) ** .5
    ph = TAU * f * (t + .0009 * (1 - np.exp(-t / .03)))        # the pitch settles from a little above
    x = np.zeros(n)
    for k, a, d in ((1, 1, t60), (2, .25, t60 * .75), (3, .11, t60 * .55), (4, .040, t60 * .4), (5, .018, t60 * .3)):
        x += a * 10 ** (-3 * t / d) * np.sin(k * ph)
    x += modes(seconds, [(5.42 * f, .15 * vel ** .5, .11), (5.95 * f, .07, .06), (11.3 * f, .04 * vel, .035)])
    rise(x, .0022)
    k = ns(.06)
    x[:k] += noise(.06, r, 500, 2600) * np.exp(-np.arange(k) / SR / .006) * .07
    wood = modes(.25, [(174, .10, .12), (246, .12, .10), (371, .08, .08), (560, .05, .06)])
    x[:len(wood)] += rise(wood, .002)
    return fall(even(x, vel), .06)


def string(f, seconds, t60, t60_high, at=.17, finger=.0012, high=2500., grain=.04, r=None):
    """Karplus and Strong: a pulse going round a loop that swallows high notes first. `at` = where it is plucked, `finger` = how soft (seconds)."""
    n = ns(seconds)
    period = SR / f
    g = 10 ** (-3 / (f * t60))                                 # what one round leaves of the fundamental ...
    gh = 10 ** (-3 / (f * t60_high))                           # ... and of the overtones at `high`
    b = min(.49, (1 - gh / g) / (1 - np.cos(TAU * high / SR)))
    whole = int(period - 2)
    d = period - whole - 1                                     # the rest, 1 <= d < 2, by Lagrange interpolation over four taps
    lag = [np.prod([(d - j) / (i - j) for j in range(4) if j != i]) for i in range(4)]
    taps = g * np.convolve([b / 2, 1 - b, b / 2], lag)
    a = np.zeros(whole + len(taps))
    a[0] = 1
    a[whole:] -= taps
    w = max(3, ns(finger))
    e = np.zeros(n)
    p = np.hanning(w + 2)[1:-1]
    e[:w] = p / p.sum() ** .5
    if grain:
        k = min(n, int(period))
        e[:k] += grain * signal.lfilter([.3], [1, -.7], r.standard_normal(k))
    c = max(1, int(at * period))
    e[c:] -= e[:-c] * .9
    return signal.lfilter([1.], a, e)


_BODY = {
    "viola": [(119, .30, .10), (203, 1., .085), (231, .8, .075), (347, .55, .06), (462, .75, .05), (571, .5, .045), (702, .32, .04), (985, .28, .03), (1430, .22, .02),
              (2150, .20, .012), (2900, .12, .009)],
    "guitar": [(98, 1., .14), (196, .9, .10), (222, .7, .09), (322, .4, .07), (412, .4, .06), (558, .3, .05), (780, .25, .04), (1150, .2, .03), (1750, .12, .02)],
}
_BODY_IR = {}


def body(x, kind, amount=.6):
    """The wooden box the string is stretched over."""
    if kind not in _BODY_IR:
        ir = modes(.16, _BODY[kind], phase=rng("body", kind).uniform(0, TAU, len(_BODY[kind])))
        _BODY_IR[kind] = ir / np.sqrt((ir ** 2).sum())
    y = signal.fftconvolve(x, _BODY_IR[kind])[:len(x)]
    return (1 - amount) * x + amount * y


def pizz(m, vel=1., r=None, seconds=1.1, ring=1.):
    """A finger and a gut string on something between a viola and a cello. Two or three people, not quite together."""
    f = hz(m)
    out = np.zeros(ns(seconds + .05))
    for k in range(3):
        ff = f * 2 ** (r.normal(0, 4) / 1200)
        x = string(ff, seconds, ring * .85 * (147 / f) ** .45, .10 * ring, at=r.uniform(.13, .22), finger=.0009 + .0009 * (1.1 - vel), r=r)
        y = string(ff * 1.0011, seconds, ring * .4 * (147 / f) ** .4, .05 * ring, at=r.uniform(.2, .3), finger=.0016, r=r)
        x = .7 * x + .5 * y
        j = ns(abs(r.normal(0, .004)))
        out[j:j + len(x)] += x * (1, .7, .55)[k]
    out = body(out, "viola", .62)
    out = signal.sosfilt(signal.butter(1, 5500, fs=SR, output="sos"), signal.sosfilt(_LOUD[0], out))
    return fall(even(warm(rise(out, .0012) / np.abs(out).max(), 2.), vel), .08)


def glockenspiel(m, vel=1., r=None, seconds=2.6):
    """Steel bar, rubber mallet."""
    f = hz(m) * 2 ** (r.normal(0, 1) / 1200)
    s = (1200 / f) ** .4
    x = modes(seconds, [(f * .9996, .6, 2.1 * s), (f * 1.0005, .4, 1.7 * s), (2.756 * f, .15 * vel, .70 * s), (5.404 * f, .045 * vel ** 2, .20 * s), (2.003 * f, .075, 1.2 * s), (3.01 * f, .025, .8 * s)])
    rise(x, .0016)
    k = ns(.04)
    x[:k] += noise(.04, r, 900, 3800) * np.exp(-np.arange(k) / SR / .0035) * .05
    return fall(even(x, vel), .06)


# ================================================================ blown

def brass(m, seconds, vel=1., r=None, kind="horn", loud=.5, attack=.045, release=.07, vibrato=0., scoop=35., held=None):
    """Lips, a tube and a bell. The louder, the brighter: every partial grows faster than the one below it. A short note is one push of air and on its
    way down as soon as it has bloomed; a long one leans on its beginning, gives way and swells. `held` = 0 push .. 1 long (left out: by its length)."""
    f = hz(m)
    n = ns(seconds + release)
    c = slow(n)
    t = np.arange(c) * HOP / SR
    attack, loud = attack * r.uniform(.85, 1.15), loud * r.uniform(.92, 1.10)
    held = np.clip((seconds - .32) / .4, 0, 1) if held is None else held
    after = np.maximum(t - attack, 0)
    push = .30 + .70 * np.exp(-after / .12)
    sung = .56 + .44 * np.exp(-after / .08) + .44 * np.sin(np.pi * np.clip(after / max(.1, seconds - attack), 0, 1) ** .85) ** 1.5
    env = np.sin(np.clip(t / attack, 0, 1) * np.pi / 2) ** 1.7 * ((1 - held) * push + held * sung)
    env *= np.where(t < seconds, 1, np.maximum(0, 1 - (t - seconds) / release) ** 2)
    env *= 1 + .035 * wander(c, 6 * HOP, r)
    cents = -scoop * np.exp(-t / .022) + 3 * wander(c, 3 * HOP, r) + r.normal(0, 3) - 14 * np.clip((t - seconds) / release, 0, 1)
    if vibrato:
        cents += vibrato * np.clip((t - .25) / .3, 0, 1) * np.sin(TAU * r.uniform(4.6, 5.3) * t + r.uniform(0, TAU))
    phase = TAU * np.cumsum(fast(f * 2 ** (cents / 1200), n)) / SR
    low, mid, top = {"tuba": (95, 260, 900), "horn": (170, 420, 1500), "euphonium": (150, 380, 1700), "trumpet": (260, 1100, 3200)}[kind]
    K = int(min(26, 6500 / f))
    k = np.arange(1, K + 1)
    fk = k * f
    tone = 1 / (1 + (low / fk) ** 2) * (1 + .9 * bump(fk, mid, 1.2)) / (1 + (fk / top) ** 3)
    e = env[:, None]
    steep = 1.05 - .72 * np.clip(loud * e, 0, 1)               # nepers per partial
    amps = tone * np.exp(-steep * (k - 1)) * e
    turn = np.exp(1j * r.uniform(0, TAU, K) * .35)
    x = chord_of(phase, [fast(amps[:, i], n) * turn[i] for i in range(K)])
    puff = noise(n / SR, r, 250, 1800) * fast(env * np.exp(-t / .04), n) * .07 + noise(n / SR, r, 400, 3000) * fast(env, n) * .006
    x = x / (np.abs(x).max() + 1e-9) + puff
    return warm(x, .7) * vel


# ================================================================ sung

VOWELS = {                                                     # formants, bandwidths, how much duller than an open mouth (dB per octave above 500 Hz)
    "m": ((250, 1080, 2250, 3200), (75, 220, 300, 380), 9.),
    "u": ((330, 780, 2350, 3250), (70, 100, 170, 250), 4.),
    "o": ((450, 850, 2550, 3300), (75, 95, 150, 230), 1.5),
    "a": ((700, 1180, 2600, 3450), (90, 110, 160, 240), 0.),
    "i": ((300, 2250, 2950, 3600), (60, 110, 170, 240), -3.5),                        # a small mouth that smiles: brighter than any other vowel
    "e": ((460, 1950, 2650, 3500), (70, 110, 160, 240), 0.),
}


def mouth(vowels, where):
    """Formants, bandwidths, dullness along a path of vowels; `where` = position on the path (0 .. len - 1) for every control point."""
    t = [np.array([np.concatenate([VOWELS[v][0], VOWELS[v][1], [VOWELS[v][2]]]) for v in vowels])][0]
    i = np.clip(where.astype(int), 0, max(0, len(vowels) - 2))
    u = (where - i)[:, None] if len(vowels) > 1 else 0
    p = t[i] * (1 - u) + t[np.minimum(i + 1, len(vowels) - 1)] * u
    return p[:, :4], p[:, 4:8], p[:, 8]


def tract(fk, formants, widths, dull, size):
    """Complex response of the vocal tract at the frequencies fk (points, partials)."""
    h = np.ones(fk.shape, complex)
    for i in range(formants.shape[1]):
        F, B = formants[:, i:i + 1] * size, widths[:, i:i + 1] * size
        h = h * F ** 2 / (F ** 2 - fk ** 2 + 1j * fk * B)
    return h * 10 ** (-dull[:, None] * np.maximum(np.log2(fk / 500), 0) / 20)


def sing(freq, loud, vowels, where, r, size=1., tilt=1.25, rough=1., top=5500.):
    """One voice. freq, loud, where: control curves (HOP samples apart). Jitter, shimmer and the bends of the mouth are in here, vibrato is in freq."""
    c = len(freq)
    n = (c - 2) * HOP
    f = freq * 2 ** (rough * (3.5 * wander(c, 14 * HOP, r) + 5 * wander(c, 1.3 * HOP, r)) / 1200)
    e = loud * (1 + rough * (.05 * wander(c, 9 * HOP, r) + .06 * wander(c, 1.5 * HOP, r)))
    phase = TAU * np.cumsum(fast(f, n)) / SR + r.uniform(0, TAU)
    K = int(max(2, min(40, top / f.max())))
    k = np.arange(1, K + 1)
    fk = f[:, None] * k
    h = tract(fk, *mouth(vowels, where), size) * k ** -tilt * e[:, None]
    h = h * np.exp(1j * r.uniform(-.6, .6, K))
    return chord_of(phase, [fast(h[:, i], n) for i in range(K)])


def vibrato(c, r, depth=16., rate=5.2, after=.5, grow=.6):
    """Cents, one value per control point: starts late and is never regular."""
    t = np.arange(c) * HOP / SR
    speed = rate * (1 + .05 * wander(c, 1.2 * HOP, r)) * r.uniform(.93, 1.07)
    return depth * r.uniform(.7, 1.25) * np.clip((t - after * r.uniform(.6, 1.4)) / grow, 0, 1) * np.sin(TAU * np.cumsum(speed) * HOP / SR + r.uniform(0, TAU))


# ================================================================ percussion from the sewing box

def drum(phase, t, parts, spread=8):
    """The harmonics of something big and soft: parts = (number, amplitude, seconds to fall to a third). Their phases are spread so that they do not pile up."""
    return sum(a * np.exp(-t / d) * np.sin(k * phase + np.pi * k * (k - 1) / spread) for k, a, d in parts)


def heart(deep=1., vel=1., r=None, knock=1., seconds=.7, chest=1.):
    """One half of a heartbeat: a soft wall of muscle, felt more than heard. It settles on D2 (times `deep`). `knock` = how much there is between 200 and
    600 Hz, short and round: that is all a telephone has of it. `chest` = how long the body swings along."""
    t = clock(seconds)
    ph = TAU * np.cumsum(deep * (73.4 + 33 * np.exp(-t / .028) - 3 * np.clip(t / .4, 0, 1))) / SR
    x = warm(1.1 * rise(np.exp(-t / (.105 * chest)) * np.sin(ph) + .30 * np.exp(-t / (.06 * chest)) * np.sin(2 * ph + .4), .011), .8)
    skin = drum(ph, t, ((3, .26, .050), (4, .23, .046), (5, .18, .040), (6, .12, .034), (7, .07, .028), (8, .04, .024)))
    tap = modes(seconds, [(deep ** 2 * 208 * r.uniform(.98, 1.02), .27, .12), (deep ** 2 * 294, .19, .09), (deep ** 2 * 415, .08, .06)])
    felt = noise(seconds, r, 120, 500) * np.exp(-t / .022) * .13
    return fall((x + knock * (rise(tap, .005) + rise(felt, .006) + rise(skin, .007))) * vel, .15)


def stroke(seconds, r, start=1000., end=2000., peak=.35, vel=1., dry=.5):
    """A hand wiping over cotton: noise with a moving centre and the small roughness of the weave."""
    n = ns(seconds)
    t = np.arange(n) / n
    env = np.where(t < peak, np.sin(np.clip(t / peak, 0, 1) * np.pi / 2) ** 1.6, np.cos(np.clip((t - peak) / (1 - peak), 0, 1) * np.pi / 2) ** 2)
    weave = 1 + dry * (np.abs(noise(seconds, r, 60, 420, 1)) * 2.2 - .9)
    bend = lambda f, s: (bump(f, start * (end / start) ** np.clip(s / seconds, 0, 1), 1.3) + .10 * bump(f, 5200, 1.3)) / (1 + (f / 7500) ** 4)
    x = air(n, bend, r, width=0, size=512, loop=False)[0]
    x = x * env * weave
    return x / (np.abs(x).max() + 1e-9) * vel


def button(r, vel=1., size=1.):
    """One plastic button falling on others."""
    f = r.uniform(1500, 2300) / size
    x = modes(.06, [(f, .5, .022), (f * 1.62, .4, .016), (f * 2.4, .25, .012), (f * 3.7, .1, .008)], phase=r.uniform(0, TAU, 4))
    return rise(x, .0004) * vel


def tin(r, vel=1., hits=5, spread=.035):
    """A few buttons shaken in a biscuit tin."""
    walls = [(f * r.uniform(.985, 1.015), a, t) for f, a, t in
             ((440, .15, .07), (740, .28, .07), (988, .28, .07), (1480, .24, .065), (2217, .20, .055), (2960, .13, .045), (3951, .09, .035), (5274, .05, .03))]
    at = np.sort(np.abs(r.normal(0, spread, hits)))
    at -= at[0]
    x = np.zeros(ns(max(.22, at[-1] + .17)))                   # until the last button has died away
    for a in at:
        g = r.uniform(.4, 1) * np.exp(-a / .05)
        b = button(r, g, r.uniform(.8, 1.25))
        w = rise(modes(.16, walls, phase=r.uniform(0, TAU, len(walls))), .0008) * g * .5
        j = ns(a)
        x[j:j + len(b)] += b * .7
        x[j:j + len(w)] += w
    x = signal.sosfilt(signal.butter(1, 5200, fs=SR, output="sos"), x)
    return fall(x / np.abs(x).max() * vel, .03)


def thimble(r, vel=1., wood=1.):
    """A steel thimble on the lid of the box."""
    x = modes(.16, [(2349 * r.uniform(.99, 1.01), .34, .05), (3729, .19, .035), (5588, .08, .022), (880, .32 * wood, .035), (1480, .22 * wood, .03), (587, .24 * wood, .04), (370, .14 * wood, .05)],
              phase=r.uniform(0, 1, 7))
    return fall(rise(x, .0007) * vel, .02)


def snare(r, vel=1., seconds=.22, wires=1., skin=1.):
    """A small drum under a wire brush, felt on the skin."""
    t = clock(seconds)
    f = 1 + .25 * np.exp(-t / .012)
    ph = TAU * np.cumsum(182 * f) / SR
    x = skin * (.22 * np.exp(-t / .020) * np.sin(ph) + .17 * np.exp(-t / .017) * np.sin(1.58 * ph + .7) + .11 * np.exp(-t / .014) * np.sin(2.24 * ph + 1.9))
    hiss = signal.sosfilt(signal.butter(2, 5200, fs=SR, output="sos"), noise(seconds, r, 1100, None, 1)) * (np.exp(-t / (.042 + .022 * vel)) * .28 + np.exp(-t / .012) * .10) * wires
    return fall(rise(x + hiss, .0022) * vel, .03)


def thump(f=52., vel=1., r=None, seconds=1.4, fall_=1.7, body_=.35, earth=.2, skin=1.2):
    """Something enormous comes down on something soft. `body_` = the first overtones. `skin` (harmonics up to 700 Hz, short) and `earth` (the dull
    noise of the ground) are what small speakers have of it."""
    t = clock(seconds)
    ph = TAU * np.cumsum(f * (1 + (fall_ - 1) * np.exp(-t / .045))) / SR
    x = np.exp(-t / .26) * np.sin(ph) + body_ * np.exp(-t / .16) * np.sin(2 * ph + .5) + .5 * body_ * np.exp(-t / .11) * np.sin(3 * ph + 1.3) + .22 * body_ * np.exp(-t / .07) * np.sin(4.1 * ph)
    x = warm(rise(x, .016) * 1.4, .9)
    ks = [k for k in range(4, 20) if 170 < k * f < 720]
    over = drum(ph, t, [(k, .49 / len(ks) ** .5 * (250 / (k * f)) ** 1.1, .085 * (200 / (k * f)) ** .6) for k in ks], 1.3 * len(ks))
    ground = noise(seconds, r, 70, 620) * np.exp(-t / .07) * earth
    return fall(x + rise(ground, .012) + skin * rise(over, .014), .2) * vel


def lid(r, vel=1., seconds=1.1, bright=1.):
    """The lid of the biscuit tin, played as a cymbal with a soft stick."""
    q = rng("lid")                                             # always the same lid
    f = np.geomspace(760, 9500, 54) * q.uniform(.97, 1.03, 54)
    a = q.uniform(.4, 1, 54) * (f / 2500) ** (-.25 + .25 * bright) / 10
    t60 = .22 + .85 * (2200 / f) ** .6 * q.uniform(.7, 1.2, 54)
    x = modes(seconds, [(f[i], a[i] * r.uniform(.7, 1.2), min(1.4, t60[i])) for i in range(54)], phase=r.uniform(0, TAU, 54))
    x += noise(seconds, r, 3000, 8000, 1) * np.exp(-clock(seconds) / .06) * .05 * bright
    return fall(rise(x, .003), .2) * vel


# ================================================================ under the covers

def felt_piano(m, vel=1., r=None, seconds=4.6):
    """An old piano with a strip of felt between hammers and strings."""
    f = hz(m)
    n = ns(seconds)
    t = np.arange(n) / SR
    stiff = 3e-4 * (f / 262) ** 1.1
    dark = 330 + 330 * vel
    x = np.zeros(n)
    long = 6.5 * (220 / f) ** .45
    for s, (cents, a) in enumerate(((-.7, .36), (.1, .36), (.9, .28))):
        for k in range(1, 15):
            fk = k * f * np.sqrt(1 + stiff * k * k) * 2 ** ((cents + r.normal(0, .15)) / 1200)
            amp = a * np.exp(-((fk / dark) ** .95)) * (.25 + abs(np.sin(np.pi * k * .121)) / .37)
            if amp < 2e-4 or fk > 7000:
                break
            t60 = long / (1 + (fk / 1100) ** 1.1)
            u = t[:ns(1.2 * t60)]
            x[:len(u)] += amp * (.58 * 10 ** (-3 * u / (t60 * .45)) + .42 * 10 ** (-3 * u / t60)) * np.sin(TAU * fk * u + r.uniform(-.3, .3))
    x = warm(rise(x / np.abs(x).max(), .009), 1.2)
    k = ns(.25)
    key = modes(.25, [(82, .06, .14), (131, .05, .12), (196, .045, .09), (310, .025, .07)]) + noise(.25, r, 250, 1300) * np.exp(-np.arange(k) / SR / .016) * .022
    x[:k] += rise(key, .004)
    return fall(even(x, vel, .4), .4)


def glass(m, seconds, vel=1., r=None, attack=.55, release=.9):
    """A wet finger on the rim of a turning glass, twice, a little out of tune with itself. Stereo."""
    out = []
    n = ns(seconds + release)
    c = slow(n)
    t = np.arange(c) * HOP / SR
    for side in (-1, 1):
        a = attack * r.uniform(.8, 1.3)
        e = np.clip(t / a, 0, 1) ** 1.7 * np.clip((seconds + release * .9 - t) / release, 0, 1) ** 1.8
        e = e * (1 + .13 * np.sin(TAU * 1.25 * t + r.uniform(0, TAU)) + .07 * wander(c, 5 * HOP, r))
        f = hz(m) * 2 ** ((side * 2.2 - 14 * np.exp(-t / .12) + 2.5 * wander(c, .8 * HOP, r)) / 1200)
        ph = TAU * np.cumsum(fast(f, n)) / SR + r.uniform(0, TAU)
        x = chord_of(ph, [fast(e, n), .17 * fast(e ** 1.4, n), .085 * fast(e ** 1.8, n), .035 * fast(e ** 2, n)])
        rub = signal.sosfilt(signal.butter(2, 26, fs=SR, output="sos"), r.standard_normal((2, n)), axis=1)      # stick and slip: the tone itself is rough
        x += .9 * (rub[0] * np.cos(ph) - rub[1] * np.sin(ph)) * fast(e, n)
        x += noise(n / SR, r, 1800, 5200, 1) * fast(e, n) * .005
        out.append(x)
    return np.stack(out) * vel * .8


def bell(m, vel=1., r=None, seconds=3.):
    """A small bell with a woollen hat on the clapper."""
    f = hz(m)
    s = (1000 / f) ** .4
    x = modes(seconds, [(f * .5, .07, 1.6 * s), (f * .9995, .6, 2.6 * s), (f * 1.0007, .4, 2.2 * s), (2.0 * f, .16, 1.3 * s), (2.41 * f, .10, .8 * s), (3.01 * f, .06, .6 * s), (4.5 * f, .035, .3 * s)])
    return fall(even(rise(x, .0045), vel), .2)


def pin(m, vel=1., r=None, seconds=.7):
    """Two pins with glass heads touch each other."""
    f = hz(m) * 2 ** (r.normal(0, 3) / 1200)
    return fall(rise(modes(seconds, [(f, .5, .5), (1.004 * f, .3, .36), (2.71 * f, .30, .16), (4.3 * f, .10, .07)]), .0012) * vel, .05)


def guitar(m, vel=1., r=None, seconds=.9, mute=1.):
    """A nylon string with the side of the hand on it."""
    f = hz(m) * 2 ** (r.normal(0, 2) / 1200)
    x = string(f, seconds, .62 / mute * (200 / f) ** .4, .085 / mute, at=.22, finger=.0007 + .0006 * (1.1 - vel), r=r, grain=.03)
    x = body(x, "guitar", .45)
    x = signal.sosfilt(signal.butter(1, 6500, fs=SR, output="sos"), signal.sosfilt(_LOUD[0], x))
    return fall(even(warm(rise(x, .0012) / np.abs(x).max(), 1.8), vel), .08)


# ================================================================ lines: one breath, one bow

def lead(notes, length, r, unit, attack=.05, release=.10, glide=.016, shape=.2, vib=(14, 5.3, .35, .5), scoop=0., at=0., tongue=0.):
    """A melody played by somebody with a breath or a bow: notes -> control curves (Hz, loudness) for `length` quavers and a bit. Short notes are
    slurred into the next one, after long ones (a crotchet or more) the tongue leaves a gap of `tongue` seconds. Long notes swell and start to tremble."""
    c = slow(ns(length * unit + .8))
    t = np.arange(c) * HOP / SR
    pitch = np.full(c, float(notes[0].midi))
    loud, cents = np.zeros(c), np.zeros(c)
    phase = TAU * np.cumsum(vib[1] * (1 + .05 * wander(c, 1.2 * HOP, r))) * HOP / SR + r.uniform(0, TAU)
    for k, a in enumerate(notes):
        s = a.at * unit + at + r.normal(0, .006)
        e = (a.at + a.long) * unit + at
        if k:
            pitch += (a.midi - notes[k - 1].midi) * (.5 + .5 * np.tanh((t - s) / glide))
        tied = k + 1 < len(notes) and notes[k + 1].at - a.at - a.long < .01
        e += (-tongue if tongue and a.long >= 2 else .012) if tied else -.02
        gate = np.clip((t - s + attack * .4) / attack, 0, 1) * np.clip((e + release * .6 - t) / release, 0, 1)
        gate = gate * gate * (3 - 2 * gate)
        u = np.clip((t - s) / max(.1, e - s), 0, 1)
        loud = np.maximum(loud, gate * a.vel ** .8 * (1 - shape + shape * np.sin(np.pi * np.clip(u * .85 + .12, 0, 1)) * 1.6))
        cents += (gate > .02) * np.clip((t - s - vib[2]) / vib[3], 0, 1) * (t < e + release) * vib[0] * np.sin(phase)
        if scoop and not (k and s - (notes[k - 1].at + notes[k - 1].long) * unit - at < .05):
            cents -= scoop * np.exp(-np.maximum(t - s, 0) / .035) * (t > s - .1) * (t < e)
    return 440 * 2 ** ((pitch - 69) / 12 + cents / 1200), loud * np.clip(t / (.7 * attack), 0, 1)      # nobody is louder than silence before the start


def whistle(freq, loud, r):
    """Lips and air. Mostly one partial, wrapped in breath."""
    c = len(freq)
    n = (c - 2) * HOP
    f = freq * 2 ** (4 * wander(c, 5 * HOP, r) / 1200)
    e = fast(loud * (1 + .06 * wander(c, 7 * HOP, r)), n)
    ph = TAU * np.cumsum(fast(f, n)) / SR
    x = chord_of(ph, [1., .055, .018])
    z = signal.sosfilt(signal.butter(3, 70, fs=SR, output="sos"), r.standard_normal((2, n)), axis=1)
    x = x + .85 * (z[0] * np.cos(ph) - z[1] * np.sin(ph))
    return x * e + noise(n / SR, r, 1500, 5200, 2) * e * .022


def clarinet(freq, loud, r):
    """A closed pipe: the even partials are nearly missing down low and come back higher up."""
    c = len(freq)
    n = (c - 2) * HOP
    f = freq * 2 ** (3 * wander(c, 6 * HOP, r) / 1200)
    e = np.clip(loud * (1 + .03 * wander(c, 5 * HOP, r)), 0, None)
    ph = TAU * np.cumsum(fast(f, n)) / SR
    K = int(min(17, 6000 / f.min()))
    k = np.arange(1, K + 1)
    high = np.clip((f - 330) / 400, 0, 1)[:, None]
    odd = k % 2 == 1
    fk = f[:, None] * k
    a = np.where(odd, 1 / k ** (.80 + .55 * high), (.05 + .16 * high) / k ** .5)
    a = a * np.exp(-(k - 1) * (.38 - .22 * np.clip(e, 0, 1))[:, None]) * (1 + .5 * bump(fk, 1450, .9)) / (1 + (fk / 2600) ** 3)
    a = a * np.clip(e, 0, 1.4)[:, None]
    x = chord_of(ph, [fast(a[:, i], n) for i in range(K)])
    return x + noise(n / SR, r, 700, 3800, 1) * fast(e, n) * .010


def fiddles(notes, length, r, unit, people=7, top=3800., **how):
    """A few violins playing one line, each with its own idea of where exactly the note is. Stereo."""
    out = None
    for who in range(people):
        q = rng(r.integers(1 << 30), who)
        f, e = lead(notes, length, q, unit, **{**dict(attack=.22, release=.30, glide=.03, shape=.25, vib=(q.uniform(9, 17), q.uniform(5.1, 6.1), .25, .6)), **how})
        c = len(f)
        n = (c - 2) * HOP
        f = f * 2 ** ((q.normal(0, 6) + 2.5 * wander(c, 4 * HOP, q)) / 1200)
        K = int(max(1, min(14, top * 1.6 / f.max())))
        k = np.arange(1, K + 1)
        fk = f[:, None] * k
        a = k ** -1.15 * (1 + .8 * bump(fk, 480, .5) + .5 * bump(fk, 1050, .5) + .4 * bump(fk, 2500, .8)) / (1 + (fk / top) ** 4) * e[:, None]
        x = chord_of(TAU * np.cumsum(fast(f, n)) / SR + q.uniform(0, TAU), [fast(a[:, i], n) * np.exp(1j * q.uniform(0, TAU)) for i in range(K)])
        x += noise(n / SR, q, 1500, 5000, 1) * fast(e, n) * .012
        p = (who + .5) / people * 2 - 1
        x = np.stack([x * np.cos((p * .8 + 1) * np.pi / 4), x * np.sin((p * .8 + 1) * np.pi / 4)]) / people ** .5
        d = ns(abs(q.normal(0, .012)))
        x = np.pad(x, ((0, 0), (d, 0)))
        if out is None:
            out = np.zeros((2, x.shape[1] + ns(.08)))
        m = min(out.shape[1], x.shape[1])
        out[:, :m] += x[:, :m]
    return out


def shout(m, seconds, vel=1., r=None, size=1.2, vowels="oi", bend=45.):
    """One of the crowd singing "oi": rounded, from o to i, with a tiny scoop."""
    c = slow(ns(seconds + .14))
    t = np.arange(c) * HOP / SR
    e = np.clip(t / .028, 0, 1) ** 1.2 * np.clip((seconds + .10 - t) / .12, 0, 1) ** 1.4 * (1 - .25 * np.clip(t / seconds, 0, 1))
    cents = -bend * np.exp(-t / .03) + vibrato(c, r, 12, 5.6, .25, .3) + r.normal(0, 6) - 14 * np.clip((t - seconds * .7) / .15, 0, 1)
    w = np.interp(t / seconds, [0, .34, .74, 1.], [0, .08, .86, .92])
    f = hz(m) * 2 ** (cents / 1200)
    x = sing(f, e, vowels, w, r, size * r.uniform(.94, 1.08), .72 + .9 * np.clip((m - 66) / 12, 0, 1), 1.2, 6500)      # the higher, the rounder: nobody shrieks
    n = len(x)
    x += noise(n / SR, r, 700, 3000, 1) * fast(e, n) * np.exp(-np.arange(n) / SR / .03) * np.abs(x).max() * .07
    return even(x, vel)


# ================================================================ breakfast, and the clock

def cup(m, vel=1., r=None, seconds=.9, spoon=1.):
    """A spoon against a teacup."""
    f = hz(m) * r.uniform(.998, 1.002)
    x = modes(seconds, [(f, .6, .55), (f * 1.004, .35, .42), (1.51 * f, .07, .40), (2.32 * f, .24 * spoon, .34), (3.9 * f, .09 * spoon, .14), (.52 * f, .06, .2)])
    k = ns(.03)
    x[:k] += noise(.03, r, 1200, 5000) * np.exp(-np.arange(k) / SR / .002) * .05 * spoon
    return fall(even(rise(x, .0011), vel), .1)


def gong(f, seconds, r, strikes):
    """One bell of an alarm clock: strikes = [(seconds, loudness)]. Keeps ringing while the clapper hits it again."""
    n = ns(seconds)
    e = np.zeros(n)
    for t, v in strikes:
        i = ns(t)
        if 0 <= i < n:
            e[i] += v * r.uniform(.85, 1.1)
    x = np.zeros(n)
    for ratio, a, t60 in ((1., 1., .9), (1.005, .5, .8), (2.02, .42, .5), (2.74, .40, .42), (3.76, .22, .25), (5.15, .12, .14)):
        w = TAU * f * ratio / SR                               # a resonator per mode, so that new strikes meet what is still sounding
        rr = 10 ** (-3 / (t60 * SR))
        x += a * signal.lfilter([np.sin(w)], [1, -2 * rr * np.cos(w), rr ** 2], e)
    tick = signal.fftconvolve(e, noise(.012, r, 1500, 6000) * np.exp(-clock(.012) / .0015))[:n] * .10
    return signal.sosfilt(signal.butter(1, 5500, fs=SR, output="sos"), x + tick)
