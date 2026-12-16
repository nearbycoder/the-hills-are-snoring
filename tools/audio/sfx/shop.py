"""Rewards, the shop, numbers and menus. Buttons, tins, plucks and bells."""
import numpy as np

from .dsp import (BOX, NOTE, SR, TAU, TIN, body, cloth, clock, curve, glide, hill, hit, hp, lay, level, lp, norm, put, ring, rng, sec, shape, strike, string,
                  wander, warm, white)
from .master import sound
from .moves import pop

SCALE = [n + str(o) for o in range(2, 8) for n in ("D", "E", "F#", "A", "B")]


def chime(dur, f, r, t60=.8, soft=.003):
    """Celesta with a felt hammer: steel bar over a wooden box, and its lower octave for warmth."""
    v = 1 + .04 * r.standard_normal(6)
    bar = ring(dur, [(f, v[0], t60), (1.0028 * f, .30, t60 * .9), (2 * f, .26 * v[1], t60 * .55), (3 * f, .07 * v[2], t60 * .3), (4 * f, .05 * v[3], t60 * .2),
                     (2.756 * f, .10 * v[4], t60 * .16), (5.4 * f, .03, t60 * .06), (f / 2, .20 * v[5], t60 * .8)], attack=soft)
    hammer = lp(hp(white(sec(dur), r), 260), 1500) * hit(dur, .0015, .018)
    return body(bar + .10 * norm(hammer), BOX, .9)


def pluck(dur, f, r, t60=.5, bright=.45, pick=.3):
    """A short string over the sewing box, with the finger on it."""
    x = string(dur, f, t60, r, bright, pick, .04)
    finger = lp(hp(white(sec(dur), r), 250), 1100) * hit(dur, .002, .02)
    return body(norm(x) * hit(dur, .003, 99), BOX, .9) + .07 * norm(finger)


def buttons(dur, r, hits, tin=True):
    """Sewing buttons knocking about: hits = [(seconds, strength, size)], big ones are lower. In a tin or on cloth."""
    x = np.zeros(sec(dur))
    for s, a, size in hits:
        if s >= dur:
            continue
        f = 1150 / size * (1 + .05 * r.standard_normal())
        n = min(.06, dur - s)
        k = ring(n, [(f, 1, .030), (f * 1.73, .6, .022), (f * 2.33, .35, .015), (f * 3.9, .08, .008), (f * .52, .4, .02)])
        x += put(dur, (s, a * strike(k, .0006 * size)))
    return body(hp(x, 350), TIN, .6) if tin else lp(body(x, BOX, .8), 2600)


# ---------------------------------------------------------------- the end of a run

@sound("finish", .6, -23, "a warm two-note chime, A then D, and a button shaking in a tin", fade=.16,
       notes=((NOTE["A5"], .01, .1), (NOTE["D6"], .13, .45)), track=(400, 1500))
def finish(name, k):
    r = rng(name)
    dur = .6
    bell = put(dur, (0, .82 * chime(dur, NOTE["A5"], r, .75)), (.11, chime(dur - .11, NOTE["D6"], r, .85)), (.113, .30 * chime(dur - .113, NOTE["D5"], r, .8)))
    shake = buttons(dur, r, [(t, a, s) for t, a, s in ((.004, .5, 1.1), (.058, .8, .95), (.098, 1, 1.0), (.151, .7, 1.15), (.197, .85, .92), (.256, .5, 1.05), (.318, .4, .97),
                                                       (.395, .25, 1.1), (.48, .12, 1.0))])
    return lay(level(bell, 1), level(lp(shake, 3800), .34))


@sound("record", .9, -20, "a new best: four rising plucks and a shimmer", fade=.22, notes=((NOTE["D6"], .33, .6),), track=(300, 1500))
def record(name, k):
    r = rng(name)
    dur = .9
    parts = []
    for j, (nt, a) in enumerate((("D5", .80), ("F#5", .86), ("A5", .92), ("D6", 1.0))):
        t = j * .09 + (0, .002, -.002, .003)[j]
        f = NOTE[nt]
        parts += [(t, a * norm(pluck(dur - t, f, r, .7 + .15 * (j == 3), .5))), (t + .001, a * .55 * norm(chime(dur - t - .001, f, r, .6 + .3 * (j == 3))))]
    tune = put(dur, *parts)
    warmth = put(dur, (.27, sum(a * ring(dur - .27, [(NOTE[n], 1, 1.1), (2 * NOTE[n], .2, .7)], attack=.02) for n, a in (("D4", 1), ("A4", .8), ("F#4", .6)))))
    dust = np.zeros(sec(dur))
    for j in range(22):
        t = .27 + .42 * (j / 22) ** .9 + .012 * r.random()
        n = r.choice(["A5", "D6", "F#6", "A6", "B6", "D7", "E6"], p=[.1, .2, .22, .2, .1, .08, .1])
        f = NOTE[n]
        a = (NOTE["D6"] / f) ** .9 * (.45 + .55 * r.random()) * (1 - .75 * (t - .27) / .45)
        dust += put(dur, (t, a * ring(dur - t, [(f, 1, .28), (2.756 * f, .07, .05), (2 * f, .12, .12)], attack=.004)))
    return lay(level(tune, 1), level(warmth, .24), level(dust, .42))


# ---------------------------------------------------------------- the shop

@sound("buy", .16, -27, "pressing a big sewing button: a soft clack and a pluck on D (the game raises the pitch step by step)", fade=.05,
       notes=((NOTE["D5"], .04, .14),), track=(300, 1200))
def buy(name, k):
    r = rng(name)
    dur = .16
    down = strike(ring(dur, [(205, .8, .05), (410, .7, .035), (655, 1, .026), (1040, .6, .018), (1690, .22, .010)]), .0016)
    home = put(dur, (.017, strike(ring(dur - .017, [(250, .6, .04), (520, .8, .028), (820, .8, .02), (1310, .35, .012)]), .0013)))
    tone = pluck(dur - .02, NOTE["D5"], r, .34, .35) + .5 * norm(ring(dur - .02, [(NOTE["D5"], 1, .24), (NOTE["D6"], .2, .12)], attack=.004))
    return lay(level(down, .55), level(home, .55), put(dur, (.02, level(tone, 1))))


@sound("nope", .2, -28, "cannot afford it: two dull felt taps, the second one lower", fade=.04, track=(80, 500))
def nope(name, k):
    r = rng(name)
    dur = .2
    def tap(n, f):
        sag = f * (1 + .10 * np.exp(-clock(n) / .016) - .35 * clock(n))                       # it gives in a little: nuh-uh
        x = hp(strike(glide(sag, [(1, .8, .11), (1.49, 1, .085), (2.13, 1, .065), (3.3, .55, .040), (4.6, .18, .022)]), .0026), 100)
        return norm(body(x, BOX, .7)) + .20 * norm(lp(hp(white(sec(n), r), 200), 900) * hit(n, .003, .035))
    return put(dur, (0, .9 * tap(dur, NOTE["A3"])), (.092, tap(dur - .092, NOTE["E3"])))


@sound("ability", 1.6, -22, "magic dust for a new move; leaves the tune to st_ability", fade=.4)
def ability(name, k):
    r = rng(name)
    dur = 1.6
    dust = np.zeros(sec(dur))
    notes = [n for n in SCALE if NOTE["D5"] <= NOTE[n] <= NOTE["D7"]]
    t = 0.0
    while t < 1.25:
        u = t / 1.25
        f = NOTE[notes[int(np.clip(round(r.normal(1.5 + 8.2 * u, 1.7)), 0, len(notes) - 1))]]
        a = (NOTE["D5"] / f) ** .8 * r.uniform(.4, 1) * (.35 + .65 * np.sin(np.pi * min(u * 1.1 + .12, 1)) ** .8)
        dust += put(dur, (t, a * ring(dur - t, [(f, 1, .38), (2 * f, .14, .16), (2.756 * f, .08, .06), (f * 1.003, .4, .36)], attack=.005)))
        t += r.exponential(.021) + .006
    glass = np.zeros(sec(dur))
    for n, a, rate in (("D5", 1, 4.1), ("A5", .7, 4.7), ("D6", .4, 5.3)):
        f = NOTE[n] * (1 + .0012 * np.sin(TAU * rate * clock(dur)))
        glass += a * glide(f, [(1, 1, None), (2, .10, None), (3, .03, None)]) * (1 + .25 * np.sin(TAU * rate * .7 * clock(dur) + rate))
    glass *= curve(dur, (0, 0), (.25, .6), (.6, 1), (1.1, .5), (1.6, 0))
    v = curve(dur, (0, .3), (.22, .8), (.45, 1), (.9, .45), (1.6, 0))
    veil = cloth(dur, r, v, centre=(420, 1500), up=1.3, down=2.5, grain=.25, folds=.3, flop=9)
    return lay(level(dust, 1), level(glass, .28), level(veil, .17))


@sound("shudder", 1.6, -14.5, "the whole landscape shivers: deep rumble, rattling buttons", fade=.35)
def shudder(name, k):
    r = rng(name)
    dur = 1.6
    t = clock(dur)
    n = len(t)
    big = curve(dur, (0, .30), (.06, .85), (.22, 1), (.8, .85), (1.2, .4), (1.6, 0))
    rate = curve(dur, (0, 11.5), (.6, 10), (1.6, 6.5))
    shiver = .5 + .5 * np.sin(TAU * np.cumsum(rate) / SR + .5 * wander(dur, 5, r) - 1.0)
    rumble = shape(white(n, r), lambda f, s: hill(f, 58, 3, 2.2), 4096)
    note = glide(NOTE["D2"] * (1 + .012 * (shiver - .5)), [(.5, .5, None), (1, 1, None), (2, .55, None), (3, .35, None), (4, .16, None)])
    deep = warm((level(rumble, .22) + level(note, .16)) * (.35 + .65 * shiver) * big, 5.0, .2)
    ground = shape(white(n, r), lambda f, s: hill(f, 185, 2, 2.2), 1024) * (.25 + .75 * shiver ** 1.5) * big
    hits, s = [], .01
    while s < 1.35:
        j = sec(s)
        hits.append((s, (.25 + .75 * shiver[j]) * big[j] * r.lognormal(-.1, .35), r.uniform(.85, 1.7)))
        s += r.exponential(.020) + .007
    rattle = lp(buttons(dur, r, hits), 3000)
    leaves = cloth(dur, r, np.clip(big * (.3 + .7 * shiver), 0, 1), centre=(380, 900), down=2.4, grain=.5)
    x = level(lp(deep, 700, 1), 1) + level(ground, 1.05) + level(rattle, .40) + level(leaves, .22)
    return -warm(x / np.max(np.abs(x)), 2.6)                   # upside down: it often starts together with the thud, and this way round the peaks do not add up


@sound("bump", .8, -24, "goosebumps rising: soft pops running up the skin from low to high, each one with a few small neighbours", fade=.08)
def bump(name, k):
    r = rng(name)
    dur = .8
    x, t = np.zeros(sec(dur)), 0.0
    steps = ["D3", "A3", "D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5", "B5", "D6", "E6", "F#6"]

    def one(t, j, a):
        if t < dur - .05:
            f, u = NOTE[steps[j]], j / 12
            return put(dur, (t, a * pop(min(.19, dur - t), f * .60, f, r, .15 - .06 * u, 0, .006 - .003 * u, .22)))
        return 0

    for j in range(13):
        u = j / 12
        x += one(t, j, (.95 - .35 * u) * (.80 + .30 * r.random()))
        for _ in range(2 + (j > 3)):                           # the neighbours: higher or lower, and never in step
            x += one(t + r.uniform(.012, .075), int(np.clip(j + r.integers(0, 4), 1, 14)), (.95 - .35 * u) * r.uniform(.16, .42))
        t += (.072 - .030 * u) * (1 + .26 * r.uniform(-1, 1))
    skin = cloth(dur, r, curve(dur, (0, .45), (.3, .8), (.6, 1), (.8, 0)), centre=(230, 900), down=2.5, grain=.6)
    return lay(level(x, 1), level(skin, .20))


# ---------------------------------------------------------------- numbers and menus

@sound("count", .05, -36, "one tick of a number rolling up", fade=.015)
def count(name, k):
    r = rng(name)
    dur = .05
    bead = hp(strike(ring(dur, [(NOTE["A5"], .7, .030), (NOTE["D6"] * 1.12, 1, .022), (2120, .35, .012), (3300, .08, .007)]), .0008), 400)
    return lay(level(bead, 1), level(lp(hp(white(sec(dur), r), 500), 2000) * hit(dur, .001, .008), .12))


@sound("click", .08, -32, "menu: a button goes in", fade=.02)
def click(name, k):
    r = rng(name)
    dur = .08
    a = strike(ring(dur, [(NOTE["D4"], .8, .045), (NOTE["D5"] * 1.005, 1, .032), (NOTE["A5"], .7, .025), (1480, .4, .014), (2350, .1, .008)]), .0011)
    b = put(dur, (.021, strike(ring(dur - .021, [(NOTE["F#4"], .7, .035), (NOTE["F#5"], 1, .024), (NOTE["D6"], .5, .018)]), .0011)))
    return lay(level(a, 1), level(b, .45), level(lp(white(sec(dur), r), 900) * hit(dur, .002, .02), .14))


@sound("open", .25, -30, "menu: cloth unfolds", fade=.06)
def open_(name, k):
    r = rng(name)
    dur = .25
    v = curve(dur, (0, .35), (.04, .7), (.075, 1), (.13, .45), (.16, .5), (.25, 0))
    flap = cloth(dur, r, v, centre=(240, 900), up=1.4, down=2.5, grain=.35, folds=.35)
    air_ = glide(curve(dur, (0, 130), (.07, 215), (.25, 240), kind="exp"), [(1, 1, None), (2, .3, None)], hit(dur, .012, .13))
    ping = ring(dur, [(NOTE["A5"], 1, .25), (NOTE["D6"], .6, .25)], attack=.01, at=.055)
    return lay(level(flap, 1), level(air_, .6), level(ping, .22))


@sound("close", .25, -30, "menu: cloth folds up", fade=.06)
def close(name, k):
    r = rng(name)
    dur = .25
    v = curve(dur, (0, .5), (.03, .9), (.07, .75), (.14, .35), (.25, 0))
    fold = cloth(dur, r, v, centre=(240, 780), up=1.4, down=2.5, grain=.35, folds=.35)
    pat = put(dur, (.115, strike(ring(dur - .115, [(165, 1, .08), (262, .8, .06), (410, .5, .04), (640, .2, .025)]), .005)))
    ping = ring(dur, [(NOTE["A5"], .8, .2), (NOTE["D5"], 1, .28)], attack=.01, at=.03)
    return lay(level(fold, 1), level(pat, .9), level(ping, .20))
