"""Renders one layer of hills in Blender, both lighting states.

    blender -b --factory-startup -P hills.py -- mid [--scale .25] [--samples 64] [--state numb,awake]

Reads cache/<layer>.npz (field.py), writes cache/<layer>_<state>.exr for finish.py."""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import bl
import props as P
from bl import lin
from layers import LAYERS, LIGHT, CLOTH, MARGIN

ap = argparse.ArgumentParser()
ap.add_argument("layer")
ap.add_argument("--scale", type=float, default=.25)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--state", default="numb,awake")
a = ap.parse_args(bl.argv())
L = LAYERS[a.layer]
D = np.load(os.path.join(bl.CACHE, a.layer + ".npz"))
W, R, Y0 = D["meta"]
R = int(R)

pxw, pxh = 4096 + 2 * MARGIN, 1024
S = bl.start(int(pxw * a.scale), int(pxh * a.scale), a.samples)
unit = W / 4096  # world units per pixel
pitch = math.radians(L["pitch"])
# the camera sees v = z cos + y sin, from v0 at the bottom edge to v0 + height
vc = L["v0"] + pxh * unit / 2
fwd = np.array([0, math.cos(pitch), -math.sin(pitch)])
up = np.array([0, math.sin(pitch), math.cos(pitch)])
loc = up * vc - fwd * 60 + np.array([W / 2, 0, 0])
bl.ortho(S, loc, L["pitch"], pxw * unit)


# ---------------------------------------------------------------- cloth

def patch_colours(state):
    """Base and print colour of every patch."""
    pal = CLOTH[a.layer][state]
    h = D["hue"]
    base = np.array([lin(c) for c, _ in pal["cloth"]])
    w = np.array([p for _, p in pal["cloth"]], float)
    edges = np.cumsum(w) / w.sum()
    pick = np.searchsorted(edges, (h % 9973) / 9973.)
    pick = np.clip(pick, 0, len(base) - 1)
    pale = np.argsort(base @ [.2126, .7152, .0722])[-2:]  # the two palest cloths would swallow a lane
    pick = np.where(D["beside"] & np.isin(pick, pale), np.argmax(w), pick)
    c = base[pick]
    jitter = 1 + pal["jitter"] * (D["tone"] * 2 - 1)
    c = c * jitter[:, None]
    c[D["lanes"]] = lin(pal["lane"])
    other = base[(pick + 1 + (h // 9973) % (len(base) - 1)) % len(base)]
    light = np.array(lin(pal["print"]))
    k = pal["ink"]
    ink = np.where(((h // 31) % 3 == 0)[:, None], other * .6 + c * .4, light * .55 + c * .45)
    return c, c * (1 - k) + ink * k


pos = D["pos"]
ny, nx = pos.shape[1:]
co = np.concatenate([pos, pos[:, :, :1] + np.array([W, 0, 0], np.float32)[:, None, None]], 2).transpose(1, 2, 0).reshape(-1, 3)
i, j = np.meshgrid(np.arange(nx), np.arange(ny - 1))
v = (j * (nx + 1) + i).ravel()
faces = np.stack([v, v + 1, v + nx + 2, v + nx + 1], 1)


def close(m):
    return np.concatenate([m, m[:, :1]], 1).reshape(-1, *m.shape[2:])


lab, d, cover = D["lab"], D["d"], D["cover"]
attrs = dict(seam=close(np.exp(-d / .05)))
for st in ("numb", "awake"):
    c, ink = patch_colours(st)
    attrs["col_" + st] = close(c[lab] * (1 - cover[..., None]) + ink[lab] * cover[..., None])
quilt = bl.mesh("quilt", co, faces, **attrs)


def cloth_material(state):
    m, n, out = bl.material("cloth_" + state)
    pal = CLOTH[a.layer][state]
    col = n.attr("col_" + state, True)
    tex = n.add("ShaderNodeTexCoord")
    noise = n.add("ShaderNodeTexNoise", Vector=tex.outputs["Object"], Scale=L.get("slub", 38.), Detail=3., Roughness=.6)
    bump = n.add("ShaderNodeBump", Strength=.25, Distance=.02, Height=noise.outputs[0])
    p = n.add("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=.95, Normal=bump.outputs[0])
    p.inputs["Specular IOR Level"].default_value = .15
    p.inputs["Sheen Weight"].default_value = pal.get("sheen", .35)
    p.inputs["Sheen Roughness"].default_value = .45
    p.inputs["Sheen Tint"].default_value = (*lin(pal.get("sheen_tint", "#ffffff")), 1)
    if pal.get("glow"):
        g = n.math("POWER", n.attr("seam"), 1.5)
        n.set(p.inputs["Emission Color"], (*lin(pal["glow_colour"]), 1))
        n.set(p.inputs["Emission Strength"], n.math("MULTIPLY", g, pal["glow"]))
    n.set(out.inputs[0], p.outputs[0])
    return m


mats = {st: cloth_material(st) for st in ("numb", "awake")}
quilt.materials.append(mats["numb"])
COPIES = (-1, 0, 1, 2)


def put(data, loc=(0, 0, 0), rot=None, scale=None, numb=None, awake=None):
    """Places one thing, once per repeat of the strip."""
    for k in COPIES:
        ob = bl.put(S, data, loc=(loc[0] + k * W, loc[1], loc[2]), rot=rot, scale=scale)
        if numb:
            P.tint(ob, numb, awake)


put(quilt)
T = CLOTH[a.layer]
thread = bl.mesh("thread", D["thread_co"], D["thread_faces"])
thread.materials.append(P.yarn(T["numb"]["thread"], T["awake"]["thread"], 0., T["awake"].get("thread_glow", 0.)))
put(thread)


# ---------------------------------------------------------------- things standing around

def on_cloth(x, y):
    """Point on the inflated cloth above a plan position."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    r, c = np.clip((y - Y0) * R, 0, ny - 2), x * R
    i, j = np.floor(r).astype(int), np.floor(c).astype(int)
    fr, fc = r - i, c - j
    j0, j1 = j % nx, (j + 1) % nx
    z = pos[2]
    h = (z[i, j0] * (1 - fc) + z[i, j1] * fc) * (1 - fr) + (z[i + 1, j0] * (1 - fc) + z[i + 1, j1] * fc) * fr
    return np.stack([x, y, h], -1)


def row_line(x0, x1, y, n=160, shift=0.):
    """The furrow between two rows of fields that passes closest to (middle, y), from x0 to x1."""
    w, rows = D["w"], D["rows"]
    xs = np.linspace(x0, x1, n)
    cols = np.round(xs * R).astype(int) % nx
    mid = w[int((y - Y0) * R), cols[n // 2]]
    k = rows[np.abs(rows - mid).argmin()]
    ys = []
    last = y
    for c in cols[n // 2:]:
        at = np.nonzero((w[:-1, c] < k) & (w[1:, c] >= k))[0] / R + Y0
        last = at[np.abs(at - last).argmin()] if len(at) else last
        ys.append(last)
    last, left = ys[0], []
    for c in cols[: n // 2][::-1]:
        at = np.nonzero((w[:-1, c] < k) & (w[1:, c] >= k))[0] / R + Y0
        last = at[np.abs(at - last).argmin()] if len(at) else last
        left.append(last)
    ys = np.array(left[::-1] + ys) + shift
    ys = np.convolve(np.pad(ys, 6, mode="edge"), np.ones(13) / 13, "valid")
    return on_cloth(xs, ys)


rng = np.random.default_rng(L["seed"] + 40)
TREES = CLOTH["trees"]
fine = L.get("fine", 1.)  # more and thinner fibres in the near layer
variants = {}


def variant(kind):
    """A few different trees of each kind are enough."""
    if kind not in variants:
        n, per, r = int(900 * fine), 9, .0055 / math.sqrt(fine)
        make = dict(round=lambda s: P.tree_round(f"round{s}", seed=s, strands=n, per=per, radius=r),
                    cluster=lambda s: P.tree_cluster(f"cluster{s}", seed=s, strands=int(n * .6), per=per, radius=r),
                    poplar=lambda s: P.tree_poplar(f"poplar{s}", seed=s, strands=n, per=per, radius=r),
                    bush=lambda s: P.tree_round(f"bush{s}", R=.24, h=-.02, seed=s, strands=int(n * .5), per=per, radius=r, squash=(1.15, 1, .85)),
                    fir=lambda s: (P.tree_fir(f"fir{s}", seed=s),),
                    sheep=lambda s: ((P.sheep_knit if W < 50 else P.sheep_small)(f"sheep{s}", seed=s),))[kind]
        variants[kind] = [make(s) for s in range(1, 5 if kind != "fir" else 4)]
    v = variants[kind]
    return v[rng.integers(len(v))]


for t in L.get("things", []):
    kind, args = t[0], t[1:]
    if kind in ("round", "cluster", "poplar", "fir", "bush"):
        x, y, s, c = args
        numb, awake = TREES[c]
        p = on_cloth(x, y)
        spin = (rng.normal(0, .035), rng.normal(0, .035), rng.uniform(0, 6.28))
        for data in variant(kind):
            put(data, p - [0, 0, .03 * s], spin, s, numb, awake)
    elif kind == "sheep":
        x, y, s, turn = args
        for data in variant(kind):
            put(data, on_cloth(x, y) + [0, 0, .01], (rng.normal(0, .04), rng.normal(0, .03), math.radians(turn)), s, *T.get("sheep", CLOTH["sheep"]))
    elif kind == "cottage":
        x, y, s, turn, *dark = args
        for data in P.cottage("cottage", seed=3 + int(x), fine=fine, lit=not dark):
            put(data, on_cloth(x, y) - [0, 0, .02], (0, 0, math.radians(turn)), s, "#b9bbd8", "#fff2dc")
    elif kind == "hedge":
        x0, x1, y, r, c = args
        path = row_line(x0, x1, y) + [0, 0, r * .75]
        fib, tone = P.chenille(path, r, 1700 * fine, rng, int(x0 * 10), bumpy=.3)
        put(P.wool_data("hedge", fib, tone, .0055 / math.sqrt(fine)), numb=TREES[c][0], awake=TREES[c][1])
    elif kind == "fence":
        x0, x1, y, shift, high = args
        put(P.fence("fence", row_line(x0, x1, y, shift=shift), rng, high=high, gap=high * 1.1, r=high * .06))
    elif kind == "washing":
        put(P.washing_line("washing", on_cloth(*args[:2]), on_cloth(*args[2:]), np.random.default_rng(3)))
print("scene ready")


def light(lt):
    for ob in [o for o in S.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(ob)
    for s in lt["suns"]:
        bl.sun(S, *s[:3], lin(s[3]), s[4])
    bl.sky(S, lt["sky"], lt["glow"], lt["sky_strength"])


for st in a.state.split(","):
    quilt.materials[0] = mats[st]
    P.use_state(st)
    light(LIGHT[st])
    bl.render_exr(S, os.path.join(bl.CACHE, f"{a.layer}_{st}.exr"), passes=("z", "position"))
