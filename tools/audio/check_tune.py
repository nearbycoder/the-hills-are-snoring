"""Is the tune singable, and is it ours? Prints its measurements and the well-known melodies that come closest.

The incipits below are written from memory as scale degrees (, = octave lower, ' = octave higher, # and b = altered) with lengths in beats, only
to compare shapes: a run of equal steps counts, a run of equal steps in the same rhythm counts double. A run ends where our tune breathes:
nobody hears seven notes of Grieg if there is a rest in the middle of them. Nothing of the others is used anywhere.

Runs are literal, ears are not. So there is a second number, the kinship: how well a piece of our tune can be laid over a piece of another one, with
small differences forgiven, rests ignored and the keynotes on top of each other. `--yardstick` measures how alike the famous ones are among themselves."""
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np                                             # noqa: E402

import score                                                   # noqa: E402

KNOWN = {
    "Brahms, Wiegenlied": "3:.5 3:.5 5:2 3:.5 3:.5 5:2 3:.5 5:.5 1':1 7:1.5 6:.5 6:1 5:1 2:.5 3:.5 4:1 2:1",
    "Twinkle twinkle": "1 1 5 5 6 6 5:2 4 4 3 3 2 2 1:2 5 5 4 4 3 3 2:2",
    "Frere Jacques": "1 2 3 1 1 2 3 1 3 4 5:2 3 4 5:2 5:.5 6:.5 5:.5 4:.5 3 1 1 5, 1:2",
    "Mary had a little lamb": "3 2 1 2 3 3 3:2 2 2 2:2 3 5 5:2 3 2 1 2 3 3 3 3 2 2 3 2 1:4",
    "Row row row your boat": "1:1.5 1:1.5 1 2:.5 3:1.5 3 2:.5 3 4:.5 5:3 1':.5 1':.5 1':.5 5:.5 5:.5 5:.5 3:.5 3:.5 3:.5 1:.5 1:.5 1:.5 5 4:.5 3 2:.5 1:3",
    "Ode to Joy": "3 3 4 5 5 4 3 2 1 1 2 3 3:1.5 2:.5 2:2",
    "London Bridge": "5:1.5 6:.5 5 4 3 4 5:2 2 3 4:2 3 4 5:2 5:1.5 6:.5 5 4 3 4 5:2 2:2 5:2 3 1:3",
    "Silent Night": "5:1.5 6:.5 5 3:3 5:1.5 6:.5 5 3:3 2':2 2' 7:3 1':2 1' 5:3 6:2 6 1':1.5 7:.5 6 5:1.5 6:.5 5 3:3",
    "Jingle Bells, chorus": "3 3 3:2 3 3 3:2 3 5 1:1.5 2:.5 3:4 4 4 4:1.5 4:.5 4 3 3 3:.5 3:.5 3 2 2 3 2:2 5:2",
    "Jingle Bells, verse": "5, 3 2 1 5,:3 5,:.5 5,:.5 5, 3 2 1 6,:4 6, 4 3 2 7,:4",
    "My Bonnie": "5, 3:1.5 2:.5 1 2 1 6, 5, 3,:3 5, 3:1.5 2:.5 1 1 7, 1 2:4",
    "Amazing Grace": "5, 1:2 3:.5 1:.5 3:2 2 1:2 6, 5,:2 5, 1:2 3:.5 1:.5 3:2 2 5:5",
    "Auld Lang Syne": "5, 1:1.5 1:.5 1 3 2:1.5 1:.5 2 3 1:1.5 1:.5 3 5 6:3 6 5:1.5 3:.5 3 1 2:1.5 1:.5 2 3 1:1.5 6,:.5 6, 5, 1:3",
    "Auld Lang Syne, chorus": "6 5:1.5 3:.5 3 1 2:1.5 1:.5 2 6 5:1.5 3:.5 3 5 6:3 1' 5:1.5 3:.5 3 1 2:1.5 1:.5 2",
    "Swing low": "3 1:3 3 1 1 1 6, 5,:3 1 1 1 3 5 5 5:2",
    "When the Saints": "1 3 4 5:4 1 3 4 5:4 1 3 4 5:2 3:2 1:2 3:2 2:4 3 3 2 1:3 1 3:2 5 5 5 4:3",
    "Oh Susanna": "1:.5 2:.5 3 5 5:1.5 6:.5 5 3 1:1.5 2:.5 3 3 2 1 2:3",
    "Old Folks at Home": "3:4 2 1 3 2 1:2 1':2 6 1':3 5:4 3:2 1:2 2:7 3:4 2 1 3 2 1:2 1':2 6 1':3 5:2 3:1.5 1:.5 2 2:1.5 1:1.5 1:4",
    "Beautiful Dreamer": "1':3 7 1' 5 3:3 6:3 5:3 4 3 4 6 5 4 3:6",
    "Home Sweet Home": "1 2 3:3 4 4:2 5:2 5:3 3 5:2 4:3 3 4:2 2:2 3:4",
    "Aura Lee": "5, 1 7, 1 2 6, 2:2 1 7, 6, 7, 1:4",
    "Goodnight Ladies": "3:3 1 5,:2 1:2 3:3 1 2:2 2:2 3:3 1 4:2 4 4 3 3 2 2 1:4",
    "Camptown Races": "5 5 3 5 6 5 3:2 3 2:3 3 2:3 5 5 3 5 6 5 3:2 2:1.5 3:.5 2 1:3",
    "Yankee Doodle": "1 1 2 3 1 3 2 5, 1 1 2 3 1:2 7,:2 1 1 2 3 4 3 2 1 7, 5, 6, 7, 1:2 1:2",
    "You are my sunshine": "5, 1 2 3:2 3:2 3 2 3 1:2 1:2 1 2 3 4:2 6:2 6 5 4 3:3",
    "Red River Valley": "5, 1 3:2 3 2 3 2 1:2 5, 1 3 1 3 5 4 3 2:4",
    "Home on the range": "5, 5, 1 2 3:2 1:.5 7,:.5 6, 4 4 4:3 4 4 3 2 3:3",
    "Clementine": "1:.5 1:.5 1 5, 3:.5 3:.5 3 1 1:.5 3:.5 5:1.5 5:.5 4:.5 3:.5 2:2",
    "Happy Birthday": "5,:.75 5,:.25 6, 5, 1 7,:2 5,:.75 5,:.25 6, 5, 2 1:2 5,:.75 5,:.25 5 3 1 7, 6,",
    "Deck the halls": "5:1.5 4:.5 3 2 1 2 3 1 2:.5 3:.5 4:.5 2:.5 3:1.5 2:.5 1 7, 1:2",
    "Joy to the world": "1' 7:.75 6:.25 5:1.5 4:.5 3 2 1:1.5 5:.5 6:1.5 6:.5 7:1.5 7:.5 1':3",
    "The first Noel": "3:.5 2:.5 1:1.5 2:.5 3:.5 4:.5 5:2 6:.5 7:.5 1' 7 6 5:2 6:.5 7:.5 1' 7 6 5 6 7 1' 5 4 3:2",
    "Over the Rainbow": "1:2 1':2 7 5:.5 6:.5 7 1' 1:2 6:2 5:4 6,:2 4:2 3 1:.5 2:.5 3 4 2 7,:.5 1:.5 2 3 1:4",
    "Edelweiss": "3:2 5 2':3 1':2 5 4:3 3:2 3 3 4 5 6:3 5:3",
    "Grieg, Morning": "5 3 2 1 2 3 5 3 2 1 2:.5 3:.5 2:.5 3:.5 5 3 5 6 3 6 5 3 2 1:3",
    "Dvorak, Largo": "3:1.5 5:.5 5:2 3:1.5 2:.5 1:2 2:1.5 3:.5 5:1.5 3:.5 2:4 3:1.5 5:.5 5:2 3:1.5 2:.5 1:2 2 3 2:1.5 1:.5 1:4",
    "Abide with me": "3:2 3 2 1:2 5:2 6 5 5 4 3:4 3:2 4 5 6:2 5:2 4 2 3 #4 5:4",
    "Nearer my God to Thee": "3:3 2 1:2 1:2 6,:2 6,:4 5,:3 1 3:2 2:4",
    "Westminster Quarters": "3 2 1 5,:2 1 3 2 5,:2 1 2 3 1:2 3 1 2 5,:2 5, 2 3 1:2",
    "Danny Boy": "7,:.5 1:.5 2:.5 3:1.5 2:.5 3 6 5:.5 3:.5 2:.5 1:.5 6,:2.5 1:.5 3:.5 4:.5 5:1.5 6:.5 5 3 1 3 2:3",
    "Loch Lomond": "5, 5, 1:1.5 1:.5 1 2 3:1.5 2:.5 1 1 6, 5,:3 5, 1:1.5 1:.5 1 1 2 3 5:3 6 5:1.5 3:.5 3 2 1 2 1 6, 5,",
    "Skye Boat Song": "5,:1.5 6,:.5 5, 1:2 1 2:1.5 6,:.5 2 3:3 3:1.5 2:.5 3 6,:3",
    "Lavender's Blue": "1 5:.5 5:.5 5 4:.5 3:.5 2:.5 1:.5 1':.5 1':.5 1':2 1 5:.5 5:.5 5 4:.5 3:.5 2:2",
    "Good King Wenceslas": "1 1 1 2 1 1 5,:2 6, 5, 6, 7, 1:2 1:2",
    "Hush little baby": "5, 3:1.5 3:.5 3:.5 4:.5 3:.5 2:.5 2 2 5, 5, 2:1.5 2:.5 2:.5 3:.5 2:.5 1:.5 1:2",
    "Rock-a-bye baby": "3 5:.5 1':2 7 6:.5 5:2.5 3 5:.5 1' 1':.5 1' 7:.5 5:3",
    "It's raining, it's pouring": "5 5 3 6 5 5 3 5 5 3 6 5 3",
    "Itsy bitsy spider": "5,:.5 1 1:.5 1 2:.5 3:1.5 3 3:.5 2 1:.5 2 3:.5 1:3",
    "Old MacDonald": "1 1 1 5, 6, 6, 5,:2 3 3 2 2 1:3",
    "Pomp and Circumstance": "1':2 7:.5 1':.5 2' 6:2 5:2 4:2 3:.5 4:.5 5 2:4 3:2 #4:.5 5:.5 6 5 1' 6 5",
    "Moon River": "5:3 2' 1':2 7:1.5 6:.5 5:.5 4:.5 5:.5 1:3 7:.5 6:.5 5:.5 4:.5 5:.5 1 2:3",
    "When you wish upon a star": "5, 5 4 3 #1 2 6:4 6, 6 5 4 2 3 5:4",
    "Zelda's Lullaby": "3:2 5 2:3 3:2 5 2:3 3:2 5 2':2 1' 5:2 4:.5 3:.5 2:3",
    "Epona's Song": "1':.5 6:.5 5:2 1':.5 6:.5 5:2 1':.5 6:.5 5 6 5",
    "The Shire": "1:.25 2:.25 3 5 3 2:.75 3:.125 2:.125 1:2 3:.5 5:.5 6 1' 7 5 3",
    "Tonari no Totoro": "5 3 1 5 4 2:3 4 2 7, 4 3:4",
    "Colonel Bogey": "5 3:2 3 4 5 3':2 3':2 1':4 5 3:2 3 4 3 5:2 4:2 2:4",
    "Kumbaya": "1 3 5:3 5 5 6 6 5:4 1 3 5:3 5 5 4 3 2:4",
    "Michael row the boat": "1 3 5:1.5 3:.5 5 6 5:3 3 5 6:4 5:3",
    "This old man": "5 3 5:2 5 3 5:2 6 5 4 3 2 3 4:2",
    "Skip to my Lou": "3 1 3:.5 3:.5 5:2 2 7, 2:.5 2:.5 4:2 3 1 3:.5 3:.5 5:2 2:.5 3:.5 4:.5 2:.5 1:2",
    "Three Blind Mice": "3 2 1:2 3 2 1:2 5 4:.5 4:.5 3:2 5 4:.5 4:.5 3:2",
    "Kookaburra": "5:.5 5:.5 5:.5 5:.5 6:.5 6:.5 6 5:.5 3:.5 5:.5 3:.5 1:2",
    "Waltzing Matilda, chorus": "5 5 5 5 3:1.5 1':1.5 1' 7:.5 6:.5 5 5 5 6 5 5 5 4 3 2:3",
    "Shenandoah": "5, 1:.5 1:.5 1:2 2:.5 3:.5 4:.5 6 5:3 1':.5 7:.5 6:1.5 5:.5 6:.5 5:.5 3:.5 5:3",
    "Simple Gifts": "5, 5, 1 1:.5 2:.5 3:.5 1:.5 3:.5 4:.5 5 5:.5 4:.5 3 2:.5 1:.5 2 5, 2 1",
    "Greensleeves": "1 b3:2 4 5:1.5 b6:.5 5 4:2 2 b7,:1.5 1:.5 2 b3:2 1",
    "All through the night": "1':1.5 7:.5 6 1' 2':1.5 1':.5 7 5 6 7 1':1.5 6:.5 5:2",
    "Take me out to the ball game": "1:2 1' 6 5 3 5:3 2:3 1:2 1' 6 5 3 5:5",
    "Daisy Bell": "5:3 3:3 1:3 5,:3 6, 7, 1 6,:2 1 5,:6",
    "O Tannenbaum": "5, 1:.75 1:.25 1:1.5 2:.5 3:.75 3:.25 3:1.5 3:.5 2:.5 3:.5 4 7, 2 1",
    "Humpty Dumpty": "3 5:.5 4 6:.5 5:.5 6:.5 7:.5 1':1.5",
    "Super Mario Bros.": "3:.5 3 3 1:.5 3 5:2 5,:2 1:1.5 5,:1.5 3,:1.5 6, 7, b7,:.5 6,",
    "Mo li hua": "3 3:.5 5:.5 6:.5 1':.5 1':.5 6:.5 5 5:.5 6:.5 5:2",
    "Arirang": "5,:1.5 6,:.5 5,:.5 6,:.5 1:1.5 2:.5 1:.5 2:.5 3 2:.5 1:.5 6,:.5 5,:.5 1:1.5 2:.5 1:.5 2:.5 1 1",
    "Sukiyaki": "1 1 2 3 1 6, 5,:2 1 1 2 3 1 6, 5,:2 1 1 3 5 6 6 5 3",
    "Somewhere (West Side Story)": "5,:2 4:2 3:1.5 1:.5 6:1.5? 5",
    "Take me home, country roads": "5,:.5 6, 1:2 6,:.5 5,:.5 1 2 3:3 3:.5 2 1:.5 2 1 1",
    "Yesterday": "2:.5 1:.5 1:3 3:.5 #4:.5 #5:.5 6:.5 7:.5 1':1.5 7:.5 7:3",
    "Somewhere out there / plagal rise": "1 2 3 5:2 3 1 6,:2 1 2 3:3",
    "Nessun / bugle call Taps": "5,:1.5 5,:.5 1:4 5,:1.5 1:.5 3:4 5,:.5 1:.5 3",
    "Reveille": "5,:.5 1:.5 3:.5 1:.5 5, 3 5,:.5 1:.5 3:.5 1:.5 5, 3",
    "Suo Gan": "3 3 2:2 3 3 2:2 3 5 4 3 2:4 3 3 2:2 3 3 2:2 4 2 7, 1:4",
    "Stille / Der Mond ist aufgegangen": "1 2 1 4 3 2 1:2 3 3 3 6 5 4 3:3",
    "Weisst du wie viel Sternlein": "5:.5 5:.5 3 5:.5 4:.5 2 4:.5 3:.5 1 3 5 5:2",
    "Muss i denn": "5,:.5 5,:.5 1 1 2:.5 3:.5 4:.5 2:.5 3 1 3:.5 4:.5 5 5 4 3 2:2",
    "Schlaf, Kindlein, schlaf": "3:1.5 2:.5 2 2 1:2 3 3 2 2 1:2",
    "Guten Abend / La le lu": "5 3 1:2 5 4 2:2 4 2 7,:2 3 2 1:2",
    "Annie Laurie": "3:.75 2:.25 1 1' 7:.75 6:.25 6:1.5 5:.5 3:.75 2:.25 1 3 2:2",
    "Long long ago": "1 1:.5 2:.5 3 3:.5 4:.5 5 6:.5 5:.5 3:2 5 4:.5 3:.5 2:2 4 3:.5 2:.5 1:2",
    "She'll be coming round the mountain": "5,:.5 6,:.5 1 1 1 1 6, 5, 3, 5, 1:4 1:.5 2:.5 3 3 3 3 5 3 2 1 2:4",
    "Alouette": "1:1.5 2:.5 3 3 2:.5 1:.5 2:.5 3:.5 1 5,",
    "Sur le pont d'Avignon": "1 1 1:2 2 2 2:2 3 4 5 1 7, 1 2 5,",
    "Au clair de la lune": "1 1 1 2 3:2 2:2 1 3 2 2 1:4",
    "Haenschen klein": "5 3 3:2 4 2 2:2 1 2 3 4 5 5 5:2",
    "Alle meine Entchen": "1 2 3 4 5:2 5:2 6 6 6 6 5:4",
    "Fuchs, du hast die Gans gestohlen": "1 2 3 4 5 5 5 5 6 4 1' 6 5:4",
    "Am Brunnen vor dem Tore": "5 5:1.5 3:.5 3:.5 3:.5 1:2 1 2 3:1.5 4:.5 3 2 1:3",
    "Schubert, Wiegenlied": "3:2 5:2 2:1.5 3:.5 4:2 3 3 2:.5 1:.5 7,:.5 1:.5 2:2 5,:2",
    "Holst, Jupiter": "3:.5 5:.5 6:1.5 1':.5 7:.75 5:.25 1':.5 2':.5 1' 7 6:.5 7:.5 6 5 3:2",
    "Down in the valley": "5, 1 2 3:3 1:3 3 2 1 2:3",
    "On top of old Smokey": "1 1 3 5 1':3 6:3 4 4 5 6 5:4",
    "Finlandia": "3 2 3 4:3 3 2 3 1:2 2 2 3:3",
    "Morning has broken": "1 3 5 1':3 2':3 7 6 5 6 7 6 5:3",
    "Molly Malone": "5, 1 1 1 3 1 2 2 2 4 2 3 5 4 3 2 1 7,:3",
    "Ye banks and braes": "5, 1:1.5 1:.5 2 1 2:.5 3:.5 5 3:1.5 2:.5 1 2 3 1 6, 6, 5,:2",
    "Will ye no come back again": "1:1.5 1':.5 6 5 6:1.5 5:.5 3 2 1:1.5 2:.5 3 5 6:2",
    "Kangding love song": "3 5 6 6:.5 5:.5 6 3 2:2 3 5 6 6:.5 5:.5 6 3:2",
}
SEMI = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7, 6: 9, 7: 11}


def incipit(text):
    out = []
    for tok in text.replace("?", "").split():
        m = re.fullmatch(r"([#b]?)(\d)([,']*)(?::([\d.]+))?", tok)
        p = SEMI[int(m[2])] + {"": 0, "#": 1, "b": -1}[m[1]] + 12 * (m[3].count("'") - m[3].count(","))
        out.append((p, float(m[4] or 1)))
    return out


def steps(tune):
    """[(interval, ratio of the lengths)] from note to note, (None, None) across a rest. A note is (pitch, length) or (pitch, length, rest after it)."""
    return [(None, None) if any(a[2:]) else (b[0] - a[0], round(b[1] / a[1], 3)) for a, b in zip(tune, tune[1:])]


def longest(a, b, same):
    best, where = 0, 0
    for i in range(len(a)):
        for j in range(len(b)):
            k = 0
            while i + k < len(a) and j + k < len(b) and same(a[i + k], b[j + k]):
                k += 1
            if k > best:
                best, where = k, i
    return best, where


def kinship(a, b):
    """The best local alignment of two lists of (semitones over the keynote, length), in any octave and at any sensible speed. A note in common counts up to
    1, less if it is too long or too short; a strange or missing note costs about as much."""
    best = 0.
    pa, la = np.array([n[:2] for n in a], float).T
    pb, lb = np.array([n[:2] for n in b], float).T
    for octave in (-12, 0, 12):
        step = np.abs(pa[:, None] - pb[None] - octave)
        for speed in (.5, .75, 1, 1.5, 2, 3, 4):
            off = np.abs(np.log2(la[:, None] / (lb[None] * speed)))
            gain = np.where(step == 0, np.maximum(.25, 1 - .45 * off), np.where(step < 3, -.6, -1.2)).tolist()
            above = [0.] * (len(b) + 1)
            for row in gain:
                here = [0.]
                for j, g in enumerate(row):
                    here.append(max(0., above[j] + g, above[j + 1] - .7, here[j] - .7))
                above = here
                best = max(best, max(here))
    return best


def yardstick():
    """How alike are famous tunes that have nothing to do with each other? The kinship of each one with its nearest relative."""
    tunes = {k: incipit(v) for k, v in KNOWN.items()}
    near = []
    for k, t in tunes.items():
        if len(t) >= 14:
            near.append(max(kinship(t, u) for n, u in tunes.items() if n.split()[0].strip(",") != k.split()[0].strip(",")))
    print(f"yardstick: {len(near)} famous tunes have their nearest relative at {np.median(near):.1f} (the median; one in ten is nearer than {np.percentile(near, 90):.1f})")


def describe(title, text, bar=8):
    notes = score.read(text, bar=bar)
    m = [n.midi for n in notes]
    leaps = [(abs(b - a), score.name(a), score.name(b)) for a, b in zip(m, m[1:]) if abs(b - a) > 5]
    sung = sum(n.long for n in notes)
    total = bar * len([b for b in text.split("|") if b.strip()])
    print(f"{title}: {len(notes)} notes, {score.name(min(m))} to {score.name(max(m))} ({max(m) - min(m)} semitones; a ninth is 14), "
          f"rests {100 * (1 - sung / total):.0f}%, steps and thirds {sum(abs(b - a) <= 4 for a, b in zip(m, m[1:]))} of {len(m) - 1}, "
          f"leaps {', '.join(f'{a}-{b} ({s})' for s, a, b in leaps)}")
    starts = {}
    for b in range(0, total, bar):
        r = tuple(n.long for n in notes if b <= n.at < b + bar)
        starts.setdefault(r[:3], []).append(b // bar + 1)
    print("  rhythm at the start of the bars:", "; ".join(f"{' '.join(f'{x:g}' for x in k)} in {v}" for k, v in starts.items() if k))
    ends = [n.at for n in notes[1:]] + [total]
    return [(n.midi, n.long, end - n.at - n.long > 1e-6) for n, end in zip(notes, ends)]


YARDSTICK = 6.1, 7.6                                          # what yardstick() says: the nearest relative of a famous tune, in the middle and for the nearest tenth

if __name__ == "__main__":
    score.check()
    if "--yardstick" in sys.argv:
        yardstick()
    for title, text, bar in (("tune", score.TUNE, 8), ("under the covers", score.TUNE_SLOW, 8), ("awake", score.TUNE_AWAKE, 8),
                             ("waltz", score.TUNE_WALTZ, 6), ("euphonium", score.S_EUPHONIUM, 8)):
        t = describe(title, text, bar)
        s = steps(t)
        found = []
        for k, v in KNOWN.items():
            w = steps(incipit(v))
            p, at = longest(s, w, lambda a, b: a[0] == b[0])
            r, at2 = longest(s, w, lambda a, b: a == b)
            found.append((p + r, p, r, k, at, at2))
        found.sort(reverse=True)
        print(f"  in one breath at most {max(f[1] for f in found) + 1} notes in a row share their steps with one of {len(KNOWN)} others, "
              f"at most {max(f[2] for f in found) + 1} steps and rhythm. The closest (steps / steps and rhythm):")
        for _, p, r, k, at, at2 in found[:8]:
            print(f"    {p + 1:2d} /{r + 1:2d}  {k}   ({' '.join(score.name(x[0]) for x in t[at:at + p + 1])} / {' '.join(score.name(x[0]) for x in t[at2:at2 + r + 1])})")
        kin = sorted(((kinship([(x[0] - score.midi("D5"), x[1]) for x in t], incipit(v)), k) for k, v in KNOWN.items()), reverse=True)
        print(f"  nearest relatives (a famous tune has one at {YARDSTICK[0]}): " + ", ".join(f"{k} {s:.1f}" for s, k in kin[:4]) + ("   <-- too near" if kin[0][0] > YARDSTICK[1] - .6 else ""))
