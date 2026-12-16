# fabric: the cloth everything is played on

Everything here is computed by these scripts. No downloads, no foreign textures, fonts or models.

## Run

    PYTHON=/path/to/python ./build.sh          all of it, about 5 minutes on a free machine

or one at a time (Python 3 with numpy, scipy and Pillow; `-I` works):

    python -I quilt.py   [--test] [--quick] [--seed 7]
    python -I skin.py    [--test]
    python -I flannel.py [--test] [--quick]
    python -I small.py   [--work]
    python -I preview.py quilt --course 2 --state wave [--work] [--map r01.txt x0 y0] [--full]
    python -I sheet.py

`--test`, `--quick` and `--work` read or write `.work/art/fabric` instead of the game folder. `FABRIC_WORKERS` sets the number of threads (10).

## What comes out

In `game/Assets/Resources/Art/fabric`:

| file | pixels | size in the game | pivot, repeat |
|---|---|---|---|
| `quilt_shape`, `quilt_patch` | 2048 x 2048 | 32 x 32 tiles, 64 px per tile | none; repeats both ways |
| `flannel_shape`, `flannel_patch` | 2048 x 2048 | 32 x 32 tiles | none; repeats both ways |
| `skin_shape`, `skin_patch` | 2048 x 2048 | 32 x 32 tiles | none; repeats both ways |
| `ribbon` | 512 x 64, alpha | 4 x .5 tiles | upper edge; repeats sideways |

### Channels

`_shape`: R, G normal (above .5 faces right, above .5 faces up), B height, A thread.

`_patch`: R closeness to a seam, G print, B occlusion, **A patch number**. That is how Terrain, Covers and Veil read it; compressed
formats keep alpha apart, so the numbers survive. The files carry the PNG note `packed`. Please do not renumber them: the numbers are a
colour plan. Inside the scripts the order is still R number, A seam; `common.save_patch` and `load_patch` swap.

A patch number is always k * 17 (k = 0..15), because the shader snaps to fifteenths and draws palette colour, ink and lightness from it:

    k        0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
    colour   0  1  0  1  0  1  0  1  0  1  0  1  2  1  2  1        (0, 1, 2 = first, second, third of the palette)
    ink      +  -  -  -  -  -  -  +  +  +  +  +  +  -  -  -        (+ print is lighter than the cloth, - darker)

The shaders read the number once, point sampled. That leaves two flaws that no map can repair: borders between two numbers are not antialiased, and in windows lower than
about 900 pixels the number comes from an averaged mip level, where 2 next to 12 becomes 7. Both disappear when a shader reads the four neighbouring texels at level 0
(`SAMPLE_TEXTURE2D_LOD(_Patch, sampler_PointRepeat, ..., 0)`), works out the colour for each and blends the four with the bilinear weights.

If the three hash formulas in the shaders change, `dress.hash_id`, `preview.hash_id` and the constants at the top of `flannel.py` and `skin.py` have to change with them.

## How it is made

* `quilt_layout`, `layout`: 219 crooked patches packed on a torus, with eight pieced blocks; `dress`: who gets which colour (neighbours differ), print, grain, stitches.
* `drape`: a sheet of cloth on stuffing (Foeppl-von Karman plate, solved with FFTs, so it repeats by itself). Seams and stitches hold it down and sideways; all puckers and
  wrinkles come from that. `quilt.drape_quilt` adjusts the stuffing of every patch until it is full enough.
* `micro`: cotton and twill, prints that travel with the cloth, two-ply sewing thread, occlusion, normals. `prints`: eighteen block prints (run it for a sampler).
* `flannel`: three panels with flat-felled seams, sculpted folds relaxed by the same solver, pocket, buttonholes, patches, darns. Flannel uses three numbers only: blue 8, white 15,
  soft blue 12. The shader cannot soften the border between two numbers, so a thin line of ink does it.
* `skin`: pads of clay, freckles in families (one of them shaped like a heart), goosebumps with a few hairs growing out of them, five thumbprints, one sticking plaster.
  Patch number 4 everywhere, 5 on the plaster.
* `preview`: port of `Terrain.shader` to numpy, for judging without Unity.

## Knobs worth knowing

* plumper or flatter quilt: `puff`, deeper seams: `tuck` in `micro.finish`, more gathers: `gs`; other countryside: `--seed`
* flannel folds: `amp`, `count`, `warp` in `sculpt`; stripe widths in `stripes`
* skin: `steep` and `width` in `pads`, strength of goosebumps and thumbprints in the line that sums `Hm`
