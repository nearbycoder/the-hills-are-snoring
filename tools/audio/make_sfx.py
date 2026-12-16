#!/usr/bin/env python3
"""
Makes every sound effect of the game: python -I tools/audio/make_sfx.py [name ...]

Without names: all of them, checked, plus the contact sheet (.work/audio/sfx.png), the vowels (.work/audio/sfx_oi.png) and the table in tools/audio/README.md.
With names (a family like `oi` or one file like `oi_3`): only those, checked. Needs numpy, scipy and pillow. Same input, same bytes, every time.
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(v, "1")
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.normpath(os.path.join(HERE, "..", "..", ".work", "audio"))
sys.path.insert(0, HERE)

import numpy as np                                             # noqa: E402

from sfx import everyday, master, measure as M, moves, sheet, shop, story  # noqa: E402,F401  (importing them registers their sounds)
from sfx.dsp import NOTE, SR, curve, hp                        # noqa: E402

EVERYDAY = ("jump", "land", "pay", "oi")                       # heard ten thousand times ...
QUIET_BITE = -12.0                                             # ... so their highest third-octave between 2 and 5 kHz stays this far (dB) under the top
O, I = (.05, .08), (.15, .18)                                  # seconds in which an oi is an o, and an i
KNOCKS = ("rip", "tent", "start", "hand", "loose", "zip", "toast", "restart", "back", "pull", "spoon")      # full of small hard things: stitches, teeth, branches, china
MARKS = ("<!-- sfx table: written by make_sfx.py -->", "<!-- end of sfx table -->")


def family(name):
    head, _, tail = name.rpartition("_")
    return head if tail.isdigit() else name


def check(s, x):
    """Measures a finished file and lists what is wrong with it."""
    bad = []

    def say(ok, text):
        if not ok:
            bad.append(text)

    y = M.two(x)
    loud = M.momentary_curve(x, .1).max()
    r = dict(seconds=y.shape[1] / SR, lufs=M.momentary(x), peak=M.true_peak(x), onset=max(M.onset(x)), attack=M.attack(x), end=M.ending(x), centroid=M.centroid(x),
             bite=M.bite(x)[1], acum=M.sharpness(x), small=M.momentary_curve(hp(y, 250, 4), .1).max() - loud, cents=[M.cents(x, *q) for q in s.notes])
    dc = np.max(np.abs(y.mean(1)))
    say(abs(r["seconds"] - s.seconds) < 1e-3, f"length {r['seconds']:.3f} instead of {s.seconds}")
    say(abs(r["lufs"] - s.lufs) < .5, f"loudness {r['lufs']:.1f} instead of {s.lufs}")
    say(r["peak"] < -2.9, f"peak {r['peak']:.1f} dBTP")
    say(dc < 1e-4, f"DC {dc:.1e}")
    say(all(abs(c) < 3 for c in r["cents"]), f"out of tune {r['cents']}")
    if s.loop:
        r["seam"] = step, bend, jump, usual = M.seam(x)
        say(step < 1.1 and bend < 1.1 and abs(jump) < usual + .5, f"seam {r['seam']}")
    else:
        rest, step = r["end"]
        quiet = -35 if s.name == "slam" else -75               # the falling swoop has to stop dead; 7 ms of fade is all it gets
        say(r["onset"] < 2, f"starts after {r['onset']:.1f} ms")
        say(rest < quiet and step < quiet + 15, f"does not end in silence ({rest:.0f} dB, step {step:.0f} dB)")
    if s.name not in KNOCKS:
        far, when, _ = M.click(x, s.loop)
        say(far < 12.5, f"click at {when:.3f} s ({far:.0f} dB)")
    if len(y) > 1:
        r["width"] = M.width(x)
        say(r["width"][0] > .1 and r["width"][1] > -3, f"mono {r['width']}")
    if family(s.name) in EVERYDAY:
        say(r["bite"] < QUIET_BITE, f"too sharp between 2 and 5 kHz ({r['bite']:.1f} dB)")
    if family(s.name) == "oi":
        r["climb"] = M.climb(x, s.notes[0][0], O, I)
        say(r["climb"] > 4, f"the o does not turn into an i ({r['climb']:.1f} semitones)")
    return r, bad


def work(job):
    """Renders, saves, reads back and measures one sound: what is measured is what is on the disk."""
    name, picture = job
    s = master.SOUNDS[name]
    x = master.load(master.save(s, master.finish(s, s.make(name, s.take))))
    r, bad = check(s, x)
    im = None
    if picture:
        note = f"{r['seconds']:g} s  {r['lufs']:.1f} LUFS  {r['peak']:.1f} dBTP" + (f"  {s.notes[-1][0]:.1f} Hz {r['cents'][-1]:+.1f} ct" if s.notes else "")
        im = sheet.cell(name, x, 372, 236, pitch=s.track or False, note=note)
    return name, r, bad, im


def line(name, r, bad):
    """One row on the screen."""
    text = (f"{name:10s} {r['seconds']:5.2f} {r['lufs']:6.1f} {r['peak']:6.1f} {r['onset']:6.1f} {r['attack']:6.1f} {r['end'][0]:5.0f} {r['centroid']:7.0f} "
            f"{r['bite']:5.0f} {r['acum']:6.2f} {r['small']:6.1f}  " + " ".join(f"{c:+.1f}" for c in r["cents"]))
    if "seam" in r:
        text += "  seam {:.2f} {:.2f}, {:+.1f} of {:.1f} dB".format(*r["seam"])
    if "width" in r:
        text += "  mono {:.2f} {:+.1f} dB".format(*r["width"])
    if "climb" in r:
        text += f"  o to i: {r['climb']:.0f} semitones"
    return text + ("   <-- " + "; ".join(bad) if bad else "")


def table(results):
    """One row per family for the README."""
    names = {round(f, 2): n for n, f in NOTE.items()}
    rows = ["| File | What | Length | Loudness | True peak | Notes | Small speaker |", "|---|---|---|---|---|---|---|"]
    for fam in dict.fromkeys(family(n) for n in results):
        mine = [n for n in results if family(n) == fam]
        s, rs = master.SOUNDS[mine[0]], [results[n] for n in mine]

        def span(key):
            a, b = (f"{round(pick(r[key] for r in rs), 1) + 0:.1f}" for pick in (min, max))        # + 0 turns -0.0 into 0.0
            return a if a == b else f"{a} to {b}"

        tones = " ".join(names.get(round(q[0], 2), f"{q[0]:.0f} Hz") for n in mine for q in master.SOUNDS[n].notes)
        off = max([abs(c) for r in rs for c in r["cents"]] or [0])
        file = fam if len(mine) == 1 else f"{fam}_1..{len(mine)}"
        length = f"{s.seconds:g} s" + (", stereo" if "width" in rs[0] else "") + (", loops" if s.loop else "")
        rows.append(f"| `{file}` | {s.what} | {length} | {s.lufs:g} | {span('peak')} | {tones + f' (± {max(off, .05):.1f} ct)' if tones else ''} | {span('small')} |")
    return "\n".join(rows)


def readme(text, path=os.path.join(HERE, "README.md")):
    """Replaces only what is between our two marks: the rest of the file belongs to people and to other generators."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        old = f.read()
    if all(old.count(m) == 1 for m in MARKS):
        new = old[:old.index(MARKS[0]) + len(MARKS[0])] + "\n" + text + "\n" + old[old.index(MARKS[1]):]
        if new != old:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)


def vowels(path):
    """Is it really an oi? The second formant has to climb from left to right."""
    way = curve(master.SOUNDS["oi_1"].seconds, *everyday.O_TO_I)
    cells = []
    for n, s in master.SOUNDS.items():
        if family(n) == "oi":
            x, f = master.load(os.path.join(master.OUT, n + ".wav")), s.notes[0][0]
            cells.append(sheet.vowel(f"{n}   {f:.0f} Hz, overtones climb {M.climb(x, f, O, I):.0f} semitones", x, [hz for hz, _ in everyday.oi_mouth(way, f)[:3]]))
    return sheet.sheet(cells, 4, path, "Oi sings its name",
                       "Linear axis, +6 dB per octave, 11 ms windows. Orange: the first three formants as they were asked for, from o to i.")


def main(wanted):
    names = [n for n in master.SOUNDS if not wanted or n in wanted or family(n) in wanted]
    if not names:
        sys.exit(f"no such sound: {' '.join(wanted)}")
    start = time.time()
    with ProcessPoolExecutor(min(8, len(names))) as pool:
        longest_first = sorted(names, key=lambda n: -master.SOUNDS[n].seconds)
        found = {r[0]: r for r in pool.map(work, [(n, not wanted) for n in longest_first])}
    print(f"{'':10s}  sec    LUFS   peak  start attack   end  centre  2-5k  sharp  small  cents")
    for n in names:
        print(line(*found[n][:3]))
    if not wanted or "oi" in wanted:
        print("vowels:", vowels(os.path.join(WORK, "sfx_oi.png")))
    if not wanted:
        print("sheet:", sheet.sheet([found[n][3] for n in names], 6, os.path.join(WORK, "sfx.png"), "Workstream sfx",
                                    "Waveform above, spectrogram below (logarithmic, 40 Hz to 16 kHz, 60 dB from dark to white). Orange: detected pitch. "
                                    "LUFS = maximum momentary loudness."))
        readme(table({n: found[n][1] for n in names}))
    wrong = sum(bool(found[n][2]) for n in names)
    print(f"{len(names)} sounds in {time.time() - start:.0f} s, {wrong} with something to say")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
