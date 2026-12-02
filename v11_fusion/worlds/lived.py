"""Lived writing with walls (the R loop of Octopus V7 RVSI / RECURSIVE-SELF-FOCUS R, brought into V11's GGUF text world).

Teacher-forced life only ever shows the organism the TRUE text so far. When it writes alone it lands in states it never lived
(its own wrong words, its own loops) and has never learned how to get out of them. Here the organism writes alone on training
problems; every move is compared with the path of the solution (a pointer into the reference that re-syncs when the organism
skips ahead). A move off the path is a WALL. Every state it actually reached is kept as evidence, with:

  gold   the word that puts it back on the path (the next word of the reference after what it already got right)
  rest   the shape of the solution still to be written from there
  wt     the R plasticity: surprise against the expected error (Octopus R: "surprise changes plasticity, never acceptance"),
         plus the strength of the wall - a wrong move taken with high confidence teaches most (V7 RVSI: high-confidence rejected
         actions); right moves weigh less.

The family is opt-in: it exists only if FUSION_LIVED points to a recording made by gguf_prep/rlive.py."""
import os, pickle
import numpy as np
from .gguftext import data, GTextMind

_L = {}
def lived():
    p = os.environ['FUSION_LIVED']
    if p not in _L: _L[p] = pickle.load(open(p, 'rb'))
    return _L[p]

WIN = 24


class LivedWorld:
    def __init__(self, seed, split):
        T = lived()['T']; r = np.random.default_rng(seed); ti = int(r.integers(len(T))); L = len(T[ti])
        st = int(r.integers(max(1, L - WIN + 1))); self.ti, self.start, self.k = ti, st, min(WIN, L - st)
        self.pos_list = T[ti][st:st + self.k]; self.closed = False; self.family = 'glived'; self.seed = seed

    def content_hash(self): return f'glived|{self.seed}|{self.ti}|{self.start}'


class LivedMind(GTextMind):
    def wt(self): return float(self.w.pos_list[self.t].get('wt', 1.0))


class LivedMind2(LivedMind):
    """semantic walls: at a wall the right moves are ALL the candidates that are not walls (any wording; the right numbers,
    operations, no circling, no early stop) and the wall itself is pushed away; on a free move the organism's own move is
    kept (learning from its successes, with less plasticity than from walls)."""
    def _build(self):
        super()._build(); self.st = self.w.pos_list[self.t]
    def target(self):
        st = self.st; y = np.zeros(len(self.cand) + 1, np.float32); yn = np.zeros_like(y)
        good = set(int(c) for c in st['good']) if st['wall'] else {int(st['own'])}
        for i, c in enumerate(self.cand):
            if int(c) in self.rest: y[i + 1] = 1
            if int(c) in good: yn[i + 1] = 1
        return y, yn, max(1, len(self.rest))


from .gguftext import GTextMind3
class LivedMind3(GTextMind3):
    """v3 graph (it sees numbers seen/computed, its own circling, the stage) + the wall as part of the combination that led to it:
    at the wall the right move is the path's word if it is not a wall itself (else every candidate that is not a wall); on the
    moves just before a wall (the combination that walked into it) the path's word, with plasticity decaying with distance;
    on free moves far from any wall its own move (success, low plasticity)."""
    def _build(self):
        super()._build(); self.st = self.w.pos_list[self.t]
    def wt(self): return float(self.st.get('wt', 1.0))
    def target(self):
        st = self.st; y = np.zeros(self.N, np.float32); yn = np.zeros_like(y); g = int(st['gold']); goods = set(int(c) for c in st['good'])
        if st['wall']:   # back to the path; if its word is not here, a non-wall move that is in the solution's shape
            sh = goods & set(int(x) for x in self.rest); good = {g} if (g in goods) else (sh or goods)
        elif st.get('pre', 99) <= 3 and g in set(int(c) for c in self.cand): good = {g}
        else: good = {int(st['own'])}
        for i, c in enumerate(self.cand):
            if int(c) in self.rest: y[i + 1] = 1
            if int(c) in good: yn[i + 1] = 1
        return y, yn, max(1, len(self.rest))
    mask = GTextMind3.mask
