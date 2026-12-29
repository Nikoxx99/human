"""Diferencia entre el cuerpo masculino y el femenino, llevada a la postura y a las medidas del atlas: un desplazamiento por vértice de la piel."""
import os, pickle, sys, numpy as np, open3d as o3d
from scipy.spatial import cKDTree
import mh, malla as G, seleccion as S
T = o3d.core.Tensor; unid = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)
SAL = os.path.expanduser('~/human-geo/f/')
ESP = np.array([-1., 1, 1])


def articulaciones(N):
    """Centros articulares del atlas, lado izquierdo."""
    p = lambda n: N[n]['v'].astype(float); J = {}
    h = p('Humerus.l'); J['hombro'] = h[h[:, 2] > h[:, 2].max() - .03].mean(0); J['codo'] = h[h[:, 2] < h[:, 2].min() + .018].mean(0)
    r = np.concatenate([p('Radius.l'), p('Ulna.l')]); J['muneca'] = r[r[:, 2] < r[:, 2].min() + .012].mean(0)
    f = p('Femur.l'); m = (f[:, 2] > f[:, 2].max() - .045) & (f[:, 0] < .085); J['cadera'] = (f[m].min(0) + f[m].max(0)) / 2; J['rodilla'] = f[f[:, 2] < f[:, 2].min() + .03].mean(0)
    J['tobillo'] = p('Talus.l').mean(0); return J


def rot(a, b):
    a, b = unid(a), unid(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


GRUPO = [('cabeza', r'head jaw eye oculi levator orbic oris risor special temporalis tongue'), ('cuello', 'neck'), ('clav', 'clavicle shoulder'), ('brazo', 'upperarm'), ('ante', 'lowerarm'),
         ('mano', 'wrist metacarpal finger'), ('muslo', 'upperleg'), ('pierna', 'lowerleg'), ('pie', 'foot toe'), ('tronco', '')]


def posar(w, j, W, J, z):
    """Lleva una forma de MakeHuman a las articulaciones J. `z`: pares (altura en la forma, altura en el atlas) para el tronco."""
    n = len(w); e = z['escala']; P = np.zeros((n, 3)); A = np.zeros(n)
    k0, k1 = np.array(z['tronco'])[:, 0], np.array(z['tronco'])[:, 1]
    def tronco(x):
        y = x * e; y[:, 2] = np.interp(x[:, 2], k0, k1, left=None, right=None); a = x[:, 2] > k0[-1]; y[a, 2] = k1[-1] + (x[a, 2] - k0[-1]) * e; b = x[:, 2] < k0[0]; y[b, 2] = k1[0] + (x[b, 2] - k0[0]) * e; y[:, 1] += z['dy']; return y
    # la cabeza se ajusta por ojos, boca y coronilla
    o, oo, bb = j['l-eye'], z['ojo'], z['boca']; k = np.array([oo[0] / o[0], e, 0]); ab, ar = (oo[2] - bb[2]) / (o[2] - z['labio']), (z['alto'] - oo[2]) / (z['cima'] - o[2])
    def cabeza(x): d = x - o; q = d * k; q[:, 2] = d[:, 2] * np.where(d[:, 2] > 0, ar, ab); return q + oo * [1, 1, 1] - [o[0] * 0, 0, 0]
    def hueso(a, b_, a1, b1, x, sx, radial):
        u, u1 = b_ - a, b1 - a1; M = rot(u, u1); d = x - a; ax = unid(u); t = d @ ax; r = d - t[:, None] * ax
        return a1 + (t / np.linalg.norm(u) * np.linalg.norm(u1))[:, None] * unid(u1) + (r @ M.T) * radial
    for b_, (i, p) in W.items():
        g = next(g for g, r in GRUPO if r == '' or any(b_.lower().startswith(q) for q in r.split())); d = b_.endswith('.R'); x = w[i] * (ESP if d else 1); jj = {k[2:]: v for k, v in j.items() if k.startswith('l-')}
        if g in ('tronco',): y = tronco(x)
        elif g == 'cabeza': y = cabeza(x)
        elif g == 'cuello':
            t = {'neck01': .15, 'neck02': .45, 'neck03': .8}[b_.lower()]; y = tronco(x) * (1 - t) + cabeza(x) * t
        elif g == 'clav':
            y = tronco(x); h = tronco(jj['shoulder'][None])[0]; y = y + (J['hombro'] - h) * np.clip(y[:, :1] / max(h[0], .01), 0, 1.15)
        elif g == 'brazo': y = hueso(jj['shoulder'], jj['elbow'], J['hombro'], J['codo'], x, 0, e)
        elif g == 'ante': y = hueso(jj['elbow'], jj['hand'], J['codo'], J['muneca'], x, 0, e)
        elif g == 'mano': y = hueso(jj['elbow'], jj['hand'], J['codo'], J['muneca'], x, 0, e)
        elif g == 'muslo': y = hueso(jj['upper-leg'], jj['knee'], J['cadera'], J['rodilla'], x, 0, e)
        elif g == 'pierna': y = hueso(jj['knee'], jj['ankle'], J['rodilla'], J['tobillo'], x, 0, e)
        else: a = J['tobillo']; y = (x - jj['ankle']) * e + a
        P[i] += p[:, None] * (y * (ESP if d else 1)); A[i] += p
    P[A > 0] /= A[A > 0][:, None]; return P


def femeninas(J):
    """Centros articulares femeninos a igual estatura: hombros más estrechos, caderas algo más separadas, rodillas y pies más juntos."""
    K = {k: v.copy() for k, v in J.items()}; d = J['hombro'][0] * -.098
    for k, f in (('hombro', 1.), ('codo', 1.02), ('muneca', .86)): K[k][0] += d * f
    K['hombro'][2] -= .004; K['cadera'][0] *= 1.03; K['rodilla'][0] *= 1.0
    return K


if __name__ == '__main__':
    f, (m, jm), (w, jw), cu = mh.cargar(); W = mh.pesos(len(m)); u = np.unique(f); r = np.full(len(m), -1); r[u] = np.arange(len(u)); f = r[f]
    N = {x['name']: x for x in pickle.load(open(S.D + 'geom.pkl', 'rb'))}; J = articulaciones(N); K = femeninas(J); print({k: (v.round(3).tolist(), K[k].round(3).tolist()) for k, v in J.items()})
    Z = np.load(S.D + 'piel_densa.npz'); v = Z['base_v']; g = Z['base_f']; alto = v[:, 2].max()
    ojo, boca = np.array([.0305, -.0644, 1.5907]), np.array([0, -.075, 1.5322])
    cruz = v[(np.abs(v[:, 0]) < .03) & (np.abs(v[:, 2] - 1.0) < .01)][:, 1].mean()
    def plan(x, j, H, labio):
        b = x[u]; h = np.ptp(b[:, 2]); c = b[(np.abs(b[:, 0]) < .03) & (np.abs(b[:, 2] / h - 1.0 / alto) < .01)][:, 1].mean(); e = alto / h
        return dict(escala=e, labio=labio, cima=b[:, 2].max(), alto=alto, dy=cruz - c * e, ojo=ojo, boca=boca, tronco=[(j['l-knee'][2], H['rodilla'][2]), (j['l-upper-leg'][2], H['cadera'][2]), (j['l-shoulder'][2], H['hombro'][2]), (j['neck'][2], 1.452)])
    qm, qf = (posar(x, j, W, H, plan(x, j, H, l))[u] for x, j, H, l in ((m, jm, J, 1.5685), (w, jw, K, 1.4373)))
    np.savez(SAL + 'molde0.npz', qm=qm, qf=qf, f=f)
