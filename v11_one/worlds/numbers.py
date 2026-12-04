"""World of numbers for the SAME V11 organism, as small games in order (child v4 method, user 2026-12-01:
"break it into several smaller mazes / transformation games ... traverse them in order and arrange the pieces into the
solution's shape").

The exercise a+b or a-b is laid into the graph: the digits of a and b, the operation, and for every small game the
candidate answers (units digit 0-9, carry 0/1, tens digit 0-9, carry 0/1, hundreds digit 0-1). Labels are random
vectors the network gives meaning to (a digit of a, a candidate digit and a known carry share the label 'num/digit-k').
Before the first move the organism lights the shape of the WHOLE answer (all five right candidates). Then it plays the
small games in order; a wrong candidate is refused by the world (resistance: a wall on its path), stays marked
'refused', and it tries again. No digit table, no rule: the pairs lived come from the child's lived sums only; the
exam pairs are the child's hidden pairs (never lived, nor their commuted twins).
"""
import json, os
import numpy as np

_P = None
def pairs():
    global _P
    if _P is None: _P = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'numbers_pairs.json')))
    return _P

GAMES = [('u', 10), ('k1', 2), ('t', 10), ('k2', 2), ('h', 2)]

class NumbersWorld:
    family = 'numbers'
    def __init__(self, seed, split='train'):
        P = pairs()[split]; self.op, self.a, self.b, self.c = P[seed % len(P)]; self.seed = seed
        a, b, c = self.a, self.b, self.c
        if self.op == 'plus':
            k1 = int(a % 10 + b % 10 >= 10); k2 = int(a // 10 + b // 10 + k1 >= 10)
        else:
            k1 = int(a % 10 < b % 10); k2 = 0
        self.answer = [c % 10, k1, (c // 10) % 10, k2, c // 100]

class NumbersMind:
    def __init__(self, w):
        self.w = w; self.SELF, self.OP = 0, 1; self.A, self.B = (2, 3), (4, 5)   # (tens, units)
        self.start = []; i = 6
        for g, n in GAMES: self.start.append(i); i += n
        self.N = i; self.g = 0; self.refused = np.zeros(self.N, bool); self.chosen = np.zeros(self.N, bool)
        self.visits = np.zeros(self.N, np.int32); self.pos = self.SELF
        s, d = [], []
        def link(x, y): s.extend([x, y]); d.extend([y, x])
        cand = lambda g: range(self.start[g], self.start[g] + GAMES[g][1])
        for j in range(1, self.N): link(self.SELF, j)
        for g in range(5):
            for j in cand(g): link(self.OP, j)
        for j in list(cand(0)) + list(cand(1)): link(self.A[1], j); link(self.B[1], j)
        for j in list(cand(2)) + list(cand(3)): link(self.A[0], j); link(self.B[0], j)
        for j in cand(1):
            for k in list(cand(2)) + list(cand(3)): link(j, k)
        for j in cand(3):
            for k in cand(4): link(j, k)
        self.edges = (np.array(s, np.int64), np.array(d, np.int64))

    def game_of(self, j):
        for g in range(4, -1, -1):
            if j >= self.start[g]: return g
        return -1

    def right(self, g): return self.start[g] + self.w.answer[g]

    def graph(self):
        w = self.w; lab = [['num/self'], ['num/op-' + w.op]]
        for col, (x, y) in (('t', (w.a // 10, w.b // 10)), ('u', (w.a % 10, w.b % 10))): pass
        lab += [['num/digit-%d' % (w.a // 10), 'num/col-t', 'num/arg-a'], ['num/digit-%d' % (w.a % 10), 'num/col-u', 'num/arg-a'],
                ['num/digit-%d' % (w.b // 10), 'num/col-t', 'num/arg-b'], ['num/digit-%d' % (w.b % 10), 'num/col-u', 'num/arg-b']]
        X = np.zeros((self.N, 3), np.float32)
        for g, (name, n) in enumerate(GAMES):
            for k in range(n):
                j = self.start[g] + k; L = ['num/digit-%d' % k, 'num/game-' + name]
                if self.chosen[j]: L.append('num/chosen')
                if self.refused[j]: L.append('num/refused')
                lab.append(L); X[j, 0] = float(g == self.g); X[j, 1] = float(self.refused[j]); X[j, 2] = float(self.chosen[j])
        return dict(n=self.N, X=X, labels=lab, family='numbers', edges=self.edges, K=6)

    def mask(self): return np.ones(self.N, np.float32)
    def self_index(self): return self.SELF
    def options(self):
        if self.g >= 5: return []
        g = self.g; return [(j, j, not self.refused[j]) for j in range(self.start[g], self.start[g] + GAMES[g][1])]
    def act(self, a):
        self.visits[a] += 1
        if a == self.right(self.g):
            self.chosen[a] = True; self.g += 1; self.pos = a; return True, False, False
        self.refused[a] = True; return False, True, False
    def done(self): return self.g >= 5
    def target(self):
        y = np.zeros(self.N, np.float32)
        for g in range(5): y[self.right(g)] = 1
        yn = np.zeros(self.N, np.float32)
        if self.g < 5: yn[self.right(self.g)] = 1
        return y, yn, 5 - self.g
    def decode(self, p):
        line = [self.SELF]
        for g in range(self.g, 5):
            c = [j for j in range(self.start[g], self.start[g] + GAMES[g][1]) if not self.refused[j]]
            line.append(max(c, key=lambda j: p[j]))
        return line
    def valid(self, line): return all(j == self.right(g) for g, j in zip(range(self.g, 5), line[1:]))
    def answer_of(self, line):
        """The number the organism would say from a decoded line at t=0 (its whole answer before moving)."""
        dg = [j - self.start[g] for g, j in zip(range(5), line[1:])]; return dg[4] * 100 + dg[2] * 10 + dg[0]
    def classic(self):
        """Reference without learning: the column algorithm executed exactly (like BFS for the labyrinth)."""
        p = np.zeros(self.N, np.float32)
        for g in range(self.g, 5): p[self.right(g)] = 1
        return p
    def line(self): return None
    def accuracy(self): return 1.0 if self.done() else 0.0
    def view(self): return dict(op=self.w.op, a=self.w.a, b=self.w.b, game=self.g, refused=np.flatnonzero(self.refused).tolist())
