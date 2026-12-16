# The look

**One sentence:** a sewing-box diorama photographed at dusk, with crisp flat type running over it.

Think of a real, hand-made miniature: quilted cotton with visible weave and puckered seams, felt, pom-poms, glass-headed pins, a steel spring, a glossy sewing button. A low, soft sun from the **right**, cool blue fill from the left and above,
gentle shadows, a little glow inside the cloth. Chunky, rounded, a bit naive. Charming before realistic. It has to read at a glance on a phone.

Everything is made here, with code: Blender (Cycles), Python with numpy, and HLSL. No downloaded pictures, textures or models. The scripts are in [tools/art](../tools/art/README.md), each studio with a page of its own.

## Colours mean something

- **Gold** = tingles and the crowd, nothing else.
- **Hot pink `#FF3D7F`** = it hurts. Nothing harmless is hot pink.
- **Mint `#5FE0B0`** = it helps you move: springs, zip pulls, pillows, breath.
- **Cream `#FFF2D8`** = labels, buttons and Oi. You can use this.
- **Numb** ground is cool: slate, indigo, dusty teal, plum. **Awake** ground is warm: honey, apricot, peach, cream, with light leaking out of the stitches.

The palettes of the halls are in `game/Assets/Scripts/Game/Look.cs`.

## Scale

One tile is the height of a low step. Oi is 1.2 tiles tall. The screen shows about 36 × 20 tiles, so one tile is 54 pixels on a 1080p screen and 108 on a 4K one.
Sprites are made with 128 pixels per tile, the cloth with 64. The sheets the game loads are squeezed to what a 4K screen can show (`tools/art/pack`).

Pictures are 8-bit PNG with straight alpha. The colour runs on a few pixels under transparent edges, so that filtering never shows a dark or white fringe.

## The ground

The terrain is not a picture. `Terrain.shader` mixes tileable maps with the palette of the hall, so the maps hold **shape and information, not colours**. Each cloth is two pictures of 2048 × 2048 that repeat in both directions and cover 32 × 32 tiles:

| | R | G | B | A |
|---|---|---|---|---|
| `<cloth>_shape` | normal, right | normal, up | height | thread: stitches, yarn, cord |
| `<cloth>_patch` | closeness to a seam | printed pattern | occlusion | number of the patch, k × 17 |

1. `quilt`, outside: crooked patches two to five tiles across, like fields seen from a hill, with a few pieced blocks as treats. Every patch is **stuffed**: the wrinkles come from a simulation of cloth that is held down along its seams. Eighteen prints.
2. `skin`, under the covers: soft matte clay with freckles, goosebumps and one sticking plaster. No pores, no veins, nothing realistic.
3. `flannel`, in the morning: the giant's pyjamas, wandering stripes, flat-felled seams, a pocket, darns.

`RoomView.cs` works out the outline of a map from its ASCII tiles (a distance field, `Sdf.cs`); the shader rounds the corners with it, sews the piping along the edge and swells one shape out of the other when goosebumps rise. Where Reflexes run, the ground wakes up and turns from numb to awake.

## The background

Three layers of hills, each in two states with the same outline (`_numb` and `_awake`), tiling sideways. The nearer, the darker and the calmer, because people play in front of it. Pom-pom trees, chenille hedges, matchstick fences, a felt cottage with one lit window, knitted sheep.

All three rows lie in the same warm evening air (`_Haze` in `Backdrop.cs`). It is there for the player: the ground Oi runs on is dark blue, and in front of dark blue hills nobody would find it.

The **giant** lies along the horizon, feet at the left, head on an enormous pillow at the right, covered up to the chest, so that toes, shins, knees and belly look like one more range of hills. It is gentle, heavy, huge, of no particular sex or age, and must never look creepy: no teeth, no wet eyes, no realistic skin.

The **moon** is a pale enamel dial. At first sight a full moon, at second sight an alarm clock.

Under the covers the sky is the underside of the quilt with lamplight behind it. Act 3 is full sunrise.

## Things

One object per file, warm light from the upper right, transparent background, a strong outline. Each has to be recognised at 54 pixels.
Pins have hot pink glass heads. Bed springs have a mint cushion. Pillows have mint piping. The haberdashery that stands around (spools, thimbles, scissors, the biscuit tin that never has biscuits in it) belongs to the giant's sewing box. The breakfast in the dream is a little glossier and more colourful than everything else.

## Light on top

`Grade.asset` adds a little bloom. Stitches glow where the ground is awake, finishes throw sparks of thread, and goosebumps ripple through the cloth as a wave of light. Everything that flashes or shakes can be turned down in the settings.

## A trap

Every value a material sets has to be declared twice in its shader: in `Properties` and inside of `CBUFFER_START(UnityPerMaterial)`. Unity 7000.0.0b1 does not complain about missing ones, but on Metal, Vulkan and WebGL a material then borrows the value of another one with the same shader, depending on what was drawn just before.
