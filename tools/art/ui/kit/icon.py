"""The picture on the home screen: Oi on a corner of the quilt where four patches meet. icon is the whole, icon_back and icon_fore are its two layers for phones that move them against each other."""
from kit import *
from stand import eye_mats, hero, night

S = 6.4             # the frame is S tiles wide, that is 1024 pixels
PATCHES = [("#4257B4", [(-4.4, 4.4), (0.55, 4.4), (0.30, 0.55), (-4.4, 0.95)]), ("#7B57B8", [(0.60, 4.4), (4.4, 4.4), (4.4, 0.10), (0.35, 0.50)]),
           ("#6A4AA4", [(-4.4, 0.90), (0.25, 0.50), (-0.35, -4.4), (-4.4, -4.4)]), ("#33458F", [(0.33, 0.45), (4.4, 0.05), (4.4, -4.4), (-0.30, -4.4)])]


def quilt():
    cream = wool("stitch", lin("#FFEFD0"), rnd=False, var=0.05)
    for i, (col, pts) in enumerate(PATCHES):
        s = polygon(pts, r=0.16)
        o = stuffed(f"patch{i}", s, 0.34, quilting(f"cloth{i}", lin(col), weave=15, bump=0.45, wrinkle=0.22, sheen=0.4), w=0.55, pucker=0.05, freq=2.6, seed=i + 3, plain=0.72, step=0.02, y=0.75)
        running(s, 0.36, cream, r=0.052, dash=0.44, gap=0.28, seed=i, surface=lambda x, z, s=s: 0.75 - 0.34 * edge(-s(x, z), 0.55) * 0.80 - 0.015)
    sheet("ground", rounded(12, 12, 0.1), lambda a, b, d, q, dm: 0 * d, felt("dark", lin("#141030")), step=0.2, y=0.86, back=0.02)


def oi():
    before = set(bpy.context.scene.objects)
    hero(plush("oi", lin("#FFFAF0"), var=0.012, glow=0.20), night(col="#17123C"), fibre("f1", lin("#FFFAF0")), eye_mats(), look=0.035, back=0.10)
    group([o for o in bpy.context.scene.objects if o not in before], loc=(0, 0, -2.42), scale=3.22)


def take(name, *what):
    stage(front=0.42, key=1.25)
    for w in what:
        w()
    snap(name, S, S, spp=96, scale=1024 / (S * PPT))


@part
def whole():
    take("icon", quilt, oi)


@part
def layers():
    take("icon_back", quilt)
    take("icon_fore", oi)
