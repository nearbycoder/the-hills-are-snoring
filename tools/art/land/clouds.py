"""Four clouds of cotton wool.

    blender -b --factory-startup -P clouds.py -- [--scale 1] [--samples 160] [--only a,b,c,d]

1024 x 512 pixels, 128 per unit. A cloud is a block of density (the wadding) with thousands of loose hairs combed over it.
Writes cache/cloud_*.exr; sprites.py finishes them."""
import argparse, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import openvdb
import bl
from bl import lin

# puffs: x, height, depth, radius. base: the height at which the wadding was pressed flat
CLOUDS = dict(
    a=dict(seed=3, base=-.92, lift=.22, puffs=[(-2.35, -.55, 0, .62), (-1.45, -.15, .1, .92), (-.35, .35, 0, 1.12), (.80, .10, -.1, 1.02), (1.75, -.28, .1, .80), (2.55, -.62, 0, .52), (.2, -.45, -.4, .85)]),
    b=dict(seed=7, base=-.62, lift=.08, puffs=[(-3.0, -.42, 0, .40), (-2.25, -.22, .1, .58), (-1.35, .02, 0, .74), (-.35, -.10, .1, .70), (.65, .16, 0, .82), (1.65, -.08, .1, .68), (2.50, -.28, 0, .52), (3.10, -.44, 0, .34)]),
    c=dict(seed=12, base=-.98, lift=.2, puffs=[(-1.45, -.50, 0, .72), (-.62, .12, .1, .98), (.42, .42, 0, 1.06), (1.28, -.22, -.1, .84), (1.92, -.66, 0, .48), (.1, -.5, -.3, .8)]),
    d=dict(seed=20, base=-.78, lift=.16, puffs=[(-2.95, -.50, 0, .36), (-2.15, -.30, 0, .56), (-1.30, .22, 0, .78), (-.40, .48, .1, .86), (.55, .02, 0, .82), (1.45, -.22, .1, .66), (2.20, .02, 0, .60), (2.92, -.42, 0, .40)]),
)
ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=1.)
ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--only", default="a,b,c,d")
ap.add_argument("--res", type=int, default=48)
a = ap.parse_args(bl.argv())
BOX = np.array([8.4, 3.6, 4.2])
N = (BOX * a.res / 8).round().astype(int) * 8
h = BOX / N


def noise(rng, cell, octaves=1, stretch=(1, 1, 1)):
    """Smooth periodic noise by filtering white noise, mean 0, spread 1. cell: size of its lumps in units."""
    f = [np.fft.fftfreq(n, d) for n, d in zip(N[:2], h[:2])] + [np.fft.rfftfreq(N[2], h[2])]
    k2 = sum((g.reshape([-1 if i == q else 1 for q in range(3)]) * s) ** 2 for i, (g, s) in enumerate(zip(f, stretch)))
    amp = sum(.5 ** o * np.exp(-k2 * (cell / 2 ** o) ** 2 * 2.2) * (cell / 2 ** o) ** 1.5 for o in range(octaves))
    v = np.fft.irfftn(np.fft.rfftn(rng.standard_normal(N, np.float32)) * amp, N, axes=(0, 1, 2)).astype(np.float32)
    return (v - v.mean()) / v.std()


def lookup(field, p):
    i = ((p + BOX / 2) / h).astype(int)
    i = np.clip(i, 0, N - 1)
    return field[..., i[:, 0], i[:, 1], i[:, 2]]


def wadding(spec):
    """Signed distance (negative inside) and density."""
    rng = np.random.default_rng(spec["seed"])
    x, y, z = np.meshgrid(*[(np.arange(n) + .5) * d - b / 2 for n, d, b in zip(N, h, BOX)], indexing="ij", sparse=True)
    warp = [noise(rng, 1.5) * .06 for _ in range(3)]
    x, y, z = x + warp[0], y + warp[1], z + warp[2]
    s = 0
    for cx, cz, cy, r in spec["puffs"]:
        q = np.sqrt((x - cx) ** 2 + ((y - cy) / .95) ** 2 + (z - cz) ** 2)
        s = s + np.exp(np.minimum(-(q - r) / .075, 60))
    d = -.075 * np.log(s + 1e-20)
    # round tufts pushing outwards, with creases between them
    d -= .115 * np.minimum(np.abs(noise(rng, .80)), 1.7) - .08
    d -= .070 * np.minimum(np.abs(noise(rng, .36)), 1.8) - .05
    under = spec["base"] + .07 * noise(rng, 1.1) - z
    d = np.maximum(d, under * .8 + .02 * np.abs(noise(rng, .3)))
    hairy = noise(rng, .10, 2, (1, 1, 1)) * .5 + noise(rng, .16, 1, (2.6, 1, .6)) * .5
    edge = -d + .055 * hairy
    rho = np.clip((edge + .02) / .26, 0, 1) ** 1.6
    rho *= 1 + .25 * hairy
    return d.astype(np.float32), np.maximum(rho, 0).astype(np.float32), rng


def hairs(d, rng, number):
    """Loose fibres that lie on the wadding, combed in wandering directions, a few of them standing off."""
    field = np.stack([noise(rng, .34) for _ in range(3)])
    g = np.stack(np.gradient(d, *h)).astype(np.float32)
    shell = np.flatnonzero((np.abs(d + .03) < .10).ravel())
    at = np.stack(np.unravel_index(rng.choice(shell, number), N), 1) * h - BOX / 2 + rng.uniform(0, 1, (number, 3)) * h
    m = 15
    step = rng.uniform(.010, .032, number)[:, None]
    stand = rng.uniform(0, 1, number)[:, None] ** 7 * .9
    own = rng.normal(0, .8, (number, 3))
    p, v = at.copy(), None
    out = np.zeros((number, m, 3), np.float32)
    for k in range(m):
        out[:, k] = p
        n = lookup(g, p).T
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-6
        f = lookup(field, p).T + own
        f -= n * (f * n).sum(1, keepdims=True) * .9
        dist = lookup(d, p)[:, None]
        f += n * (stand - np.clip(dist, -.2, .2) * 5 * (1 - stand))
        f /= np.linalg.norm(f, axis=1, keepdims=True) + 1e-6
        v = f if v is None else v * .5 + f * .5
        p = p + v * step
    return out


def materials():
    m, n, out = bl.material("wadding")
    t = n.add("ShaderNodeAttribute", dict(attribute_name="density")).outputs["Fac"]
    v = n.add("ShaderNodeVolumeScatter", Color=(.995, .995, .995), Density=n.math("MULTIPLY", t, 13.), Anisotropy=.2)
    n.set(out.inputs["Volume"], v.outputs[0])
    w, n, out = bl.material("hair")
    c = (.95, .95, .95)
    mix = n.add("ShaderNodeMixShader", _0=.5, _1=n.add("ShaderNodeBsdfDiffuse", Color=c).outputs[0], _2=n.add("ShaderNodeBsdfTranslucent", Color=c).outputs[0])
    n.set(out.inputs[0], mix.outputs[0])
    return m, w


for name in a.only.split(","):
    t0 = time.time()
    S = bl.start(int(1024 * a.scale), int(512 * a.scale), a.samples)
    c = S.cycles
    c.max_bounces, c.volume_bounces, c.diffuse_bounces, c.transmission_bounces = 40, 32, 10, 10
    c.adaptive_threshold = .02
    spec = CLOUDS[name]
    d, rho, rng = wadding(spec)
    grid = openvdb.FloatGrid()
    grid.copyFromArray(rho, tolerance=.002)
    grid.name = "density"
    tr = openvdb.createLinearTransform([[h[0], 0, 0, 0], [0, h[1], 0, 0], [0, 0, h[2], 0], [*(-BOX / 2), 1]])
    grid.transform = tr
    path = os.path.join(bl.CACHE, f"cloud_{name}.vdb")
    openvdb.write(path, [grid])
    vol = bpy.data.volumes.new("cloud")
    vol.filepath = path
    wad, hair = materials()
    vol.materials.append(wad)
    bl.put(S, vol)
    p = hairs(d, rng, 64000)
    keep = (np.abs(p[..., 0]) < 3.9).all(1) & (np.abs(p[..., 2]) < 1.9).all(1)
    p = p[keep]
    r = np.tile(.0015 * np.sin(np.linspace(.25, np.pi - .12, p.shape[1])) ** .6, len(p))
    bl.put(S, bl.fibres("hairs", p.reshape(-1, 3), np.full(len(p), p.shape[1]), r, hair))
    bl.ortho(S, (0, -30, spec.get("lift", 0.)), 0, 8.)
    bl.sun(S, -6, 36, 5.4, lin("#fff6ea"), 9)
    bl.sky(S, [(-1., "#969ab4", .6), (-.1, "#a8adc6", .7), (.3, "#bfc6db", .8), (1., "#dfe6f6", .95)], [], .85)
    print(f"cloud {name}: density {rho.shape}, {len(p)} hairs, {time.time() - t0:.1f}s")
    bl.render_exr(S, os.path.join(bl.CACHE, f"cloud_{name}.exr"))
    os.remove(path)
