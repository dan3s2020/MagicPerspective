"""Attach to every pull decision the donor's state at level L for every context position (Qwen run only up to L), rotated
into the organism's own 32 numbers (PCA fitted on the training problems only).  python ctxfeat.py TR.pkl TE.pkl LEVELS OUTPREFIX"""
import sys, pickle, numpy as np
DIMS = int(__import__("os").environ.get("DIMS", 32)); TR, TE, LV, OUT = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(',')], sys.argv[4]
tr = pickle.load(open(TR, 'rb')); te = pickle.load(open(TE, 'rb')); cache = {}
def S(pid):
    if pid not in cache: cache.clear(); cache[pid] = np.load(f'/home/claude/work/deep/p{pid:05d}.npz')['S']
    return cache[pid]
def norm(X): return X / (np.sqrt((X * X).mean(-1, keepdims=True)) + 1e-6)
for L in LV:
    samp = []
    for d in tr[::7]: samp.append(norm(S(d['pid'])[L, :len(d['ids'])].astype(np.float32))[::3])
    Xs = np.concatenate(samp); mu = Xs.mean(0); _, sv, Vt = np.linalg.svd(Xs - mu, full_matrices=False); W = Vt[:DIMS].T; sd = ((Xs - mu) @ W).std(0) + 1e-6
    print('level', L, 'variance kept', round(float((sv[:DIMS] ** 2).sum() / (sv ** 2).sum()), 3), flush=True)
    for name, D in (('tr', tr), ('te', te)):
        for d in D:
            st = S(d['pid']); assert st.shape[1] >= len(d['ids'])
            d['ctx'] = (((norm(st[L, :len(d['ids'])].astype(np.float32)) - mu) @ W) / sd).astype(np.float16)
        pickle.dump(D, open(f'{OUT}_L{L}_{name}.pkl', 'wb'), protocol=4)
