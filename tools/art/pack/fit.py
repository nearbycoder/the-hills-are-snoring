"""Squeezes a picture onto another canvas without dark edges: python fit.py <in.png> <out.png> <width> <height>

The giant is 5 units wide and 1.6 high. Texture memory likes powers of two, so it is stored lower than it is, and the game pulls it
back into shape. The colour is weighed with its alpha, or the transparent part around the giant would bleed into its outline.
"""
import sys

import numpy as np
from PIL import Image

im = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).astype(np.float32) / 255
to = (int(sys.argv[3]), int(sys.argv[4]))
alpha = im[..., 3:]
im = np.concatenate([im[..., :3] * alpha, alpha], 2)
im = np.stack([np.asarray(Image.fromarray(im[..., i]).resize(to, Image.LANCZOS)) for i in range(4)], 2)
rgb = im[..., :3] / np.maximum(im[..., 3:], 1e-4)
Image.fromarray((np.concatenate([rgb, im[..., 3:]], 2).clip(0, 1) * 255 + .5).astype(np.uint8)).save(sys.argv[2], optimize=True)
