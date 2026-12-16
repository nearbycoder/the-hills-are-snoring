"""The three parallax layers: size, hills and cloth. Units: world units; W of them fill 4096 pixels.
One unit is the same amount of cloth in every layer, so trees, sheep and stitches keep their size and only the distance changes."""
import random


def rolling(seed, W, rows):
    """Hills in rows, one behind the other, brick-wise. rows: (depth, number, height, half width, half depth)."""
    r = random.Random(seed)
    out = []
    for k, (y, n, h, ax, by) in enumerate(rows):
        for i in range(n):
            x = (i + .5 * (k % 2) + r.uniform(-.2, .2)) * W / n
            out.append((x % W, y + r.uniform(-.7, .7), ax * r.uniform(.85, 1.2), by * r.uniform(.9, 1.1), by * .58, h * r.uniform(.68, 1.28), r.uniform(-.07, .07)))
    return out


LAYERS = dict(
    mid=dict(
        seed=11, W=32., res=128, pitch=22., y0=-5., y1=13., v0=.12,
        # x, depth of the crest, half width, half depth in front and behind, height, how much the crest is turned
        hills=[(4.5, 9.8, 6.2, 4.6, 2.6, 2.5, .05), (13.4, 10.6, 5.0, 4.4, 2.6, 1.8, 0.), (22.6, 10.0, 6.6, 4.8, 2.6, 3.2, .04), (31.0, 10.6, 4.6, 4.4, 2.6, 1.7, 0.),
               (10.4, 5.6, 5.6, 4.2, 2.4, 2.5, -.05), (18.6, 4.6, 4.4, 4., 2.4, 1.6, .08), (28.0, 5.4, 5.6, 4.2, 2.4, 2.5, -.04), (2.6, 4.6, 3.8, 3.6, 2.2, 1.3, .08),
               (5.4, .9, 4.6, 4., 2.2, 1.6, .05), (14.4, .8, 5.0, 4., 2.2, 1.9, -.04), (23.2, .8, 4.6, 4., 2.2, 1.5, .05), (30.6, .4, 3.6, 4, 2.2, 1.0, 0.)],
        patch=(1.9, 1.3), puff=.30, excess=(.035, .07, .22),
        stitch=dict(length=.13, gap=.085, inset=.095, radius=.017, share=.72, echo=.2, depth=.55),
        lanes=[(.17, [(3.2, -4.5), (4.6, -2.6), (3.9, -1.2), (5.6, .4), (7.4, 2.0), (8.8, 3.0), (8.0, 4.0), (9.6, 5.2), (10.6, 6.4)]),
               (.14, [(20.5, 5.8), (21.8, 6.6), (21.0, 7.6), (22.6, 8.6), (22.2, 9.6), (23.2, 10.8)])],
        # kind, x, y (plan; see guide.py), size, colour | sheep, cottage: turn in degrees | hedge: from x, to x, y, radius, colour | fence: from, to, y, shift, height | washing: from x, y, to x, y
        things=[("cottage", 11.5, 4.9, 1.0, -16),
                ("fir", 10.35, 5.6, .95, 1), ("round", 12.6, 5.5, .9, 0), ("bush", 12.25, 4.75, .8, 3), ("bush", 10.75, 4.6, .7, 0),
                ("cluster", 5.3, 9.6, 1.0, 1), ("round", 6.35, 9.4, .75, 3), ("poplar", 4.3, 9.7, .8, 0),
                ("poplar", 25.2, 9.8, .72, 0), ("poplar", 25.75, 9.7, .85, 3), ("poplar", 26.3, 9.6, .7, 0), ("cluster", 20.6, 9.9, .9, 2),
                ("fir", 13.4, 10.3, .8, 2), ("fir", 14.1, 10.2, 1., 1), ("fir", 14.75, 10.1, .7, 3),
                ("round", 28.6, 5.5, 1., 0), ("cluster", 27.2, 5.7, .95, 3), ("bush", 29.5, 5.2, .9, 1),
                ("round", 30.8, 9.9, .85, 1), ("round", 1.2, 9.6, .7, 2), ("fir", 17.5, 4.7, .75, 0), ("round", 20.1, 5.15, .75, 1),
                ("round", 4.3, .9, .8, 0), ("fir", 16.2, .8, .85, 1), ("bush", 22.0, 1.0, .9, 3), ("round", 24.6, 1.0, .8, 2),
                ("hedge", 1.2, 4.3, 8.0, .15, 3), ("hedge", 24.0, 27.0, 7.9, .15, 0), ("hedge", 12.6, 15.2, 3.4, .15, 3), ("hedge", 29.0, 31.6, 3.8, .15, 0),
                ("fence", 26.2, 29.2, 2.8, 0., .3), ("fence", 12.0, 15.4, .3, 0., .3), ("washing", 17.95, 4.6, 19.5, 4.5),
                ("sheep", 27.2, 3.6, .85, 8), ("sheep", 28.0, 3.9, .8, 170), ("sheep", 28.5, 3.3, .85, 20), ("sheep", 27.75, 3.15, .62, -10), ("sheep", 26.5, 3.2, .8, 200),
                ("sheep", 6.6, 8.6, .75, 10), ("sheep", 7.4, 8.4, .75, 190), ("sheep", 14.9, .75, .85, 175)]),
    near=dict(
        seed=31, W=20., res=192, pitch=20., y0=-5.5, y1=9., v0=.55,
        hills=[(3.2, 5.6, 5.0, 4.4, 2.3, 2.5, .05), (13.2, 5.8, 5.2, 4.4, 2.3, 1.9, -.04), (8.8, 1.6, 4.2, 4.0, 2.1, 1.6, -.06), (18.0, 1.4, 4.4, 4.0, 2.1, 1.8, .05)],
        patch=(2.3, 1.6), puff=.36, excess=(.035, .07, .22), fine=2., lumps=.06,
        stitch=dict(length=.13, gap=.085, inset=.095, radius=.016, share=.6, echo=.15, depth=.55),
        lanes=[(.2, [(13.4, -4.4), (14.6, -2.6), (13.2, -.9), (14.8, .6), (13.6, 2.2), (14.4, 3.8), (13.4, 5.2), (14.2, 6.6)])],
        things=[("round", 1.3, 5.2, 1.0, 0), ("cluster", 5.6, 4.55, .95, 1), ("fir", 10.4, 1.5, .85, 3), ("fir", 11.2, 1.3, .65, 0), ("round", 16.0, 5.5, .8, 3),
                ("hedge", 2.0, 4.6, 3.4, .15, 3), ("fence", 6.8, 9.6, 1.2, .1, .3), ("sheep", 8.3, 1.75, .8, 12), ("sheep", 17.9, 1.2, .85, 176), ("bush", 19.2, 1.1, .8, 0)]),
    far=dict(
        seed=53, W=60., res=64, guide=2., pitch=22., y0=-7., y1=30., v0=1.1,
        hills=rolling(5, 60., [(0., 6, 2.0, 6., 4.8), (5.6, 5, 2.7, 7.2, 5.), (11.4, 5, 3.1, 7.6, 5.2), (17.2, 4, 3.5, 8.8, 5.4), (23., 4, 3.4, 9.4, 5.6)]),
        patch=(2.3, 1.6), puff=.33, excess=(.03, .05, .22), skew_cell=9., lump_cell=5., crumb=.2,
        stitch=dict(length=.17, gap=.12, inset=.11, radius=.022, share=.55, echo=.1, depth=.6),
        lanes=[(.22, [(43.0, 15.5), (41.6, 17.0), (43.6, 18.6), (42.2, 20.0), (44.4, 21.4), (43.6, 22.8), (44.8, 24.6)]),
               (.22, [(6.2, 10.6), (7.8, 12.4), (5.8, 14.0), (8.0, 15.6), (7.2, 16.6), (8.2, 17.8)])],
        things=[("fir", 58.6, 24.0, 1.1, 1), ("fir", 59.5, 24.1, 1.35, 0), ("fir", .4, 24.0, 1., 3), ("round", 3.4, 23.0, .9, 2),
                ("round", 17.2, 23.6, 1.1, 0), ("cluster", 18.8, 23.8, 1.2, 1), ("round", 21.4, 23.4, .8, 3),
                ("poplar", 28.4, 24.0, 1.1, 0), ("poplar", 29.2, 24.1, 1.25, 3), ("poplar", 30.0, 24.0, 1., 0), ("round", 33.6, 23.4, .9, 1),
                ("cluster", 45.8, 24.0, 1.15, 2), ("round", 47.4, 23.6, .8, 0), ("fir", 53.2, 22.8, 1., 3), ("fir", 54.0, 23.1, 1.2, 1),
                ("cottage", 8.9, 17.1, 1.25, -14), ("fir", 7.0, 17.4, 1.1, 3), ("round", 10.5, 16.9, 1., 0), ("cottage", 35.4, 17.2, 1.15, -30, "dark"), ("cottage", 33.5, 17.4, 1.0, 12, "dark"),
                ("cluster", 36.9, 17.0, 1.1, 0), ("fir", 32.3, 17.2, 1., 2),
                ("round", 20.4, 17.4, 1.05, 3), ("cluster", 22.6, 17.5, 1.1, 2), ("fir", 51.6, 18.8, 1.1, 0), ("fir", 52.4, 19.0, .9, 3), ("round", 56.6, 18.6, 1., 1),
                ("cluster", 14.2, 12.0, 1.1, 0), ("round", 16.4, 12.2, .95, 1), ("poplar", 33.4, 12.8, 1., 3), ("round", 35.0, 12.8, 1.1, 2), ("fir", 46.4, 12.2, 1.1, 1), ("fir", 47.3, 12.4, 1.3, 3), ("round", 58.6, 11.8, 1., 0),
                ("round", 4.6, 6.8, 1.05, 0), ("fir", 17.0, 6.9, 1.2, 3), ("cluster", 28.0, 7.2, 1.1, 1), ("round", 41.0, 7.8, 1.1, 3), ("cluster", 42.8, 7.8, 1.1, 0), ("fir", 55.4, 7.0, 1.1, 2),
                ("hedge", 44.8, 49.0, 19.6, .17, 3), ("hedge", 25.6, 30.4, 20.6, .17, 0), ("hedge", 54.4, 59.0, 21.0, .17, 3), ("hedge", 18.4, 23.0, 15.0, .17, 0),
                ("hedge", 31.4, 35.6, 14.8, .17, 3), ("hedge", 1.0, 5.4, 5.0, .17, 3), ("hedge", 36.6, 41.0, 5.4, .17, 0),
                ("fence", 12.4, 16.6, 11.0, 0., .34), ("fence", 48.4, 52.8, 16.6, 0., .34),
                ("sheep", 13.4, 11.5, 1., 10), ("sheep", 14.9, 11.7, 1., 175), ("sheep", 16.0, 11.3, .95, 20),
                ("sheep", 19.6, 21.9, 1., 5), ("sheep", 20.7, 22.2, 1., 170), ("sheep", 49.8, 17.4, 1., 185), ("sheep", 51.0, 17.1, 1., 12), ("sheep", 53.6, 17.6, .95, 20),
                ("sheep", 43.4, 6.4, 1., 8), ("sheep", 44.6, 6.0, .95, 178)]),
)

MARGIN = 64  # extra pixels rendered on both sides, blended into each other so that the strip tiles

# cloth colours: (colour, how often). print: light colour of the prints, ink: how strongly they show, jitter: lighter and darker patches,
# glow: light that leaks out of the seams
_NIGHT = dict(sheen=.35, sheen_tint="#c8d4ff")
_DAWN = dict(sheen=.35, sheen_tint="#ffe2b8", glow_colour="#ffc36a", thread_glow=.25)
CLOTH = dict(
    # colour pairs numb, awake
    trees=[("#78aeb2", "#f8d0a0"), ("#8f9dc8", "#fbddac"), ("#a08db8", "#f7c6a4"), ("#7499b4", "#f3d8a4"), ("#b1bfdc", "#fde6c4")],
    sheep=("#c3c8e2", "#fff0d6"),
    mid=dict(
        numb=dict(cloth=[("#6b7b9a", 3), ("#566692", 3), ("#4f858c", 3), ("#74648c", 1.6), ("#a3b0c4", 1.2), ("#465480", 2.4), ("#8a88b0", 1), ("#4d7c9a", 2)],
                  print="#b9c3e0", thread="#8f9dc6", lane="#9fabc6", ink=.55, jitter=.14, **_NIGHT),
        awake=dict(cloth=[("#f8c377", 3), ("#f8b482", 3), ("#fbd2a2", 2.4), ("#fde9c4", 1.8), ("#f0a565", 1.8), ("#f2c4b2", 1), ("#ecc070", 1.4)],
                   print="#fff0d0", thread="#ffd899", lane="#fdeccb", ink=.5, jitter=.12, glow=.9, **_DAWN)),
    near=dict(
        sheep=("#a0a6c8", "#eecaa4"),  # less pale than in the distance: the only cream thing down here is the hero
        numb=dict(cloth=[("#5f6f90", 3), ("#4f5f8a", 3), ("#46747e", 2.6), ("#665a80", 1.6), ("#7f8cab", 1), ("#44527c", 2.6)],
                  print="#98a4c6", thread="#7d8ab4", lane="#7c88a6", ink=.4, jitter=.09, **_NIGHT),
        awake=dict(cloth=[("#f2b36c", 3), ("#f0a878", 3), ("#f5c490", 2.2), ("#f7d9ae", 1), ("#e89a5e", 2), ("#e8b0a0", 1)],
                   print="#ffe6bd", thread="#ffcf88", lane="#f8dcae", ink=.35, jitter=.08, glow=.8, **_DAWN)),
    far=dict(
        numb=dict(cloth=[("#6b7b9a", 3), ("#566692", 3), ("#4f858c", 2.6), ("#74648c", 1.7), ("#a3b0c4", 1.2), ("#4b5983", 2.2), ("#8a88b0", 1), ("#4d7c9a", 1.6)],
                  print="#b9c3e0", thread="#a3b0d6", lane="#a9b4cc", ink=.5, jitter=.14, **_NIGHT),
        awake=dict(cloth=[("#f8c377", 3), ("#f8b482", 3), ("#fbd2a2", 2.4), ("#fde9c4", 1.8), ("#f0a565", 1.8), ("#f2c4b2", 1), ("#ecc070", 1.4)],
                   print="#fff0d0", thread="#ffe3ac", lane="#fdeccb", ink=.45, jitter=.12, glow=.9, **_DAWN)),
)

# suns: azimuth (0 = right, 90 = behind), elevation, strength, colour, size in degrees. sky: see bl.sky
LIGHT = dict(
    numb=dict(suns=[(4, 16, 5.6, "#ffb488", 7.), (62, 9, 8, "#ffac7c", 4.)],
              sky=[(-.2, "#20284c", .5), (.05, "#4a62a4", .55), (.45, "#5580cc", .65), (1., "#5580d0", .75)],
              glow=[(10, 8, 40, "#ffa080", .3), (170, 40, 50, "#4a88d8", .45)], sky_strength=.95),
    awake=dict(suns=[(-8, 24, 5.2, "#ffcf90", 7.), (62, 10, 3., "#ffe0a8", 4.)],
               sky=[(-.2, "#a06890", .7), (.05, "#ffa8a8", .7), (.45, "#e0a0d0", .7), (1., "#c4a8f0", .7)],
               glow=[(10, 8, 40, "#ffb870", .4)], sky_strength=.9),
)

# haze_depth: starts at depth, full at depth, amount, height over which the ground mist thins out, amount of ground mist
# shadows, lights: tints that are multiplied in, at dark and at bright places
GRADE = dict(
    mid=dict(
        numb=dict(film=.25, exposure=1.5, saturation=1.04, contrast=1.08, bloom=(.35, 1.2, 14.), shadows="#b4c8f6", lights="#fff0de", haze="#8b93c6", haze_depth=(-2., 11., .24, 1.1, .34)),
        awake=dict(film=1., exposure=.78, saturation=.94, shadows="#ffd9ee", lights="#fff2ea", haze="#ffcbb0", haze_depth=(-2., 11., .22, 1.1, .3))),
    near=dict(
        numb=dict(film=.25, exposure=.95, saturation=1., shadows="#b4c8f6", lights="#fff0de", haze="#5d66a0", haze_depth=(-2., 7., .12, .8, .25)),
        awake=dict(film=1., exposure=.74, saturation=.81, shadows="#f4d6f0", lights="#fff0e6", haze="#eab8a0", haze_depth=(-3., 7., .18, .8, .24))),
    far=dict(
        numb=dict(film=.25, exposure=1.6, saturation=.95, bloom=(.5, 1.2, 7.), shadows="#b4c8f6", lights="#fff0de", haze="#a49cca", haze_depth=(-22., 26., .46, 1.8, .34)),
        awake=dict(film=1., exposure=.82, saturation=.92, shadows="#fdd8f0", lights="#fff0ea", haze="#f5c0b0", haze_depth=(-22., 26., .48, 1.8, .36))),
)

SPRITES = dict(
    sheep=dict(film=.6, exposure=1.42, saturation=.9, knee=.6, white=.97),
    tree=dict(film=.6, exposure=1.3, saturation=.9, knee=.6, white=.97),
    cottage=dict(film=.6, exposure=1.3, saturation=.95, knee=.6, white=.98),
    hedge=dict(film=.6, exposure=1.3, saturation=.9, knee=.6, white=.97),
    cloud=dict(film=1., exposure=1.35, saturation=.8, contrast=.6, pivot=.86, knee=.8, white=1.),
    clock=dict(film=1., exposure=1., knee=.7, white=1.),
    clock_moon=dict(film=1., exposure=1., knee=.7, white=1., halo=("#fff0cf", .2832, .16, .34)),
)

# neutral light for everything that gets tinted by the game: soft key from the upper right, pale cool fill from the left
STUDIO = dict(suns=[(-38, 38, 2.5, "#fff3e2", 12.), (55, 22, 1.6, "#fff0dc", 8.)],
              sky=[(-1., "#b8a8a8", .42), (-.1, "#c8c0c8", .5), (.3, "#d8deea", .62), (1., "#e4ecff", .75)],
              glow=[(160, 30, 45, "#cfdcff", .25)], sky_strength=.85)
