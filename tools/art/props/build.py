"""Builds the props. Run inside Blender:

    blender -b --factory-startup -P tools/art/props/build.py -- [names or groups] [--draft] [--spp 160] [--cpu] [--keep]

Groups: play, sew, breakfast, all (and lab: material tests). --draft renders at half resolution with few samples to .work/art/props/draft/.
--keep also saves a .blend next to the raw render, to look around in.
"""
import importlib
import json
import os
import sys
import time
import traceback

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import develop  # noqa: E402
import mats  # noqa: E402
import registry  # noqa: E402
import studio  # noqa: E402

OUT = os.path.join(studio.REPO, ".work", "art", "full", "props")
DRAFT = os.path.join(studio.WORK, "draft")


def load():
    for m in ("play", "sew", "breakfast", "lab"):
        if os.path.exists(os.path.join(HERE, m + ".py")):
            importlib.import_module(m)


def merge_json(path, key, val):
    d = {}
    if os.path.exists(path):
        d = json.load(open(path))
    d[key] = val
    order = list(registry.PROPS)
    d = {k: d[k] for k in sorted(d, key=lambda k: order.index(k) if k in order else 999)}
    tmp = path + f".{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, path)


def build(p, draft, spp, keep):
    t0 = time.time()
    draft = draft or p.group == "lab"      # material tests never reach the game
    np.random.seed(7)
    studio.reset()
    lk = dict(p.light)
    studio.light(**lk)
    mats.G.loop = p.loop
    mats.G.dust = p.dust
    info = p.fn(*p.args) or {}
    bpy.context.view_layer.update()
    w, h = p.px
    left, bottom, scale = -p.w / 2, p.bottom, 1.0
    if p.fit:
        # fill the frame up to the margin, keep the proportions
        lo, hi = studio.bounds(p.pitch)
        mg = p.margin / studio.PPT
        sx = (hi[0] - lo[0]) / (w / studio.PPT - 2 * mg)
        sy = (hi[1] - lo[1]) / (h / studio.PPT - 2 * mg)
        scale = max(sx, sy)
        W, H = w / studio.PPT * scale, h / studio.PPT * scale
        left = (lo[0] + hi[0]) / 2 - W / 2
        bottom = lo[1] - mg * scale if p.anchor == "bottom" else (lo[1] + hi[1]) / 2 - H / 2
        print(f"FIT {p.name}: object {hi[0]-lo[0]:.3f} x {hi[1]-lo[1]:.3f}, scale {1/scale:.3f}, "
              f"slack x {1-sx/scale:.1%} y {1-sy/scale:.1%}, bottom {lo[1]:.3f}", flush=True)
    studio.camera(w, h, p.pitch, left, bottom, scale)
    if keep:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(studio.WORK, p.name + ".blend"))
    q = 0.5 if draft else 1.0
    raw = studio.render(p.name if not draft else "draft_" + p.name, w, h, spp or (40 if draft else p.spp), q, glass=p.tone.get("glass", False))
    W, H = w / studio.PPT * scale, h / studio.PPT * scale
    foot = info.get("foot", p.foot)
    if p.pivot:
        piv = p.pivot
    else:
        piv = ((info.get("foot_x", 0.0) - left) / W, (foot - bottom) / H)
    e = {"px": [w, h], "tiles": [round(w / studio.PPT, 4), round(h / studio.PPT, 4)], "pivot": [round(float(piv[0]), 4), round(float(piv[1]), 4)]}
    for k, v in info.items():
        if k.startswith("y_"):      # heights in tiles above the bottom edge
            e[k[2:]] = round(float((v - bottom) / scale), 4)
        elif k.startswith("x_"):
            e[k[2:]] = round(float((v - left) / scale), 4)
        elif k not in ("foot", "foot_x"):
            e[k] = v
    e.update(p.note)
    if draft:
        develop.finish(raw, os.path.join(DRAFT, p.name + ".png"), w, h, p.tiles, **p.tone)
        merge_json(os.path.join(DRAFT, "props.json"), p.name, e)
    else:
        develop.finish(raw, os.path.join(OUT, p.name + ".png"), w, h, p.tiles, **p.tone)
        merge_json(os.path.join(OUT, "props.json"), p.name, e)
        merge_json(os.path.join(studio.RAW, "meta.json"), p.name, {"w": w, "h": h, "tiles": list(p.tiles), "tone": p.tone})
    print(f"DONE {p.name} {w}x{h} pivot {e['pivot']} in {time.time()-t0:.1f}s", flush=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in a
    keep = "--keep" in a
    studio.GPU = "--cpu" not in a
    spp = int(a[a.index("--spp") + 1]) if "--spp" in a else 0
    names = [x for i, x in enumerate(a) if not x.startswith("--") and not (i and a[i - 1] == "--spp")]
    load()
    todo = []
    for n in names or ["all"]:
        todo += [p for p in registry.PROPS.values() if p.name == n or p.group == n or (n == "all" and p.group != "lab")
                 or (n.endswith("*") and p.name.startswith(n[:-1]))]
    if not todo:
        print("nothing matches", names)
    for p in todo:
        try:
            build(p, draft, spp, keep)
        except Exception:
            print("FAILED", p.name)
            traceback.print_exc()


main()
