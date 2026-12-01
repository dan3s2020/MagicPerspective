# The GGUF's eyes on the plan game: it READS each question once; its state (depth 25/30) at every number of the question,
# and at the question's end, is turned into a perception class (k-means), which the organism gets as a LABEL ('eye:17').
import sys, os, json, re, time, numpy as np
sys.path.insert(0, '/home/claude/bmain/organism_app'); sys.path.insert(0, '/home/claude/work/fusion/v11'); os.environ.setdefault('EYES_LLAMA_ARGS', '-t 1 -tb 1')
import eyes_life as EL
from worlds.plan import problems
GG = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/data/donor/SmolLM2-135M-Instruct-Q4_K_M.gguf'
E = EL.Eyes(GG, 0.83, 2, 1024, lambda m: None, lambda m: None)
P = problems('train') + problems('test'); t0 = time.time(); per = []; allv = []; ends = []
for k, p in enumerate(P):
    qc = p['q'].replace(',', ''); ids = E.tokenize(qc); pcs = [E.detok([t]) for t in ids]; ends_at = np.cumsum([len(x) for x in pcs])
    St = E.states(ids); rows = []
    for m in re.finditer(r'\d+(?:\.\d+)?', qc):
        if re.search(r'[\w.]', qc[m.start() - 1:m.start()] or ' ') and m.start() > 0 and qc[m.start() - 1].isalpha(): pass
        j = int(np.searchsorted(ends_at, m.end())); rows.append(min(j, len(ids) - 1))
    v = St[rows] if rows else np.zeros((0, St.shape[1])); per.append(len(allv)); allv += list(v); ends.append(St[-1])
    if k % 300 == 299: print(k + 1, round(time.time() - t0), flush=True)
V = np.array(allv, np.float32); Q = np.array(ends, np.float32)
def kmeans(X, k, it=25, seed=0):
    X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9); r = np.random.default_rng(seed); C = X[r.choice(len(X), k, replace=False)]
    for _ in range(it):
        a = (X @ C.T).argmax(1)
        for c in range(k):
            s = X[a == c]
            if len(s): C[c] = s.mean(0) / (np.linalg.norm(s.mean(0)) + 1e-9)
    return (X @ C.T).argmax(1)
Vn = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9); mu = Vn.mean(0); U_, S_, Vt = np.linalg.svd(Vn - mu, full_matrices=False); PC = (Vn - mu) @ Vt[:8].T; PC /= PC.std(0) + 1e-9
a64 = kmeans(V, 64); a256 = kmeans(V, 256); q32 = kmeans(Q, 32)
out = {}
for k, p in enumerate(P):
    n = len(p['qn']); s = per[k]; out[p['q']] = dict(pc=np.round(PC[s:s + n], 3).tolist(), n64=a64[s:s + n].tolist(), n256=a256[s:s + n].tolist(), q32=int(q32[k]))
json.dump(out, open(sys.argv[2] if len(sys.argv) > 2 else '/home/claude/work/fusion/eye_plan_smol.json', 'w')); E.close(); print('saved', len(out), 'numbers', len(V))
