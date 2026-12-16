#!/usr/bin/env python3
"""
Puts the trailer together: tools/site/trailer.py TAKES OUT.mp4 [--small SMALL.mp4] [--poster POSTER.webp]

TAKES is the folder that game/Assets/Editor/Film.cs has filled (tools/trailer.sh starts both): one folder of pictures for each take, sixty a second, and a list of the sounds the game made.
Every take is as long as its bars of music, so the cuts fall on the beat by themselves. The music is the game's own band, let in one by one. Needs numpy, scipy, Pillow and ffmpeg.
"""
import argparse, pathlib, random, re, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

R = pathlib.Path(__file__).resolve().parents[2]
AUDIO = R / "game/Assets/Resources/Audio"
FONTS = R / "game/Assets/Fonts"
RATE, FPS, BAR = 48000, 60, 3.2
W, H = 1920, 1080

# the takes in their order, and how many bars each of them has
ORDER = [("t_hills", 2), ("t_oi", 1), ("t_once", 1.5), ("t_twice", 1.5), ("t_crowd", 2), ("t_line", 1), ("t_lean", 1), ("t_bold", 1), ("t_back", 1), ("t_wake", 2)]
ORDER += [("t_covers", .5), ("t_spine", .5), ("t_nose", .5), ("t_table", .5), ("t_end", 2.5)]
BARS = sum(b for _, b in ORDER)
START = {}
for name, bars in ORDER:
    START[name] = sum(b for _, b in ORDER[:len(START)])

# who plays when: (file, first bar, last bar, loudness, bars to come in, bars to go)
COVERS, END = START["t_covers"], START["t_end"]
BAND = [
    ("title", 0, 2, 1, 0, .25), ("d_snore", 2, END, 1, .25, .02), ("d_heart", 2, END, 1, .1, .02), ("d_pluck", 3, END, 1, .02, .02), ("d_brush", 4.5, END, 1, .02, .02),
    ("d_box", 6, END, 1, .02, .02), ("d_choir", 8, END, 1, .3, .05), ("d_march", START["t_wake"], END, 1.1, .02, .02),
]


def sound(name):
    rate, a = wavfile.read(name)
    assert rate == RATE, name
    a = a.astype(np.float64) / 32768
    return a if a.ndim == 2 else np.stack([a, a], 1)


def ramp(n, at, length):
    """0 before, 1 after, a soft step of this length in between. All in samples."""
    t = np.clip((np.arange(n) - at) / max(1, length), 0, 1)
    return t * t * (3 - 2 * t)


def music(n):
    out = np.zeros((n, 2)); bar = int(BAR * RATE)
    for name, first, last, loud, come, go in BAND:
        a = sound(AUDIO / f"music/{name}.wav")
        k = ramp(n, (first - come / 2) * bar if first else -bar, come * bar) * (1 - ramp(n, last * bar, go * bar)) * loud
        out += a[np.arange(n) % len(a)] * k[:, None]  # all loops are eight bars long and begin together
    # under the covers everything sounds as it does under covers, until somebody lifts them
    dull = sosfilt(butter(2, 700, fs=RATE, output="sos"), out, axis=0)
    k = (ramp(n, COVERS * bar, .06 * bar) * (1 - ramp(n, (COVERS + .6) * bar, 1.2 * bar)))[:, None]
    out = out * (1 - k) + dull * 1.35 * k
    put(out, sound(AUDIO / "music/st_end.wav"), END * BAR, 1.1)
    wind = sound(AUDIO / "sfx/wind.wav")
    return out + wind[np.arange(n) % len(wind)] * (.5 * (1 - ramp(n, 2 * bar, bar)) + .4 * ramp(n, END * bar, bar))[:, None]


def put(out, a, at, loud=1., pitch=1.):
    if pitch != 1:
        x = np.arange(0, len(a) - 1, pitch); i = x.astype(int); f = (x - i)[:, None]
        a = a[i] * (1 - f) + a[i + 1] * f
    i = int(round(at * RATE)); a = a[:max(0, len(out) - i)]
    out[i:i + len(a)] += a * loud


def effects(n, takes):
    """What the game did while it was filmed. A name without a number stands for one of several sounds of a kind."""
    out = np.zeros((n, 2)); dice = random.Random(40); cache = {}
    def get(name):
        if name not in cache:
            fits = [f for f in sorted((AUDIO / "sfx").glob(f"{name}*.wav")) + sorted((AUDIO / "music").glob(f"{name}*.wav")) if re.fullmatch(name + r"(_\d)?", f.stem)]
            cache[name] = [sound(f) for f in fits]
        return cache[name]
    for name, _ in ORDER:
        for line in (takes / name / "sounds.txt").read_text().split("\n"):
            if not line: continue
            at, what, pitch, loud = line.split(); fits = get(what)
            if fits: put(out, dice.choice(fits), START[name] * BAR + int(at) / FPS, float(loud) * .62, float(pitch))
    # everybody who comes home sings one note of the tune
    tune = [3, 2, 1, 5, 4, 3, 4, 5, 4, 3, 2, 1, 2, 3, 2, 1]; sixteenth = BAR / 16
    for k in range(int((START["t_crowd"] + .6) * 16), int(START["t_line"] * 16)):
        put(out, get(f"pay_{tune[k % 16]}")[0], k * sixteenth, .30)
    put(out, get("mumble_2")[0], (END + 1.3) * BAR, 1.)
    return out


def ribbon(text, size, font, ink, cloth, seam):
    """A strip of cloth with a line of writing on it, like the ones in the game."""
    k = 2; f = ImageFont.truetype(str(FONTS / font), size * k); w = int(f.getlength(text)) + 76 * k; h = int(size * 1.62) * k
    im = Image.new("RGBA", (w + 20 * k, h + 20 * k)); d = ImageDraw.Draw(im); o = 8 * k
    shade = Image.new("RGBA", im.size); ImageDraw.Draw(shade).rectangle([o, o + 5 * k, o + w, o + h + 5 * k], fill=(20, 10, 45, 110)); im.alpha_composite(shade)
    d.rectangle([o, o, o + w, o + h], fill=cloth)
    for y in (o + 7 * k, o + h - 9 * k):
        for x in range(o + 8 * k, o + w - 14 * k, 17 * k): d.rounded_rectangle([x, y, x + 10 * k, y + 2 * k], k, fill=seam)
    d.text((o + w / 2, o + h / 2 + k), text, font=f, fill=ink, anchor="mm")
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


def last_card(takes, to):
    """The end: the name of the game over the hills that have woken up, and where to find it."""
    logo = Image.open(R / "tools/web/page/art/logo.webp").convert("RGBA"); logo = logo.resize((900, 264), Image.LANCZOS)
    things = [(logo, (74, 96), .25), (ribbon("free, in your browser", 46, "Nunito-Black.ttf", (255, 242, 216), (58, 48, 124), (236, 196, 120)), (92, 396), .9),
              (ribbon("nearbycoder.github.io/the-hills-are-snoring", 36, "Nunito-Black.ttf", (38, 26, 74), (255, 240, 214), (150, 130, 190)), (92, 494), 1.35)]
    files = sorted((takes / "t_end").glob("f_*.jpg"))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB"); t = i / FPS
        for pic, (x, y), at in things:
            k = min(1, max(0, (t - at) / .5)); k = 1 - (1 - k) ** 3
            if k > 0:
                a = pic.copy(); a.putalpha(pic.getchannel("A").point(lambda v: int(v * k))); im.paste(a, (x, int(y - (1 - k) * 34)), a)
        left = (len(files) - i) / FPS
        if left < .7: im = Image.blend(Image.new("RGB", im.size, (23, 19, 46)), im, left / .7)
        im.save(to / f.name, quality=96)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("takes", type=pathlib.Path); p.add_argument("out", type=pathlib.Path); p.add_argument("--small", type=pathlib.Path); p.add_argument("--poster", type=pathlib.Path)
    a = p.parse_args(); n = int(BARS * BAR * RATE)
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t); (t / "end").mkdir(); last_card(a.takes, t / "end"); lines = []
        for name, bars in ORDER:
            files = sorted((t / "end" if name == "t_end" else a.takes / name).glob("f_*.jpg")); want = round(bars * BAR * FPS)
            assert len(files) == want, f"{name}: {len(files)} pictures, not {want}"
            lines += [f"file '{f.resolve()}'\nduration {1 / FPS:.8f}" for f in files]
        (t / "list.txt").write_text("\n".join(lines))
        mix = music(n) + effects(n, a.takes); fade = 1 - ramp(n, n - .9 * RATE, .9 * RATE); mix *= fade[:, None]
        wavfile.write(t / "mix.wav", RATE, (mix / max(1, np.abs(mix).max() * 1.02)).astype(np.float32))
        # as loud as other people's trailers, measured and not squeezed
        told = subprocess.run(["ffmpeg", "-hide_banner", "-i", t / "mix.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        loud = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", told)[-1]); peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", told)[-1]); gain = min(-15 - loud, -1.2 - peak)
        print(f"{BARS * BAR:.1f} s, {loud:.1f} LUFS, peak {peak:.1f} dB, gain {gain:+.1f} dB")
        head = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", t / "list.txt", "-i", t / "mix.wav", "-r", str(FPS)]
        tail = ["-af", f"volume={gain:.2f}dB", "-c:a", "aac", "-b:a", "192k", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", "-shortest"]
        for to, w, h, crf in [(a.out, W, H, 18)] + ([(a.small, 1280, 720, 25)] if a.small else []):
            subprocess.run([*head, "-vf", f"scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), *tail, to], check=True)
            print(f"{to}: {to.stat().st_size / 1e6:.1f} MB")
        if a.poster: Image.open(t / "end" / "f_0180.jpg").resize((1280, 720), Image.LANCZOS).save(a.poster, quality=84, method=6)
