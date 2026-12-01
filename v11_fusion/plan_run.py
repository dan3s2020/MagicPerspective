"""python plan_run.py --episodes 6000 [--organs 4] : V11 lives plan games (GSM8K train), then on the 336 never-lived problems:
small-move accuracy (the world answers with the true move) and FINAL answers when it plans alone (its own results)."""
import argparse, json, time, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine.portal import Brain, batch_graphs
from engine.organs import OrganBrain
from engine.backend import make_backend
from engine.life import run_episodes, seed_of, SEEDS
from worlds.plan import problems, PlanWorld, PlanMind, OPS

def plan_alone(brain, teacher, mode='organ', rng=None):
    P = problems('test'); ok_final = 0; moves = 0; right = 0; minds = []
    for i in range(len(P)):
        w = PlanWorld(i, 'test'); minds.append(PlanMind(w, teacher=teacher))
    live = list(minds)
    while live:
        if mode in ('organ',):
            items = [m.graph() for m in live]; G, offs = batch_graphs(brain, items); out = brain.forward(G); q = brain.be.to_numpy(out['q'])
        for k, m in enumerate(live):
            msk = m.mask()
            if mode == 'organ': sc = q[offs[k]:offs[k] + items[k]['n']]
            elif mode == 'classic': sc = m.classic(); sc = np.r_[sc, np.zeros(len(msk) - len(sc))]
            else: sc = rng.random(len(msk))
            j = int(np.argmax(np.where(msk > 0, sc, -1e9))); m.act(j)
        live = [m for m in live if not m.done()]
    for m in minds: ok_final += int(m.solved_final()); moves += m.moves; right += m.correct
    return dict(final=round(ok_final / len(minds), 4), small_moves=round(right / max(1, moves), 4), problems=len(minds))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--episodes', type=int, default=6000); ap.add_argument('--parallel', type=int, default=16)
    ap.add_argument('--seed', type=int, default=7); ap.add_argument('--C', type=int, default=16); ap.add_argument('--organs', type=int, default=0)
    ap.add_argument('--families', default='plan'); ap.add_argument('--F', type=int, default=10); ap.add_argument('--save', default=''); ap.add_argument('--out', default='')
    a = ap.parse_args(); be = make_backend('cpu'); t0 = time.time(); fams = a.families.split(',')
    from worlds import FAMILIES
    specs = [(fams[i % len(fams)], seed_of(SEEDS['train'] + 17 * a.seed, i), FAMILIES[fams[i % len(fams)]]['sizes'][0]) for i in range(a.episodes)]
    brain = OrganBrain(C=a.C, F=a.F, seed=a.seed, backend=be, M=a.organs) if a.organs else Brain(C=a.C, F=a.F, seed=a.seed, backend=be)
    res = {'untrained': plan_alone(brain, False), 'random': plan_alone(brain, False, 'random', np.random.default_rng(0)), 'classic': plan_alone(brain, False, 'classic')}
    print(res, flush=True)
    n = [0]
    def prog(e):
        n[0] += 1
        if n[0] % 1000 == 0: print('lived', n[0], f'{time.time() - t0:.0f}s', plan_alone(brain, False) if n[0] % 3000 == 0 else '', flush=True)
    run_episodes(brain, specs, 'organ', learn=True, parallel=a.parallel, explore=0.1, rng=np.random.default_rng(a.seed), on_done=prog)
    res['organism alone (its own results)'] = plan_alone(brain, False); res['organism, world answers each small move'] = plan_alone(brain, True)
    print(res, f'{time.time() - t0:.0f}s', flush=True)
    if a.save: brain.save(a.save)
    if a.out: json.dump(res, open(a.out, 'w'), indent=1)
