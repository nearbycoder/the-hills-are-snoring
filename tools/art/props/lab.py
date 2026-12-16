"""Material and light test, not part of the delivery: blender ... build.py -- lab (always a draft)"""
import numpy as np

from mats import *
from registry import prop
from shapes import *


@prop("lab_balls", 8, 5, group="lab", pitch=12, fit=False, bottom=-0.6)
def balls():
    m = [cotton("cotton", lin("#E8D9BE")), felt("felt", lin("#4A4478")), enamel("enamel", lin("#C8281E")),
         steel("steel"), bead("bead", lin("#FF2E74")), wool("wool", lin("#6C7FB8"), rnd=False),
         wood("wood", lin("#C08A5C")), enamel("ivory", lin("#F3E7CF"), rough=0.2, sss=0.3), enamel("mint", lin("#46CFA0")),
         paper("paper", lin("#EFE2C8")), soft("soft", lin("#D9A066")), glass("glass", (0.9, 0.97, 1))]
    for i, k in enumerate(m):
        x, z = (i % 6 - 2.5) * 1.3, 0.6 + (i // 6) * 1.6
        p = [(0.55 * np.cos(t), 0.55 * np.sin(t)) for t in np.linspace(-1.55, 1.55, 60)]
        lathe("b%d" % i, p, k, seg=96).location = (x, 0, z)
    cyl = lathe("pin", [(0.001, 0), (0.05, 0), (0.05, 1.2), (0.001, 1.6)], m[3], seg=48)
    cyl.location = (0, -0.8, 0)
    c2 = lathe("cyl", [(0.001, 0)] + arc(0.2, 0.05, 0.05, -90, 0) + arc(0.2, 0.75, 0.05, 0, 90) + [(0.001, 0.8)], m[3], seg=64)
    c2.location = (1.3, -0.9, 0)
