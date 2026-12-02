"""The whole inside of the GGUF in one pass: Qwen2 run exactly (numpy, from the GGUF's own tensors) keeping the state of
EVERY layer at EVERY position (embedding = layer 0, after block i = layer i+1), plus the final logits.
Uses Braivour's qwen_core (unchanged); adds the Q4_K / Q6_K blocks of Q4_K_M files."""
import sys, os, numpy as np
sys.path.insert(0, '/home/claude/bmain/organism_app')
import qwen_core as QC

_old = QC.deq
def f16(b): return np.ascontiguousarray(b).view(np.float16).astype(np.float32)
def deq(b, ty, n):
    if ty == 12:   # Q4_K: d, dmin, 12 bytes of 6-bit scales/mins, 128 bytes of nibbles
        B = np.asarray(b).reshape(-1, 144); d = f16(B[:, 0:2]); dm = f16(B[:, 2:4]); q = B[:, 4:16].astype(np.int32); qs = B[:, 16:144]
        sc = np.zeros((B.shape[0], 8), np.float32); mn = np.zeros_like(sc)
        for j in range(8):
            if j < 4: sc[:, j] = q[:, j] & 63; mn[:, j] = q[:, j + 4] & 63
            else: sc[:, j] = (q[:, j + 4] & 0xF) | ((q[:, j - 4] >> 6) << 4); mn[:, j] = (q[:, j + 4] >> 4) | ((q[:, j] >> 6) << 4)
        y = np.empty((B.shape[0], 256), np.float32)
        for c in range(4):
            qq = qs[:, 32 * c:32 * c + 32].astype(np.float32); lo = np.floor(qq % 16); hi = np.floor(qq / 16)
            y[:, 64 * c:64 * c + 32] = d * sc[:, 2 * c:2 * c + 1] * lo - dm * mn[:, 2 * c:2 * c + 1]
            y[:, 64 * c + 32:64 * c + 64] = d * sc[:, 2 * c + 1:2 * c + 2] * hi - dm * mn[:, 2 * c + 1:2 * c + 2]
        return y.reshape(-1)
    if ty == 14:   # Q6_K: 128 low nibbles, 64 bytes of high 2 bits, 16 int8 scales, d
        B = np.asarray(b).reshape(-1, 210); ql = B[:, 0:128].astype(np.int32); qh = B[:, 128:192].astype(np.int32)
        s = np.ascontiguousarray(B[:, 192:208]).view(np.int8).astype(np.float32); d = f16(B[:, 208:210]); y = np.empty((B.shape[0], 256), np.float32)
        for h in range(2):
            L = ql[:, 64 * h:64 * h + 64]; H = qh[:, 32 * h:32 * h + 32]; S = s[:, 8 * h:8 * h + 8]
            for l0 in (0, 16):
                l = slice(l0, l0 + 16); i = l0 // 16
                q1 = ((L[:, l] & 15) | (((H[:, l] >> 0) & 3) << 4)) - 32; q2 = ((L[:, l0 + 32:l0 + 48] & 15) | (((H[:, l] >> 2) & 3) << 4)) - 32
                q3 = ((L[:, l] >> 4) | (((H[:, l] >> 4) & 3) << 4)) - 32; q4 = ((L[:, l0 + 32:l0 + 48] >> 4) | (((H[:, l] >> 6) & 3) << 4)) - 32
                o = 128 * h
                y[:, o + l0:o + l0 + 16] = d * S[:, i:i + 1] * q1; y[:, o + 32 + l0:o + 48 + l0] = d * S[:, i + 2:i + 3] * q2
                y[:, o + 64 + l0:o + 80 + l0] = d * S[:, i + 4:i + 5] * q3; y[:, o + 96 + l0:o + 112 + l0] = d * S[:, i + 6:i + 7] * q4
        return y.reshape(-1)
    return _old(b, ty, n)
QC.deq = deq; QC.GGUF.TS.update({12: (256, 144), 14: (256, 210)})


class Inside(QC.Qwen2):
    def states(self, ids):
        """every layer at every position: S [nl+1, n, d] (residual stream), and logits at every position"""
        self.reset(); n = len(ids); pos = np.arange(n); x = self.embed(ids); g = self.nh // self.nkv; S = [x.copy()]
        for i, W in enumerate(self.L):
            h = self.rms(x, W['attn_norm.weight'])
            q = (h @ W['attn_q.weight'] + W['attn_q.bias']).reshape(n, self.nh, self.hd); k = (h @ W['attn_k.weight'] + W['attn_k.bias']).reshape(n, self.nkv, self.hd)
            v = (h @ W['attn_v.weight'] + W['attn_v.bias']).reshape(n, self.nkv, self.hd)
            q = self.rope(q, pos); k = self.rope(k, pos)
            qg = q.reshape(n, self.nkv, g, self.hd).transpose(1, 2, 0, 3)
            sc = np.einsum('kgnd,lkd->kgnl', qg, k) * float(self.hd ** -0.5)
            sc = np.where((np.arange(n)[None, :] > pos[:, None])[None, None], -1e30, sc)
            sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
            o = np.einsum('kgnl,lkd->kgnd', sc, v).transpose(2, 0, 1, 3).reshape(n, self.d)
            x = x + o @ W['attn_output.weight']
            h = self.rms(x, W['ffn_norm.weight']); a = h @ W['ffn_gate.weight']; a = a / (1 + np.exp(-a)) * (h @ W['ffn_up.weight'])
            x = x + a @ W['ffn_down.weight']; S.append(x.copy())
        return np.stack(S).astype(np.float32), self.rms(x, self.norm) @ self.out


def load(path):
    g = QC.GGUF(path); return g, Inside(g), QC.Tok(g) if hasattr(QC, 'Tok') else None
