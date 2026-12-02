"""Path A, step 2: the organism takes over the END of the body. From level L it reads the decision with its own translator
(closed form, ridge: level-L state -> final state), then Qwen's head; layers L..23 do not run. Fitted on problems 0..299,
measured teacher-forced on problems 300..399 (agreement with the full body's own choice, and with the reference).
  python translator.py LEVELS OUT.npz"""
import sys, glob, numpy as np
sys.path.insert(0, '/home/claude/dan3s2020/magicperspective/v11_fusion/deep')
import qwen_all_layers as QA
LV = [int(x) for x in sys.argv[1].split(',')]; OUT = sys.argv[2]
g, M, T = QA.load('/home/claude/data/donor/qwen.gguf')
files = sorted(glob.glob('/home/claude/work/deep/p*.npz')); tr, te = files[:300], files[300:]
def norm(X): return X / (np.sqrt((X * X).mean(-1, keepdims=True)) + 1e-6)
res = {}
for L in LV:
    XtX = np.zeros((M.d + 1, M.d + 1)); XtY = np.zeros((M.d + 1, M.d))
    for f in tr:
        S = np.load(f)['S']; X = np.c_[norm(S[L].astype(np.float32)), np.ones(S.shape[1])]; Y = S[24].astype(np.float32)
        XtX += X.T @ X; XtY += X.T @ Y
    A = np.linalg.solve(XtX + 1e-1 * np.eye(M.d + 1), XtY)
    agree = ref = n = 0
    for f in te:
        z = np.load(f); S = z['S']; ids = z['ids']; L0 = int(z['L0']); pos = np.arange(L0 - 1, len(ids) - 1)
        X = np.c_[norm(S[L][pos].astype(np.float32)), np.ones(len(pos))]; lg = M.rms(X @ A, M.norm) @ M.out; pk = lg.argmax(1)
        agree += (pk == z['top'][pos, 0]).sum(); ref += (pk == ids[pos + 1]).sum(); n += len(pos)
    res[f'A{L}'] = A.astype(np.float32)
    print(f'level {L}: organism translator = full body choice {agree / n:.3f}   = reference {ref / n:.3f}   (layers {L}..23 not run)', flush=True)
np.savez(OUT, **res)
