# The plan of each GSM8K solution as a transformation game: numbers it has (question + its results + constants),
# each step = (a, op, b) -> c. How many solutions are closed games (every operand is something it already has)?
import json, re, sys, collections
sys.path.insert(0, '/home/claude/bmain/organism_app')
from eyes_life import calc
NUM = re.compile(r'(?<![\w.])\d+(?:\.\d+)?(?![\w])')
STEP = re.compile(r'<<([^<>=]*)=([^<>]*)>>')
def norm(x):
    try: v = float(x.replace(',', '')); return str(int(v)) if v == int(v) else ('%g' % v)
    except: return None
rows = [json.loads(l) for l in open('/home/claude/work/eyes_test/train.jsonl')]
stats = collections.Counter(); ops = collections.Counter(); consts = collections.Counter(); out = []
for r in rows:
    q, a = r['question'], r['answer']; have = {norm(x) for x in NUM.findall(q.replace(',', ''))}; have.discard(None)
    steps = []; ok = True; binary = True
    for e, v in STEP.findall(a):
        toks = re.findall(r'\d+(?:\.\d+)?|[+\-*/()]', e.replace(',', ''))
        nums = [norm(t) for t in toks if re.match(r'\d', t)]; o = [t for t in toks if t in '+-*/']
        if len(nums) != 2 or len(o) != 1 or '(' in toks: binary = False
        for n in nums:
            if n not in have: consts[n] += 1; ok = ok and False if n not in {'2','100','60','12','7','10','3','4','1','5','24','30','52','1000'} else ok
        steps.append((nums, o, norm(v))); vv = norm(v)
        if vv: have.add(vv)
        for x in o: ops[x] += 1
    fin = norm(a.split('####')[-1].strip()) if '####' in a else None
    stats['all'] += 1; stats['binary'] += binary and bool(steps); stats['closed'] += ok and bool(steps); stats['binary_closed'] += binary and ok and bool(steps)
    stats['final_is_last'] += bool(steps) and fin == steps[-1][2]
    stats['n_steps_' + str(min(len(steps), 6))] += 1
print(dict(stats)); print('ops', ops.most_common()); print('numbers not in question/results (top):', consts.most_common(20))
