"""An organ V11 lacked: choosing by CONTENT. In the GGUF the transfer station (Qwen 0.5B: layer 16, head 0) pulls the number the
solution needs by matching a query at the writing position with keys at the numbers (measured: right number 81-85 %).
V11's one local rule only had the mean and the max of its neighbours. Here every round also gives each node a message chosen by
content among its neighbours: weights = softmax over the incoming edges of (query(dst) . key(src)), message = weighted values.
Opt-in (a separate Brain class); the original Brain is untouched. Exact hand-written gradients (checked by tests/gradcheck_attn.py).
numpy backend only."""
import numpy as np
from .portal import Brain
DT = np.float32


class AttnBrain(Brain):
    SCHEMA = 'v11-portal-attn'

    def __init__(self, C=16, F=10, seed=7, lr=0.003, backend=None):
        super().__init__(C=C, F=F, seed=seed, lr=lr, backend=backend)
        be, r = self.be, self.rng; Cin = C + F
        self.P['W'] = be.randn(r, (4 * C + Cin, C), np.sqrt(1.0 / (4 * C + Cin)))
        for k in ('Wqa', 'Wka', 'Wva'): self.P[k] = be.randn(r, (C, C), np.sqrt(1.0 / C))
        self._opt_init()

    def forward(self, G):
        P, C = self.P, self.C; N = G['N']
        X = np.asarray(G['X'], DT); ln = np.asarray(G['ln']); ll = np.asarray(G['ll'])
        src = np.asarray(G['src']); dst = np.asarray(G['dst']); be = self.be
        pd, ps, pl = be.plan(N, G['dst']), be.plan(N, G['src']), be.plan(N, G['ln'])
        deg = be.sadd(pd, be.full((len(src), 1), 1.0)); inv = 1.0 / np.clip(deg, 1.0, 1e9)
        Kn = np.asarray(G['K']); Kmax = int(Kn.max()) if len(Kn) else 0
        xl = be.sadd(pl, P['L'][ll]) if len(ll) else np.zeros((N, C), DT)
        x = np.concatenate([xl, X], 1); h = np.tanh(x @ P['W0'] + P['b0'])
        H = [h]; MX = []; U_ = []; ACT = []; AT = []; sq = float(np.sqrt(C))
        for r in range(Kmax):
            act = (Kn > r).astype(DT)[:, None]
            hs = h[src]; mean = be.sadd(pd, hs) * inv; mx = be.smax(pd, hs)
            Q = h @ P['Wqa']; Kk = h @ P['Wka']; V = h @ P['Wva']
            s = (Q[dst] * Kk[src]).sum(1) / sq
            m = np.full(N, -1e30, DT); np.maximum.at(m, dst, s); e = np.exp(s - m[dst])
            z = np.zeros(N, DT); np.add.at(z, dst, e); w = e / np.maximum(z[dst], 1e-30)
            att = np.zeros((N, C), DT); np.add.at(att, dst, w[:, None] * V[src])
            a = np.concatenate([h, mean, mx, att, x], 1); u = np.tanh(a @ P['W'] + P['b'])
            h = h + act * (0.5 * u - 0.5 * h)
            H.append(h); MX.append(mx); U_.append(u); ACT.append(act); AT.append((Q, Kk, V, w, att))
        z_ = np.concatenate([h, x], 1)
        p = be.sigmoid(z_ @ P['wp'] + P['bp'][0]); U = be.sigmoid(z_ @ P['wu'] + P['bu'][0]); q = be.sigmoid(z_ @ P['wq'] + P['bq'][0])
        cache = dict(N=N, x=x, z=z_, H=H, MX=MX, U=U_, ACT=ACT, AT=AT, src=src, dst=dst, inv=inv, ln=ln, ll=ll, Kmax=Kmax, pd=pd, ps=ps)
        return {'p': p, 'U': U, 'q': q, 'h': h, 'cache': cache}

    def backward(self, out, y, mask, ynext, wid, nworld, sw):
        """the same losses as Brain.backward (copied), with the content-chosen message in the rounds"""
        be, P, C = self.be, self.P, self.C
        c = out['cache']; p, U, q, z = out['p'], out['U'], out['q'], c['z']
        y = np.asarray(y['y'] if isinstance(y, dict) else y, DT)
        shape_on = np.asarray(sw['shape'], DT); mask = np.asarray(mask, DT); yn = np.asarray(ynext, DT)
        widt = np.asarray(wid); w_world = np.asarray(sw['w'], DT)
        cnt = np.clip(be.scatter_add(nworld, widt, mask[:, None])[:, 0], 1.0, 1e9); wn = mask * (w_world / cnt)[widt]
        eps = 1e-6; pc = np.clip(p, eps, 1 - eps); qc = np.clip(q, eps, 1 - eps); ws = wn * shape_on[widt]
        loss = -np.sum(ws * (y * np.log(pc) + (1 - y) * np.log(1 - pc)))
        dzp = ws * (p - y); dzu = 2 * ws * (U - np.abs(p - y)) * U * (1 - U)
        pos = be.scatter_add(nworld, widt, (mask * yn)[:, None])[:, 0]; wp1 = np.clip((cnt - pos) / np.clip(pos, 1.0, 1e9), 1.0, 20.0)
        wq_node = mask * (yn * wp1[widt] + (1 - yn)); tw2 = np.clip(be.scatter_add(nworld, widt, wq_node[:, None])[:, 0], 1e-6, 1e9)
        wq_node = wq_node * (w_world / tw2)[widt]
        loss = loss - np.sum(wq_node * (yn * np.log(qc) + (1 - yn) * np.log(1 - qc))); dzq = wq_node * (q - yn)
        Gd = self.G
        Gd['wp'] += z.T @ dzp; Gd['bp'] += dzp.sum(); Gd['wu'] += z.T @ dzu; Gd['bu'] += dzu.sum(); Gd['wq'] += z.T @ dzq; Gd['bq'] += dzq.sum()
        gz = dzp[:, None] * P['wp'][None, :] + dzu[:, None] * P['wu'][None, :] + dzq[:, None] * P['wq'][None, :]
        gh = gz[:, :C]; gx = gz[:, C:]; src, dst, inv, H, x = c['src'], c['dst'], c['inv'], c['H'], c['x']; sq = float(np.sqrt(C)); N = c['N']
        for r in range(c['Kmax'] - 1, -1, -1):
            act, u, mx, h = c['ACT'][r], c['U'][r], c['MX'][r], H[r]; Q, Kk, V, w, att = c['AT'][r]
            dpre = 0.5 * act * gh * (1 - u * u)
            hs = h[src]; mean = be.sadd(c['pd'], hs) * inv
            a = np.concatenate([h, mean, mx, att, x], 1)
            Gd['W'] += a.T @ dpre; Gd['b'] += dpre.sum(0)
            ga = dpre @ P['W'].T
            g_self, g_mean, g_max, g_att, g_x = ga[:, :C], ga[:, C:2 * C], ga[:, 2 * C:3 * C], ga[:, 3 * C:4 * C], ga[:, 4 * C:]
            gprev = gh * (1 - 0.5 * act) + g_self
            gprev = gprev + be.sadd(c['ps'], (g_mean * inv)[dst] + g_max[dst] * (hs == mx[dst]).astype(DT))
            # the content-chosen message
            gV = np.zeros((N, C), DT); np.add.at(gV, src, w[:, None] * g_att[dst])
            dw = (g_att[dst] * V[src]).sum(1); sdw = np.zeros(N, DT); np.add.at(sdw, dst, w * dw)
            ds = w * (dw - sdw[dst]) / sq
            gQ = np.zeros((N, C), DT); np.add.at(gQ, dst, ds[:, None] * Kk[src])
            gK = np.zeros((N, C), DT); np.add.at(gK, src, ds[:, None] * Q[dst])
            Gd['Wqa'] += h.T @ gQ; Gd['Wka'] += h.T @ gK; Gd['Wva'] += h.T @ gV
            gprev = gprev + gQ @ P['Wqa'].T + gK @ P['Wka'].T + gV @ P['Wva'].T
            gx = gx + g_x; gh = gprev
        h0 = H[0]; d0 = gh * (1 - h0 * h0)
        Gd['W0'] += x.T @ d0; Gd['b0'] += d0.sum(0); gx = gx + d0 @ P['W0'].T
        if len(c['ll']): Gd['L'] += be.scatter_add(P['L'].shape[0], c['ll'], gx[:, :C][c['ln']])
        self.pending += float(np.sum(w_world))
        return float(loss)

    def save(self, path):
        np.savez(path, **{f'P_{k}': v for k, v in self.P.items()}, labels=np.array(list(self.labels.keys())), C=self.C, F=self.F)
