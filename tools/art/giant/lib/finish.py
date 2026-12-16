"""From the 16-bit render to the delivered 8-bit PNG: straight alpha, colour bled outwards, nothing on the border."""
import os
import numpy as np
from . import env


def load(path):
    import OpenImageIO as oiio
    c = oiio.ImageSpec()
    c.attribute('oiio:UnassociatedAlpha', 1)                             # keep the colours straight, or the edges turn dark
    i = oiio.ImageInput.open(path, c)
    s = i.spec()
    a = np.array(i.read_image(0, 0, 0, s.nchannels, oiio.FLOAT)).reshape(s.height, s.width, s.nchannels)
    i.close()
    return a.astype(np.float32)


def save(path, a):
    import OpenImageIO as oiio
    h, w, c = a.shape
    rng = np.random.default_rng(1)
    q = a * 255
    n = rng.uniform(-.5, .5, (h, w, 1)).astype(np.float32)               # hides banding in the soft gradients
    q[..., :3] += n if c == 3 else n * (a[..., 3:] > 0)
    b = np.clip(np.round(q), 0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    o = oiio.ImageOutput.create(path)
    s = oiio.ImageSpec(w, h, c, oiio.UINT8)
    s.attribute('oiio:UnassociatedAlpha', 1)
    s.attribute('png:compressionLevel', 9)
    o.open(path, s)
    o.write_image(b)
    o.close()


def bleed(a, edge=.5):
    """Colour flows out under the transparent pixels (push-pull: average down, then fill from coarse to fine)."""
    al = a[..., 3]
    w = np.where(al > edge, al, 0).astype(np.float32)
    levels = [(a[..., :3] * w[..., None], w)]
    while min(levels[-1][1].shape) > 1:
        c, v = levels[-1]
        h_, w_ = v.shape
        c = np.pad(c, ((0, h_ % 2), (0, w_ % 2), (0, 0)), mode='edge')
        v = np.pad(v, ((0, h_ % 2), (0, w_ % 2)), mode='edge')
        f = lambda m: m[::2, ::2] + m[1::2, ::2] + m[::2, 1::2] + m[1::2, 1::2]
        levels.append((f(c), f(v)))
    fill = None
    for c, v in reversed(levels):
        mine = c / np.maximum(v, 1e-6)[..., None]
        if fill is None:
            fill = mine
        else:
            up = np.repeat(np.repeat(fill, 2, 0), 2, 1)[:v.shape[0], :v.shape[1]]
            k = np.clip(v / .25, 0, 1)[..., None]
            fill = mine * k + up * (1 - k)
    # pixels that are half covered keep some of their own colour
    k = np.clip(al / edge, 0, 1)[..., None]
    out = a[..., :3] * k + fill * (1 - k)
    return np.concatenate([out, al[..., None]], 2)


SIZES = dict(giant=(4096, 1280), face=(1536, 1536), hand_grip=(1536, 1024), hand_slam=(2048, 2048), hand_open=(2048, 1280), giant_standing=(2048, 2048), mountains=(4096, 1024))


def deliver(raw, name, grade=None):
    a = load(raw)
    want = SIZES[max((k for k in SIZES if name.startswith(k)), key=len)]
    if (a.shape[1], a.shape[0]) != want:                                   # 'finish' after a small preview
        env.say('NOT delivered', name, ': the raw picture is', a.shape[1], 'x', a.shape[0], 'instead of', want, '- render it again at full size')
        return None
    if a.shape[2] == 4:
        a = np.where(a[..., 3:] < 1 / 512, 0, a)
    a = bleed(a)                                                         # first, while the alpha still says which colours are real
    if grade:
        a = grade(a)
    border = max(a[0, :, 3].max(), a[-1, :, 3].max(), a[:, 0, 3].max(), a[:, -1, 3].max())
    p = os.path.join(env.OUT, name)
    save(p, a)
    env.say('delivered', name, a.shape[1], 'x', a.shape[0], 'border alpha', float(border))
    return p
