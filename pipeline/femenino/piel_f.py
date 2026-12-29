"""Piel femenina: lleva la piel terminada al cuerpo femenino, añade la mama y ablanda el relieve muscular."""
import os, re, numpy as np, open3d as o3d
import malla as G, molde as M, campo as C
from scipy.sparse import coo_matrix
BASE = os.path.expanduser('~/human-geo/d/'); D = M.SAL + 'd/'; suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
Z = dict(np.load(BASE + 'piel_densa.npz')); P = np.load(M.SAL + 'piel_campo.npz'); mo = np.load(M.SAL + 'molde.npz'); f = Z['f']; v0 = Z['v']; medio = v0[:, 0] == 0; nom = [str(x) for x in Z['nom']]
i, b, _ = C.cercano(mo['v'], mo['f'], v0); B = (mo['bulto'][mo['f'][i]] * b[..., None]).sum(1); v = P['v'].copy(); v[medio, 0] = 0; B[medio, 0] = 0
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v),) * 2).tocsr(); A.data[:] = 1; s = np.asarray(A.sum(1)).ravel(); s = np.maximum(s, 1)[:, None]
media = lambda x: (A @ x) / s
B = B + 0
for _ in range(60): B = media(B)
B[medio, 0] = 0
# el tronco y los muslos pierden el dibujo de los músculos; cara, manos y pies conservan todo su detalle
z, x = v0[:, 2], np.abs(v0[:, 0]); mano = suave(.92, .86, z) * (x > .19); peso = suave(1.50, 1.40, z) * suave(.09, .16, z) * (1 - mano); rx = np.zeros(len(v)); o = np.isin(Z['reg'], [k for k, n in enumerate(nom) if re.search('auric|nuch|cervical', n, re.I)]); rx[np.unique(f[o])] = 1
peso = np.minimum(peso, 1 - .7 * rx)[:, None]; bo = np.bincount(np.concatenate([f[:, 0], f[:, 1], f[:, 2]]), minlength=len(v)); espejo = v * [-1, 1, 1]
for _ in range(700):
    y = media(v); y[medio, 0] = 0; m = y[medio]; y[medio] = m; v = v + .5 * peso * (y - v)
rodilla = 1 - np.exp(-((z - .47) / .06) ** 2)
v = v + (P['v'] - v) * (.20 + .25 * (1 - rodilla))[:, None] * suave(1.2, .9, z)[:, None] * (peso > 0); v[medio, 0] = 0
v = v + B
# rostro: solo la piel, y poco, para no asomar lo que hay debajo
a = np.stack([np.abs(v0[:, 0]), v0[:, 1], v0[:, 2]], 1); sg = np.sign(v0[:, 0]); bola = lambda c, r: np.exp(-(((a - c) / r) ** 2).sum(1))
v[:, 0] -= sg * a[:, 0] * .13 * bola([0, -.100, 1.556], [.026, .03, .016]); v[:, 2] += .0016 * bola([0, -.110, 1.553], [.014, .02, .010]); v[:, 1] += .0012 * bola([0, -.112, 1.556], [.014, .02, .012])
v[:, 2] += .0024 * bola([.0275, -.078, 1.5305], [.010, .03, .009]); v[:, 1] -= .0016 * bola([.043, -.066, 1.553], [.017, .04, .016]); v[:, 1] -= .0010 * bola([0, -.092, 1.5335], [.018, .03, .0085])
n = G.normales(v, f); n[medio, 0] = 0; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
bv = P['base_v'] + mo['bulto']; bv[Z['base_v'][:, 0] == 0, 0] = 0
Z.update(v=v, n=n, base_v=bv, ojo=P['ojo'], vena=Z['vena'] * .5); np.savez(D + 'piel_densa.npz', **Z); print('piel', len(v), v.min(0).round(3), v.max(0).round(3))
