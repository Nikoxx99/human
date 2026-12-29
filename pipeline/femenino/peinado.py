"""Cabello recogido en un moño bajo: guías que siguen el cráneo hasta la nuca y una madeja enrollada."""
import numpy as np
from scipy.spatial import cKDTree
K = 8; unid = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)
# nacimiento del cabello: por delante, un límite en y para cada altura; por detrás, una altura para cada y
LINEA = [1.575, 1.595, 1.612, 1.626, 1.638, 1.646, 1.652], [-.020, -.029, -.041, -.055, -.071, -.086, -.2]; NUCA = [-.02, .010, .030, .05, .08], [1.604, 1.600, 1.566, 1.550, 1.548]
CENTRO, NUDO = np.array([0, .018, 1.612]), np.array([0, .112, 1.594])


def raices(sv, sn, sf, oreja, rng):
    """Puntos del cuero cabelludo con un borde irregular, como nace el pelo."""
    f = sf[(sv[sf[:, 0], 2] > 1.54) & ~oreja]; a = np.linalg.norm(np.cross(sv[f[:, 1]] - sv[f[:, 0]], sv[f[:, 2]] - sv[f[:, 0]]), axis=1); i = rng.choice(len(f), 90000, p=a / a.sum()); u = rng.random((len(i), 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; b = np.c_[1 - u.sum(1), u][..., None]
    p, n = (sv[f[i]] * b).sum(1), unid((sn[f[i]] * b).sum(1)); d = np.minimum(p[:, 1] - np.interp(p[:, 2], *LINEA), p[:, 2] - np.interp(p[:, 1], *NUCA)); k = d > rng.normal(.0005, .0022, len(p)); return p[k], n[k]


def recogido(p, n, pv, rng):
    """Raíces y normales del cuero cabelludo → guías (n×8×3) y tinte del cuero por vértice de la piel."""
    a = cKDTree(p); k = []; libre = np.ones(len(p), bool)
    for i in rng.permutation(len(p)):
        if libre[i]: k.append(i); libre[a.query_ball_point(p[i], .0013 if p[i, 1] < -.02 else .0019)] = False
    p, n = p[k], n[k]; R = np.linalg.norm(p - CENTRO, axis=1); D = (p - CENTRO) / R[:, None]; t = cKDTree(D)
    def radio(d):
        e, j = t.query(d, k=12); w = np.exp(-(e / (e[..., 3:4] + .02)) ** 2); return (R[j] * w).sum(-1) / w.sum(-1)
    capa = rng.random(len(p)); z = unid(NUDO - CENTRO); lar = np.arccos(np.clip(D @ z, -1, 1)); s = np.linspace(0, 1, K)
    # se peina hacia atrás: el rumbo pasa por encima de la oreja antes de bajar al moño
    arriba = np.clip(1 - np.abs(D[:, 1] + .1) / .9, 0, 1) * np.clip(np.abs(D[:, 0]) * 1.4, 0, 1) * .22; P = []
    q = unid(z + np.c_[rng.normal(0, .05, len(p)) + .08 * np.sign(D[:, 0]) * np.clip(lar - .4, 0, 1), np.zeros(len(p)), rng.normal(0, .05, len(p))])
    for u in s:
        w = u ** 1.05; g = np.arccos(np.clip((D * q).sum(1), -1, 1)); g = np.maximum(g, 1e-3); d = (np.sin((1 - w) * g) / np.sin(g))[:, None] * D + (np.sin(w * g) / np.sin(g))[:, None] * q
        d[:, 2] += arriba * np.sin(np.pi * w) ** 1.0; d = unid(d); r = radio(d); alto = (.0014 + .0062 * capa ** 1.4 + .0030 * np.clip(d[:, 2], 0, 1)) * np.clip(np.sin(np.pi * min(u * .62 + .02, 1)), 0, 1); P.append(CENTRO + d * (np.where(u == 0, R - .0008, np.maximum(r, 0) + alto))[:, None])
    P = np.stack(P, 1); P[:, 1:-1] = P[:, 1:-1] * .5 + .25 * (P[:, :-2] + P[:, 2:]) + unid(P[:, 1:-1] - CENTRO) * .0006
    P[:, -1] = NUDO + [0, .010, -.002] + rng.normal(0, .0045, (len(p), 3)); P[:, -2] = P[:, -2] * .6 + .4 * (.5 * (P[:, -1] + P[:, -3]) + unid(P[:, -2] - CENTRO) * .004)
    # moño: una cuerda gruesa que da vueltas sobre sí misma
    m = 1900; e = unid(np.array([0, 1., -.22])); u = np.array([1., 0, 0]); v = np.cross(e, u); f0 = rng.uniform(0, 2 * np.pi, m); g0 = rng.uniform(0, 2 * np.pi, m); b = .0135 * (.80 + .25 * rng.random(m)); f = f0[:, None] + s[None] * rng.uniform(1.6, 2.4, m)[:, None]; g = g0[:, None] + 1.15 * (f - f0[:, None])
    may = .0165 + .0012 * np.sin(f * 2 + 1); x = (may + b[:, None] * np.cos(g))[..., None] * (np.cos(f)[..., None] * u + np.sin(f)[..., None] * v * .94) + (b[:, None] * np.sin(g) * 1.05)[..., None] * e; M = NUDO + e * .0115 + x
    # pelitos sueltos de la nuca y las sienes
    c = np.where((p[:, 2] < 1.572) | (p[:, 1] < -.030) & (p[:, 2] < 1.64))[0]; c = rng.choice(c, min(70, len(c)), False); L = rng.uniform(.012, .030, len(c)); d = unid(P[c, 1] - P[c, 0] + n[c] * .006 + rng.normal(0, .0022, (len(c), 3))); ca = rng.normal(0, .35, (len(c), 3)) + [0, 0, -.5]
    F = p[c][:, None] + d[:, None] * (s * L[:, None])[..., None] + ca[:, None] * ((s ** 2) * L[:, None] * .55)[..., None]
    e_ = cKDTree(p).query(pv, k=4)[0].mean(1); return np.concatenate([P, M, F]), np.clip((.0075 - e_) / .0060, 0, 1) * .92
