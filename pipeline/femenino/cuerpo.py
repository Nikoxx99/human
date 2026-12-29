"""Lleva cada pieza del atlas al cuerpo femenino y retira las que no tiene. Deja en la carpeta femenina los mismos intermedios que usa el empaquetado."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = os.environ['OMP_NUM_THREADS'] = '1'
import pickle, re, sys, time, numpy as np
from multiprocessing import Pool
import malla as G, molde as M, campo as C
BASE = os.path.expanduser('~/human-geo/d/'); D = M.SAL + 'd/'; os.makedirs(D, exist_ok=True)
FUERA = re.compile(r'penis|Prostat|Testis|Epididymis|Seminal|Ductus deferens|testicular|Bulbo-urethral|Ejaculat|Scrot|Spermatic|cremaster|Prostatic|Urethra$', re.I)


def abrir():
    k = pickle.load(open(M.SAL + 'campo.pkl', 'rb')); c = C.Campo.__new__(C.Campo); c.c, c.w, c.a = k['c'], k['w'], k['a']; return c


def una(p): return ca(p)
def en_partes(pool, p, n=6000): return np.concatenate(pool.map(una, [p[i:i + n] for i in range(0, len(p), n)], chunksize=1)) if len(p) else p


ca = abrir()
if __name__ == '__main__':
    t0 = time.time(); R = pickle.load(open(BASE + 'geom.pkl', 'rb')); fuera = [r['name'] for r in R if FUERA.search(r['name'])]; print('sin', fuera); R = [r for r in R if r['name'] not in fuera]
    Z = dict(np.load(BASE + 'piel_densa.npz')); rk = dict(np.load(BASE + 'rinones.npz')); P = [r['v'].astype(float) for r in R]; tg = [r['v'] + 2e-4 * r['t'].astype(float) for r in R]; W = [Z['v'], Z['base_v'], Z['ojo'], rk['l_v'], rk['r_v']]
    todo = P + tg + W; corte = np.cumsum([len(x) for x in todo])[:-1]
    with Pool(14) as pool: Y = np.split(en_partes(pool, np.concatenate(todo)), corte)
    n = len(R); print('puntos', corte[-1], round(time.time() - t0, 1), 's')
    for i, r in enumerate(R):
        nn = G.normales(Y[i], r['f0'].astype(np.int64)); t = Y[n + i] - Y[i]; sin = np.linalg.norm(nn, axis=1) < .5; nn[sin] = r['n'][sin]
        # las costuras y los bordes abiertos conservan la inclinación que tenían respecto de la cara
        r['v'], r['n'], r['t'] = Y[i].astype('f4'), nn.astype('f4'), M.unid(t).astype('f4')
    pickle.dump(R, open(D + 'geom_campo.pkl', 'wb')); Zv = Y[2 * n:]; np.savez(D + 'rinones.npz', l_v=Zv[3], r_v=Zv[4], **{k: v for k, v in rk.items() if not k.endswith('_v')})
    np.savez(M.SAL + 'piel_campo.npz', v=Zv[0], base_v=Zv[1], ojo=Zv[2]); print('piezas', n, round(time.time() - t0, 1), 's')
