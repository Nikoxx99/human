"""Piel terminada: relieve de lo que hay debajo, color por zona, pliegues, prenda y ojos."""
import re, sys, pickle, time, numpy as np, open3d as o3d
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
import piel as K, malla as G, seleccion as S
t0 = time.time(); log = lambda *a: print(round(time.time() - t0, 1), *a)


def vecinos(v, f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2).tocsr(); A.data[:] = 1
    return A, np.maximum(np.asarray(A.sum(1)).ravel(), 1)


v, f_, pz, nom = K.preparar(); f, reg = f_[:, :3], f_[:, 3]
ID = {n: i for i, n in enumerate(nom)}
u = np.unique(f); r = np.full(len(v), -1); r[u] = np.arange(len(u)); v = v[u]; f = r[f]; pzv = pz[u]
# plano medio exacto
b = np.unique(K.bordes(f)); m = b[np.abs(v[b, 0]) < 1.5e-3]; v[m, 0] = 0
# junta de los dedos: suaviza donde se unieron grupos que no casaban
dig = np.array(['igit' in n for n in nom]); fd = dig[reg]
vd = np.zeros(len(v)); vn = np.zeros(len(v))
for i in range(3): vd += np.bincount(f[:, i], fd, len(v)); vn += np.bincount(f[:, i], minlength=len(v))
junta = (vd > 0) & (vd < vn) & (v[:, 2] > .7)
d = cKDTree(v[junta]).query(v)[0]; w = np.clip(1 - d / .022, 0, 1) ** .7; w[np.unique(K.bordes(f))] = 0
v = K.relajar(v, f, w, 34, .39); pj = v[junta].copy()
# huecos
nreg = list(reg)
L, _ = K.lazos(f)
ojo = nariz = None
for l in L:
    c = v[l].mean(0)
    if abs(c[0]) < 1e-3 or np.abs(v[l][:, 0]).max() < 2e-3: continue
    if 15 < len(l) < 40 and 1.57 < c[2] < 1.61 and c[1] < -.05 and c[0] < .05: ojo = l; continue
    if c[1] < -.09 and 1.53 < c[2] < 1.57: nariz = l; continue
    if len(l) > 40: log('lazo grande sin cerrar', len(l), c, nom[pzv[l[0]]]); 
    q = int(reg[np.where((f == l[0]).any(1))[0][0]]); v, f, n = K.tapar(v, f, l); nreg += [q] * n
borde_ojo = v[ojo].copy()
q = ID['Orbital region']; v, f, n = K.tunel(v, f, ojo, [lambda p, c: np.array([0, .0012, 0]) + (c - p) * .03, lambda p, c: np.array([0, .004, 0]) - (c - p) * .12]); nreg += [q] * n
q = ID['Nasal region']; v, f, n = K.tunel(v, f, nariz, [lambda p, c: np.array([0, .001, .0025]) - (c - p) * .1, lambda p, c: np.array([0, .003, .006]) - (c - p) * .1, lambda p, c: np.array([0, .006, .005]) + (c - p) * .7]); nreg += [q] * n
reg = np.array(nreg); assert len(reg) == len(f)
# cuerpo entero
n = len(v); mid = v[:, 0] == 0
f2 = f[:, ::-1] + n; r = np.arange(2 * n); r[np.where(mid)[0] + n] = np.where(mid)[0]
v = np.concatenate([v, v * [-1, 1, 1]]); f = np.concatenate([f, r[f2]]); reg = np.concatenate([reg, reg + len(nom)])
log('base', len(f), 'abiertas', len(K.bordes(f)))
base_v, base_f, base_r = v.copy(), f.copy(), reg.copy()
for _ in range(3): v, f = G.loop(v, f); reg = np.tile(reg, 4)
der = reg >= len(nom); f, reg = f[~der], reg[~der]
v, f = G.compactar(v, f); v[np.abs(v[:, 0]) < 1e-7, 0] = 0
A, s = vecinos(v, f); nn = G.normales(v, f); nn[v[:, 0] == 0, 0] = 0; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
log('subdividida', len(v), len(f))

# --- relieve: distancia hacia adentro hasta la primera estructura
R = pickle.load(open(S.D + 'geom.pkl', 'rb'))
def escena(fl):
    sc = o3d.t.geometry.RaycastingScene(); k = 0
    for r in R:
        if not fl(r): continue
        sc.add_triangles(o3d.core.Tensor(r['v']), o3d.core.Tensor(r['f0']))
        if r['espejo'] and r['v'][:, 0].min() < .05: sc.add_triangles(o3d.core.Tensor(r['v'] * np.float32([-1, 1, 1])), o3d.core.Tensor(r['f0'][:, ::-1].copy()))
        k += 1
    return sc, k
def hondo(sc, atras=.004, tope=.03):
    o = np.concatenate([v + nn * atras, -nn], 1).astype('f4')
    return np.minimum(sc.cast_rays(o3d.core.Tensor(o))['t_hit'].numpy() - atras, tope).astype(float)
def cerca(sc, puntos): return sc.compute_distance(o3d.core.Tensor(puntos.astype('f4'))).numpy().astype(float)
plano = re.compile(r'etinacul|poneuros|heath|transverse meta|Platysma|fibrous|Inguinal lig|iliopectineal|Linea alba|Orbicularis|orbicularis|Risorius|Depressor|Mentalis|Levator (ang|lab|nas)', re.I)
sup = lambda r: r['capa'] in ('superficiales', 'esqueleto') and r['tej'] in ('musculo', 'tendon', 'hueso') and not plano.search(r['name'])
sc, k = escena(sup); D = hondo(sc); log('capa bajo la piel', k, np.percentile(D, [1, 10, 50, 90, 99]).round(4))
def alta(x, chico, grande): return K.difundir(A, s, x, chico) - K.difundir(A, s, x, grande)
rel = -alta(D, 14, 300)
venas = re.compile(r'(Cephalic|Basilic|Dorsal venous|Dorsal digital veins|Dorsal metacarpal|Intercapit|Median (cubital|antebrach|cephalic|basilic)|Great saphenous|Small saphenous|Dorsal metatarsal|Superficial (temporal|epigastric)|External jugular|Supratrochlear|Accessory (cephalic|saphenous)|Superficial.*vein|Venous network|venous arch of foot)', re.I)
nv = [r['name'] for r in R if r['tej'] == 'vena' and venas.search(r['name']) and not re.search('Deep|penis|epigastric|brachioceph', r['name'])]; log('venas', nv)
sv, _ = escena(lambda r: r['name'] in nv); dv = cerca(sv, v)
vena = np.exp(-(np.maximum(dv - .0015, 0) / .0032) ** 2)
hu, _ = escena(lambda r: r['tej'] == 'hueso'); dh = cerca(hu, v)
te, _ = escena(lambda r: re.search('extensor (digitorum|indicis|hallucis|pollicis|digiti minimi)', r['name'], re.I) and 'sheath' not in r['name'].lower())
z = v[:, 2]; brazo = np.abs(v[:, 0]) > .17
mano = np.clip((.90 - z) / .06, 0, 1) * (v[:, 0] > .2); pie = np.clip((.12 - z) / .05, 0, 1); cara = np.clip((z - 1.46) / .04, 0, 1)
vp0 = np.zeros(len(v)); np.maximum.at(vp0, f.reshape(-1), np.repeat(np.array([n in ('Palm', 'Sole') or 'arch of foot' in n for n in nom])[reg], 3).astype(float))
dedos = np.zeros(len(v)); kd = np.array(['igit' in n or 'llucial' in n or n == 'Metatarsal region' for n in nom]); np.maximum.at(dedos, f.reshape(-1), np.repeat(kd[reg], 3).astype(float)); dedos = K.difundir(A, s, dedos, 60)
amp = .2 + .32 * mano + .2 * pie; amp = amp * (1 - .85 * dedos) * (1 - .75 * K.difundir(A, s, vp0, 60)) * (1 - cara) + .05 * cara * np.clip((np.abs(v[:, 0]) - .02) / .03, 0, 1)
amp = amp * np.clip(cKDTree(pj).query(v)[0] / .02 - .15, 0, 1)
desp = .0011 * np.tanh(rel * amp / .0011)
vis = np.clip(1 - dv / .0065, 0, 1); ante = brazo * np.clip((1.2 - z) / .1, 0, 1)
desp += .0009 * K.difundir(A, s, vena, 3) * np.clip(mano * .9 + ante * .55 + pie * .8 + .08, 0, 1) * (1 - cara) * (1 - .6 * dedos)
# Soften the relief where the neck joins the clavicles.
neck = np.clip((z - 1.345) / .047, 0, 1) * np.clip((1.51 - z) / .04, 0, 1) * np.clip((.115 - v[:, 0]) / .04, 0, 1)
desp += neck * (.48 * K.difundir(A, s, desp, 16) - .87 * desp)

# --- pliegues de las articulaciones de los dedos
N = {r['name']: r for r in R}; ten = np.full(len(v), .5); crease = np.zeros(len(v))
palma = np.array([('almar' in n or n in ('Palm', 'Sole') or 'lantar' in n) for n in nom]); vp = np.zeros(len(v)); np.maximum.at(vp, f.reshape(-1), np.repeat(palma[reg], 3).astype(float))
dorsal = 1 - K.difundir(A, s, vp, 24)
knuckle = np.zeros(len(v))
for ext in ('hand', 'foot'):
    zona = (v[:, 0] > .2) & (z < .95) & (z > .6) if ext == 'hand' else z < .1
    P, X, W = [], [], []
    for dd in ('first', 'second', 'third', 'fourth', 'fifth'):
        fal = [N.get(f'{t} phalanx of {dd} finger of {ext}.l') for t in ('Proximal', 'Middle', 'Distal')]; fal = [x for x in fal if x]
        mt = N.get(f"{dd.capitalize()} {'metacarpal' if ext == 'hand' else 'metatarsal'} bone.l"); cad = [mt] + fal
        for i, (a, b_) in enumerate(zip(cad, cad[1:])):
            pa, pb = a['v'].astype(float), b_['v'].astype(float); da = cKDTree(pb).query(pa)[0]; c = pa[np.argsort(da)[:30]].mean(0)
            ax = pb.mean(0) - pa.mean(0); ax /= np.linalg.norm(ax); P.append(c); X.append(ax); W.append(.55 if i == 0 else 1.)
    P, X, W = map(np.array, (P, X, W)); q = np.where(zona)[0]
    dd, j = cKDTree(P).query(v[q]); sx = ((v[q] - P[j]) * X[j]).sum(1)
    st = np.clip(1 - np.abs(sx) / .0085, 0, 1) * W[j] * np.clip((.021 - dd) / .008, 0, 1)
    ten[q] = np.clip(sx / .018 + .5, 0, 1); crease[q] = st
    knuckle[q] = np.exp(-((sx / .006)**2 + (dd / .016)**2)) * dorsal[q]
    # Follow the actual extensor bundles beneath the skin, fading toward the tips.
    dt = cerca(te, v[q])
    desp[q] += .0011 * np.exp(-(dt / .0052)**2) * dorsal[q] * (1 - .72 * dedos[q]) * (mano[q] + pie[q])
knuckle = K.difundir(A, s, knuckle, 7)
desp += .00115 * knuckle
log('pliegues', (crease > .1).sum())
rosa = np.clip(1 - dh / .006, 0, 1) * (mano + pie * .6 + np.clip((1.12 - z) / .02, 0, 1) * np.clip((z - 1.0) / .02, 0, 1) * brazo * .6)
def zona(rx, it, val=1.):
    k = np.array([bool(re.search(rx, n)) for n in nom]); x = np.zeros(len(v)); np.maximum.at(x, f.reshape(-1), np.repeat(k[reg], 3).astype(float)); return K.difundir(A, s, x, it) * val
# labios y pezones salen de la geometría: cerca de la comisura y del punto más saliente del pecho
rosa = np.clip(rosa * .55 + zona(r'^(Helix|Lobule|Antihelix|Tragus|Apex of auricle|Concha)', 40, .55) + zona('Nasal region', 160, .35) + zona(r'^(Palm|Palmar|Sole|Plantar|Heel)', 120, .45) + zona('Zygomatic|Infra-orbital', 400, .3), 0, 1)
rosa = np.minimum(rosa + knuckle * .45, 1)
labio = zona(r'(Labial commissure|Tubercle of upper lip)', 6)
log('zonas')
v = v + nn * desp[:, None]; v[nn[:, 0] == 0, 0] = 0
mx = v[:, 0] == 0
v = K.relajar(v, f, np.where(mano > 0, .4, .2), 4, .39); v[mx, 0] = 0
nn = G.normales(v, f); nn[mx, 0] = 0; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
venac = np.clip(K.difundir(A, s, vis ** 1.5, 8) * (1 - .5 * cara), 0, 1)
pl = np.round(crease * 255) / 255
np.savez(S.D + 'piel_densa.npz', v=v, f=f, n=nn, reg=reg, vena=venac, rosa=rosa, pl=pl, ten=ten, labio=labio, ojo=borde_ojo, nom=np.array(nom), dh=dh, D=D, base_v=base_v, base_f=base_f, base_r=base_r)
assert np.isfinite(v).all() and np.isfinite(nn).all(); log('listo')
