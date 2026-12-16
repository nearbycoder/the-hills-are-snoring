"""The list of sounds, and the last steps every one of them goes through: exact length, no DC, quiet ends, its own loudness, 16 bits."""
import os
import wave
from typing import Callable, NamedTuple

import numpy as np

from . import measure as M
from .dsp import SR, hp, rng, sec, tape

OUT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "game", "Assets", "Resources", "Audio", "sfx"))


class Sound(NamedTuple):
    name: str
    make: Callable            # make(name, take) -> samples, or (2, samples)
    take: int
    seconds: float
    lufs: float               # wanted maximum momentary loudness
    fade: float               # seconds of fade at the end (safety: the sound itself should be gone by then)
    loop: bool
    notes: tuple              # ((hz, from, to), ...) pitches that must be exact
    track: object             # (lo, hi) for the pitch tracker in pictures, or None
    what: str


SOUNDS = {}


def sound(name, seconds, lufs, what, takes=1, fade=.02, loop=False, notes=(), track=None):
    """Registers a generator. `notes` may be a function of the take, `lufs` a list with one value per take."""
    def keep(f):
        for k in range(takes):
            full = name if takes == 1 else f"{name}_{k + 1}"
            SOUNDS[full] = Sound(full, f, k, seconds, lufs[k] if isinstance(lufs, (list, tuple)) else lufs, fade, loop,
                                 tuple(notes(k) if callable(notes) else notes), track, what)
        return f
    return keep


def in_tune(x, f, a, b):
    """A voice wobbles; its middle must not. Measure the note between a and b seconds and play the tape that little bit faster or slower."""
    for _ in range(2):
        x = tape(np.pad(x, (0, 64)), np.full(len(x), 2 ** (-M.cents(x, f, a, b) / 1200)))
    return x


def finish(s, x):
    """Raw sound -> finished sound."""
    n = sec(s.seconds)
    if len(s.notes) == 1 and np.ndim(x) == 1:
        x = in_tune(x, *s.notes[0])
    x = np.atleast_2d(np.asarray(x, float))
    if s.loop:                                                 # filters must not know where the loop begins
        assert x.shape[1] == n, f"{s.name}: a loop must be exactly {n} samples, not {x.shape[1]}"
        x = hp(np.concatenate([x, x], 1), 24)[:, n:]
        x = x - x.mean(1, keepdims=True)
    else:
        x = x[:, :n] if x.shape[1] >= n else np.pad(x, ((0, 0), (0, n - x.shape[1])))
        x = hp(x, 24)
        w = np.ones(n)
        a, b = sec(.0007), max(8, sec(s.fade))
        w[:a] = np.sin(np.arange(a) / a * np.pi / 2) ** 2
        w[-b:] = np.cos(np.arange(1, b + 1) / b * np.pi / 2) ** 2
        x = x * w
        h = np.sin(np.arange(n) / n * np.pi) ** 2 * np.minimum(np.arange(n)[::-1] / b, 1)
        x = x - h * x.sum(1, keepdims=True) / h.sum()          # no DC, and no step to remove it
    x = x * 10 ** ((s.lufs - M.momentary(x)) / 20)
    return x[0] if len(x) == 1 else x


def save(s, x, folder=OUT):
    """16 bit, with a whisper of dither wherever the sound is not already silent."""
    y = np.atleast_2d(x).T
    r = rng(s.name + " dither")
    d = (r.random(y.shape) - r.random(y.shape)) * (np.abs(y) > 2e-5)
    q = np.clip(np.round(y * 32767 + d), -32768, 32767).astype("<i2")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, s.name + ".wav")
    with wave.open(path, "wb") as f:
        f.setnchannels(y.shape[1])
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(q.tobytes())
    return path


def load(path):
    with wave.open(path, "rb") as f:
        assert f.getframerate() == SR and f.getsampwidth() == 2, path
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()).T / 32768
    return x[0] if len(x) == 1 else x
