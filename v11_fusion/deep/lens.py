"""Qwen's own path, level by level, with Qwen's own head (no map learned by us): at every answer position and every level
0..24, the rank of the reference piece and of the donor's own final choice when the level's state is read through the
final norm + output head. Split by kind of position (measure.kinds).  python lens.py DIR OUT.json"""
import sys, os, re, json, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = [sys.argv[0], sys.argv[1], '0', sys.argv[2]]; DIR, OUT = sys.argv[1], sys.argv[3]
import qwen_all_layers as QA
g, M, T = QA.load('/home/claude/data/donor/qwen.gguf')
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'measure.py')).read()
exec(src[src.index('pb = '):src.index('Xs = {')])     # pb, files, kinds
K = ['new_num', 'operator', 'final', 'inside', 'result', 'word']
R = {k: np.zeros((25, 3)) for k in K}; RO = {k: np.zeros((25, 3)) for k in K}; N = {k: 0 for k in K}; first = {k: [] for k in K}
for f in sorted(glob.glob(os.path.join(DIR, 'p*.npz'))):
    z = np.load(f); ids = z['ids']; L0 = int(z['L0']); S = z['S'].astype(np.float32); top = z['top']; a = ids[L0:]; ks = kinds(a)
    pos = np.arange(L0 - 1, L0 - 1 + len(a))
    X = S[:, pos]                                            # 25, n, d
    ref = a; own = top[pos, 0]; rr = np.zeros((25, len(a)), int); ro = np.zeros_like(rr); ar = np.arange(len(a))
    for l in range(25):
        lg = M.rms(X[l], M.norm) @ M.out
        rr[l] = (lg > lg[ar, ref][:, None]).sum(1); ro[l] = (lg > lg[ar, own][:, None]).sum(1)
    for j, k in enumerate(ks):
        N[k] += 1
        for c, th in enumerate((1, 5, 50)): R[k][:, c] += rr[:, j] < th; RO[k][:, c] += ro[:, j] < th
        hit = np.flatnonzero(rr[:, j] < 1); first[k].append(int(hit[0]) if len(hit) else 99)
res = {k: dict(n=N[k], ref_top1=(R[k][:, 0] / max(1, N[k])).round(3).tolist(), ref_top50=(R[k][:, 2] / max(1, N[k])).round(3).tolist(),
               own_top1=(RO[k][:, 0] / max(1, N[k])).round(3).tolist(), first_level_ref_top1=np.bincount(np.minimum(first[k], 25), minlength=26).tolist()) for k in K}
json.dump(res, open(OUT, 'w'), indent=1)
for k in K:
    print(k, N[k]); print('  ref top1 by level', res[k]['ref_top1']); print('  ref top50       ', res[k]['ref_top50']); print('  own top1        ', res[k]['own_top1'])
