# A real sequence, step by step: the organism writes alone (eyes open) on never-lived problems, and for every word we keep
# what happened INSIDE before the word came out: the ranking of the candidates after each of the K rounds of the local rule
# (round 0 = what the node sees before any message), where the reference's word stood in each round, what it chose,
# whether that left the path of the solution, and whether the arithmetic move then computed something by itself.
#   GGUF=... python trace.py GW BRAIN N OUT.json [OUT.txt]
import sys, os, json, re, numpy as np
MODE_ARGV = sys.argv[:]
GW, BP, N, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; TXT = sys.argv[5] if len(sys.argv) > 5 else OUT.replace('.json', '.txt')
sys.argv = ['rlive.py', 'trace', GW]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rlive as RL
from engine.portal import batch_graphs
import pickle
pieces = RL.pieces

def rounds_q(brain, items):
    """one pass; for every round r the decision value each candidate would have if the organism stopped after r rounds"""
    gs = [RL.mind_of(*it).graph() for it in items]; G, offs = batch_graphs(brain, gs); out = brain.forward(G); be = brain.be
    c = out['cache']; x = c['x']; P = brain.P; res = []
    Q = [be.to_numpy(1 / (1 + np.exp(-(be.to_numpy(be.cat([h, x], 1) @ P['wq']) + float(be.to_numpy(P['bq'])[0]))))) for h in c['H']]
    for k, it in enumerate(items):
        a = offs[k] + 1; n = len(it[0]); res.append([q[a:a + n] for q in Q])
    return res

def show(r): return repr(pieces[int(r)])

def run(brain, eyes, probs):
    S = []
    for Q, A in probs:
        qn = set(n.replace(',', '') for n in re.findall(r'\d[\d,]*(?:\.\d+)?', ''.join(pieces[r] for r in Q)))
        S.append(dict(Q=Q, A=A, R=RL.shape_of(A), qn=qn, cur=list(Q), said=[], L0=len(Q), qset=list(dict.fromkeys(Q)), j=0, done=False, steps=[], off=None))
    def sync(s, r):
        A, j = s['A'], s['j']
        if j < len(A) and r == A[j]: s['j'] = j + 1; return True
        ahead = A[j + 1:j + 4]
        if r in ahead: s['j'] = j + 2 + ahead.index(r); return True
        return False
    while True:
        live = []
        for s in S:
            if s['done']: continue
            while True:
                text = ''.join(pieces[r] for r in s['said']); m = re.search(r'<<([^<>=]*)=$', text)
                if m and RL.calc(m.group(1)) is not None:
                    v = RL.calc(m.group(1)); new = RL.greedy(v + '>>' + v); s['said'] += new; s['cur'] += new
                    for r in new: sync(s, r)
                    s['steps'].append(dict(world=f'the world computes {m.group(1)} = {v}')); continue
                break
            s2 = ''.join(pieces[x] for x in s['said'])
            if len(s['said']) >= len(s['A']) + 24 or ('####' in s2 and RL.final_of(s2) is not None and '\n' in s2.split('####', 1)[1]): s['done'] = True; continue
            live.append(s)
        if not live: break
        states = eyes.last([[RL.TOK[r] for r in s['cur']] for s in live])
        F = RL.feats_many([s['cur'] for s in live], [s['L0'] for s in live], [s['qset'] for s in live], states)
        RQ = rounds_q(brain, [(cand, X, s['cur'], s['qset'], s['said'], s['qn']) for (cand, X, _), s in zip(F, live)])
        for s, (cand, X, Le), rq in zip(live, F, RQ):
            q = rq[-1]; a = int(np.argmax(q)); r = int(cand[a]); A, j = s['A'], s['j']; gold = A[j] if j < len(A) else -1
            text = ''.join(pieces[x] for x in s['said'])
            inside = text.rfind('<<') > text.rfind('>>')
            st = dict(t=len(s['said']), before=text[-60:], inside_expr=inside, chose=pieces[r], ref=pieces[gold] if gold >= 0 else None,
                      ref_in_candidates=bool(gold in set(int(c) for c in cand)), n_cand=len(cand),
                      eyes_top3=[pieces[int(c)] for c in cand[np.argsort(-X[:, 0])[:3]]])
            rounds = []
            for k, qq in enumerate(rq):
                o = np.argsort(-qq); top = [(pieces[int(cand[i])], round(float(qq[i]), 3)) for i in o[:5]]
                gr = int(np.flatnonzero(cand[o] == gold)[0]) + 1 if gold in set(int(c) for c in cand) else None
                rounds.append(dict(round=k, top5=top, ref_rank=gr))
            st['rounds'] = rounds
            sw = RL.is_wall(s['said'], r, s['R'], s['qn'])
            s['said'].append(r); s['cur'].append(r); ok = sync(s, r)
            st['on_path'] = ok; st['form_or_number_wall'] = bool(sw)
            if not ok and s['off'] is None: s['off'] = len(s['steps']); st['FIRST_OFF_PATH'] = True
            s['steps'].append(st)
    return S

if __name__ == '__main__':
    import eyes_life as EL
    os.environ.setdefault('EYES_LLAMA_ARGS', '-t 2 -tb 2')
    be = RL.make_backend('cpu'); brain = RL.load_brain(BP, be)
    eyes = EL.Eyes(os.environ['GGUF'], 0.83, 2, 1024, lambda m: None, lambda m: None)
    CQ = pickle.load(open(GW.replace('.pkl', '_cq.pkl'), 'rb')); probs = [(CQ['Q'][k], CQ['A'][k]) for k in range(N)]
    S = []
    for i in range(0, N, 10): S += run(brain, eyes, probs[i:i + 10])
    eyes.close(); out = []
    with open(TXT, 'w') as f:
        for k, s in enumerate(S):
            o = ''.join(pieces[r] for r in s['said']); g = ''.join(pieces[r] for r in s['A']); fo = RL.final_of(o); right = fo is not None and fo == RL.final_of(g)
            out.append(dict(k=k, question=''.join(pieces[r] for r in s['Q']), reference=g, written=o, final_right=right, first_off_path=s['off'], steps=s['steps']))
            f.write(f'===== problem {k}  final {"RIGHT" if right else "WRONG"}\n{out[-1]["question"]}\nREF: {g}\nOWN: {o}\n')
            for st in s['steps']:
                if 'world' in st: f.write(f'      [{st["world"]}]\n'); continue
                mark = ('  <== FIRST OFF THE PATH' if st.get('FIRST_OFF_PATH') else '') + ('  (wall)' if st['form_or_number_wall'] else '')
                f.write(f'  t{st["t"]:3d} ...{st["before"][-30:]!r} -> chose {st["chose"]!r} ref {st["ref"]!r} {"ok" if st["on_path"] else "OFF"}{mark}\n')
                if st.get('FIRST_OFF_PATH') or (st['inside_expr'] and not st['on_path']):
                    f.write(f'        eyes top3 {st["eyes_top3"]}  ref among {st["n_cand"]} candidates: {st["ref_in_candidates"]}\n')
                    for rd in st['rounds']: f.write(f'        round {rd["round"]}: ref rank {rd["ref_rank"]}  top {rd["top5"]}\n')
    json.dump(out, open(OUT, 'w'), indent=1, default=str); print('saved', OUT, TXT, 'right', sum(x['final_right'] for x in out), '/', N)
