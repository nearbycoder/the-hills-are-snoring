"""Packs small photographs onto one sheet.

    python sheet.py <out without ending> <folder> [<folder> ...] [--only a,b*,c] [--not d*] [--scale 0.6,big*=0.4] [--shade a*,b] [--bake c*] [--edge d*] [--max 4096]

Every folder has a parts.json: {"name": {"px": [w, h], "origin": [x, y] (0..1 from the lower left), "adv": tiles, "border": [l, b, r, t] (pixels)}}.
A props.json ("pivot" instead of "origin") is understood as well, and pictures that are in neither have their origin in the middle of the lower edge.
Writes <out>.png and <out>.json for game/Assets/Scripts/Game/Sheet.cs. Transparent pixels get the colour of their nearest neighbour, so that
nothing dark or bright bleeds in at the edges when the picture is drawn smaller.

--scale   makes everything smaller; the sizes in tiles stay the same. name=number: another scale for some of them
--shade   adds a second, soft picture "<name>~" with the shadow a thing throws on what is behind it; the game draws it first
--bake    puts that shadow into the picture itself, for things that never lie on top of each other
--edge    pictures that are laid edge to edge: their outermost pixels are repeated around them, so that no seam shows
"""
import fnmatch
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

PAD = 8
PPT = 128
SHADOW = (14, 8, 33)                                 # plum, never black
SHADE = dict(dx=-0.07, dy=-0.15, blur=0.15, k=0.50)     # in tiles: light comes from the upper right


def trim(im, limit=2):
    """Cuts away empty borders. Returns the picture and how much was cut at the left and at the bottom."""
    a = np.asarray(im)[..., 3] > limit
    if not a.any():
        return im, 0, 0
    ys, xs = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0))
    x0, x1, y0, y1 = xs[0], xs[-1] + 1, ys[0], ys[-1] + 1
    return im.crop((x0, y0, x1, y1)), int(x0), int(im.height - y1)


def bleed(a, reach=PAD):
    """Colour of the nearest solid pixel under everything that is nearly transparent."""
    solid = a[..., 3] > 24
    if solid.all() or not solid.any():
        return a
    d, (i, j) = distance_transform_edt(~solid, return_indices=True)
    out = a.copy()
    m = ~solid & (d <= reach * 2)
    out[m, :3] = a[i[m], j[m], :3]
    return out


def small(im, k):
    """Reduced with premultiplied colours, so that the edges stay clean."""
    if k == 1:
        return im
    a = np.asarray(im, np.float32) / 255
    a = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)
    w, h = max(1, round(im.width * k)), max(1, round(im.height * k))
    b = np.stack([np.asarray(Image.fromarray(a[..., i]).resize((w, h), Image.Resampling.LANCZOS)) for i in range(4)], -1)
    al = np.clip(b[..., 3:], 0, 1)
    return Image.fromarray((np.concatenate([np.clip(b[..., :3] / np.maximum(al, 1e-4), 0, 1), al], -1) * 255 + 0.5).astype(np.uint8))


def shadow(im, ppt, soft=1.0):
    """Coverage of the shadow on a larger canvas; returns it and the margin in pixels."""
    a = np.asarray(im, np.float32)[..., 3] / 255
    m = int(np.ceil((SHADE["blur"] * soft * 3 + max(abs(SHADE["dx"]), abs(SHADE["dy"]))) * ppt)) + 1
    s = gaussian_filter(np.pad(a, m), SHADE["blur"] * soft * ppt) * SHADE["k"]
    return np.roll(s, (-round(SHADE["dy"] * ppt), round(SHADE["dx"] * ppt)), (0, 1)), m


def scales(s):
    """"0.6,big*=0.4" as a function from a name to its scale."""
    parts = [q.split("=") for q in s.split(",") if q]
    common = next((float(q[0]) for q in parts if len(q) == 1), 1.0)
    special = [(q[0], float(q[1])) for q in parts if len(q) == 2]
    return lambda name: next((v for pat, v in special if fnmatch.fnmatchcase(name, pat)), common)


def listing(folder):
    meta = {}
    for file in ("props.json", "parts.json"):
        p = os.path.join(folder, file)
        if os.path.exists(p):
            meta.update(json.load(open(p)))
    for f in os.listdir(folder):
        if f.endswith(".png"):
            m = meta.setdefault(f[:-4], {"origin": [0.5, 0]})
            if "origin" not in m and "pivot" in m:
                m["origin"] = m["pivot"]
    return meta


def load(folders, only, without, scale_of, shade, bake):
    hit = lambda name, pats: any(fnmatch.fnmatchcase(name, q) for q in pats)
    cuts = []
    for f in folders:
        meta = listing(f)
        for name in sorted(meta):
            p = os.path.join(f, name + ".png")
            if only and not hit(name, only) or hit(name, without) or not os.path.exists(p):
                continue
            m, scale = meta[name], scale_of(name)
            im = Image.open(p).convert("RGBA")
            w, h = im.size
            ox, oy = m.get("origin", [0.5, 0.5])
            ox, oy = ox * w, oy * h
            border = [b * scale for b in m["border"]] if m.get("border") else None
            im = small(im, scale)
            ox, oy = ox * im.width / w, oy * im.height / h
            ppt = PPT * scale
            if hit(name, bake):
                s, q = shadow(im, ppt)
                a = np.pad(np.asarray(im, np.float32) / 255, ((q, q), (q, q), (0, 0)))
                al = a[..., 3:] + s[..., None] * (1 - a[..., 3:])
                c = (a[..., :3] * a[..., 3:] + np.array(SHADOW) / 255 * s[..., None] * (1 - a[..., 3:])) / np.maximum(al, 1e-4)
                im = Image.fromarray((np.concatenate([np.clip(c, 0, 1), al], -1) * 255 + 0.5).astype(np.uint8))
                ox, oy = ox + q, oy + q
                border = [b + q for b in border] if border else None
            if not border:
                im, dx, dy = trim(im)
                ox, oy = ox - dx, oy - dy
            cuts.append({"name": name, "im": im, "ox": ox, "oy": oy, "adv": m.get("adv", 0) or 0, "border": border or [0, 0, 0, 0], "ppt": ppt, "cw": w / PPT, "ch": h / PPT})
            if hit(name, shade):        # soft things need few pixels
                k = 0.25
                tiny = small(im, k)
                s, q = shadow(tiny, ppt * k)
                al = Image.fromarray((np.concatenate([np.broadcast_to(np.array(SHADOW, np.float32), s.shape + (3,)), s[..., None] * 255], -1) + 0.5).astype(np.uint8))
                cuts.append({"name": name + "~", "im": al, "ox": ox * tiny.width / im.width + q, "oy": oy * tiny.height / im.height + q, "adv": 0, "border": [0, 0, 0, 0], "ppt": ppt * k})
    return cuts


def pack(cuts, limit):
    """Shelves, tallest first, in the smallest sheet that holds everything."""
    order = sorted(cuts, key=lambda c: (-c["im"].height, -c["im"].width))
    area = sum((c["im"].width + PAD) * (c["im"].height + PAD) for c in cuts)
    sizes = [(w, h) for w in (256, 512, 1024, 2048, 4096) for h in (256, 512, 1024, 2048, 4096) if w <= limit and h <= limit and w * h >= area and max(w, h) <= 2 * min(w, h)]
    for W, H in sorted(sizes, key=lambda s: s[0] * s[1]):
        # every shelf keeps what is left of its height: small pieces fill the gaps below shorter ones
        free, ok, top = [], True, PAD
        for c in order:
            w, h = c["im"].width + PAD, c["im"].height + PAD
            best = None
            for i, (fx, fy, fw, fh) in enumerate(free):
                if w <= fw and h <= fh and (best is None or fh < free[best][3] or fh == free[best][3] and fw < free[best][2]):
                    best = i
            if best is None:
                if top + h > H or w + PAD > W:
                    ok = False
                    break
                free.append((PAD, top, W - PAD, h))
                top += h
                best = len(free) - 1
            fx, fy, fw, fh = free.pop(best)
            c["x"], c["y"] = fx, fy
            if fw - w > PAD:
                free.append((fx + w, fy, fw - w, fh))
            if fh - h > PAD:
                free.append((fx, fy + h, w, fh - h))
        if ok:
            return W, H
    raise SystemExit("does not fit on a sheet of %d pixels (%.1f million needed)" % (limit, area / 1e6))


def main():
    a = sys.argv[1:]

    def take(flag, default):
        if flag not in a:
            return default
        i = a.index(flag)
        v = a[i + 1]
        del a[i:i + 2]
        return v
    names = lambda s: [q for q in s.split(",") if q]
    only, without, shade, bake, edge = (names(take(f, "")) for f in ("--only", "--not", "--shade", "--bake", "--edge"))
    scale, limit = scales(take("--scale", "1")), int(take("--max", 4096))
    size = "--size" in a        # also write how large the whole canvas was, in tiles
    a = [q for q in a if q != "--size"]
    out, folders = a[0], a[1:]
    cuts = load(folders, only, without, scale, shade, bake)
    W, H = pack(cuts, limit)
    sheet = np.zeros((H, W, 4), np.uint8)
    rows, around = [], []
    for c in cuts:
        im = np.asarray(c["im"])
        h, w = im.shape[:2]
        x, y = c["x"], c["y"]
        sheet[y:y + h, x:x + w] = im
        if any(fnmatch.fnmatchcase(c["name"], q) for q in edge):
            around.append((x, y, w, h))
        l, b, r, t = (round(v, 1) for v in c["border"])
        row = {"name": c["name"], "x": x, "y": H - y - h, "w": w, "h": h, "ox": round(c["ox"], 2), "oy": round(c["oy"], 2), "adv": round(c["adv"], 4), "ppt": round(c["ppt"], 3), "l": l, "b": b, "r": r, "t": t}
        rows.append({**row, "cw": round(c["cw"], 4), "ch": round(c["ch"], 4)} if size and "cw" in c else row)
    sheet = bleed(sheet)
    for x, y, w, h in around:
        for k in range(1, PAD // 2 + 1):
            sheet[y - k, x:x + w], sheet[y + h + k - 1, x:x + w] = sheet[y, x:x + w], sheet[y + h - 1, x:x + w]
        for k in range(1, PAD // 2 + 1):
            sheet[y - 4:y + h + 4, x - k], sheet[y - 4:y + h + 4, x + w + k - 1] = sheet[y - 4:y + h + 4, x], sheet[y - 4:y + h + 4, x + w - 1]
    Image.fromarray(sheet).save(out + ".png")
    json.dump({"w": W, "h": H, "cuts": sorted(rows, key=lambda r: r["name"])}, open(out + ".json", "w"), indent=0)
    print(f"{len(rows)} pictures on {W} x {H}: {out}.png")


main()
