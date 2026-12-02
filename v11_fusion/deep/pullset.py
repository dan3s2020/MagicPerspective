"""The pull station as a world, built from text alone (no GGUF): every place in a GSM8K solution where a NEW number starts
(outside <<..>>) and that number already exists in the context. Candidates = the distinct numbers in context so far.
For each candidate: the words around its occurrences, whether it was already written in the answer, how recently, whether it is
in the question; the query side: the words written just before. Saved for the organism's world and for references.
  python pullset.py FROM N OUT.pkl"""
import sys, os, re, json, pickle, numpy as np
FR, N, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
rows = [json.loads(l) for l in open('/home/claude/work/eyes_test/train.jsonl')][FR:FR + N]
WORD = re.compile(r"[A-Za-z]+|\d+(?:[.,]\d+)*|[^\sA-Za-z\d]")
def toks(s): return [t.lower() for t in WORD.findall(s)]
def num(t): return t.replace(',', '') if t[:1].isdigit() else None
out = []
for ri, r in enumerate(rows):
    Q = toks(r['question']); A = toks(r['answer'].split('####')[0]); fin = r['answer'].split('####')[1].strip().replace(',', '')
    ctx = [('q', t) for t in Q]; inside = False; after = False
    for j, t in enumerate(A + ['####', fin]):
        if t == '<': pass
        joined = ''.join(x for _, x in ctx[-2:])
        if joined.endswith('<<'): inside = True
        if joined.endswith('>>'): inside = False; after = True
        n = num(t)
        if n is not None and not inside and not after:
            prevn = {}
            for i, (src, x) in enumerate(ctx):
                v = num(x)
                if v is not None: prevn.setdefault(v, []).append(i)
            if n in prevn and len(prevn) >= 2:
                cand = []
                for v, occ in prevn.items():
                    near = set()
                    for i in occ:
                        near |= {x for _, x in ctx[max(0, i - 6):i] + ctx[i + 1:i + 7] if not x[:1].isdigit()}
                    cand.append(dict(v=v, near=sorted(near), in_q=any(ctx[i][0] == 'q' for i in occ), in_a=any(ctx[i][0] == 'a' for i in occ),
                                     rec=len(ctx) - occ[-1], first=occ[0]))
                recent = [x for _, x in ctx[-8:] if not x[:1].isdigit()]
                out.append(dict(pid=FR + ri, cand=cand, gold=[c['v'] for c in cand].index(n), recent=recent, stage=sum(1 for _, x in ctx if x == '>>'),
                                text=' '.join(x for _, x in ctx[-12:])))
        if t not in ('<', '>') or True: ctx.append(('a', t))
        if n is None: after = False if t not in ('>',) else after
pickle.dump(out, open(OUT, 'wb'))
# references without learning
def score_overlap(d):
    R = set(d['recent']); return int(np.argmax([len(R & set(c['near'])) - 0.01 * (c['in_a']) for c in d['cand']]))
acc = np.mean([score_overlap(d) == d['gold'] for d in out]); rnd = np.mean([1 / len(d['cand']) for d in out])
first_unused = np.mean([int(np.argmax([(not c['in_a']) * 100 - c['first'] for c in d['cand']])) == d['gold'] for d in out])
print('decisions', len(out), 'chance', round(rnd, 3), 'word-overlap', round(acc, 3), 'first unused number', round(first_unused, 3))
