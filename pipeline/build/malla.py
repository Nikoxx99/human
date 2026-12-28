"""Operaciones de malla usadas por todo el proceso: soldar, subdividir, normales, simplificar."""
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import connected_components
import ctypes as ct
import meshoptimizer as mo
from meshoptimizer._loader import lib as _lib
# El paquete no declara los tipos de esta función: sin ellos ctypes rechaza el error en coma flotante.
_f, _u, _z = ct.POINTER(ct.c_float), ct.POINTER(ct.c_uint), ct.c_size_t
_lib.meshopt_simplifyWithAttributes.argtypes = [_u, _u, _z, _f, _z, _z, _f, _z, _f, _z, ct.POINTER(ct.c_ubyte), _z, ct.c_float, ct.c_uint, _f]
_lib.meshopt_simplifyWithAttributes.restype = _z


def soldar(v, f, tol=1e-6):
    k = np.round(v / tol).astype(np.int64)
    _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    f = inv.reshape(-1)[f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    return v[i], f[ok], ok


def compactar(v, f, *attrs):
    u, inv = np.unique(f, return_inverse=True)
    return (v[u], inv.reshape(-1, 3), *[a[u] for a in attrs])


def islas(n, f):
    a = np.concatenate([f[:, 0], f[:, 1]]); b = np.concatenate([f[:, 1], f[:, 2]])
    return connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(n, n)), directed=False)


def aristas(f):
    """Aristas únicas, índice por cara (ab, bc, ca) y número de caras por arista."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    s = np.sort(e, 1)
    n = int(f.max()) + 1
    k = s[:, 0].astype(np.int64) * n + s[:, 1]
    u, inv, c = np.unique(k, return_inverse=True, return_counts=True)
    return np.stack([u // n, u % n], 1), inv.reshape(3, -1).T, c


def normales(v, f):
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    L = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = fn / np.maximum(L, 1e-20)
    n = np.zeros_like(v)
    for i in range(3):
        a = p[:, (i + 1) % 3] - p[:, i]; b = p[:, (i + 2) % 3] - p[:, i]
        c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        w = np.arccos(np.clip(c, -1, 1))
        for k in range(3):
            n[:, k] += np.bincount(f[:, i], fn[:, k] * w, len(v))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)


def volumen(v, f):
    p = v[f] - v.mean(0)
    return float((p[:, 0] * np.cross(p[:, 1], p[:, 2])).sum() / 6)


def loop(v, f, *attrs):
    """Una subdivisión de Loop; los bordes y las aristas no manifold siguen la regla de borde."""
    e, fe, c = aristas(f)
    nv, ne = len(v), len(e)
    borde = c != 2
    # vértice opuesto de cada cara a su arista
    opp = np.zeros((ne, 2), np.int64); cnt = np.zeros(ne, np.int64)
    fo = np.concatenate([f[:, 2], f[:, 0], f[:, 1]]); fi = fe.T.reshape(-1)
    orden = np.argsort(fi, kind='stable'); fi, fo = fi[orden], fo[orden]
    ini = np.searchsorted(fi, np.arange(ne))
    opp[:, 0] = fo[ini]; opp[:, 1] = fo[np.minimum(ini + 1, len(fo) - 1)]
    filas = np.arange(ne)
    wi = np.where(borde, .5, .375); wo = np.where(borde, 0, .125)
    E = coo_matrix((np.concatenate([wi, wi, wo, wo]), (np.tile(filas, 4), np.concatenate([e[:, 0], e[:, 1], opp[:, 0], opp[:, 1]]))), shape=(ne, nv)).tocsr()
    a = np.concatenate([e[:, 0], e[:, 1]]); b = np.concatenate([e[:, 1], e[:, 0]])
    A = coo_matrix((np.ones(len(a)), (a, b)), shape=(nv, nv)).tocsr()
    val = np.asarray(A.sum(1)).ravel(); val = np.maximum(val, 1)
    beta = (5 / 8 - (3 / 8 + np.cos(2 * np.pi / val) / 4) ** 2) / val
    eb = np.concatenate([e[borde][:, 0], e[borde][:, 1]]); ec = np.concatenate([e[borde][:, 1], e[borde][:, 0]])
    B = coo_matrix((np.ones(len(eb)), (eb, ec)), shape=(nv, nv)).tocsr()
    nb = np.asarray(B.sum(1)).ravel()
    from scipy.sparse import diags
    Vi = diags(np.where(nb == 0, 1 - val * beta, 0)) + diags(np.where(nb == 0, beta, 0)) @ A
    esb = nb == 2
    Vb = diags(np.where(esb, .75, np.where(nb > 0, 1., 0))) + diags(np.where(esb, .125, 0)) @ B
    M = Vi + Vb
    vv = np.concatenate([M @ v, E @ v])
    m = fe + nv
    ff = np.concatenate([np.stack([f[:, 0], m[:, 0], m[:, 2]], 1), np.stack([f[:, 1], m[:, 1], m[:, 0]], 1),
                         np.stack([f[:, 2], m[:, 2], m[:, 1]], 1), m])
    med = lambda x: np.concatenate([x, (x[e[:, 0]] + x[e[:, 1]]) / 2])
    return (vv, ff, *[med(x) for x in attrs])


def recortar(v, f, d, *attrs):
    """Quita lo que queda con d < 0 y parte los triángulos justo sobre d = 0."""
    s = d[f] >= 0; k = s.sum(1); dentro = f[k == 3]; nuevos = {}; ex = [[] for _ in range(1 + len(attrs))]; caras = []; n = len(v)
    def corte(a, b):
        c = (min(a, b), max(a, b))
        if c not in nuevos:
            w = d[c[0]] / (d[c[0]] - d[c[1]]); nuevos[c] = n + len(nuevos)
            for x, y in zip(ex, (v, *attrs)): x.append(y[c[0]] * (1 - w) + y[c[1]] * w)
        return nuevos[c]
    for q in (1, 2):
        for t, m in zip(f[k == q], s[k == q]):
            i = int(np.argmax(m if q == 1 else ~m)); a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; ab, ac = corte(a, b), corte(a, c)
            caras += [(a, ab, ac)] if q == 1 else [(ab, b, c), (ab, c, ac)]
    ff = np.concatenate([dentro, np.array(caras, dtype=f.dtype).reshape(-1, 3)])
    return tuple([np.concatenate([v, np.array(ex[0]).reshape(-1, 3)]), ff] + [np.concatenate([y, np.array(x)]) for x, y in zip(ex[1:], attrs)])


def laplaciano(v, f):
    """Cotangente con pesos recortados: simétrico, positivo y estable en mallas malas."""
    n = len(v); I, J, W = [], [], []
    for i in range(3):
        a, b, c = f[:, i], f[:, (i + 1) % 3], f[:, (i + 2) % 3]
        p, q = v[a] - v[c], v[b] - v[c]
        w = (p * q).sum(1) / np.maximum(np.linalg.norm(np.cross(p, q), axis=1), 1e-14) / 2
        w = np.clip(w, .02, 10)
        I += [a, b]; J += [b, a]; W += [w, w]
    A = coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(n, n)).tocsr()
    return A


def suavizar(A, x, it=4, lam=.5):
    s = np.maximum(np.asarray(A.sum(1)).ravel(), 1e-12)
    for _ in range(it):
        y = (A @ x)
        y = y / (s[:, None] if x.ndim == 2 else s)
        x = x * (1 - lam) + y * lam
    return x


def simplificar(v, f, err, attrs=None, pesos=None, objetivo=0, bloqueo=None, bordes=False):
    """Simplifica con error absoluto en metros. Devuelve índices sobre los mismos vértices."""
    f = np.ascontiguousarray(f.reshape(-1), dtype=np.uint32)
    P = np.ascontiguousarray(v, dtype=np.float32)
    out = np.zeros(len(f), np.uint32)
    op = mo.SIMPLIFY_ERROR_ABSOLUTE | (mo.SIMPLIFY_LOCK_BORDER if bordes else 0)
    if attrs is None:
        n = mo.simplify(out, f, P, target_index_count=objetivo, target_error=err, options=op)
    else:
        n = mo.simplify_with_attributes(out, f, P, np.ascontiguousarray(attrs, dtype=np.float32), np.asarray(pesos, np.float32),
                                        vertex_lock=np.zeros(len(P), np.uint8) if bloqueo is None else bloqueo, target_index_count=objetivo, target_error=err, options=op)
    return out[:n].reshape(-1, 3).astype(np.int64)


def ordenar(nv, f):
    """Orden de caché de vértices; devuelve caras y el orden de vértices de primera aparición."""
    a = np.ascontiguousarray(f.reshape(-1), dtype=np.uint32); o = np.zeros_like(a)
    mo.optimize_vertex_cache(o, a, vertex_count=nv)
    _, i = np.unique(o, return_index=True)
    orden = o[np.sort(i)]
    r = np.full(nv, -1, np.int64); r[orden] = np.arange(len(orden))
    return r[o].reshape(-1, 3), orden, r
