"""Voices: a glottis, a throat and a nose, added up harmonic by harmonic so that the pitch is exact and nothing aliases."""
import numpy as np

from .dsp import SR, TAU, at, sec, shape, smooth, wander, white


def throat(f, formants):
    """Gain of a row of resonances [(hz, bandwidth)] at frequency f. Everything may be a curve."""
    g = 1.0
    for F, B in formants:
        c = F * F + B * B / 4
        g = g * c / np.sqrt((c - f * f) ** 2 + (f * B) ** 2)
    return g


def sing(f0, formants, loud, r, slope=1.6, breath=.03, jitter=.003, shimmer=.03, top=9000.0, even=1.0, notch=None, hiss=(1.0, 1.0), buzz=None):
    """
    f0        pitch in Hz per sample
    formants  [(hz, bandwidth)], numbers or curves, lowest first
    loud      envelope per sample
    slope     how quickly the harmonics of the source get weaker (1 = pressed, 2.5 = very soft), number or curve
    breath    level of the air against the tone (number or curve); it blows in the rhythm of the vocal folds
    even      1 = the mouth may move without changing the level, 0 = natural level of every vowel
    notch     (hz, bandwidth, depth 0..1): what the closed mouth takes away while humming
    buzz      dB (number or curve): the second harmonic never falls further under the first than this, so that a high note is not a bare sine
    """
    n = len(f0)
    dur = n / SR
    f = f0 * (1 + jitter * wander(dur, 45, r) + jitter * wander(dur, 9, r))
    ph = TAU * np.cumsum(f) / SR
    full = lambda v: np.broadcast_to(np.asarray(v, float), (n,))
    fm = [(full(a), full(b)) for a, b in formants]
    slope = full(slope)

    def gain(q):
        g = throat(q, fm)
        if notch:
            a, b, d = notch
            g = g * (1 - d / (1 + ((q - a) / (b / 2)) ** 2))
        return g

    tone, power = np.zeros(n), np.zeros(n)
    for k in range(1, int(top / f0.min()) + 1):
        a = k ** -slope * gain(k * f)
        if k == 1:
            first = a
        elif buzz is not None:
            a = np.hypot(a, first * 10 ** (np.asarray(buzz) / 20) * (2 / k) ** 4.5)
        a = a * np.clip((top - k * f) / (top * .25), 0, 1)
        mid = k * np.median(f)                                 # phases as a real throat leaves them, but fixed, so that they cannot bend the pitch
        s = 2j * np.pi * mid
        turn = 0.0
        for F, B in fm:
            p = -np.pi * np.median(B) + 2j * np.pi * np.median(F)
            turn += np.angle(1 / ((s - p) * (s - np.conj(p))))
        a = a * (1 + shimmer * wander(dur, 25, r))
        tone += a * np.sin(k * ph + turn)
        power += a * a / 2
    tone = tone / np.sqrt(smooth(power, .012)) ** even
    if even < 1:
        tone /= np.sqrt(np.mean(tone ** 2))
    if np.any(breath):
        def air(q, tt):
            g = 1.0
            for F, B in fm:
                a, b = at(F, tt), at(B, tt) * 1.6
                c = a * a + b * b / 4
                g = g * c / np.sqrt((c - q * q) ** 2 + (q * b) ** 2)
            return g ** .8 * np.minimum(q / (500 * hiss[0]), 1) ** 2 / (1 + (q / (5200 * hiss[1])) ** 4)
        w = shape(white(n, r), air, 1024)
        w = w / np.sqrt(smooth(w ** 2, .05) + 1e-12)
        tone = tone + breath * w * (.65 + .35 * np.cos(ph))
    return tone * loud


def bend(cents):
    """Cents to a factor."""
    return 2.0 ** (np.asarray(cents) / 1200)


def vibrato(dur, rate, depth, r, start=0.0, grow=.08, drift=.06):
    """In cents. Begins at `start`, takes `grow` seconds to open, and is never quite regular."""
    t = np.arange(sec(dur)) / SR
    ph = TAU * np.cumsum(rate * (1 + drift * wander(dur, 4, r))) / SR
    return depth * np.clip((t - start) / grow, 0, 1) * np.sin(ph - ph[min(sec(start), len(ph) - 1)])
