"""Parte de arriba de la prenda: un top corto ajustado sobre el tronco sin brazos."""
import re, numpy as np, open3d as o3d
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix
import piel as K, malla as G
T = o3d.core.Tensor
BRAZO = r'[Aa]rm|hand|Palm|wrist|elbow|Radial|Cubital|cubital|Olecran|carpal|digits|Deltoid|bicipital'
brazos = lambda nom: [i for i, x in enumerate(nom) if re.search(BRAZO, x)]


def tapa(p):
    """Distancia aproximada, en metros, hacia adentro del borde del top (negativa fuera)."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; el = lambda cx, cz, rx, rz: (np.sqrt(((x - cx) / rx) ** 2 + (np.minimum(z - cz, 0 if cx == 0 else 9) / rz) ** 2) - 1) * min(rx, rz)
    fr = np.clip((-y + .02) / .05, 0, 1); escote = el(0, 1.462, .066, .118) * fr + el(0, 1.462, .062, .085) * (1 - fr); sisa = np.where(z > 1.21, el(.176, 1.392, .076, .102) * fr + el(.176, 1.392, .082, .112) * (1 - fr), .05)
    return np.minimum(np.minimum(np.minimum(z - 1.186, 1.52 - z), escote), sisa)


def superior(v, f, reg, nom, h=.0032):
    """Superficie de la tela, su normal y la función que dice qué piel cubre."""
    f = f[~np.isin(reg, brazos(nom))]; f = f[v[f][:, :, 2].min(1) > .9]; f = f[v[f][:, :, 2].max(1) < 1.60]; v, f = G.compactar(v, f)
    for l in K.lazos(f)[0]:
        if len(l) > 2: v, f, _ = K.tapar(v, f, l)
    gx, gy, gz = np.arange(-.20, .2001, h), np.arange(-.20, .16, h), np.arange(1.15, 1.54, h); X = np.stack(np.meshgrid(gx, gy, gz, indexing='ij'), -1)
    sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(T(v.astype('f4')), T(f.astype('u4'))); d = sc.compute_signed_distance(T(X.astype('f4')), nsamples=5).numpy()
    # la tela salta el surco del centro y sigue el cuerpo en lo demás
    d = np.minimum(gaussian_filter(d, 3.4) - .0005, gaussian_filter(d, .9)); d = gaussian_filter(d, 1.)
    cv, cf, _, _ = marching_cubes(d - .0024, 0, spacing=(h,) * 3); cv = cv + [gx[0], gy[0], gz[0]]; cf = cf.astype(np.int64); cf = cf[:, ::-1] if G.volumen(cv, cf) < 0 else cf
    cv = K.relajar(cv, cf, np.ones(len(cv)), 10, .39); cv, cf = G.recortar(cv, cf, tapa(cv)); cv, cf = G.compactar(cv, cf); n, l = G.islas(len(cv), cf); cf = cf[l[cf[:, 0]] == np.argmax(np.bincount(l))]; cv, cf = G.compactar(cv, cf)
    # el corte deja dientes de medio milímetro: el borde se alisa a lo largo
    b = np.array(K.dirigidas(cf, set(np.unique(K.bordes(cf)).tolist()))); s = dict(b.tolist()); p = {y: x for x, y in s.items()}; u = np.array([x for x in s if x in p])
    for _ in range(60): cv[u] = .5 * cv[u] + .25 * cv[[s[x] for x in u]] + .25 * cv[[p[x] for x in u]]
    cv = K.relajar(cv, cf, np.where(np.isin(np.arange(len(cv)), u), 0, np.clip(1 - tapa(cv) / .014, 0, 1)), 30, .5); e = np.concatenate([cf[:, [0, 1]], cf[:, [1, 2]], cf[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(cv),) * 2).tocsr()
    def normal():
        x = G.normales(cv, cf)
        for _ in range(14): x = x + A @ x; x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
        return x
    # ribete: la tela engorda junto al borde y dobla hacia adentro
    nn = normal(); cv = cv + nn * (.0008 * np.clip(1 - tapa(cv) / .011, 0, 1) ** .5)[:, None]; nn = normal(); w = np.unique(b); r = np.full(len(cv), -1); r[w] = np.arange(len(w)) + len(cv)
    cf = np.concatenate([cf, np.stack([b[:, 1], b[:, 0], r[b[:, 0]]], 1), np.stack([b[:, 1], r[b[:, 0]], r[b[:, 1]]], 1)]); cv = np.concatenate([cv, cv[w] - nn[w] * .0042]); print('top', len(cf), cv.min(0).round(3), cv.max(0).round(3)); return cv, cf, np.concatenate([nn, nn[w]]), tapa
