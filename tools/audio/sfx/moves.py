"""What Oi does and what happens to it. Every one of these has to be understood without looking."""
import numpy as np

from .dsp import (BOX, NOTE, SR, TAU, approach, at, body, china, cloth, clock, curve, fibres, glide, hill, hit, hp, lay, level, lp, norm, put, ring, rng, room, sec,
                  shape, smooth, strike, tape, wander, warm, weight, white)
from .master import sound
from .voice import bend, sing, vibrato


def air(f, r, q=7.0, edge=.25):
    """Breath that follows a pitch: what makes a whistle out of a sine."""
    x = shape(white(len(f), r), lambda h, t: np.exp(-.5 * ((h - at(f, t)) / (at(f, t) / q)) ** 2) + edge * np.exp(-.5 * ((h - 2 * at(f, t)) / (at(f, t) / q * 2)) ** 2), 1024)
    return x / (np.sqrt(smooth(x ** 2, .04)) + 1e-9)


def pop(dur, a, b, r, t60=.09, start=0.0, soft=.004, lips=.25):
    """A bubble the size of a button: the pitch runs up from a to b while it closes."""
    n = dur - start
    tone = glide(approach(n, a, b, .011), [(1, 1, t60), (2, .22, t60 * .5), (3, .06, t60 * .3)], hit(n, soft, t60 * 2))
    puff = lp(hp(white(sec(n), r), 300), 1500) * hit(n, .002, .022)
    return put(dur, (start, norm(tone) + lips * norm(puff)))


# ---------------------------------------------------------------- jumping

@sound("leap", .35, -25, "a jump out of a slide: a whoosh of cotton and a rising fifth, an octave below the small jump", fade=.06, track=(270, 520))
def leap(name, k):
    r = rng(name)
    dur = .35
    f = curve(dur, (0, NOTE["D4"]), (.025, NOTE["D4"] * 1.01), (.12, NOTE["A4"]), (.35, NOTE["A4"]), kind="exp")
    string_ = glide(f, [(1, 1, None), (2, .70, 1.2), (3, .20, .5), (4, .12, .3), (5, .03, .2)], curve(dur, (0, 0), (.011, .85), (.05, .80), (.10, 1), (.16, .50), (.24, .16), (.35, 0)))
    top = ring(dur, [(NOTE["A5"], 1, .42), (2 * NOTE["A5"], .14, .16), (NOTE["E6"], .07, .12)], attack=.008, at=.10)
    v = curve(dur, (0, .25), (.05, .75), (.115, 1), (.21, .58), (.35, 0))
    flap = 1 - .42 * (.5 + .5 * np.cos(TAU * np.cumsum(curve(dur, (0, 15), (.35, 29))) / SR + .4))
    whoosh = cloth(dur, r, v, centre=(280, 1050), up=1.2, down=2.7, grain=.35) * flap
    push = glide(approach(dur, 118, 190, .03), [(1, 1, .12), (2, .4, .08), (3, .12, .05)], hit(dur, .005, .3))
    return lay(level(body(string_, BOX, .8), 1), level(top, .36), level(whoosh, .80), level(push, .42))


@sound("line", .22, -29, "one quick pencil stroke on paper, and a faint ping on A", fade=.05, notes=((NOTE["A5"], .15, .21),))
def line(name, k):
    r = rng(name)
    dur = .22
    n = sec(dur)
    v = curve(dur, (0, .3), (.012, .45), (.055, 1), (.10, .66), (.14, .10), (.16, 0), (.22, 0))
    grit = .5 * white(n, r) + .6 * fibres(n, r, 2500 + 6000 * v, .5)
    lead = shape(grit, lambda f, t: hill(f, 560 * 2.3 ** at(v, t), 1.5, 2.6) / np.sqrt(1 + (f / 3600) ** 6), 256) * v ** 1.2
    paper = 1 + .28 * wander(dur, 110, r)                      # its grain, under the pencil
    table = body(lead * paper, BOX, .8)
    touch = strike(ring(dur, [(520, 1, .02), (930, .8, .015), (1480, .4, .01)]), .0016)
    ping = ring(dur, [(880, 1, .55), (1760, .18, .26), (880 * 2.76, .07, .08), (880 * 5.4, .015, .03)], attack=.010, at=.04)
    return lay(level(table, 1), level(touch, .25), level(ping, .50))


@sound("lean", .3, -27, "cotton sliding over cotton, low; the ribs of the cloth purr under it", fade=.06)
def lean(name, k):
    r = rng(name)
    dur = .3
    v = curve(dur, (0, .35), (.035, 1), (.12, .8), (.22, .35), (.3, 0))
    slide = cloth(dur, r, v, centre=(170, 480), up=1.4, down=1.9, grain=.4)
    ph = np.cumsum(34 + 84 * v) / SR + .04 * wander(dur, 30, r)
    ribs = np.maximum(np.cos(TAU * ph), 0) ** 4
    purr = shape(ribs * (.6 + .8 * white(sec(dur), r)), lambda f, t: hill(f, 240 + 200 * at(v, t), 2, 2.6)) * v
    return lay(level(slide, 1), level(purr, 1.1))


# ---------------------------------------------------------------- the full stop

@sound("slam", .2, -26, "a falling swoop that stops dead", fade=.007, track=(120, 1200))
def slam(name, k):
    r = rng(name)
    dur = .2
    t = clock(dur) / dur
    f = NOTE["A5"] * (NOTE["D3"] / NOTE["A5"]) ** (t ** 1.5)
    grow = .32 + .68 * t ** 1.2
    tone = glide(f, [(1, 1, None), (2, .30, None), (3, .16, None), (4, .05, None)], hit(dur, .012, 99))
    fall = cloth(dur, r, .35 + .65 * (1 - t), centre=(260, 1500), up=1.5, down=2.5, grain=.25)
    return (level(tone, 1) + level(air(f, r), .45)) * grow + level(fall * grow / (.35 + .65 * (1 - t)) ** 1.4, .45)


@sound("thud", .45, -16.6, "a full stop dropped into a mattress: heavy, round, no click", fade=.12, track=(35, 300))
def thud(name, k):
    r = rng(name)
    dur = .45
    t = clock(dur)
    # a small loudspeaker has no 75 Hz: there the fall of the overtones is all the weight there is
    octaves = ((2, .95, .85, np.pi), (3, .80, .72, np.pi), (4, .60, .58, 1), (5, .38, .46, 0), (6, .20, .34, 0))
    first = weight(dur, 190, NOTE["D2"] * 1.04, .026, .0055, .040, .28, octaves)
    # the mattress gives way and comes back: felt, not counted
    again = put(dur, (.140, weight(dur - .140, 112, NOTE["E2"], .035, .034, .010, .16, ((2, .9, .9, 1.5), (3, .7, .7, .5), (4, .4, .5, 2)))))
    frame = strike(ring(dur, [(112, .4, .16), (NOTE["D3"], .9, .15), (NOTE["A3"], 1, .14), (NOTE["D4"], 1, .12), (436, .9, .085), (583, .5, .055), (770, .22, .035)]), .0036)
    low = warm(level(first, .25) + level(again, .065) + level(hp(frame, 110), .42), 2.6, .15)
    whoomp = cloth(dur, r, curve(dur, (0, .5), (.016, 1), (.07, .62), (.13, .36), (.175, .44), (.27, .2), (.45, 0)), centre=(135, 340), up=1.6, down=2.2, grain=.2, folds=.25, flop=22)
    slap = cloth(dur, r, curve(dur, (0, .7), (.007, 1), (.03, .42), (.09, 0), (.45, 0)), centre=(320, 760), up=1.5, down=2.6, grain=.35, folds=.1)
    stuffing = cloth(dur, r, curve(dur, (0, 0), (.04, .5), (.12, 1), (.24, .5), (.45, 0)), centre=(330, 620), up=1.6, down=2.5, grain=.3, flop=18)
    coil = ring(dur, [(NOTE["D4"] * 1.007, .7, .40), (NOTE["A4"], .6, .32), (NOTE["D5"] * .994, .5, .26), (664, .25, .2)], attack=.03, at=.035) * (1 + .5 * np.sin(TAU * 17 * t))
    x = lay(lp(level(low, 1), 1400, 1), level(whoomp, .40), level(slap, .36), level(stuffing, .05), level(coil, .024))
    return warm(x / np.max(np.abs(x)), 2.2)


@sound("rip", .4, -22, "a thick seam torn open: the cloth gives way thread by thread, and over it the stitches pop, faster and faster", fade=.05)
def rip(name, k):
    r = rng(name)
    dur, end = .4, .335
    n = sec(dur)
    out, tear, t = np.zeros(n), np.zeros(n), 0.0
    while t < end:                                             # the faster it goes, the closer the stitches
        u = t / end
        a = (.55 + .45 * u) * r.lognormal(0, .28)
        fc = np.exp(r.uniform(np.log(480), np.log(1250))) * (1 + .5 * u)
        g = ring(.05, [(fc, 1, .020), (fc * 1.72, .5, .013), (fc * 2.6, .15, .007), (r.uniform(190, 340), .8, .035)], attack=.0016)
        out += put(dur, (t, a * g))
        tear += put(dur, (t, a * hit(min(.05, dur - t), .0015, .045)))
        t += (.026 - .0175 * u ** .8) * r.lognormal(0, .25)
    v = curve(dur, (0, .50), (.015, .62), (.12, .58), (.25, .85), (.325, 1), (.342, .22), (.40, 0))
    pull = np.clip(.42 * v + .62 * np.clip(smooth(tear, .002), 0, 1.6) / 1.6, 0, 1)            # between two stitches the cloth goes on tearing
    threads = fibres(n, r, 900 + 5200 * v ** 2, .9) * v
    cotton = shape(.25 * white(n, r) * v + threads, lambda f, s: hill(f, 520 * 2.1 ** at(pull, s), 1.5, 2.3) / np.sqrt(1 + (f / 4200) ** 6), 256) * pull ** 1.1
    strain = np.cumsum(curve(dur, (0, 46), (.2, 84), (end, 148), (dur, 148))) / SR             # the weave holds and lets go, quicker and quicker
    growl = np.maximum(np.cos(TAU * strain + .9 * wander(dur, 40, r)), 0) ** 3 * v
    growl = body(hp(growl, 90), [(236, .020, .8), (410, .018, .9), (700, .014, .6)], .1) * (clock(dur) < end + .02)
    last = strike(ring(.065, [(NOTE["A3"], .8, .06), (330, .8, .05), (560, .6, .035), (980, .4, .02)]), .0025)
    return warm(level(cotton, 1) + level(out, 1) + level(smooth(growl, .0006), .45), .9) + put(dur, (.338, level(last, .62)))


# ---------------------------------------------------------------- accidents and comebacks

@sound("boing", .5, -22, "a bed spring that likes you, on D", fade=.10, notes=((NOTE["D4"], .28, .48),), track=(100, 900))
def boing(name, k):
    dur = .5
    t = clock(dur)
    swing = np.exp(-t / .19) * np.sin(TAU * 12.5 * t)
    f = NOTE["D4"] * bend(-1000 * np.exp(-t / .020) + 210 * swing)
    ph = TAU * np.cumsum(f) / SR
    mouth = 930 * 2.0 ** (1.05 * swing)                        # like a jaw harp: the wire hums, the hollow bed says oi-oi-oing
    x = np.zeros(len(t))
    for h in range(1, 15):
        hz = h * f
        g = h ** -.7 * (.22 + 2.2 / (1 + ((hz - mouth) / 170) ** 2) + .5 / (1 + ((hz - 2.3 * mouth) / 330) ** 2)) if h > 1 else 1.1
        x += g * 10 ** (-3 * t / (.95 / h ** .25)) * np.sin(h * ph + h * h * .35) * np.clip((4200 - hz) / 2200, 0, 1)
    x *= hit(dur, .007, 3)
    wire = ring(dur, [(NOTE["D4"] * q, a, d) for q, a, d in ((2.74, .5, .30), (3.61, .4, .24), (4.93, .3, .18), (6.4, .12, .1))], attack=.006) * (1 + .8 * np.sin(TAU * 12.5 * t))
    bed = strike(ring(dur, [(110, 1, .11), (151, .8, .09), (236, .6, .07)]), .006)
    return warm(norm(lay(level(x, 1), level(wire, .10), level(hp(bed, 70), .36))), 1.1)


@sound("ouch", .3, -24, "a pin prick: a glassy tk and a squeak of thread that nearly says ow", fade=.05, track=(400, 1800))
def ouch(name, k):
    r = rng(name)
    dur = .3
    bead = strike(ring(dur, [(NOTE["A6"], 1, .05), (NOTE["A6"] * 1.58, .5, .03), (NOTE["A6"] * 2.3, .16, .015)]), .0004)
    late = .016
    d = dur - late
    f = curve(d, (0, 560), (.035, 1120), (.06, 1245), (.10, 1150), (.17, 860), (.25, 640), (d, 590), kind="exp")
    shake = curve(d, (0, 0), (.07, 0), (.13, 55), (d, 110))
    f = f * bend(shake * np.sin(TAU * 17 * clock(d)))
    loud = curve(d, (0, 0), (.012, .8), (.05, 1), (.1, .85), (.18, .5), (.25, .14), (d, 0))
    i = curve(d, (0, 0), (.05, .1), (.14, .75), (.2, 1), (d, 1))
    way = lambda a, b: a * (b / a) ** i
    slip = 1 - .30 * curve(d, (0, 1), (.10, .8), (.2, .2), (d, 0)) * (.5 + .5 * np.sin(TAU * np.cumsum(f / 9) / SR))          # the thread catches and lets go
    squeak = sing(f, [(way(620, 980), 220), (way(2500, 1350), 380), (3600, 700)], loud * slip, r, slope=1.8, breath=.10, jitter=.004, shimmer=.08, top=7000)
    return lay(level(bead, .40), put(dur, (late, level(squeak, 1))))


@sound("back", .25, -28, "here again: a puff of cloth played backwards, and a pop", fade=.03)
def back(name, k):
    r = rng(name)
    dur = .25
    v = curve(dur, (0, .34), (.06, .45), (.13, .85), (.158, 1), (.17, 0), (.25, 0))
    puff = cloth(dur, r, v, centre=(260, 1000), up=1.3, down=2.5, grain=.3)
    return lay(level(puff, .8), level(pop(dur, 330, NOTE["D5"], r, .11, .166, .0035), 1))


@sound("restart", .2, -28, "a quick rewinding flick and a pop", fade=.03)
def restart(name, k):
    r = rng(name)
    dur = .2
    flick = np.zeros(sec(dur))
    for s, c, a in ((0, 480, .6), (.026, 640, .7), (.047, 860, .85), (.064, 1100, 1)):
        g = shape(.6 * white(sec(.03), r) + .5 * fibres(sec(.03), r, 6000), lambda f, t: hill(f, c, 2.0, 2.8), 256)
        g *= curve(.03, (0, .08), (.0015, .3), (.012, 1), (.016, .5), (.03, 0))
        flick += put(dur, (s, a * norm(g)))
    whirr = glide(curve(dur, (0, 260), (.085, 900), (.2, 900), kind="exp"), [(1, 1, None), (2, .5, None), (3, .3, None)],
                  curve(dur, (0, 0), (.01, .4), (.07, 1), (.09, 0), (.2, 0)))
    return lay(level(flick, 1), level(whirr, .35), level(pop(dur, 420, NOTE["F#5"], r, .085, .096, .003), 1.0))


@sound("rewind", .25, -27, "a tape pulled back, with a music box note played from its end to its beginning; it snaps shut at .2 s, when Oi is there", fade=.02, track=(400, 2000))
def rewind(name, k):
    r = rng(name)
    dur = .25
    note = ring(.5, [(NOTE["A5"], 1, .42), (2 * NOTE["A5"], .24, .24), (NOTE["E6"], .16, .2), (NOTE["A5"] * 5.9, .04, .03)], attack=.003)
    note = np.concatenate([note[::-1], np.zeros(64)])                                        # it ends where it was plucked
    there = .203
    speed = curve(dur, (0, 2.1), (.06, 1.6), (.135, 1.0), (.25, 1.0))                         # up to speed before the note gets loud
    first = len(note) - 64 - int(np.sum(speed[:sec(there)]))
    pulled = tape(note[first:], speed)
    v = curve(dur, (0, .4), (.10, .75), (.18, 1), (there, .25), (.222, 0), (.25, 0))
    swish = cloth(dur, r, v, centre=(1300, 430), up=1.5, down=2.5, grain=.3)
    flutter = 1 - .4 * (.5 + .5 * np.cos(TAU * np.cumsum(curve(dur, (0, 44), (.25, 23))) / SR))
    return room(lay(level(pulled, 1), level(swish * flutter, .55)), r, .05, .30, 2200, near=.001)


@sound("turn", .3, -26, "gravity turns over: a slide whistle made of felt, up a fifth", fade=.05, notes=((NOTE["A5"], .19, .28),), track=(300, 1300))
def turn(name, k):
    r = rng(name)
    dur = .3
    f = curve(dur, (0, NOTE["D5"]), (.03, NOTE["D5"] * .985), (.155, NOTE["A5"]), (.3, NOTE["A5"]), kind="exp")
    f = f * bend(vibrato(dur, 8, 6, r, start=.19, grow=.05))
    loud = curve(dur, (0, 0), (.02, .7), (.1, .85), (.165, 1), (.23, .6), (.3, 0))
    tone = glide(f, [(1, 1, None), (2, .14, None), (3, .10, None), (4, .03, None), (5, .015, None)])
    wool = cloth(dur, r, curve(dur, (0, .35), (.1, .9), (.17, 1), (.3, 0)), centre=(300, 800), down=2.6, grain=.3)
    return (level(tone, 1) + level(air(f, r, 8), .5)) * loud + level(wool, .34)


# ---------------------------------------------------------------- small things

@sound("coffee", .35, -26, "a sip and the ping of a cup", fade=.07, notes=((NOTE["D6"], .21, .33),))
def coffee(name, k):
    r = rng(name)
    dur = .35
    v = curve(dur, (0, .3), (.05, .7), (.125, 1), (.152, .55), (.174, .10), (.215, 0), (.35, 0))      # ... and the lips let go
    slurp = np.maximum(np.cos(TAU * np.cumsum(curve(dur, (0, 24), (.16, 48), (.35, 48))) / SR + 1.2 * wander(dur, 30, r)), 0) ** 1.2
    sip = shape(white(sec(dur), r), lambda f, t: (1 / (1 + ((f - 480 * 2.5 ** at(v, t)) / (150 + 60 * at(v, t))) ** 2) + .25 / (1 + ((f - 950 * 2 ** at(v, t)) / 260) ** 2))
                / np.sqrt(1 + (f / 2600) ** 6), 1024)
    sip *= v * (.4 + .6 * slurp)
    cup = strike(china(dur - .185, NOTE["D6"], .25, .80, .36), .0005)                          # still half full: it does not ring for long
    saucer = strike(ring(dur - .185, [(NOTE["A4"], .7, .05), (690, 1, .04), (1480, .4, .02)]), .0010)
    return lay(level(sip, 1), put(dur, (.185, level(cup, .8) + level(saucer, .16))))


@sound("pull", .15, -28, "the tab of a zip is touched: a bright little tick on D", fade=.04, notes=((NOTE["D6"], .01, .12),))
def pull(name, k):
    r = rng(name)
    dur = .15
    f = NOTE["D6"]
    tab = strike(ring(dur, [(f, .9, .15), (f * 1.004, .35, .13), (f * 1.5, .60, .10), (f * 2.41, .42, .06), (f * 3.87, .14, .03)]), .0004) * hit(dur, .0012, 99)
    tick = lp(hp(white(sec(dur), r), 600), 2400) * hit(dur, .001, .012)
    teeth = put(dur, (.017, strike(ring(.05, [(f * .71, 1, .025), (f * 1.3, .6, .015)]), .0006)))
    return lay(level(tab, 1), level(tick, .28), level(teeth, .30))


@sound("zip", .7, -22, "a whole zip opens", fade=.06)
def zip_(name, k):
    r = rng(name)
    dur = .7
    n = sec(dur)
    v = curve(dur, (0, .2), (.05, .4), (.3, .75), (.52, 1), (.565, .7), (.585, 0), (.7, 0))
    rate = 45 + (NOTE["D4"] - 45) * v                           # teeth per second: the zip ends up humming a D
    ph = np.cumsum(rate) / SR
    i = np.where(np.diff(np.floor(ph), prepend=0) > 0)[0]
    i = i[i < sec(.583)]
    e = np.zeros(n)
    e[np.clip(i + r.integers(-14, 15, len(i)), 0, n - 1)] = (.8 + .25 * r.standard_normal(len(i))) * v[i] ** .6
    teeth = np.zeros(n)
    for f, a, d in ((690, .9, .012), (1080, 1, .010), (1610, .6, .007), (2350, .20, .004)):
        q = 10 ** (-3 / (d * SR))
        teeth += a * lp(np.imag(np.convolve(e, (q * np.exp(1j * TAU * f / SR)) ** np.arange(sec(.03)))[:n]), 3500)
    run = cloth(dur, r, v, centre=(330, 820), up=1.5, down=2.3, grain=.4)
    open_ = glide(np.maximum(rate, 60), [(1, .6, None), (2, 1, None), (3, .8, None), (4, .5, None), (5, .25, None)], v * (np.arange(n) < sec(.583)))
    stop = strike(ring(.115, [(NOTE["D6"], .6, .07), (NOTE["A6"] * .99, .4, .04), (NOTE["D4"], 1, .05), (NOTE["D5"] * .985, .7, .04)]), .0012)
    return lay(level(teeth, 1), level(run, .5), level(lp(open_, 1500), .45), put(dur, (.584, level(stop, 1.1))))


@sound("nerve", .5, -23, "swallowed by a nerve: two octaves of tiny bells, very fast", fade=.07)
def nerve(name, k):
    r = rng(name)
    dur = .5
    run = ["D5", "E5", "F#5", "A5", "B5", "D6", "E6", "F#6", "A6", "B6", "D7"]
    parts, t = [], .0
    for j, nt in enumerate(run):
        f = NOTE[nt]
        bright = (NOTE["D5"] / f) ** .55
        g = ring(dur - t, [(f, 1, .30 * bright + .05), (2 * f, .20 * bright, .12), (2.756 * f, .12 * bright ** 2, .06), (5.4 * f, .02 * bright ** 2, .02)], attack=.003)
        parts.append((t, g * bright * (.75 + .25 * r.random())))
        t += (.034 - .0012 * j) * (1 + .06 * r.standard_normal())
    bells = put(dur, *parts)
    v = curve(dur, (0, .3), (.12, .8), (.28, 1), (.36, .5), (.5, 0))
    gulp = glide(curve(dur, (0, NOTE["D3"]), (.05, NOTE["B2"]), (.16, NOTE["B3"]), (.3, NOTE["A4"]), (.5, NOTE["B4"]), kind="exp"), [(1, 1, None), (2, .5, None), (3, .2, None)],
                 curve(dur, (0, 0), (.015, 1), (.07, .8), (.2, .35), (.33, 0), (.5, 0)))
    rush = cloth(dur, r, v, centre=(300, 1300), up=1.4, down=2.6, grain=.3)
    return lay(level(bells, 1), level(gulp, .6), level(rush, .30))


@sound("bonk", .12, -28, "head against quilt", fade=.03, track=(60, 600))
def bonk(name, k):
    r = rng(name)
    dur = .12
    skull = glide(approach(dur, 350, NOTE["A3"], .012), [(1, 1, .14), (2, .35, .07), (3, .1, .04)], hit(dur, .0045, .4))
    hollow = strike(ring(dur, [(NOTE["F#4"], .8, .06), (583, .6, .04), (865, .3, .025)]), .003)
    quilt = cloth(dur, r, curve(dur, (0, .6), (.008, 1), (.05, .3), (.12, 0)), centre=(240, 560), down=2.6, grain=.3)
    return warm(norm(lay(level(skull, 1), level(hollow, .6), level(quilt, .42))), 1.7)


@sound("loose", .25, -27, "a patch coming loose: stitches popping, one after the other", fade=.04)
def loose(name, k):
    r = rng(name)
    dur = .25
    x = np.zeros(sec(dur))
    for t, n, a in ((0, "A5", .7), (.062, "F#5", .8), (.108, "E5", .9), (.146, "D5", 1), (.178, "B4", .85)):
        f = NOTE[n]
        g = ring(.07, [(f, 1, .05), (f * 1.9, .4, .025), (f * .5, .5, .05)], attack=.0016)
        snap = lp(hp(white(sec(.07), r), 400), 1800) * hit(.07, .0014, .012)
        x += put(dur, (t, a * (norm(g) + .35 * norm(snap))))
    sag = cloth(dur, r, curve(dur, (0, .25), (.1, .6), (.19, 1), (.25, 0)), centre=(220, 620), down=2.4, grain=.4)
    return lay(level(x, 1), level(sag, .35))


@sound("empty", .08, -30, "a move that is spent: a dull tap (the game plays it at .4)", fade=.02)
def empty(name, k):
    r = rng(name)
    dur = .08
    modes = [(NOTE["A3"], .6, .075, 5.0), (NOTE["D4"], 1, .068, 6.0), (NOTE["A4"] * .99, .9, .049, .5), (655, .5, .032, .4), (930, .2, .019, 4.8)]     # the phases keep it round
    tap = hp(strike(ring(dur, modes, attack=.002), .0026), 110)
    return lay(level(tap, 1), level(lp(white(sec(dur), r), 900) * hit(dur, .003, .03), .22))


@sound("start", .08, -31, "crossing the line: a thimble tick on D", fade=.025, notes=((NOTE["D6"], .004, .06),))
def start(name, k):
    r = rng(name)
    dur = .08
    f = NOTE["D6"]
    cap = strike(china(dur, f, .45, .85, .10) + ring(dur, [(NOTE["A6"], .30, .05)]), .0004) * hit(dur, .0010, 99)                # steel, with a finger in it
    tap = strike(ring(dur, [(NOTE["A4"], 1, .035), (NOTE["D5"] * 1.01, .7, .025), (905, .35, .016)]), .0016)                       # the table it lands on
    return lay(level(cap, 1), level(tap, .42), level(lp(hp(white(sec(dur), r), 600), 2800) * hit(dur, .0008, .008), .16))
