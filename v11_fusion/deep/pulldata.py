"""Pull decisions on Qwen's own pieces, with the donor's path: for every new number (outside <<..>>) that exists earlier in the
context: the context ids, the query position, the candidate numbers (digit runs: start, end, value), the gold, and where the
donor looked from the query position: per layer the attention row averaged over heads (the path), and L16H0's row.
  python pulldata.py FROM N OUT.pkl"""
import sys, os, json, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attn.py')).read()
ARGS = (int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
sys.argv = ['attn.py', '0', '0', '/dev/null']
exec(src[:src.index('hits = np.zeros')])          # M, T, pb, rows, forward_attn
FR, N, OUT = ARGS
NOPATH = int(os.environ.get('NOPATH', 0)); ROWS = rows
if os.environ.get('DATA'):
    test_q = set(r['question'] for r in rows[300:400]); ROWS = [json.loads(l) for l in open(os.environ['DATA'])]; ROWS = [r for r in ROWS if r['question'] not in test_q]
D = []
for k, r in enumerate(ROWS[FR:FR + N]):
    q = T.encode('Question: ' + r['question'].strip() + '\nAnswer:'); a = T.encode(' ' + r['answer'].strip()); ids = q + a
    if len(ids) > (400 if NOPATH else 260): continue
    P = [pb(t) for t in ids]; A = None
    runs = []; i = 0
    while i < len(ids):
        if P[i].strip()[:1].isdigit():
            j = i + 1
            while j < len(ids) and (P[j].isdigit() or (P[j] in ',.' and j + 1 < len(ids) and P[j + 1][:1].isdigit())): j += 1
            runs.append((i, j, ''.join(P[i:j]).strip().replace(',', ''))); i = j
        else: i += 1
    text = ''
    for t in range(len(q), len(ids)):
        if any(st == t for st, en, _ in runs) and not (text.rfind('<<') > text.rfind('>>') or text.endswith('>>') or '####' in text):
            num = next(v for st, en, v in runs if st == t); prev = [(st, en, v) for st, en, v in runs if en <= t]
            vals = list(dict.fromkeys(v for _, _, v in prev))
            if num in vals and len(vals) >= 2:
                if A is None and not NOPATH: A = forward_attn(ids)
                qp = t - 1
                D.append(dict(pid=FR + k, ids=np.array(ids[:t], np.int32), L0=len(q), qp=qp, runs=prev, vals=vals, gold=vals.index(num),
                              path=(A[:, :, qp, :t].mean(1) if A is not None else np.zeros((24, t))).astype(np.float16), h160=(A[16, 0, qp, :t] if A is not None else np.zeros(t)).astype(np.float16)))
        text += P[t]
    if k % 20 == 0: print(k, len(D), flush=True)
pickle.dump(D, open(OUT, 'wb'), protocol=4); print('saved', len(D))
