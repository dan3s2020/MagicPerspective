# The R loop on V11's GGUF text world (eyes open): the organism WRITES ALONE, hits walls, and the walls become its evidence.
#   python rlive.py collect GW BRAIN OUT.pkl FROM N     -> lived trajectories on training problems Btext[FROM:FROM+N]
#   python rlive.py eval GW BRAIN[,BRAIN2...] N         -> writing alone on the never-lived problems C[:N] (same as freerun2)
# Writing is done for many problems in lockstep (one GGUF read and one V11 pass per step for all of them).
import sys, os, pickle, re, json, time, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, '/home/claude/bmain/organism_app')
import eyes_gpu as EG
from eyes_life import calc, final_of
MODE, GW = sys.argv[1], sys.argv[2]; os.environ['FUSION_GW'] = GW
from engine.portal import Brain, batch_graphs
from engine.backend import make_backend
from engine.organs import OrganBrain
from worlds.gguftext import GTextMind, GTextMind3
MIND = os.environ.get('MIND', '1')
D = pickle.load(open(GW, 'rb')); P = D['P'].astype(np.float32); pieces = D['pieces']; b = D['bridge']; digit = D['digit']; TOK = D['toks']
ix = {t: i for i, t in enumerate(TOK)}
mk = lambda k: (lambda x, m=D['maps'][k]: ((x - m[0]) / m[1]) @ m[2])
f_b, f_o, f_e = mk('b'), mk('o'), mk('e'); TOPK = 12; WALLS = os.environ.get('WALLS', 'path')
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
    return np.concatenate([P[c[-1]], P[c[-4:]].mean(0), P[c[-16:]].mean(0), q, P[rest].mean(0)]).astype(np.float32)
def feats_many(curs, L0s, qsets, states):
    Xo = np.stack([own(c, L0) for c, L0 in zip(curs, L0s)]); LB = f_b(EG.np_forward(b, Xo)) @ P.T; LO = f_o(Xo) @ P.T; LE = f_e(states) @ P.T
    res = []
    for k, (cur, qset) in enumerate(zip(curs, qsets)):
        Le, Lb, Lo = LE[k], LB[k], LO[k]
        cand = np.array(list(dict.fromkeys(list(np.argsort(-Le)[:TOPK]) + list(np.argsort(-Lb)[:TOPK]) + list(np.argsort(-Lo)[:TOPK]) + qset))[:64]); feats = []
        for L in (Le, Lb, Lo):
            z = (L - L.mean()) / (L.std() + 1e-9); zc = z[cand]; pr = np.exp(zc - zc.max()); pr /= pr.sum(); rk = np.argsort(np.argsort(-L))[cand]; feats += [pr, 1.0 / (1.0 + rk)]
        last = {}
        for j, t in enumerate(cur): last[t] = j
        inq = np.isin(cand, qset).astype(np.float32); rec = np.array([1.0 / (1 + len(cur) - 1 - last[c]) if c in last else 0.0 for c in cand])
        feats += [inq, rec, digit[cand].astype(np.float32), (cand == cur[-1]).astype(np.float32)]
        res.append((cand.astype(np.int32), np.stack(feats, 1).astype(np.float32), Le))
    return res
class Wo_: closed = False; family = 'gtext'
def mind_of(cand, X, cur, qset, said=None, qn=None):
    if MIND == '3':
        w = Wo_(); w.pos_list = [dict(cand=cand, X=X, gold=-1, rest=np.zeros(0, np.int32), self=cur[-1], ctx=np.array(cur[-8:], np.int32), qrows=np.array(qset, np.int32),
                                      said=np.array(said, np.int32), qn=qn)]; w.k = 1
        m = GTextMind3.__new__(GTextMind3); m.w = w; m.D = D; m.t = 0; m.correct = 0; m._build(); return m
    w = Wo_(); m = GTextMind.__new__(GTextMind); m.w = w; m.D = D; m.t = 0; m.correct = 0
    m.cand = cand; m.X = X; m.gold = -1; m.rest = set(); m.selfw = cur[-1]; m.N = len(cand) + 1; return m
def v11_q(brain, items):
    """one batched pass: the decision values q over each state's candidates"""
    gs = [mind_of(*it).graph() for it in items]; G, offs = batch_graphs(brain, gs); q = brain.be.to_numpy(brain.forward(G)['q'])
    return [q[offs[k] + 1:offs[k] + 1 + len(it[0])] for k, it in enumerate(items)]
def shape_of(A):
    """the solution's shape as walls can see it: its expressions, its numbers (with the question's), its final, how many steps"""
    t = ''.join(pieces[r] for r in A); ex = re.findall(r'<<([^<>=]*)=', t)
    return dict(exprs=ex, nums=set(n.replace(',', '') for n in re.findall(r'\d[\d,]*(?:\.\d+)?', t)), final=final_of(t), nexpr=len(ex), A=list(A))
def is_wall(said, r, R, qnums):
    """a real wall (not a different wording): a number or an operation the solution does not have, going in circles, stopping early"""
    text = ''.join(pieces[x] for x in said); pc = pieces[r]; t2 = text + pc
    seq = said + [r]
    if len(seq) >= 5:
        g = tuple(seq[-4:]); n_own = sum(1 for i in range(len(seq) - 3) if tuple(seq[i:i + 4]) == g); A = R['A']
        n_ref = sum(1 for i in range(len(A) - 3) if tuple(A[i:i + 4]) == g)
        if n_own > max(1, n_ref): return True
    if text.rfind('<<') > text.rfind('>>'):   # inside an open expression: it must stay a beginning of one of the solution's (closing it without '=' is a wall too)
        seg = t2[text.rfind('<<') + 2:]
        return not any((e + '=').startswith(seg) for e in R['exprs'])
    m = re.search(r'<<([^<>=]*)$', t2)
    if m: return not any(e.startswith(m.group(1)) for e in R['exprs'])
    if '#' in pc and '####' not in text and text.count('<<') < R['nexpr']: return True
    if any(ch.isdigit() for ch in pc):
        m2 = re.search(r'(\d[\d,]*(?:\.\d*)?)$', t2)
        if m2:
            num = m2.group(1).replace(',', '').rstrip('.')
            if '####' in text: return not (R['final'] or '').startswith(num)
            return not any(n.startswith(num) for n in R['nums'] | qnums)
    return False
import zlib
class Medium:
    """Concept Flow Dynamics' ConstitutiveMedium (OctopusV2 CONCEPT_FLOW_DYNAMICS_DESK/IMPLEMENTATION/V1/src/medium.js), here for text:
    it predicts the resistance of a transition (candidate word) in context from lived outcomes; no 'if wall' in the learner,
    only hashed concept features and their pairs; channels: success carves a channel, a wall raises it."""
    def __init__(s, lr=0.22, B=1 << 16, cg=0.20, cd=0.002):
        s.lr, s.B, s.cg, s.cd = lr, B, cg, cd; s.w = np.zeros(B); s.bias = 0.0; s.ch = {}; s.n = 0
    def idx(s, fs): return [(zlib.crc32(f.encode()) % s.B, v) for f, v in fs]
    def predict(s, fs, ck):
        z = s.bias + sum(s.w[i] * v for i, v in s.idx(fs)); p = 1 / (1 + math.exp(-max(-30, min(30, z))))
        return min(.99, max(.01, min(.99, max(.01, p)) - s.cg * s.ch.get(ck, 0.0)))
    def learn(s, fs, ck, y, success):
        p = s.predict(fs, ck); e = p - y; s.bias -= s.lr * e * .2
        for i, v in s.idx(fs): s.w[i] -= s.lr * e * v
        o = s.ch.get(ck, 0.0); s.ch[ck] = min(1, max(0, o * (1 - s.cd) + ((1 - y) * .10 if success else -y * .04))); s.n += 1
def cls(pc):
    t = pc.strip()
    if not t: return 'nl' if '\n' in pc else 'sp'
    if t[0].isdigit(): return 'dig'
    if '#' in t: return 'hash'
    if '<<' in t or '>>' in t: return 'br'
    if t[0] in '+-*/=x': return 'op'
    if t[0] in '.,;:$%': return 'pun'
    return 'w'
def concepts(said, c, avail):
    """what the organism itself perceives about moving to c (no reference): the word, its kind, where it stands
    (inside an expression, after ####, how many steps written), whether it makes a number it has seen, whether it circles"""
    text = ''.join(pieces[x] for x in said); pc = pieces[c]; k = cls(pc); t2 = text + pc; last = pieces[said[-1]] if said else ''
    inside = re.search(r'<<[^<>]*$', t2) is not None; after = '####' in text; nst = min(3, text.count('<<'))
    num = None
    if k == 'dig':
        m2 = re.search(r'(\d[\d,]*(?:\.\d*)?)$', t2); num = m2.group(1).replace(',', '').rstrip('.') if m2 else None
    seen = 'na' if num is None else ('ok' if any(n.startswith(num) for n in avail) else 'no')
    seq = said + [c]; rep = len(seq) >= 5 and sum(1 for i in range(len(seq) - 3) if tuple(seq[i:i + 4]) == tuple(seq[-4:])) > 1
    rep2 = len(seq) >= 3 and sum(1 for i in range(len(seq) - 1) if tuple(seq[i:i + 2]) == tuple(seq[-2:])) > 2
    ctx = [f'in{int(inside)}', f'af{int(after)}', f'st{nst}', f'seen{seen}', f'rep{int(rep)}', f'rp2{int(rep2)}', 'lc' + cls(last)]
    fs = [('b', 1), ('k:' + k, 1), ('t:' + pc, 1), ('t>l:' + pc + '|' + last, .5)] + [('k|' + k + '|' + x, 1) for x in ctx] + [('t|' + pc + '|' + x, .35) for x in ctx]
    fs += [('k2|' + k + '|' + ctx[i] + '|' + ctx[j], .35) for i in range(len(ctx)) for j in range(i + 1, len(ctx))]
    return fs, k + '|' + '|'.join(ctx)
def avail_nums(s):
    t = ''.join(pieces[r] for r in s['said']); res = set(re.findall(r'>>(\d[\d.]*)', t)); return s['qn'] | {x.rstrip('.') for x in res}
MED = None; LAM = float(os.environ.get('LAM', 1.0)); MLEARN = False
def write_many(probs, brain, eyes, record=False, maxextra=24, lost=10):
    """probs: list of (Q rows, A rows). Returns outputs (text) and, if record, the lived states with the path pointer."""
    S = []
    for Q, A in probs:
        qn = set(n.replace(',', '') for n in re.findall(r'\d[\d,]*(?:\.\d+)?', ''.join(pieces[r] for r in Q)))
        S.append(dict(Q=Q, A=A, R=shape_of(A), qn=qn, cur=list(Q), said=[], L0=len(Q), qset=list(dict.fromkeys(Q)), j=0, walls=0, swalls=0, run=0, done=False, T=[]))
    def sync(s, r):    # the path pointer: right word -> advance; a word a little further on the path -> re-sync; else a wall
        A, j = s['A'], s['j']
        if j < len(A) and r == A[j]: s['j'] = j + 1; return True
        ahead = A[j + 1:j + 4]
        if r in ahead: s['j'] = j + 2 + ahead.index(r); return True
        return False
    while True:
        live = []
        for s in S:
            if s['done']: continue
            while True:   # the arithmetic move: what stands in <<EXPR= is computed (not a choice)
                text = ''.join(pieces[r] for r in s['said']); m = re.search(r'<<([^<>=]*)=$', text)
                if m and calc(m.group(1)) is not None:
                    v = calc(m.group(1)); new = greedy(v + '>>' + v); s['said'] += new; s['cur'] += new
                    for r in new: sync(s, r)
                    continue
                break
            s2 = ''.join(pieces[x] for x in s['said'])
            if len(s['said']) >= len(s['A']) + maxextra or ('####' in s2 and final_of(s2) is not None and '\n' in s2.split('####', 1)[1]) or s['run'] >= lost:
                s['done'] = True; continue
            live.append(s)
        if not live: break
        states = eyes.last([[TOK[r] for r in s['cur']] for s in live])
        F = feats_many([s['cur'] for s in live], [s['L0'] for s in live], [s['qset'] for s in live], states)
        Qs = v11_q(brain, [(cand, X, s['cur'], s['qset'], s['said'], s['qn']) for (cand, X, _), s in zip(F, live)])
        for s, (cand, X, _), q in zip(live, F, Qs):
            if MED is not None:   # the medium's resistance slows the move through it (permeability ** LAM)
                av = avail_nums(s); FC = [concepts(s['said'], int(c), av) for c in cand]; Rr = np.array([MED.predict(f, ck) for f, ck in FC])
                a = int(np.argmax(np.log(np.clip(q, 1e-6, 1)) + LAM * np.log(1 - Rr)))
                if MLEARN:   # R learned now changes the next move (the world answers for every candidate: wall or not)
                    for (f, ck), c in zip(FC, cand):
                        y = float(is_wall(s['said'], int(c), s['R'], s['qn'])); MED.learn(f, ck, y, success=(y == 0 and int(c) == int(cand[a])))
            else: a = int(np.argmax(q))
            r = int(cand[a]); A, j = s['A'], s['j']
            if record:
                pr = np.exp(q - q.max()); pr /= pr.sum(); gold = A[j] if j < len(A) else -1; gi = np.flatnonzero(cand == gold)
                s['T'].append(dict(cand=cand, X=X, gold=gold, rest=np.array(sorted(set(A[j:])), np.int32), self=s['cur'][-1], ctx=np.array(s['cur'][-8:], np.int32),
                                   qrows=np.array(s['qset'], np.int32), said=np.array(s['said'], np.int32), qn=s['qn'], conf=float(pr[a]), pgold=float(pr[gi[0]]) if len(gi) else 0.0, gold_in=bool(len(gi))))
            sw = is_wall(s['said'], r, s['R'], s['qn'])
            if record and WALLS == 'semantic':
                good = np.array([c for c in cand if not is_wall(s['said'], int(c), s['R'], s['qn'])], np.int32)
                s['T'][-1].update(swall=sw, good=good, own=r)
            s['said'].append(r); s['cur'].append(r); ok = sync(s, r)
            if record: s['T'][-1]['wall'] = (not ok) if WALLS == 'path' else sw
            s['walls'] += int(not ok); s['swalls'] += int(sw); s['run'] = 0 if (ok if WALLS == 'path' else not sw) else s['run'] + 1
    return S
def load_brain(bp, be):
    try: return Brain.load(bp, backend=be)
    except ValueError: return OrganBrain.load(bp, backend=be)
def r_weights(T):
    """Octopus R (base-r-learning-adapter): surprise = how far this error is from the error R expects (EMA mean/variance),
    correction gain grows with surprise; on top, the wall: a wrong move taken with high confidence teaches most."""
    em, ev, n = 0.0, 0.0, 0; out = []
    for st in T:
        err = -math.log(max(st['pgold'], 1e-4)) if st['gold_in'] else 9.2
        sur = math.tanh(abs(err - em) / (math.sqrt(max(ev, 1e-8)) + 0.05 + 0.10 * abs(em))) if n else math.tanh(err)
        d = err - em; em = err if not n else em + 0.2 * (err - em); ev = d * d if not n else ev + 0.15 * (d * d - ev); n += 1
        w = 0.7 + 0.9 * sur + (1.5 * st['conf'] if st['wall'] else -0.2)
        out.append(min(3.0, max(0.35, w)))
    return out
if __name__ == '__main__':
    import eyes_life as EL
    os.environ.setdefault('EYES_LLAMA_ARGS', '-t 2 -tb 2')
    be = make_backend('cpu'); EYES = EL.Eyes(os.environ['GGUF'], 0.83, 2, 1024, lambda m: None, lambda m: None)
    B = int(os.environ.get('LOCK', 10))
    if os.environ.get('MEDIUM_LOAD'): MED = pickle.load(open(os.environ['MEDIUM_LOAD'], 'rb'))
    if MODE == 'medlife':
        bp, out, fr, n = sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6]); brain = load_brain(bp, be); MED = MED or Medium(); MLEARN = True; t0 = time.time()
        probs = [([ix[t] for t in EYES.tokenize('Question: ' + q.strip() + '\nAnswer:')], [ix[t] for t in EYES.tokenize(' ' + a.strip())]) for q, a in D['Btext'][fr:fr + n]]
        right = sw_ = 0; steps = 0
        for i in range(0, len(probs), B):
            for s in write_many(probs[i:i + B], brain, EYES, record=False, lost=10):
                o = ''.join(pieces[r] for r in s['said']); g = ''.join(pieces[r] for r in s['A']); right += final_of(o) is not None and final_of(o) == final_of(g); sw_ += s['swalls']; steps += len(s['said'])
            print(f'{i + B}/{len(probs)} {time.time() - t0:.0f}s right_final={right} real_walls={sw_} steps={steps} medium_updates={MED.n}', flush=True)
            pickle.dump(MED, open(out, 'wb'))
        print('saved', out)
    elif MODE == 'collect':
        bp, out, fr, n = sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6]); brain = load_brain(bp, be)
        probs = []
        for q, a in D['Btext'][fr:fr + n]:
            probs.append(([ix[t] for t in EYES.tokenize('Question: ' + q.strip() + '\nAnswer:')], [ix[t] for t in EYES.tokenize(' ' + a.strip())]))
        T = []; st = dict(states=0, walls=0, right_final=0, gold_in=0); t0 = time.time()
        for i in range(0, len(probs), B):
            for s in write_many(probs[i:i + B], brain, EYES, record=True):
                Tr = s['T']
                if not Tr: continue
                for st_, w in zip(Tr, r_weights(Tr)): st_['wt'] = w
                T.append(Tr); st['states'] += len(Tr); st['walls'] += sum(x['wall'] for x in Tr); st['gold_in'] += sum(x['gold_in'] for x in Tr)
                o = ''.join(pieces[r] for r in s['said']); g = ''.join(pieces[r] for r in s['A']); st['right_final'] += final_of(o) is not None and final_of(o) == final_of(g)
            print(f'{i + B}/{len(probs)} {time.time() - t0:.0f}s', st, flush=True)
        pickle.dump(dict(T=T, stats=st, brain=bp, src=f'Btext[{fr}:{fr + n}]'), open(out, 'wb'), protocol=4); print('saved', out, st)
    else:
        NT = int(sys.argv[4]); res = {}
        for bp in sys.argv[3].split(','):
            brain = load_brain(bp, be); CQ = pickle.load(open(GW.replace('.pkl', '_cq.pkl'), 'rb')); t0 = time.time(); right = whole = walls = sw_ = 0; ex = []
            probs = [(CQ['Q'][k], CQ['A'][k]) for k in range(NT)]
            for i in range(0, NT, B):
                for s in write_many(probs[i:i + B], brain, EYES, record=False, lost=10 ** 9):
                    o = ''.join(pieces[r] for r in s['said']); g = ''.join(pieces[r] for r in s['A']); fo = final_of(o)
                    right += fo is not None and fo == final_of(g); whole += o.strip().startswith(g.strip()); walls += s['walls']; sw_ += s['swalls']
                    if len(ex) < 3: ex.append(o[:220].replace('\n', ' / '))
            res[os.path.basename(bp)] = dict(final=right, whole=whole, n=NT, walls=walls, real_walls=sw_, s=round(time.time() - t0)); print(os.path.basename(bp), res[os.path.basename(bp)], flush=True)
            for e in ex: print('    ', e)
        json.dump(res, open(os.environ.get('OUT', '/tmp/rlive_eval.json'), 'w'), indent=1)
    EYES.close()
