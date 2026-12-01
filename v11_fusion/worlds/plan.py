"""The plan of a solution as a transformation game (GSM8K), for the same abstract network.

State: the numbers the organism has: the question's (each one a node whose labels are the words around it: 'w:clips'),
a few constants, and the results it made. One move = three small games in order: choose the first number, choose the
operation (or STOP: the answer is the last result), choose the second number. The world computes the result and lays it
into the graph as a new number (its labels: the operation that made it). The shape of the solution: every number and
operation the rest of the plan will use. At training the world answers with the true step (as in the text world); at
evaluation the organism keeps its own results, and the measure is whether its final number is the answer."""
import json, os, re
import numpy as np

NUM = re.compile(r'(?<![\w.])\d+(?:\.\d+)?(?![\w])')
STEP = re.compile(r'<<([^<>=]*)=([^<>]*)>>')
CONSTS = ['1', '2', '3', '4', '5', '7', '10', '12', '24', '60', '100']
OPS = ['+', '-', '*', '/', 'STOP']
def norm(x):
    try: v = float(str(x).replace(',', '')); return str(int(v)) if v == int(v) else ('%g' % round(v, 4))
    except Exception: return None
def apply(a, op, b):
    try:
        a, b = float(a), float(b); v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else (a / b if b else None)
        return None if v is None or abs(v) > 1e9 else norm(v)
    except Exception: return None
_P = {}; _EYES = {}
def eyes():
    path = os.environ.get('PLAN_EYES', '')
    if path and path not in _EYES: _EYES[path] = json.load(open(path, encoding='utf-8'))
    return _EYES.get(path)
def problems(split):
    if split not in _P:
        path = os.environ.get('PLAN_DATA', '/home/claude/work/eyes_test/train.jsonl'); out = {'train': [], 'test': []}
        for i, l in enumerate(open(path, encoding='utf-8')):
            r = json.loads(l); q, a = r['question'], r['answer']; qc = q.replace(',', '')
            words = re.findall(r"[A-Za-z]+|\d+(?:\.\d+)?|\S", qc)
            qn = []
            for k, t in enumerate(words):
                if re.fullmatch(r'\d+(?:\.\d+)?', t):
                    left = [w.lower() for w in words[max(0, k - 3):k] if w.isalpha()][-2:]; right = [w.lower() for w in words[k + 1:k + 4] if w.isalpha()][:2]
                    qn.append(dict(v=norm(t), ctx=left + right, pos=k / max(1, len(words))))
            if not qn: continue
            ask = [w.lower() for w in words if w.isalpha()][-6:]
            have = {n['v'] for n in qn} | set(CONSTS); steps = []; ok = True
            for e, v in STEP.findall(a):
                toks = re.findall(r'\d+(?:\.\d+)?|[+\-*/()]', e.replace(',', ''))
                nums = [norm(t) for t in toks if re.match(r'\d', t)]; o = [t for t in toks if t in '+-*/']
                if len(nums) != 2 or len(o) != 1 or '(' in toks or any(n not in have for n in nums): ok = False; break
                c = apply(nums[0], o[0], nums[1])
                if c is None or c != norm(v): ok = False; break
                steps.append((nums[0], o[0], nums[1], c)); have.add(c)
            fin = norm(a.split('####')[-1].strip()) if '####' in a else None
            if not ok or not steps or fin != steps[-1][3]: continue
            out['test' if i % 10 == 0 else 'train'].append(dict(q=q, qn=qn, ask=ask, steps=steps, final=fin))
        _P.update(out)
    return _P[split]


class PlanWorld:
    family = 'plan'
    def __init__(self, seed, split):
        P = problems(split); r = np.random.default_rng(seed)
        self.pi = int(r.integers(len(P))) if split == 'train' else seed % len(P); self.p = P[self.pi]; self.split = split; self.seed = seed
    def content_hash(self): return f'plan|{self.split}|{self.pi}'


class PlanMind:
    def __init__(self, w, teacher=True):
        self.w = w; p = w.p; self.teacher = teacher
        ey = (eyes() or {}).get(p['q']); self.eyeq = ['eyeq:%d' % ey['q32']] if ey else []
        self.nums = [dict(v=n['v'], lab=['plan/question'] + ['w:' + x for x in n['ctx']] + (['eye64:%d' % ey['n64'][i], 'eye256:%d' % ey['n256'][i]] if ey else []), kind=0, pos=n['pos'], src=None,
                          pc=(ey['pc'][i] if ey and 'pc' in ey else None))
                     for i, n in enumerate(p['qn'])]
        self.nums += [dict(v=c, lab=['plan/const', 'const:' + c], kind=2, pos=0.0, src=None) for c in CONSTS]
        self.k = 0; self.phase = 0; self.cur = {}; self.done_ = False; self.final = None; self.correct = 0; self.moves = 0
        self.plan = list(p['steps']) + [(None, 'STOP', None, None)]
        self.used = [0] * len(self.nums); self.N = 1 + len(OPS) + len(self.nums) + 3 * len(self.plan); self.visits = None; self.t = 0

    @property
    def pos(self): return 0
    def self_index(self): return 0
    def node_of(self, v):
        """the most recent number with this value (results win over question numbers, question numbers over constants)"""
        best = None
        for i, n in enumerate(self.nums):
            if n['v'] == v and (best is None or n['kind'] != 2): best = i if best is None or self.nums[best]['kind'] == 2 or n['kind'] == 1 else best
        return best

    def gold_choice(self):
        if self.k >= len(self.plan): return None
        a, op, b, c = self.plan[self.k]
        if self.phase == 0: return ('n', self.node_of(a)) if op != 'STOP' else ('o', OPS.index('STOP'))
        if self.phase == 1: return ('o', OPS.index(op))
        return ('n', self.node_of(b))

    def graph(self):
        nn = len(self.nums); n = 1 + len(OPS) + nn; self.N = n
        lab = [['plan/self', f'plan/phase:{self.phase}'] + ['ask:' + x for x in self.w.p['ask']] + self.eyeq] + [['op:' + o] for o in OPS] + [x['lab'] for x in self.nums]
        F = 10 + 8 * int(os.environ.get('PLAN_PC', 0)); X = np.zeros((n, F), np.float32); X[0, 7 + self.phase] = 1
        for j, o in enumerate(OPS):
            X[1 + j, 3] = 1
            if self.phase == 2 and self.cur.get('op') == o: X[1 + j, 6] = 1
        for i, x in enumerate(self.nums):
            r = 1 + len(OPS) + i; X[r, x['kind']] = 1
            try: X[r, 4] = np.log10(abs(float(x['v'])) + 1) / 4
            except Exception: pass
            X[r, 5] = x['pos']; X[r, 6] = 1.0 if self.cur.get('a') == i else 0.0; X[r, 7] = min(self.used[i], 3) / 3
            if F > 10 and x.get('pc') is not None: X[r, 10:18] = x['pc']
        E = [(0, j) for j in range(1, n)]
        for i, x in enumerate(self.nums):
            if x['src']: E += [(1 + len(OPS) + i, 1 + len(OPS) + s) for s in x['src'] if s is not None]
            if x['kind'] == 0 and i + 1 < nn and self.nums[i + 1]['kind'] == 0: E.append((1 + len(OPS) + i, 2 + len(OPS) + i))
        E = np.array(E, np.int64); s = np.r_[E[:, 0], E[:, 1]]; d = np.r_[E[:, 1], E[:, 0]]
        return dict(n=n, X=X, labels=lab, family='plan', edges=(s, d), K=4)

    def allowed(self, j):
        if self.phase == 1: return 1 <= j <= len(OPS)
        if j == 1 + OPS.index('STOP') and self.phase == 0: return True
        return j > len(OPS) and self.phase in (0, 2)
    def mask(self):
        m = np.zeros(1 + len(OPS) + len(self.nums), np.float32)
        for j in range(len(m)):
            if self.allowed(j): m[j] = 1
        return m
    def options(self): return [(j, j, True) for j in range(1, 1 + len(OPS) + len(self.nums)) if self.allowed(j)]

    def act(self, j):
        g = self.gold_choice(); gj = None if g is None or g[1] is None else (1 + g[1] if g[0] == 'o' else 1 + len(OPS) + g[1])
        ok = j == gj; self.correct += int(ok); self.moves += 1; self.t += 1
        if self.teacher and gj is not None and not ok: j = gj                       # the world answers with the true small move
        if self.phase == 0:
            if j == 1 + OPS.index('STOP'): self.done_ = True; self.final = self.nums[-1]['v'] if any(x['kind'] == 1 for x in self.nums) else None; return True, not ok, False
            self.cur = {'a': j - 1 - len(OPS)}; self.phase = 1
        elif self.phase == 1:
            self.cur['op'] = OPS[j - 1] if OPS[j - 1] != 'STOP' else '+'; self.phase = 2
        else:
            b = j - 1 - len(OPS); a = self.cur['a']; c = apply(self.nums[a]['v'], self.cur['op'], self.nums[b]['v'])
            self.used[a] += 1; self.used[b] += 1
            if self.teacher and self.k < len(self.plan) - 1: c = self.plan[self.k][3]
            self.nums.append(dict(v=c, lab=['plan/result', 'res:' + self.cur['op']], kind=1, pos=1.0, src=(a, b))); self.used.append(0)
            self.k += 1; self.phase = 0; self.cur = {}
            if len(self.nums) > 60: self.done_ = True
        return True, not ok, False

    def done(self): return self.done_ or self.t >= 3 * len(self.plan) + 6
    def accuracy(self): return self.correct / max(1, self.moves)
    def solved_final(self): return self.final is not None and self.final == self.w.p['final']

    def target(self):
        n = 1 + len(OPS) + len(self.nums); y = np.zeros(n, np.float32); yn = np.zeros(n, np.float32)
        g = self.gold_choice()
        if g is not None and g[1] is not None: yn[1 + g[1] if g[0] == 'o' else 1 + len(OPS) + g[1]] = 1
        for (a, op, b, c) in self.plan[self.k:]:                          # the shape: what the rest of the plan uses
            y[1 + OPS.index(op)] = 1
            for v in (a, b):
                if v is None: continue
                i = self.node_of(v)
                if i is not None: y[1 + len(OPS) + i] = 1
        return y, yn, max(1, 3 * (len(self.plan) - self.k))
    def decode(self, p): return [0, int(np.argmax(np.where(self.mask() > 0, p, -1)))]
    def valid(self, line):
        g = self.gold_choice(); return g is not None and g[1] is not None and line[-1] == (1 + g[1] if g[0] == 'o' else 1 + len(OPS) + g[1])
    def classic(self):
        """without learning: the two most recent numbers, the most common operation (*)"""
        p = np.zeros(1 + len(OPS) + len(self.nums), np.float32)
        if self.phase == 1: p[1 + OPS.index('*')] = 1
        else:
            for r, i in enumerate(range(len(self.nums) - 1, -1, -1)):
                if self.nums[i]['kind'] != 2: p[1 + len(OPS) + i] = 1.0 - 0.1 * r
        return p
    def line(self): return None
