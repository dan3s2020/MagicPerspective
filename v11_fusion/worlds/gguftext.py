"""GGUF text as a world of the same abstract network (the fusion of Braivour's GGUF eyes with MagicPerspective V11).

The exercise: the question and the answer written so far; answer the next word of OUR text (GSM8K solutions).
The GGUF never writes: it only reads, and what its eyes aim at is one of the features of the nodes. The other features come
from the organism's own sight through the bridge (eyes closed) and its own eyes (no bridge), plus where each word stands in
the question and in what was written. Every word is a LABEL node of the persistent graph ("word: apples"), born with a
random vector and learned: the words live in the organism's own space, not in any GGUF's.

  nodes   the 'self' node (the last word written) + the candidate words (what the sights rank high + the question's words)
  shape   the words the rest of the answer will hold (the shape of the solution before the next move)
  q       the next word; the world answers with the true word (the consequence), the error is counted per word

Two families: 'gtext' (eyes open: the GGUF reads) and 'gtextc' (eyes closed: no GGUF feature, no candidate brought only by
the GGUF's eyes)."""
import os, pickle
import numpy as np

_D = {}
def data():
    p = os.environ.get('FUSION_GW', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gw.pkl'))
    if p not in _D: _D[p] = pickle.load(open(p, 'rb'))
    return _D[p]

WIN = 24


class GTextWorld:
    def __init__(self, seed, split, closed):
        D = data(); S = D['B'] if split == 'train' else D['C']; r = np.random.default_rng(seed)
        if split == 'train':
            ti = int(r.integers(len(S))); L = len(S[ti]); st = int(r.integers(max(1, L - WIN + 1)))
        else:   # test: windows that cover the new texts in order
            ti = seed % len(S); L = len(S[ti]); st = int(r.integers(max(1, L - WIN + 1)))
        self.ti, self.start, self.k = ti, st, min(WIN, L - st); self.pos_list = S[ti][st:st + self.k]; self.closed = closed
        self.family = 'gtextc' if closed else 'gtext'; self.seed = seed

    def content_hash(self):
        return f'{self.family}|{self.seed}|{self.ti}|{self.start}'


class GTextMind:
    def __init__(self, w):
        self.w = w; self.D = data(); self.t = 0; self.correct = 0; self.visits = None; self._build()

    def _build(self):
        st = self.w.pos_list[self.t]; X = st['X']; cand = st['cand']
        if self.w.closed:   # no GGUF: its features are gone, and so are the words only its eyes had brought
            keep = (X[:, 3] >= 1.0 / 13) | (X[:, 5] >= 1.0 / 13) | (X[:, 6] > 0)
            cand = cand[keep]; X = X[keep].copy(); X[:, 0:2] = 0
        self.cand = cand; self.X = X; self.gold = st['gold']; self.rest = set(int(x) for x in st['rest']); self.selfw = st['self']; self.N = len(cand) + 1

    @property
    def pos(self): return 0
    def self_index(self): return 0

    def graph(self):
        pc = self.D['pieces']; n = len(self.cand) + 1
        lab = [['gw/self', 'word:' + pc[self.selfw]]] + [['word:' + pc[c]] + (['gw/in-question'] if self.X[i, 6] > 0 else []) for i, c in enumerate(self.cand)]
        o = int(os.environ.get('GW_XOFF', 0)); X = np.zeros((n, 10 + o), np.float32); X[1:, o:] = self.X
        s = np.r_[np.zeros(n - 1, np.int64), np.arange(1, n)]; d = np.r_[np.arange(1, n), np.zeros(n - 1, np.int64)]
        return dict(n=n, X=X, labels=lab, family=self.w.family, edges=(s, d), K=3)

    def mask(self):
        m = np.ones(len(self.cand) + 1, np.float32); m[0] = 0; return m

    def options(self): return [(j, j, True) for j in range(1, len(self.cand) + 1)]

    def act(self, a):
        ok = int(self.cand[a - 1]) == self.gold; self.correct += int(ok); self.t += 1
        if self.t < self.w.k: self._build()
        return True, not ok, False

    def done(self): return self.t >= self.w.k
    def accuracy(self): return self.correct / max(1, self.w.k)

    def target(self):
        y = np.zeros(len(self.cand) + 1, np.float32); yn = np.zeros_like(y)
        for i, c in enumerate(self.cand):
            if int(c) in self.rest: y[i + 1] = 1
            if int(c) == self.gold: yn[i + 1] = 1
        return y, yn, max(1, len(self.rest))

    def decode(self, p):
        if len(self.cand) == 0: return [0]
        return [0, 1 + int(np.argmax(p[1:]))]
    def valid(self, line): return len(line) > 1 and int(self.cand[line[1] - 1]) == self.gold

    def classic(self):
        """without learning: what the closed eyes (bridge) rank first, or the GGUF's eyes when they are open"""
        p = np.zeros(len(self.cand) + 1, np.float32); p[1:] = self.X[:, 2] if self.w.closed else self.X[:, 0]; return p
    def line(self): return None
    def view(self):
        pc = self.D['pieces']; return dict(t=self.t, k=self.w.k, correct=self.correct, cand=[pc[c] for c in self.cand[:20]], gold=pc[self.gold])


class GTextMind2(GTextMind):
    """v2 of the game: the context is in the graph too. The last words written and the question's words are nodes (the
    same word labels: one word, one vector, wherever it stands), linked to 'self'; a candidate is linked to the context
    node of the same word (the organ of relations: what repeats, what the question holds)."""
    def _build(self):
        super()._build(); st = self.w.pos_list[self.t]
        ctx = [int(c) for c in dict.fromkeys(st['ctx'][::-1].tolist())][:8] if 'ctx' in st else []
        q = [int(c) for c in st['qrows'][:30]] if 'qrows' in st else []
        self.ctx = ctx; self.q = q; self.nc = len(self.cand); self.N = 1 + self.nc + len(ctx) + len(q)

    def graph(self):
        pc = self.D['pieces']; nc = self.nc; n = self.N; ctx, q = self.ctx, self.q
        lab = [['gw/self', 'word:' + pc[self.selfw]]] + [['word:' + pc[c]] + (['gw/in-question'] if self.X[i, 6] > 0 else []) for i, c in enumerate(self.cand)]
        lab += [['word:' + pc[c], 'gw/ctx'] for c in ctx] + [['word:' + pc[c], 'gw/q'] for c in q]
        o = int(os.environ.get('GW_XOFF', 0)); X = np.zeros((n, 10 + o), np.float32); X[1:1 + nc, o:] = self.X
        for k, c in enumerate(ctx): X[1 + nc + k, o + 7] = 1.0 / (1 + k)
        for k, c in enumerate(q): X[1 + nc + len(ctx) + k, o + 6] = 1.0
        E = [(0, j) for j in range(1, n)]
        where = {}
        for k, c in enumerate(ctx): where.setdefault(c, []).append(1 + nc + k)
        for k, c in enumerate(q): where.setdefault(c, []).append(1 + nc + len(ctx) + k)
        for i, c in enumerate(self.cand):
            for j in where.get(int(c), []): E.append((1 + i, j))
        E = np.array(E, np.int64); s = np.r_[E[:, 0], E[:, 1]]; d = np.r_[E[:, 1], E[:, 0]]
        return dict(n=n, X=X, labels=lab, family=self.w.family, edges=(s, d), K=3)

    def mask(self):
        m = np.zeros(self.N, np.float32); m[1:1 + self.nc] = 1; return m
    def options(self): return [(j, j, True) for j in range(1, self.nc + 1)]
    def target(self):
        y = np.zeros(self.N, np.float32); yn = np.zeros_like(y)
        for i, c in enumerate(self.cand):
            if int(c) in self.rest: y[i + 1] = 1
            if int(c) == self.gold: yn[i + 1] = 1
        return y, yn, max(1, len(self.rest))
    def decode(self, p):
        if self.nc == 0: return [0]
        return [0, 1 + int(np.argmax(p[1:1 + self.nc]))]
    def classic(self):
        p = np.zeros(self.N, np.float32); p[1:1 + self.nc] = self.X[:, 2] if self.w.closed else self.X[:, 0]; return p
