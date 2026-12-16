#!/usr/bin/env python3
"""
The moving pictures at the top of the repository, out of the clips for the website: tools/site/readme.py CLIPS [OUT = docs/pictures [name ...]]

CLIPS is what tools/film.sh has written. Needs ffmpeg, Pillow and some patience.
"""
import pathlib
import subprocess
import sys

from PIL import Image

# clip: name here, first and last second, width, pictures a second, quality
PLAN = {
    "wake": ("hero", 0, 99, 1000, 15, 60),
    "run": ("run", 0, 99, 640, 20, 50),
    "line": ("line", 0.5, 4.5, 480, 15, 45),
    "lean": ("lean", 0.5, 4.5, 480, 15, 45),
    "bold": ("bold", 0.5, 4.5, 480, 15, 45),
    "back": ("back", 0.5, 4.5, 480, 15, 45),
}

src = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parents[2] / "docs" / "pictures"
for clip, (name, a, b, wide, fps, q) in PLAN.items():
    if len(sys.argv) > 3 and name not in sys.argv[3:]:
        continue
    high = round(wide * 9 / 32) * 2
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(a), "-to", str(b), "-i", str(src / f"{clip}.mp4"), "-vf", f"fps={fps},scale={wide}:{high}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        check=True,
        capture_output=True,
    ).stdout
    size = wide * high * 3
    frames = [Image.frombytes("RGB", (wide, high), raw[i:i + size]) for i in range(0, len(raw), size)]
    to = out / f"{name}.webp"
    frames[0].save(to, save_all=True, append_images=frames[1:], duration=1000 // fps, loop=0, quality=q, method=6, kmin=3, kmax=fps)
    print(f"{to.name}: {len(frames)} pictures, {wide} x {high}, {to.stat().st_size // 1024} KB")
