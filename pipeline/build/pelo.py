"""Hebras guía: cabello, cejas, pestañas y vello. Ocho puntos por guía; el sombreador saca de cada una varias hebras."""
import pickle, re, numpy as np, open3d as o3d
from scipy.spatial import cKDTree
import malla as G, seleccion as S, fibras as FI
rng = np.random.default_rng(7); T = o3d.core.Tensor
V, F, M, J = S.cargar(); N = {o['name']: o for o in J}; Z = np.load(S.D + 'piel_densa.npz'); nom = [str(x) for x in Z['nom']]
def malla(n):
    o = N[n]; v, f, _ = G.soldar(V[o['v0']:o['v0'] + o['vn']], F[o['f0']:o['f0'] + o['fn']]); return S.forma(v), f
def muestrear(v, f, n, peso=None):
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); a = a * (1 if peso is None else peso); i = rng.choice(len(f), n, p=a / a.sum())
    u = rng.random((n, 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; b = np.c_[1 - u.sum(1), u]; return i, b
def unid(x): return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)
pv, pf, pn = Z['v'], Z['f'], Z['n']
sv = np.concatenate([pv, pv * [-1, 1, 1]]); sf = np.concatenate([pf, pf[:, ::-1] + len(pv)]); sn = np.concatenate([pn, pn * [-1, 1, 1]])
reg = np.tile(Z['reg'], 2); K = 8; G_, C_ = [], []

# --- cabello
hv, hf = malla('Hairs of head'); hs = o3d.t.geometry.RaycastingScene(); hs.add_triangles(T(hv.astype('f4')), T(hf.astype('u4')))
cab = np.where(sv[sf[:, 0], 2] > 1.52)[0]; i, b = muestrear(sv, sf[cab], 60000); t = sf[cab][i]
p = (sv[t] * b[..., None]).sum(1); n = unid((sn[t] * b[..., None]).sum(1))
r = hs.cast_rays(T(np.concatenate([p - n * .002, n], 1).astype('f4')))['t_hit'].numpy(); ok = (r < .05) & (p[:, 2] > 1.55)
oreja = np.array([bool(re.search('uricle|elix|oncha|tragus|scaph|fossa|Tragus|Scapha|auricul', x)) for x in nom])[reg[cab][i]]; cara = (p[:, 1] < -.055) & (p[:, 2] < 1.632)
p, n, r = p[ok & ~oreja & ~cara], n[ok & ~oreja & ~cara], r[ok & ~oreja & ~cara]
k = []; tr = cKDTree(p); libre = np.ones(len(p), bool)
for a in range(len(p)):
    if libre[a]: k.append(a); libre[tr.query_ball_point(p[a], .0026)] = False
p, n, r = p[k], n[k], r[k]; print('raíces', len(p), p.min(0).round(3), p.max(0).round(3))
hn = G.normales(hv, hf); ht = FI.tangente_tubo(hv, hf, hn, 2); hk = cKDTree(hv)
cor = np.array([.008, .058, 1.708]); g = p - cor; peine = unid(g + np.array([-.35, -.55, 0]) * np.linalg.norm(g, axis=1, keepdims=True) * np.clip((p[:, 2:3] - 1.64) / .05, 0, 1) + [0, 0, -.004])
alto = np.clip((p[:, 2] - 1.635) / .05, 0, 1); lar = (.013 + .034 * alto ** 1.2) * rng.uniform(.72, 1.2, len(p)); lar = np.where(p[:, 1] > .06, lar * .8, lar)
x = p - n * .0008; d = unid(n * (.35 + .5 * alto[:, None]) + peine); pts = [x]; paso = lar / (K - 1)
for s in range(K - 1):
    dd, j = hk.query(x, k=3); loc = ht[j]; sg = np.sign((loc * d[:, None]).sum(-1, keepdims=True)); loc = unid((loc * sg).mean(1))
    peso = .55 * np.clip(1 - dd[:, :1] / .012, 0, 1); d = unid(d * .75 + loc * peso + peine * .22 + rng.normal(0, .05, d.shape) + [0, 0, -.05])
    y = x + d * paso[:, None]
    c = hs.compute_signed_distance(T(y.astype('f4'))).numpy(); q = hs.compute_closest_points(T(y.astype('f4')))['points'].numpy(); fuera = c > 0; y[fuera] = y[fuera] * .35 + q[fuera] * .65
    x = y; pts.append(x)
sk = o3d.t.geometry.RaycastingScene(); sk.add_triangles(T(sv.astype('f4')), T(sf.astype('u4'))); P = np.stack(pts, 1)
def sacar(P, m):
    """Ningún punto queda bajo la piel."""
    c = sk.compute_closest_points(T(P[:, 1:].reshape(-1, 3).astype('f4'))); q = c['points'].numpy(); nn = c['primitive_normals'].numpy(); y = P[:, 1:].reshape(-1, 3); h = ((y - q) * nn).sum(1); mal = h < m
    y[mal] += nn[mal] * (m - h[mal])[:, None]; P[:, 1:] = y.reshape(len(P), -1, 3); return P
# Blend the atlas locks with their neighbours and comb the short sides down.
# Keep roots on the scalp, including behind the ears, but off the pinna itself.
region = reg[cab][i][ok & ~oreja & ~cara][k]
keep = ~np.array([bool(re.search('auricul|concha|antihelica|Intertragic', x, re.I)) for x in nom])[region]
p, n, P = p[keep], n[keep], P[keep]
tree = cKDTree(p)
dist, near = tree.query(p, k=18)
weights = np.exp(-(dist / .006) ** 2)
offset = P - P[:, :1]
flow = np.einsum('ij,ijkl->ikl', weights / weights.sum(1, keepdims=True), offset[near])
high = np.clip((p[:, 2] - 1.605) / .081, 0, 1)
high = high * high * (3 - 2 * high)
down = unid(np.array([0., .16, -1.]) + n * (n[:, 2:3] - .16 * n[:, 1:2]))
length = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)
edge = np.clip((dist[:, -1] - .0084) / .0038, 0., 1.)
s = np.linspace(0., 1., K)[None, :, None]
side = down[:, None] * s + n[:, None] * (.47 * s - .30 * s**2)
side *= (length * (1.04 - .46 * edge))[:, None, None]
blend = (.14 + .86 * high)[:, None, None]
P = P[:, :1] + side * (1 - blend) + (.48 * offset + .52 * flow) * blend
P = sacar(P, .00052)
P[:, 1:-1] = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) * .25
G_.append(P); C_.append(np.zeros(len(P)))
# Fade the scalp tint over the last few millimetres instead of painting a rim.
dist, near = tree.query(pv, k=4)
den = np.clip((.0065 - dist.mean(1)) / .004, 0., 1.) * (1 - .55 * edge[near].mean(1))
if S.MUJER:
    import peinado; ore = np.array([bool(re.search('uricle|elix|oncha|tragus|scaph|fossa|Tragus|Scapha|auricul|Intertragic', x)) for x in nom])[reg]; P, den = peinado.recogido(*peinado.raices(sv, sn, sf, ore, rng), pv, rng); P = sacar(P, .0009); G_, C_ = [P], [np.zeros(len(P))]

# --- cejas
ev, ef = malla('Hairs of eyebrow.l')
if S.MUJER:
    c = np.polyval(np.polyfit(ev[:, 0], ev[:, 2], 3), ev[:, 0]); ev[:, 2] = c + (ev[:, 2] - c) * .56 + .0012 + .0016 * np.exp(-((ev[:, 0] - .043) / .010) ** 2)
i, b = muestrear(ev, ef, 420); q = (ev[ef[i]] * b[..., None]).sum(1); dd, j = cKDTree(pv).query(q); q, n = pv[j], pn[j]
u = np.clip((q[:, 0] - ev[:, 0].min()) / np.ptp(ev[:, 0]), 0, 1)[:, None]; d = unid(np.array([1., .25, 0]) * (.35 + u) + np.array([0, 0, 1.]) * (.85 - 1.15 * u) + rng.normal(0, .12, q.shape)); d = unid(d - n * (d * n).sum(1, keepdims=True) + n * .28)
s = np.linspace(0, 1, K); L = (.0056 if S.MUJER else .0085) * rng.uniform(.6, 1.1, len(q)); P = q[:, None] - n[:, None] * .0002 + d[:, None] * (s * L[:, None])[..., None] - n[:, None] * (s ** 2 * L[:, None] * .3)[..., None]
P = sacar(P, .00035); G_ += [P, P * [-1, 1, 1]]; C_ += [np.ones(len(P))] * 2
den = np.maximum(den, .55 * np.clip(1 - cKDTree(q).query(pv)[0] / .0022, 0, 1))
# --- pestañas
o = Z['ojo']; c = o.mean(0); a = np.arctan2(o[:, 2] - c[2], o[:, 0] - c[0]); o = o[np.argsort(a)]; a = np.sort(a); o = np.concatenate([o[-3:], o, o[:3]]); a = np.concatenate([a[-3:] - 2 * np.pi, a, a[:3] + 2 * np.pi])
for sup, n_, L0 in ((1, 105, .0102), (0, 60, .0046)) if S.MUJER else ((1, 95, .0098), (0, 60, .0055)):
    h = np.linspace(.12, .93, n_) * np.pi + rng.normal(0, .012, n_); h = h if sup else -h
    q = np.stack([np.interp(h, a, o[:, x]) for x in range(3)], 1); fuera = unid((q - c) * [1.1, 0, .6]) + [0, -1.35, 0]; d = unid(fuera + rng.normal(0, .1, q.shape)); L = L0 * rng.uniform(.75, 1.1, n_) * (.75 + .25 * np.sin(np.abs(h)))
    P = q[:, None] + d[:, None] * (s * L[:, None])[..., None] + np.array([0, 0, 1.]) * ((s ** 2) * L[:, None] * (.55 if sup else -.2))[..., None]
    G_ += [P, P * [-1, 1, 1]]; C_ += [np.full(n_, 2)] * 2
# --- vello
den_reg = {r'^(Posterior region of forearm|Lateral border of forearm)': 5., r'^(Anterior region of forearm|Medial border)': 1.6, r'^(Anterior region of leg|Posterior region of leg)': 5., r'^(Anterior region of thigh|Posterior region of thigh)': 2.2,
           r'^(Presternal|Pectoral region|Umbilical region|Hypogastric)': 1.8, r'^(Dorsum of hand|Dorsal surfaces of digits of hand)': 1.2, r'^(Posterior region of arm|Lateral)': .8, r'^(Parotideomasseteric|Mental region|Oral region|Philtrum|Buccal)': 0.}
w = np.zeros(len(nom))
for a_, b_ in den_reg.items(): w[[bool(re.search(a_, x)) for x in nom]] = b_
if S.MUJER: w[[bool(re.search(r'^(Presternal|Pectoral|Umbilical|Hypogastric|Dorsum|Dorsal|Lateral region|Posterior region of arm|Anterior region of (leg|thigh)|Posterior region of (leg|thigh))', x)) for x in nom]] = 0.
f_ = pf; i, b = muestrear(pv, f_, 1500 if S.MUJER else 9000, w[Z['reg']]); t = f_[i]; p = (pv[t] * b[..., None]).sum(1); n = unid((pn[t] * b[..., None]).sum(1)); libre = ~((p[:, 2] < .95) & (p[:, 2] > .765) & (p[:, 0] < .19)); p, n = p[libre], n[libre]
ab = np.where((p[:, 0] > .17)[:, None], np.array([.25, 0, -1.]), np.array([.15, 0, -1.])); lat = np.cross(n, ab) * .35; d = ab + lat + rng.normal(0, .22, p.shape); d = unid(d - n * (d * n).sum(1, keepdims=True)); L = np.where(p[:, 2] < .7, .0125, .0095) * rng.uniform(.5, 1.2, len(p)); L = np.where((p[:, 2] < .88) & (p[:, 0] > .2), L * .6, L)
P = p[:, None] + d[:, None] * (s * L[:, None])[..., None] + n[:, None] * ((s - .62 * s ** 2) * L[:, None] * .55)[..., None]; P = sacar(P, .0002); G_ += [P, P * [-1, 1, 1]]; C_ += [np.full(len(P), 3)] * 2
P = np.concatenate(G_); C = np.concatenate(C_); print('guías', len(P), np.bincount(C.astype(int)))
assert np.isfinite(P).all(); np.savez(S.D + 'pelo.npz', p=P.astype('f4'), c=C.astype('u1'), den=den.astype('f4'))
