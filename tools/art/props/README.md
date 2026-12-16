# Props

Buttons, pins, springs, pillows, zips, haberdashery and breakfast: 59 sprites, all modelled by code and photographed in one little studio.
Results: `.work/art/full/props/*.png` and `props.json`; `tools/art/pack/all.sh` squeezes them into the game's sheets. Everything in between goes to `.work/art/props/`.

## How to run

Blender 5.3 with Cycles on the GPU (Metal), from the root of the repository:

```
blender -b --factory-startup -P tools/art/props/build.py -- all                  # everything: 10 minutes, or 25 if the GPU is shared
blender -b --factory-startup -P tools/art/props/build.py -- play                 # one group: play, sew, breakfast
blender -b --factory-startup -P tools/art/props/build.py -- pins_a cup zip*      # some props
blender -b --factory-startup -P tools/art/props/build.py -- teapot --draft       # quick look: half size, 40 samples, to .work/art/props/draft
```

`--spp 64` sets the samples, `--cpu` leaves the GPU alone (good for quick drafts while somebody else is rendering), `--keep` saves a `.blend` to look around in. Python 3 with Pillow, numpy and scipy for the rest:

```
python tools/art/props/sheet.py                      # contact sheet of everything -> .work/art/props/sheet.png
python tools/art/props/sheet.py --draft teapot       # some of them, full size and at 54 px per tile -> look.png
python tools/art/props/mock.py button pins_a+pins_b  # in a fake game screen, numb and awake -> mock.png
python tools/art/props/check.py --readme             # sizes, borders, seams, props.json; rewrites the table below
python tools/art/props/develop.py                    # tone curve and reduction again, without rendering
```

## What is where

| file | what it does |
|---|---|
| `studio.py` | the scene: painted surroundings, sun, orthographic camera, render. 1 Blender unit = 1 tile |
| `mats.py` | cotton, felt, wool, enamel, steel, wood, paper … and the small pictures they use |
| `shapes.py` | meshes, lathe, yarn and knitting, distance fields to meshes, cloth, fuzz |
| `play.py`, `sew.py`, `breakfast.py` | the props, one function each |
| `registry.py` | `@prop(name, width, height, …)`: size in tiles, camera pitch, how the object sits in its frame |
| `build.py` | builds, renders, develops, writes `props.json` |
| `develop.py` | linear render → tone curve → reduction (2:1, windowed sinc) → colour bleed → PNG. numpy only |
| `lab.py` | balls of every material, to tune the light: `build.py -- lab`, always a draft |
| `sheet.py`, `mock.py`, `check.py` | looking and checking, see above |

**Light.** Warm window with a cross in it at the upper right, warm rim from behind on the right, tall cool strip on the left, soft cool ceiling, dark room behind the camera.
Shiny things see a brighter version of the surroundings than matt things do, so steel and enamel sparkle without burning out the cloth.
The ground is invisible: it only throws back light and darkens the foot of things. `light={"front": 0..1}` turns the key light towards the camera for things that show us their flat side.

**Colour.** Mint only on things that help (spring, pillow, zip, pull, cup), hot pink only on pins, no gold anywhere. Haberdashery is duller and a little dusty, breakfast is glossier.

**Careful:** never give hair curves (`fuzz`, `hairs`) a material with subsurface light. Cycles on Metal then hangs for ever. `fibre` is the material for them.

## Conventions

- 128 pixels per tile, 8 bit, straight alpha, colour bled outwards. The outermost pixels are empty, except where a sprite tiles (`tiles_x`, `tiles_y` in the JSON).
- `pivot` is 0..1 from the left and from the bottom.
  - Things that stand: centre of the foot line, a little behind their front edge, so that they seem to sink into the soft ground.
  - Things that fill a cell or float (`pillow_*`, `zip_*`, `loose`, `xstitch`, `pull`): middle of the lower edge. `bean`: centre.
  - Things that hang (`sock_*`, `tag`): the point they hang from.
- `top` is the height of the surface to stand on, in tiles above the **lower edge of the picture** (not above the pivot).
  Example: the upper edge of `loose` is flush with the top of its cell if the sprite is put at cell centre + (0, 0.5 - `top`).
- `spring_base`, `spring_coil`, `spring_top` share one frame; drawn on top of each other they are `spring`. The coil runs from `coil_from` to `coil_to`. Scale the coil vertically round the pivot by `s` and lift the top by `0.645 * (s - 1)`.
- `zip_open_l` and `zip_open_r` share the frame of `zip_closed`. The teeth reach across the middle, so start with the halves 0.15 tiles apart or more.
- `scissors` and `needle` are cut off at the ground line. `jam` and `milk` are half transparent where you look through empty glass.
- `button` and `button_down` are nearly neutral: multiply with the tint.

## Sprites

<!-- table -->

### Things the player touches

| name | pixels | tiles | pivot | also in props.json |
|---|---|---|---|---|
| `button` | 358 × 141 | 2.8 × 1.1 | 0.500, 0.087 | `top` 0.627 |
| `button_down` | 371 × 102 | 2.9 × 0.8 | 0.500, 0.133 | `top` 0.441 |
| `button_alarm` | 512 × 282 | 4 × 2.2 | 0.500, 0.082 | `top` 1.563 |
| `pins_a` | 128 × 122 | 1 × 0.95 | 0.500, 0.029 |  |
| `pins_b` | 128 × 122 | 1 × 0.95 | 0.500, 0.029 |  |
| `pins_c` | 128 × 122 | 1 × 0.95 | 0.500, 0.029 |  |
| `spring` | 128 × 128 | 1 × 1 | 0.500, 0.052 | `coil_from` 0.196, `coil_to` 0.697, `top` 0.913 |
| `spring_base` | 128 × 128 | 1 × 1 | 0.500, 0.052 | `coil_from` 0.196, `coil_to` 0.697, `top` 0.913 |
| `spring_coil` | 128 × 128 | 1 × 1 | 0.500, 0.052 | `coil_from` 0.196, `coil_to` 0.697, `top` 0.913 |
| `spring_top` | 128 × 128 | 1 × 1 | 0.500, 0.052 | `coil_from` 0.196, `coil_to` 0.697, `top` 0.913 |
| `pillow_2` | 256 × 102 | 2 × 0.8 | 0.500, 0.000 | `top` 0.773 |
| `pillow_3` | 384 × 102 | 3 × 0.8 | 0.500, 0.000 | `top` 0.772 |
| `pillow_4` | 512 × 102 | 4 × 0.8 | 0.500, 0.000 | `top` 0.772 |
| `pillow_5` | 640 × 102 | 5 × 0.8 | 0.500, 0.000 | `top` 0.770 |
| `zip_closed` | 128 × 128 | 1 × 1 | 0.500, 0.000 | `tiles_y` true |
| `zip_open_l` | 128 × 128 | 1 × 1 | 0.500, 0.000 | `tiles_y` true |
| `zip_open_r` | 128 × 128 | 1 × 1 | 0.500, 0.000 | `tiles_y` true |
| `pull` | 128 × 154 | 1 × 1.2 | 0.500, 0.000 |  |
| `cup` | 141 × 128 | 1.1 × 1 | 0.420, 0.049 |  |
| `bean` | 51 × 51 | 0.4 × 0.4 | 0.500, 0.500 |  |
| `loose` | 128 × 90 | 1 × 0.7 | 0.500, 0.000 | `top` 0.665, `tiles_x` true |
| `xstitch` | 128 × 128 | 1 × 1 | 0.500, 0.000 |  |

### Haberdashery

| name | pixels | tiles | pivot | also in props.json |
|---|---|---|---|---|
| `hem_a` | 384 × 154 | 3 × 1.2 | 0.495, 0.040 |  |
| `hem_b` | 384 × 154 | 3 × 1.2 | 0.457, 0.036 |  |
| `spool_a` | 205 × 256 | 1.6 × 2 | 0.465, 0.048 |  |
| `spool_b` | 205 × 256 | 1.6 × 2 | 0.526, 0.051 |  |
| `spool_c` | 205 × 256 | 1.6 × 2 | 0.514, 0.053 |  |
| `thimble` | 154 × 179 | 1.2 × 1.4 | 0.500, 0.044 |  |
| `tape` | 307 × 205 | 2.4 × 1.6 | 0.529, 0.111 |  |
| `scissors` | 256 × 512 | 2 × 4 | 0.486, 0.008 |  |
| `needle` | 128 × 640 | 1 × 5 | 0.465, 0.014 |  |
| `tomato` | 282 × 230 | 2.2 × 1.8 | 0.450, 0.034 |  |
| `yarn_a` | 256 × 230 | 2 × 1.8 | 0.475, 0.058 |  |
| `yarn_b` | 256 × 230 | 2 × 1.8 | 0.497, 0.061 |  |
| `bobbin` | 128 × 128 | 1 × 1 | 0.508, 0.064 |  |
| `safetypin` | 256 × 102 | 2 × 0.8 | 0.504, 0.072 |  |
| `hook` | 77 × 512 | 0.6 × 4 | 0.339, 0.023 |  |
| `peg` | 64 × 141 | 0.5 × 1.1 | 0.500, 0.053 |  |
| `sock_a` | 154 × 230 | 1.2 × 1.8 | 0.489, 0.811 | `note` hangs: the pivot is on the line |
| `sock_b` | 154 × 230 | 1.2 × 1.8 | 0.514, 0.812 | `note` hangs: the pivot is on the line |
| `tin` | 435 × 282 | 3.4 × 2.2 | 0.500, 0.062 |  |
| `tin_open` | 435 × 282 | 3.4 × 2.2 | 0.500, 0.059 |  |
| `lamp` | 384 × 640 | 3 × 5 | 0.348, 0.015 |  |
| `book` | 512 × 205 | 4 × 1.6 | 0.505, 0.090 | `top` 1.359 |
| `tag` | 205 × 307 | 1.6 × 2.4 | 0.492, 0.971 | `note` hangs: the pivot is the end of the string |
| `signpost` | 256 × 384 | 2 × 3 | 0.503, 0.044 |  |

### Breakfast

| name | pixels | tiles | pivot | also in props.json |
|---|---|---|---|---|
| `toast` | 512 × 102 | 4 × 0.8 | 0.502, 0.074 | `top` 0.567 |
| `toast_stack` | 512 × 256 | 4 × 2 | 0.500, 0.036 | `top` 1.529 |
| `jam` | 256 × 333 | 2 × 2.6 | 0.498, 0.011 |  |
| `egg` | 205 × 307 | 1.6 × 2.4 | 0.500, 0.010 |  |
| `teapot` | 512 × 384 | 4 × 3 | 0.495, 0.011 |  |
| `teacup` | 307 × 205 | 2.4 × 1.6 | 0.500, 0.016 |  |
| `butter` | 384 × 179 | 3 × 1.4 | 0.500, 0.034 |  |
| `spoon` | 512 × 90 | 4 × 0.7 | 0.490, 0.087 |  |
| `pancakes` | 512 × 282 | 4 × 2.2 | 0.500, 0.073 | `top` 1.627 |
| `bowl` | 435 × 230 | 3.4 × 1.8 | 0.476, 0.053 |  |
| `cloche` | 435 × 307 | 3.4 × 2.4 | 0.500, 0.024 |  |
| `milk` | 179 × 384 | 1.4 × 3 | 0.500, 0.005 |  |
| `napkin` | 384 × 128 | 3 × 1 | 0.502, 0.059 | `top` 0.738 |

<!-- /table -->
