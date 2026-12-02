"""Path A, step 1: the GGUF is the organism's body, and the organism takes over parts of it.
For the first L layers the GGUF does NOT run: each piece enters directly at level L with the organism's own memory of it
(the mean state that piece had at level L in everything the organism lived - context-aware means, as in All-for-One / CAMA).
Pieces it never lived fall back to the donor (counted). Layers L..23 run as usual, with a cache. Greedy writing on NEW problems.
  python body.py L1,L2,... N OUT.json"""
import sys, os, re, json, glob, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
LVS, NP, OUT = [int(x) for x in sys.argv[1].split(',')], int(sys.argv[2]), sys.argv[3]
FROM = int(os.environ.get('FROM', 2000)); TAIL = int(os.environ.get('TAIL', 24)); TR_A = np.load('/home/claude/work/translators.npz')[f'A{TAIL}'] if TAIL < 24 else None; MAXT = int(os.environ.get('MAXT', 160))
g, M, T = QA.load('/home/claude/data/donor/qwen.gguf'); pb = lambda i: T.piece_bytes(int(i)).decode('utf8', 'replace')
rows = [json.loads(l) for l in open('/home/claude/work/eyes_test/train.jsonl')][FROM:FROM + NP]
# the organism's memory: per level, per piece, the mean state it had there in what was lived (problems 0..399)
need = sorted(set(l for l in LVS if l > 0)); MEM = {l: {} for l in need}
acc = {l: {} for l in need}
for f in sorted(glob.glob('/home/claude/work/deep/p*.npz')):
    z = np.load(f); ids = z['ids']; S = z['S']
    for l in need:
        A = acc[l]
        for t, s in zip(ids, S[l]):
            a = A.get(int(t))
            if a is None: A[int(t)] = [s.astype(np.float64), 1]
            else: a[0] += s; a[1] += 1
for l in need: MEM[l] = {t: (a[0] / a[1]).astype(np.float32) for t, a in acc[l].items()}
print('memory: pieces lived', len(MEM[need[0]]) if need else 0, flush=True)

class Body:
    def __init__(s, L): s.L = L; s.K = [np.zeros((0, M.nkv, M.hd), np.float32) for _ in range(M.nl)]; s.V = [np.zeros((0, M.nkv, M.hd), np.float32) for _ in range(M.nl)]; s.n = 0; s.fall = 0; s.own = 0
    def enter(s, ids):
        """state of the new pieces at level L: organism memory, or the donor for the first L layers if never lived"""
        if s.L == 0: return M.embed(ids), 0
        x = np.zeros((len(ids), M.d), np.float32); miss = []
        for i, t in enumerate(ids):
            m = MEM[s.L].get(int(t))
            if m is None: miss.append(i)
            else: x[i] = m
        s.own += len(ids) - len(miss); s.fall += len(miss)
        if miss:   # donor runs layers 0..L-1 for the unknown pieces only, alone (no context: the organism's waiting stage)
            for i in miss:
                y = M.embed([ids[i]])
                for W in M.L[:s.L]: y = s.block(W, y, None, alone=True)
                x[i] = y[0]
        return x, len(miss)
    def block(s, W, x, li, alone=False):
        n = len(x); gq = M.nh // M.nkv; h = M.rms(x, W['attn_norm.weight'])
        q = (h @ W['attn_q.weight'] + W['attn_q.bias']).reshape(n, M.nh, M.hd); k = (h @ W['attn_k.weight'] + W['attn_k.bias']).reshape(n, M.nkv, M.hd)
        v = (h @ W['attn_v.weight'] + W['attn_v.bias']).reshape(n, M.nkv, M.hd)
        if alone: pos = np.zeros(n, int); Kc, Vc, base = k, v, 0
        else:
            pos = np.arange(s.n, s.n + n); q = M.rope(q, pos); k = M.rope(k, pos)
            s.K[li] = np.concatenate([s.K[li], k]); s.V[li] = np.concatenate([s.V[li], v]); Kc, Vc, base = s.K[li], s.V[li], s.n
        if alone: q = M.rope(q, pos); k = M.rope(k, pos); Kc = k
        qg = q.reshape(n, M.nkv, gq, M.hd).transpose(1, 2, 0, 3); sc = np.einsum('kgnd,lkd->kgnl', qg, Kc) * float(M.hd ** -0.5)
        qpos = np.arange(base, base + n); sc = np.where((np.arange(len(Kc))[None, :] > qpos[:, None])[None, None], -1e30, sc)
        sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
        o = np.einsum('kgnl,lkd->kgnd', sc, Vc).transpose(2, 0, 1, 3).reshape(n, M.d); x = x + o @ W['attn_output.weight']
        hh = M.rms(x, W['ffn_norm.weight']); a = hh @ W['ffn_gate.weight']; a = a / (1 + np.exp(-a)) * (hh @ W['ffn_up.weight'])
        return x + a @ W['ffn_down.weight']
    def step(s, ids):
        x, _ = s.enter(ids)
        for li in range(s.L, TAIL): x = s.block(M.L[li], x, li)
        s.n += len(ids)
        if TR_A is not None:   # the organism's own translator replaces layers TAIL..23
            xx = x[-1:] / (np.sqrt((x[-1:] ** 2).mean(-1, keepdims=True)) + 1e-6); x = np.c_[xx, np.ones(1)] @ TR_A
        return M.rms(x[-1:], M.norm) @ M.out

def final(s):
    s = s.split('\nQuestion')[0]
    m = re.search(r'####\s*\$?(-?[\d,]*\.?\d+)', s) or re.search(r'answer is:?\s*\$?(-?[\d,]*\.?\d+)', s)
    if m: return m.group(1).replace(',', '').rstrip('.')
    n = re.findall(r'-?\d[\d,]*\.?\d*', s); return n[-1].replace(',', '').rstrip('.') if n else None
res = {}; t0 = time.time()
for L in LVS:
    right = 0; tr = []; own = fall = 0
    for r in rows:
        b = Body(L); ids = T.encode('Question: ' + r['question'].strip() + '\nAnswer:'); lg = b.step(ids); out = []
        for _ in range(MAXT):
            nx = int(np.argmax(lg[0])); out.append(nx); txt = ''.join(pb(t) for t in out)
            if re.search(r'####\s*\$?-?[\d.,]+\s*\n', txt) or pb(nx) in ('<|endoftext|>', '<|im_end|>') or '\nQuestion' in txt: break
            lg = b.step([nx])
        txt = ''.join(pb(t) for t in out); gold = r['answer'].split('####')[-1].strip().replace(',', '')
        fv = final(txt)
        try: ok = fv is not None and abs(float(fv) - float(gold)) < 1e-6
        except ValueError: ok = False
        right += ok; tr.append(dict(q=r['question'], gold=gold, written=txt, right=bool(ok))); own += b.own; fall += b.fall
    res[L] = dict(tail=TAIL, right=right, n=len(rows), own_pieces=own, donor_fallback_pieces=fall, layers_taken_over=L, transcripts=tr)
    print(f'L={L}: finals right {right}/{len(rows)}  organism memory pieces {own}  donor fallback {fall}  {time.time() - t0:.0f}s', flush=True)
    print('   e.g.', repr(tr[0]['written'][:220]), flush=True)
json.dump(res, open(OUT, 'w'), indent=1)
