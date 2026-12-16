"""The music of "The Hills Are Snoring" on paper. Nothing in here makes a sound; everything that does reads from here.

75 beats per minute, 4/4. One bar = 3.2 s = one breath of the giant: in for two beats, out for two beats.
Lengths are written in quavers (.4 s, 8 to the bar; 6 to the bar in the waltz).

Notation:   F#5:2    F sharp 5 for two quavers          D3+A3:4   a chord        -:4   a rest
            B5:4!    accented     D5:1?   played softly                  |    bar line (every bar is checked)
Drums are written on a grid of semiquavers:  X loud   x normal   o soft   . nothing

THE TUNE is a conversation between somebody very small and somebody very large. Its words, for whoever wants to sing:

    F#    E   D  B'---    A'  F# A'       "Are  you  a - WAKE?    Yes  or  no?"        up like a yawn (a sixth)
    B'    A'  F# E--  D   E---            "Five more min-utes,    and  then ..."       sinks, and does not arrive
    F#    E   D  D''--    B'  A' B'       "Are  you  a - WAKE?    Yes  or  no?"        the same yawn, now a whole octave
    D''   B'  A' F#-- E   D---            "Five more min-utes,    and  sleep."         all the way down, home

One rhythm (long, short, short, LONG) starts every line. Range D5 to D6. Only the five notes of D major pentatonic: at dusk and under the
covers the fourth (G) is missing, so nothing ever pulls very hard towards home. At sunrise it comes back (TUNE_AWAKE): the last answer does
not skip any more, it walks, and over a real dominant seventh. That is the whole difference between a lullaby and a march.
"""
import re
from typing import NamedTuple

SR = 48000
BEAT = .8                      # a crotchet at 75 bpm
QUAVER = BEAT / 2
BAR = 4 * BEAT
LOOP = 8 * BAR                 # 25.6 s = 1228800 samples

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


class Note(NamedTuple):
    at: float                  # quavers from the start
    long: float                # quavers
    midi: int
    vel: float                 # 1 = normal


def midi(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    return 12 * (int(m[3]) + 1) + STEP[m[1]] + {"": 0, "#": 1, "b": -1}[m[2]]


def hz(m):
    return 440 * 2 ** (((midi(m) if isinstance(m, str) else m) - 69) / 12)


def name(m):
    return ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")[int(m) % 12] + str(int(m) // 12 - 1)


def read(text, bar=8, bars=None, shift=0):
    """Text -> list of Notes. Complains about bars that do not add up."""
    notes, at, lines = [], 0., [b for b in text.split("|") if b.strip()]
    for i, b in enumerate(lines):
        start = at
        for tok in b.split():
            p, d = tok.split(":")
            v = {"!": 1.22, "?": .72}.get(d[-1], 1)
            d = float(d.rstrip("!?"))
            if p != "-":
                notes += [Note(at, d, midi(q) + shift, v) for q in p.split("+")]
            at += d
        assert abs(at - start - bar) < 1e-6, f"bar {i + 1} has {at - start} quavers: {b}"
    assert bars in (None, len(lines)), f"{len(lines)} bars instead of {bars}"
    return notes


def grid(text, per_bar=16, unit=.5):
    """Drum pattern -> list of (quavers, velocity)."""
    hits, at = [], 0
    for b in text.split("|"):
        b = "".join(b.split())
        if not b:
            continue
        assert len(b) == per_bar, f"{len(b)} steps instead of {per_bar}: {b}"
        hits += [((at + i) * unit, {"X": 1., "x": .7, "o": .42}[c]) for i, c in enumerate(b) if c != "."]
        at += per_bar
    return hits


# ================================================================ the tune

TUNE = """ F#5:2 E5:1 D5:1 B5:4!  | A5:1 F#5:1 A5:2 -:4  | B5:2 A5:1 F#5:1 E5:3 D5:1  | E5:5 -:3
         | F#5:2 E5:1 D5:1 D6:4!  | B5:1 A5:1 B5:2 -:4  | D6:2 B5:1 A5:1 F#5:3 E5:1  | D5:6 -:2 """

# With the fourth restored: the last answer walks all the way home and leans on G over the dominant. Only the last one: "A F# A" and then a scale
# down from B is how an old man plays knick-knack, so the first answer keeps its gap.
TUNE_AWAKE = """ F#5:2 E5:1 D5:1 B5:4!  | A5:1 F#5:1 A5:2 -:4  | B5:2 A5:1 F#5:1 E5:3 D5:1  | E5:5 -:3
               | F#5:2 E5:1 D5:1 D6:4!  | B5:1 A5:1 B5:2 -:4  | D6:2 B5:1 A5:1 G5:2 F#5:1 E5:1  | D5:6 -:2 """

# Half as fast (under the covers): the first question and the last answer, so that eight bars tell the whole story.
TUNE_SLOW = """ F#5:4 E5:2 D5:2  | B5:8!  | A5:2 F#5:2 A5:4  | -:8  | D6:4! B5:2 A5:2  | F#5:6 E5:2  | D5:8  | -:8 """

# As a small lazy waltz, 6 quavers to the bar. The second half sets out from the fourth and finds its way back to the last question.
TUNE_WALTZ = """ F#5:2 E5:1 D5:1 B5:2!  | A5:1 F#5:1 A5:4  | B5:2 A5:1 F#5:1 E5:2  | D5:1 E5:4 -:1
                | F#5:2 E5:1 D5:1 D6:2!  | B5:1 A5:1 B5:4  | D6:2 B5:1 A5:1 F#5:1 E5:1  | D5:5 -:1
                | B5:2 A5:1 G5:1 E6:2!  | D6:1 B5:1 D6:4  | E6:2 D6:1 B5:1 G5:2  | F#5:1 E5:4 -:1
                | F#5:2 E5:1 D5:1 D6:2!  | B5:1 A5:1 B5:4  | D6:2 B5:1 A5:1 F#5:1 E5:1  | D5:5 -:1 """

# ================================================================ act 1, dusk: D  Bm7  Gmaj9  Asus | D  Bm7  G A  D

D_SNORE = (("D2", "D2"), ("B1", "B1"), ("G1", "G1"), ("A1", "A1"), ("D2", "D2"), ("B1", "B1"), ("G1", "A1"), ("D2", "D2"))     # (in, out)

# The running figure: 3 + 3 + 2. The pizzicato puts a foot down, the kalimba answers one quaver later.
# Where the tune holds its breath (second half of bars 2, 4, 6) the kalimba says a little more.
D_PIZZ = """ D3:3 A3:3 D4:2  | F#3:3 B3:3 D4:2?  | G3:3 D4:3 B3:2  | A3:3 E4:3 B3:2?
           | D3:3 A3:3 D4:2  | F#3:3 B3:3 A3:2?  | G3:3 D4:1 A3:2 E4:2  | D3:3 A3:3 F#3:2? """
D_KALIMBA = """ -:1 F#4:3 A4:3 E4:1?  | -:1 F#4:3 D4:1? F#4:1 A4:2  | -:1 B4:3 A4:3 F#4:1?  | -:1 E4:3 B4:1 A4:2 E4:1?
              | -:1 A4:3 F#4:3 A4:1?  | -:1 D4:3 F#4:1? A4:1 B4:2  | -:1 B4:3 E4:3 A4:1?  | -:1 F#4:3 D4:2 -:1 A4:1? """

# Four small voices, one breath per two bars, opening from "mm" to "oh" on the way. Only bar 4 has a leading note, sighing from D to C#.
D_CHOIR = (" A4:16 ", " F#4:16 ", " D4:16 ", " A3:8 B3:8 "), (" A4:16 ", " F#4:8 E4:8 ", " D4:12 C#4:4 ", " B3:8 A3:8 "), \
          (" A4:8 B4:8 ", " F#4:16 ", " D4:16 ", " A3:8 B3:8 "), (" B4:4 A4:12 ", " F#4:4 E4:4 F#4:8 ", " D4:16 ", " B3:4 A3:12 ")

# The sewing box, at double speed: hands on cotton, fingertips, buttons in a tin, a thimble. It keeps to itself while the tune is speaking and answers
# when the tune holds its breath (second halves of bars 2, 4 and 6). At the very end it leaves a hole, so that the beginning is a beginning.
D_COTTON = """ ..x. ..X. ..x. ..X. | ..x. ..X. ..x. .oX. | ..x. ..X. ..x. ..X. | ..x. ..X. .ox. ..X.
             | ..x. ..X. ..x. ..X. | ..x. .oX. ..x. ..X. | ..x. ..X. ..x. ..X. | ..x. ..X. ..x. .... """
D_FINGERS = """ .... .... .o.. .... | .... .o.. .... ...o | ...o .... .o.. .... | .... .o.. ...o oo.o
              | .... .... .o.. .o.. | .... .... .oo. .o.o | ...o .... .... .o.. | .... .o.. .o.. .... """
D_TIN = """ .... x... .... X... | .... x... .... X... | .... x... .... X..o | .... x... .... X...
          | .... .... .... X... | .... x... ...o X... | .... x..o .... X... | .... x... .... x.oo """
D_THIMBLE = """ .... ..x. .... ..X. | .... ..x. ...o ..X. | .... ..x. .... ..X. | .... ..x. ..o. .oXo
              | .... ..x. .... ..X. | .... ..xo .... ..X. | .... ..x. .... ..Xo | .... ..x. ..oo x.X. """

# Roots and fifths, no passing notes: under the tuba lies the long bass of the giant, and a whole tone beside it growls.
D_TUBA = """ D3:1! -:1 A2:1 -:1 D3:1 -:1 A2:1 -:1  | B2:1! -:1 F#2:1 -:1 B2:1 -:1 F#2:1 -:1  | G2:1! -:1 D3:1 -:1 G2:1 -:1 D3:1 -:1
           | A2:1! -:1 E3:1 -:1 A2:1 -:1 E3:1 -:1  | D3:1! -:1 A2:1 -:1 D3:1 -:1 A2:1 -:1  | B2:1! -:1 F#2:1 -:1 B2:1 -:1 F#2:1 -:1
           | G2:1! -:1 D3:1 -:1 A2:1 -:1 E3:1 -:1  | D3:1! -:1 A2:1 -:1 D3:2! -:2 """
D_HORNS = """ -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1  | -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1
            | -:1 B3+D4:1 -:1 B3+D4:1 -:1 B3+D4:1 -:1 B3+D4:1  | -:1 A3+E4:1 -:1 A3+E4:1 -:1 A3+E4:1 -:1 A3+E4:1
            | -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1  | -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1 -:1 D4+F#4:1
            | -:1 B3+D4:1 -:1 B3+D4:1 -:1 A3+E4:1 -:1 A3+E4:1  | -:1 D4+F#4:1 -:1 D4+F#4:1 D4+F#4:2 -:2 """
# The glockenspiel is the echo from the next hill: it repeats what it has just heard while the tune breathes,
# climbs back up at the end of the first answer, and goes up where the last answer goes down.
D_GLOCK = """ -:4 F#6:2? E6:1? D6:1?  | -:4 A6:1 F#6:1 A6:2  | -:4 B6:2? A6:1? F#6:1?  | E6:4 A5:1 B5:1 E6:2
            | F#6:4 A6:4?  | -:4 B6:1 A6:1 B6:2  | D6:2 E6:1 F#6:1 A6:3 B6:1?  | A6:2 F#6:2 D6:2? -:2 """
D_ROLL = """ ..oo X.o. ..oo X.oo | ..oo X.o. oooo xxXo | ..oo X.o. ..oo X.oo | ..oo X.o. oooo xxxX
           | ..oo X.o. ..oo X.oo | ..oo X.o. oooo xxXo | ..oo X.o. X.oo X.oo | ..oo X.o. X... ..oo """

# ================================================================ act 2, under the covers: D  Gmaj7  Bm7  C(#11) | G  Em9 A7sus  D  C/D G/D

C_SNORE = (("D2", "D2"), ("G1", "G1"), ("B1", "B1"), ("C2", "C2"), ("G1", "G1"), ("E2", "A1"), ("D2", "D2"), ("C2", "D2"))
C_FELT = """ D3+A3+E4+F#4:5 A4:3?  | G3+B3+D4+A4:5 F#4:3?  | B2+F#3+D4+E4:5 A4:3?  | C3+G3+D4+E4:4 G4:1? E4:3?
           | G3+B3+D4+A4:5 B4:3?  | E3+B3+D4+F#4:4 A3+D4+E4:4?  | D3+A3+D4+F#4:5 E4:3?  | D3+G3+C4+E4:4 D3+G3+B3+D4:4? """
# everything in fourths
C_GLASS = """ A4+D5:8  | B4+E5:8?  | A4+D5:8  | G4+C5:8?  | A4+D5:8  | B4+E5:4? A4+D5:4?  | E5+A5:8  | G4+C5:4 A4+D5:4? """
C_BELLS = """ -:8  | -:5 E6+A6:3?  | -:8  | -:2 E6+A6:2 D6+G6:2? A5+D6:2?  | -:8  | -:8  | -:4 A5+D6:4?  | -:2 D6+G6:2 B5+E6:2? A5+D6:2? """
# Light on the glass heads of a few pins. They are so high that they are not there until the quilt has been lifted.
C_PINS = """ -:6 A7:1? -:1  | -:3 B7:1? -:4  | -:6 E7:.5? A7:1.5?  | -:5 D7:1? -:2  | -:6 B7:1? -:1  | -:2 E7:1? -:5  | -:6 F#7:.5? B7:1.5?  | -:4 A7:1? -:3 """
# Twelve to the bar (written in triplet quavers).
C_PLUCK = """ D3:2 A3:3 E4:1 D4:2 A3:3 F#3:1?  | G3:2 D4:3 F#4:1 E4:2 D4:3 B3:1?  | B3:2 F#3:3 D4:1 A3:2 F#3:3 E3:1?  | C3:2 G3:3 D4:1 E4:2 D4:1? G3:2 A3:1?
            | G3:2 D4:3 B3:1 A3:2 D4:3 E4:1?  | E3:2 B3:3 F#4:1 A3:2 E4:3 D4:1?  | D3:2 A3:3 F#4:1 E4:2 A3:3 D4:1?  | C3:2 G3:3 E4:1 D4:2 B3:1? A3:2 A3:1? """
C_CHOIR = (" F#4:8 F#4:8 ", " D4:16 ", " A3:8 B3:8 "), (" F#4:8 E4:8 ", " D4:16 ", " B3:8 G3:8 "), \
          (" D4:8 F#4:4 E4:4 ", " B3:8 D4:8 ", " G3:8 B3:4 A3:4 "), (" F#4:8 E4:4 D4:4 ", " D4:8 C4:4 B3:4 ", " A3:8 G3:8 ")

# ================================================================ act 3, sunrise: D  Bm  G Em  A7 | D  Bm  G A7  D

S_TUBA = """ D2:1! -:1 A2:1 -:1 D2:1 -:1 A2:1 -:1  | B1:1! -:1 F#2:1 -:1 B1:1 -:1 A1:1 -:1  | G1:1! -:1 D2:1 -:1 E2:1 -:1 B1:1 -:1
           | A1:1! -:1 E2:1 -:1 A1:1 -:1 B1:1 C#2:1  | D2:1! -:1 A2:1 -:1 D2:1 -:1 C#2:1 -:1  | B1:1! -:1 F#2:1 -:1 B1:1 -:1 A1:1 -:1
           | G1:1! -:1 B1:1 -:1 A1:1! -:1 C#2:1 -:1  | D2:1! -:1 A1:1 -:1 D2:2! -:2 """
S_HORNS = """ -:1 A3+D4+F#4:1 -:1 A3+D4+F#4:1 -:1 A3+D4+F#4:1 -:1 A3+D4+F#4:1  | -:1 B3+D4+F#4:1 -:1 B3+D4+F#4:1 -:1 B3+D4+F#4:1 -:1 B3+D4+F#4:1
            | -:1 G3+B3+D4:1 -:1 G3+B3+D4:1 -:1 G3+B3+E4:1 -:1 G3+B3+E4:1  | -:1 G3+C#4+E4:1 -:1 G3+C#4+E4:1 -:1 G3+C#4+E4:1 -:1 G3+C#4+E4:1
            | -:1 A3+D4+F#4:1 -:1 A3+D4+F#4:1 -:1 A3+D4+F#4:1 -:1 A3+D4+F#4:1  | -:1 B3+D4+F#4:1 -:1 B3+D4+F#4:1 -:1 B3+D4+F#4:1 -:1 B3+D4+F#4:1
            | -:1 G3+B3+D4:1 -:1 G3+B3+D4:1 -:1 G3+C#4+E4:1 -:1 G3+C#4+E4:1  | -:1 A3+D4+F#4:1 -:1 A3+D4+F#4:1 A3+D4+F#4:2! -:2 """
# Whoever whistles is joined by a friend for the second half: thirds, a sixth where the tune leaps its octave, thirds again all the way down, and home
# on the same note.
S_FRIEND = """ -:8  | -:8  | -:8  | -:8  | D5:2 C#5:1 A4:1 F#5:4!  | D5:1 C#5:1 D5:2 -:4  | B5:2 G5:1 F#5:1 E5:2 D5:1 C#5:1  | D5:1 -:7 """
# The euphonium has the second best tune in the house. In bar 7 it climbs while the tune comes down. It is played by somebody who has to breathe.
S_EUPHONIUM = """ A3:4 D4:2 E4:2  | F#4:3! E4:1 D4:3 -:1  | D4:2 E4:1 D4:1 G4:3! F#4:1  | E4:3 -:1 E4:1? F#4:1 G4:1 A4:1!
                | F#4:4! A4:4  | B4:3! A4:1 F#4:3 -:1  | B3:2 D4:2 C#4:2 E4:2  | F#4:5 -:3 """
# Bars 1 and 4 begin on the note of the tune, an octave below it. A third beside it (D, C#) is as good a chord and blurs the first note of the line.
S_PIZZ = """ F#4:1 A4:2? F#4:1 A4:2? D5:1 A4:1?  | D4:1 B4:2? F#4:1 B4:2? D5:1 B4:1?  | D4:1 B4:2? G4:1 B4:2? E4:1 B4:1?  | E4:1 A4:2? C#4:1 A4:2? G4:1 A4:1?
           | F#4:1 A4:2? D4:1 A4:2? F#4:1 A4:1?  | F#4:1 B4:2? D4:1 B4:2? F#4:1 B4:1?  | G4:1 B4:2? D5:1 C#5:2? E4:1 A4:1?  | F#4:1 A4:2? D4:1 F#4:1! A4:1! D5:1! -:1 """
# One long climb: it starts behind the tune and arrives in bar 7, together with the tune's highest note.
S_HIGH = """ A5:8?  | B5:8?  | D6:8  | C#6:4 E6:4  | F#6:8  | F#6:8!  | G6:4! E6:4!  | D6:6 -:2 """
S_OI = """ -:8  | -:4 F#4+B4+D5:1 F#4+B4+D5:1 F#4+B4+D5:2!  | -:8  | -:5 E4+A4+C#5:1 E4+A4+C#5:1 E4+A4+E5:1!
         | -:8  | -:4 F#4+B4+D5:1 F#4+B4+D5:1 F#4+B4+F#5:2!  | -:8  | -:4 F#4+A4+D5:1 F#4+A4+D5:1 F#4+A4+D5:2! """
S_SNARE = """ X... x.oo X... x.o. | X... x.oo X.o. oooo | X... x.oo X... x.o. | X... x.oo oooo xxXX
            | X... x.oo X... x.o. | X... x.oo X.o. oooo | X... x.oo X.x. x.xx | X... x.x. X.X. .... """

# The giant's feet, left and right, one after the other: tuned to the bass, more felt than heard.
S_STEPS = """ D1:4 A1:4  | B1:4 F#1:4  | G1:4 E1:4  | A1:4 A1:4  | D1:4 A1:4  | B1:4 F#1:4  | G1:4 A1:4  | D1:4 D1:4 """

# ================================================================ the dream, a waltz of 16 bars = 38.4 s: D Bm7 G6 A7 | D/F# Bm7 Em7-A7 D | G G/B Em7 A7 | D Bm7 Em7-A7 D

W_BASS = """ D3:4 -:2  | B2:4 -:2  | G2:4 -:2  | A2:4 -:2  | F#2:4 -:2  | B2:4 -:2  | E2:3 -:1 A2:2  | D3:4 -:2
           | G2:4 -:2  | B2:4 -:2  | E2:4 -:2  | A2:4 -:2  | D3:4 -:2  | B2:4 -:2  | E2:3 -:1 A2:2  | D3:3 -:1 A2:2? """
W_CHORDS = """ -:2 F#3+A3+D4:2 F#3+A3+D4:2?  | -:2 F#3+A3+D4:2 F#3+A3+D4:2?  | -:2 G3+B3+E4:2 G3+B3+D4:2?  | -:2 G3+D4+E4:2 G3+C#4+E4:2?
             | -:2 A3+D4+F#4:2 A3+D4+F#4:2?  | -:2 A3+D4+F#4:2 A3+D4+F#4:2?  | -:2 G3+B3+D4:2 G3+C#4+E4:2?  | -:2 F#3+A3+D4:2 F#3+A3+D4:2?
             | -:2 G3+B3+D4:2 G3+B3+D4:2?  | -:2 G3+B3+D4:2 G3+B3+D4:2?  | -:2 G3+B3+D4:2 G3+B3+D4:2?  | -:2 G3+C#4+E4:2 G3+C#4+E4:2?
             | -:2 F#3+A3+D4:2 F#3+A3+D4:2?  | -:2 F#3+A3+D4:2 F#3+A3+D4:2?  | -:2 G3+B3+D4:2 G3+C#4+E4:2?  | -:2 F#3+A3+D4:2 -:2 """
# Teacups: they leave the first four bars to the clarinet, then they cannot help joining in, an octave higher.
W_CUPS = """ -:6  | -:6  | -:6  | -:2 A6:1? E7:1? -:2  | F#6:2 E6:1 D6:1 D7:2  | B6:1 A6:1 B6:4  | D7:2 B6:1 A6:1 F#6:1 E6:1  | D6:4 -:2
           | -:6  | -:4 D7:1? B6:1?  | -:6  | -:2 A6:1? C#7:1? E7:2?  | F#6:2 E6:1 D6:1 D7:2  | B6:1 A6:1 B6:4  | D7:2 B6:1 A6:1 F#6:1 E6:1  | D6:4 -:2 """

# ================================================================ the title: what can be heard of the tune from far away

T_FAR = """ F#5:2 E5:1 D5:1 B5:4  | -:8  | -:4 A5:1? F#5:1? A5:2?  | -:8  | F#5:2? E5:1? D5:1? D6:4  | -:8  | -:2 B5:2? A5:1? F#5:1? E5:2?  | D5:4? -:4 """


def check():
    """Every list in here adds up to the length it should have."""
    for k, v in globals().items():
        if not k.isupper() or k.startswith(("SR", "BEAT", "BAR", "LOOP", "QUAVER", "STEP")):
            continue
        if isinstance(v, str):
            if ":" not in v:                                   # drums
                assert v.count("|") == 7 and grid(v), k
            else:
                waltz = k.startswith("W_") or "WALTZ" in k
                read(v, bar=12 if k == "C_PLUCK" else 6 if waltz else 8, bars=16 if waltz else 8)
        elif k.endswith("CHOIR"):
            for phrase in v:
                for voice in phrase:
                    read(voice, bar=16, bars=1)
    return True


if __name__ == "__main__":
    print("the score adds up" if check() else "")
    for n in read(TUNE):
        print(f"bar {int(n.at // 8) + 1}  quaver {n.at % 8:g}  {name(n.midi):4s} {n.long * QUAVER:.1f} s")
