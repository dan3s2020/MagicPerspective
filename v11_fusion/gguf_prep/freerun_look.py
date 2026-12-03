# + LOOK (opt-in, LOOK=1): where the GGUF looks while it reads (attention at depth LK on each candidate), read live with a numpy
# KV cache of the same GGUF; the GGUF still never writes.
# Writing alone on the never-lived problems C, eyes closed (no GGUF at all): the closed-eyes map alone vs V11 choosing among
# the same candidates with the same features. Both with the arithmetic move (what stands in <<EXPR= is computed).
import sys, os, pickle, re, json, time, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, '/home/claude/bmain/organism_app')
import eyes_gpu as EG
from eyes_life import calc, final_of
from engine.portal import Brain, batch_graphs
from engine.backend import make_backend
GW = sys.argv[1]; BRAINS = sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else []; NT = int(sys.argv[3]) if len(sys.argv) > 3 else 100
os.environ['FUSION_GW'] = GW
from worlds.gguftext import GTextMind2, GTextMind
LOOK = os.environ.get('LOOK') == '1'
if LOOK:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'deep')); import look_live as LL
D = pickle.load(open(GW, 'rb')); CQ = pickle.load(open(GW.replace('.pkl', '_cq.pkl'), 'rb'))
P = D['P'].astype(np.float32); pieces = D['pieces']; b = D['bridge']; digit = D['digit']; V = len(pieces)
mk = lambda k: (lambda x, m=D['maps'][k]: ((x - m[0]) / m[1]) @ m[2])
f_b, f_o, f_e = mk('b'), mk('o'), mk('e'); TOPK = 12; EYES = None; TOK = D['toks']
prow = {}
for i, p in enumerate(pieces): prow.setdefault(p, i)
def greedy(s):
    out = []; i = 0
    while i < len(s):
        for L in range(min(12, len(s) - i), 0, -1):
            if s[i:i + L] in prow: out.append(prow[s[i:i + L]]); i += L; break
        else: i += 1
    return out
def own(c, L0):
    q = P[c[:L0]].mean(0); used = set(c[L0:]); rest = [r for r in c[:L0] if r not in used] or c[:L0]
    return np.concatenate([P[c[-1]], P[c[-4:]].mean(0), P[c[-16:]].mean(0), q, P[rest].mean(0)])[None].astype(np.float32)
def step_feats(cur, L0, qset, open_=False, reader=None):
    xo = own(cur, L0); Lb = (f_b(EG.np_forward(b, xo)) @ P.T)[0]; Lo = (f_o(xo) @ P.T)[0]
    if open_:
        st = EYES.last([[TOK[r] for r in cur]]); Le = (f_e(st) @ P.T)[0]
        cand = np.array(list(dict.fromkeys(list(np.argsort(-Le)[:TOPK]) + list(np.argsort(-Lb)[:TOPK]) + list(np.argsort(-Lo)[:TOPK]) + qset))[:64]); feats = []; Ls = (Le, Lb, Lo)
    else:
        cand = np.array(list(dict.fromkeys(list(np.argsort(-Lb)[:TOPK]) + list(np.argsort(-Lo)[:TOPK]) + qset))[:64]); feats = [np.zeros(len(cand)), np.zeros(len(cand))]; Ls = (Lb, Lo); Le = None
    for L in Ls:
        z = (L - L.mean()) / (L.std() + 1e-9); zc = z[cand]; pr = np.exp(zc - zc.max()); pr /= pr.sum(); rk = np.argsort(np.argsort(-L))[cand]; feats += [pr, 1.0 / (1.0 + rk)]
    last = {}
    for k, t in enumerate(cur): last[t] = k
    inq = np.isin(cand, qset).astype(np.float32); rec = np.array([1.0 / (1 + len(cur) - 1 - last[c]) if c in last else 0.0 for c in cand])
    feats += [inq, rec, digit[cand].astype(np.float32), (cand == cur[-1]).astype(np.float32)]
    if reader is not None:
        lf = reader.look_feats([TOK[r] for r in cur], [TOK[int(c)] for c in cand]); feats += [lf[:, j] for j in range(lf.shape[1])]
    return cand, np.stack(feats, 1).astype(np.float32), (Le if open_ else Lb)
class W_: closed = True; family = 'gtextc2'
class Wo_: closed = False; family = 'gtext'
def v11_pick(brain, cand, X, cur, qset, Mind, open_=False):
    st = dict(cand=cand.astype(np.int32), X=X, gold=-1, rest=np.zeros(0, np.int32), self=cur[-1], ctx=np.array(cur[-8:], np.int32), qrows=np.array(qset, np.int32))
    w = Wo_() if open_ else W_(); w.pos_list = [st]; w.k = 1; m = Mind.__new__(Mind); m.w = w; m.D = D; m.t = 0; m.correct = 0
    m.cand = cand; m.X = X; m.gold = -1; m.rest = set(); m.selfw = cur[-1]; m.N = len(cand) + 1
    if Mind is GTextMind2: m.ctx = [int(c) for c in dict.fromkeys(st['ctx'][::-1].tolist())][:8]; m.q = [int(c) for c in qset[:30]]; m.nc = len(cand); m.N = 1 + m.nc + len(m.ctx) + len(m.q)
    g = m.graph(); G, offs = batch_graphs(brain, [g]); out = brain.forward(G); q = brain.be.to_numpy(out['q'])[1:1 + len(cand)]
    return int(cand[int(np.argmax(q))])
def write(Q, A, chooser, maxlen, open_=False):
    qset = list(dict.fromkeys(Q)); cur = list(Q); said = []; L0 = len(Q); reader = LL.Reader() if LOOK else None
    while len(said) < maxlen:
        text = ''.join(pieces[r] for r in said); m = re.search(r'<<([^<>=]*)=$', text)
        if m and calc(m.group(1)) is not None:
            v = calc(m.group(1)); new = greedy(v + '>>' + v); said += new; cur += new; continue
        cand, X, Lb = step_feats(cur, L0, qset, open_, reader); r = chooser(cand, X, cur, qset, Lb)
        said.append(r); cur.append(r); s2 = ''.join(pieces[x] for x in said)
        if '####' in s2 and final_of(s2) is not None and '\n' in s2.split('####', 1)[1]: break
    return ''.join(pieces[r] for r in said)
MODES = os.environ.get('MODES', 'closed').split(','); choosers = {}
if 'closed' in MODES: choosers['closed map alone'] = (lambda cand, X, cur, qset, Lb: int(np.argmax(Lb)), False)
if 'open' in MODES or 'openv11' in MODES:
    import eyes_life as EL; EYES = EL.Eyes(os.environ['GGUF'], 0.83, 2, 1024, lambda m: None, lambda m: None)
    if 'open' in MODES: choosers['eyes-open map alone'] = (lambda cand, X, cur, qset, Lb: int(np.argmax(Lb)), True)
be = make_backend('cpu')
for bp in BRAINS:
    from engine.organs import OrganBrain
    try: br = Brain.load(bp, backend=be)
    except ValueError: br = OrganBrain.load(bp, backend=be)
    Mind = GTextMind2 if 'v2' in bp or '2' in os.path.basename(bp).split('_')[0] else GTextMind
    op = 'open' in os.path.basename(bp)
    choosers[f'V11 {os.path.basename(bp)}'] = ((lambda br, Mind, op: (lambda cand, X, cur, qset, Lb: v11_pick(br, cand, X, cur, qset, Mind, op)))(br, Mind, op), op)
res = {}; ex = {}
for name, (ch, op) in choosers.items():
    whole = right = 0; t0 = time.time()
    for k in range(NT):
        Q, A = CQ['Q'][k], CQ['A'][k]; gold = ''.join(pieces[r] for r in A); out = write(Q, A, ch, len(A) + 24, op)
        whole += out.strip().startswith(gold.strip()); fo = final_of(out); right += fo is not None and fo == final_of(gold)
        if k < 2: ex.setdefault(name, []).append(out[:200])
    res[name] = dict(whole=whole, final=right, n=NT, s=round(time.time() - t0)); print(name, res[name], flush=True)
for name, outs in ex.items(): print('---', name); [print('   ', o.replace('\n', ' / ')) for o in outs]
print('gold:', [''.join(pieces[r] for r in CQ['A'][k])[:200].replace('\n', ' / ') for k in range(2)])
json.dump(res, open(os.environ.get('OUT', GW.replace('.pkl', '_freerun.json')), 'w'), indent=1)
