"""Where the GGUF LOOKS while it reads (it never writes): at depth LK, how much of each head's attention from the reading
position falls on each candidate word, either on the word itself (it looks at it: a number it is about to take) or on what
follows an earlier occurrence (it looks where that word came next). Read for every position of the lived texts (B) and the
new texts (C) of the eyes data, aligned with their candidates.  Features per candidate: [mean over heads, max over heads,
head 0] of the look on the word + [mean, max] of the look on what came next = 5.
  python look_feats.py SET FROM N OUT.pkl     SET = B | C"""
import sys, os, pickle, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
SET, FR, N, OUT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; LK = int(os.environ.get('LK', '16'))
D = pickle.load(open(os.environ.get('GW', '/home/claude/work/q/gwq.pkl'), 'rb'))
toks = D['toks']; texts = D[SET + 'text'][FR:FR + N]; S = D[SET][FR:FR + N]; del D
g, M, T = QA.load('/home/claude/dl/models/qwen2.5-0.5b-instruct-q4_k_m.gguf')
def looks(ids):
    n = len(ids); pos = np.arange(n); x = M.embed(ids); gq = M.nh // M.nkv
    for i in range(LK + 1):
        W = M.L[i]; h = M.rms(x, W['attn_norm.weight'])
        q = M.rope((h @ W['attn_q.weight'] + W['attn_q.bias']).reshape(n, M.nh, M.hd), pos); k = M.rope((h @ W['attn_k.weight'] + W['attn_k.bias']).reshape(n, M.nkv, M.hd), pos)
        qg = q.reshape(n, M.nkv, gq, M.hd).transpose(1, 2, 0, 3); sc = np.einsum('kgnd,lkd->kgnl', qg, k) * float(M.hd ** -0.5)
        sc = np.where((pos[None, :] > pos[:, None])[None, None], -1e30, sc); sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
        if i == LK: return sc.reshape(M.nh, n, n)
        v = (h @ W['attn_v.weight'] + W['attn_v.bias']).reshape(n, M.nkv, M.hd)
        x = x + np.einsum('kgnl,lkd->kgnd', sc, v).transpose(2, 0, 1, 3).reshape(n, M.d) @ W['attn_output.weight']
        hh = M.rms(x, W['ffn_norm.weight']); a = hh @ W['ffn_gate.weight']; a = a / (1 + np.exp(-a)) * (hh @ W['ffn_up.weight']); x = x + a @ W['ffn_down.weight']
out = []; t0 = time.time(); bad = 0
for k, ((qs, as_), Tpos) in enumerate(zip(texts, S)):
    q = T.encode('Question: ' + qs.strip() + '\nAnswer:'); a = T.encode(' ' + as_.strip()); ids = q + a[:-1]
    if len(a) != len(Tpos): out.append(None); bad += 1; continue
    A = looks(ids); L0 = len(q); idarr = np.array(ids); F = []
    for i, st in enumerate(Tpos):
        qp = L0 - 1 + i; w = A[:, qp, :qp + 1]; ctx = idarr[:qp + 1]; nxt = np.r_[idarr[1:qp + 1], -1]
        rows = np.zeros((len(st['cand']), 5), np.float32)
        for j, c in enumerate(st['cand']):
            tid = toks[int(c)]; on = ctx == tid; af = nxt == tid
            if on.any(): m = w[:, on].sum(1); rows[j, 0], rows[j, 1], rows[j, 2] = m.mean(), m.max(), m[0]
            if af.any(): m = w[:, af].sum(1); rows[j, 3], rows[j, 4] = m.mean(), m.max()
        F.append(rows)
    out.append(F)
    if k % 20 == 0: print(SET, FR + k, len(ids), f'{time.time() - t0:.0f}s', 'misaligned', bad, flush=True)
pickle.dump(dict(set=SET, FR=FR, LK=LK, F=out), open(OUT, 'wb'), protocol=4); print('done', bad, time.time() - t0)
