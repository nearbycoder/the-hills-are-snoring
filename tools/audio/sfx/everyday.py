"""The four sounds everybody hears ten thousand times: jump, land, pay and oi. Soft attack, short, nothing between 2 and 5 kHz that stands out."""
import numpy as np

from .dsp import BOX, NOTE, approach, body, cloth, clock, curve, glide, hit, hp, lay, level, lp, norm, put, ring, rng, room, sec, strike, string, tape, wander, warm, weight, white
from .master import sound
from .voice import bend, sing, throat, vibrato

# ---------------------------------------------------------------- up and down: the hop ends on A, the landing is at home on D

JUMPS = (("D5", "A5", .060, 1.0, .27, .46), ("E5", "A5", .068, .86, .36, .50), ("E5", "B5", .055, 1.1, .33, .36))      # from, to, seconds on the way, puff, where it is plucked, how bright


@sound("jump", .15, -28, "a soft cloth hop with a tiny rising pluck that ends on A (once on B): first the cotton, then the string climbs out of it", takes=3, fade=.04, track=(540, 1300))
def jump(name, k):
    r = rng(name)
    dur = .15
    a, b, way, size, pick, bright = JUMPS[k]
    f = curve(dur, (0, NOTE[a]), (.014, NOTE[a] * 1.015), (way, NOTE[b]), (dur, NOTE[b]), kind="exp")
    shut = curve(dur, (0, 0), (.007, .30), (.016, 1), (.032, .90), (way, .72), (way + .028, .34), (.115, .12), (.15, 0))                        # plucked a moment after the push
    soft = glide(f, [(1, 1, None), (2, .24, .28), (3, .09, .14)], shut)
    gut = tape(string(.2, NOTE[b], .5, r, bright, pick, .03), f / NOTE[b]) * shut             # a real string, pulled up while it rings
    pluck = body(.35 * norm(soft) + norm(gut), [(h, d, .4 * g) for h, d, g in BOX])
    v = curve(dur, (0, .5), (.009, 1), (.026, .66), (.052, .34), (.10, .14), (.15, 0))
    puff = cloth(dur, r, v, centre=(330, 900 * size), up=1.9, down=2.8, grain=.45, folds=.25, flop=70)
    push = glide(approach(dur, 150, 225, .025), [(1, 1, .10), (2, .35, .07)], hit(dur, .004, .16))
    return lay(level(pluck, .9), level(puff, .60), level(push, .36))


LANDS = ((1.0, 0, 0, 640, .09), (.93, .015, .62, 520, .12), (1.09, .010, .38, 800, .07))        # size of the foot, when and how hard the other one follows, how bright and how long the cloth


@sound("land", .12, -27, "a light felt thump, at home on D: flat, heel and toe, or on the toes", takes=3, fade=.03, track=(120, 290))
def land(name, k):
    r = rng(name)
    dur = .12
    m, late, second, bright, long_ = LANDS[k]

    def foot(n, m):
        low = weight(n, 270 * m, NOTE["D3"], .011, .0045, .004, .11, ((2, .80, .9, np.pi), (3, .50, .7, np.pi), (4, .22, .45, 1)), 0)
        felt = hp(strike(ring(n, [(NOTE["D3"], .4, .10), (222 * m, .8, .085), (331 * m, 1, .068), (488 * m, .9, .050), (735 * m, .42, .034)]), .0036), 110)
        return lay(level(low, .70), level(felt, 1))

    feet = foot(dur, m) + (second * put(dur, (late, foot(dur - late, 1.07 * m))) if second else 0)
    pad = cloth(dur, r, curve(dur, (0, .6), (.008, 1), (.035, .4), (.12, 0)), centre=(300 * m, bright), down=2.6, grain=.4) * hit(dur, .004, long_)
    return -warm(norm(lay(level(feet, 1.2), level(pad, .50))), 1.7)                            # upside down: the game plays it on top of the thud, and this way round the peaks do not add up


# ---------------------------------------------------------------- the crowd: every Reflex that comes home is one note, up to nine a second

PAY = ("D5", "E5", "F#5", "A5", "B5", "D6")
HALO = ("A5", "B5", "D6", "D6", "E6", "A6")                    # the tine of the same instrument that answers, very faintly


@sound("pay", .2, -31, "a Reflex coming home: one tiny kalimba note, the little sister of the one in the band", takes=6, fade=.07, notes=lambda k: ((NOTE[PAY[k]], .012, .15),),
       track=(400, 1500))
def pay(name, k):
    r = rng(name)
    dur = .2
    f = NOTE[PAY[k]]
    mild = (NOTE["D5"] / f) ** .85                             # short tines have quieter overtones
    settle = f * (1 + .011 * np.exp(-clock(dur) / .014))       # a tine pushed aside is a little sharp until it lets go
    tine = glide(settle, [(1, 1, .30), (2, .40 * mild, .24), (3, .16 * mild ** 1.5, .12), (4, .05 * mild ** 2, .07), (.5, .15, .17)], hit(dur, .0075, 99))      # the last one is the box
    tick = ring(dur, [(2.71 * f, .20 * mild, .035), (5.42 * f, .16 * mild, .045), (5.95 * f, .08 * mild, .03)], attack=.0017)      # steel: gone before the note is there
    far = ring(dur, [(NOTE[HALO[k]], .035, .30)], attack=.045)
    thumb = lp(hp(white(sec(dur), r), 300), 1500) * hit(dur, .003, .024)
    wood = ring(dur, [(NOTE["A3"], 1, .075), (NOTE["D4"] * 1.01, .8, .06), (NOTE["A4"] * 1.02, .6, .04), (655, .3, .03)], attack=.004)
    return room(lay(level(tine + tick + far, 1), level(thumb, .12), level(wood, .30)), r, .12, .16, 2000)


OI = ("D4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5")
O_TO_I = ((0, -.10), (.030, 0), (.074, .05), (.132, .92), (.165, 1), (.22, 1))        # when the mouth goes from o to i


def head(f):
    """The higher they sing, the smaller they are: every resonance this much above a grown-up's. Eight notes, eight people (1.16 to 1.46)."""
    return 1.16 * (f / NOTE["D4"]) ** .21


def oi_mouth(i, f):
    """Formants on the way from o (i = 0) to i (i = 1), for a voice on the note f. Between two harmonics a resonance is wasted, and high notes have few harmonics,
    so tiny singers do what big ones do: they shape the mouth until a harmonic rings."""
    s = head(f)
    rung = lambda hz, up: f * np.floor(hz / f + up) if f > 480 else hz
    o = (max(585 * s, 1.03 * f), np.clip(2 * f, 900 * s, 1180 * s), 2500 * s)
    e = (310 * s, rung(2130 * s, .42), rung(2760 * s, .35))
    mix = lambda a, b: a * (b / a) ** i
    return [(mix(o[0], e[0]), mix(150, 120)), (mix(o[1], e[1]), mix(170, 330)), (mix(o[2], e[2]), mix(420, 480)), (3700 * s, 800)]


def oi_tilt(i, f, shine=-14.5, open_=-4.0):
    """Slope of the source, so that every note gets the same colour: in the i the second formant lies `shine` dB under the fundamental,
    in the o the second harmonic lies at most `open_` dB under it (a fundamental on its own is a whistle, not an o)."""
    db = lambda a, b, m: 20 * np.log10(throat(a, m) / throat(b, m))
    o, e = oi_mouth(0.0, f), oi_mouth(1.0, f)
    in_i = (db(e[1][0], f, e) - shine) / (20 * np.log10(e[1][0] / f))
    in_o = np.clip((db(2 * f, f, o) - open_) / 6.02, .4, in_i)
    return in_o + (in_i - in_o) * np.clip(i, 0, 1)


@sound("oi", .22, -29, "Oi itself: a tiny round creature singing its own name, every note by somebody else", takes=8, fade=.045, notes=lambda k: ((NOTE[OI[k]], .07, .2),),
       track=(200, 1200))
def oi(name, k):
    r = rng(name)
    dur = .22
    f = NOTE[OI[k]]
    loud = curve(dur, (0, 0), (.012, .72), (.040, 1), (.10, .97), (.150, .80), (.185, .42), (.205, .12), (.22, 0))
    wave = vibrato(dur, 6.6, 16, r, start=.055, grow=.05) + 3 * wander(dur, 14, r)
    held = loud ** 2 * (clock(dur) > .07)
    wave -= np.sum(wave * held) / held.sum()                   # wobble as you like, but around the note
    scoop = curve(dur, (0, -300), (.022, -190), (.048, -45), (.068, 0), (.22, 0))
    i = curve(dur, *O_TO_I)
    air = curve(dur, (0, .16), (.03, .07), (.12, .05), (.22, .13))                            # a breath in front, a breath behind
    return room(sing(f * bend(scoop + wave), oi_mouth(i, f), loud, r, slope=oi_tilt(i, f), breath=air, jitter=.0015, shimmer=.03), r, .10, .13, 2400)
