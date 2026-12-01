# the never-lived questions (C) as rows of the world, tokenized by the GGUF's own tokenizer (only tokenizing; it reads nothing)
import sys, os, pickle, json, numpy as np
sys.path.insert(0, '/home/claude/bmain/organism_app'); os.environ.setdefault('EYES_LLAMA_ARGS', '-t 1 -tb 1')
import eyes_life as EL
GG, GW = sys.argv[1], sys.argv[2]; D = pickle.load(open(GW, 'rb')); ix = {t: i for i, t in enumerate(D['toks'])}
E = EL.Eyes(GG, 0.83, 1, 1024, lambda m: None, lambda m: None)
Q = [[ix[t] for t in E.tokenize('Question: ' + q.strip() + '\nAnswer:')] for q, a in D['Ctext']]; A = [[ix[t] for t in E.tokenize(' ' + a.strip())] for q, a in D['Ctext']]
pickle.dump(dict(Q=Q, A=A), open(GW.replace('.pkl', '_cq.pkl'), 'wb')); E.close(); print('ok', len(Q))
