#!/usr/bin/env python3
"""
Makes all the music of the game: python -I tools/audio/music.py [name ...]

Without names: every file, balanced, checked and written to game/Assets/Resources/Audio/music/, plus the contact sheet (.work/audio/music.png),
the stages of every act (.work/audio/music/stages/) and the table in README.md. With names (`d_box`, or `d_` for a whole act): only those are
played again, everything else is taken from the last time. Needs numpy, scipy and pillow. Same input, same bytes, every time.

score.py      the composition: tune, chords, all lines as text. Nothing in there makes a sound.
synth.py      the instruments, the tape they are recorded on and the rooms they stand in.
parts.py      who plays what: one function per file.
measure.py    loudness, true peak, pitch, seams, who covers whom.   picture.py   spectrograms and the contact sheet.
check_tune.py compares the tune with well-known ones.
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(v, "1")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import numpy as np                                             # noqa: E402
from scipy.io import wavfile                                   # noqa: E402

import measure as M                                            # noqa: E402
import picture as P                                            # noqa: E402
import score as C                                              # noqa: E402
from parts import PARTS, perform                               # noqa: E402
from score import BAR, LOOP, QUAVER as Q, SR, read             # noqa: E402

OUT = os.path.join(ROOT, "game", "Assets", "Resources", "Audio", "music")
WORK = os.path.join(ROOT, ".work", "audio", "music")
TARGET, CEILING = -18., -3.                                    # LUFS of a full mix, dBTP
ACTS = {"d": "act 1, dusk", "c": "act 2, under the covers", "s": "act 3, sunrise"}

# The notes that have to be found in each file, where they are written: (notes, seconds per unit, seconds to wait after the beginning of a note, seconds to look at)
_roots = lambda plan: [C.Note(i * 8 + 4, 4, C.midi(b), 1) for i, (a, b) in enumerate(plan)]
_last = read(C.TUNE)[-6:]
LINES = {
    "d_snore": (_roots(C.D_SNORE), Q, .35, .9), "c_snore": (_roots(C.C_SNORE), Q, .35, .9), "title": (_roots(C.D_SNORE) + read(C.T_FAR), Q, .08, .4),
    "d_pluck": (read(C.D_PIZZ) + read(C.D_KALIMBA), Q, .05, .3), "c_pluck": (read(C.C_PLUCK, bar=12), BAR / 12, .04, .25),
    "d_box": (read(C.TUNE), Q, .05, .33), "c_box": (read(C.TUNE_SLOW), Q, .05, .5), "s_box": (read(C.TUNE_AWAKE) + read(C.TUNE_AWAKE, shift=12) + read(C.S_FRIEND), Q, .06, .32),
    "d_choir": ([n._replace(at=n.at + 16 * k) for k, p in enumerate(C.D_CHOIR) for v in p for n in read(v, bar=16)], Q, .8, 1.2),
    "c_choir": ([n._replace(at=n.at + 16 * k) for k, p in enumerate(C.C_CHOIR) for v in p for n in read(v, bar=16)], Q, .5, 1.),
    "d_march": (read(C.D_TUBA) + read(C.D_HORNS) + read(C.D_GLOCK), Q, .04, .25), "c_felt": (read(C.C_FELT), Q, .1, 1.), "c_glass": (read(C.C_GLASS) + read(C.C_BELLS), Q, .3, .5),
    "s_brass": (read(C.S_TUBA) + read(C.S_HORNS) + read(C.S_EUPHONIUM), Q, .05, .25), "s_choir": (read(C.S_OI), Q, .06, .22),
    "s_strings": (read(C.S_PIZZ) + read(C.S_HIGH), Q, .05, .3), "dream": (read(C.TUNE_WALTZ, bar=6, shift=-12) + read(C.W_BASS, bar=6), Q, .05, .3),
    "credits": (read(C.TUNE) + read(" -:8 |" * 8 + C.TUNE_AWAKE), Q, .06, .3),
    "st_ability": (read("F#5:2 E5:1 D5:1 D6:4"), Q / 2, .03, .17), "st_record": ([C.Note(a, 1, C.midi(p), 1) for a, p in ((0, "A5"), (1, "F#5"), (2, "A5"), (3, "D6"))], .1333, .015, .11),
    "st_size": ([C.Note(0, 1, C.midi(p), 1) for p in ("D2", "A2", "E3", "B3", "F#4")], Q, .9, .8), "st_twist": (read("F#5:2 E5:1 D5:1 B5:4"), Q, .04, .3),
    "st_snooze": ([C.Note(a, 1, C.midi(p), 1) for a, p in ((0, "B5"), (.28, "A5"), (.62, "F#5"), (1.05, "E5"), (1.6, "D5"))], 1., .03, .24),
    "st_end": ([n._replace(at=n.at - 48) for n in _last], Q, .06, .3),
}

_beats = lambda every: [C.Note(k * every, 1, 38, 1) for k in range(int(64 / every))]
# Whatever is struck or plucked has to begin where it is written: (notes, seconds per unit)
STRUCK = {
    "d_box": (read(C.TUNE), Q), "c_box": (read(C.TUNE_SLOW), Q), "s_box": (read(C.TUNE_AWAKE), Q), "d_pluck": (read(C.D_PIZZ) + read(C.D_KALIMBA), Q),
    "c_pluck": (read(C.C_PLUCK, bar=12), BAR / 12), "c_felt": (read(C.C_FELT), Q), "d_heart": (_beats(4), Q), "c_heart": (_beats(4), Q), "s_step": (_beats(4), Q),
}


def play(name):
    """Renders one part (the slow bit) and keeps it."""
    x = perform(name).x.astype(np.float32)
    np.save(os.path.join(WORK, "raw", name + ".npy"), x)
    return name


def kept(name):
    return np.load(os.path.join(WORK, "raw", name + ".npy")).astype(float)


def gains():
    """One gain per act: the relations between the layers come from parts.py, the sum sits at TARGET."""
    out = {n: 1. for n in PARTS}
    for act in ACTS:
        layers = [n for n, p in PARTS.items() if p.act == act]
        g = 10 ** ((TARGET - M.lufs(sum(kept(n) for n in layers), True)) / 20)
        out.update({n: g for n in layers})
    return out


def save(name, x):
    """16 bits. Returns what is on the disk."""
    path = os.path.join(OUT, name + ".wav")
    wavfile.write(path, SR, np.round(np.clip(x, -1, 1) * 32767).astype(np.int16).T)
    return load(name)


def load(name):
    sr, x = wavfile.read(os.path.join(OUT, name + ".wav"))
    assert sr == SR and x.dtype == np.int16 and x.shape[1] == 2, name
    return x.T.astype(float) / 32767


def check(name):
    """Measures the finished file. Returns the numbers and what is wrong with it."""
    p, x = PARTS[name], load(name)
    bad = []
    say = lambda ok, text: None if ok else bad.append(text)
    width, lost = M.mono(x)
    r = dict(name=name, seconds=x.shape[1] / SR, samples=x.shape[1], lufs=M.lufs(x, p.loop), peak=M.true_peak(x, p.loop), dc=float(np.abs(x.mean(1)).max()), centroid=M.centroid(x),
             corr=width, mono=lost, lean=M.lean(x, p.loop), bands=M.bands(x))
    say(x.shape[1] == round(p.seconds * SR), f"{x.shape[1]} samples")
    say(r["peak"] < CEILING, f"true peak {r['peak']:.1f}")
    say(r["dc"] < 3e-4, f"DC {r['dc']:.1e}")
    say(lost > -3, f"loses {lost:.1f} dB in mono")
    say(abs(r["lean"]) < 4, f"leans to one side by {r['lean']:+.1f}")
    if p.loop:
        r["seam"] = s = M.seam(x)
        say(s["step"] < 1.5 and s["slope"] < 2, f"seam {s}")
    else:
        a = np.abs(x).max(0)
        r["start"] = float(np.argmax(a > .05 * a.max()) / SR * 1000)
        r["end"] = float(M.db(a[-240:].max()))
        say(r["start"] < 20, f"starts after {r['start']:.0f} ms")
        say(r["end"] < -75, f"does not end in silence ({r['end']:.0f} dB)")
    if name in LINES:
        notes, unit, wait, window = LINES[name]
        found = [M.note_at(x, n.at * unit + wait, n.midi, window, p.loop) for n in notes]
        cents = np.array([f[0] for f in found])
        r["notes"], r["cents"], r["worst"] = len(notes), float(np.median(np.abs(cents))), float(np.percentile(np.abs(cents), 95))
        say(r["worst"] < 25, f"out of tune by {r['worst']:.0f} cents")
    if name in STRUCK:
        notes, unit = STRUCK[name]
        heard = M.onsets(x, p.loop)
        late = np.array([np.abs(heard - t).min() for t in {n.at * unit for n in notes}]) * 1000
        r["late"] = float(np.median(late))
        say(late.max() < 45, f"{(late >= 45).sum()} notes do not begin where they are written")
        if name in ("d_box", "c_box"):                         # the tune has to stay in the middle while it rings, whatever the room does
            sides = [abs(M.side_at(x, n.at * unit + .1, n.midi)) for n in notes]
            say(max(sides) < 5, f"a note of the tune hangs on one side ({max(sides):.0f} dB)")
    return r, bad


def stages(act):
    """The layers joining one after another, as the body wakes: numbers, pictures, and journey_*.wav to listen to (one more layer every eight bars)."""
    names = [n for n, p in PARTS.items() if p.act == act]
    layers = {n: load(n) for n in names}
    out, mix, journey = [], 0, []
    for n in names:
        join = np.clip(np.arange(round(LOOP * SR)) / SR / 2.2, 0, 1) if out else 1             # the game takes about two seconds to fade a layer in
        journey.append(mix + layers[n] * join)
        mix = mix + layers[n]
        out.append((n, M.lufs(layers[n], True), M.lufs(mix, True), M.true_peak(mix, True), M.lean(mix, True), M.centroid(mix)))
    tune = read({"d": C.TUNE, "c": C.TUNE_SLOW, "s": C.TUNE_AWAKE}[act])
    over = M.stands_out(mix, tune, Q)
    os.makedirs(os.path.join(WORK, "stages"), exist_ok=True)
    P.big(mix, os.path.join(WORK, "stages", f"mix_{act}.png"), f"{ACTS[act]}, everybody   {out[-1][2]:.1f} LUFS   {out[-1][3]:.1f} dBTP", lo=30, hi=14000, width=1800, height=800, loop=True)
    P.lines({n: M.momentary(x, True) for n, x in layers.items()}, os.path.join(WORK, "stages", f"loudness_{act}.png"), f"{ACTS[act]}: momentary loudness of the layers")
    journey = np.concatenate(journey, 1)
    P.big(journey, os.path.join(WORK, "stages", f"journey_{act}.png"), f"{ACTS[act]}: one more layer every eight bars   {'   +'.join(names)}", lo=30, hi=14000, width=2200, height=700, loop=True)
    for what, x in (("mix", mix), ("journey", journey)):
        wavfile.write(os.path.join(WORK, "stages", f"{what}_{act}.wav"), SR, np.round(np.clip(x, -1, 1) * 32767).astype(np.int16).T)
    blame = M.peaks(layers) if out[-1][3] >= CEILING else []
    return act, out, M.audible(layers), float(np.median(over)), float(min(over)), M.bands(mix), blame, M.company(layers)


def cell(r):
    """What the contact sheet says about a file."""
    p = PARTS[r["name"]]
    tail = f"seam {r['seam']['step']:.1f} / {r['seam']['slope']:.1f}" if p.loop else f"ends at {max(r['end'], -120):.0f} dB"
    pitch = f"{r['notes']} notes, {r['cents']:.1f} ct off (95 %: {r['worst']:.0f})" if "notes" in r else {"d_heart": "lub D2, dub E2", "c_heart": "lub D2, dub E2", "s_step": "feet D1 to B1, heart D2"}.get(r["name"], "noise and wood")
    return f"{r['seconds']:g} s   {r['lufs']:.1f} LUFS   {r['peak']:.1f} dBTP   centre {r['centroid']:.0f} Hz", f"{pitch}   {tail}   mono {r['mono']:.1f} dB"


def table(results):
    rows = ["| File | What | Length | Loudness (LUFS) | True peak (dBTP) | Notes found, usual error |", "|---|---|---|---|---|---|"]
    for n, p in PARTS.items():
        r = results[n]
        rows.append(f"| `{n}` | {p.what} | {r['seconds']:g} s{', loops' if p.loop else ''} | {r['lufs']:.1f} | {r['peak']:.1f} | {str(r['notes']) + ', ' + format(r['cents'], '.1f') + ' cents' if 'notes' in r else ''} |")
    return "\n".join(rows)


def readme(text, path=os.path.join(HERE, "README.md"), mark=("<!-- music table: written by music.py -->", "<!-- end of music table -->")):
    """Replaces only what is between our two marks: the rest of the file belongs to people and to other generators."""
    if not os.path.exists(path):
        return
    old = open(path, encoding="utf-8").read()
    if mark[0] in old and mark[1] in old:
        new = old[:old.index(mark[0]) + len(mark[0])] + "\n" + text + "\n" + old[old.index(mark[1]):]
        if new != old:
            open(path, "w", encoding="utf-8").write(new)


def main(wanted):
    t = time.time()
    C.check()
    os.makedirs(os.path.join(WORK, "raw"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    names = [n for n in PARTS if not wanted or any(n == w or (w.endswith("_") and n.startswith(w)) for w in wanted)]
    if not names:
        sys.exit(f"no such music: {' '.join(wanted)}")
    names += [n for n in PARTS if n not in names and not os.path.exists(os.path.join(WORK, "raw", n + ".npy"))]
    with ProcessPoolExecutor(min(10, len(PARTS))) as pool:
        for n in pool.map(play, sorted(names, key=lambda n: -PARTS[n].seconds)):
            print(f"  played {n} ({time.time() - t:.0f} s)", flush=True)
        g = gains()
        for n in PARTS:
            save(n, kept(n) * g[n])
        done = {r["name"]: (r, bad) for r, bad in pool.map(check, PARTS)}
        acts = list(pool.map(stages, ACTS))
    wrong = 0
    print(f"{'':11s}    sec samples   LUFS   peak  centre  corr  mono  lean   seam step/slope or start/end   notes  cents  95%   ms off")
    for n, p in PARTS.items():
        r, bad = done[n]
        wrong += bool(bad)
        tail = f"{r['seam']['step']:6.2f} {r['seam']['slope']:6.2f}   " if p.loop else f"{r['start']:5.1f} ms {r['end']:5.0f}"
        print(f"{n:11s} {r['seconds']:6.1f} {r['samples']:7d} {r['lufs']:6.1f} {r['peak']:6.1f} {r['centroid']:7.0f} {r['corr']:5.2f} {r['mono']:5.1f} {r['lean']:+5.1f}   {tail}              "
              + (f"{r['notes']:6d} {r['cents']:6.1f} {r['worst']:4.0f}" if "notes" in r else " " * 18) + (f"{r['late']:9.1f}" if "late" in r else "") + ("   <-- " + "; ".join(bad) if bad else ""))
    for act, rows, heard, middle, least, bands, blame, worst in acts:
        print(f"\n{ACTS[act]}: the tune is {middle:+.0f} dB over its neighbours (worst note {least:+.0f})     whoever plays, no peak over {worst:.1f} dBTP     bands " + " ".join(f"{b:.0f}" for b in bands))
        for n, own, total, peak, lean, centre in rows:
            print(f"   + {n:10s} {own:6.1f} LUFS   together {total:6.1f} LUFS {peak:5.1f} dBTP   leans {lean:+4.1f}   centre {centre:4.0f} Hz   sticks out of everybody {100 * heard[n][0]:3.0f}% of its time, {100 * heard[n][1]:3.0f}% of its attacks")
        ok = abs(rows[-1][2] - TARGET) < .15 and max(rows[-1][3], worst) < CEILING and abs(rows[-1][4]) < 1.5
        wrong += not ok
        if not ok:
            print("   <-- the full mix is too loud, has too high a peak or leans to one side", *[f"\n       {t:.2f} s, {level:.1f} dBFS: " + ", ".join(f"{k} {v:.0%}" for k, v in who.items() if abs(v) > .1) for t, level, who in blame])
    sheet = P.sheet([(n, load(n), p.loop, cell(done[n][0])) for n, p in PARTS.items()], os.path.join(ROOT, ".work", "audio", "music.png"), 4, 560, "The Hills Are Snoring: music")
    readme(table({n: r for n, (r, _) in done.items()}))
    print(f"\nsheet: {sheet}\n{len(PARTS)} files in {time.time() - t:.0f} s, {wrong} with something to say")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
