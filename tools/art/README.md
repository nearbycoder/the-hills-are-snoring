# The picture studios

Every picture in the game is made by these scripts: modelled, sewn and lit by code, rendered with Blender's Cycles or computed with numpy. No foreign models, textures or photographs.

| folder | makes | delivers to |
|---|---|---|
| `fabric` | the cloth one walks on: quilt, skin, flannel, ribbon | straight to the game, `Art/fabric` |
| `giant` | the sleeper: the mountain range that is a body, face, hands | `.work/art/full/giant` |
| `land` | hills, trees, sheep, the alarm clock moon, clouds | `.work/art/full/land` |
| `props` | buttons, pins, springs, zips, haberdashery, breakfast | `.work/art/full/props` |
| `ui/kit` | everything on the screen: tins, seats, signs, keys, the title, Oi | `.work/ui/kit/parts` |
| `pack` | squeezes all of it into the sheets the game loads | `game/Assets/Resources/Art` |

After a change, run the studio and then `tools/art/pack/all.sh` (`world`, `ui` or both). It needs a Python 3 with numpy, scipy and Pillow in `PYTHON`; the studios also need Blender 5.3.
`.work/` is not in the repository: a fresh checkout has the finished sheets, and the studios make the rest again in an hour or two on a fast Mac.
The look itself is described in [docs/ART.md](../../docs/ART.md) and [docs/UI.md](../../docs/UI.md).
