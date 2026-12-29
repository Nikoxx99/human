"""Convierte la piel densa en piezas por región y crea la prenda, los ojos y las uñas."""
import pickle, re, time, numpy as np
from scipy.spatial import cKDTree
import piel as K, malla as G, seleccion as S
Z = dict(np.load(S.D + 'piel_densa.npz')); nom = [str(x) for x in Z['nom']]
R = pickle.load(open(S.D + 'geom.pkl', 'rb')); N = {r['name']: r for r in R}; P = []
v, f, n, reg = Z['v'], Z['f'], Z['n'], Z['reg']


def pieza(name, tej, v, n, q, ten, f0, f1, t=None, espejo=True, capa='piel'):
    f0, o, r = G.ordenar(len(v), f0); f1 = r[f1]; f1 = f1[(f1 >= 0).all(1)]
    if len(f1) == 0: f1 = f0
    base = re.sub(r'\.l$', '', name)
    g = lambda x: np.nan_to_num(x[o]).astype('f4')
    P.append(dict(name=name, base=base, lado='l' if name.endswith('.l') else '', espejo=espejo, tej=tej, capa=capa, v=g(v), n=g(n), t=g(t if t is not None else np.cross(n, [0, 0, 1.]) + [1e-6, 0, 0]),
                  q=g(q), ten=g(ten), f0=f0.astype('u4'), f1=f1.astype('u4'), src=len(f0)))


# prenda: pantalón corto ajustado sobre la malla base
bv, bf, br = Z['base_v'], Z['base_f'], Z['base_r'] % len(nom)
BAJO = .722 if S.MUJER else .772
def en_prenda(p, m=0.): return (p[:, 2] < .955 - m) & (p[:, 2] > BAJO - .010 + m) & (np.abs(p[:, 0]) < .205)
uro = np.zeros(len(bv), bool); uro[np.unique(bf[np.isin(br, [i for i, x in enumerate(nom) if re.search('Urogenital|Anal', x)])])] = True
e_ = np.concatenate([bf[:, [0, 1]], bf[:, [1, 2]], bf[:, [2, 0]]]); e_ = np.concatenate([e_, e_[:, ::-1]])
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu
B = coo_matrix((np.ones(len(e_)), (e_[:, 0], e_[:, 1])), shape=(len(bv),) * 2).tocsr(); B.data[:] = 1; uro = (B @ uro.astype(float)) > 0
LL = diags(np.ones(len(bv))) - diags(1 / np.maximum(np.asarray(B.sum(1)).ravel(), 1)) @ B; L2 = (LL.T @ LL).tocsr(); tv = bv.copy()
tv[uro] = splu(L2[uro][:, uro].tocsc()).solve(-(L2[uro][:, ~uro] @ bv[~uro]))
if S.MUJER:
    for _ in range(2): uro = (B @ uro.astype(float)) > 0
    tv = bv.copy(); tv[uro] = splu(LL.tocsr()[uro][:, uro].tocsc()).solve(-(LL.tocsr()[uro][:, ~uro] @ bv[~uro]))
# volumen del tronco con la tela por encima: distancia con signo, suavizada para que la tela salte los huecos
import open3d as o3d
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
HX, HZ, h = .205, (BAJO - .037, .985), .0035
gx, gy, gz = np.arange(-HX, HX, h), np.arange(-.17, .17, h), np.arange(HZ[0], HZ[1], h)
X = np.stack(np.meshgrid(gx, gy, gz, indexing='ij'), -1)
brazo = np.isin(br, [i for i, x in enumerate(nom) if re.search(r'hand|Palm|wrist|forearm|elbow|arm|Radial|digits of hand', x)])
cuerpo = (tv, bf[~brazo])
if S.MUJER:
    # sin cerrar los huecos de los brazos, «adentro» y «afuera» se confunden
    for l in K.lazos(cuerpo[1])[0]:
        if len(l) > 2: cuerpo = K.tapar(*cuerpo, l)[:2]
es_ = o3d.t.geometry.RaycastingScene(); es_.add_triangles(o3d.core.Tensor(cuerpo[0].astype('f4')), o3d.core.Tensor(cuerpo[1].astype('u4')))
sd = es_.compute_signed_distance(o3d.core.Tensor(X.astype('f4')), nsamples=5).numpy()
# el paño salta del pubis al muslo; en el cuerpo femenino basta con el tronco
frente = np.linalg.norm((X - [0, -.062, .848]) / [1., .9, 1.15], axis=-1) - (.014 if S.MUJER else .036)
sm = lambda a, b, k: -np.log(np.exp(-a / k) + np.exp(-b / k)) * k
sd = np.minimum(gaussian_filter(sm(sd, frente, .012), 2.6), gaussian_filter(sd, .8)); sd = gaussian_filter(sd, 1.1)
grueso = .0026 + .0008 * ((gz > .925) | (gz < BAJO + .014))
cv, cf, _, _ = marching_cubes(sd - grueso, 0, spacing=(h,) * 3); cv = cv + [gx[0], gy[0], gz[0]]; cf = cf.astype(np.int64)
if G.volumen(cv, cf) < 0: cf = cf[:, ::-1]
cv = K.relajar(cv, cf, np.ones(len(cv)), 10, .39)
def recorte(v, f, val, mayor):
    """Corta la malla por un plano horizontal, partiendo los triángulos que lo cruzan."""
    d = (v[:, 2] - val) * (1 if mayor else -1); d[np.abs(d) < 1e-6] = 1e-6; s = d[f] > 0; k = s.sum(1); F = [f[k == 3]]; V = [v]; n = len(v); cache = {}
    def corte(a, b):
        nonlocal n
        q = (min(a, b), max(a, b))
        if q not in cache: t = d[a] / (d[a] - d[b]); V.append((v[a] + (v[b] - v[a]) * t)[None]); cache[q] = n; n += 1
        return cache[q]
    N = []
    for c in np.where((k == 1) | (k == 2))[0]:
        i = int(np.where(s[c] == (k[c] == 1))[0][0]); a, b, e = (int(f[c, (i + x) % 3]) for x in range(3)); ab, ae = corte(a, b), corte(a, e)
        N += [[a, ab, ae]] if k[c] == 1 else [[ab, b, e], [ab, e, ae]]
    return np.concatenate(V), np.concatenate(F + [np.array(N)])
cv, cf = recorte(cv, cf, .945, False); cv, cf = recorte(cv, cf, BAJO, True); cv, cf = G.compactar(cv, cf)
nc, lab = G.islas(len(cv), cf); cf = cf[lab[cf[:, 0]] == np.argmax(np.bincount(lab))]; cv, cf = G.compactar(cv, cf)
if S.MUJER:
    # la cara interna del muslo asoma por la tela cerca del borde: la tela se aparta hasta quedar encima
    pv = np.concatenate([v, v * [-1, 1, 1]]); pf = np.concatenate([f, f[:, ::-1] + len(v)]); pn = np.concatenate([n, n * [-1, 1, 1]]); sp = o3d.t.geometry.RaycastingScene(); sp.add_triangles(o3d.core.Tensor(pv.astype('f4')), o3d.core.Tensor(pf.astype('u4')))
    cerca = np.clip((BAJO + .040 - cv[:, 2]) / .020, 0, 1)
    for _ in range(6):
        c = sp.compute_closest_points(o3d.core.Tensor(cv.astype('f4'))); m = pn[pf[c['primitive_ids'].numpy().astype(np.int64)]].mean(1); m[:, 2] = 0; m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        falta = np.clip(.0014 - ((cv - c['points'].numpy()) * m).sum(1), 0, .008) * cerca; print('tela', (falta > 1e-4).sum(), round(falta.max() * 1000, 2)); cv = cv + m * falta[:, None]; cz = cv[:, 2].copy(); cv = K.relajar(cv, cf, cerca, 8, .5); cv[:, 2] = np.where(cz < BAJO + .001, cz, cv[:, 2])
# dobladillo: grosor hacia adentro
E = K.dirigidas(cf, set(np.unique(K.bordes(cf)).tolist())); nn = G.normales(cv, cf)
if S.MUJER:
    q = np.concatenate([cf[:, [0, 1]], cf[:, [1, 2]], cf[:, [2, 0]]]); q = np.concatenate([q, q[:, ::-1]]); q = coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), (len(cv),) * 2).tocsr()
    for _ in range(12): nn = nn + (q @ nn) * cerca[:, None]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
b = np.array(E); u = np.unique(b); r = np.full(len(cv), -1); r[u] = np.arange(len(u)) + len(cv)
cf = np.concatenate([cf, np.stack([b[:, 1], b[:, 0], r[b[:, 0]]], 1), np.stack([b[:, 1], r[b[:, 0]], r[b[:, 1]]], 1)]); cv = np.concatenate([cv, cv[u] - nn[u] * .003])
nn = np.concatenate([nn, nn[u]]); costura = np.clip((cv[:, 2] - .92) * 200, 0, 1) + 0.
if S.MUJER:
    import prenda
    w, g, m, tapa = prenda.superior(tv, bf, br, nom); cf = np.concatenate([cf, g + len(cv)]); cv, nn, costura = np.concatenate([cv, w]), np.concatenate([nn, m]), np.concatenate([costura, np.ones(len(w))])
f0 = G.simplificar(cv, cf, .0001, nn, [.0006] * 3); f1 = G.simplificar(cv, f0, .0009, nn, [.0012] * 3)
pieza('Prenda', 'tela', cv, nn, cv * 0, costura, f0, f1, espejo=False)
print('prenda', len(f0), len(f1))

# piel por regiones; se quita lo que tapa la prenda
urof = np.isin(reg, [i for i, x in enumerate(nom) if re.search('Urogenital|Anal', x)])
oculto = (en_prenda(v, .012)[f].all(1) & (np.abs(v[f][:, :, 0]).max(1) < .19)) | urof
if S.MUJER: oculto |= (tapa(v) > .009)[f].all(1) & ~np.isin(reg, prenda.brazos(nom))
f, reg = f[~oculto], reg[~oculto]
at = np.concatenate([n, np.stack([Z['vena'], Z['rosa'], Z['pl'], Z['ten']], 1)], 1)
lock = np.zeros(len(v), np.uint8); lock[(v[:, 0] == 0)] = 1
fr = v[:, 2]; t = time.time()
f0 = G.simplificar(v, f, .00009, at, [.00045] * 3 + [.0002] * 2 + [.0003] * 2, bloqueo=lock)
f1 = G.simplificar(v, f0, .0008, at, [.0012] * 3 + [.0002] * 4)
print('piel', len(f), len(f0), len(f1), round(time.time() - t, 1))
# región de cada cara: la de la cara densa que contiene su centro
sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(o3d.core.Tensor(v.astype('f4')), o3d.core.Tensor(f.astype('u4')))
de = lambda F: reg[sc.compute_closest_points(o3d.core.Tensor(v[F].mean(1).astype('f4')))['primitive_ids'].numpy().astype(np.int64)]
r0, r1 = de(f0), de(f1); q = np.clip(np.stack([Z['vena'], Z['rosa'], Z['pl']], 1), 0, 1)
for i, x in enumerate(nom):
    a, b_ = f0[r0 == i], f1[r1 == i]
    if len(a): pieza(x + '.l', 'piel', v, n, q, Z['ten'], a, b_)

# The caruncle sits inside the medial canthus. Attach it to the orbital skin
# so the pair follows the lids, including during a blink or a layer change.
orbit = next(r for r in P if r['base'] == 'Orbital region')
unit = np.concatenate([np.eye(3), -np.eye(3)])
from scipy.spatial import ConvexHull
faces = ConvexHull(unit).simplices
for _ in range(2):
    unit, faces = G.loop(unit, faces)
    unit /= np.linalg.norm(unit, axis=1, keepdims=True)
inner = Z['ojo'][np.argmin(Z['ojo'][:, 0])]
tear = inner + [.00225, .00255, .00010] + unit * [.00335, .00215, .00345]
tear[:, 1] += .32 * (tear[:, 0] - inner[0])
tri = tear[faces]
flip = (np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) * unit[faces].mean(1)).sum(1) < 0
faces[flip] = faces[flip, ::-1]
# The near index stream encodes a new vertex as the next sequential index.
faces, order, _ = G.ordenar(len(tear), faces)
tear = tear[order]
tn = G.normales(tear, faces)
for level in ('f0', 'f1'):
    orbit[level] = np.concatenate([orbit[level], (faces + len(orbit['v'])).astype('u4')])
for key, data in [('v', tear), ('n', tn), ('q', np.tile([0., 1., 0.], (len(tear), 1))),
                  ('t', np.cross(tn, [0., 0., 1.])), ('ten', np.zeros(len(tear)))]:
    orbit[key] = np.concatenate([orbit[key], data.astype('f4')])
orbit['src'] = len(orbit['f0'])

# ojos: esfera con córnea, mirada al frente; q guarda la posición local
es, ir = N['Sclera.l']['v'], N['Iris.l']['v']; M = np.c_[2 * es, np.ones(len(es))]; s = np.linalg.lstsq(M, (es ** 2).sum(1), rcond=None)[0]; c = s[:3]; rad = float(np.sqrt(s[3] + (c ** 2).sum()))
bo = Z['ojo']; print('ojo', c.round(4), 'radio', round(rad, 4), 'iris', ir.mean(0).round(4), 'párpado', bo.min(0).round(4), bo.max(0).round(4))
a, b_ = np.meshgrid(np.linspace(0, np.pi, 40), np.linspace(0, 2 * np.pi, 65)); L = np.stack([np.sin(a) * np.cos(b_), np.sin(a) * np.sin(b_), np.cos(a)], -1).reshape(-1, 3)
corn = np.maximum(L[:, 2] - .855, 0); Lp = L * (1 + .42 * corn * (L[:, 2] > .855))[:, None]
i = np.arange(64 * 39).reshape(64, 39); i = (np.arange(64)[:, None] * 40 + np.arange(39)[None]).reshape(-1)
F = np.concatenate([np.stack([i, i + 1, i + 41], 1), np.stack([i, i + 41, i + 40], 1)])
fw = np.array([0, -1., 0]); ex = np.array([1., 0, 0]); up = np.array([0, 0, 1.]); w = c + rad * (Lp[:, :1] * ex + Lp[:, 1:2] * up + Lp[:, 2:] * fw)
w, F, _ = G.soldar(w, F); lo = (w - c) / rad; Q = np.stack([lo @ ex, lo @ up, lo @ fw], 1) * .4 + .5
if G.volumen(w, F) < 0: F = F[:, ::-1]
pieza('Eyeball.l', 'esclera', w, G.normales(w, F), Q, np.zeros(len(w)), F, F, capa='organos')

# uñas
from scipy.spatial import cKDTree
arbol = cKDTree(v)
V, Fz, Mz, J = S.cargar()
for o in J:
    if re.match(r'(Nail plate|Perionyx).*\.l$', o['name']):
        a, b_, _ = G.soldar(V[o['v0']:o['v0'] + o['vn']], Fz[o['f0']:o['f0'] + o['fn']]); a = S.forma(a)
        if 'Perionyx' in o['name']: continue
        a, b_ = G.loop(a, b_); nn = G.normales(a, b_)
        nc, lab = G.islas(len(a), b_); q = np.zeros((len(a), 3)); 
        for k in range(nc):
            m = lab == k
            if m.sum() < 3: continue
            dd, jj = arbol.query(a[m])
            if (nn[m] * n[jj]).sum() < 0:
                nn[m] *= -1
                gira = m[b_].all(1); b_[gira] = b_[gira][:, ::-1]
            # Follow the distal phalanx even when the plate is wider than long.
            y = a[m] - a[m].mean(0)
            axis = np.array([0., -1., 0.]) if 'foot' in o['name'] else np.array([0., -.7, -1.])
            normal = nn[m].mean(0)
            side = np.cross(axis, normal)
            along, across = y @ np.cross(normal, side), y @ side
            u = (along - along.min()) / np.ptp(along)
            w = (across - across.min()) / np.ptp(across)
            q[m, :2] = np.stack([u, w], 1)
            alt = ((a[m] - v[jj]) * n[jj]).sum(1)
            height = .00045 + .00018 * u + .00009 * (1 - (2*w - 1)**2)
            a[m] += n[jj] * np.clip(height - alt, -.00055, .0018)[:, None]
        # Blend away small steps from projecting onto the sampled skin.
        a = K.relajar(a, b_, np.full(len(a), .48), 3, .34)
        nn = .65 * nn + .35 * G.normales(a, b_)
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        # Turn the thin exposed edge down into the nail bed.
        rim = np.array(K.dirigidas(b_, set(np.unique(K.bordes(b_)))))
        ids = np.unique(rim)
        other = np.zeros(len(a), int); other[ids] = np.arange(len(ids)) + len(a)
        i, j = rim.T
        b_ = np.concatenate([b_, np.stack([j, i, other[i]], 1), np.stack([j, other[i], other[j]], 1)])
        a = np.concatenate([a, a[ids] - nn[ids] * .00092])
        q = np.concatenate([q, q[ids]])
        nn = np.concatenate([nn, nn[ids]])
        f0 = G.simplificar(a, b_, .00004, nn, [.0002] * 3)
        pieza(o['name'], 'una', a, nn, q, np.zeros(len(a)), f0, f0)
pickle.dump(P, open(S.D + 'piel.pkl', 'wb')); print(len(P), 'piezas', sum(len(p['f0']) for p in P), sum(len(p['v']) for p in P))
