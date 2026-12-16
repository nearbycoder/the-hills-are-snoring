"""Builds pieces of the haberdashery interface.

    Blender -b --factory-startup -P make.py -- stand stools heroes        (file, then the names in it; no names = all)
    --fine renders with four times the samples

Run `python glyphs.py` and `python prints.py` once before (outlines of the letters, printed tapes).
"""
import importlib
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

names, flags = kit.args()
kit.FINE[0] = "--fine" in flags
importlib.import_module(names[0])
for n in names[1:] or list(kit.TODO):
    t = time.time()
    kit.TODO[n]()
    print("PART", n, round(time.time() - t, 1), "s", flush=True)
