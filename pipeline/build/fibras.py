"""Dirección de fibra y etiqueta de fibra (posición en la sección media a la que pertenece cada fibra)."""
import numpy as np
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.linalg import spsolve, splu
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from malla import laplaciano, suavizar, islas, normales


def gradiente(v, f, u):
    p = v[f]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); A2 = np.maximum((n * n).sum(1, keepdims=True), 1e-24)
    g = sum(u[f[:, i]][:, None] * np.cross(n, p[:, (i + 2) % 3] - p[:, (i + 1) % 3]) for i in range(3))
    return g / A2, np.sqrt(A2[:, 0])


def a_vertices(nv, f, x, w):
    o = np.zeros((nv, 3))
    for i in range(3):
        for k in range(3): o[:, k] += np.bincount(f[:, i], x[:, k] * w, nv)
    return o


def unidad(x): return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def tangente_tubo(v, f, n, it=3):
    """Dirección de menor curvatura: la que sigue un vaso o un nervio."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2).tocsr() + identity(len(v))
    M = (n[:, :, None] * n[:, None, :]).reshape(-1, 9)
    for _ in range(it): M = A @ M; M /= np.maximum(np.trace(M.reshape(-1, 3, 3), axis1=1, axis2=2), 1e-12)[:, None]
    _, W = np.linalg.eigh(M.reshape(-1, 3, 3))
    t = W[:, :, 0]; t -= n * (t * n).sum(1, keepdims=True)
    return unidad(t)


def _extremos(v, A, o, e):
    """Completa los extremos que faltan con los puntos más lejanos por la superficie."""
    n = len(v); k = max(3, n // 60)
    G = A.copy(); G.data = np.linalg.norm(v[np.repeat(np.arange(n), np.diff(A.indptr))] - v[A.indices], axis=1)
    lejos = lambda s: np.argsort(-np.nan_to_num(dijkstra(G, indices=s, min_only=True), posinf=-1))[:k]
    if len(o) == 0 and len(e) == 0:
        c = v - v.mean(0); ax = np.linalg.svd(c.T @ c)[0][:, 0]
        o = lejos([int(np.argmax(c @ ax))])[:1]; o = lejos(o); e = lejos(o)
    elif len(o) == 0: o = lejos(e)
    elif len(e) == 0: e = lejos(o)
    return o, e


def isla(v, f, o, e):
    n = len(v); A = laplaciano(v, f)
    o, e = _extremos(v, A, o, e)
    e = np.setdiff1d(e, o)
    if len(e) == 0: o, e = _extremos(v, A, o[:0], o[:0]); e = np.setdiff1d(e, o)
    fijo = np.zeros(n, bool); fijo[o] = fijo[e] = True
    u = np.zeros(n); u[e] = 1
    L = diags(np.asarray(A.sum(1)).ravel() + 1e-9) - A
    lib = np.where(~fijo)[0]
    if len(lib): u[lib] = splu(L[lib][:, lib].tocsc()).solve(-(L[lib][:, np.where(fijo)[0]] @ u[fijo]))
    g, ar = gradiente(v, f, u); gn = unidad(g)
    nn = normales(v, f)
    t = a_vertices(n, f, gn, ar)
    t[fijo] = 0
    B = A.copy(); B.data[:] = 1
    t = unidad(t)
    for _ in range(6):
        s = B @ t; s -= nn * (s * nn).sum(1, keepdims=True); t = unidad(t * .6 + unidad(s))
    # etiqueta: transporta la posición de la sección media a lo largo de t
    m = np.median(u[lib]) if len(lib) else .5
    lado = np.where(u > m, -1., 1.)
    d = t * lado[:, None]
    mejor = np.full(n, -1e9); J = np.zeros((n, 2), np.int64); W = np.zeros((n, 2))
    for i in range(3):
        a, b, c = f[:, i], f[:, (i + 1) % 3], f[:, (i + 2) % 3]
        eb, ec = v[b] - v[a], v[c] - v[a]
        g11, g12, g22 = (eb * eb).sum(1), (eb * ec).sum(1), (ec * ec).sum(1); D = np.maximum(g11 * g22 - g12 ** 2, 1e-30)
        r1, r2 = (d[a] * eb).sum(1), (d[a] * ec).sum(1)
        x, y = (g22 * r1 - g12 * r2) / D, (g11 * r2 - g12 * r1) / D
        s = np.maximum(np.abs(x) + np.abs(y), 1e-12); p = np.minimum(x, y) / s  # positivo si sale por la arista opuesta
        orden = np.argsort(p)
        aa = a[orden]; ult = np.zeros(n, np.int64) - 1; ult[aa] = orden
        h = np.where(ult >= 0)[0]; k = ult[h]; g_ = p[k] > mejor[h]; h, k = h[g_], k[g_]
        xx, yy = np.maximum(x[k], 0), np.maximum(y[k], 0); q = np.maximum(xx + yy, 1e-12)
        mejor[h] = p[k]; J[h, 0], J[h, 1] = b[k], c[k]; W[h, 0], W[h, 1] = xx / q, yy / q
    fuente = np.zeros(n, bool)
    for i in range(3):
        a, b = f[:, i], f[:, (i + 1) % 3]; cr = (u[a] - m) * (u[b] - m) <= 0
        fuente[a[cr]] = fuente[b[cr]] = True
    r = np.arange(n); li = ~fuente
    K = coo_matrix((np.concatenate([W[li, 0], W[li, 1]]) * .985, (np.tile(r[li], 2), np.concatenate([J[li, 0], J[li, 1]]))), shape=(n, n)).tocsr()
    sb = np.maximum(np.asarray(B.sum(1)).ravel(), 1)
    K = K + diags(np.where(li, .015 / sb, 0)) @ B
    try: q = splu((identity(n) - K).tocsc()).solve(np.where(fuente[:, None], v, 0))
    except RuntimeError: q = v.copy()
    if not np.isfinite(q).all(): q = v.copy()
    q = np.clip(q, v.min(0), v.max(0))
    return t, q, u


def musculo(v, f, po, pe, huerf=None):
    """po, pe: nubes de puntos de origen e inserción del mismo nombre; huerf: lista de (tipo, nube) cercanas."""
    nc, lab = islas(len(v), f)
    T = np.zeros_like(v); Q = v.copy(); U = np.zeros(len(v))
    for c in range(nc):
        idx = np.where(lab == c)[0]
        if len(idx) < 12: T[idx] = [0, 0, 1]; continue
        r = np.full(len(v), -1); r[idx] = np.arange(len(idx))
        fi = r[f[lab[f[:, 0]] == c]]; vi = v[idx]
        def cerca(P, tol=.0022):
            if P is None or len(P) == 0: return np.zeros(0, np.int64)
            d = cKDTree(P).query(vi)[0]
            if d.min() > .006: return np.zeros(0, np.int64)
            s = np.where(d < max(tol, d.min() * 1.3))[0]
            return s if len(s) < len(vi) * .45 else np.argsort(d)[:max(3, len(vi) // 10)]
        o, e = cerca(po), cerca(pe)
        for tipo, P in huerf or []:
            if tipo == 'o' and len(o) == 0: o = cerca(P)
            if tipo == 'e' and len(e) == 0: e = cerca(P)
        T[idx], Q[idx], U[idx] = isla(vi, fi, o, e)
    return T, Q, U
