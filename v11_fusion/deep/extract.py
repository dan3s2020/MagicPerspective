"""Read the whole inside of the GGUF on GSM8K problems: every layer, every position (teacher text: question + reference solution).
Per problem saves ids, where the answer starts, all layer states (float16) and the donor's own top-5 next pieces at every position.
  python extract.py GGUF DATA.jsonl OUTDIR FROM N"""
import sys, os, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_all_layers as QA
GG, DATA, OUT, FR, N = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
os.makedirs(OUT, exist_ok=True); g, M, T = QA.load(GG)
rows = [json.loads(l) for l in open(DATA)][FR:FR + N]; t0 = time.time()
for k, r in enumerate(rows):
    f = os.path.join(OUT, f'p{FR + k:05d}.npz')
    if os.path.exists(f): continue
    q = T.encode('Question: ' + r['question'].strip() + '\nAnswer:'); a = T.encode(' ' + r['answer'].strip()); ids = q + a
    if len(ids) > 320: continue
    S, lg = M.states(ids); top = np.argsort(-lg, 1)[:, :5].astype(np.int32)
    np.savez(f, ids=np.array(ids, np.int32), L0=len(q), S=S.astype(np.float16), top=top)
    if k % 10 == 0: print(k, len(ids), f'{time.time() - t0:.0f}s', flush=True)
print('done', time.time() - t0)
