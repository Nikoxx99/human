"""Geometría final de cada pieza, salvo la piel: suavizado, fibras, normales y dos niveles de detalle."""
import sys, re, json, pickle, time, collections, numpy as np
from multiprocessing import Pool
import seleccion as S, malla as G, fibras as FI

ERR = dict(hueso=.00012, cartilago=.00012, diente=.00005, musculo=.00013, tendon=.00012, ligamento=.00014, fascia=.0003, bursa=.0003, grasa=.0003,
           arteria=.00011, vena=.00012, nervio=.0001, corteza=.00012, blanca=.0003, nucleo=.0002, linfa=.00015, encia=.00012, mucosa=.0002, bronquio=.00012)
# Piezas cuyas fibras corren de arriba abajo aunque sus parches digan otra cosa.
VERTICAL = re.compile(r'^(Iliotibial tract|(Lateral|Medial) head of gastrocnemius|Soleus|Platysma|Rectus abdominis|Pyramidalis)')
VAINA = re.compile(r'^(External abdominal oblique|Internal abdominal oblique)')
FIB = {'musculo', 'tendon', 'ligamento'}
TUBO = {'arteria', 'vena', 'nervio', 'bronquio', 'visceral'}


REC = None


def hacer(a):
    p, v, f, m, po, pe, hu = a
    v, f, ok = G.soldar(v, f); m = m[ok]
    if p['base'] in ('White matter of telencephalon',) : pass
    # tendón por vértice
    ten = np.zeros(len(v)); c = np.zeros(len(v))
    for i in range(3): ten += np.bincount(f[:, i], m == 1, len(v)); c += np.bincount(f[:, i], minlength=len(v))
    ten = ten / np.maximum(c, 1) if p['tej'] == 'musculo' else np.zeros(len(v))
    if p['tej'] == 'tendon': ten[:] = 1
    if p['o']['type'] == 'MESH':
        for _ in range(3 if p['tej'] == 'musculo' else 2):
            ed = np.linalg.norm(v[f[:, 0]] - v[f[:, 1]], axis=1)
            if np.median(ed) < .0016 or len(f) > 60000: break
            v, f, ten = G.loop(v, f, ten)
    v, f, ten = G.compactar(v, f, ten)
    if G.volumen(v, f) < 0 and p['tej'] not in ('fascia',): f = f[:, ::-1]
    if VAINA.match(p['base']) and REC is not None:
        # La vaina anterior se abre por la línea semilunar para dejar ver el recto abdominal.
        x = np.abs(v[:, 0]); lim = np.interp(v[:, 2], REC[0], REC[1], left=-1, right=-1); fr = v[:, 1] < REC[2]
        d = np.where(fr, x - lim, 1.)
        ten = np.maximum(ten, np.clip(1 - (d - .002) / .012, 0, 1) * (lim > 0))
        v, f, ten = G.recortar(v, f, d, ten); v, f, ten = G.compactar(v, f, ten)
    n = G.normales(v, f)
    q = v.copy(); u = np.zeros(len(v))
    if p['tej'] in FIB:
        if VERTICAL.match(p['base']):
            z = v[:, 2]; h = np.ptp(z); po, pe, hu = v[z > z.max() - h * .03], v[z < z.min() + h * .03], []
        t, q, u = FI.musculo(v, f, po, pe, hu)
        if p['tej'] == 'musculo': ten = G.suavizar(G.laplaciano(v, f), ten, 5)
    else:
        t = FI.tangente_tubo(v, f, n)
    e = ERR.get(p['tej'], .00018)
    # peso de normales y de la etiqueta de fibra
    at = [n]; w = [e * 5] * 3
    if p['tej'] in FIB: at += [q, ten[:, None]]; w += [.08] * 3 + [e * 5]
    at = np.concatenate(at, 1)
    f0 = G.simplificar(v, f, e, at, w)
    if len(f0) == 0: f0 = f
    v, f0, n, t, q, ten, u = G.compactar(v, f0, n, t, q, ten, u)
    f0, orden, _ = G.ordenar(len(v), f0)
    v, n, t, q, ten, u = v[orden], n[orden], t[orden], q[orden], ten[orden], u[orden]
    f1 = G.simplificar(v, f0, max(.0009, e * 5), n, [.0012] * 3)
    if len(f1) == 0: f1 = f0
    a_ = np.ascontiguousarray(f1.reshape(-1), np.uint32); o_ = np.zeros_like(a_)
    G.mo.optimize_vertex_cache(o_, a_, vertex_count=len(v)); f1 = o_.reshape(-1, 3)
    return dict(name=p['name'], base=p['base'], lado=p['lado'], espejo=p['espejo'], tej=p['tej'], capa=p['capa'],
                v=v.astype('f4'), n=n.astype('f4'), t=t.astype('f4'), q=q.astype('f4'), ten=ten.astype('f4'), f0=f0.astype('u4'), f1=f1.astype('u4'), src=p['o']['fn'])


def seguro(a):
    t = time.time()
    try: r = hacer(a)
    except Exception as x:
        import traceback; return ('ERR', a[0]['name'], repr(x), traceback.format_exc()[-400:])
    r['seg'] = time.time() - t
    return r


if __name__ == '__main__':
    filtro = sys.argv[1] if len(sys.argv) > 1 else ''
    V, F, M, J = S.cargar(); P = S.piezas(V, J)
    parches = collections.defaultdict(list)
    for o in J:
        k = re.match(r'^(.*)\.([oe])(\d*)([lr]?)$', o['name'])
        if k and o['cols'][0][0] == '2' and o['vn']: parches[k[1], k[2], k[4] or ''].append(V[o['v0']:o['v0'] + o['vn']])
    nombres = {p['base'] for p in P}
    hu = [(k[1], k[2], np.concatenate(x)) for k, x in parches.items() if k[0] not in nombres]
    ra = next(o for o in J if o['name'] == 'Rectus abdominis muscle.l'); w = V[ra['v0']:ra['v0'] + ra['vn']]
    zz = np.linspace(w[:, 2].min(), w[:, 2].max(), 24); REC = (zz, np.array([np.abs(w[np.abs(w[:, 2] - z) < .012][:, 0]).max() for z in zz]), float(np.median(w[:, 1])) + .05)
    print('recto', np.round(REC[1], 3), round(REC[2], 3))
    T = []
    for p in P:
        if filtro and not re.search(filtro, p['tej'] + ' ' + p['name']): continue
        o = p['o']; v = V[o['v0']:o['v0'] + o['vn']]
        g = lambda t: (lambda x: np.concatenate(x) if x else None)(parches.get((p['base'], t, p['lado']), []) + parches.get((p['base'], t, ''), []))
        cerca = [(t, c) for t, l, c in hu if l in (p['lado'], '') and (c.min(0) < v.max(0) + .004).all() and (c.max(0) > v.min(0) - .004).all()] if p['tej'] == 'musculo' else []
        T.append((p, v, F[o['f0']:o['f0'] + o['fn']], M[o['f0']:o['f0'] + o['fn']], g('o'), g('e'), cerca))
    T.sort(key=lambda a: -len(a[2]))
    t0 = time.time(); R = []; fallas = []
    with Pool(12) as pool:
        for r in pool.imap_unordered(seguro, T, chunksize=1):
            if isinstance(r, tuple): fallas.append(r); continue
            R.append(r)
    print('fallas', len(fallas), [(x[1], x[2]) for x in fallas[:6]], fallas[0][3] if fallas else '')
    R.sort(key=lambda r: (S.C[r['capa']], r['tej'], r['name']))
    c = collections.defaultdict(lambda: [0] * 5)
    for r in R:
        x = c[r['capa'], r['tej']]; m = 2 if r['espejo'] else 1
        x[0] += 1; x[1] += len(r['f0']); x[2] += len(r['f1']); x[3] += len(r['v']); x[4] += len(r['f0']) * m
    for k, x in c.items(): print(*k, x)
    print('total', [sum(x[i] for x in c.values()) for i in range(5)], round(time.time() - t0), 's', sorted(((round(r['seg'], 1), r['name']) for r in R), reverse=True)[:5])
    pickle.dump(R, open(S.D + ('geom.pkl' if not filtro else 'geom_prueba.pkl'), 'wb'))
