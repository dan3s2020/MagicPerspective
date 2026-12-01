# The eyes' evidence for V11's new world (GGUF text). SmolLM2-135M only READS. Three separate sets:
#  A (600 texts): the eyes' maps are learned here (eye map, bridge, closed map, own map) - never seen by V11 or the test
#  B (900 texts): V11 lives these (windows of positions); C (100 texts): new problems, never lived by anything (test)
# For every position of B and C: candidate words (union of what each sight ranks high + the question's words), with features.
import sys, os, json, time, random, numpy as np
sys.path.insert(0, '/home/claude/bmain/organism_app'); os.environ.setdefault('EYES_LLAMA_ARGS', '-t 1 -tb 1')
import eyes_life as EL, eyes_gpu as EG
GG = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/data/donor/SmolLM2-135M-Instruct-Q4_K_M.gguf'; OUT = sys.argv[2] if len(sys.argv) > 2 else 'gw_smol.npz'
NA, NB, NC, TOPK = int(os.environ.get('NA', 600)), int(os.environ.get('NB', 2000)), 100, 12; LAM = 0.0005
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
E = EL.Eyes(GG, 0.83, 2, 1024, lambda m: None, lambda m: None)
rows = [json.loads(l) for l in open(os.environ.get('DATA', '/home/claude/work/eyes_test/train.jsonl'))]
data = []
for r in rows:
    Q = E.tokenize('Question: ' + r['question'].strip() + '\nAnswer:'); A = E.tokenize(' ' + r['answer'].strip())
    if len(Q) <= 200 and 2 <= len(A) <= 160: data.append((r['question'], r['answer'], Q, A))
    if len(data) >= NA + NB + NC: break
C_, A_, B_ = data[:NC], data[NC:NC + NA], data[NC + NA:]
log('sets', len(A_), len(B_), len(C_))
toks = sorted({t for d in data for t in d[2] + d[3]}); ix = {t: i for i, t in enumerate(toks)}
P = np.concatenate([E.places(toks[i:i + 256]) for i in range(0, len(toks), 256)]).astype(np.float32); P -= P.mean(0); P /= np.linalg.norm(P, axis=1, keepdims=True) + 1e-9
pieces = [E.detok([t]) for t in toks]; log('world', len(toks))
def own_seq(q, a):
    L0 = len(q); F = np.array([ix[t] for t in q + a]); n = len(a); R = P[F].astype(np.float64); cs = np.vstack([np.zeros((1, R.shape[1])), np.cumsum(R, 0)]); e = np.arange(L0 - 1, L0 - 1 + n)
    def win(k): lo = np.maximum(0, e + 1 - k); return (cs[e + 1] - cs[lo]) / (e + 1 - lo)[:, None]
    qm = R[:L0].mean(0); rs = R[:L0].sum(0); rc = L0; used = set(); rest = np.empty((n, R.shape[1]))
    for i in range(n):
        if i:
            t = a[i - 1]
            if t not in used:
                used.add(t); hit = [k for k in range(L0) if q[k] == t]
                if hit: rs = rs - R[hit].sum(0); rc -= len(hit)
        rest[i] = rs / rc if rc > 0 else qm
    return np.hstack([R[e], win(4), win(16), np.repeat(qm[None], n, 0), rest]).astype(np.float32)
def read(S):
    out = []
    for i in range(0, len(S), 16):
        St = E.states_many([d[2] + d[3][:-1] for d in S[i:i + 16]])
        for d, Es in zip(S[i:i + 16], St): out.append(Es[len(d[2]) - 1:].astype(np.float32))
    return out
t0 = time.time(); EA = read(A_); log('read A', round(time.time() - t0))
XoA = [own_seq(d[2], d[3]) for d in A_]; YA = np.concatenate([P[[ix[t] for t in d[3]]] for d in A_])
MAPS = {}
def ridge(X, Y, name):
    mu = X.mean(0); sd = X.std(0) + 1e-6; Xz = (X - mu) / sd; W = np.linalg.solve(Xz.T @ Xz + LAM * len(Xz) * np.eye(X.shape[1]), Xz.T @ Y)
    MAPS[name] = (mu.astype(np.float32), sd.astype(np.float32), W.astype(np.float32)); return lambda x: ((x - mu) / sd) @ W
f_e = ridge(np.concatenate(EA), YA, 'e')
# the bridge (own eyes -> the GGUF's eye state), learned from A
Xo = np.concatenate(XoA).astype(np.float16); Ye = np.concatenate(EA).astype(np.float16)
b = EG.small_bridge(n=Xo.shape[1], H=1024, d=Ye.shape[1]); b['omu'] = Xo.astype(np.float32).mean(0); b['osd'] = Xo.astype(np.float32).std(0) + 1e-6
b['emu'] = Ye.astype(np.float32).mean(0); b['esd'] = Ye.astype(np.float32).std(0) + 1e-6
for ep in range(8): mse = EG.np_train(b, Xo, Ye, np.random.permutation(len(Xo)))
log('bridge mse', round(mse, 3))
f_b = ridge(EG.np_forward(b, Xo), YA, 'b'); f_o = ridge(Xo.astype(np.float32), YA, 'o')
digit = np.array([p.strip()[:1].isdigit() for p in pieces])
def features(S, ES, tag):
    """per text: list of positions; each: candidate ids, features [n, 10], gold, rest-of-answer set"""
    out = []; hit = {'e': 0, 'b': 0, 'o': 0, 'cand': 0, 'n': 0}
    for d, Es in zip(S, ES):
        q, a = d[2], d[3]; Xo_ = own_seq(q, a); Le = f_e(Es) @ P.T; Lb = f_b(EG.np_forward(b, Xo_)) @ P.T; Lo = f_o(Xo_) @ P.T
        qset = [ix[t] for t in dict.fromkeys(q)]; T = []
        for i in range(len(a)):
            g = ix[a[i]]; cur = q + a[:i]
            cand = list(dict.fromkeys(list(np.argsort(-Le[i])[:TOPK]) + list(np.argsort(-Lb[i])[:TOPK]) + list(np.argsort(-Lo[i])[:TOPK]) + qset))
            cand = np.array(cand[:64]); feats = []
            for L in (Le[i], Lb[i], Lo[i]):
                z = (L - L.mean()) / (L.std() + 1e-9); zc = z[cand]; pr = np.exp(zc - zc.max()); pr /= pr.sum()
                rk = np.argsort(np.argsort(-L))[cand]; feats += [pr, 1.0 / (1.0 + rk)]
            last = {}
            for k, t in enumerate(cur): last[ix[t]] = k
            inq = np.isin(cand, qset).astype(np.float32); rec = np.array([1.0 / (1 + len(cur) - 1 - last[c]) if c in last else 0.0 for c in cand])
            feats += [inq, rec, digit[cand].astype(np.float32), np.array([1.0 if c == ix[cur[-1]] else 0.0 for c in cand])]
            rest = set(ix[t] for t in a[i:])
            T.append(dict(cand=cand.astype(np.int32), X=np.stack(feats, 1).astype(np.float32), gold=g, rest=np.array(sorted(rest), np.int32), self=ix[cur[-1]],
                          ctx=np.array([ix[t] for t in cur[-8:]], np.int32), qrows=np.array(qset, np.int32)))
            hit['e'] += int(Le[i].argmax() == g); hit['b'] += int(Lb[i].argmax() == g); hit['o'] += int(Lo[i].argmax() == g); hit['cand'] += int(g in cand); hit['n'] += 1
        out.append(T)
    log(tag, 'argmax alone: eyes', round(hit['e'] / hit['n'], 4), 'closed (bridge)', round(hit['b'] / hit['n'], 4), 'own', round(hit['o'] / hit['n'], 4), 'gold among candidates', round(hit['cand'] / hit['n'], 4))
    return out, {k: v / hit['n'] for k, v in hit.items() if k != 'n'}
t0 = time.time(); EB = read(B_); EC = read(C_); log('read B C', round(time.time() - t0))
FB, hB = features(B_, EB, 'B'); FC, hC = features(C_, EC, 'C (new)')
import pickle
pickle.dump(dict(pieces=pieces, toks=toks, B=FB, C=FC, P=P.astype(np.float16), maps=MAPS, bridge=b, digit=digit, base={'B': hB, 'C': hC}, Ctext=[(d[0], d[1]) for d in C_], Btext=[(d[0], d[1]) for d in B_]), open(OUT.replace('.npz', '.pkl'), 'wb'), protocol=4)
log('saved', OUT.replace('.npz', '.pkl')); E.close()
