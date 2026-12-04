"""The SAME V11 organism (polymath-s7: one brain that lived 9 worlds) lives a new world -- numbers as small games --
with every old world lived again in equal measure (balanced replay, child v4 method), so nothing is forgotten.
Ablations switch off ONE piece of the organism at a time, from the same start, same worlds, to show what each piece does.

python grow_one.py --episodes 6000 --ablate none --out results/one-none.json
ablate: none | shape (no shape organ: next-step only) | rounds (no message rounds K=0) | max (no max-message)
        | labels (all labels of a world collapse to one: no persistent label graph) | replay (new world only)
        | refused (the organism does not see its own refused moves)
"""
import argparse, json, time, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import portal, life
from engine.portal import Brain
from engine.life import run_episodes, summarize, evaluate, seed_of, SEEDS
from worlds import FAMILIES
from worlds import numbers as NUM

OLD = ['maze2d', 'maze3d', 'dynamic', 'graph', 'sat', 'symbols', 'car', 'text', 'voter']

def ablate(kind):
    if kind == 'rounds':
        orig = portal.batch_graphs
        def bg(brain, items):
            for g in items: g['K'] = 0
            return orig(brain, items)
        life.batch_graphs = bg
    if kind == 'max':
        from engine.backend import NumpyBackend
        NumpyBackend.smax = lambda self, pl, vals: vals[:0].sum() * 0 + np.zeros((pl[0], vals.shape[1]), np.float32) if False else np.full((pl[0], vals.shape[1]), -7.0, np.float32)
    if kind == 'labels':
        orig = portal.batch_graphs
        def bg(brain, items):
            for g in items: g['labels'] = [[g['family'] + '/one'] for _ in g['labels']]
            return orig(brain, items)
        life.batch_graphs = bg
    if kind == 'refused':
        G = NUM.NumbersMind.graph
        def graph(self):
            r = G(self); r['labels'] = [[x for x in L if x != 'num/refused'] for L in r['labels']]; r['X'][:, 1] = 0; return r
        NUM.NumbersMind.graph = graph

def numbers_exam(brain, n, mode='organ'):
    T = len(NUM.pairs()['test']); eps = run_episodes(brain, [('numbers', (i * 7919) % T if n < T else i, 1) for i in range(n)], mode, parallel=32, curve=True)
    out = {}
    for op in ('plus', 'minus'):
        E = [e for e in eps if e.world.op == op]
        whole0 = sum(e.mind.answer_of(e.first_line) == e.world.c for e in E)   # whole answer BEFORE moving
        first_try = sum(e.resistance == 0 for e in E)                                     # every small game right at once
        out[op] = dict(n=len(E), whole_answer_before_moving=int(whole0), no_wall=int(first_try),
                       walls_per_exercise=round(float(np.mean([e.resistance for e in E])), 3))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--episodes', type=int, default=6000); ap.add_argument('--ablate', default='none')
    ap.add_argument('--parallel', type=int, default=16); ap.add_argument('--exam', type=int, default=2967); ap.add_argument('--count', type=int, default=16)
    ap.add_argument('--start', default='results/polymath-s7.npz'); ap.add_argument('--out', required=True); ap.add_argument('--save', default='')
    a = ap.parse_args(); t0 = time.time(); ablate(a.ablate)
    # keep the organism's first shape (p at t=0) for the whole-answer measure
    orig_step = life.live_step
    def live_step(brain, eps, *x, **k):
        fresh = [e for e in eps if e.t == 0 and not hasattr(e, 'first_p')]
        if fresh:
            fs, _, _ = life.predict(brain, fresh, 'organ')
            for e, f in zip(fresh, fs): e.first_p = f['p']; e.first_line = e.mind.decode(f['p']) if e.family == 'numbers' else None
        return orig_step(brain, eps, *x, **k)
    life.live_step = live_step
    brain = Brain.load(a.start); mode = 'next-step' if a.ablate == 'shape' else 'organ'
    fams = ['numbers'] if a.ablate == 'replay' else ['numbers'] + OLD
    specs = []; ntrain = len(NUM.pairs()['train'])
    for i in range(a.episodes):
        fam = fams[i % len(fams)] if len(fams) == 1 else ('numbers' if i % 2 == 0 else OLD[(i // 2) % len(OLD)])
        S = FAMILIES[fam]['sizes']; seed = (i * 7919) % ntrain if fam == 'numbers' else seed_of(SEEDS['train'] + 17 * 9, i)
        specs.append((fam, seed, S[(i // 2) % len(S)]))
    res = dict(args=vars(a))
    res['numbers_exam_before'] = numbers_exam(brain, 400)
    print(json.dumps(res), flush=True)
    n = [0]
    def prog(e):
        n[0] += 1
        if n[0] % 1000 == 0: print('lived', n[0], f'{time.time() - t0:.0f}s', flush=True)
    run_episodes(brain, specs, mode, learn=True, parallel=a.parallel, explore=0.1, rng=np.random.default_rng(9), on_done=prog)
    res['numbers_exam'] = numbers_exam(brain, a.exam)
    ev = evaluate(brain, OLD, count=a.count, modes=('organ',))
    res['old_worlds'] = {f: dict(bce0=round(v['organ']['bce0'], 3), solved=round(v['organ']['solved'], 3)) for f, v in ev.items()}
    res['seconds'] = round(time.time() - t0)
    print(json.dumps(res), flush=True); json.dump(res, open(a.out, 'w'), indent=1)
    if a.save: brain.save(a.save)

if __name__ == '__main__':
    main()
