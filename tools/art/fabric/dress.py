"""Decides what each patch of the quilt is made of: palette value, print, grain, hand quilting. Pure design, no pixels."""
import numpy as np
import layout as L
import fields

BIG = ['flowers', 'gingham', 'dots_big', 'broad_stripe', 'leaves', 'plaid', 'stars', 'chevron', 'pin_stripe', 'crosses', 'waves',
       'dots_small', 'moons', 'windowpane', 'ticking', 'rings', 'sprigs', 'clams']
BUSY = ('flowers', 'gingham', 'plaid', 'stars', 'chevron', 'clams', 'rings', 'windowpane', 'dots_big')
TINY = ['dots_small', 'pin_stripe', 'crosses', 'sprigs', 'gingham']


def hash_id(i):
    """how Terrain.shader reads a patch value: palette choice, ink (below .5 darker, above lighter) and waking, lightness"""
    f = lambda v: v - np.floor(v)
    return f(i * 7.31 + .13), f(i * 13.7 + .57), f(i * 29.3)


def classes():
    """Patch values are multiples of 1/15: the shader snaps to them, so texture compression cannot change a patch.
    Returns the 8-bit value, the palette colour it stands for, its ink and its lightness"""
    v = np.arange(16) * 17
    r1, r2, r3 = hash_id(v / 255)
    return v, np.where(r1 < .42, 0, np.where(r1 < .76, 1, 2)), r2, r3


def palette_values(patches, nb, rng, steps=90000):
    """a value per patch: neighbours get different palette colours in the shader, and different values in any case"""
    n = len(patches)
    adj = [[] for _ in range(n)]
    for (a, b), w in nb.items():
        adj[a].append((b, min(w, 2.5)))
        adj[b].append((a, min(w, 2.5)))
    # 1. three colours on the map
    val = [int(v) for v in rng.integers(0, 3, n)]
    fixed = np.zeros(n, bool)
    blocks = {}
    for i, p in enumerate(patches):
        if p['kind']:
            blocks.setdefault(p['group'], []).append(i)
    for g, ids in blocks.items():
        order = [(0, 1, 2), (1, 0, 2), (0, 2, 1), (2, 0, 1), (1, 2, 0), (2, 1, 0)][rng.integers(0, 6)]
        for i in ids:
            p = patches[i]
            t = p['tone']
            val[i] = order[(t + 1 + p['tone']) % 3 if p['kind'] == 'cabin' and p.get('ring') == 1 else t]
            fixed[i] = True
    free = np.where(~fixed)[0]
    for s in range(steps):
        T = 2. * (1 - s / steps) + .02
        i = free[rng.integers(len(free))]
        v = int(rng.integers(3))
        if v == val[i]:
            continue
        d = sum(w * (int(v == val[j]) - int(val[i] == val[j])) for j, w in adj[i])
        if d < 0 or rng.random() < np.exp(-d / T):
            val[i] = v
    clash = sum(w for (a, b), w in nb.items() if val[a] == val[b]) / sum(nb.values())
    # 2. the exact value: lightness apart from the neighbours', ink as the print wants it
    V, C, R2, R3 = classes()
    num = np.full(n, -1)
    used = np.zeros(16)
    for i in rng.permutation(n):
        near = [num[j] for j, w in adj[i] if num[j] >= 0]
        cand = np.where(C == val[i])[0]
        sc = rng.random(len(cand)) * .6 - used[cand] * .035
        for j in near:
            k = j // 17
            sc -= .8 * (cand == k) + .25 * (np.abs(cand - k) == 1)
            if C[k] == val[i]:
                sc += 1.2 * np.abs(R3[cand] - R3[k]) + .5 * ((R2[cand] < .5) != (R2[k] < .5))
        k = cand[np.argmax(sc)]
        used[k] += 1
        num[i] = V[k]
    print(f'  same colour on {clash * 100:.1f}% of the seams')
    return num / 255.


def dress(patches, nb, seed):
    rng = np.random.default_rng(seed)
    R = palette_values(patches, nb, rng)
    adj = [set() for _ in patches]
    for a, b in nb:
        adj[a].add(b)
        adj[b].add(a)
    count = {k: 0 for k in BIG}
    order = rng.permutation(len(patches))
    nbig = sum(1 for p in patches if not p['kind'])
    plain = 0
    stitches = []
    for p in patches:
        p['print'] = None
    for i in order:
        p = patches[i]
        p['R'] = float(R[i])
        p['area'] = abs(L.area(p['poly']))
        p['grain'] = L.grain(p['poly'], p['corners'])
        near = {patches[j]['print'] for j in adj[i]}
        if p['kind']:
            continue
        # about a third is plain; plain patches like to keep apart
        np_ = sum(1 for j in adj[i] if patches[j]['print'] == 'plain')
        want = .37 if np_ == 0 else .30 if np_ == 1 else .12
        if plain > .36 * nbig:
            want = 0.
        if rng.random() < want:
            p['print'] = 'plain'
            plain += 1
        else:
            c = sorted(BIG, key=lambda k: count[k] + rng.random() * 1.5 + (4 if k in near else 0) + (1.5 if k == 'plaid' and p['area'] < 7 else 0))
            p['print'] = c[0]
            count[c[0]] += 1
        # grain: along the field, sometimes across, checks and plaids now and then on the bias
        turn = rng.choice([0, np.pi / 2], p=[.7, .3])
        if p['print'] in ('gingham', 'windowpane', 'plaid') and rng.random() < .35:
            turn = np.pi / 4
        if p['print'] in ('flowers', 'stars', 'moons', 'leaves', 'crosses', 'rings', 'dots_big'):
            turn = 0
        p['turn'] = p['grain'] + turn + rng.normal(0, .03)
        p['scale'] = rng.uniform(.95, 1.15)
    # pieces of blocks: every block uses two tiny prints and one or two plains
    groups = {}
    for i, p in enumerate(patches):
        if p['kind']:
            groups.setdefault(p['group'], []).append(i)
    for g, ids in groups.items():
        a, b = rng.choice(TINY, 2, replace=False)
        look = {0: 'plain', 1: a, 2: b}
        if rng.random() < .4:
            look = {0: a, 1: 'plain', 2: 'plain'}
        for i in ids:
            p = patches[i]
            p['print'] = look[p['tone']]
            if p['kind'] == 'cabin' and p.get('ring') == 1:
                p['print'] = 'plain' if p['print'] != 'plain' else (a if p['tone'] else b)
            p['turn'] = p['grain'] + (np.pi / 2 if rng.random() < .3 else 0)
            p['scale'] = .85
    fit_ink(patches, adj, np.random.default_rng(seed + 100))
    # stitches
    for i, p in enumerate(patches):
        p['quilting'] = None
        if p['kind']:
            continue
        # every seamstress has her own stitch; a few patches are simply sewn in without a line round them
        hand = dict(dash_len=rng.uniform(.30, .39), gap=rng.uniform(.17, .24), width=rng.uniform(.078, .092))
        p['outline'] = p['area'] < 3 or rng.random() > (.30 if p['print'] in BUSY else .12)
        if p['outline']:
            fields.outline(rng, p, i, rng.uniform(.22, .28), stitches, kind=0, **hand)
        quilt(rng, p, i, stitches)
    return patches, stitches


def fit_ink(patches, adj, rng):
    """The second palette colour is blue when numb and cream when awake: a lighter print vanishes on the cream, a darker one
    nearly does on the blue. So the small motifs of that colour get darker ink, checks and most bold prints keep the lighter"""
    V, C, R2, R3 = classes()
    k = [int(round(p['R'] * 15)) for p in patches]
    dark = np.where((C == 1) & (R2 < .5))[0]
    for i, p in enumerate(patches):
        if C[k[i]] != 1 or R2[k[i]] < .5 or p['print'] == 'plain' or rng.random() > (0 if p['print'] in ('gingham', 'windowpane', 'plaid') else .35 if p['print'] in BUSY else .9):
            continue
        near = [k[j] for j in adj[i]]
        score = [.3 * rng.random() - 2 * near.count(c) + sum(np.abs(R3[c] - R3[j]) for j in near if C[j] == 1) for c in dark]
        k[i] = int(dark[np.argmax(score)])
        p['R'] = k[i] / 15.


def quilt(rng, p, i, st):
    """hand quilting in some of the larger, calmer patches"""
    poly = p['poly']
    lo, hi = poly.min(0), poly.max(0)
    c = (lo + hi) / 2
    size = np.hypot(*(hi - lo))
    a = p['area']
    if p['print'] == 'plain':
        chance = .80 if a > 8 else .45 if a > 6 else .15
    elif p['print'] in ('pin_stripe', 'dots_small', 'sprigs'):
        chance = .22 if a > 9 else 0
    else:
        chance = 0
    if rng.random() > chance:
        return
    kinds = ['lines', 'echo', 'ties', 'cross', 'arcs', 'heart', 'star', 'moon', 'spiral']
    w = np.array([2.6, 2., 3.0, 1.5, 2.2, .9, .8, .9, .9])
    if a < 8.5:
        w[3:] = 0
    k = kinds[rng.choice(len(kinds), p=w / w.sum())]
    p['quilting'] = k
    big = dict(dash_len=.31, gap=.20, width=.072)
    if k in ('lines', 'cross'):
        g = p['grain'] + rng.choice([0, np.pi / 2, np.pi / 4, -np.pi / 4], p=[.35, .15, .25, .25])
        gap = rng.uniform(.66, .84) if k == 'lines' else rng.uniform(1.0, 1.2)
        for turn in ((0,) if k == 'lines' else (np.pi / 4, -np.pi / 4)):
            d = np.array([np.cos(g + turn), np.sin(g + turn)])
            m = np.array([-d[1], d[0]])
            nl = int(size / gap) + 1
            for j in range(-nl, nl + 1):
                o = c + m * (j + .5) * gap
                t = np.linspace(-size, size, 60)
                curve = o + np.outer(t, d) + np.outer(.035 * np.sin(t * 1.7 + j), m)
                fields.clip_dash(rng, curve, p, i, .46, st, **big)
    elif k == 'ties':
        # a tied quilt: small knots of thread that pull the stuffing into tufts
        g = p['grain']
        d = np.array([np.cos(g), np.sin(g)])
        m = np.array([-d[1], d[0]])
        sp = rng.uniform(1.05, 1.3)
        nl = int(size / sp) + 1
        for j in range(-nl, nl + 1):
            for l in range(-nl, nl + 1):
                o = c + m * j * sp * .9 + d * (l + .5 * (j % 2)) * sp
                if not fields.points_inside(o[None], poly)[0] or fields.poly_dist(o[None], poly)[0] < .72:
                    continue
                t0 = rng.uniform(-.25, .25) + g
                for t in (np.pi / 4, -np.pi / 4):
                    st.append((o[0], o[1], t0 + t, .215 * rng.uniform(.9, 1.1), .07, i, 3))
    elif k == 'echo':
        o = .25 + .60
        while o < 3:
            n0 = len(st)
            fields.outline(rng, p, i, o, st, kind=1, min_len=.5, **big)
            if len(st) == n0:
                break
            o += .60
    elif k == 'arcs':
        # ploughed hillside: arcs round one corner
        cs = poly[p['corners']]
        q = cs[rng.integers(len(cs))]
        r = .95
        while r < size:
            t = np.linspace(0, 2 * np.pi, 200)
            fields.clip_dash(rng, q + r * np.stack([np.cos(t), np.sin(t)], 1), p, i, .46, st, **big)
            r += .68
    else:
        motif(rng, p, i, k, c, st)


def motif(rng, p, i, k, c, st):
    """one stitched picture in the middle of the patch"""
    poly = p['poly']
    # the roomiest point
    lo, hi = poly.min(0), poly.max(0)
    g = np.stack(np.meshgrid(np.linspace(lo[0], hi[0], 24), np.linspace(lo[1], hi[1], 24)), -1).reshape(-1, 2)
    ok = fields.points_inside(g, poly)
    d = np.where(ok, fields.poly_dist(g, poly), -1)
    c = g[np.argmax(d)]
    R = min(d.max() - .52, 1.15)
    if R < .5:
        return
    a0 = rng.uniform(-.3, .3)
    t = np.linspace(0, 2 * np.pi, 240)
    if k == 'heart':
        x = .062 * 16 * np.sin(t) ** 3
        y = -.062 * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
        cur = [np.stack([x, y], 1), np.stack([x, y], 1) * .5]
    elif k == 'star':
        rr = []
        for j in range(11):
            q = 1.12 if j % 2 == 0 else .52
            b = j * np.pi / 5 - np.pi / 2
            rr.append((q * np.cos(b), q * np.sin(b)))
        cur = [np.array(rr)]
    elif k == 'moon':
        a = np.linspace(.85, 2 * np.pi - .85, 120)
        o = np.stack([np.cos(a), np.sin(a)], 1)
        e = o[[0, -1]]
        b = np.linspace(2 * np.pi - 1.15, 1.15, 100)
        inn = np.stack([.42 + .82 * np.cos(b), .82 * np.sin(b)], 1)
        inn += np.linspace(e[1] - inn[0], e[0] - inn[-1], 100)
        cur = [np.vstack([o, inn])]
    else:
        a = np.linspace(.9, 2 * np.pi * 2.4, 400)
        rr = a / a[-1]
        cur = [np.stack([rr * np.cos(a), rr * np.sin(a)], 1)]
    ca, sa = np.cos(a0), np.sin(a0)
    for q in cur:
        q = q * R
        q = np.stack([q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca], 1) + c
        fields.dash(rng, q, i, st, dash_len=.27, gap=.16, width=.075, kind=2)
