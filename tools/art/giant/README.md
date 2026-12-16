# giant

The sleeping giant, modelled, dressed and lit by scripts: signed distance fields to meshes, a small cloth solver for the quilts, wool hair as Cycles curves, patchwork and stripes computed in numpy. Nothing is downloaded, nothing is painted by hand.

## Run

From the repository root, with Blender 5.3 (Cycles on the GPU, no other packages needed):

```
blender -b --factory-startup -P tools/art/giant/lying.py     -- [numb] [awake]
blender -b --factory-startup -P tools/art/giant/faces.py     -- [asleep] [smile] [blank] [awake]
blender -b --factory-startup -P tools/art/giant/hands.py     -- [slam] [open] [grip1] [grip2] [grip3]
blender -b --factory-startup -P tools/art/giant/standing.py  --
blender -b --factory-startup -P tools/art/giant/mountains.py --
```

Without names a script makes all of its pictures. More words after `--`:

| word | meaning |
|---|---|
| `scale=.25 samples=24` | a quick preview: only `.work/art/giant/raw/` is written, the game keeps its pictures. Only `scale=1.0` (the default) delivers |
| `fresh` | simulate cloth and hair again; otherwise they come from `.work/art/giant/cache/`. Needed after changes to poses, quilts or heads (or delete the one file in the cache) |
| `finish` | no rendering: grade, fade and colour bleed again from the raw pictures. They must have been rendered at full size; a smaller one is refused |
| `keep` | mountains only, for a Blender that still has the scene in it: new light, new picture |

A picture takes one to eight minutes on an M5 Max. Pictures land in `.work/art/full/giant/`; `tools/art/pack/all.sh` brings them into the game.

## Pictures

8-bit PNG, straight alpha, colour bled under the transparent edges. Tiles at 128 pixels per tile. Pivot: bottom centre for all of them.

| file | pixels | tiles | notes |
|---|---|---|---|
| `giant_numb`, `giant_awake` | 4096 x 1280 | 32 x 10 | same shapes, two lights. The mouth is at (.672, .80) of the picture, counted from the lower left; the eye at (.735, .76) |
| `face_asleep`, `face_smile`, `face_blank`, `face_awake` | 1536 x 1536 | 12 x 12 | same camera, they cross-fade. The shoulders fade out over the lowest eighth |
| `hand_grip_1`, `_2`, `_3` | 1536 x 1024 | 12 x 8 | looser to tighter; hand and camera stay, the quilt is pulled together. Fades at the sides and at the bottom |
| `hand_slam` | 2048 x 2048 | 16 x 16 | the sleeve fades at the top |
| `hand_open` | 2048 x 1280 | 16 x 10 | the sleeve fades towards the lower right corner |
| `giant_standing` | 2048 x 2048 | 16 x 16 | |
| `mountains_asleep` | 4096 x 1024 | 32 x 8 (the game shows 60 x 15) | **tiles sideways** and is filled with mist down to its lower edge, so that the edge can be stretched. All faces lie between 45 and 75 percent of the height: below that the hills stand in front, above that a low camera cuts off |

## Where things are

- `lying.py`, `faces.py`, `hands.py`, `standing.py`, `mountains.py`: one scene each, with its colours, light and camera.
- `lib/sdf.py` shapes, noise, meshing; `lib/geo.py` tubes, curves, fuzz, Blender objects; `lib/look.py` light, camera, render settings, node helper; `lib/mats.py` skin, cotton, wool, fibre.
- `lib/head.py`, `eyes.py`, `hair.py`, `hand.py`, `foot.py`, `body.py`: the giant. Proportions are the numbers at the top of each file and the arguments of `Head(...)`.
- `lib/portrait.py` the face with wig and collar, for close-ups; `lib/limbs.py` hand and sleeve; `lib/sleeper.py` the lying body with quilt, pillow and hair, also used for two of the mountains; `lib/tiny.py` trees and the cottage.
- `lib/quilt.py` the patchwork (patches, prints, seams, stitches), `lib/cloth.py` the solver, `lib/drape.py` quilt over body, `lib/parts.py` bindings, buttons, cuffs, sleeves.
- `lib/finish.py` the last step, `lib/env.py` paths, arguments, cache.
