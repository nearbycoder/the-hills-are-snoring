#!/usr/bin/env python3
"""
Takes the folder names of this computer out of a finished player: tools/release/forget.py FOLDER

Compilers note inside the files where they worked (for debuggers, which nobody has for a finished game). Only the name of the file stays; the rest becomes zeros, so that nothing moves.
"""
import pathlib, re, sys

HOME = str(pathlib.Path.home()).encode()
KINDS = {".dll", ".exe", ".so", ".dylib", ".bundle", ".x86_64"}

for f in sorted(pathlib.Path(sys.argv[1]).rglob("*")):
    if f.is_symlink() or not f.is_file():
        continue
    old = f.read_bytes()
    if HOME not in old:
        continue
    assert f.suffix in KINDS, f"{f} knows where it was made, and is not a program"
    new = re.sub(re.escape(HOME) + rb"[^\0\r\n\"'<>|]*", lambda m: m[0].rsplit(b"/", 1)[1].ljust(len(m[0]), b"\0"), old)
    assert len(new) == len(old) and HOME not in new
    f.write_bytes(new)
    print(f"forgot where {f.name} was made")
