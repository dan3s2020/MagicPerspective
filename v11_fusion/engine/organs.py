"""Organs that form by themselves (a variant of V11's Brain). The one local rule becomes M rules (organs) and every node
mixes them by a gate learned from WHAT the node is (its label vectors): nobody tells the organism which organ is for which
world; worlds that are alike can share an organ, worlds that fight each other can pull apart. Heads (p, U, q) are mixed the
same way. The same hand-written exact gradients as Brain (checked by tests/gradcheck_organs.py)."""
import numpy as np
from .portal import Brain


class OrganBrain(Brain):
    SCHEMA = 'v11-portal-organs'

    def __init__(self, C=16, F=10, seed=7, lr=0.003, backend=None, M=3):
        self.Mo = M
        super().__init__(C=C, F=F, seed=seed, lr=lr, backend=backend)
        be, r = self.be, self.rng; Cin = C + F
        for m in range(M):
            self.P[f'W_{m}'] = be.randn(r, (3 * C + Cin, C), np.sqrt(1.0 / (3 * C + Cin)))
        del self.P['W']
        for k in ('wp', 'wu', 'wq'):
            self.P[k] = be.randn(r, (C + Cin, M), 0.3)
        self.P['Wg'] = be.randn(r, (C, M), 0.1); self.P['bg'] = be.zeros((M,))
        self._opt_init()

    def gate(self, xl):
        be = self.be; s = xl @ self.P['Wg'] + self.P['bg']
        s = s - be.to_numpy(s).max(1, keepdims=True) if isinstance(s, np.ndarray) else s - s.max(1, keepdim=True).values
        e = np.exp(s) if isinstance(s, np.ndarray) else self.be.t.exp(s)
        return e / e.sum(1, keepdims=True) if isinstance(e, np.ndarray) else e / e.sum(1, keepdim=True)

    def forward(self, G):
        be, P, C, M = self.be, self.P, self.C, self.Mo
        N = G['N']
        X = be.asarray(G['X']); ln = be.asarray(G['ln'], 'i'); ll = be.asarray(G['ll'], 'i')
        src = be.asarray(G['src'], 'i'); dst = be.asarray(G['dst'], 'i')
        pd, ps, pl = be.plan(N, G['dst']), be.plan(N, G['src']), be.plan(N, G['ln'])
        deg = be.sadd(pd, be.full((len(G['src']), 1), 1.0)); inv = 1.0 / be.clip(deg, 1.0, 1e9)
        Kn = np.asarray(G['K']); Kmax = int(Kn.max()) if len(Kn) else 0
        xl = be.sadd(pl, P['L'][ll]) if len(G['ll']) else be.zeros((N, C))
        g = self.gate(xl)
        x = be.cat([xl, X], 1); h = be.tanh(x @ P['W0'] + P['b0'])
        H = [h]; MX = []; U_ = []; ACT = []; PM = []
        for r in range(Kmax):
            act = be.asarray((Kn > r).astype(np.float32)[:, None])
            hs = h[src]; mean = be.sadd(pd, hs) * inv; mx = be.smax(pd, hs)
            a = be.cat([h, mean, mx, x], 1)
            pm = [a @ P[f'W_{m}'] for m in range(M)]
            pre = sum(g[:, m:m + 1] * pm[m] for m in range(M)) + P['b']
            u = be.tanh(pre); h = h + act * (0.5 * u - 0.5 * h)
            H.append(h); MX.append(mx); U_.append(u); ACT.append(act); PM.append(pm)
        z = be.cat([h, x], 1)
        zp, zu, zq = z @ P['wp'], z @ P['wu'], z @ P['wq']
        p = be.sigmoid(be.sum(g * zp, 1) + P['bp'][0]); U = be.sigmoid(be.sum(g * zu, 1) + P['bu'][0]); q = be.sigmoid(be.sum(g * zq, 1) + P['bq'][0])
        cache = dict(N=N, x=x, z=z, H=H, MX=MX, U=U_, ACT=ACT, PM=PM, g=g, xl=xl, zp=zp, zu=zu, zq=zq, src=src, dst=dst, inv=inv, ln=ln, ll=ll, Kmax=Kmax, pd=pd, ps=ps)
        return {'p': p, 'U': U, 'q': q, 'h': h, 'cache': cache, 'gate': g}

    def backward(self, out, y, mask, ynext, wid, nworld, sw):
        be, P, C, M = self.be, self.P, self.C, self.Mo
        c = out['cache']; N = c['N']; p, U, q, z, g = out['p'], out['U'], out['q'], c['z'], c['g']
        y = be.asarray(y['y']) if isinstance(y, dict) else be.asarray(y)
        shape_on = be.asarray(np.asarray(sw['shape'], np.float32))
        mask = be.asarray(mask); yn = be.asarray(ynext); widt = be.asarray(wid, 'i'); w_world = be.asarray(np.asarray(sw['w'], np.float32))
        cnt = be.clip(be.scatter_add(nworld, widt, mask[:, None])[:, 0], 1.0, 1e9)
        wn = mask * (w_world / cnt)[widt]; eps = 1e-6
        pc = be.clip(p, eps, 1 - eps); qc = be.clip(q, eps, 1 - eps); ws = wn * shape_on[widt]
        loss = -be.sum(ws * (y * be.log(pc) + (1 - y) * be.log(1 - pc)))
        dzp = ws * (p - y); dzu = 2 * ws * (U - be.abs(p - y)) * U * (1 - U)
        pos = be.scatter_add(nworld, widt, (mask * yn)[:, None])[:, 0]
        wp1 = be.clip((cnt - pos) / be.clip(pos, 1.0, 1e9), 1.0, 20.0)
        wq_node = mask * (yn * wp1[widt] + (1 - yn)); tw2 = be.clip(be.scatter_add(nworld, widt, wq_node[:, None])[:, 0], 1e-6, 1e9)
        wq_node = wq_node * (w_world / tw2)[widt]
        loss = loss - be.sum(wq_node * (yn * be.log(qc) + (1 - yn) * be.log(1 - qc))); dzq = wq_node * (q - yn)
        Gd = self.G
        Gd['wp'] += z.T @ (dzp[:, None] * g); Gd['bp'] += be.sum(dzp)
        Gd['wu'] += z.T @ (dzu[:, None] * g); Gd['bu'] += be.sum(dzu)
        Gd['wq'] += z.T @ (dzq[:, None] * g); Gd['bq'] += be.sum(dzq)
        dg = dzp[:, None] * c['zp'] + dzu[:, None] * c['zu'] + dzq[:, None] * c['zq']
        gz = (dzp[:, None] * g) @ P['wp'].T + (dzu[:, None] * g) @ P['wu'].T + (dzq[:, None] * g) @ P['wq'].T
        gh = gz[:, :C]; gx = gz[:, C:]
        src, dst, inv, H, x = c['src'], c['dst'], c['inv'], c['H'], c['x']
        for r in range(c['Kmax'] - 1, -1, -1):
            act, u, mx, h, pm = c['ACT'][r], c['U'][r], c['MX'][r], H[r], c['PM'][r]
            dpre = 0.5 * act * gh * (1 - u * u)
            hs = h[src]; mean = be.sadd(c['pd'], hs) * inv; a = be.cat([h, mean, mx, x], 1)
            ga = None
            for m in range(M):
                dm = dpre * g[:, m:m + 1]
                Gd[f'W_{m}'] += a.T @ dm
                t = dm @ P[f'W_{m}'].T; ga = t if ga is None else ga + t
                dg[:, m] += be.sum(dpre * pm[m], 1) if not isinstance(dg, np.ndarray) else (dpre * pm[m]).sum(1)
            Gd['b'] += be.sum(dpre, 0)
            g_self, g_mean, g_max, g_x = ga[:, :C], ga[:, C:2 * C], ga[:, 2 * C:3 * C], ga[:, 3 * C:]
            gprev = gh * (1 - 0.5 * act) + g_self
            gprev = gprev + be.sadd(c['ps'], (g_mean * inv)[dst] + g_max[dst] * be.eq(hs, mx[dst]))
            gx = gx + g_x; gh = gprev
        h0 = H[0]; d0 = gh * (1 - h0 * h0)
        Gd['W0'] += x.T @ d0; Gd['b0'] += be.sum(d0, 0); gx = gx + d0 @ P['W0'].T
        # the gate: softmax over organs, from the node's label vectors
        ds = g * (dg - be.sum(g * dg, 1)[:, None]) if not isinstance(g, np.ndarray) else g * (dg - (g * dg).sum(1, keepdims=True))
        Gd['Wg'] += c['xl'].T @ ds; Gd['bg'] += be.sum(ds, 0)
        gxl = gx[:, :C] + ds @ P['Wg'].T
        if len(c['ll']):
            Gd['L'] += be.scatter_add(P['L'].shape[0], c['ll'], gxl[c['ln']])
        self.pending += float(np.asarray(be.to_numpy(be.sum(w_world))))
        return float(be.to_numpy(loss))

    def save(self, path):
        super().save(path)
        d = dict(np.load(str(path))); import json
        meta = json.loads(bytes(d['meta']).decode()); meta['schema'] = self.SCHEMA; meta['M'] = self.Mo
        d['meta'] = np.frombuffer(json.dumps(meta).encode(), np.uint8); np.savez(str(path) + '.tmp.npz', **d)
        import os; os.replace(str(path) + '.tmp.npz', str(path))

    @classmethod
    def load(cls, path, backend=None):
        import json
        d = np.load(str(path)); meta = json.loads(bytes(d['meta']).decode())
        b = cls(C=meta['C'], F=meta['F'], seed=meta['seed'], lr=meta['lr'], backend=backend, M=meta.get('M', 3)); be = b.be
        for k in b.P:
            b.P[k] = be.asarray(d[f'P_{k}']); b.M[k] = be.asarray(d[f'M_{k}']); b.V[k] = be.asarray(d[f'V_{k}']); b.G[k] = be.zeros(tuple(b.P[k].shape))
        b.t, b.updates, b.exercises = meta['t'], meta['updates'], meta['exercises']; b.labels = meta['labels']; b.label_meta = meta['label_meta']; b.links = meta.get('links', {})
        return b
