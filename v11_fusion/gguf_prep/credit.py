# the wall becomes part of the combination that led to it: distance of every lived state to the next wall, and plasticity
# R = surprise + wall strength (as before) + a share of the wall carried back on the 3 moves that walked into it
import pickle, sys, math
L = pickle.load(open(sys.argv[1], 'rb')); back = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
for T in L['T']:
    nxt = 99
    for st in reversed(T):
        st['pre'] = 0 if st['wall'] else (nxt + 1 if nxt < 99 else 99); nxt = st['pre']
        if not st['wall'] and st['pre'] <= 3: st['wt'] = min(3.0, st['wt'] + back * 0.6 ** (st['pre'] - 1))
pickle.dump(L, open(sys.argv[2], 'wb'), protocol=4)
n = sum(len(T) for T in L['T']); print('states', n, 'walls', sum(s['wall'] for T in L['T'] for s in T), 'pre-wall', sum(1 for T in L['T'] for s in T if 0 < s['pre'] <= 3))
