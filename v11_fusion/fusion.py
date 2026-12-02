"""Train V11 (one brain) on a mix of worlds including GGUF text, then measure:
 - the next word on ALL positions of the never-lived texts (C), eyes open and closed, against each sight's map alone;
 - the old worlds with V11's own decisive tests (same unseen worlds as REPORT.md).
python fusion.py --families gtextc --episodes 1200 --save results/f.npz"""
import argparse, json, time, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine.portal import Brain, batch_graphs
from engine.backend import make_backend
from engine.life import run_episodes, evaluate, seed_of, SEEDS
from worlds import FAMILIES
from worlds.gguftext import data, GTextWorld, GTextMind, GTextMind2, GTextMind3

def full_text_eval(brain, closed, mode='organ', Mind=GTextMind):
    """every position of every new text: the organism's choice (q) vs the map alone (classic)"""
    D = data(); ok = {'organ': 0, 'map': 0, 'shape': 0}; n = 0; cand_hit = 0
    for ti, T in enumerate(D['C']):
        w = GTextWorld(0, 'test', closed); w.ti, w.start, w.k, w.pos_list = ti, 0, len(T), T
        minds = []
        for t in range(len(T)):
            mm = Mind.__new__(Mind); mm.w = w; mm.D = D; mm.t = t; mm.correct = 0; mm._build(); minds.append(mm)
        for i in range(0, len(minds), 64):
            ch = minds[i:i + 64]; items = [x.graph() for x in ch]; G, offs = batch_graphs(brain, items); out = brain.forward(G)
            q = brain.be.to_numpy(out['q']); p = brain.be.to_numpy(out['p'])
            for k, x in enumerate(ch):
                a, b = offs[k], offs[k] + items[k]['n']; n += 1
                if len(x.cand) == 0: continue
                cand_hit += int(x.gold in set(int(c) for c in x.cand))
                nc = len(x.cand); ok['organ'] += int(x.cand[int(np.argmax(q[a + 1:a + 1 + nc]))] == x.gold)
                ok['shape'] += int(x.cand[int(np.argmax(p[a + 1:a + 1 + nc]))] == x.gold)
                ok['map'] += int(x.cand[int(np.argmax(x.classic()[1:]))] == x.gold)
    return {k: round(v / n, 4) for k, v in ok.items()} | {'gold_in_candidates': round(cand_hit / n, 4), 'positions': n}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--families', default='gtextc'); ap.add_argument('--episodes', type=int, default=1200); ap.add_argument('--parallel', type=int, default=16)
    ap.add_argument('--seed', type=int, default=7); ap.add_argument('--lr', type=float, default=0.003); ap.add_argument('--C', type=int, default=16)
    ap.add_argument('--count', type=int, default=16); ap.add_argument('--save', default=''); ap.add_argument('--out', default=''); ap.add_argument('--old', default='')
    ap.add_argument('--load', default=''); ap.add_argument('--extra', default=''); ap.add_argument('--fw', default=''); ap.add_argument('--organs', type=int, default=0); ap.add_argument('--F', type=int, default=10)
    a = ap.parse_args(); be = make_backend('cpu')
    import engine.life as LF
    for x in [x for x in a.fw.split(',') if x]: LF.FAMILY_W[x.split(':')[0]] = float(x.split(':')[1])
    fams = a.families.split(','); t0 = time.time()
    specs = []
    for i in range(a.episodes):
        fam = fams[i % len(fams)]; S = FAMILIES[fam]['sizes']; specs.append((fam, seed_of(SEEDS['train'] + 17 * a.seed, i), S[(i // len(fams)) % len(S)]))
    for ex in [x for x in a.extra.split(',') if x]:     # more life in some worlds, spread evenly among the others
        fam, k = ex.split(':'); k = int(k); S = FAMILIES[fam]['sizes']; n0 = len(specs)
        add = [(fam, seed_of(SEEDS['train'] + 17 * a.seed + 99991, j), S[j % len(S)]) for j in range(k)]
        out = []; j = 0
        for i, sp in enumerate(specs):
            out.append(sp)
            while j < k and (j + 1) * n0 <= (i + 1) * k: out.append(add[j]); j += 1
        specs = out + add[j:]
    fams = list(dict.fromkeys(fams + [x.split(':')[0] for x in a.extra.split(',') if x]))
    from engine.organs import OrganBrain
    if a.load: brain = (OrganBrain if a.organs else Brain).load(a.load, backend=be)
    else: brain = OrganBrain(C=a.C, F=a.F, seed=a.seed, lr=a.lr, backend=be, M=a.organs) if a.organs else Brain(C=a.C, F=a.F, seed=a.seed, lr=a.lr, backend=be)
    n = [0]
    def prog(e):
        n[0] += 1
        if n[0] % 200 == 0: print('lived', n[0], f'{time.time() - t0:.0f}s', flush=True)
    if a.episodes: run_episodes(brain, specs, 'organ', learn=True, parallel=a.parallel, explore=0.1, rng=np.random.default_rng(a.seed), on_done=prog)
    if a.save: brain.save(a.save)
    res = {'args': vars(a), 'train_s': round(time.time() - t0)}
    for fam in ('gtext', 'gtextc', 'gtext2', 'gtextc2', 'gtext3'):
        if fam in fams:
            res[fam] = full_text_eval(brain, fam.startswith('gtextc'), Mind=GTextMind3 if fam.endswith('3') else (GTextMind2 if fam.endswith('2') else GTextMind)); print(fam, res[fam], flush=True)
    old = [f for f in fams if not f.startswith('gtext')] if a.old != 'none' else []
    if old:
        ev = evaluate(brain, old, count=a.count, modes=('organ',)); res['old'] = {f: {k: v for k, v in ev[f]['organ'].items() if k in ('solved', 'bce0', 'ratio', 'accuracy', 'ucorr')} for f in old}
        for f, v in res['old'].items(): print('  ', f, v, flush=True)
    print('total', round(time.time() - t0), 's'); json.dump(res, open(a.out, 'w'), indent=1) if a.out else None
