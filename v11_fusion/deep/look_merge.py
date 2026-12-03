"""Adds the look (look_feats.py) as 5 more features of every candidate of the eyes data -> a new data file (the old stays).
Also prints how often each single sight, alone, ranks the true next word first (new texts C), and on the numbers only."""
import sys, pickle, numpy as np
GW, OUT = sys.argv[1], sys.argv[2]; parts = sys.argv[3:]
D = pickle.load(open(GW, 'rb')); L = {'B': {}, 'C': {}}
for p in parts:
    d = pickle.load(open(p, 'rb'))
    for k, F in enumerate(d['F']): L[d['set']][d['FR'] + k] = F
for s in ('B', 'C'):
    keep = []
    for t, T in enumerate(D[s]):
        F = L[s].get(t)
        if F is None: continue
        for st, f in zip(T, F): st['X'] = np.concatenate([st['X'], f], 1).astype(np.float32)
        keep.append(T)
    print(s, 'texts with the look', len(keep), 'of', len(D[s])); D[s] = keep
    if s == 'C': D['Ctext'] = [D['Ctext'][t] for t in sorted(L['C'])]
names = ['eyes', 'eyes rank', 'bridge', 'bridge rank', 'own', 'own rank', 'in question', 'recent', 'digit', 'self', 'look mean', 'look max', 'look head0', 'look-next mean', 'look-next max']
for only_num in (False, True):
    hit = np.zeros(15); n = 0
    for T in D['C']:
        for st in T:
            if st['gold'] not in st['cand'] or (only_num and not D['digit'][st['gold']]): continue
            g = list(st['cand']).index(st['gold']); n += 1; hit += np.argmax(st['X'], 0) == g
    print('numbers only' if only_num else 'all words', n, {k: round(float(h / n), 3) for k, h in zip(names, hit) if k not in ('in question', 'digit', 'self', 'recent')})
pickle.dump(D, open(OUT, 'wb'), protocol=4); print('saved', OUT)
