#!/usr/bin/env python3
"""
Puts the browser version together: tools/web/play.py --desktop WEB_BUILD [--phone PHONE_BUILD] --audio AUDIO --out OUT

Takes the page in tools/web/page, the builds (tools/build.sh Web WebPhone) and the sounds (tools/web/audio.py). Files that can change carry a piece of their checksum in the name, so
that no browser ever mixes an old file with a new one. builds.json tells the page what they are called and how large they are.
"""
import argparse, hashlib, json, pathlib, re, shutil

R = pathlib.Path(__file__).resolve().parents[2]
KINDS = {"data": ".data.gz", "framework": ".framework.js.gz", "code": ".wasm.gz", "loader": ".loader.js"}


def short(*files):
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()[:10]


def build(name, folder, out):
    found, to = {}, out / name; to.mkdir()
    for kind, end in KINDS.items():
        fit = [f for f in (folder / "Build").iterdir() if f.name.endswith(end)]
        assert len(fit) == 1, f"{folder}: {len(fit)} files end in {end}"
        f = fit[0]; new = f"{kind}-{short(f)}{'.js' if kind == 'loader' else '.gz'}"; shutil.copy2(f, to / new); found[kind] = [f"{name}/{new}", f.stat().st_size]
    return found


if __name__ == "__main__":
    p = argparse.ArgumentParser(); [p.add_argument(a, type=pathlib.Path, required=a != "--phone") for a in ("--desktop", "--phone", "--audio", "--out")]; a = p.parse_args()
    if a.out.exists():
        assert (a.out / "builds.json").exists(), f"{a.out} is something else"
        shutil.rmtree(a.out)
    shutil.copytree(R / "tools/web/page", a.out, ignore=shutil.ignore_patterns(".DS_Store"))
    sounds = sorted(a.audio.iterdir()); audio = f"audio-{short(*sounds)}"; (a.out / audio).mkdir(); [shutil.copy2(f, a.out / audio / f.name) for f in sounds]
    builds = {n: build(n, d, a.out) for n, d in (("desktop", a.desktop), ("phone", a.phone)) if d}
    version = re.search(r'Version = "([^"]+)"', (R / "game/Assets/Editor/Setup.cs").read_text())[1]
    (a.out / "builds.json").write_text(json.dumps({"version": version, "audio": audio + "/", "builds": builds}, indent=1))
    page = a.out / "index.html"; html = page.read_text(); v = short(*(a.out / n for n in ("style.css", "cover.js", "boot.js")))      # the page's own code, too
    for n in ("style.css", "cover.js", "boot.js"): assert html.count(f'"{n}"') == 1; html = html.replace(f'"{n}"', f'"{n}?{v}"')
    page.write_text(html); big = max((f for f in a.out.rglob("*") if f.is_file()), key=lambda f: f.stat().st_size); assert big.stat().st_size < 100e6, f"{big} is too large for GitHub"
    for n, b in builds.items(): print(f"{n}: " + ", ".join(f"{k} {s / 1e6:.2f} MB" for k, (_, s) in b.items()))
    print(f"{audio}: {sum(f.stat().st_size for f in sounds) / 1e6:.1f} MB, everything {sum(f.stat().st_size for f in a.out.rglob('*') if f.is_file()) / 1e6:.1f} MB, version {version}")
