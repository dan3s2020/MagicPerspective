"""The pull station lived by V11 (the same Brain: label nodes + one local rule, K rounds), eyes CLOSED at test (no GGUF):
the context is the graph (every piece a node with its own label; neighbours linked; the same word linked across the text;
the query node linked to the last words and to the candidate numbers). q chooses which number to pull.
The shape p (the solution's shape before the move) = the donor's path: where Qwen looked from the query position in the layers
before its pull (opt-in, PATH=1). Training only sees the donor; the test never does.
  python gpull.py TRAIN.pkl TEST.pkl OUT.json [epochs]"""
import sys, os, json, pickle, time, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from engine.portal import Brain, batch_graphs
from engine.backend import make_backend
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
TR, TE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; EP = int(sys.argv[4]) if len(sys.argv) > 4 else 6
PATH = int(os.environ.get('PATH_SHAPE', 0)); LAYERS = [int(x) for x in os.environ.get('PATH_LAYERS', '9,10,11,12,13,14,15,16').split(',')]
QALL = int(os.environ.get('QALL', 0)); ORGAN = os.environ.get('ORGAN', ''); K = int(os.environ.get('K', 3)); SEED = int(os.environ.get('SEED', 7)); C = int(os.environ.get('C', 16))
g_ = QA.QC.GGUF('/home/claude/data/donor/qwen.gguf'); T = QA.QC.Tok(g_); _pc = {}
PL = None; FX = 10
CTX = int(os.environ.get('CTX', 0))
if CTX: FX = 10 + int(os.environ.get('DIMS', 32))
if os.environ.get('PLACES'):
    _z = np.load(os.environ['PLACES']); _V = _z['vocab']; _Z = _z['L' + os.environ.get('PLV', '6')]; PL = dict(zip(_V.tolist(), range(len(_V)))); FX = 10 + _Z.shape[1]
def pb(i):
    if i not in _pc: _pc[i] = T.piece_bytes(int(i)).decode('utf8', 'replace')
    return _pc[i]
def graph(d):
    ids = d['ids']; n = len(ids); L0 = d['L0']; P = [pb(t) for t in ids]
    cand = []; written = set(v for st, en, v in d['runs'] if st >= L0)
    last = {}
    for st, en, v in d['runs']: last[v] = (st, en)
    for v in d['vals']: cand.append(last[v][1] - 1)
    X = np.zeros((n + 1, FX), np.float32)
    if CTX: X[:n, 10:] = d['ctx'].astype(np.float32)
    if PL is not None:
        for i, t in enumerate(ids):
            j = PL.get(int(t))
            if j is not None: X[i, 10:] = _Z[j]
    for i, p in enumerate(P):
        X[i, 0] = p.strip()[:1].isdigit(); X[i, 1] = i < L0; X[i, 2] = 1.0 / (1 + n - 1 - i)
    for c, v in zip(cand, d['vals']): X[c, 3] = 1; X[c, 4] = v in written
    X[n, 5] = 1
    lab = [['w:' + p.strip().lower()[:12], 'src:q' if i < L0 else 'src:a'] for i, p in enumerate(P)] + [['pull/self']]
    E = [(i, i + 1) for i in range(n - 1)] + [(i, i + 2) for i in range(n - 2)]
    seen = {}
    for i, p in enumerate(P):
        w = p.strip().lower()
        if w and not w[:1].isdigit() and len(w) > 2:
            if w in seen: E.append((seen[w], i))
            seen[w] = i
    E += [(n, j) for j in range(max(0, n - 6), n)] + [(n, c) for c in cand]
    if QALL: E += [(n, j) for j in range(n)]
    E = np.array(E, np.int64); s = np.r_[E[:, 0], E[:, 1]]; dd = np.r_[E[:, 1], E[:, 0]]
    y = np.zeros(n + 1, np.float32)
    if PATH:
        w = d['path'][LAYERS].astype(np.float32).sum(0); w[0] = 0; top = np.argsort(-w)[:8]; y[top] = 1
    yn = np.zeros(n + 1, np.float32); yn[cand[d['gold']]] = 1
    mask = np.zeros(n + 1, np.float32); mask[:n] = 1
    return dict(n=n + 1, X=X, labels=lab, family='gpull', edges=(s, dd), K=K), cand, y, yn, mask
def run(brain, data, learn, bs=16, rng=None):
    order = rng.permutation(len(data)) if rng is not None else np.arange(len(data)); right = 0; donor = 0
    for b0 in range(0, len(data), bs):
        batch = [data[i] for i in order[b0:b0 + bs]]; gs = [graph(d) for d in batch]
        G, offs = batch_graphs(brain, [g[0] for g in gs]); out = brain.forward(G); q = brain.be.to_numpy(out['q'])
        for (g, cand, y, yn, m), o, d in zip(gs, offs, batch):
            pick = int(np.argmax(q[o + np.array(cand)])); right += pick == d['gold']
            h = d['h160'].astype(np.float32); sc = [h[st:en].sum() for st, en, v in d['runs']]; best = d['runs'][int(np.argmax(sc))][2]
            donor += best == d['vals'][d['gold']]
        if learn:
            Y = np.concatenate([g[2] for g in gs]); YN = np.concatenate([g[3] for g in gs]); MK = np.concatenate([g[4] for g in gs])
            wid = G['wid']; nw = len(gs)
            brain.backward(out, Y, MK, YN, wid, nw, dict(shape=np.full(nw, 1.0 if PATH else 0.0, np.float32), w=np.ones(nw, np.float32))); brain.step()
    return right / len(data), donor / len(data)
if __name__ == '__main__':
    tr = pickle.load(open(TR, 'rb')); te = pickle.load(open(TE, 'rb')); be = make_backend('cpu')
    if ORGAN == 'attn':
        from engine.attn_organ import AttnBrain; brain = AttnBrain(C=C, F=FX, seed=SEED, lr=0.003, backend=be)
    else: brain = Brain(C=C, F=FX, seed=SEED, lr=0.003, backend=be)
    rng = np.random.default_rng(SEED); t0 = time.time()
    chance = float(np.mean([1 / len(d['vals']) for d in te])); hist = []
    for ep in range(EP):
        a_tr, _ = run(brain, tr, True, rng=rng); a_te, don = run(brain, te, False)
        hist.append(dict(ep=ep, train=round(a_tr, 3), test=round(a_te, 3))); print(ep, f'{time.time() - t0:.0f}s', 'train', round(a_tr, 3), 'NEW problems, eyes closed', round(a_te, 3), '| donor L16H0', round(don, 3), 'chance', round(chance, 3), flush=True)
    json.dump(dict(organ=ORGAN, qall=QALL, path=PATH, K=K, C=C, chance=chance, donor=don, hist=hist, ntr=len(tr), nte=len(te)), open(OUT, 'w'), indent=1)
    brain.save(OUT.replace('.json', '.npz'))
