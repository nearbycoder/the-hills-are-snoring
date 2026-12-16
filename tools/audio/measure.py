"""Ears made of numbers: nobody can listen while the music is made, so everything that matters is measured.

All functions take stereo arrays (2, n) or mono ones (n,), 48 kHz. `loop=True` means that the end is followed by the beginning."""
import numpy as np
from scipy import signal

from score import SR, hz

_PRE = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585])      # ITU-R BS.1770-4 at 48 kHz
_RLB = ([1, -2, 1], [1, -1.99004745483398, .99007225036621])
BANDS = (20, 60, 150, 400, 1000, 2000, 5000, 10000, 20000)


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-9))


def two(x):
    x = np.asarray(x, float)
    return x[None] if x.ndim == 1 else x


def _powers(x, window, hop, loop):
    """Mean square of the K-weighted signal in windows, summed over the channels."""
    x = two(x)
    n = x.shape[1]
    if loop:
        x = np.concatenate([x[:, -SR:], x, x[:, :SR]], 1)
    k = signal.lfilter(*_RLB, signal.lfilter(*_PRE, x, axis=1), axis=1)
    c = np.concatenate([[0], np.cumsum((k ** 2).sum(0))])
    w, h = int(window * SR), int(hop * SR)
    a = np.arange(SR, SR + n, h) if loop else np.arange(0, max(1, n - w + 1), h)
    b = np.minimum(a + w, len(c) - 1)
    return (c[b] - c[a]) / w


def lufs(x, loop=False):
    """Integrated loudness (gated)."""
    p = _powers(x, .4, .1, loop)
    q = p[p > 10 ** ((-70 + .691) / 10)]
    if len(q) == 0:
        return -99.
    q = q[q > q.mean() / 10]
    return float(-.691 + 10 * np.log10(q.mean()))


def momentary(x, loop=False, window=.4):
    return -.691 + 10 * np.log10(_powers(x, window, .05, loop) + 1e-12)


def true_peak(x, loop=False):
    """dBTP, four times oversampled."""
    x = two(x)
    if loop:
        x = np.concatenate([x[:, -64:], x, x[:, :64]], 1)
    return float(db(np.abs(signal.resample_poly(x, 4, 1, axis=1)).max()))


def spectrum(x):
    """(frequencies, mean power spectral density) of the mono sum."""
    return signal.welch(two(x).mean(0), SR, nperseg=8192)


def bands(x):
    """Level in dB of the bands between BANDS, measured on both channels."""
    f, p = signal.welch(two(x), SR, nperseg=8192)
    p = p.mean(0) * (f[1] - f[0])
    return [float(10 * np.log10(p[(f >= a) & (f < b)].sum() + 1e-15)) for a, b in zip(BANDS, BANDS[1:])]


def centroid(x):
    f, p = spectrum(x)
    return float((f * p).sum() / p.sum())


def mono(x):
    """(correlation of left and right, dB lost when both are played through one speaker)"""
    x = two(x)
    if len(x) < 2:
        return 1., 0.
    c = float((x[0] * x[1]).sum() / np.sqrt((x[0] ** 2).sum() * (x[1] ** 2).sum() + 1e-20))
    return c, float(10 * np.log10(((x.mean(0) ** 2).sum() + 1e-20) / ((x ** 2).mean(0).sum() + 1e-20)))


def seam(x):
    """How the join of a loop compares with everywhere else. Returns a dict of plain numbers, all small when the join is inaudible:
    level = difference in dB between the last and the first 50 ms; step = the jump across the join as a multiple of the usual largest jump between
    neighbouring samples close by; slope = the same for the change of slope; burst = high-frequency energy at the join above the median of the
    surrounding second, in dB."""
    x = two(x)
    w = int(.05 * SR)
    a, b = x[:, -w:], x[:, :w]
    level = float(db(np.sqrt((a ** 2).mean()) + 1e-7) - db(np.sqrt((b ** 2).mean()) + 1e-7))
    y = np.concatenate([x[:, -SR:], x[:, :SR]], 1)
    d1, d2 = np.abs(np.diff(y, axis=1)), np.abs(np.diff(y, 2, axis=1))
    near = slice(SR - w, SR + w)
    step = float((d1[:, SR - 1] / (np.percentile(d1[:, near], 99, axis=1) + 1e-9)).max())
    slope = float((d2[:, SR - 2:SR].max(1) / (np.percentile(d2[:, near], 99, axis=1) + 1e-9)).max())
    hp = signal.sosfiltfilt(signal.butter(4, 6000, "high", fs=SR, output="sos"), y, axis=1)
    e = (hp ** 2).sum(0).reshape(-1, 96).mean(1)                # 2 ms pieces
    m = len(e) // 2
    burst = float(10 * np.log10(e[m - 1:m + 1].max() + 1e-14) - 10 * np.log10(np.median(e[m - 50:m + 50]) + 1e-14))
    return dict(level=level, step=step, slope=slope, burst=burst)


def note_at(x, t, midi, seconds=.35, loop=True):
    """What sounds at time t where `midi` should be: (error in cents, level of that partial in dB below the strongest one nearby)."""
    y = two(x).mean(0)
    i = np.arange(int(t * SR), int((t + seconds) * SR))
    y = (y[i % len(y)] if loop else y[i[i < len(y)]]) * np.hanning(len(i) if loop else (i < len(y)).sum())
    m = 1 << 19
    s = np.abs(np.fft.rfft(y, m))
    f = hz(midi)
    k = np.arange(int(f * 2 ** (-60 / 1200) * m / SR), int(f * 2 ** (60 / 1200) * m / SR) + 2)
    j = k[np.argmax(s[k])]
    return float(1200 * np.log2(j * SR / m / f)), float(db(s[j]) - db(s[int(200 * m / SR):int(6000 * m / SR)].max()))


def side_at(x, t, midi, seconds=.3, loop=True):
    """How much louder a note is on the right than on the left (dB), from time t on."""
    i = np.arange(int(t * SR), int((t + seconds) * SR))
    y = two(x)[:, i % x.shape[1] if loop else np.minimum(i, x.shape[1] - 1)]
    s = np.abs(y @ (np.hanning(len(i)) * np.exp(-2j * np.pi * hz(midi) * np.arange(len(i)) / SR)))
    return float(db(s[1]) - db(s[0]))


def lean(x, loop=False):
    """Loudness of the right side minus the left side."""
    return lufs(x[1], loop) - lufs(x[0], loop)


def onsets(x, loop=True):
    """Times at which something begins (spectral flux), in seconds."""
    y = two(x).mean(0)
    hop = 240
    if loop:
        y = np.concatenate([y[-4800:], y, y[:4800]])
    f, t, s = signal.stft(y, SR, nperseg=1024, noverlap=1024 - hop, padded=False, boundary=None)
    m = np.log1p(1000 * np.abs(s))
    flux = np.maximum(m[:, 2:] - m[:, :-2], 0).sum(0)
    flux = flux / (flux.max() + 1e-9)
    k, _ = signal.find_peaks(flux, height=.16, distance=8, prominence=.1)
    at = (k + 1) * hop / SR + 512 / SR - (4800 / SR if loop else 0)
    return at[(at >= -.01) & (at < two(x).shape[1] / SR)]


# ---------------------------------------------------------------- who covers whom

def _erb_bands(n=40, lo=40, hi=14000):
    e = lambda f: 21.4 * np.log10(.00437 * f + 1)
    c = np.linspace(e(lo), e(hi), n + 1)
    return (10 ** (c / 21.4) - 1) / .00437


def excitation(x, hop=.1):
    """Energy per ear band (about 40) and 100 ms, spread a little to the neighbours as the ear does: (bands, frames)."""
    edges = _erb_bands()
    h = int(hop * SR)
    f, _, s = signal.stft(two(x), SR, nperseg=4096, noverlap=4096 - h, padded=False)
    p = (np.abs(s) ** 2).sum(0)
    e = np.stack([p[(f >= a) & (f < max(b, a + 12))].sum(0) for a, b in zip(edges, edges[1:])])
    m = len(e)
    d = np.arange(m)[:, None] - np.arange(m)[None]              # masker band -> band: steep downwards, shallow upwards
    spread = 10 ** (np.where(d >= 0, -10. * d, 25. * d) / 10)
    return spread @ e, np.sqrt(edges[1:] * edges[:-1])


def audible(layers):
    """For every layer of a mix: (share of its busy time, share of its onsets) at which it sticks out of everything else, that is, when its best
    three ear bands are at least 2 dB above the rest. The first number matters for held notes, the second for what is struck or plucked."""
    ex = {k: excitation(v)[0] for k, v in layers.items()}
    total = sum(ex.values())
    out = {}
    for k, e in ex.items():
        ratio = 10 * np.log10(e / (total - e + 1e-12) + 1e-9)
        loud = e.sum(0)
        busy = loud > loud.max() * 10 ** -2.5
        ratio[10 * np.log10(e + 1e-12) < 10 * np.log10(total.max()) - 60] = -60     # below hearing next to the loudest moment
        out_there = np.sort(ratio, 0)[-3] > 2
        jump = e > 2.5 * np.roll(e, 1, 1)                      # bands that have just become much louder
        hit = busy & ((jump * e).sum(0) > .25 * np.median(loud[busy]))
        near = out_there | np.roll(out_there, -1)
        out[k] = (float(out_there[busy].mean()), float(near[hit].mean()) if hit.any() else 0.)
    return out


def peaks(layers, count=3):
    """The highest samples of a mix and who is to blame: [(seconds, dBFS, {layer: its share of that sample})]"""
    mix = sum(layers.values())
    a = np.abs(mix).max(0)
    out = []
    for _ in range(count):
        i = int(a.argmax())
        ch = int(np.abs(mix[:, i]).argmax())
        out.append((i / SR, float(db(mix[ch, i])), {k: round(float(v[ch, i] / mix[ch, i]), 2) for k, v in layers.items()}))
        a[max(0, i - SR // 5):i + SR // 5] = 0
    return out


def company(layers):
    """The highest true peak (dBTP) that any selection of these loops can make, at any volumes up to 1: at every moment only those play who push the same way."""
    up = down = 0.
    for x in layers.values():
        y = signal.resample_poly(np.concatenate([x[:, -64:], x, x[:, :64]], 1), 4, 1, axis=1)
        up, down = up + np.maximum(y, 0), down - np.minimum(y, 0)
    return float(db(max(up.max(), down.max())))


def stands_out(x, notes, unit, at=0., loop=True, window=.16):
    """How clearly a tune is heard in a mix. For every note: level of its fundamental in dB above the strongest thing within a fifth that is not
    the note itself, shortly after its beginning."""
    y = two(x).mean(0)
    n = int(window * SR)
    m = 1 << 17
    out = []
    for q in notes:
        i = int((at + q.at * unit + .02) * SR) + np.arange(n)
        seg = (y[i % len(y)] if loop else y[np.minimum(i, len(y) - 1)]) * np.hanning(n)
        s = np.abs(np.fft.rfft(seg, m))
        f = hz(q.midi)
        band = lambda a, b: s[int(f * 2 ** (a / 12) * m / SR):int(f * 2 ** (b / 12) * m / SR) + 1].max()
        out.append(float(db(band(-.4, .4)) - db(max(band(-7, -1.3), band(1.3, 7)))))
    return out
