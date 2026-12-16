"""Checks the delivered sprites against docs/ART.md (needs Pillow, numpy and scipy).

    python check.py             sizes, borders, colour under transparent edges, seams, props.json
    python check.py --readme    and also rewrites the table in README.md
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, ".work", "art", "full", "props")
PPT = 128

SPEC = [    # title, {name: (w, h) in tiles}; copied from the brief, not from the scripts
    ("Things the player touches", {
        "button": (2.8, 1.1), "button_down": (2.9, .8), "button_alarm": (4, 2.2), "pins_a": (1, .95), "pins_b": (1, .95), "pins_c": (1, .95),
        "spring": (1, 1), "spring_base": (1, 1), "spring_coil": (1, 1), "spring_top": (1, 1), "pillow_2": (2, .8), "pillow_3": (3, .8), "pillow_4": (4, .8), "pillow_5": (5, .8),
        "zip_closed": (1, 1), "zip_open_l": (1, 1), "zip_open_r": (1, 1), "pull": (1, 1.2), "cup": (1.1, 1), "bean": (.4, .4), "loose": (1, .7), "xstitch": (1, 1)}),
    ("Haberdashery", {
        "hem_a": (3, 1.2), "hem_b": (3, 1.2), "spool_a": (1.6, 2), "spool_b": (1.6, 2), "spool_c": (1.6, 2), "thimble": (1.2, 1.4), "tape": (2.4, 1.6), "scissors": (2, 4), "needle": (1, 5),
        "tomato": (2.2, 1.8), "yarn_a": (2, 1.8), "yarn_b": (2, 1.8), "bobbin": (1, 1), "safetypin": (2, .8), "hook": (.6, 4), "peg": (.5, 1.1), "sock_a": (1.2, 1.8), "sock_b": (1.2, 1.8),
        "tin": (3.4, 2.2), "tin_open": (3.4, 2.2), "lamp": (3, 5), "book": (4, 1.6), "tag": (1.6, 2.4), "signpost": (2, 3)}),
    ("Breakfast", {
        "toast": (4, .8), "toast_stack": (4, 2), "jam": (2, 2.6), "egg": (1.6, 2.4), "teapot": (4, 3), "teacup": (2.4, 1.6), "butter": (3, 1.4), "spoon": (4, .7), "pancakes": (4, 2.2),
        "bowl": (3.4, 1.8), "cloche": (3.4, 2.4), "milk": (1.4, 3), "napkin": (3, 1)}),
]
TILES = {"zip_closed": "y", "zip_open_l": "y", "zip_open_r": "y", "loose": "x"}


def check(name, size, meta):
    bad = []
    im = Image.open(os.path.join(OUT, name + ".png"))
    if im.mode != "RGBA":
        return ["mode " + im.mode]
    want = tuple(int(round(v * PPT)) for v in size)
    if im.size != want:
        bad.append(f"size {im.size}, wanted {want}")
    p = np.asarray(im).astype(int)
    a, c = p[..., 3], p[..., :3]
    t = TILES.get(name, "")
    if "y" not in t and max(a[0].max(), a[-1].max()) > 0:
        bad.append("touches the upper or lower border")
    if "x" not in t and max(a[:, 0].max(), a[:, -1].max()) > 0:
        bad.append("touches the left or right border")
    # what lies under transparent pixels next to the picture has to look like the picture around there
    solid = (a > 70)[..., None]
    near = (a < 8) & ndi.binary_dilation(a > 8, iterations=3)
    mode = ["wrap" if k in t else "nearest" for k in "yx"] + ["nearest"]
    lo = ndi.minimum_filter(np.where(solid, c, 255), (15, 15, 1), mode=mode)
    hi = ndi.maximum_filter(np.where(solid, c, 0), (15, 15, 1), mode=mode)
    d = np.where(hi >= lo, np.maximum(lo - c, c - hi), 0).max(-1)[near]
    if len(d) and np.percentile(d, 99) > 24:
        bad.append(f"colour fringe: {np.percentile(d, 99):.0f} of 255 outside the colours of the edge")
    # seams: the step across the border must look like any other step inside
    for ax, k in ((0, "y"), (1, "x")):
        if k in t:
            q = np.moveaxis(p * (p[..., 3:] / 255.0), ax, 0)
            steps = np.abs(np.diff(q, axis=0)).mean((1, 2))
            s = np.abs(q[0] - q[-1]).mean()
            if s > np.percentile(steps, 99) * 1.15:
                bad.append(f"seam in {k}: {s:.1f}, inside at most {np.percentile(steps, 99):.1f}")
    m = meta.get(name)
    if not m:
        bad.append("not in props.json")
    elif not (0 <= m["pivot"][0] <= 1 and 0 <= m["pivot"][1] <= 1):
        bad.append(f"pivot {m['pivot']}")
    elif m["px"] != list(im.size) or abs(m["tiles"][0] - im.width / PPT) > 1e-3 or abs(m["tiles"][1] - im.height / PPT) > 1e-3:
        bad.append("props.json has another size")
    ys, xs = np.nonzero(a > 40)
    fill = (np.ptp(xs) + 1) / im.width, (np.ptp(ys) + 1) / im.height
    return bad, fill


def num(v):
    return f"{v:g}" if not isinstance(v, float) or abs(v - round(v, 3)) < 1e-9 else f"{v:.3f}"


def table(meta):
    out = []
    for title, group in SPEC:
        out += [f"### {title}", "", "| name | pixels | tiles | pivot | also in props.json |", "|---|---|---|---|---|"]
        for n, s in group.items():
            m = meta[n]
            ex = ", ".join(f"`{k}` {num(v) if not isinstance(v, (bool, str)) else str(v).lower() if isinstance(v, bool) else v}" for k, v in m.items() if k not in ("px", "tiles", "pivot"))
            out.append(f"| `{n}` | {m['px'][0]} × {m['px'][1]} | {s[0]:g} × {s[1]:g} | {m['pivot'][0]:.3f}, {m['pivot'][1]:.3f} | {ex} |")
        out.append("")
    return "\n".join(out)


def main():
    meta = json.load(open(os.path.join(OUT, "props.json")))
    names, wrong = [], 0
    for _, group in SPEC:
        for n, s in group.items():
            names.append(n)
            if not os.path.exists(os.path.join(OUT, n + ".png")):
                print(f"{n:13s} MISSING")
                wrong += 1
                continue
            r = check(n, s, meta)
            bad, fill = r if isinstance(r, tuple) else (r, (0, 0))
            wrong += bool(bad)
            print(f"{n:13s} {'ok' if not bad else 'BAD: ' + '; '.join(bad):50s} fills {fill[0]:.0%} x {fill[1]:.0%}")
    extra = sorted({f[:-4] for f in os.listdir(OUT) if f.endswith(".png")} - set(names))
    print(f"{len(names)} sprites, {wrong} with problems" + (f", not in the brief: {extra}" if extra else ""))
    if "--readme" in sys.argv:
        p = os.path.join(HERE, "README.md")
        s = open(p).read()
        a, b = "<!-- table -->", "<!-- /table -->"
        s = s[:s.index(a) + len(a)] + "\n\n" + table(meta) + "\n" + s[s.index(b):]
        open(p, "w").write(s)
        print("README.md: table rewritten")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
