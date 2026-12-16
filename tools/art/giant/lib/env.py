"""Paths, arguments and a cache for slow steps."""
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(REPO, '.work', 'art', 'full', 'giant')
WORK = os.path.join(REPO, '.work', 'art', 'giant')
CACHE = os.path.join(WORK, 'cache')
T0 = time.time()


def say(*a):
    print(f'{time.time() - T0:7.1f}', *[round(float(x), 2) if hasattr(x, 'dtype') and getattr(x, 'ndim', 1) == 0 else x for x in a], flush=True)


def args(given=None):
    """Words after --, as a dict: plain words go to 'words', key=value pairs become entries."""
    a = given if given is not None else (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    o = {'words': []}
    for w in a:
        if '=' in w:
            k, v = w.split('=', 1)
            try:
                v = float(v) if '.' in v else int(v)
            except ValueError:
                pass
            o[k] = v
        else:
            o['words'].append(w)
    return o


def cached(name, fn, fresh=False):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name + '.pkl')
    if not fresh and os.path.exists(p):
        with open(p, 'rb') as f:
            return pickle.load(f)
    v = fn()
    with open(p, 'wb') as f:
        pickle.dump(v, f, protocol=4)
    say('cached', name)
    return v
