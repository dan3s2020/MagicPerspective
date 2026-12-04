"""Grow the V11 organism wider (child v4 method): C -> C2 places per node. Every old weight is copied to its place;
new places start near zero, so the organism still does what it did (checked by re-evaluating the old worlds)."""
import numpy as np
from engine.portal import Brain

def widen(b, C2, seed=11):
    C, F = b.C, b.F; r = np.random.default_rng(seed); n = Brain(C=C2, F=F, seed=b.seed, lr=b.lr, backend=b.be)
    small = lambda s: (r.standard_normal(s) * 0.01).astype(np.float32)
    P = {k: np.asarray(v) for k, v in b.P.items()}
    def mapx(i, base_old, base_new): return i  # helper unused
    L = small((P['L'].shape[0], C2)); L[:, :C] = P['L']
    W0 = small((C2 + F, C2)); W0[:C, :C] = P['W0'][:C]; W0[C2:C2 + F, :C] = P['W0'][C:C + F]
    W = small((4 * C2 + F, C2))
    for k in range(4): W[k * C2:k * C2 + C, :C] = P['W'][k * C:(k + 1) * C]
    W[4 * C2:4 * C2 + F, :C] = P['W'][4 * C:4 * C + F]
    def head(w):
        o = small((2 * C2 + F,)); o[:C] = w[:C]; o[C2:C2 + C] = w[C:2 * C]; o[2 * C2:2 * C2 + F] = w[2 * C:2 * C + F]; return o
    b0 = np.zeros(C2, np.float32); b0[:C] = P['b0']; bb = np.zeros(C2, np.float32); bb[:C] = P['b']
    NP = dict(L=L, W0=W0, b0=b0, W=W, b=bb, wp=head(P['wp']), bp=P['bp'], wu=head(P['wu']), bu=P['bu'], wq=head(P['wq']), bq=P['bq'])
    for k, v in NP.items(): n.P[k] = n.be.asarray(v)
    n._opt_init(); n.labels = dict(b.labels); n.label_meta = list(b.label_meta); n.links = dict(b.links); n.exercises = b.exercises
    return n

if __name__ == '__main__':
    import sys, json
    from engine.life import evaluate
    b = Brain.load(sys.argv[1]); w = widen(b, int(sys.argv[2])); w.save(sys.argv[3])
    fam = ['maze2d', 'maze3d', 'sat', 'text']
    for name, x in (('old', b), ('widened', w)):
        ev = evaluate(x, fam, count=16, modes=('organ',))
        print(name, {f: (round(v['organ']['bce0'], 3), round(v['organ']['solved'], 2)) for f, v in ev.items()}, flush=True)
