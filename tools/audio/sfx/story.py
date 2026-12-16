"""The giant, its alarm clock, its quilt, its breakfast, and the night around it."""
import numpy as np

from .dsp import (NOTE, SR, TAU, at, body, china, cloth, clock, curve, fibres, glide, hill, hit, hp, lay, level, lp, norm, put, ring, rng, room, sec, shape, smooth, strike,
                  wander, warm, weight, white)
from .everyday import oi_mouth, oi_tilt
from .master import sound
from .voice import bend, sing

HUGE = .70                                                     # the size of its head: all resonances this much lower than in a grown-up


# ---------------------------------------------------------------- the giant's voice

def hum(f, loud, r, openness=0.0, slope=1.15, breath=.10):
    """Closed mouth: the sound leaves through the nose. `openness` (0..1, curve) lets the lips part a little."""
    o = openness
    mix = lambda a, b: a * (b / a) ** o * HUGE
    return sing(f, [(mix(310, 440), 95 + 40 * o), (mix(640, 840), 170), (mix(1150, 1250), 220), (mix(2150, 2300), 320)], loud, r, slope=slope, breath=breath,
                jitter=.007, shimmer=.07, top=3600, notch=(mix(900, 1600), 240, .75 * (1 - np.max(o))), hiss=(.5, .35))


def nose(dur, r, loud, centre=330):
    """Air through a nostril you could stand in."""
    return shape(white(sec(dur), r), lambda f, t: hill(f, centre * (.7 + .6 * at(loud, t)), 1.8, 2.4), 1024) * loud


def snort(dur, r, loud):
    """The same air with a whole head around it: two hollows colour it, which is the difference between a breath and a hiss."""
    hollow = lambda f, c, w: 1 / (1 + ((f - c) / w) ** 2)
    skull = lambda f: .22 + hollow(f, 215, 60) + .9 * hollow(f, 690, 130) + .45 * hollow(f, 1480, 240)
    return shape(white(sec(dur), r), lambda f, t: hill(f, 260 + 160 * at(loud, t), 1.6, 1.9) * skull(f), 1024) * loud


LAUGHS = (((0, .21, "A2", .80), (.225, .20, "B2", 1), (.445, .20, "A2", .85), (.665, .33, "F#2", .62)),      # (start, length, note, strength): hm hm hm hmmm
          ((0, .16, "E2", .50), (.175, .18, "F#2", .75), (.365, .19, "A2", 1), (.56, .18, "B2", .85), (.75, .25, "F#2", .5)),
          ((0, .37, "A2", .85), (.40, .18, "B2", 1), (.585, .18, "A2", .85), (.775, .225, "E2", .55)))


@sound("giggle", 1.0, -19, "the giant is ticklish: a huge, soft chuckle with the mouth closed, the belly and the quilt go with it", takes=3, fade=.10, track=(45, 220))
def giggle(name, k):
    r = rng(name)
    dur = 1.0
    n = sec(dur)
    f, tone, air_, push = np.full(n, NOTE["D2"]), np.zeros(n), np.zeros(n), np.zeros(n)
    for s, long_, nt, a in LAUGHS[k]:                          # a laugh is pushed out: first the air through the nose, then the voice, which sags before the next push
        i, u = sec(s), clock(long_) / long_
        m = min(len(u), n - i)
        soft = min(1, .2 / long_)                              # a long one starts as quickly as a short one
        rise, fall = .16 * soft, .46 * soft
        e = np.sin(np.clip((u - rise) / (fall - rise), 0, 1) * np.pi / 2) ** 2 * np.cos(np.clip((u - fall) / (1 - fall), 0, 1) * np.pi / 2) ** 1.6
        way = curve(long_, (0, -260), (fall * long_, 170), (.7 * long_, -60), (long_, -480)) * (1 + .15 * r.standard_normal())
        seg = NOTE[nt] * bend(way - np.sum(way * e ** 2) / np.sum(e ** 2))                    # it jumps about, but around its note
        f[i:i + m], f[i + m:] = seg[:m], seg[-1]
        tone[i:i + m] += a * e[:m]
        air_[i:i + m] += a * np.exp(-.5 * ((u - rise * .9) / np.where(u < rise * .9, .07 * soft, .13 * soft)) ** 2)[:m]
        push += put(dur, (s, a * weight(min(.2, dur - s), 92, 58, .030, .016, .02, .16, ((2, .7, .8), (3, .3, .6)))))
    f = np.exp(smooth(np.log(f), .012))
    lips = np.clip(.15 + .35 * smooth(tone, .03), 0, 1)
    voice = hum(f, smooth(tone, .008), r, lips, slope=.95, breath=.12)
    rest = .085 * curve(dur, (0, 0), (.03, 1), (.8, 1), (1, 0))                               # it never holds its breath
    quilt_ = cloth(dur, r, np.clip(.10 + .85 * smooth(air_, .03), 0, 1) * curve(dur, (0, .5), (.04, 1), (.8, 1), (1, 0)), centre=(190, 560), down=2.5, grain=.5, folds=.4, flop=22)
    x = level(hp(voice, 75), 1) + level(snort(dur, r, smooth(air_, .008) + rest), .42) + level(push, .34) + level(quilt_, .10)
    return lp(warm(x * .6, 1.0, .1), 3000, 1)


# What a mouth does: three resonances (Hz, grown-up), how loud the voice is, how much of it goes through the nose, how much air
SPEECH = {"f": (330, 1000, 2300, .05, 0, 1.0), "a": (760, 1120, 2450, 1.0, 0, 0), "I": (380, 1950, 2600, .86, 0, 0), "v": (270, 1000, 2250, .30, .2, .30), "m": (250, 880, 2150, .36, 1, 0),
          "o": (500, 760, 2400, 1.0, 0, 0), "n": (260, 1480, 2400, .36, 1, 0), "e": (460, 1600, 2450, .66, .2, 0), "s": (320, 1500, 2500, .02, 0, .75), ".": (320, 1250, 2350, 0, 0, 0)}

# "five more minutes", said by somebody who means it, in four moods: every sound with its seconds, and the tune of the sentence (when, which note)
MOODS = (("f.07 a.20 I.11 v.06 m.09 o.29 m.09 I.14 n.08 e.26 s.10", "0 E2  .18 A2  .40 F#2  .66 A2  .88 E2  1.06 F#2  1.28 D2  1.55 B1"),              # please
         ("f.06 a.14 I.09 v.05 m.11 o.48 m.09 I.12 n.07 e.22 s.09", "0 D2  .14 F#2  .34 E2  .62 B2  1.00 F#2  1.18 E2  1.36 D2  1.55 A1"),             # mooore
         ("f.06 a.12 I.08 v.04 m.08 o.20 m.10 I.35 n.09 e.30 s.10", "0 F#2  .13 B2  .30 A2  .46 B2  .64 F#2  .86 B2  1.08 A2  1.30 E2  1.55 D2"),      # miiinutes
         ("m.22 f.06 a.25 I.13 v.06 m.10 o.31 m.13 n.24", "0 D2  .14 E2  .28 D2  .48 F#2  .72 D2  1.04 E2  1.28 D2  1.55 A1"))                         # mm, five more mm...


def talk(text, dur):
    """What the mouth does while it says this: one curve per column of SPEECH, and the moment it stops. The lips are slow and the breath is slower: no sound has edges."""
    n = sec(dur)
    steps = [(w[0], float(w[1:])) for w in text.split()]
    edges = np.cumsum([0] + [d for _, d in steps])
    which = np.searchsorted(edges[1:], clock(dur), side="right")
    raw = np.array([SPEECH[c] for c, _ in steps] + [SPEECH["."]])[which]
    raw[which == len(steps), :3] = SPEECH[steps[-1][0]][:3]
    slow = lambda x, w: np.convolve(np.pad(x, sec(w), mode="edge"), np.hanning(2 * sec(w) + 1) / sec(w), mode="valid")[:n]
    return [slow(raw[:, j], w) for j, w in enumerate((.050, .055, .055, .062, .045, .030))], edges[-1]


@sound("mumble", 1.6, -19, "five more minutes, with a mouth full of pillow", takes=4, fade=.12, track=(45, 220))
def mumble(name, k):
    r = rng(name)
    dur = 1.6
    text, tune = MOODS[k]
    (f1, f2, f3, loud, nasal, hiss), end = talk(text, dur)
    when, notes = tune.split()[::2], tune.split()[1::2]
    f = curve(dur, *[(float(t), NOTE[n]) for t, n in zip(when, notes)], kind="exp") * bend(16 * wander(dur, 6, r))
    tired = curve(dur, (0, 1), (.35, 1), (.7 * end, .88), (end, .62), (dur, .5))              # it is falling asleep while it talks
    loud = loud * tired * (1 + .08 * wander(dur, 7, r))
    lazy = lambda x, rest, much: (rest + much * (x - rest)) * HUGE                            # a sleepy mouth goes only most of the way
    voice = sing(f, [(lazy(f1, 450, .94), 90 + 70 * nasal), (lazy(f2, 1250, .90), 130 + 110 * nasal), (lazy(f3, 2400, .8), 230), (3300 * HUGE, 380)], loud, r, slope=1.05, breath=.07,
                 jitter=.008, shimmer=.08, top=3600, hiss=(.5, .3), notch=(lazy(700 + 350 * (f2 > 1200), 800, 1), 260, .85 * nasal))
    creak = np.clip((clock(dur) - .72 * end) / (.2 * end), 0, 1) * .42                        # the last words come apart: every second beat of the voice is weaker
    voice *= 1 - creak * (.5 + .5 * np.cos(np.pi * np.cumsum(f) / SR))
    pillow = lambda x, hz: lp(body(x, [(225, .045, .45), (430, .035, .35)], .8), hz, 2)
    chest = lp(glide(f, [(1, 1, None), (2, .4, None)], loud), 200)
    puffs = snort(dur, r, smooth(hiss, .012) + .05 * smooth(loud, .05))
    sheet = cloth(dur, r, np.clip(.10 + .5 * smooth(loud, .05), 0, 1) * np.clip((end + .05 - clock(dur)) / .1, 0, 1), centre=(180, 520), down=2.4, grain=.5)
    return warm(level(hp(pillow(voice, 1050), 70), .6) + level(chest, .15) + level(pillow(puffs, 1500), .13) + level(sheet, .05), 1.0, .1)


@sound("snore_in", 1.6, -21, "one breath in: a soft rattle behind a very large nose, and a catch at the top", fade=.12)
def snore_in(name, k):
    r = rng(name)
    dur = 1.6
    n = sec(dur)
    v = curve(dur, (0, .22), (.28, .42), (.8, .84), (1.14, 1), (1.31, .78), (1.43, .07), (1.6, 0))
    ph = np.cumsum(curve(dur, (0, 17), (.5, 21), (1.15, 27), (1.6, 23)) * (1 + .07 * wander(dur, 6, r) + .05 * wander(dur, 24, r))) / SR
    u, which = ph % 1, ph.astype(int)
    size = (1 - .30 * (which % 2)) * r.lognormal(0, .16, which.max() + 1)[which]              # every second flap is weaker, and no two are the same
    flap = smooth(size * np.where(u < .2, np.sin(u / .2 * np.pi / 2) ** 2, np.exp(-(u - .2) / .27)), .004)                                  # the soft palate opens quickly and closes slowly
    thump = np.diff(flap, prepend=flap[0])                                                    # what the throat hears of it
    throat_ = sum(g * body(thump, [(hz, t60, 1)], 0) / hz for hz, t60, g in ((165, .075, 120), (318, .060, 260), (560, .045, 230), (940, .030, 90)))
    rush = .15 + .90 * flap                                    # between two flaps the air goes on
    deep = 1 + .25 * v                                         # the throat narrows as the breath goes in
    hollow = lambda f, c, w: 1 / (1 + ((f - c) / w) ** 2)
    nose_ = shape(white(n, r), lambda f, t: hill(f, 330 + 330 * at(v, t), 1.7, 2.2) * (.25 + hollow(f, 300 * at(deep, t), 85) + .9 * hollow(f, 760 * at(deep, t), 160)
                                                                                       + .4 * hollow(f, 1560 * at(deep, t), 260)), 512) * rush
    pillow = cloth(dur, r, np.clip(.15 + .6 * v, 0, 1) * np.clip((1.5 - clock(dur)) / .1, 0, 1), centre=(170, 420), down=2.4, grain=.5, folds=.5, flop=9)
    catch = put(dur, (1.415, strike(ring(.16, [(150, 1, .08), (262, .8, .06), (470, .35, .035)]), .005)))
    return lay(level(hp(throat_, 90) * v, 1), level(nose_ * v, .95), level(pillow, .09), level(hp(catch, 70), .30))


@sound("snore_out", 1.6, -22, "and out again: puh, a long warm draught with a hum in it, and a very small whistle somewhere in a very large nose", fade=.25)
def snore_out(name, k):
    r = rng(name)
    dur = 1.6
    v = curve(dur, (0, .35), (.045, 1), (.15, .62), (.42, .88), (.95, .50), (1.6, 0))
    ph = np.cumsum(curve(dur, (0, 25), (.22, 17), (.7, 12), (1.6, 10)) * (1 + .08 * wander(dur, 9, r))) / SR
    lips = 1 - curve(dur, (0, .85), (.25, .6), (.6, .12), (.9, 0), (1.6, 0)) * np.maximum(np.cos(TAU * ph), 0) ** 1.5                        # they flutter at first: puh-huh-hoo
    round_ = curve(dur, (0, 0), (.12, .2), (.6, .85), (1.6, 1))                               # the mouth goes from uh to oo while the air runs out
    way = lambda c, d, s: at(c * (d / c) ** round_, s)
    hollow = lambda f, c, w: 1 / (1 + ((f - c) / w) ** 2)
    blow = shape(white(sec(dur), r), lambda f, s: hill(f, 210 + 270 * at(v, s), 1.6, 2.4) * (.13 + hollow(f, way(430, 235, s), 75) + .8 * hollow(f, way(900, 560, s), 125)
                                                                                             + .30 * hollow(f, way(1750, 1500, s), 220)), 1024) * v * lips
    f = curve(dur, (0, NOTE["F#2"]), (.16, NOTE["E2"]), (.5, NOTE["D2"]), (1.6, NOTE["D2"]), kind="exp")
    tone = hum(f, curve(dur, (0, .2), (.12, .8), (.4, 1), (.9, .6), (1.4, .1), (1.6, 0)), r, .25, slope=1.2, breath=.2)
    puh = put(dur, (0, strike(ring(.14, [(98, 1, .10), (185, .8, .07), (340, .4, .045)]), .007)))
    hz = NOTE["A5"] * bend(curve(dur, (0, 120), (.45, 60), (.75, 0), (1.15, -70), (1.6, -420)) + 22 * wander(dur, 7, r))
    peep = shape(white(sec(dur), r), lambda f, s: np.exp(-.5 * ((f - at(hz, s)) / 13) ** 2), 4096)
    peep *= curve(dur, (0, 0), (.42, 0), (.70, .9), (.86, .45), (1.02, 1), (1.30, .25), (1.5, 0), (1.6, 0)) / np.sqrt(np.mean(peep ** 2))
    return lay(level(blow, 1), level(tone, .50), level(puh, .55), level(peep, .12))


# ---------------------------------------------------------------- the moon is an alarm clock

@sound("ring", 3.2, -15, "an old alarm clock with two bells: hammered fifteen times a second for 2.7 s, then it takes a breath; can be looped, a bar long", fade=.10)
def ring_(name, k):
    r = rng(name)
    n, hits, rate = sec(3.2), 40, 15
    tail = clock(1.6)

    def bell(f, seed):                                         # a small steel cup: hum, prime (two that beat), and the clank that dies at once
        q = rng(name + seed)
        m = [(.5, .30, 1.0), (1, 1, .75), (1.0035, .45, .70), (1.51, .30, .28), (2.03, .34, .24), (2.74, .24, .12), (3.83, .08, .06)]
        return lambda: sum(a * q.uniform(.85, 1.15) * 10 ** (-3 * tail / d) * np.sin(TAU * f * p * tail + q.uniform(-.6, .6)) for p, a, d in m)

    left, right = bell(NOTE["D6"], "left"), bell(NOTE["F#6"], "right")
    case = hp(strike(ring(.12, [(318, 1, .07), (524, .8, .06), (765, .6, .05), (1120, .35, .03)]), .0012), 200)                  # the tin body under the bells
    x = np.zeros((2, n))
    for j in range(hits):
        side = j % 2
        a = 1 + .10 * r.standard_normal()
        i = max(0, sec((j + .035 * r.standard_normal()) / rate))
        tone = (right if side else left)() * np.sin(np.clip(tail / .0012, 0, 1) * np.pi / 2) ** 2 * a
        for c in (0, 1):
            g, d = (1.0, 0) if c == side else (.45, .0001)     # the far ear hears it softer and a hair later (more would cancel in mono)
            x[c] += put(3.2, (i / SR + d, g * tone), (i / SR + d, .60 * a * case))
    t = clock(3.2)
    rest = 10 ** (-1.7 * np.maximum(t - (hits - .6) / rate, 0) / .55)                         # the hammer comes to rest on the bells
    whirr = shape(white(n, r), lambda f, s_: hill(f, 430, 2, 2.2), 1024) * (1 + .5 * np.cos(TAU * rate * t)) * np.clip((hits / rate - t) / .03, 0, 1)   # the spring, once per blow
    return (x / np.sqrt(np.mean(x ** 2)) + .07 * whirr / np.sqrt(np.mean(whirr ** 2))) * rest


# ---------------------------------------------------------------- enormous cloth

@sound("hand", 2.4, -15.5, "a colossal hand comes down on the countryside: half a second of pushed air, the palm at .5 s, four fingers, the quilt, then the trees",
       fade=.5, track=(25, 200))
def hand(name, k):
    r = rng(name)
    dur, down = 2.4, .5                                        # the scene lets it fall for exactly this long
    rest = dur - down
    t = clock(dur)
    near = np.clip(t / down, 0, 1) ** 2.6                      # the same curve the picture falls on
    wind_ = shape(white(len(t), r), lambda f, s: hill(f, 95 * 4.6 ** at(near, s), 1.6, 2.3), 1024) * (.07 + .93 * near) * np.clip((down - .004 - t) / .022, 0, 1)
    sleeve = cloth(.25, r, curve(.25, (0, .8), (.02, 1), (.09, .3), (.25, 0)), centre=(300, 800), down=2.5, grain=.5)
    fingers = ((.150, .50, "B1"), (.222, .60, "A1"), (.288, .55, "D2"), (.372, .42, "E2"))    # (when, how hard, where it comes to rest)
    # nobody has a speaker for 37 Hz: the overtones carry it
    octaves = ((2, 1.1, .80, np.pi), (3, .85, .75, np.pi), (4, .70, .70, 1), (5, .56, .64, 0), (6, .46, .58, 0), (7, .36, .52, 2), (8, .30, .46, 1), (10, .18, .36, 3), (12, .10, .3, 2))
    palm = weight(rest, 104, NOTE["D1"] * 1.03, .055, .010, .09, .85, octaves, .10)
    few = ((2, .7, .7, np.pi), (3, .45, .55, np.pi), (4, .25, .4, 1), (6, .12, .3, 0))
    low = put(rest, (0, palm), *[(s, a * weight(.8, 2.4 * NOTE[n], NOTE[n], .030, .008, .02, .38, few, .2)) for s, a, n in fingers])
    ground = ring(rest, [(NOTE["D2"], .8, .70), (110, 1, .55), (NOTE["D3"], .9, .42), (187, .8, .32), (246, .6, .24), (368, .4, .17), (490, .22, .11)])
    ground = strike(ground + put(rest, *[(s, a * ring(.6, [(2 * NOTE[n], .9, .3), (3 * NOTE[n], 1, .22), (4.6 * NOTE[n], .7, .16), (6.9 * NOTE[n], .4, .1)])) for s, a, n in fingers]), .009)
    deep = warm(level(low, .31) + level(hp(ground, 80), .34), 2.8, .15)
    v = curve(rest, (0, .5), (.03, 1), (.15, .6), (.35, .78), (.75, .36), (1.3, .10), (rest, 0))
    wave_ = cloth(rest, r, v, centre=(120, 430), up=1.5, down=2.0, grain=.3, folds=.4, flop=8)                                               # it runs out through the quilt
    feathers = curve(rest, (0, .5), (.020, 1), (.10, .74), (.28, .50), (.55, .20), (.9, 0), (rest, 0))                                      # all of them at once
    whoomp = cloth(rest, r, feathers, centre=(170, 480), up=1.6, down=2.2, grain=.25, folds=.3, flop=15)
    w = curve(dur, (0, 0), (.25, .05), (.48, .30), (.56, .16), (.90, .85), (1.07, 1), (1.42, .55), (1.95, .16), (dur, 0))                    # the trees feel it coming
    sway = .5 + .5 * np.sin(TAU * np.cumsum(curve(dur, (0, 7.5), (dur, 4))) / SR - 1)
    rustle = cloth(dur, r, np.clip(w * (.35 + .65 * sway), 0, 1), centre=(700, 1500), up=1.8, down=2.5, grain=.75, rate=(500, 5000), top=3800, wild=.55, folds=.4, flop=26)
    knocks, s = np.zeros(len(t)), down + .16
    while s < 2.2:                                             # branches against branches
        j = sec(s)
        f = np.exp(r.uniform(np.log(420), np.log(1150)))
        knocks += put(dur, (s, w[j] * (.2 + .8 * sway[j]) * r.lognormal(-.2, .4) * strike(ring(.06, [(f, 1, .035), (f * 2.4, .4, .018), (f * 4.1, .12, .01)]), .0009)))
        s += r.exponential(.030) + .012
    blow = (level(lp(deep, 1100, 1), 1) + level(wave_, .36) + level(whoomp, .46)) * np.sin(np.clip(clock(rest) / .004, 0, 1) * np.pi / 2) ** 2
    x = put(dur, (down, blow)) + level(wind_, .30) + np.pad(level(sleeve, .075), (0, len(t) - sec(.25))) + level(rustle, .17) + level(knocks, .18)
    return warm(x / np.max(np.abs(x)), 2.1)


def flap(hz, r, rise=.07, hold=.10, tail=.26):
    """A sheet fills with air and goes taut: fwup. One short push, nothing that rings, or it would be a drum. The beat comes `rise` seconds after the start."""
    dur = rise + tail
    t = clock(dur)
    push = put(dur, (rise - .014, weight(tail + .014, hz * 1.3, hz, .03, .020, .006, hold, ((2, .65, .7), (3, .35, .5)))))
    v = smooth(curve(dur, (0, 0), (rise * .5, .24), (rise, 1), (rise + .03, .62), (rise + .5 * tail, .22), (dur, 0)), rise * .7)
    flutter = 1 - .55 * np.clip((t - rise) / .03, 0, 1) * np.maximum(np.cos(TAU * np.cumsum(curve(dur, (0, 40), (dur, 22))) / SR), 0)
    return level(push, .62) + level(cloth(dur, r, v, centre=(hz * 1.8, hz * 6.5), up=1.5, down=2.2, grain=.3, folds=.2) * flutter, 1)


def pan(x, where):
    """Mono onto the stage: where = -1 (left) .. 1 (right) per sample, constant power."""
    a = (np.clip(where, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)])


@sound("quilt", 3.2, -18, "a quilt the size of a county is pulled over everything, from left to right, fold after fold", fade=.5)
def quilt(name, k):
    r = rng(name)
    dur = 3.2
    t = clock(dur)
    way = curve(dur, (0, -.75), (.5, -.55), (1.5, .30), (2.3, .7), (3.2, .35))
    big = curve(dur, (0, .20), (.18, .5), (.7, .82), (1.45, 1), (2.1, .62), (2.5, .30), (3.2, 0))
    dark = curve(dur, (0, 1.0), (1.2, 1.15), (1.9, .62), (2.5, .30), (3.2, .22))              # once it is overhead, everything outside goes dull
    out = np.zeros((2, sec(dur)))
    for j, (c, a, spread) in enumerate(((120, 1.0, .15), (260, .75, -.2), (520, .42, .35), (950, .17, -.4))):
        folds = 1 + .38 * wander(dur, (2.2, 3.5, 6, 11)[j], r)
        x = .65 * white(len(t), r) + .5 * fibres(len(t), r, 2500, .6)
        band = shape(x, lambda f, s: hill(f, c * at(dark, s) ** .9, 2, 2.4), 1024)
        out += pan(norm(band, 1) * a * big * np.clip(folds, .15, 2), way + spread * np.sin(TAU * .4 * t + j))
    flaps, beat = np.zeros((2, sec(dur))), np.full(sec(dur), .12)
    for s, a, f, p in ((.26, .55, "E2", -.65), (.66, .85, "D2", -.35), (1.07, 1.0, "D2", 0), (1.49, .9, "B1", .35), (1.93, .5, "A1", .55)):      # five great folds
        flaps += pan(put(dur, (s - .17, a * flap(NOTE[f], r, .17, .17, .34))), np.full(sec(dur), p))
        beat += .9 * a * np.exp(-.5 * ((t - s) / np.where(t < s, .10, .075)) ** 2)
    rub = cloth(dur, r, np.clip(beat * big * 1.1, 0, 1), centre=(420, 1250), up=1.7, down=2.5, grain=.85, rate=(300, 3800), top=3600, wild=.8, folds=.45, flop=17)
    hem = put(dur, (2.42, strike(ring(.75, [(73.4, 1, .5), (110, .8, .4), (165, .6, .3), (220, .4, .2), (330, .2, .12)]), .016)))
    sigh = shape(white(len(t), r), lambda f, s: hill(f, 210, 2, 2.6), 1024) * curve(dur, (0, 0), (2.35, 0), (2.55, 1), (3.2, 0))
    x = (.80 * out / np.max(np.abs(out)) + .95 * flaps / np.max(np.abs(flaps)) + .30 * pan(norm(rub), way) + .42 * pan(norm(hem), np.full(sec(dur), .1))
         + .12 * pan(norm(sigh), .3 * np.sin(TAU * .7 * t)))
    return warm(x, .8)


@sound("tent", 1.2, -20, "the quilt is lifted by thousands of tiny people: hup, stretch, flap", fade=.2)
def tent(name, k):
    r = rng(name)
    dur = 1.2
    n = sec(dur)
    crowd = np.zeros(n)
    for j in range(34):                                        # a crowd in one breath: "hoi!"
        q = rng(f"{name} voice {j}")
        f = NOTE[q.choice(["D4", "F#4", "A4", "D5", "F#5", "A5"], p=[.14, .2, .24, .2, .14, .08])] * bend(q.normal(0, 14))
        m = q.uniform(.20, .30)
        i = curve(m, (0, -.1), (.04, 0), (m * .4, .1), (m * .72, .9), (m, 1))
        v = sing(f * bend(curve(m, (0, -350), (.05, -40), (.08, 0), (m * .7, 0), (m, -120))), oi_mouth(i, f), curve(m, (0, 0), (.018, 1), (m * .5, .8), (m, 0)), q,
                 slope=oi_tilt(i, f, -18), breath=.14, jitter=.003, shimmer=.04, top=5500)
        crowd += put(dur, (.10 * q.random() ** 2, v * q.uniform(.4, 1)))
    grab = cloth(.12, r, curve(.12, (0, .7), (.010, 1), (.04, .3), (.12, 0)), centre=(230, 700), down=2.6, grain=.4)                         # a thousand small hands take hold
    pull = curve(dur, (0, .12), (.12, .30), (.36, 1), (.45, .25), (.52, 0), (1.2, 0))
    ph = np.cumsum(curve(dur, (0, 46), (.42, 112), (1.2, 112)) * (1 + .10 * wander(dur, 24, r))) / SR
    grip = np.diff(np.floor(ph), prepend=0) * (1 + .3 * r.standard_normal(n))                # seams creaking under the pull
    creak = body(strike(hp(grip, 120), .0016), [(330, .03, .9), (560, .025, .8), (890, .02, .5)], .2) * pull
    strain = cloth(dur, r, pull, centre=(240, 700), down=2.5, grain=.6, rate=(900, 5000), folds=.4)
    flaps = np.zeros(n)
    for s, a, f, u in ((.45, 1, "E2", .09), (.68, .52, "F#2", .07), (.86, .28, "A2", .055), (1.0, .13, "B2", .045)):
        flaps += put(dur, (s - u, a * flap(NOTE[f], r, u, .12, .28)))
    return lay(level(flaps, 1), level(crowd, .50), level(strain, .26), level(creak, .14), level(grab, .40))


# ---------------------------------------------------------------- the book and the breakfast

@sound("page", .4, -27, "a page of a story book is turned", fade=.06)
def page(name, k):
    r = rng(name)
    dur = .4
    lift = cloth(dur, r, curve(dur, (0, .4), (.04, .75), (.10, .35), (.15, .1), (.4, 0)), centre=(850, 1450), up=1.5, down=2.5, grain=.85, rate=(500, 4000), top=4600, wild=.8)
    v = curve(dur, (0, 0), (.08, .1), (.20, 1), (.275, .6), (.30, 0), (.4, 0))
    swing = cloth(dur, r, v, centre=(300, 900), up=1.4, down=2.3, grain=.5, top=4600, folds=.35)
    flutter = 1 - .5 * np.maximum(np.cos(TAU * np.cumsum(curve(dur, (0, 24), (.28, 48), (.4, 48))) / SR), 0)
    pat = put(dur, (.288, strike(ring(dur - .288, [(215, 1, .06), (345, .9, .05), (590, .6, .035), (960, .35, .02), (1500, .12, .012)]), .0022)))
    return lay(level(lift, .55), level(swing * flutter, 1), level(pat, .48))


@sound("toast", .4, -25, "toast landing on a plate, with two little bounces", fade=.10, notes=())
def toast(name, k):
    r = rng(name)
    dur = .4
    def crust(n):
        x = hp(strike(ring(n, [(290, .7, .04), (470, 1, .034), (760, .8, .026), (1180, .5, .017), (1850, .2, .009)]), .0018), 180)
        return norm(x) + .30 * norm(lp(hp(fibres(sec(n), r, 2500, 1.0), 500), 2600) * hit(n, .002, .05))
    plate = lambda n, where: china(n, NOTE["F#5"], where, .9, .34) + ring(n, [(NOTE["D6"], .42, .24), (NOTE["A6"] * 1.01, .16, .12)])      # flatter than a cup, so there is more in between
    x = put(dur, (0, crust(.12)), (.108, .55 * crust(.10)), (.172, .28 * crust(.08)))
    y = put(dur, (.001, strike(plate(dur - .001, .30), .0005)), (.109, .6 * strike(plate(dur - .109, .45), .0006)), (.173, .3 * strike(plate(dur - .173, .20), .0007)))
    crumbs = np.zeros(sec(dur))
    for j in range(9):
        s = .05 + .25 * r.random()
        crumbs += put(dur, (s, (1 - 2.6 * s) * r.uniform(.3, 1) * strike(ring(.02, [(r.uniform(1100, 2300), 1, .010), (r.uniform(2400, 3200), .3, .005)]), .0005)))
    return warm(norm(lay(level(x, 1), level(y * hit(dur, .001, 99), .42), level(crumbs, .06))), 1.5)


@sound("spoon", .4, -27, "a spoon on a cup, ting ting", fade=.12, notes=((NOTE["A5"], .16, .36),))
def spoon(name, k):
    r = rng(name)
    dur = .4
    f = NOTE["A5"]

    def ting(n, where, hard):                                  # the bowl, the spoon between two fingers, and the table under the cup
        spoon_ = strike(ring(n, [(1480, .8, .035), (2350, .4, .020), (3960, .12, .010)]), .0006)
        table = strike(ring(n, [(NOTE["D4"], .6, .05), (NOTE["A4"], 1, .04), (690, .7, .03)]), .0015)
        touch = lp(hp(white(sec(n), r), 700), 2600, 3) * hit(n, .0008, .008)
        return norm(strike(china(n, f, where, hard), .00035)) + .15 * norm(spoon_) + .22 * norm(table) + .05 * norm(touch)

    x = put(dur, (0, .66 * ting(dur, .12, .85)), (.128, ting(dur - .128, .30, 1.0)))            # ting, and TING a little further round the rim
    return room(x * hit(dur, .0010, 99), r, .09, .12, 3200, near=.002)


@sound("sheep", .5, -23, "a knitted sheep says meh", fade=.08, track=(120, 600))
def sheep(name, k):
    r = rng(name)
    dur = .5
    f = curve(dur, (0, 247), (.06, 268), (.12, 302), (.26, 291), (.42, 247), (.5, 220), kind="exp")
    shake = curve(dur, (0, 0), (.09, .1), (.16, 1), (.5, .8)) * np.sin(TAU * np.cumsum(curve(dur, (0, 10.5), (.5, 8.2))) / SR)
    f = f * bend(70 * shake)
    o = curve(dur, (0, 0), (.065, 0), (.125, 1), (.36, .9), (.5, .35))                       # m - eh
    mix = lambda a, b: a * (b / a) ** o
    mouth = [(mix(270, 660), 130), (mix(1000, 1750), mix(260, 150)), (mix(2100, 2550), 300), (3600, 600)]
    loud = curve(dur, (0, 0), (.02, .42), (.07, .45), (.12, 1), (.30, .8), (.44, .25), (.5, 0)) * (1 - .62 * (.5 - .5 * shake))
    x = sing(f, mouth, loud, r, slope=.75, breath=.10, jitter=.008, shimmer=.08, top=5200, even=.8)
    wool = cloth(dur, r, loud * .9, centre=(260, 700), down=2.5, grain=.6)
    return lp(level(x, 1), 3000, 1) + level(wool, .07)


# ---------------------------------------------------------------- the night

GUSTS = ((2.2, 1.0, .75, 1.25, -.8, .5), (6.5, .50, .65, .95, .5, -.1), (9.9, .80, .95, 1.05, .7, -.7))      # (strongest at, how strong, coming, going, from, to)


@sound("wind", 12.8, -24.5, "night air: three gusts in four bars, each one crosses the stage, opens, finds a gap to hum in and lies down again; the band plays it at 12 to 50 %",
       loop=True)
def wind(name, k):
    r = rng(name)
    dur = 12.8
    n, edge = sec(dur), sec(.2)
    far = lambda p: (clock(dur) - p + dur / 2) % dur - dur / 2                               # time is a ring, so the last gust leaves through the beginning
    each = [a * np.exp(-.5 * (far(p) / np.where(far(p) < 0, up, down)) ** 2) for p, a, up, down, _, _ in GUSTS]
    g = np.clip(sum(each) * (1 + .16 * wander(dur, 0, r, cycles=31) + .10 * wander(dur, 0, r, cycles=83)), 0, 1.25)
    side = sum(e * (x0 + (x1 - x0) * np.clip(.5 + far(p) / 4, 0, 1)) for e, (p, _, _, _, x0, x1) in zip(each, GUSTS)) / (sum(each) + .15)
    round_ = lambda x: np.concatenate([x[-edge:], x, x[:edge]])
    blown = round_(g)

    def blow(x, spectrum, size):                               # filter on the ring: spectrum(f, how hard it blows)
        return shape(round_(x), lambda f, s: spectrum(f, at(blown, s)), size)[edge:-edge]

    air_ = lambda x: blow(x, lambda f, v: hill(f, 150 * 2.5 ** v, 1.7, 2.3 - .25 * v), 2048)  # blowing harder is not only louder, it is brighter
    both = air_(white(n, r))
    left, right = pan(both, .75 * side)
    out = np.stack([left + .55 * air_(white(n, r)), right + .55 * air_(white(n, r))])
    out *= (.30 + .70 * g) / np.sqrt(np.mean(out ** 2))
    gap = blow(white(n, r), lambda f, v: sum(a * np.exp(-.5 * ((f - hz * bend(-190 * (1 - np.minimum(v, 1)))) / 11) ** 2)
                                             for hz, a in ((NOTE["A4"], 1), (NOTE["D5"], .55), (NOTE["E5"], .18))), 4096)                       # a hedge with a hole in it, humming in key
    gap *= np.clip(g, 0, 1) ** 2.2 / np.sqrt(np.mean(gap ** 2))
    leaves = blow(.5 * white(n, r) + fibres(n, r, 900 + 4000 * np.clip(g, 0, 1) ** 2, .5), lambda f, v: hill(f, 1050 + 450 * v, 2.2, 3.0), 512)
    leaves *= np.roll(np.clip(g, 0, 1), sec(.22)) ** 2 * np.clip(1 + .45 * wander(dur, 0, r, cycles=115), .1, 2.2) / np.sqrt(np.mean(leaves ** 2))      # they answer a little later
    return out + pan(.62 * gap, -.5 * side) + pan(.15 * leaves, np.clip(1.2 * side, -1, 1))
