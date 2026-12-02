"""Where the GGUF puts each word, once, without context: the word after the frame "Here is a word:" read at levels LV,
rotated into the organism's own small space (PCA over the words it lives with). A table, kept by the organism; at test
the GGUF does not run.   python places.py PULL.pkl[,PULL2.pkl] OUT.npz LV DIM"""
import sys, os, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
FILES, OUT, LV, DIM = sys.argv[1].split(','), sys.argv[2], [int(x) for x in sys.argv[3].split(',')], int(sys.argv[4])
g, M, T = QA.load('/home/claude/data/donor/qwen.gguf')
vocab = set()
for f in FILES:
    for d in pickle.load(open(f, 'rb')): vocab |= set(int(t) for t in d['ids'])
vocab = sorted(vocab); print('words', len(vocab), flush=True)
frame = T.encode('Here is a word:'); M.reset()
S0, _ = M.states(frame)
# cache of the frame (K, V per layer) for incremental reading of one more word
def one(tok):
    n0 = len(frame); x = M.embed([tok]); pos = np.array([n0]); gq = M.nh // M.nkv; out = [x[0].copy()]
    for i, W in enumerate(M.L):
        h = M.rms(x, W['attn_norm.weight'])
        q = (h @ W['attn_q.weight'] + W['attn_q.bias']).reshape(1, M.nh, M.hd); k = (h @ W['attn_k.weight'] + W['attn_k.bias']).reshape(1, M.nkv, M.hd)
        v = (h @ W['attn_v.weight'] + W['attn_v.bias']).reshape(1, M.nkv, M.hd); q = M.rope(q, pos); k = M.rope(k, pos)
        Kc = np.concatenate([KF[i], k]); Vc = np.concatenate([VF[i], v])
        qg = q.reshape(1, M.nkv, gq, M.hd).transpose(1, 2, 0, 3); sc = np.einsum('kgnd,lkd->kgnl', qg, Kc) * float(M.hd ** -0.5)
        sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
        o = np.einsum('kgnl,lkd->kgnd', sc, Vc).transpose(2, 0, 1, 3).reshape(1, M.d); x = x + o @ W['attn_output.weight']
        hh = M.rms(x, W['ffn_norm.weight']); a = hh @ W['ffn_gate.weight']; a = a / (1 + np.exp(-a)) * (hh @ W['ffn_up.weight']); x = x + a @ W['ffn_down.weight']
        out.append(x[0].copy())
    return np.stack(out)
# frame keys/values per layer
KF, VF = [], []
x = M.embed(frame); n = len(frame); pos = np.arange(n); gq = M.nh // M.nkv
for i, W in enumerate(M.L):
    h = M.rms(x, W['attn_norm.weight'])
    q = (h @ W['attn_q.weight'] + W['attn_q.bias']).reshape(n, M.nh, M.hd); k = (h @ W['attn_k.weight'] + W['attn_k.bias']).reshape(n, M.nkv, M.hd)
    v = (h @ W['attn_v.weight'] + W['attn_v.bias']).reshape(n, M.nkv, M.hd); q = M.rope(q, pos); k = M.rope(k, pos); KF.append(k); VF.append(v)
    qg = q.reshape(n, M.nkv, gq, M.hd).transpose(1, 2, 0, 3); sc = np.einsum('kgnd,lkd->kgnl', qg, k) * float(M.hd ** -0.5)
    sc = np.where((np.arange(n)[None, :] > pos[:, None])[None, None], -1e30, sc); sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
    o = np.einsum('kgnl,lkd->kgnd', sc, v).transpose(2, 0, 1, 3).reshape(n, M.d); x = x + o @ W['attn_output.weight']
    hh = M.rms(x, W['ffn_norm.weight']); a = hh @ W['ffn_gate.weight']; a = a / (1 + np.exp(-a)) * (hh @ W['ffn_up.weight']); x = x + a @ W['ffn_down.weight']
assert np.allclose(x, S0[-1], atol=1e-2)
R = {l: [] for l in LV}
for j, t in enumerate(vocab):
    s = one(t)
    for l in LV: R[l].append(s[l])
    if j % 1000 == 0: print(j, flush=True)
res = dict(vocab=np.array(vocab))
for l in LV:
    X = np.array(R[l], np.float32); X = X / (np.sqrt((X * X).mean(1, keepdims=True)) + 1e-6); mu = X.mean(0); U, S, Vt = np.linalg.svd(X - mu, full_matrices=False)
    Z = (X - mu) @ Vt[:DIM].T; Z /= Z.std(0) + 1e-6; res[f'L{l}'] = Z.astype(np.float32)
    print('level', l, 'variance kept', round(float((S[:DIM] ** 2).sum() / (S ** 2).sum()), 3))
np.savez(OUT, **res)
