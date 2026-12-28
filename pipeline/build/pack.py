"""Oclusión por vértice, orden final de piezas y archivos binarios que lee la aplicación."""
import pickle, re, gzip, json, os, sys, time, collections, numpy as np, open3d as o3d
import malla as G, seleccion as S, fibras as FI
from codec import *
T = o3d.core.Tensor; t0 = time.time(); log = lambda *a: print(round(time.time() - t0, 1), *a)
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(RAIZ, 'assets', 'datos'); os.makedirs(OUT, exist_ok=True)

R = pickle.load(open(S.D + 'geom.pkl', 'rb')); piel = pickle.load(open(S.D + 'piel.pkl', 'rb'))
R = [r for r in R if r['capa'] != 'piel' and not (r['base'] == 'Cornea')]
rk = np.load(S.D + 'rinones.npz')
for l in 'lr':
    v, f, _ = G.soldar(rk[l + '_v'], rk[l + '_f']); v, f = G.loop(v, f); f = f if G.volumen(v, f) > 0 else f[:, ::-1]; n = G.normales(v, f)
    f0 = G.simplificar(v, f, .00015, n, [.0008] * 3); f0, o, r_ = G.ordenar(len(v), f0); v, n = v[o], n[o]; f1 = G.simplificar(v, f0, .0009, n, [.0012] * 3)
    R.append(dict(name='Kidney.' + l, base='Kidney', lado=l, espejo=False, tej='rinon', capa='organos', v=v.astype('f4'), n=n.astype('f4'), t=FI.tangente_tubo(v, f0, n).astype('f4'), q=v.astype('f4'), ten=np.zeros(len(v), 'f4'), f0=f0.astype('u4'), f1=f1.astype('u4')))
CORONA = np.array([0, .0126, 1.7094])
for r in piel:
    # la malla de origen trae un orificio de 9 mm en la coronilla: se cierra con un abanico
    if r['tej'] != 'piel' or np.linalg.norm(r['v'] - CORONA, axis=1).min() > .007: continue
    f = r['f0'].astype(np.int64); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); s = np.sort(e, 1); _, i, c = np.unique(s, axis=0, return_inverse=True, return_counts=True); b = e[c[i.reshape(-1)] == 1]
    m = r['v'][b]; b = b[(np.linalg.norm(m - CORONA, axis=2) < .0075).all(1) & ~(np.abs(m[:, :, 0]) < 1e-4).all(1)]
    if len(b) == 0: continue
    k = len(r['v']); j = b[0, 0]
    for x in ('v', 'n', 't', 'q', 'ten'): r[x] = np.concatenate([r[x], r[x][j:j + 1]])
    r['v'][k] = CORONA; r['n'][k] = [0, 0, 1]; r['f0'] = np.concatenate([f, np.stack([b[:, 1], b[:, 0], np.full(len(b), k)], 1)]).astype('u4'); print('corona', r['base'], r['lado'], len(b))
R += piel
den = np.load(S.D + 'pelo.npz')['den']
from scipy.spatial import cKDTree
pd = np.load(S.D + 'piel_densa.npz'); tr = cKDTree(pd['v'])
for r in R:
    if r['tej'] == 'piel':
        # sin pliegue, el canal «ten» guarda la densidad de pelo
        j = tr.query(r['v'])[1]; sin = r['q'][:, 2] < .004; r['ten'] = np.where(sin, den[j], r['ten']).astype('f4')

# --- oclusión: cada grupo solo se oscurece con lo que normalmente se ve con él
rng = np.random.default_rng(3); NR = 72
i = np.arange(NR) + .5; ph = np.pi * (1 + 5 ** .5) * i; ct = np.sqrt(1 - i / NR); HEM = np.stack([np.sqrt(1 - ct ** 2) * np.cos(ph), np.sqrt(1 - ct ** 2) * np.sin(ph), ct], 1)  # coseno
def escena(fl):
    sc = o3d.t.geometry.RaycastingScene()
    for r in R:
        if not fl(r): continue
        sc.add_triangles(T(r['v']), T(r['f0']))
        if r['espejo']: sc.add_triangles(T(r['v'] * np.float32([-1, 1, 1])), T(r['f0'][:, ::-1].copy()))
    return sc
def ocluir(sc, v, n, alcance):
    s = np.where(np.abs(n[:, 2:3]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]])); a = np.cross(s, n); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); b = np.cross(n, a)
    d = HEM[None, :, :1] * a[:, None] + HEM[None, :, 1:2] * b[:, None] + HEM[None, :, 2:] * n[:, None]; o = np.broadcast_to((v + n * .0004)[:, None], d.shape)
    t = sc.cast_rays(T(np.concatenate([o, d], -1).reshape(-1, 6).astype('f4')))['t_hit'].numpy().reshape(-1, NR)
    return np.clip(t / alcance, 0, 1).__pow__(.6).mean(1), np.isinf(t).mean(1)
GR = [('esqueleto', lambda r: r['capa'] == 'esqueleto', lambda r: r['capa'] == 'esqueleto', .12),
      ('articulaciones', lambda r: r['capa'] == 'articulaciones', lambda r: r['capa'] in ('esqueleto', 'articulaciones'), .08),
      ('encefalo', lambda r: r['tej'] in ('corteza', 'blanca', 'nucleo', 'liquido'), lambda r: r['tej'] == 'corteza', .03),
      ('nervios', lambda r: r['tej'] == 'nervio' or r['capa'] == 'nervios' and r['tej'] == 'arteria', lambda r: r['tej'] == 'nervio', .04),
      ('vasos', lambda r: r['capa'] in ('vasos', 'linfa'), lambda r: r['capa'] == 'vasos', .05),
      ('organos', lambda r: r['capa'] == 'organos', lambda r: r['capa'] == 'organos' or r['tej'] == 'corazon', .09),
      ('musculos', lambda r: r['tej'] in ('musculo',) or r['capa'] == 'superficiales', lambda r: r['capa'] in ('superficiales', 'esqueleto'), .10),
      ('fascias', lambda r: r['capa'] == 'fascias', lambda r: r['capa'] == 'fascias' and r['tej'] != 'bursa', .06),
      ('piel', lambda r: r['capa'] == 'piel', lambda r: r['capa'] == 'piel', .10)]
for g, quien, tapa, alc in GR:
    sc = escena(tapa); L = [r for r in R if quien(r)]; v = np.concatenate([r['v'] for r in L]).astype(float); n = np.concatenate([r['n'] for r in L]).astype(float)
    ao = np.zeros(len(v)); ex = np.zeros(len(v))
    for a in range(0, len(v), 60000): ao[a:a + 60000], ex[a:a + 60000] = ocluir(sc, v[a:a + 60000], n[a:a + 60000], alc)
    k = 0
    for r in L: r['ao'] = ao[k:k + len(r['v'])]; r['ex'] = ex[k:k + len(r['v'])]; k += len(r['v'])
    log(g, len(v), round(float(ao.mean()), 2))
for r in R:
    if r['capa'] == 'superficiales':
        visto = float((r['ex'] > .22).mean()); r['capa'] = 'superficiales' if visto > .16 else 'profundos'
log('profundos', sorted(r['base'] for r in R if r['capa'] == 'profundos' and r['tej'] == 'musculo')[:400:9])

# --- archivos
ARCH = dict(piel='piel', superficiales='musculos', profundos='musculos', esqueleto='huesos', articulaciones='huesos', organos='organos', linfa='organos', vasos='vasos', nervios='nervios', fascias='fascias')
ORD = ['piel', 'musculos', 'huesos', 'organos', 'vasos', 'nervios', 'fascias']
R.sort(key=lambda r: (ORD.index(ARCH[r['capa']]), S.C[r['capa']], S.T[r['tej']], r['name']))
for r in R:
    if r['base'] == 'Eyeball': r['arch'] = 'piel'
R.sort(key=lambda r: ORD.index(r.get('arch', ARCH[r['capa']])))


def senal(v, n, c, tej):
    """Punto de la superficie que se señala y, en piel y uñas, el lado desde el que se ven de frente."""
    fuera = v * [1, 1, 0] + [0, .01, 0]; fuera = fuera / (np.linalg.norm(fuera, axis=1, keepdims=True) + 1e-9); d = np.linalg.norm(v - c, axis=1)
    p = v[np.argmax((n * fuera).sum(1) * .5 - d / (d.max() + 1e-9))]; m = n.mean(0); m = m / (np.linalg.norm(m) + 1e-9)
    return dict(p=p, yaw=int(np.arctan2(m[0], -m[1]) / (2 * np.pi) * 254 % 254) + 1 if tej in ('piel', 'una') else 0, pitch=int(np.clip(np.arcsin(m[2]) / np.pi * 200 + 100, 0, 200)))


META, tam, idn = [], {}, 1
for arch in ORD:
    L = [r for r in R if r.get('arch', ARCH[r['capa']]) == arch]; tabla, pos, nor, tan, ao, ten, qs, i0, i1 = ([] for _ in range(9))
    for r in L:
        fib = r['tej'] in ('musculo', 'tendon', 'ligamento'); ap = r['tej'] in ('piel', 'una', 'esclera')
        p = cu(r['v']); q = np.clip(np.round(r['q'] * 65535), 0, 65535).astype(np.int64) if ap else np.zeros_like(p)
        fl = (1 if r['espejo'] else 0) | (2 if fib else 0) | (4 if r['tej'] == 'esclera' else 0)
        a, b = r['f0'], r['f1']; ca, cb = indices(a), lejos(b)
        tabla.append([idn, S.T[r['tej']], fl, len(p), len(a) * 3, len(b) * 3]); i0.append(ca); i1.append(cb)
        pos.append(p); nor.append(np.round(octa(r['n']) * 2047).astype(np.int64)); tan.append(np.round(octa(r['t']) * 127).astype(np.int64)); ao.append(np.round(r['ao'] * 255)); ten.append(np.round(np.clip(r['ten'], 0, 1) * 255)); qs.append(q)
        for m in ((0, 1) if r['espejo'] else (0,)):
            w = r['v'] * ([-1, 1, 1] if m else 1); lo, hi = w.min(0), w.max(0); c = (lo + hi) / 2
            META.append(dict(id=idn, base=r['base'], lado=('l', 'r')[m] if r['espejo'] else r['lado'], tej=S.T[r['tej']], capa=S.C[r['capa']], c=c, r=float(np.linalg.norm(w - c, axis=1).max()), **senal(w, r['n'] * ([-1, 1, 1] if m else 1), c, r['tej']))); idn += 1
    raw, gz = guardar(os.path.join(OUT, arch + '.gz.bin'), codificar(tabla, pos, nor, tan, ao, ten, qs, i0, i1)); tam[arch] = [len(L), sum(x[3] for x in tabla), sum(x[4] for x in tabla) // 3, raw, gz]
    log(arch, tam[arch])
print('total gz', sum(x[4] for x in tam.values()), 'ids', idn - 1)

# --- pelo
z = np.load(S.D + 'pelo.npz'); P, C = z['p'], z['c']; q = cu(P.reshape(-1, 3)).reshape(P.shape); planos = b''
for c in range(3):
    d = np.diff(q[:, :, c], axis=1, prepend=0); d[1:, 0] = np.diff(q[:, 0, c]); d = (d + 32768) % 65536 - 32768; w = (((d << 1) ^ (d >> 15)) & 0xFFFF).astype(np.uint16).T.reshape(-1); planos += (w & 255).astype(np.uint8).tobytes() + (w >> 8).astype(np.uint8).tobytes()
raw = np.array([0x504D5548, len(P), P.shape[1], 0], '<u4').tobytes() + C.tobytes() + planos; print('pelo', *guardar(os.path.join(OUT, 'pelo.gz.bin'), raw), np.bincount(C))
pickle.dump(META, open(S.D + 'meta.pkl', 'wb'))
json.dump([dict(id=m['id'], base=m['base'], lado=m['lado'], tej=m['tej'], capa=m['capa'], c=[round(float(x), 4) for x in m['c']], r=round(m['r'], 4), p=[round(float(x), 4) for x in m['p']], yaw=m['yaw'], pitch=m['pitch']) for m in META], open(os.path.join(RAIZ, 'work', 'meta.json'), 'w'))
