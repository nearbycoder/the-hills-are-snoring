#!/usr/bin/env python3
"""
Do the effects work in the game? python -I tools/audio/check_sfx.py

Plays the finished files the way Audio.cs does and answers three questions: is every effect heard over the whole band, how loud does a crowd of Reflexes get,
and how high do the big moments reach when everything happens at once. Draws .work/audio/sfx_play.png (two bars of a run through act 1). Changes no sound.
"""
import glob
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.normpath(os.path.join(HERE, "..", "..", ".work", "audio"))
sys.path.insert(0, HERE)

import numpy as np                                             # noqa: E402

from sfx import measure as M, sheet                            # noqa: E402
from sfx.dsp import SR, rng, sec                               # noqa: E402
from sfx.master import OUT, load                               # noqa: E402

BAND = os.path.join(os.path.dirname(OUT), "music")
SOUND, MUSIC = .8 ** 2, .7 ** 2                                # both sliders where they are in the beginning
ACTS = {"d": "dusk", "c": "under the covers", "s": "sunrise"}

# What the player has to hear, and how loud the game plays it. `far` is a Reflex at the edge of the screen.
HEARD = [("jump_1", 1), ("jump_2", 1), ("jump_3", 1), ("land_1", .8), ("land_2", .8), ("land_3", .8), ("leap", 1), ("line", 1), ("lean", 1), ("slam", 1), ("thud", 1),
         ("rip", 1), ("boing", 1), ("ouch", 1), ("back", 1), ("restart", 1), ("rewind", 1), ("turn", 1), ("coffee", 1), ("pull", 1), ("zip", 1), ("nerve", 1),
         ("bonk", 1), ("loose", 1), ("empty", .4), ("start", 1), ("finish", 1), ("record", 1), ("buy", 1), ("nope", 1), ("click", 1), ("pay_1", .34), ("pay_6", .34),
         ("oi_1", .34), ("oi_8", .34), ("oi_1 far", .12), ("oi_8 far", .12)]

# (seconds, sound, volume) as in Acts.cs and Story.cs
MOMENTS = {
    "slam, land and thud together": [(0, "slam", 1), (.19, "land_1", 1), (.19, "thud", 1)],
    "the alarm clock and the hand": [(0, "ring", 1), (3.4, "hand", 1), (3.9, "thud", 1), (3.9, "shudder", 1), (5.8, "mumble_1", 1)],
    "the same, the hit at .8 each": [(0, "ring", 1), (3.4, "hand", .8), (3.9, "thud", .8), (3.9, "shudder", .8), (5.8, "mumble_1", 1)],
    "too late: the hand and a thud": [(0, "hand", 1), (0, "thud", 1)],
    "sleepwalking": [(0, "shudder", 1), (1.4, "thud", 1)],
    "a part of the body wakes up": [(0, "shudder", 1), (.7, "bump", 1), (.7, "mumble_1", 1)],
}

RUN = [(0, "start", 1), (.5, "jump_1", 1), (1.0, "land_1", .8), (1.1, "jump_2", 1), (1.45, "line", 1), (2.0, "land_2", .9), (2.15, "lean", 1), (2.4, "leap", 1),
       (3.1, "land_3", .9), (3.3, "jump_3", 1), (3.7, "slam", 1), (3.89, "thud", 1), (4.4, "jump_1", 1), (4.9, "land_2", .8), (5.3, "finish", 1)]


def effect(name):
    return M.two(load(os.path.join(OUT, name + ".wav")))


def band(act):
    """Every layer of an act at once: the hardest place to be heard in."""
    return sum(load(p) for p in sorted(glob.glob(os.path.join(BAND, act + "_*.wav"))))


def mix(events, seconds):
    out = np.zeros((2, sec(seconds)))
    for t, name, vol in events:
        x, i = effect(name), sec(t)
        m = min(x.shape[1], out.shape[1] - i)
        out[:, i:i + m] += vol * x[:, :m]
    return out


# ---------------------------------------------------------------- over the band

HOP, WIN, SIZE = sec(.01), sec(.02), 4096
ERB = np.arange(2, 33)                                         # bands as wide as the ear's own, 80 Hz to 7.6 kHz
EDGE = lambda e: np.searchsorted(np.fft.rfftfreq(SIZE, 1 / SR), (10 ** (e / 21.4) - 1) / .00437)
LO, HI = EDGE(ERB - .5), np.maximum(EDGE(ERB + .5), EDGE(ERB - .5) + 1)
UP = ERB[:, None] - ERB[None, :]
SPREAD = 10 ** (np.where(UP > 0, -10 * UP, 25 * UP) / 10)      # a loud band also covers its neighbours, upwards more than downwards
QUIET = 10 ** -8.5 * WIN * WIN / 8                             # -85 dBFS: nobody hears that anyway


def bands(x):
    """Energy in every band, every 10 ms."""
    y = np.lib.stride_tricks.sliding_window_view(np.pad(x, (0, WIN)), WIN)[::HOP] * np.hanning(WIN)
    c = np.cumsum(np.pad(np.abs(np.fft.rfft(y, SIZE, axis=1)) ** 2, ((0, 0), (1, 0))), 1)
    return c[:, HI] - c[:, LO] + 1e-12


def heard(act):
    """dB by which each effect stands out of the band where it does so most: typical moment, and the worst tenth of 80 moments."""
    cover = bands(band(act).mean(0) * MUSIC) @ SPREAD.T
    r, out = rng("heard " + act), {}
    for name, vol in HEARD:
        b = bands(effect(name.split()[0]).mean(0) * vol * SOUND)
        best = [np.max(np.where(b > QUIET, 10 * np.log10(b / cover[i:i + len(b)]), -99)) for i in r.integers(0, len(cover) - len(b), 80)]
        out[name] = np.median(best), np.percentile(best, 10)
    return out


# ---------------------------------------------------------------- a crowd

def crowd(rate, rule, seconds=12):
    """`rate` Reflexes a second, half of them singing, half of them paying. The rule: volume = sqrt(3 / notes in the last second)."""
    r = rng("crowd")
    t, past, events = 0.0, [], []
    while t < seconds:
        past = [p for p in past if p > t - 1] + [t]
        name = f"oi_{r.integers(1, 9)}" if r.random() < .5 else f"pay_{r.integers(1, 7)}"
        events.append((t, name, min(1, np.sqrt(3 / len(past))) if rule else 1))
        t += (.3 + .7 * r.exponential()) / rate
    return mix(events, seconds)[:1]                            # one channel, like the files, so that the numbers can be compared


# ---------------------------------------------------------------- all of it

def play(path):
    """Two bars of act 1 with somebody running through it and the crowd on the semiquavers."""
    r = rng("play")
    people = [(k * .2, f"oi_{r.integers(1, 9)}", .34 * r.uniform(.35, 1)) for k in range(31) if r.random() < .55]
    people += [(k * .2, f"pay_{r.integers(1, 7)}", .36) for k in range(31) if r.random() < .35]
    b, e = band("d")[:, :sec(6.4)] * MUSIC, mix(RUN + people, 6.4) * SOUND
    f = lambda x: f"{M.momentary(x):.1f} LUFS, {M.true_peak(x):.1f} dBTP"
    cells = [sheet.cell(title, x, 1900, 380, note=f(x)) for title, x in
             (("the band", b), ("the band, the crowd and: start, jump, jump, line, lean, leap, jump, slam, thud, jump, finish", b + e), ("without the band", e))]
    return sheet.sheet(cells, 1, path)


def main():
    with ProcessPoolExecutor(3) as pool:
        found = dict(zip(ACTS, pool.map(heard, ACTS)))
    print("dB above the whole band: typical / in the worst tenth of all moments\n" + " " * 10 + "".join(f"{a:>18s}" for a in ACTS.values()))
    lost = []
    for name, _ in HEARD:
        print(f"{name:10s}" + "".join(f"{found[a][name][0]:13.0f} /{found[a][name][1]:3.0f}" for a in ACTS))
        if "far" not in name and min(found[a][name][1] for a in ACTS) < 3:
            lost.append(name)
    print("lost sometimes: " + (", ".join(lost) or "none") + "\n\nReflexes a second at full volume: typical and loudest LUFS, dBTP; the same with the rule")
    f = lambda x: f"{np.median(M.momentary_curve(x)[SR:-SR]):9.1f} {M.momentary(x):6.1f} {M.true_peak(x):6.1f}"
    for rate in (1, 3, 6, 9, 18):
        print(f"{rate:4d}" + f(crowd(rate, False)) + f(crowd(rate, True)))
    print("\ndBTP with the slider at the start (.8), and at 1")
    for title, events in MOMENTS.items():
        p = M.true_peak(mix(events, max(t + effect(n).shape[1] / SR for t, n, _ in events)))
        print(f"{title:32s} {p + 20 * np.log10(SOUND):+5.1f} {p:+5.1f}")
    print("\npicture:", play(os.path.join(WORK, "sfx_play.png")))
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
