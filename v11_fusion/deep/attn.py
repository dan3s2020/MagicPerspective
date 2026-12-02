"""The transfer station: at every position where a NEW number starts (outside <<..>>), which earlier number does each attention
head of each layer pull, and is it the number the solution writes next? Numbers in context = maximal digit runs (question +
answer so far). A head 'pulls' the number whose digit positions receive the most of its attention from the query position.
  python attn.py FROM N OUT.json"""
import sys, os, re, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
FR, N, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
g, M, T = QA.load('/home/claude/data/donor/qwen.gguf'); pb = lambda i: T.piece_bytes(int(i)).decode('utf8', 'replace')
rows = [json.loads(l) for l in open('/home/claude/work/eyes_test/train.jsonl')]
def forward_attn(ids):
    n = len(ids); pos = np.arange(n); x = M.embed(ids); gq = M.nh // M.nkv; A = []
    for i, W in enumerate(M.L):
        h = M.rms(x, W['attn_norm.weight'])
        q = (h @ W['attn_q.weight'] + W['attn_q.bias']).reshape(n, M.nh, M.hd); k = (h @ W['attn_k.weight'] + W['attn_k.bias']).reshape(n, M.nkv, M.hd)
        v = (h @ W['attn_v.weight'] + W['attn_v.bias']).reshape(n, M.nkv, M.hd); q = M.rope(q, pos); k = M.rope(k, pos)
        qg = q.reshape(n, M.nkv, gq, M.hd).transpose(1, 2, 0, 3); sc = np.einsum('kgnd,lkd->kgnl', qg, k) * float(M.hd ** -0.5)
        sc = np.where((np.arange(n)[None, :] > pos[:, None])[None, None], -1e30, sc); sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
        A.append(sc.reshape(M.nh, n, n).astype(np.float32))
        o = np.einsum('kgnl,lkd->kgnd', sc, v).transpose(2, 0, 1, 3).reshape(n, M.d); x = x + o @ W['attn_output.weight']
        hh = M.rms(x, W['ffn_norm.weight']); a = hh @ W['ffn_gate.weight']; a = a / (1 + np.exp(-a)) * (hh @ W['ffn_up.weight']); x = x + a @ W['ffn_down.weight']
    return np.stack(A)            # L, H, n, n
hits = np.zeros((24, M.nh)); tot = 0; avail = 0; mass = np.zeros((24, M.nh)); ex = []
for k, r in enumerate(rows[FR:FR + N]):
    q = T.encode('Question: ' + r['question'].strip() + '\nAnswer:'); a = T.encode(' ' + r['answer'].strip()); ids = q + a
    if len(ids) > 260: continue
    P = [pb(t) for t in ids]; A = forward_attn(ids)
    runs = []; i = 0                                           # numbers in the text: maximal digit runs (with , and . inside)
    while i < len(ids):
        if P[i].strip()[:1].isdigit() and P[i].strip() == P[i].strip().strip():
            j = i + 1
            while j < len(ids) and (P[j].isdigit() or (P[j] in ',.' and j + 1 < len(ids) and P[j + 1][:1].isdigit())): j += 1
            runs.append((i, j, ''.join(P[i:j]).strip().replace(',', ''))); i = j
        else: i += 1
    text = ''
    for t in range(len(q), len(ids)):
        p = P[t]; s = p.strip()
        start = any(st == t for st, en, _ in runs)
        inside = text.rfind('<<') > text.rfind('>>') or text.endswith('>>') or '####' in text
        if start and not inside:
            num = next(v for st, en, v in runs if st == t); prev = [(st, en, v) for st, en, v in runs if en <= t]
            if any(v == num for _, _, v in prev):              # the number exists earlier: can it be pulled?
                avail += 1; qp = t - 1
                for L in range(24):
                    for H in range(M.nh):
                        w = A[L, H, qp]; sc = [w[st:en].sum() for st, en, _ in prev]; b = int(np.argmax(sc))
                        hits[L, H] += prev[b][2] == num; mass[L, H] += sum(s_ for s_, (_, _, v) in zip(sc, prev) if v == num)
            tot += 1
        text += p
    if k % 10 == 0: print(k, 'new numbers', tot, 'pullable', avail, flush=True)
acc = hits / max(1, avail); bestL = acc.max(1)
print('pullable new numbers', avail, 'of', tot)
for L in range(24): print(L, 'best head', int(acc[L].argmax()), round(float(bestL[L]), 3), 'mean mass on right number', round(float((mass[L] / max(1, avail)).max()), 3))
json.dump(dict(tot=tot, avail=avail, acc=acc.round(3).tolist(), mass=(mass / max(1, avail)).round(3).tolist()), open(OUT, 'w'))
