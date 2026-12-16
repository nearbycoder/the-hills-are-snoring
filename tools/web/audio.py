#!/usr/bin/env python3
"""
The sounds for the browser version: tools/web/audio.py OUT

Music becomes one MP3 per loop, the effects one long MP3 with everything in it, index.json says what is where. MP3 because every browser can read it, but its encoders put
silence in front and behind, which would leave a gap in a loop. So every loop gets a lead (its own last tenth of a second) and a tail (its own first), and the page plays a window
of exactly one loop out of the middle. The effects begin with a click: the page looks for it and knows how much silence this browser's decoder leaves at the start.
"""
import concurrent.futures as cf, json, pathlib, subprocess, sys, wave
import numpy as np

A = pathlib.Path(__file__).resolve().parents[2] / "game/Assets/Resources/Audio"
RATE, LEAD, MARK, GAP = 48000, 0.12, 0.05, 0.09
APART = {"quilt", "ring", "wind"}  # effects in stereo, they get files of their own


def read(f):
    with wave.open(str(f)) as w:
        assert w.getframerate() == RATE and w.getsampwidth() == 2, f
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels())


def mp3(x, to, quality):
    """quality: the V of LAME, or a constant rate in kbit/s"""
    q = ["-V", str(quality)] if quality < 10 else ["--cbr", "-b", str(quality)]
    with wave.open(str(to) + ".wav", "wb") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(x.astype("<i2").tobytes())
    subprocess.run(["lame", "--silent", "-q", "2", "--noreplaygain", *q, str(to) + ".wav", str(to)], check=True)
    pathlib.Path(str(to) + ".wav").unlink()


def loop(f, out):
    x, n = read(f), int(RATE * LEAD)
    once = f.stem.startswith("st_") or f.stem in ("quilt", "ring")
    ends = (np.zeros((n, x.shape[1]), x.dtype),) * 2 if once else (x[-n:], x[:n])
    mp3(np.concatenate([ends[0], x, ends[1]]), out / f"{f.stem}.mp3", 3)
    return f.stem, len(x) / RATE


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    long = sorted((A / "music").glob("*.wav")) + [A / "sfx" / f"{n}.wav" for n in sorted(APART)]
    with cf.ThreadPoolExecutor(6) as pool:
        files = dict(pool.map(lambda f: loop(f, out), long))
    gap = np.zeros((int(RATE * GAP), 1), np.int16); first = np.zeros((int(RATE * 0.25), 1), np.int16); first[int(RATE * MARK)] = 30000
    tape, at, sfx = [first], len(first), {}
    for f in sorted((A / "sfx").glob("*.wav")):
        if f.stem in APART: continue
        x = read(f); assert x.shape[1] == 1, f; sfx[f.stem] = [round(at / RATE, 6), round(len(x) / RATE, 6)]; tape += [x, gap]; at += len(x) + len(gap)
    mp3(np.concatenate(tape), out / "sfx.mp3", 128)
    (out / "index.json").write_text(json.dumps({"lead": LEAD, "mark": MARK, "files": files, "sfx": sfx}, separators=(",", ":")))
    size = {f.name: f.stat().st_size for f in out.glob("*.mp3")}
    print(f"{len(files)} files and {len(sfx)} effects, {sum(size.values()) / 1e6:.1f} MB, effects {size['sfx.mp3'] / 1e6:.2f} MB")
