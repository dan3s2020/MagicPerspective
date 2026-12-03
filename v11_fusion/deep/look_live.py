"""Live look: the GGUF reads what is written (numpy, with a cache of what it already read, layers 0..LK) and gives where each
head looks from the last position. Same features as look_feats.py. The GGUF writes nothing."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
LK = int(os.environ.get('LK', '16'))
_M = []
def model():
    if not _M: _M.append(QA.load(os.environ.get('LOOK_GGUF', '/home/claude/dl/models/qwen2.5-0.5b-instruct-q4_k_m.gguf'))[1])
    return _M[0]
class Reader:
    def __init__(s): s.M = model(); s.ids = []; s.K = [None] * (LK + 1); s.V = [None] * (LK + 1); s.w = None
    def feed(s, new):
        M = s.M; n0 = len(s.ids); m = len(new); pos = np.arange(n0, n0 + m); x = M.embed(new); gq = M.nh // M.nkv
        for i in range(LK + 1):
            W = M.L[i]; h = M.rms(x, W['attn_norm.weight'])
            q = M.rope((h @ W['attn_q.weight'] + W['attn_q.bias']).reshape(m, M.nh, M.hd), pos); k = M.rope((h @ W['attn_k.weight'] + W['attn_k.bias']).reshape(m, M.nkv, M.hd), pos)
            v = (h @ W['attn_v.weight'] + W['attn_v.bias']).reshape(m, M.nkv, M.hd)
            s.K[i] = k if s.K[i] is None else np.concatenate([s.K[i], k]); s.V[i] = v if s.V[i] is None else np.concatenate([s.V[i], v])
            n = n0 + m; qg = q.reshape(m, M.nkv, gq, M.hd).transpose(1, 2, 0, 3); sc = np.einsum('kgnd,lkd->kgnl', qg, s.K[i]) * float(M.hd ** -0.5)
            sc = np.where((np.arange(n)[None, :] > pos[:, None])[None, None], -1e30, sc); sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
            if i == LK: s.w = sc.reshape(M.nh, m, n)[:, -1]; break
            x = x + np.einsum('kgnl,lkd->kgnd', sc, s.V[i]).transpose(2, 0, 1, 3).reshape(m, M.d) @ W['attn_output.weight']
            hh = M.rms(x, W['ffn_norm.weight']); a = hh @ W['ffn_gate.weight']; a = a / (1 + np.exp(-a)) * (hh @ W['ffn_up.weight']); x = x + a @ W['ffn_down.weight']
        s.ids += list(new)
    def look_feats(s, ids, cand_tok):
        if ids[:len(s.ids)] != s.ids: s.__init__()
        if len(ids) > len(s.ids): s.feed(ids[len(s.ids):])
        w = s.w; ctx = np.array(s.ids); nxt = np.r_[ctx[1:], -1]; rows = np.zeros((len(cand_tok), 5), np.float32)
        for j, tid in enumerate(cand_tok):
            on = ctx == tid; af = nxt == tid
            if on.any(): mm = w[:, on].sum(1); rows[j, 0], rows[j, 1], rows[j, 2] = mm.mean(), mm.max(), mm[0]
            if af.any(): mm = w[:, af].sum(1); rows[j, 3], rows[j, 4] = mm.mean(), mm.max()
        return rows
if __name__ == '__main__':      # self-check: reading token by token with the cache = reading the whole text at once
    M = model(); T = QA.QC.Tok(QA.QC.GGUF(os.environ.get('LOOK_GGUF', '/home/claude/dl/models/qwen2.5-0.5b-instruct-q4_k_m.gguf')))
    ids = T.encode('Question: Tom has 3 apples and buys 5 more. How many?\nAnswer: Tom has 3+5 = 8')
    a = Reader(); a.feed(ids); w_all = a.w.copy(); b = Reader(); b.feed(ids[:10])
    for t in ids[10:]: b.feed([t])
    print('max |look difference|', float(np.abs(w_all - b.w).max()))
