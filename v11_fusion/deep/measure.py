"""Where, inside the GGUF, is the next piece of the solution? For every layer 0..24, a linear readout (learned on problems
0..TR-1, measured on the others, never seen) from the state at the last position to the next piece, ranked among all pieces of
the answers' vocabulary. Split by kind of position, because the decision lives in few of them:
  new_num   a number written for the first time in a step (outside <<..>>, not the copy after >>)   <- the decisive ones
  operator  + - * / written outside <<..>>                                                           <- decisive
  final     the number after ####                                                                     <- decisive
  inside    inside <<...= (a copy of the expression already written)
  result    the value after '=' inside << or after >> (the world computes it)
  word      everything else
Reference: the donor's own top-1 / top-5 at the same position (what the whole GGUF does with all its layers).
  python measure.py DIR TR OUT.json"""
import sys, os, re, json, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
DIR, TR, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
g, M, T = QA.load('/home/claude/data/donor/qwen.gguf')
pb = lambda i: T.piece_bytes(int(i)).decode('utf8', 'replace')
files = sorted(glob.glob(os.path.join(DIR, 'p*.npz')))
def kinds(a):
    out = []; text = ''; inside = False; after = False; res = False
    for t in a:
        p = pb(t); s = p.strip()
        k = 'word'
        if text.rstrip().endswith('####') or (after and s[:1].isdigit() and res): k = 'final'
        if '####' in text: k = 'final' if s[:1].isdigit() or s[:1] == '-' else 'word'
        elif text.rfind('<<') > text.rfind('>>'):
            k = 'result' if text[text.rfind('<<'):].count('=') else 'inside'
        elif text.endswith('>>') or (re.search(r'>>\d*$', text) and s[:1].isdigit()): k = 'result'
        elif s[:1].isdigit() or (s[:1] in '.,' and re.search(r'\d$', text) and len(s) > 1):
            k = 'new_num'
        elif s[:1] in '+-*/x' and len(s) <= 2 and re.search(r'[\d)]\s*$', text): k = 'operator'
        out.append(k); text += p
    return out
Xs = {l: [[], []] for l in range(25)}; Y = [[], []]; K = [[], []]; D = [[], []]; V = set()
for fi, f in enumerate(files):
    z = np.load(f); ids = z['ids']; L0 = int(z['L0']); S = z['S']; top = z['top']; a = ids[L0:]; sp = int(fi >= TR)
    ks = kinds(a)
    for j in range(len(a)):
        pos = L0 + j - 1
        for l in range(25): Xs[l][sp].append(S[l, pos])
        Y[sp].append(int(a[j])); K[sp].append(ks[j]); D[sp].append((int(top[pos, 0] == a[j]), int(a[j] in top[pos])))
        V.add(int(a[j]))
V = np.array(sorted(V)); vi = {t: i for i, t in enumerate(V)}
E = np.stack([M.embed([int(t)])[0] for t in V]); E = E / np.linalg.norm(E, axis=1, keepdims=True)
yi = [np.array([vi[t] for t in Y[s]]) for s in (0, 1)]; Kn = [np.array(K[s]) for s in (0, 1)]
print('positions train', len(Y[0]), 'test', len(Y[1]), 'vocab', len(V), flush=True)
kinds_all = ['new_num', 'operator', 'final', 'inside', 'result', 'word']
res = {'n': {k: int((Kn[1] == k).sum()) for k in kinds_all}}
d1 = np.array(D[1]); res['donor'] = {k: [round(float(d1[Kn[1] == k, 0].mean()), 3), round(float(d1[Kn[1] == k, 1].mean()), 3)] for k in kinds_all}
print('donor top1/top5', res['donor'], flush=True)
res['layers'] = {}
for l in range(25):
    Xtr = np.array(Xs[l][0], np.float32); Xte = np.array(Xs[l][1], np.float32)
    mu = Xtr.mean(0); sd = Xtr.std(0) + 1e-6; A = (Xtr - mu) / sd
    W = np.linalg.solve(A.T @ A + 0.05 * len(A) * np.eye(A.shape[1]), A.T @ E[yi[0]])
    Z = ((Xte - mu) / sd) @ W; sc = Z @ E.T; rk = (sc > sc[np.arange(len(sc)), yi[1]][:, None]).sum(1)
    res['layers'][l] = {k: [round(float((rk[Kn[1] == k] < 1).mean()), 3), round(float((rk[Kn[1] == k] < 12).mean()), 3)] for k in kinds_all}
    print(l, res['layers'][l], flush=True)
json.dump(res, open(OUT, 'w'), indent=1)
