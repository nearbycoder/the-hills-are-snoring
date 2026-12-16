#!/usr/bin/env python3
"""Writes game/Assets/Resources/Audio/index.txt: the name and length of every sound. The game reads it (Deck.cs), so run it after adding or changing one."""
import pathlib, wave

A = pathlib.Path(__file__).resolve().parents[2] / "game/Assets/Resources/Audio"


def seconds(f):
    with wave.open(str(f)) as w:
        return w.getnframes() / w.getframerate()


if __name__ == "__main__":
    rows = [f"{f.stem} {seconds(f):.6f}" for d in ("sfx", "music") for f in sorted((A / d).glob("*.wav"))]
    (A / "index.txt").write_text("\n".join(rows) + "\n")
    print(len(rows), "sounds")
