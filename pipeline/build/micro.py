"""Empaqueta los dioramas microscópicos con el mismo formato del cuerpo: cada parte es una pieza y el color va en los canales de fibra."""
import json, os, sys, numpy as np
from multiprocessing import Pool
import malla as G
from codec import *
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(RAIZ, 'assets', 'datos'); N = 'musculo hueso piel nervio arteria alveolo'.split()


def uno(n):
    z = np.load(f'{RAIZ}/work/micro/{n}.npz'); J = json.load(open(f'{RAIZ}/work/micro/{n}.json', encoding='utf8')); v, f, part, t, col = (z[k] for k in ('v', 'f', 'part', 't', 'col')); v = v.astype(float); f = f.astype(np.int64)
    if len(col) == len(f) and len(col) != len(v): raise ValueError('color por cara')
    nn = G.normales(v, f); c = (v.min(0) + v.max(0)) / 2; e = np.ptp(v, 0).max() / 2 * 1.001; w = (v - c) / e
    col = col.astype(float); col = col / 255 if col.max() > 1.5 else col
    T = [[] for _ in range(9)]
    for p in range(int(part.max()) + 1):
        a = f[part == p]
        if len(a) == 0: continue
        u, inv = np.unique(a, return_inverse=True); a = inv.reshape(-1, 3); vv, nv, cv, tv = v[u], nn[u], col[u], t[u]; a = G.simplificar(vv, a, e * .0012, np.concatenate([nv, cv], 1), [e * .006] * 3 + [e * .02] * 3); a, o, _ = G.ordenar(len(vv), a)
        q = np.clip(np.round((w[u][o] + 1) * 32767.5), 0, 65535).astype(np.int64); tl = np.linalg.norm(tv[o], axis=1)
        for l, x in zip(T, ([p + 1, 40, 0, len(o), len(a) * 3, 0], q, np.round(octa(nv[o]) * 2047).astype(np.int64), np.round(octa(np.where(tl[:, None] > .1, tv[o], [0, 0, 1.])) * 127).astype(np.int64), np.full(len(o), 255), (tl > .1) * 255, np.round(np.clip(cv[o], 0, 1) * 65535).astype(np.int64), indices(a), np.zeros(0, np.int64))): l.append(x)
    r = guardar(f'{OUT}/micro_{n}.gz.bin', codificar(*T)); return n, len(T[0]), sum(x[3] for x in T[0]), sum(x[4] for x in T[0]) // 3, *r, [k for k in J], np.round(c, 2).tolist(), round(float(e), 3)


if __name__ == '__main__':
    with Pool(6) as p:
        for r in p.imap(uno, N): print(*r)
