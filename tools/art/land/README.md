# Land

The countryside behind the courses: three rows of quilted hills, clouds, the moon that is a clock, sheep, trees. 22 pictures, all modelled, sewn, knitted and lit by code.
Results: `.work/art/full/land/*.png`; `tools/art/pack/all.sh` squeezes them into the game's sheets. Everything in between goes to `.work/art/land/` (about 2 GB in `cache/`, safe to delete).

## How to run

Blender 5.3 with Cycles on the GPU (Metal), a C compiler, and a Python 3 with numpy, scipy and Pillow. From the root of the repository:

```
export PYTHON=python3                                                            # the one with numpy, scipy and Pillow
tools/art/land/all.sh                                                            # everything
tools/art/land/build.sh mid                                                      # one row of hills, both states: mid, near, far
tools/art/land/build.sh mid .25 32                                               # quick look: quarter size, 32 samples, to .work/art/land/draft
SKIP_FIELD=1 tools/art/land/build.sh mid                                         # same cloth as last time, only render and grade again
$PYTHON tools/art/land/finish.py mid                                             # only grade again (haze, colours, seam): seconds
blender -b --factory-startup -P tools/art/land/clock.py  -- --scale 1 --samples 160
blender -b --factory-startup -P tools/art/land/sheep.py  -- --scale 1 --samples 160
blender -b --factory-startup -P tools/art/land/single.py -- --scale 1 --samples 160 --only tree_a,hedge
blender -b --factory-startup -P tools/art/land/clouds.py -- --scale 1 --samples 160
$PYTHON tools/art/land/sprites.py clock_moon sheep_stand tree_a hedge cloud_a    # raw render -> finished picture, by name
$PYTHON tools/art/land/sheet.py                                                  # checks sizes, borders, alpha, seams; contact sheet -> sheet.png
$PYTHON tools/art/land/screen.py shot.png 1 half 40                              # mock-up of the game: course, numb | awake | half | morning, camera x
```

A row of hills at full size took 6 to 10 minutes on an M5 Max on which other people were rendering too.

## What comes out

| file | pixels | tiles | where it is held |
|---|---|---|---|
| `hills_far_numb`, `hills_far_awake` | 4096 × 1024 | 46 × 11.5 | lower edge; tiles horizontally |
| `hills_mid_numb`, `hills_mid_awake` | 4096 × 1024 | 52 × 13 | lower edge; tiles horizontally |
| `hills_near_numb`, `hills_near_awake` | 4096 × 1024 | 58 × 14.5 | lower edge; tiles horizontally |
| `cloud_a`, `cloud_b`, `cloud_c`, `cloud_d` | 1024 × 512 | 8 × 4 | anywhere, they float |
| `clock_moon`, `clock_bells` | 1024 × 1024 | 8 × 8 | centre of the picture = centre of the dial (4.5 tiles wide) |
| `clock_hour`, `clock_minute` | 1024 × 1024 | 8 × 8 | centre of the picture = axis of the hands, they point up |
| `sheep_stand`, `sheep_sleep` | 512 × 384 | 4 × 3 | middle of the lower edge, feet .07 tile above it; faces right |
| `sheep_jump` | 512 × 384 | 4 × 3 | same frame, in the air |
| `tree_a`, `tree_b`, `tree_c` | 512 × 768 | 4 × 6 | middle of the lower edge, foot .09 tile above it |
| `cottage` | 512 × 512 | 4 × 4 | middle of the lower edge, front corner .04 tile above it |
| `hedge` | 1024 × 256 | 8 × 2 | middle of the lower edge, foot .07 tile above it |

The size of the hills in tiles is the engine's choice (`Backdrop.cs`), everything else is 128 pixels per tile.

**Hills.** `_numb` and `_awake` have identical alpha, so they can be faded into each other. Silhouettes, measured from the lower edge at the sizes above: far 6.8 to 10.4 tiles, mid 8.2 to 12.1, near 6.6 to 12.8.
The lowest 16 rows of every strip are nothing but mist: they can be repeated downwards where a course lies deeper than the strip. With the 1.22 by which `Layer.shader` brightens the awake strips nothing burns out at dusk. In the morning scenery, where there is no tint, red goes up to 8 % over the top in the far and middle strips; it hardly shows, and a factor of 1.1 would avoid it.

**Clock.** Draw `clock_bells` behind `clock_moon` (same frame, the moon hides its middle), then the hour hand, then the minute hand. Without the bells it is a full moon. The glow round the moon is in the alpha.

**Tints.** Trees, cottage, hedge, sheep and clouds are pale and neutral: multiply. Blue hour about (.60, .64, .86), awake about (1, .80, .62). A multiplied window cannot shine; if a cottage has to glow at night, put a small soft light over its window.

## How it is made

| file | what it does |
|---|---|
| `layers.py` | **all decisions**: hills, patches, lanes, what stands where, cloth colours, lights, grades. Start here |
| `field.py` | hills → crooked fields that follow the slope → patches, prints, stitches, as arrays. numpy and scipy |
| `quilt.c`, `quilt.py` | blows the patchwork up: a small cloth solver with sewn seams, so that the puckers are real folds |
| `prints.py` | printed cotton: stripes, dots, flowers, stars, waves … |
| `props.py` | pom-pom trees, felt firs, chenille hedges, match fences, cottage, washing line, hill sheep. Colours for both states in one go |
| `yarn.py` | plied yarn and stockinette on any egg |
| `hills.py` | puts a row of hills together in Blender and renders it in both lights |
| `clock.py`, `sheep.py`, `single.py`, `clouds.py` | the single pictures. Clouds are real volumes with 64,000 combed hairs |
| `finish.py`, `sprites.py` | linear render → haze → grade → seamless → colour bleed → PNG |
| `sheet.py`, `screen.py`, `crop.py`, `peek.py`, `guide.py`, `sketch.py` | looking at things. `guide.py` draws the coordinates for placing things over a render, `sketch.py` previews a landscape without Blender |
| `bl.py`, `exr.py` | helpers |

**Tiling.** Hills, cloth and stitches are periodic. The scene stands there four times, the camera is orthographic, and 64 extra pixels on each side are blended into the opposite end.

**Two lights, one scene.** Every colour is stored twice. `use_state()` switches all of them, the lights change, nothing moves: both renders fit to the pixel.
Numb: low last sun from the right, everything else blue; one window is lit. Awake: higher sun, and the seams glow.

**Staying behind.** The nearer the row, the bigger and plainer its patches, the weaker its prints, the darker its colours; distance is done with haze. Near sheep are duller than far ones, because the only cream thing down there is the hero.
No gold and no hot pink anywhere: awake cloth is honey, apricot and peach.
