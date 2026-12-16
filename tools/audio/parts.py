"""Who plays what: one function per file of music. Notes come from score.py, instruments from synth.py.

A part is played onto a Tape from `at` seconds on, so that the credits can call the same musicians again. The room it stands in and its place in
the balance are written in its @part line: `lufs` is how loud the part is while everybody plays (music.py turns that into one gain per file)."""
from typing import Callable, NamedTuple

import numpy as np

import score as C
import synth as S
from score import BAR, LOOP, QUAVER as Q, SR, grid, hz, midi, read
from synth import HOP, TAU, Tape, bump, curve, fast, ns, rng, slow, wander


class Part(NamedTuple):
    play: Callable             # play(tape, r, at)
    act: str                   # d, c, s, or "" for music that stands alone
    lufs: float
    what: str
    room: tuple                # (kind, how wet[, nothing below this frequency])
    seconds: float
    loop: bool
    crest: float               # peaks higher than this above the loudness (dB) are rounded off as on tape


PARTS = {}


def part(name, lufs, what, room=("room", .2), seconds=LOOP, loop=True, crest=14.):
    def keep(f):
        PARTS[name] = Part(f, name[0] if name[1] == "_" else "", lufs, what, room, seconds, loop, crest)
        return f
    return keep


def perform(name):
    """One part on its own tape, with its room, before balancing. What does not loop is silent when it ends."""
    p = PARTS[name]
    T = Tape(p.seconds, p.loop)
    p.play(T, rng(name), 0.)
    T.room(*p.room)
    if not p.loop:
        m = ns(min(.5, .25 * p.seconds))
        T.x[:, -m:] *= np.clip(np.cos(np.linspace(0, 1, m) * np.pi / 2 * 1.02), 0, 1) ** 2
    return T.soften(p.crest).eq((8, -40), (22, 0)).level(p.lufs)


# ================================================================ people

def human(r, n, ms=5., db=1.):
    """Small human errors: (seconds late, factor of loudness) for n notes, related to the ones before as they are with people."""
    late = r.normal(0, ms / 1000, n) * .7 + np.convolve(r.normal(0, ms / 1000, n + 3), np.ones(4) / 4, "valid")[:n] * 1.2
    return np.clip(late, -.014, .014), 10 ** (np.clip(r.normal(0, db, n), -2 * db, 2 * db) / 20)


def play(tape, notes, instrument, r, pan=0., gain=1., ms=5., at=0., spread=0., unit=Q, roll=0., **how):
    """Notes -> instrument(midi, vel, r, **how), with small human errors. `roll` = seconds between the notes of a chord, from the bottom up."""
    late, loud = human(r, len(notes), ms)
    k0 = 0
    for k, n in enumerate(notes):
        if k and abs(n.at - notes[k - 1].at) > 1e-6:
            k0 = k
        tape.add(instrument(n.midi, n.vel * loud[k], r, **how), at + n.at * unit + (late[k0] if roll else late[k]) + (k - k0) * roll * r.uniform(.7, 1.3), gain,
                 np.clip(pan + r.uniform(-spread, spread), -1, 1))


def breath_bass(tape, plan, r, gain=1., at=0., dull=0., in_level=.42):
    """The note under everything: hardly there while the giant breathes in, swelling while it breathes out."""
    for i, (a, b) in enumerate(plan):
        swell = [(0, 0), (.16, .4 * in_level), (1.0, in_level), (1.5, .6 * in_level), (2.12, 1), (2.45, .93), (3.1, .26), (3.34, 0)]
        pieces = [(a, 0, swell)] if a == b else [(a, 0, swell[:4] + [(1.72, 0)]), (b, 1.5, [(0, 0)] + [(t - 1.5, v) for t, v in swell[4:]])]
        for m, late, points in pieces:
            n = ns(points[-1][0])
            c = slow(n)
            f = hz(m)
            e = curve(c, [(t / HOP, v) for t, v in points]) * (1 + .05 * wander(c, 2.2 * HOP, r))
            k = np.arange(1, 15)
            tone = (1 + 1.1 * bump(k * f, 235, 1.5)) / (1 + (k * f / (640 - 260 * dull)) ** 3.2) / (1 + (34 / (k * f)) ** 2)
            amps = e[:, None] * tone * np.exp(-(.64 + .12 * dull - .38 * np.clip(e, 0, 1))[:, None] * (k - 1))
            for side, cents in ((0, 0.), (-.75, -2.6), (.75, 2.4)):
                drift = 2 ** ((cents + 3 * wander(c, .9 * HOP, r)) / 1200)
                ph = TAU * np.cumsum(fast(f * drift, n)) / SR + r.uniform(0, TAU)
                low = (k * f < 190) if side == 0 else (k * f >= 190)      # the bottom stays in the middle, the overtones open up
                tape.add(S.chord_of(ph, [fast(amps[:, j] * low[j], n) for j in range(len(k))]) * gain, at + i * BAR + late, .30 if side == 0 else .23, side)


def breath_air(tape, r, at=0., near=0., purr=.45):
    """The breath itself: cloth and air with two soft resonances that open on the way in and close on the way out. Never a comic snore.
    As long as the tape (or eight bars if that is longer), from `at` seconds on."""
    seconds = min(LOOP, tape.n / SR)
    n = ns(seconds)

    def shape(f, t):
        u = t % BAR
        way_in = u < BAR / 2
        a = np.where(way_in, u / 1.6, (u - 1.6) / 1.6)
        low = np.where(way_in, 430 * (960 / 430) ** a, 800 * (390 / 800) ** np.minimum(1, a * 1.25))
        high = np.where(way_in, 1500 * (2350 / 1500) ** a, 1950 * (1050 / 1950) ** a)
        return bump(f, low * (1 - .3 * near), 1.0) + (.40 - .22 * near) * bump(f, high, .9) + (.055 - .012 * near) * bump(f, 5200, 1.7)
    x = S.air(n, shape, r, width=.82)
    t = (np.arange(n) / SR) % BAR
    up = np.interp(t, [0, .12, .5, .95, 1.22, 1.46, 1.6], [0, .02, .45, 1, .72, .06, 0]) * .85
    out = np.interp(t, [1.6, 1.68, 2.02, 2.3, 2.75, 3.08, 3.2], [0, .10, 1, .82, .34, .04, 0])
    c = slow(n)
    flap = (.5 + .5 * np.cos(TAU * np.cumsum(fast(21 + 2.5 * wander(c, 3 * HOP, r), n)) / SR)) ** 2.5
    e = up * (1 - purr * np.interp(t, [.35, .7, 1.3, 1.5], [0, 1, 1, 0]) * (1 - flap)) + out
    bars = int(np.ceil(seconds / BAR - 1e-6))
    e = e * r.uniform(.82, 1.1, bars)[np.minimum((np.arange(n) / SR / BAR).astype(int), bars - 1)]     # no two breaths are equal; they are silent where they meet
    e = S.signal.sosfiltfilt(S.signal.butter(2, 60, fs=SR, output="sos"), np.concatenate([e[-SR:], e, e[:SR]]))[SR:-SR]
    return tape.add(x * e, at)


def rustle(seconds, density, r, lo=1400, hi=5200):
    """Cloth that moves: hundreds of tiny crackles. density(t) = how many per second."""
    n = ns(seconds)
    hits = (r.random(n) < density(np.arange(n) / SR) / SR) * r.exponential(1, n) * r.choice([-1, 1], n)
    grain = r.standard_normal(ns(.006)) * np.exp(-np.arange(ns(.006)) / SR / .0012)
    return S.signal.sosfilt(S.signal.butter(2, [lo, hi], "band", fs=SR, output="sos"), S.signal.fftconvolve(hits, grain))


def heartbeats(tape, r, beats, gap=.30, dub=.52, deep=1., gain=1., knock=1., chest=1., at=0.):
    """beats = [(seconds, loudness)]. Lub, and `gap` seconds later, higher and lighter, dub."""
    for t, v in beats:
        tape.add(S.heart(deep, v * r.uniform(.94, 1.04), r, knock, .7, chest), at + t + r.normal(0, .002), gain, 0)
        tape.add(S.heart(deep * 1.122, v * dub * r.uniform(.92, 1.06), r, knock * 1.15, .5, chest), at + t + gap + r.normal(0, .003), gain, .03)


def hum(tape, phrases, r, per_part=5, vowels="mo", path=None, size=1.18, gain=1., tilt=1.1, at=0., bow=None, depth=15., long=16, air=None):
    """The crowd, humming: every part is sung by several small people all over the place, each a little early, late, sharp or flat, breathing at different moments.
    `air` = a tape for the breath that comes with it."""
    for p, voices in enumerate(phrases):
        if air is not None:
            open_ = lambda t: (bow(t) if bow else 1) * (.15 + np.clip(path(t / (long * Q)) if path else 0 * t, 0, 1)) * np.sin(np.pi * np.clip(t / (long * Q), 0, 1)) ** .5
            x = S.air(ns(long * Q), lambda f, t: (bump(f, 480 * size, .5) + .8 * bump(f, 900 * size, .6) + .30 * bump(f, 1900 * size, .9) + .10 * bump(f, 3300 * size, .8)), r, width=.9, loop=False)
            air.add(x * open_(S.clock(long * Q)), at + p * long * Q)
        for v, line in enumerate(voices):
            notes = read(line, bar=long)
            for who in range(per_part):
                q = rng(r.integers(1 << 30), v, who)
                seconds = long * Q
                c = slow(ns(seconds + .4))
                t = np.arange(c) * HOP / SR
                pitch = np.full(c, float(notes[0].midi))
                for a, b in zip(notes, notes[1:]):             # slide from note to note
                    pitch += (b.midi - a.midi) * (.5 + .5 * np.tanh((t - b.at * Q - q.normal(0, .02)) / .045))
                cents = S.vibrato(c, q, depth, q.uniform(4.7, 5.7), .6, 1.) + q.normal(0, 7) - 45 * np.exp(-t / .07)
                e = np.clip(t / q.uniform(.35, .6), 0, 1) ** 1.5 * np.clip((seconds - q.uniform(-.06, .22) - t) / q.uniform(.3, .5), 0, 1) ** 1.3
                e = e * (bow(t) if bow else 1)
                w = np.clip((path(t / seconds) if path else 0 * t) + .06 * wander(c, 1. * HOP, q), 0, len(vowels) - 1)
                x = S.sing(440 * 2 ** ((pitch - 69) / 12 + cents / 1200), e, vowels, w, q, size * q.uniform(.92, 1.1), tilt)
                u = 2 * (who + .5) / per_part - 1              # from left to right, and more of them at the sides
                seat = .9 * np.sign(u) * abs(u) ** .6 + (-.05, .05)[v % 2]
                tape.add(x * gain / per_part ** .6, at + p * long * Q + q.normal(.03, .035), q.uniform(.8, 1.15), seat)


def oompah(tubas, horns, low, high, r, loud=.5, short=.6, pan=.34, at=0., voices=2):
    """The tuba on the beat, the horns after it. tubas, horns = tapes; low, high = notes. A tube takes its time to speak: they begin a little early, to be in time."""
    late, v = human(r, len(low), 5, .7)
    for k, n in enumerate(low):
        tubas.add(S.brass(n.midi, n.long * Q * short + .05, n.vel * v[k], r, "tuba", loud * min(1.2, n.vel), attack=.035, release=.09), at + n.at * Q + late[k] - .009, 1, -.08)
    late, v = human(r, len(high), 5, .9)
    for k, n in enumerate(high):
        seat = ((-pan, pan), (-pan, 0, pan))[voices - 2][k % voices]
        horns.add(S.brass(n.midi, n.long * Q * short * .72, n.vel * v[k], r, "horn", loud * .75, attack=.03, release=.08), at + n.at * Q + late[k] - .008, 1, seat)


def rattle(tape, pattern, r, gain=.3, pan=.14, swing=.008, skin=1., wires=1., at=0.):
    """A small drum, mostly with brushes. A row of soft strokes becomes a roll: the stick bounces in between."""
    hits = grid(pattern)
    full = {round(q * 2) for q, _ in hits}
    for q, v in hits:
        s = round(q * 2)
        t = at + q * Q + (swing if s % 2 else 0) + r.normal(0, .0035)
        loud = .28 + .72 * v ** 1.5
        tape.add(S.snare(r, loud * r.uniform(.88, 1.08), skin=skin, wires=wires), t, gain, pan + r.uniform(-.06, .06))
        if v < .9 and all(k in full for k in range(s // 4 * 4, s // 4 * 4 + 4)):
            tape.add(S.snare(r, .5 * loud, skin=skin * .6, wires=wires), t + Q / 4, gain, pan + r.uniform(-.06, .06))


def tune_on_box(tape, r, text, gain=.5, shift=0, at=0., blanket=0., sticky=None, pan=0., again=0., unit=Q, bar=8, silver=.7):
    """The music box. `sticky` = position (in quavers) of the one tooth that lets go a little late. `again` = long notes are struck once more, softly.
    `silver` = how much the other teeth sing along."""
    tune = read(text, bar=bar, shift=shift)
    late, loud = human(r, len(tune), 4, .8)
    out, tape = tape, Tape(tape.n / SR, tape.loop)
    for k, n in enumerate(tune):
        t = at + n.at * unit + late[k] + (.042 if n.at == sticky else 0)
        tape.add(S.music_box(n.midi, n.vel * loud[k], r, blanket, min(3.4, n.long * unit + 1.4)), t, gain, pan + .06 * np.sin(k))
        if again and n.long >= 6:
            tape.add(S.music_box(n.midi, n.vel * again, r, blanket, 2.4), t + 4 * unit + r.normal(0, .006), gain, pan + .12)
    out.mix(tape.room("comb", silver))


# ================================================================ act 1, dusk

@part("d_snore", -25.5, "the giant's breath and the bass: in for two beats, swelling out for two", ("room", .16))
def d_snore(T, r, at):
    bass, cloth = T.stem(), T.stem()
    breath_bass(bass, C.D_SNORE, r, at=at)
    T.mix(breath_air(T.stem(), r, at).level(-33))
    cloth.add(rustle(LOOP, lambda t: 70 * np.exp(-.5 * ((t % BAR - .45) / .25) ** 2) + 34 * np.exp(-.5 * ((t % BAR - 2.0) / .3) ** 2), r), at, 1, -.25)
    T.mix(bass.level(-26)).mix(cloth.level(-50))


@part("d_heart", -27., "kick drum: a resting heart, lub-dub on one and three", ("room", .07), crest=13)
def d_heart(T, r, at):
    calm = (1., .93, .97, .86, 1., .93, 1.03, .82)             # it listens to the tune: a little more at the questions, a little less when they are answered
    heartbeats(T, r, [(i * BAR / 2, calm[i // 2] * (1. if i % 2 == 0 else .84)) for i in range(16)], knock=1.35, at=at)


@part("d_pluck", -25., "running figure, 3 + 3 + 2: pizzicato puts the foot down, kalimba answers", ("room", .24), crest=12)
def d_pluck(T, r, at):
    string, thumb = T.stem(), T.stem()
    play(string, read(C.D_PIZZ, bars=8), S.pizz, r, pan=-.40, spread=.08, at=at)
    play(thumb, read(C.D_KALIMBA, bars=8), S.kalimba, r, pan=.38, spread=.10, at=at)
    T.mix(string.level(-29)).mix(thumb.level(-28))


@part("d_box", -23.5, "the tune on a music box; one tooth of the comb sticks a little", ("room", .34))
def d_box(T, r, at):
    tune_on_box(T, r, C.TUNE, at=at, sticky=42)
    for q, m, early in ((24, "A4", .09), (56, "F#4", .15), (56, "A4", .075)):      # the two answers arrive on a small rolled chord
        T.add(S.music_box(midi(m), .9, r, seconds=2.4), at + q * Q - early, .27, .16)


@part("d_brush", -32., "sewing-box percussion, twice as fast: cotton, buttons in a tin, a thimble", ("room", .09), crest=17)
def d_brush(T, r, at):
    hands, tins, thimbles = T.stem(), T.stem(), T.stem()
    mood = (1., .92, .97, .90, 1.03, .92, 1.05, .88)
    when = lambda q: at + q * Q + (.010 if (q * 2) % 2 else 0) + r.normal(0, .0035)                  # semiquavers between the quavers lean back a little
    for k, (q, v) in enumerate(grid(C.D_COTTON)):              # hands on cotton, there and back
        x = S.stroke(r.uniform(.15, .21) * (.6 + .4 * v), r, *((950, 1800) if k % 2 else (1900, 1000)), peak=.4, vel=.9 * v * mood[int(q // 8)] * r.uniform(.82, 1.1))
        hands.add(x, when(q) - .035, 1, -.28 if k % 2 else .22)
    for q, v in grid(C.D_FINGERS):
        hands.add(S.stroke(r.uniform(.06, .09), r, r.uniform(1300, 1700), 2300, .3, r.uniform(.30, .50)), when(q) - .02, .6, r.uniform(-.1, .5))
    for q, v in grid(C.D_TIN):                                 # the more buttons, the longer it takes until all of them lie still
        tins.add(S.tin(r, .8 * v * mood[int(q // 8)] * r.uniform(.85, 1.1), round(8 * v), .034 * v), when(q), 1, .55)
    for q, v in grid(C.D_THIMBLE):
        thimbles.add(S.thimble(r, v ** .75 * mood[int(q // 8)] * r.uniform(.85, 1.08)), when(q), 1, -.52)
    T.mix(hands.level(-35)).mix(tins.level(-36)).mix(thimbles.level(-37.5))


@part("d_choir", -26., "the crowd humming long notes, from mm to oh", ("room", .42))
def d_choir(T, r, at):
    voices, air = T.stem(), T.stem()
    hum(voices, C.D_CHOIR, r, 6, "mo", lambda u: np.interp(u, [0, .18, .5, .62, .86, .97], [0, .05, .4, 1., .9, .1]), tilt=.85, at=at, air=air,
        bow=lambda t: np.interp(t, [0, 1.2, 2.4, 3.8, 5.2, 6.4], [.65, .85, .8, 1., .85, .5]))
    T.mix(voices.level(-27)).mix(air.level(-43))


@part("d_march", -24.1, "nearly awake: tuba and horns, a brushed drum, the glockenspiel answers from the next hill", ("room", .26))
def d_march(T, r, at):
    tuba, horns, drum, bells = T.stem(), T.stem(), T.stem(), T.stem()
    oompah(tuba, horns, read(C.D_TUBA, bars=8), read(C.D_HORNS, bars=8), r, .45, at=at)
    rattle(drum, C.D_ROLL, r, at=at)
    play(bells, read(C.D_GLOCK, bars=8), S.glockenspiel, r, pan=-.42, at=at)
    T.mix(tuba.level(-27)).mix(horns.level(-32.5)).mix(drum.level(-35)).mix(bells.level(-28.5))


# ================================================================ act 2, under the covers

@part("c_snore", -25.5, "the same breath, much closer: muffled and warm", ("quilt", .22))
def c_snore(T, r, at):
    bass, cloth = T.stem(), T.stem()
    breath_bass(bass, C.C_SNORE, r, at=at, dull=.45, in_level=.5)
    T.mix(breath_air(T.stem(), r, at, near=1., purr=.35).level(-33))
    cloth.add(rustle(LOOP, lambda t: 60 * np.exp(-.5 * ((t % BAR - 1.7) / .35) ** 2), r, 700, 3200), at, 1, .3)
    T.mix(bass.level(-26)).mix(cloth.level(-47))


@part("c_heart", -27.5, "an ear on a chest: one big slow lub-dub in every bar, a small one after it", ("quilt", .12), crest=12)
def c_heart(T, r, at):
    blood = T.stem()
    calm = (1., .90, .96, .84, 1., .92, 1.04, .78)
    beats = [(i * BAR / 2, calm[i // 2] * (1. if i % 2 == 0 else (.50, .42, .50, .34)[i // 2 % 4])) for i in range(16)]
    heartbeats(T, r, beats, gap=.40, dub=.62, knock=1.4, chest=1.35, at=at)      # the same note as from outside, but the whole chest swings along
    for t, v in beats:                                         # what an ear on a chest hears as well: the blood going past
        x = S.noise(.62, r, 70, 260) * np.sin(np.pi * np.clip(S.clock(.62) / .62, 0, 1)) ** 2
        blood.add(x, at + t + .05, v, r.uniform(-.3, .3))
    T.level(-28.5).mix(blood.level(-40))


@part("c_felt", -27., "a felted piano, one slow chord per breath", ("room", .26), crest=12)
def c_felt(T, r, at):
    notes = read(C.C_FELT, bars=8)
    left, right = T.stem(), T.stem()
    play(left, [n for n in notes if n.midi < midi("C4")], S.felt_piano, r, pan=-.22, spread=.06, roll=.021, at=at)
    play(right, [n for n in notes if n.midi >= midi("C4")], S.felt_piano, r, pan=.16, spread=.06, roll=.021, at=at + .035)
    T.mix(left.level(-31)).mix(right.level(-29))


@part("c_glass", -30., "glass harmonica in fourths, small bells, and pins with glass heads", ("room", .5))
def c_glass(T, r, at):
    rims, bells, pins = T.stem(), T.stem(), T.stem()
    for k, n in enumerate(read(C.C_GLASS, bars=8)):
        rims.add(S.glass(n.midi, n.long * Q, n.vel, r), at + n.at * Q - .12, 1, -.3 if k % 2 else .3)
    play(bells, read(C.C_BELLS, bars=8), S.bell, r, pan=.1, spread=.45, ms=9, at=at)
    play(pins, read(C.C_PINS, bars=8), S.pin, r, spread=.8, ms=9, at=at)
    T.mix(rims.level(-32)).mix(bells.level(-32)).mix(pins.level(-42))


@part("c_pluck", -27., "muted guitar in triplets", ("quilt", .3), crest=12)
def c_pluck(T, r, at):
    play(T, read(C.C_PLUCK, bar=12, bars=8), S.guitar, r, pan=-.28, spread=.12, unit=BAR / 12, ms=7, at=at)


@part("c_box", -23.5, "the first question and the last answer at half speed, the music box wrapped in a blanket", ("room", .3), crest=10.5)
def c_box(T, r, at):
    tune_on_box(T, r, C.TUNE_SLOW, blanket=.5, at=at, again=.42, silver=.4)


@part("c_brush", -33.5, "palms on a quilt, a slow shuffle", ("quilt", .2))
def c_brush(T, r, at):
    palms, pats = T.stem(), T.stem()
    u = BAR / 12
    # Twelve to the bar. W = a long stroke there, w = and back, s = a small one, P = a pat, p = a soft one, t = the thimble. No two bars are the same.
    for bar, line in enumerate(("..sW.s..swPs", "p.sW.P..sw.P", "..sW.s..swPs", "p.sW.Pss.wtP", "..sW.s.tsw.P", "p..W.P..sw.p", "..sW.sp.swPs", "p.sW..pspPpt")):
        for k, c in enumerate(line):
            t = at + bar * BAR + k * u
            if c in "Ww":
                palms.add(S.stroke(r.uniform(.28, .38), r, *((1500, 750) if c == "W" else (700, 1500)), peak=.3, vel=(.8 if c == "W" else 1.) * r.uniform(.85, 1.1)), t - .05 + r.normal(0, .005), 1, -.25 if c == "W" else .3)
            elif c == "s":
                palms.add(S.stroke(r.uniform(.08, .12), r, r.uniform(850, 1200), r.uniform(1500, 1900), .3, r.uniform(.30, .58)), t - .02 + r.normal(0, .005), .8, r.uniform(-.4, .4))
            elif c in "Pp":
                lift = r.uniform(.96, 1.05)
                pat = S.modes(.2, [(147 * lift, .5, .10), (220 * lift, .4, .08), (330 * lift, .25, .06)]) + S.noise(.2, r, 180, 900) * np.exp(-S.clock(.2) / .018) * .25
                pats.add(S.rise(pat, .004) * (.68 if c == "P" else .40), t + r.normal(0, .005), 1, -.1)
            elif c == "t":
                pats.add(S.thimble(r, .5), t + .004, .6, .5)
    T.mix(palms.level(-35)).mix(pats.level(-38))


@part("c_choir", -25.7, "the crowd under the quilt, humming with its mouth closed", ("quilt", .35))
def c_choir(T, r, at):
    voices, air = T.stem(), T.stem()
    hum(voices, C.C_CHOIR, r, 6, "mu", lambda u: np.interp(u, [0, .3, .55, .8, 1], [0, .15, .85, .7, 0]), size=1.1, tilt=.84, at=at, air=air,
        bow=lambda t: np.interp(t, [0, 1.4, 3.0, 4.4, 6.4], [.6, 1., .75, 1., .5]))
    T.mix(voices.level(-28)).mix(air.level(-46))


# ================================================================ act 3, sunrise

@part("s_step", -26., "giant footsteps every two beats, flannel between them, the heart awake on every beat", ("morning", .22), crest=12)
def s_step(T, r, at):
    feet, flannel, heart, shelf = T.stem(), T.stem(), T.stem(), T.stem()
    walk = (1., .96, 1., .90, 1.02, .95, 1.04, .86)             # it is asleep, it does not march
    for i, n in enumerate(read(C.S_STEPS, bars=8)):
        t = at + n.at * Q
        left = i % 2 == 0
        feet.add(S.thump(hz(n.midi), walk[i // 2] * (1. if left else .86), r, 1.5, 1.8, .5 * (52 / hz(n.midi)) ** 1.5, .42), t, 1, -.12 if left else .12)
        flannel.add(S.stroke(.62, r, 500, 1500, .62, r.uniform(.8, 1.)), t - .50, 1, -.35 if left else .35)          # the trouser leg on its way
        flannel.add(rustle(.5, lambda u: 260 * np.exp(-u / .12), r, 900, 3600), t + .02, .35, r.uniform(-.4, .4))
    # What stands on the shelves far below: another shelf every time.
    for k in range(3):
        shelf.add(S.tin(r, 1. - .25 * k, 7 - k, .05), at + BAR + .05 + .21 * k, .9, .6)
    for k, (p, t, v) in enumerate((("A6", .06, 1.), ("D7", .13, .6), ("A6", .24, .7), ("B6", .30, .4), ("A6", .45, .4), ("D7", .62, .25))):
        shelf.add(S.cup(midi(p), v, r, .5, .6), at + 3 * BAR + t, .9, -.62 + .03 * k)
    for k in range(9):                                         # a thimble falls over, and rolls, and lies still
        shelf.add(S.thimble(r, .9 * .84 ** k), at + 5 * BAR + .05 + .30 * (1 - .78 ** k), 1.2, .35 - .09 * k)
    shelf.add(S.tin(r, 1., 12, .07), at + 7 * BAR + .05, .9, .5)
    heartbeats(heart, r, [(i * BAR / 4, (.62, .5)[i % 2] * walk[i // 4]) for i in range(32)], gap=.26, dub=.5, at=at)
    T.mix(feet.level(-26.5)).mix(flannel.level(-39)).mix(heart.level(-31)).mix(shelf.level(-41))


@part("s_brass", -24.5, "a warm brass band: tuba, three horns, a euphonium with the second best tune", ("morning", .28), crest=10)
def s_brass(T, r, at):
    tuba, horns, euphonium = T.stem(), T.stem(), T.stem()
    oompah(tuba, horns, read(C.S_TUBA, bars=8), read(C.S_HORNS, bars=8), r, .62, .62, .42, at=at, voices=3)
    notes = read(C.S_EUPHONIUM, bars=8)
    late, v = human(r, len(notes), 6, .6)
    for k, n in enumerate(notes):
        lungs = np.interp(n.at / 8, [0, 1, 1.9, 2.5, 3, 3.9, 5, 6, 7, 8], [.84, 1.02, .82, 1.04, .80, 1.02, 1.14, .84, 1.02, .86])     # one breath, one arc; the highest one over the octave
        euphonium.add(S.brass(n.midi, n.long * Q - .03, n.vel * v[k] * lungs, r, "euphonium", .66 * min(1.15, n.vel) * lungs, .045, .10, 11, 25, held=min(1, .45 + .25 * n.long)), at + n.at * Q + late[k] - .014, 1, -.22)
    T.mix(tuba.level(-27)).mix(horns.level(-31)).mix(euphonium.level(-28.4))


@part("s_box", -21.8, "the tune an octave higher: piccolo music box and somebody whistling, joined by a friend for the second half", ("morning", .34), crest=10.5)
def s_box(T, r, at):
    box, lips, friend = T.stem(), T.stem(), T.stem()
    tune_on_box(box, r, C.TUNE_AWAKE, shift=12, at=at, pan=.12, silver=.3)
    # Never two whistles on the same note for long: they are so pure that they cancel each other, and the tune flutters.
    for k, (who, line, pan) in enumerate(((lips, C.TUNE_AWAKE, -.34), (friend, C.S_FRIEND, .48))):
        q = rng("whistle", k, r.integers(1 << 30))
        f, e = S.lead(read(line, bars=8), 64, q, Q, attack=.045, release=.09, glide=.016, vib=(15 + 5 * k, 5.2 + .6 * k, .30, .4), scoop=55, at=-.010 + .016 * k, tongue=.03, shape=.3)
        who.add(S.whistle(f, e, q), at, 1, pan)
    T.mix(box.level(-25.5)).mix(lips.level(-25.3)).mix(friend.level(-30.5))


@part("s_drum", -32.3, "a small marching drum with brushes, thimble rolls, the lid of the tin", ("morning", .16, 420), crest=11.5)
def s_drum(T, r, at):
    drum, hands, tin = T.stem(), T.stem(), T.stem()
    rattle(drum, C.S_SNARE, r, at=at)
    for bar in range(8):
        t0 = at + bar * BAR
        for s in (2, 6, 10, 14):
            hands.add(S.stroke(.13, r, 1700, 2600, .3, r.uniform(.75, 1.)), t0 + s * Q / 2 - .02 + r.normal(0, .003), 1, .42)
        if bar in (3, 7):
            for k in range(14 if bar == 3 else 6):             # thimbles on a tin
                tin.add(S.thimble(r, .25 + .05 * k, .6), t0 + (4.5 if bar == 3 else 4) * Q + k * Q / 4 + r.normal(0, .003), .8, -.5 + .02 * k)
        tin.add(S.lid(r, 1. if bar in (0, 4) else .45), t0 + (0 if bar in (0, 4) else 4 * Q) + .003, 1, .5)
    T.mix(drum.level(-31)).mix(hands.level(-38)).mix(tin.level(-37))


@part("s_choir", -25., "the crowd: oi oi oi", ("morning", .36))
def s_choir(T, r, at):
    for n in read(C.S_OI, bars=8):
        for who in range(5):
            T.add(S.shout(n.midi, min(.62, n.long * Q * .62 + .06), n.vel * r.uniform(.6, 1.), r, r.uniform(1.1, 1.36)), at + n.at * Q + abs(r.normal(0, .013)) - .024, .11, 1.8 * ((who + r.uniform(.2, .8)) / 5 - .5))


@part("s_strings", -27.5, "pizzicato in quavers and one long high line, climbing", ("morning", .4), crest=10)
def s_strings(T, r, at):
    string, bow = T.stem(), T.stem()
    play(string, read(C.S_PIZZ, bars=8), S.pizz, r, pan=.34, spread=.12, at=at, seconds=.7, ring=.75)
    bow.add(S.fiddles(read(C.S_HIGH, bars=8), 64, r, Q), at, 1, -.12)
    T.mix(string.level(-30)).mix(bow.level(-34))


# ================================================================ music that stands alone

@part("title", -24., "a hill breathes; far away somebody has left a music box open", ("room", .12))
def title(T, r, at):
    bass, night, crickets, far = T.stem(), T.stem(), T.stem(), T.stem()
    breath_bass(bass, C.D_SNORE, r, at=at)
    T.mix(breath_air(T.stem(), r, at).level(-31))
    t = np.arange(T.n) / SR
    wind = S.air(T.n, lambda f, t: bump(f, 340, 1.7) + .22 * bump(f, 1500, 1.4) + .03 * bump(f, 5000, 1.5), r, width=.95)
    night.add(wind * (.7 + .3 * np.sin(TAU * t / 12.8 + 1) * np.sin(TAU * t / LOOP)), at)
    for k in range(8):                                         # a cricket with a zip for legs
        for j in range(r.integers(2, 4)):
            u = S.clock(.05)
            crickets.add(S.noise(.05, r, 3800, 5600) * (.5 - .5 * np.cos(TAU * 62 * u)) * np.sin(np.pi * u / .05), at + k * BAR + (.55 if k % 2 else .35) * BAR + j * .13 + r.normal(0, .01), 1, .8 if k % 3 else -.85)
    tune_on_box(far, r, C.T_FAR, at=at, pan=.25)
    far.eq((80, -40), (300, -14), (700, 0), (1800, -2), (4000, -10), (9000, -30)).room("hills", .9)
    T.mix(bass.level(-27)).mix(night.level(-41)).mix(crickets.level(-50)).mix(far.level(-28))


WALTZ = 16 * 3 * 2 * Q                                         # 16 bars of three crotchets


@part("dream", -18., "breakfast in a dream: the tune as a lazy waltz for clarinet, teacups, spoon and toast", ("room", .28), WALTZ)
def dream(T, r, at):
    bass, chords, reed, cups, spoons, toast, heart = (T.stem() for _ in range(7))
    lazy = {2: -.055, 4: .02}                                  # two comes early, three takes its time
    play(bass, read(C.W_BASS, bar=6, bars=16), S.pizz, r, pan=-.12, at=at, ring=1.6, seconds=1.5)
    for beat, long in ((2, .52), (4, .74)):                    # the first of the two is only touched
        play(chords, [n._replace(at=n.at + lazy[beat], vel=n.vel * .55) for n in read(C.W_CHORDS, bar=6, bars=16) if n.at % 6 == beat], S.felt_piano, r, pan=-.32, spread=.1, at=at, seconds=long)
    f, e = S.lead(read(C.TUNE_WALTZ, bar=6, bars=16, shift=-12), 96, r, Q, attack=.05, release=.10, glide=.012, vib=(9, 4.9, .45, .6), scoop=30, shape=.4, tongue=.045, at=.012)
    bars = np.arange(len(e)) * HOP / SR / (6 * Q)              # one breath lasts four bars: it opens towards the long note and has nearly gone when the answer ends
    e *= np.interp(bars % 4, [0, .55, 1.1, 2, 2.9, 3.8, 4], [.78, 1., .90, .86, .74, .60, .78]) * np.interp(bars, [0, 3.5, 4.2, 8, 8.4, 12, 12.4, 16], [.94, .94, 1.02, .97, .86, .94, 1.04, .97])
    reed.add(S.clarinet(f, e, r), at, 1, .10)
    play(cups, read(C.W_CUPS, bar=6, bars=16), S.cup, r, pan=.42, spread=.12, ms=8, at=at)
    for bar in range(16):
        t0 = at + bar * 6 * Q
        for k, v in ((2, .75), (4, .5)):                       # a spoon on a saucer, not always
            if (bar * 3 + k) % 7:
                spoons.add(S.cup(midi("A6") if k == 2 else midi("D7"), v, r, .5, .6), t0 + (k + lazy[k]) * Q + r.normal(0, .004), 1, .62)
        toast.add(S.stroke(.30, r, 1500, 2600, .5, r.uniform(.7, 1.)), t0 + 4 * Q - .10, 1, -.5)                    # butter
        heart.add(S.heart(1., .8, r, .6), t0)
        if bar % 8 == 7:                                       # stirring
            for k in range(9):
                cups.add(S.cup(midi(("A6", "B6", "D7")[k % 3]), .30 + .03 * k, r, .4, .4), t0 + 3.1 * Q + k * .128 + r.normal(0, .006), 1, .5 - .12 * np.sin(k * 2))
    T.mix(bass.level(-24.5)).mix(chords.level(-27)).mix(reed.level(-21)).mix(cups.level(-25)).mix(spoons.level(-32)).mix(toast.level(-38)).mix(heart.level(-34))


def guests(T, name, bar, gain=0., shape=None):
    """A part of one of the acts as a guest on a longer tape, from bar `bar` on. shape = [(bar, 0..1)]: when it may be heard."""
    p = PARTS[name]
    U = T.stem()
    p.play(U, rng("credits", name), bar * BAR)
    U.room(*p.room).level(p.lufs + gain)
    if shape:
        t, v = np.array(shape, float).T
        U.x *= np.interp(np.arange(U.n) / SR / BAR, t, v) ** 1.5
    T.mix(U)


@part("credits", -18., "everybody: the lullaby once through while they come in, then the march, and back to sleep", ("room", 0.), 2 * LOOP, crest=13.5)
def credits(T, r, at):
    for name, bar, gain, shape in (
            ("d_snore", 0, -1.5, None), ("d_heart", 0, -2.5, None), ("d_box", 0, -1, None), ("d_pluck", 0, -2.5, [(1.9, 0), (2, 1), (9, 1), (9.5, 0)]), ("d_choir", 0, -2.5, [(1.9, 0), (2.1, 1), (9, 1), (9.5, 0)]),
            ("d_brush", 0, -1.5, [(3.8, 0), (3.95, 1), (9, 1), (9.5, 0)]), ("d_march", 0, -2.5, [(3.9, 0), (3.98, .55), (7, 1), (8, 1.1), (9, 1.1), (9.5, 0)]),
            ("s_step", 8, 0, None), ("s_brass", 8, .5, None), ("s_box", 8, .5, None), ("s_drum", 8, 1, None), ("s_choir", 8, 1, None), ("s_strings", 8, .5, None),
            ("d_snore", 8, 0, [(0, 1), (.8, 1), (1, 0), (15.3, 0), (15.6, 1)])):      # at the very end it breathes out: that is where the beginning comes in again
        guests(T, name, bar, gain, shape)
    reed, roll, cups = T.stem(), T.stem(), T.stem()
    f, e = S.lead([n for n in read(C.TUNE, shift=-12) if n.at >= 32], 64, r, Q, attack=.06, release=.12, glide=.012, vib=(9, 4.9, .45, .6), scoop=25, shape=.4, tongue=.045)
    reed.add(S.clarinet(f, e, r), 0, 1, .3)                    # the clarinet has heard the first half from the dream and joins the second
    rattle(roll, "........ ........ | " * 7 + ".... .... oooo xxXX", r)
    play(cups, [n for n in read(C.TUNE_AWAKE, shift=12) if n.at >= 32], S.cup, r, pan=.5, at=LOOP)
    T.mix(reed.room("room", .3).level(-28.5)).mix(roll.room("room", .1).level(-33)).mix(cups.room("room", .3).level(-29.5))


# ================================================================ one-shots. They start on the beat and are silent when they end

@part("st_ability", -16., "a new move: the first question, quick and proud, up to a shimmering D", ("room", .34), BAR, False, 12)
def st_ability(T, r, at):
    thumb, box, band, shine, crowd, low = (T.stem() for _ in range(6))
    for k, p in enumerate("D4 A4 D5 E5 F#5 A5 B5".split()):    # a thumb along the kalimba, while the box says "are you a-"
        thumb.add(S.kalimba(midi(p), .35 + .11 * k, r), .006 + k * .114, 1, -.5 + .14 * k)
    for t, p, v in ((.0, "F#5", .9), (.4, "E5", .85), (.6, "D5", .9), (.8, "D6", 1.3)):
        box.add(S.music_box(midi(p), v, r, seconds=2.4), t + .003, 1, .05)
    for p, v, s in (("D3", 1., -.1), ("A3", .6, -.4), ("D4", .6, .35), ("F#4", .55, -.25), ("A4", .5, .3)):
        band.add(S.brass(midi(p), .40, v, r, "tuba" if p == "D3" else "horn", .85, .04, 1.5, held=.75), .80, 1, s)
    for k in range(16):                                        # the shimmer: D, A, D, dying away
        shine.add(S.glockenspiel(midi(("D6", "A6", "D7")[k % 3]), .9 ** k, r, 1.4), .81 + k * .1 + r.normal(0, .004), 1, -.5 + .5 * (k % 3))
    shine.add(S.lid(r, .5, 1.4, .8), .80, .5, .3)
    for k in range(8):
        crowd.add(S.shout(midi(("A4", "D5", "F#5", "D5")[k % 4]), .60, r.uniform(.7, 1.), r, vowels="oa", size=r.uniform(1.1, 1.35)), .80 + abs(r.normal(0, .014)), 1, r.uniform(-.9, .9))
    low.add(S.heart(1., 1., r), .80)
    T.mix(thumb.level(-23)).mix(box.level(-19.5)).mix(band.level(-21)).mix(shine.level(-22)).mix(crowd.level(-26)).mix(low.level(-27))


@part("st_record", -17., "a record: yes or YES! A very small fanfare", ("room", .16), BAR / 2, False, 12.5)
def st_record(T, r, at):
    brass, bells, drum, low = T.stem(), T.stem(), T.stem(), T.stem()
    for t, p, under, long, v in ((0., "A4", "F#4 D4", 0, .80), (.1333, "F#4", "D4 A3", 0, .72), (.2667, "A4", "F#4 D4", 0, .92), (.4, "D5", "A4 F#4 D4", 1, 1.25)):
        d, off = (.062, .030) if not long else (.36, .50)      # the first three are stopped with the tongue and with a finger on the bell
        brass.add(S.brass(midi(p), d, v, r, "trumpet", .60, .011, off, scoop=12, held=.9 * long), t, 1, -.12)
        for k, q in enumerate(under.split()):
            brass.add(S.brass(midi(q), d, v * .7, r, "horn", .62, .014, off, scoop=12, held=.9 * long), t + .002, 1, (.35, -.4, .1)[k])
        bells.add(S.glockenspiel(midi(p) + 12, v, r, 1.1 if long else .12), t, 1, .25)
        bells.add(S.music_box(midi(p) + 12, v, r, seconds=1.1 if long else .12), t + .002, .8, -.25)
    for p, v in (("D7", .8), ("A6", .5)):                      # and a full stop
        bells.add(S.glockenspiel(midi(p), v, r, .8), .80, 1, .1)
    for t, v in ((0., .5), (.0667, .3), (.1333, .45), (.2, .3), (.2667, .6), (.3333, .45), (.4, 1.), (.8, .5)):
        drum.add(S.snare(r, v), t, 1, .1)
    drum.add(S.tin(r, .9, 12, .05), .80, .6, .5)
    low.add(S.heart(1., 1., r), .40)
    T.mix(brass.level(-20)).mix(bells.level(-20.5)).mix(drum.level(-30)).mix(low.level(-26))


@part("st_size", -17., "the number has reached a new size: five fifths on top of each other", ("hills", .40), BAR, False, 12.5)
def st_size(T, r, at):
    ground, brass, crowd, light = T.stem(), T.stem(), T.stem(), T.stem()
    ground.add(S.thump(hz("D1"), 1., r, 2.2, 1.9, .8), 0)
    for k, p in enumerate(("D2", "A2", "E3", "B3", "F#4")):    # D A E B F#: the whole scale, as tall as it gets
        t = .02 + .14 * k
        brass.add(S.brass(midi(p), 1.05 - .12 * k, (1., .75, .5, .42, .38)[k], r, "tuba" if k < 2 else "horn", .55, .34, 1.3, 6, 15), t, 1, (0, -.3, .35, -.5, .5)[k])
        for who in range(5 if k > 1 else 3):
            c = slow(ns(2.9 - t))
            u = np.arange(c) * HOP / SR
            e = np.clip(u / .45, 0, 1) ** 1.4 * np.clip((2.7 - t - u) / 1.5, 0, 1) ** 1.5
            f = hz(midi(p) + (12 if k < 2 else 0)) * 2 ** ((S.vibrato(c, r, 14, 5.1, .5, .8) + r.normal(0, 7)) / 1200)
            crowd.add(S.sing(f, e, "moa", np.interp(u, [0, .5, 1.2, 2.2], [.2, 1.2, 1.9, .5]), r, r.uniform(1.0, 1.25), .85), t + r.uniform(0, .05), 1, r.uniform(-.95, .95))
    light.add(S.glass(midi("A5"), 1.0, 1., r, .6, 1.3), .5, .12)
    light.add(S.bell(midi("D6"), 1., r, 2.2), .80, 1, .35)
    T.mix(ground.peak(-9)).mix(brass.level(-21)).mix(crowd.level(-21)).mix(light.level(-29))


@part("st_twist", -16., "are you a- ... the fourth note is an alarm clock. Then a hand", ("room", .22), 2 * BAR, False, 12.5)
def st_twist(T, r, at):
    box, clock_, hand, cloth = T.stem(), T.stem(), T.stem(), T.stem()
    for t, p in ((0., "F#5"), (.8, "E5"), (1.2, "D5")):
        box.add(S.music_box(midi(p), 1., r), t + .003)
    # The tooth for B is struck again and again, faster and faster, and turns into a clapper between two bells. A bar later it is over.
    end, t, gap, k, strikes = 4.8, 1.6, .34, 0, ([], [])
    while t < end - .02:
        ringing = np.clip((t - 1.9) / .9, 0, 1)
        if ringing < 1:
            box.add(S.music_box(midi("B5"), (1.15 - .5 * ringing) * (1 - ringing) ** .5, r, seconds=.9), t)
        strikes[k % 2].append((t, (.16 + .84 * ringing) * r.uniform(.85, 1.1)))
        t += gap * r.uniform(.96, 1.04)
        gap = max(.066, gap * .80)
        k += 1
    now = np.arange(T.n) / SR
    stop = np.interp(now, [0, end, end + .05, 2 * BAR], [1, 1, 0, 0])              # the hand damps the bells
    for f, hits, p in ((hz("B5") * .998, strikes[0], -.42), (hz("D6") * 1.002, strikes[1], .42)):
        x = S.gong(f, 2 * BAR, r, hits)
        clock_.add(x / np.abs(x).max() * stop, 0, 1, p)
    feet = S.noise(2 * BAR, r, 1200, 4200, 1) * stop * np.interp(now, [0, 2.0, 3.0], [0, 0, 1]) * (.5 + .5 * np.sin(TAU * 15 * now)) ** 2
    clock_.add(feet, 0, .022)                                  # its own feet rattle on the table
    clock_.eq((60, -60), (350, 0))
    hand.add(S.thump(hz("D1"), 1., r, 1.5, 2.6, .9), end - .004)
    hand.add(S.heart(.749, 1., r), end, .7)
    cloth.add(S.stroke(.75, r, 900, 260, .07, 1.), end - .03)
    cloth.add(S.stroke(.45, r, 420, 130, .06, 1.), end - .02)
    cloth.add(rustle(1.0, lambda u: 500 * np.exp(-u / .2), r, 500, 3000), end, .35, .1)
    T.mix(box.level(-20)).mix(clock_.level(-16.5)).mix(hand.peak(-4)).mix(cloth.level(-24))


@part("st_snooze", -20., "sinking back into the pillow", ("room", .30), BAR, False)
def st_snooze(T, r, at):
    box, bass, pillow, crowd = T.stem(), T.stem(), T.stem(), T.stem()
    t = .003
    for k, (p, gap) in enumerate((("B5", .28), ("A5", .34), ("F#5", .43), ("E5", .55), ("D5", 0))):      # the first answer, running down
        box.add(S.music_box(midi(p), 1.05 - .06 * k, r, .15 * k, 2.0), t, 1, .12 - .05 * k)
        t += gap
    breath_bass(bass, [("D2", "D2")], r)
    pillow.add(S.stroke(.5, r, 900, 350, .12, 1.), t - .06)
    crowd.add(S.felt_piano(midi("D3"), .9, r, 1.5), t, .8, -.1)
    crowd.add(S.felt_piano(midi("A3"), .7, r, 1.5), t + .03, .8, .1)
    for who in range(6):
        c = slow(ns(1.5))
        u = np.arange(c) * HOP / SR
        f = hz(("D4", "F#4", "A4")[who % 3]) * 2 ** ((r.normal(0, 8) - 60 * np.clip((u - .6) / .8, 0, 1) ** 2) / 1200)
        crowd.add(S.sing(f, np.sin(np.pi * np.clip(u / 1.45, 0, 1)) ** 1.3, "om", np.clip(u / .8, 0, 1), r, r.uniform(1.1, 1.3), 1.), t - .10 + r.uniform(0, .08), .12, (-.7, .7, 0, -.35, .35, .1)[who])
    T.mix(box.level(-21.5)).mix(breath_air(T.stem(), r, 0).level(-30)).mix(bass.level(-27)).mix(pillow.level(-33)).mix(crowd.level(-28))


@part("st_end", -17., "the last answer, and the last chord", ("room", .42), 2 * BAR, False, 12.5)
def st_end(T, r, at):
    box, piano, bass, crowd, bells, heart, band = (T.stem() for _ in range(7))
    for n, late in zip(read("D6:2 B5:1 A5:1 F#5:3 E5:1 | D5:8 "), (0, 0, .02, .05, .13, .22)):           # it takes its time at the end
        box.add(S.music_box(n.midi, n.vel * (1.2 if n.long == 8 else 1), r, seconds=3.2), n.at * Q + late + .003, 1, .06)
    home = 8 * Q + .22
    for k, (p, early) in enumerate((("F#4", .14), ("A4", .07))):
        box.add(S.music_box(midi(p), .8, r, seconds=2.9), home - early, .7, .2)
    for at_, chord, long in ((.004, "G2 D3 B3", 2.2), (4 * Q + .05, "A2 E3 B3 D4", 2.4), (home - .10, "D2 A2 D3 F#3 A3 D4", 2.95)):
        for k, p in enumerate(chord.split()):
            piano.add(S.felt_piano(midi(p), .8, r, long), at_ + .022 * k, 1, -.4 + .18 * k)
    breath_bass(bass, [("G1", "A1"), ("D2", "D2")], r)
    for who in range(16):
        line = (("D4", "D4", "D4"), ("B3", "A3", "A3"), ("F#4", "E4", "F#4"), ("B4", "A4", "A4"))[who % 4]
        c = slow(ns(6.2))
        u = np.arange(c) * HOP / SR
        m = [midi(p) for p in line]
        pitch = m[0] + (m[1] - m[0]) * (.5 + .5 * np.tanh((u - 1.6) / .05)) + (m[2] - m[1]) * (.5 + .5 * np.tanh((u - home) / .06))
        f = 440 * 2 ** ((pitch - 69) / 12 + (S.vibrato(c, r, 14, 5.2, .6, 1.) + r.normal(0, 7)) / 1200)
        e = np.interp(u, [0, .5, 2.6, home + .35, home + .9, 6.0], [0, .5, .6, 1., .8, 0]) ** 1.2
        crowd.add(S.sing(f, e, "mom", np.interp(u, [0, 1.2, home, home + .6, 5.4], [0, .5, .9, 1.0, 1.9]), r, r.uniform(1.05, 1.3), .9), r.uniform(0, .05), 1, r.uniform(-.9, .9))
    bells.add(S.bell(midi("D6"), .8, r, 2.6), home + .4 * 2, 1, -.4)
    bells.add(S.bell(midi("A6"), .5, r, 2.2), home + .4 * 3, 1, .4)
    heart.add(S.heart(1., 1., r), home)
    heart.add(S.heart(1.122, .5, r), home + .3)
    for p, v, s in (("D3", 1., 0), ("A3", .6, -.5), ("D4", .6, .5), ("F#4", .55, -.2), ("A4", .45, .25)):      # the band gets up for the last chord
        band.add(S.brass(midi(p), .7, v, r, "tuba" if p == "D3" else "horn", .5, .16, 2.1, 5, 12), home - .02, 1, s)
    T.mix(box.level(-19)).mix(piano.level(-24)).mix(bass.level(-26)).mix(crowd.level(-25)).mix(band.level(-25)).mix(bells.level(-29)).mix(heart.level(-30))
