"""Campo que lleva cualquier punto del atlas masculino a su lugar en el femenino. Se ajusta en la piel, los huesos largos y la pelvis, y se interpola en lo demás."""
import pickle, sys, numpy as np, open3d as o3d
from multiprocessing import Pool
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu, factorized
from scipy.spatial import cKDTree
import malla as G, piel as K, seleccion as S, molde as M
T = o3d.core.Tensor; unid = M.unid; ESP = M.ESP
suave = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def laplace(n, f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1; return diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def difundir(A, x, n):
    for _ in range(n): x = .5 * x + .5 * (A @ x)
    return x


def cercano(v, f, p, n=None):
    """Punto más cercano y sus coordenadas baricéntricas."""
    sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(T(v.astype('f4')), T(f.astype('u4'))); r = sc.compute_closest_points(T(p.astype('f4')))
    i = r['primitive_ids'].numpy().astype(np.int64); uv = r['primitive_uvs'].numpy(); b = np.stack([1 - uv.sum(1), uv[:, 0], uv[:, 1]], 1); return i, b, r['primitive_normals'].numpy()


def registrar(q, f, v, nv, sirve):
    """Acomoda la forma de referencia sobre la piel del atlas, de lo general a lo fino."""
    q = q.copy(); n = G.normales(q, f)
    for sig, it in ((.10, 6), (.06, 6), (.035, 6), (.02, 6), (.012, 4)):
        for _ in range(it):
            tr = cKDTree(np.concatenate([v[sirve], nv[sirve] * .06], 1)); d, j = tr.query(np.concatenate([q, n * .06], 1)); r = v[sirve][j] - q; w = np.clip(1 - np.linalg.norm(r, axis=1) / .09, 0, 1) * ((nv[sirve][j] * n).sum(1) > .5)
            c = q[::3]; k = cKDTree(c); dd, jj = k.query(q, k=48); g = np.exp(-(dd / sig) ** 2) * w[::3][jj] + 1e-9; q = q + .8 * (g[..., None] * r[::3][jj]).sum(1) / (g.sum(1, keepdims=True) + .4); n = G.normales(q, f)
    return q


def sin_pecho(q, f, zona, A):
    """Superficie del tórax sin el volumen de la mama: relleno liso de la zona a partir de lo que la rodea."""
    L = diags(np.ones(len(q))) - A; L2 = (L.T @ L).tocsr(); r = q.copy(); r[zona] = splu(L2[zona][:, zona].tocsc()).solve(-(L2[zona][:, ~zona] @ q[~zona])); return r


def pelvis(p):
    """Proporciones de la pelvis femenina: más ancha y baja, estrecho inferior y arco púbico abiertos, sacro corto y menos curvo."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; s = np.sign(p[:, 0]); q = p.copy()
    ancho = np.interp(z, [.80, .84, .865, .90, .96, 1.01], [1.03, 1.03, 1.03, 1.06, 1.055, 1.05]); xx = x * ancho
    bajo = suave(.872, .806, z); medio = suave(.0, .035, x)
    xx = xx + .0095 * bajo * medio                       # tuberosidades y ramas hacia afuera
    q[:, 2] = np.where(z > .862, .862 + (z - .862) * .955, .862 + (z - .862) * .94)
    sac = suave(.02, .06, y) * suave(.055, .03, x); q[:, 1] = y + .006 * sac * suave(.95, .87, z) - .002 * suave(-.02, -.05, y)
    q[:, 0] = s * xx; return q


class Campo:
    """Suma de núcleos r con simetría exacta respecto del plano medio."""
    def __init__(s, c, d, lam):
        s.c = c; n = len(c); R = s.nucleo(c, c), s.nucleo(c, c * ESP); P = np.c_[np.ones(n), c]; s.w = np.zeros((n, 3)); s.a = np.zeros((4, 3))
        for k in range(3):
            A = R[0] - R[1] if k == 0 else R[0] + R[1]; Q = P[:, [1]] if k == 0 else P[:, [0, 2, 3]]; m = Q.shape[1]
            B = np.block([[A - np.diag(lam), Q], [Q.T, np.zeros((m, m))]]); x = np.linalg.solve(B, np.r_[d[:, k], np.zeros(m)]); s.w[:, k] = x[:n]; s.a[[1] if k == 0 else [0, 2, 3], k] = x[n:]
    @staticmethod
    def nucleo(a, b): return np.sqrt(np.maximum((a * a).sum(1)[:, None] + (b * b).sum(1)[None] - 2 * a @ b.T, 0))
    def tramo(s, p):
        a, b = s.nucleo(p, s.c), s.nucleo(p, s.c * ESP); y = (a + b) @ s.w; y[:, 0] = (a - b) @ s.w[:, 0]; return y + np.c_[np.ones(len(p)), p] @ s.a
    def __call__(s, p):
        p = np.asarray(p, float); return np.concatenate([p[i:i + 6000] + s.tramo(p[i:i + 6000]) for i in range(0, len(p), 6000)]) if len(p) else p


def raleo(p, r):
    """Subconjunto con separación mínima r (escalar o por punto)."""
    r = np.broadcast_to(r, len(p)); t = cKDTree(p); libre = np.ones(len(p), bool); k = []
    for i in np.random.default_rng(1).permutation(len(p)):
        if libre[i]: k.append(i); libre[t.query_ball_point(p[i], r[i])] = False
    return np.array(k)


if __name__ == '__main__':
    z0 = np.load(M.SAL + 'molde0.npz'); qm, qf, f = z0['qm'], z0['qf'], z0['f']
    Z = np.load(S.D + 'piel_densa.npz'); v, g, reg = Z['base_v'], Z['base_f'], Z['base_r']; nom = [str(x) for x in Z['nom']]; nv = G.normales(v, g)
    R = {x['name']: x for x in pickle.load(open(S.D + 'geom.pkl', 'rb'))}; J = M.articulaciones(R); H = M.femeninas(J); ojo, boca = np.array([.0305, -.0644, 1.5907]), np.array([0, -.08, 1.5322])
    es = lambda r: np.isin(reg % len(nom), [i for i, x in enumerate(nom) if __import__('re').search(r, x)])
    def verts(r): q = np.zeros(len(v), bool); q[np.unique(g[es(r)])] = True; return q
    uro = verts('Urogenital|Anal'); mano = (np.abs(v[:, 0]) > .2) & (v[:, 2] < .885); pie = v[:, 2] < .075
    qr = registrar(qm, f, v, nv, ~uro & ~mano)
    A = laplace(len(qf), f); x, y, zz = np.abs(qf[:, 0]), qf[:, 1], qf[:, 2]; nf = G.normales(qf, f)
    zona = ((x - .078) / .068) ** 2 + ((zz - 1.255) / .082) ** 2 < 1; zona &= (y < -.02) & (nf[:, 1] < .35) & (x > .008)
    qp = sin_pecho(qf, f, zona, A)
    i, b, nn = cercano(qr, f, v); bar = lambda a: (a[f[i]] * b[..., None]).sum(1); D = bar(qp) - bar(qm)
    # parte de los rasgos propios del modelo masculino se cede a la forma femenina
    ind = v - bar(qm); LA = laplace(len(v), g); suelto = ~uro & ~mano; ind[~suelto] = 0; ind = difundir(LA, ind, 30); cede = np.interp(v[:, 2], [.1, .5, .85, 1.0, 1.44, 1.5, 1.53], [.2, .45, .6, .8, .8, .45, 0.]); D = D - cede[:, None] * ind
    Dv = np.linalg.norm(bar(qr) - v, axis=1); print('ajuste mm', (np.percentile(Dv[~uro & ~mano], [50, 90, 99]) * 1000).round(1))
    # la postura es la del atlas: del tronco y las piernas solo queda el cambio de forma
    usado = np.zeros(len(v), bool); usado[np.unique(g)] = True; brazo = suave(.13, .175, np.abs(v[:, 0])) * suave(.84, .90, v[:, 2]); tr = (1 - brazo) * suave(1.53, 1.44, v[:, 2])
    zc = np.arange(.0, 1.6, .02); cy = np.array([np.average(D[:, 1], weights=(usado * tr + 1e-9) * np.exp(-((v[:, 2] - a) / .03) ** 2)) for a in zc]); D[:, 1] -= .85 * np.interp(v[:, 2], zc, cy) * tr; D[:, 2] *= 1 - .7 * tr
    # manos y pies: misma postura, más pequeños y finos
    Sx = np.sign(v[:, 0:1]) * [1, 0, 0] + [0, 1, 1]; p = v * Sx; hc = J['muneca']
    m1 = suave(.90, .86, v[:, 2]) * (p[:, 0] > .19); dm = ((p - hc) * [.92, .92, .955] + H['muneca'] - p) * Sx; D = D * (1 - m1[:, None]) + dm * m1[:, None]
    m2 = suave(.13, .06, v[:, 2]); dp = ((p - J['tobillo']) * [.91, .935, 1.] + H['tobillo'] - p) * Sx; D = D * (1 - m2[:, None]) + dp * m2[:, None]
    ok = ~uro
    for _ in range(80): D = np.where(ok[:, None], D, LA @ D)
    cara = suave(1.49, 1.53, v[:, 2]); D = difundir(LA, D, 10) * cara[:, None] + difundir(LA, D, 45) * (1 - cara[:, None])
    D[:, 0] = np.where(np.abs(v[:, 0]) < 1e-7, 0, D[:, 0])
    # rostro: nariz más corta y fina, mandíbula estrecha, arco superciliar plano, pómulo lleno; ojos y boca no se mueven porque los párpados y los labios se dibujan en ese sitio
    a = v.copy(); a[:, 0] = np.abs(a[:, 0]); sg = np.sign(v[:, 0]); bola = lambda c, r: np.exp(-(((a - c) / r) ** 2).sum(1))
    fijo = np.maximum(np.exp(-(np.linalg.norm((a - ojo) / [1.4, 2.4, 1.], axis=1) / .020) ** 3), np.exp(-(((v - [0, -.095, 1.562]) / [.034, .055, .056]) ** 2).sum(1) ** 1.5)); D *= 1 - fijo[:, None]
    D[:, 1] += .0042 * bola([0, -.112, 1.556], [.015, .03, .016]) + .0016 * bola([0, -.098, 1.580], [.012, .03, .016]); D[:, 2] += .0030 * bola([0, -.108, 1.550], [.018, .025, .010]); D[:, 0] -= sg * a[:, 0] * .17 * bola([0, -.095, 1.553], [.026, .03, .018])
    D[:, 1] += .0022 * bola([.020, -.09, 1.613], [.03, .03, .010]); man = bola([.054, -.02, 1.512], [.026, .05, .030]); D[:, 0] -= sg * .0050 * man
    men = bola([0, -.08, 1.497], [.032, .04, .016]); D[:, 2] += .0030 * men; D[:, 0] -= sg * a[:, 0] * .16 * men; D[:, 1] -= .0012 * bola([.045, -.065, 1.566], [.02, .03, .014])
    D[:, 1] -= .0012 * bola([0, -.095, 1.530], [.022, .03, .009])
    # brazos menos voluminosos
    for u0, u1 in (('hombro', 'codo'), ('codo', 'muneca')):
        q = a + D * Sx; e_ = unid(H[u1] - H[u0]); l = np.linalg.norm(H[u1] - H[u0]); t = ((q - H[u0]) @ e_) / l; r = q - H[u0] - (t * l)[:, None] * e_; peso = brazo * suave(-.08, .22, t) * suave(1.05, .95, t); D -= r * Sx * (.085 * peso)[:, None]
    # mama: volumen moderado, más lleno abajo, que solo mueve la piel
    c = np.array([.083, 0, 1.262]); dx, dz = (a[:, 0] - c[0]), v[:, 2] - c[2]; r2 = (dx / np.where(dx > 0, .066, .060)) ** 2 + (dz / np.where(dz > 0, .098, .056)) ** 2
    alto = .036 * np.clip(1 - r2, 0, 1) ** 1.35 * (v[:, 1] < -.02); B = alto[:, None] * np.stack([sg * .16, -np.ones(len(v)), -.10 * np.ones(len(v))], 1); B = difundir(LA, B, 4)
    # controles
    lado = (v[:, 0] >= 0) & usado; ps, ds = v[lado], D[lado]; paso = np.where((ps[:, 2] > 1.5) | (ps[:, 2] < .1) | ((ps[:, 0] > .2) & (ps[:, 2] < .89)), .0085, .017); k = raleo(ps, paso); C, E_, L = [ps[k]], [ds[k]], [np.full(len(k), .002)]
    tp = cKDTree(v)
    def hueso(n, fn, sep=.014, lam=.0015):
        q = R[n]['v'].astype(float); q = q[q[:, 0] >= -1e-6]; q = q[raleo(q, sep)]; q = q[tp.query(q)[0] > .013]; C.append(q); E_.append(fn(q) - q); L.append(np.full(len(q), lam))
    def eje(a, b_, fino):
        u = unid(J[b_] - J[a]); l = np.linalg.norm(J[b_] - J[a])
        def fn(q): t = (q - J[a]) @ u; c = J[a] + t[:, None] * u; s = (t / l)[:, None]; return c + (q - c) * fino + (H[a] - J[a]) * (1 - s) + (H[b_] - J[b_]) * s
        return fn
    hueso('Femur.l', eje('cadera', 'rodilla', .94)); hueso('Tibia.l', eje('rodilla', 'tobillo', .94)); hueso('Fibula.l', eje('rodilla', 'tobillo', .94)); hueso('Humerus.l', eje('hombro', 'codo', .92))
    for n in ('Radius.l', 'Ulna.l'): hueso(n, eje('codo', 'muneca', .92))
    for n in ('Hip bone.l', 'Sacrum', 'Coccyx'):
        if n in R: hueso(n, pelvis, .011, .0008)
        else: print('no está', n)
    C, E_, L = np.concatenate(C), np.concatenate(E_), np.concatenate(L); print('controles', len(C)); ca = Campo(C, E_, L); y = ca(C) - C; print('residuo mm', (np.percentile(np.linalg.norm(y - E_, axis=1), [50, 90, 99, 100]) * 1000).round(2))
    pickle.dump(dict(c=ca.c, w=ca.w, a=ca.a), open(M.SAL + 'campo.pkl', 'wb')); w = ca(v); np.savez(M.SAL + 'molde.npz', v=v, f=g, piel=w, bulto=B, D=D)
    # volumen: el campo no debe plegar nada
    q = np.concatenate([x['v'][::200] for x in R.values()]).astype(float); h = 1e-4; Jm = np.stack([(ca(q + h * e) - ca(q - h * e)) / (2 * h) for e in np.eye(3)], 1); dt = np.linalg.det(Jm); print('det', np.percentile(dt, [0, .1, 1, 50, 99, 100]).round(2), 'plegados', (dt < .2).sum(), 'de', len(q)); j = np.argsort(dt)[:5]; print(q[j].round(3))
