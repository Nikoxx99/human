"""Piel continua a partir de las regiones del atlas: suelda, subdivide y conserva solo la mitad izquierda."""
import re, sys, pickle, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import seleccion as S, malla as G


def bordes(f):
    e, fe, c = G.aristas(f)
    return e[c == 1]


def lazos(f):
    e = bordes(f); n = int(f.max()) + 1
    c, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    out = {}
    for x in np.unique(e): out.setdefault(l[x], []).append(x)
    return list(out.values()), e


def base():
    V, F, M, J = S.cargar()
    v, f, pz, reg, nom, k = [], [], [], [], [], 0
    for o in J:
        if o['cols'][0][0] != '9' or not o['name'].endswith('.l') or re.search('Hair|Eyelash|Nail|Perionyx', o['name']): continue
        a, b, _ = G.soldar(V[o['v0']:o['v0'] + o['vn']], F[o['f0']:o['f0'] + o['fn']], 1e-6)
        v.append(a); f.append(b + k); pz.append(np.full(len(a), len(nom))); reg.append(np.full(len(b), len(nom))); nom.append(o['name'][:-2]); k += len(a)
    v, f, pz, reg = map(np.concatenate, (v, f, pz, reg))
    return v, f, pz, reg, nom



def relajar(v, f, peso, it, lam=.5):
    """Suavizado uniforme (Taubin) ponderado por vértice."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2).tocsr(); A.data[:] = 1
    s = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    for k in range(it): v = v + (lam if k % 2 == 0 else -lam * .9)* peso[:, None] * ((A @ v) / s - v) if lam > .4 else v + lam * peso[:, None] * ((A @ v) / s - v)
    return v


def difundir(A, s, x, it):
    for _ in range(it): x = .5 * x + .5 * (A @ x) / s
    return x


def tapar(v, f, l, nom=None):
    """Cierra un lazo pequeño con un abanico."""
    b = bordes(f); s = set(l); c = len(v); v = np.concatenate([v, v[l].mean(0)[None]])
    F = [[a, b_, c] for a, b_ in dirigidas(f, s)]
    return v, np.concatenate([f, np.array(F)[:, [1, 0, 2]]]), len(F)


def dirigidas(f, s):
    d = {}
    for a, b, c in f:
        for x, y in ((a, b), (b, c), (c, a)):
            if x in s and y in s: d[(x, y)] = d.get((x, y), 0) + 1
    return [k for k in d if (k[1], k[0]) not in d]


def tunel(v, f, l, dirs):
    """Prolonga un borde hacia adentro: grosor de párpado, cavidad de la nariz."""
    s = set(l); D = dirigidas(f, s); l = list(l); F = []; prev = {x: x for x in l}
    for d in dirs:
        base = len(v); idx = {x: base + i for i, x in enumerate(l)}
        cen = v[[prev[x] for x in l]].mean(0)
        nu = np.array([v[prev[x]] + d(v[prev[x]], cen) for x in l]); v = np.concatenate([v, nu])
        for a, b in D: F += [[prev[b], prev[a], idx[a]], [prev[b], idx[a], idx[b]]]
        prev = idx
    return v, np.concatenate([f, np.array(F)]), len(F)


def preparar():
    """Malla base simétrica, cerrada y con región por cara."""
    v, f, pz, reg, nom = base()
    f_ = np.concatenate([f, reg[:, None]], 1)
    v, f_ = coser(v, f_, pz, (3e-4, 6e-4, 1e-3, 1.6e-3, 2.4e-3))
    dig = np.array(['igit' in n for n in nom])
    # los dedos y la palma no casan en el atlas: segunda pasada con más tolerancia, solo entre esos dos grupos
    v, f_ = coser(v, f_, np.where(dig[pz], 1, 0), (4e-3, 7e-3, 1.1e-2))
    return v, empalmar(v, f_, dig), pz, nom


def coser(v, f_, pieza, pasos):
    """Une bordes abiertos de piezas vecinas con tolerancia creciente; nunca dos puntos de la misma pieza."""
    reg = f_[:, 3]; f = f_[:, :3]
    for tol in pasos:
        b = np.unique(bordes(f))
        if len(b) == 0: break
        pr = cKDTree(v[b]).query_pairs(tol, output_type='ndarray')
        if len(pr) == 0: continue
        i, j = b[pr[:, 0]], b[pr[:, 1]]; k = pieza[i] != pieza[j]; i, j = i[k], j[k]
        o = np.argsort(np.linalg.norm(v[i] - v[j], axis=1)); par = np.arange(len(v))
        def raiz(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        R = {int(x): {int(pieza[x])} for x in b}
        for a, c in zip(i[o], j[o]):
            ra, rc = raiz(a), raiz(c)
            if ra == rc or R[ra] & R[rc]: continue
            par[rc] = ra; R[ra] |= R[rc]
        r = np.array([raiz(x) for x in range(len(v))]); n = np.bincount(r, minlength=len(v))
        s = np.stack([np.bincount(r, v[:, q], len(v)) for q in range(3)], 1)
        v = np.where(n[:, None] > 0, s / np.maximum(n, 1)[:, None], v)
        f = r[f]; k = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0]); f, reg = f[k], reg[k]
    return v, np.concatenate([f, reg[:, None]], 1)


def empalmar(v, f_, grupo):
    """Donde un borde fino se une a uno grueso, parte las caras gruesas para que usen todos los puntos del fino."""
    f = f_[:, :3]; e, fe, c = G.aristas(f); ab = np.where(c == 1)[0]; cara = {}
    for i, j in zip(*np.where(np.isin(fe, ab))): cara[int(fe[i, j])] = (int(i), int(j))
    fino, grueso = {}, []
    for x in ab:
        i, j = cara[int(x)]; a, b = int(f[i, j]), int(f[i, (j + 1) % 3])
        if grupo[f_[i, 3]]: fino[b] = (a, i)  # se recorre al revés que la cara vecina
        else: grueso.append((a, b, i, j))
    quitar, nuevas = [], []
    for a, b, i, j in grueso:
        ch = [a]
        while ch[-1] != b and ch[-1] in fino and len(ch) < 9: ch.append(fino[ch[-1]][0])
        if ch[-1] != b or len(ch) < 3: continue
        o = int(f[i, (j + 2) % 3]); quitar.append(i); nuevas += [[x, y, o, f_[i, 3]] for x, y in zip(ch, ch[1:])]
    print('empalmes', len(quitar), '->', len(nuevas))
    return np.concatenate([np.delete(f_, quitar, 0), np.array(nuevas, np.int64).reshape(-1, 4)])
