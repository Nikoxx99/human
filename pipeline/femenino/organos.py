"""Órganos femeninos: reacomoda vejiga y asas intestinales, y añade útero, anexos, vagina, sus vasos y ligamentos, y la mama."""
import os, pickle, re, numpy as np, open3d as o3d
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
import malla as G, fibras as FI, glb, molde as M
D = M.SAL + 'd/'; HRA = M.SAL + 'hra/'; T = o3d.core.Tensor
A = np.array
esc = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
ruido = lambda p, k, s=0: sum(np.sin(p @ d * k * f + s + j * 1.7) / f for j, (d, f) in enumerate(zip(A([[.8, .5, .33], [-.4, .75, .5], [.3, -.55, .78], [.9, -.1, -.42], [-.2, .3, .93]]), (1, 1.3, 1.7, 2.3, 2.9)))) / 3


def curva(p, n):
    """Catmull-Rom centrípeta por los puntos dados, a paso constante."""
    p = A(p, float); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]; t = np.linspace(0, 1, 40, endpoint=i == len(q) - 3)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    x = np.concatenate(out); s = np.concatenate([[0], np.linalg.norm(np.diff(x, axis=0), axis=1).cumsum()]); k = np.linspace(0, s[-1], n)
    return np.stack([np.interp(k, s, x[:, i]) for i in range(3)], 1)


def tubo(eje, a, b=None, m=20, lateral=None, onda=None):
    """Tubo de sección elíptica a×b sobre un eje; `lateral` fija la dirección del semieje a. Los extremos se cierran."""
    n = len(eje); a = np.broadcast_to(a, n); b = a if b is None else np.broadcast_to(b, n); t = np.gradient(eje, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    if lateral is None:
        u = np.zeros((n, 3)); k = np.eye(3)[np.abs(t[0]).argmin()]
        for i in range(n): k = k - t[i] * (k @ t[i]); k = k / np.linalg.norm(k); u[i] = k
    else: u = np.broadcast_to(A(lateral, float), (n, 3)); u = u - t * (u * t).sum(1, keepdims=True); u = u / np.linalg.norm(u, axis=1, keepdims=True)
    w = np.cross(t, u); th = np.arange(m) * 2 * np.pi / m; r = np.ones((n, m)) if onda is None else onda(np.linspace(0, 1, n)[:, None], th[None])
    v = eje[:, None] + (a[:, None] * np.cos(th) * r)[..., None] * u[:, None] + (b[:, None] * np.sin(th) * r)[..., None] * w[:, None]
    i, j = np.mgrid[0:n - 1, 0:m]; k = (j + 1) % m; q = lambda i, j: i * m + j; f = np.concatenate([np.stack([q(i, j), q(i, k), q(i + 1, k)], -1), np.stack([q(i, j), q(i + 1, k), q(i + 1, j)], -1)]).reshape(-1, 3)
    v = np.concatenate([v.reshape(-1, 3), eje[[0, -1]]]); c0, c1 = n * m, n * m + 1; j = np.arange(m); f = np.concatenate([f, np.stack([np.full(m, c0), (j + 1) % m, j], 1), np.stack([np.full(m, c1), (n - 1) * m + j, (n - 1) * m + (j + 1) % m], 1)])
    d = np.concatenate([np.repeat(t, m, 0), t[[0, -1]]]); return v, f if G.volumen(v, f) > 0 else f[:, ::-1], d


punta = lambda n, i=.06, f=.06: np.sqrt(np.clip(np.minimum(np.linspace(0, 1, n) / i, (1 - np.linspace(0, 1, n)) / f), 1e-3, 1))


def une(*p):
    k = 0; V, F, S = [], [], []
    for v, f, d in p: V.append(v); F.append(f + k); S.append(d); k += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(S)


def reg(nombre, lado, espejo, tej, capa, v, f, d=None, e=.00005, menos=.0004):
    v, f, d = G.compactar(v, f, *([d] if d is not None else [np.zeros_like(v)])); n = G.normales(v, f)
    if not np.abs(d).sum(): d = FI.tangente_tubo(v, f, n)
    d = d - n * (d * n).sum(1, keepdims=True); mal = np.linalg.norm(d, axis=1) < 1e-6; d[mal] = np.cross(n[mal], [1, .1, .2]); d /= np.linalg.norm(d, axis=1, keepdims=True)
    f0 = G.simplificar(v, f, e, n, [e * 5] * 3); v, f0, n, d = G.compactar(v, f0, n, d); f0, o, _ = G.ordenar(len(v), f0); v, n, d = v[o], n[o], d[o]; f1 = G.simplificar(v, f0, menos, n, [.0012] * 3); f1 = f1 if len(f1) else f0
    return dict(name=nombre + ('.' + lado if lado else ''), base=nombre, lado=lado, espejo=espejo, tej=tej, capa=capa, v=v.astype('f4'), n=n.astype('f4'), t=d.astype('f4'), q=v.astype('f4'), ten=np.full(len(v), 1. if tej == 'tendon' else 0., 'f4'), f0=f0.astype('u4'), f1=f1.astype('u4'), src=0)


# --- lo que ya estaba
def vejiga(p):
    """Vejiga más baja y corta: el útero ocupa el espacio detrás y encima."""
    w = esc(.925, .876, p[:, 2]) * esc(.055, .047, p[:, 1]) * esc(.058, .045, np.abs(p[:, 0])); q = p.copy(); q[:, 0] *= .88
    q[:, 1] = -.04 + (p[:, 1] + .04) * .55; q[:, 2] = .8325 + (np.minimum(p[:, 2], .9) - .832) * .6; return p + (q - p) * w[:, None]


def asas(p):
    """El sigmoide y las últimas asas de yeyuno suben para apoyarse sobre el útero."""
    q = p.copy(); w = esc(.052, .028, p[:, 1]); z = p[:, 2]; q[:, 2] += np.where(z < .945, (.945 - z) * .5, 0) * w; return q


def labio(p):
    """Las ramas que en el hombre bajan al escroto terminan en el labio mayor."""
    q = p.copy(); b = np.maximum(.822 - p[:, 2], 0); q[:, 2] += b * .7; q[:, 1] += b * .17; return q


MUEVE = [(re.compile(r'^(Urinary bladder|Ureter|Lateral vesical nodes|Postvesical nodes|Prevesical nodes)'), vejiga), (re.compile(r'colon$|taenia$|^Jejunum|^Ileum|^Sigmoid|anorectal artery|^Mesocolon', re.I), asas),
         (re.compile(r'^Genital branch|external pudendal', re.I), labio)]


def pelvis_organos():
    R = []; l = lambda *a, **k: R.append(reg(*a, **k)); X = [1, 0, 0]
    # útero en anteversión: del orificio externo al fondo
    n = 90; e = curva([(0, .0245, .8465), (0, .019, .8565), (0, .010, .8665), (0, -.004, .8765), (0, -.018, .8845), (0, -.031, .8905)], n); s = np.linspace(0, 1, n)
    cie = np.sqrt(np.clip(1 - np.clip((s - .80) / .20, 0, 1) ** 2, 0, 1)); ini = np.sqrt(np.clip(1 - np.clip((.10 - s) / .10, 0, 1) ** 2, .02, 1))
    a = np.interp(s, [0, .16, .34, .5, .7, .84, 1], [.0118, .0124, .0108, .0150, .0215, .0245, .0245]); b = np.interp(s, [0, .16, .34, .5, .7, .84, 1], [.0108, .0114, .0100, .0128, .0158, .0165, .0165]); k = np.ones(9) / 9
    a, b = (np.convolve(np.pad(x, 4, 'edge'), k, 'valid') for x in (a, b)); cuerno = lambda s, t: 1 + .10 * np.exp(-((s - .84) / .05) ** 2) * np.abs(np.cos(t)) ** 14
    v, f, d = tubo(e, a * cie * ini + 1e-5, b * cie * ini + 1e-5, 72, X, cuerno); v = v + G.normales(v, f) * (ruido(v, 210) * .00035)[:, None]
    # orificio externo: una hendidura transversal
    o = e[0]; h = v - o; ax = e[4] - e[0]; ax /= np.linalg.norm(ax); r2 = (h[:, 0] / .0038) ** 2 + (((h - (h @ ax)[:, None] * ax)[:, 1:] ** 2).sum(1) / .0013 ** 2); v = v + ax * (.0035 * np.exp(-r2) * (h @ ax < .004))[:, None]
    sc = (v - e[int(n * .33)]) @ (e[int(n * .34)] - e[int(n * .32)]); q = sc[f].mean(1) < 0
    for nom, m in (('Cervix of uterus', q), ('Uterus', ~q)): x = G.compactar(v, f[m], d); l(nom, '', False, 'mucosa' if nom[0] == 'C' else 'visceral', 'organos', *x)
    # vagina: aplanada de delante atrás, abraza el cuello
    n = 70; e = curva([(0, -.0125, .806), (0, -.004, .818), (0, .007, .8295), (0, .0185, .8405), (0, .0265, .8505), (0, .0295, .8580)], n); s = np.linspace(0, 1, n); v, f, d = tubo(e, np.interp(s, [0, .2, .7, 1], [.0085, .0115, .0140, .0145]) * punta(n, .03, .10), np.interp(s, [0, .2, .6, .85, 1], [.0052, .0050, .0066, .0112, .0116]) * punta(n, .03, .10), 56, X)
    v = v + G.normales(v, f) * (np.sin(np.r_[np.repeat(s, 56), 0, 1] * 2 * np.pi * 21) * .00007 + ruido(v, 260) * .0003)[:, None]; l('Vagina', '', False, 'mucosa', 'organos', v, f, d)
    e = curva([(0, -.0085, .8355), (0, -.0125, .826), (0, -.0175, .816), (0, -.0215, .8075)], 40); l('Urethra', '', False, 'vejiga', 'organos', *tubo(e, .0036 * punta(40, .02, .05), None, 24))
    # tejido eréctil, pegado a la rama isquiopúbica
    e = curva([(.0365, .012, .8105), (.0265, .000, .8135), (.0165, -.0125, .8185), (.0075, -.0245, .8260), (.0022, -.0325, .8310)], 50); s = np.linspace(0, 1, 50); l('Crus of clitoris', 'l', True, 'mucosa', 'organos', *tubo(e, np.interp(s, [0, .4, 1], [.0026, .0034, .0026]) * punta(50), None, 20))
    e = curva([(0, -.0300, .8290), (0, -.0365, .8310), (0, -.0420, .8270), (0, -.0425, .8200)], 40); l('Body of clitoris', '', False, 'mucosa', 'organos', *tubo(e, .0042 * punta(40, .12, .18), .0034 * punta(40, .12, .18), 28, X))
    e = curva([(.0045, -.0285, .8175), (.0105, -.0180, .8135), (.0150, -.0070, .8100), (.0155, .0010, .8085)], 46); s = np.linspace(0, 1, 46); l('Bulb of vestibule', 'l', True, 'mucosa', 'organos', *tubo(e, np.interp(s, [0, .7, 1], [.0020, .0050, .0052]) * punta(46, .05, .16), np.interp(s, [0, .7, 1], [.0020, .0066, .0068]) * punta(46, .05, .16), 24))
    # ovario
    m = o3d.geometry.TriangleMesh.create_sphere(1., 40); v, f, _ = G.soldar(np.asarray(m.vertices), np.asarray(m.triangles), 1e-6); c = A([.0430, .0120, .8885]); u = v.copy()
    v = u * [.0072, .0098, .0155]; g = np.radians(22); v = v @ A([[1, 0, 0], [0, np.cos(g), -np.sin(g)], [0, np.sin(g), np.cos(g)]]).T; v = v * (1 + .045 * ruido(u, 5.) + .018 * ruido(u, 17., 2))[:, None] + c; f = f if G.volumen(v, f) > 0 else f[:, ::-1]; l('Ovary', 'l', True, 'glandula', 'organos', v, f, None, e=.00005)
    # trompa: istmo, ampolla e infundíbulo con fimbrias
    n = 150; e = curva([(.0225, -.0185, .8875), (.0305, -.0165, .8945), (.0385, -.0105, .9015), (.0465, -.0025, .9065), (.0525, .0080, .9065), (.0540, .0180, .9010), (.0510, .0250, .8935)], n); s = np.linspace(0, 1, n); rad = np.interp(s, [0, .3, .55, .78, .86, .93, 1], [.0016, .0018, .0034, .0040, .0032, .0050, .0088]) * (1 + .06 * np.sin(s * 95) * (s > .35))
    g = 60; v, f, d = tubo(e, rad, None, g); V = v[:n * g].reshape(n, g, 3); th = np.arange(g) * 2 * np.pi / g; t = e[-1] - e[-3]; t /= np.linalg.norm(t); dedo = .5 + .5 * np.cos(th * 12 + .8 * np.sin(th * 3)); R_ = V[-1] - e[-1]; largo = (.0010 + .0062 * dedo ** 1.5) * (1 + .35 * np.sin(th * 2 + 1)); afuera = R_ / np.linalg.norm(R_, axis=1, keepdims=True)
    ani = [V[-1] + t * (largo * k)[:, None] + afuera * (.0022 * k * dedo - .0010 * k * k * (1 - dedo))[:, None] for k in np.linspace(.15, 1, 8)]; den = [a_ - afuera * .0007 - t * .0003 for a_ in ani[::-1]] + [e[-i] + (V[-i] - e[-i]) * .72 for i in (1, 6, 12, 20)]; W = np.concatenate([V, A(ani), A(den)]); n2 = len(W); i, j = np.mgrid[0:n2 - 1, 0:g]; k = (j + 1) % g; q = lambda i, j: i * g + j
    f = np.concatenate([np.stack([q(i, j), q(i, k), q(i + 1, k)], -1), np.stack([q(i, j), q(i + 1, k), q(i + 1, j)], -1)]).reshape(-1, 3); W = W.reshape(-1, 3); f = f if ((G.normales(W, f)[:g] * (W[:g] - e[0])).sum() > 0) else f[:, ::-1]; l('Uterine tube', 'l', True, 'visceral', 'organos', W, f, None, e=.00005)
    # ligamentos
    e = curva([(.0225, -.0150, .8840), (.0290, -.0080, .8850), (.0355, -.0010, .8840), (.0400, .0060, .8820)], 40); l('Ligament of ovary', 'l', True, 'ligamento', 'organos', *tubo(e, .0017 * punta(40), None, 18))
    e = curva([(.0225, -.0225, .8855), (.0330, -.0390, .8900), (.0470, -.0500, .8890), (.0580, -.0480, .8810), (.0560, -.0470, .8710), (.0390, -.0515, .8580), (.0290, -.0545, .8410), (.0220, -.0560, .8240)], 110); s = np.linspace(0, 1, 110); l('Round ligament of uterus', 'l', True, 'ligamento', 'organos', *tubo(e, np.interp(s, [0, .5, 1], [.0024, .0018, .0011]) * punta(110, .02, .05), None, 18))
    e = curva([(.0100, .0205, .8600), (.0220, .0330, .8660), (.0310, .0500, .8740), (.0300, .0680, .8830), (.0240, .0800, .8900)], 60); l('Uterosacral ligament', 'l', True, 'ligamento', 'organos', *tubo(e, .0011 * punta(60), .0034 * punta(60), 20, [0, 0, 1]))
    e = curva([(.0405, .0060, .9020), (.0390, -.0010, .9110), (.0405, -.0110, .9250), (.0455, -.0175, .9400), (.0510, -.0140, .9560)], 60); s = np.linspace(0, 1, 60); l('Suspensory ligament of ovary', 'l', True, 'fascia', 'fascias', *tubo(e, .0012, np.interp(s, [0, .3, 1], [.0060, .0052, .0040]) * punta(60), 24, [0, 1, 0]))
    # ligamento ancho: del borde del útero a la pared, colgado de la trompa
    n, m = 46, 26; ar = curva([(.0215, -.0190, .8850), (.0305, -.0160, .8925), (.0385, -.0100, .8995), (.0465, -.0020, .9040), (.0510, .0050, .9030)], n); ab = curva([(.0110, .0165, .8580), (.0190, .0180, .8565), (.0290, .0190, .8565), (.0375, .0170, .8620), (.0440, .0125, .8730)], n); me = curva([(.0150, .0010, .8730), (.0240, .0040, .8740), (.0330, .0060, .8760), (.0415, .0070, .8815), (.0485, .0085, .8890)], n)
    t = np.linspace(0, 1, m)[None, :, None]; H = (1 - t) ** 2 * ar[:, None] + 2 * t * (1 - t) * (2 * me - .5 * ar - .5 * ab)[:, None] + t ** 2 * ab[:, None]; i, j = np.mgrid[0:n - 1, 0:m - 1]; q = lambda i, j: i * m + j; f = np.concatenate([np.stack([q(i, j), q(i + 1, j), q(i + 1, j + 1)], -1), np.stack([q(i, j), q(i + 1, j + 1), q(i, j + 1)], -1)]).reshape(-1, 3)
    H = H.reshape(-1, 3); nn = G.normales(H, f); H = H + nn * (ruido(H, 330) * .0005)[:, None]; k = len(H); W = np.concatenate([H + nn * .0004, H - nn * .0004]); ed = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); so = np.sort(ed, 1); _, ii, cc = np.unique(so, axis=0, return_inverse=True, return_counts=True); be = ed[cc[ii.reshape(-1)] == 1]
    f = np.concatenate([f, f[:, ::-1] + k, np.stack([be[:, 1], be[:, 0], be[:, 0] + k], 1), np.stack([be[:, 1], be[:, 0] + k, be[:, 1] + k], 1)]); l('Broad ligament of uterus', 'l', True, 'fascia', 'fascias', W, f)
    # vasos
    def vaso(nom, lado, esp, tej, p, r, ond=0, rama=()):
        n = max(40, len(p) * 14); e = curva(p, n); s = np.linspace(0, 1, n)
        if ond: w = esc(.42, .55, s) * esc(1, .9, s); e = e + np.stack([np.sin(s * 95) * ond * w, np.cos(s * 95) * ond * w, 0 * s], 1)
        P = [tubo(e, np.interp(s, [0, 1], r) * punta(n, .01, .03), None, 14)]
        for q in rama: k = curva(q, 34); P.append(tubo(k, np.linspace(r[1] * .85, r[1] * .45, 34) * punta(34, .02, .08), None, 10))
        l(nom, lado, esp, tej, 'vasos', *une(*P), e=.0001)
    ut = [(.0335, .0140, .9215), (.0400, .0200, .9080), (.0430, .0220, .8900), (.0380, .0210, .8730), (.0270, .0180, .8650), (.0165, .0130, .8655), (.0165, .0040, .8720), (.0215, -.0060, .8790), (.0262, -.0140, .8850), (.0330, -.0070, .8900), (.0370, .0030, .8900)]
    vaso('Uterine artery', 'l', True, 'arteria', ut, (.0015, .0008), .0011, [[(.0190, .0000, .8745), (.0140, -.0060, .8835), (.0060, -.0100, .8945)], [(.0245, -.0110, .8820), (.0190, -.0180, .8950), (.0110, -.0215, .9010)]]); vaso('Uterine vein', 'l', True, 'vena', [A(p) + [.0022, .0024, -.0024] for p in ut[1:]] and [(.0300, .0120, .9400)] + [A(p) + [.0024, .0026, -.0024] for p in ut[:]], (.0021, .0010), .0008)
    vaso('Vaginal artery', 'l', True, 'arteria', [(.0360, .0170, .9170), (.0440, .0260, .8950), (.0400, .0270, .8700), (.0260, .0200, .8500), (.0170, .0110, .8380), (.0150, .0020, .8260), (.0120, -.0060, .8160)], (.0011, .0005))
    pel = [(.0510, -.0140, .9560), (.0455, -.0175, .9400), (.0405, -.0110, .9250), (.0390, -.0010, .9110), (.0405, .0060, .9020), (.0420, .0100, .8980)]; e_ = lambda P, s: [(s * x, y, z) for x, y, z in P]
    for nom, lado, tej, s, alto, r, dx in (('Left ovarian artery', '', 'arteria', 1, [(.0090, -.0340, 1.0960), (.015, -.033, 1.084), (.025, -.029, 1.065), (.035, -.023, 1.048), (.043, -.017, 1.025), (.047, -.0125, 1.002), (.0505, -.0100, .983)], (.0013, .0009), 0), ('Right ovarian artery', '', 'arteria', -1, [(.001, -.034, 1.102), (.010, -.035, 1.083), (.023, -.030, 1.068), (.035, -.023, 1.048), (.043, -.017, 1.025), (.048, -.012, 1.0), (.0505, -.0100, .982)], (.0013, .0009), 0),
                                           ('Left ovarian vein', '', 'vena', 1, [(.013, -.034, 1.112), (.020, -.034, 1.085), (.032, -.029, 1.062), (.040, -.023, 1.042), (.047, -.018, 1.019), (.050, -.014, .996), (.053, -.0115, .980)], (.0019, .0013), .0026), ('Right ovarian vein', '', 'vena', -1, [(.014, -.034, 1.100), (.023, -.033, 1.079), (.033, -.028, 1.059), (.042, -.022, 1.036), (.047, -.017, 1.015), (.051, -.013, .993), (.054, -.011, .973)], (.0019, .0013), .0026)):
        vaso(nom, lado, False, tej, e_(alto + [(x + dx, y + dx * .4, z) for x, y, z in pel], s), r)
    return R


def rayo(sc, x, z, y0, s):
    o = np.stack([x, np.full(len(x), y0), z, 0 * x, np.full(len(x), s), 0 * x], 1).astype('f4'); return y0 + s * sc.cast_rays(T(o))['t_hit'].numpy()


def engorda(v, f, r, h=.0009):
    """La referencia solo trae racimos sueltos: se les da el cuerpo que tiene la glándula."""
    sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(T(v.astype('f4')), T(f.astype('u4'))); lo = v.min(0) - 3 * r; g = [np.arange(lo[i], v[:, i].max() + 3 * r, h) for i in range(3)]; X = np.stack(np.meshgrid(*g, indexing='ij'), -1).astype('f4')
    d = gaussian_filter(sc.compute_distance(T(X)).numpy(), .9); v, f, _, _ = marching_cubes(d - r, 0, spacing=(h,) * 3); v, f = v + lo, f.astype(np.int64); f = f[:, ::-1] if G.volumen(v, f) < 0 else f; return G.suavizar(G.laplaciano(v, f), v, 3), f


def mama(R):
    """Lóbulos, conductos y ligamentos suspensorios de la referencia, llevados al espacio entre el pectoral y la piel."""
    k = np.load(M.SAL + 'molde.npz'); piel = k['piel'] + k['bulto']; sp = o3d.t.geometry.RaycastingScene(); sp.add_triangles(T(piel.astype('f4')), T(k['f'].astype('u4'))); sm = o3d.t.geometry.RaycastingScene()
    for r in R:
        if r['tej'] in ('musculo', 'hueso', 'cartilago') and r['v'][:, 2].max() > 1.1 and r['v'][:, 2].min() < 1.4 and not re.search('Platysma|Deltoid|deltoid|Biceps|biceps', r['name']): sm.add_triangles(T(r['v']), T(r['f0']))
    i = np.linalg.norm(k['bulto'], axis=1) * (piel[:, 0] > 0); sup = np.where(i > i.max() * .5)[0]; N = piel[sup[np.argmin(piel[sup, 1])]]; H = {}
    for a in glb.leer(HRA + '3d-vh-f-mammary-gland-l.glb').items(): H[a[0].replace('VH_F_', '')[:-2]] = a[1]
    c = H['nipple'][0]; c = (c.min(0) + c.max(0)) / 2; fa = o3d.t.geometry.RaycastingScene(); fa.add_triangles(T(H['fat'][0].astype('f4')), T(H['fat'][1].astype('u4'))); print('pezon', N.round(3), 'ref', c.round(3)); L = []
    def lleva(v, aire=.0035, fondo=.0015):
        x, z = v[:, 0] - c[0], v[:, 2] - c[2]; fr = rayo(fa, v[:, 0], v[:, 2], -.3, 1.); at = rayo(fa, v[:, 0], v[:, 2], .3, -1.); bien = np.isfinite(fr) & np.isfinite(at) & (at - fr > .004); X, Z = N[0] + x * .86 - 6 * np.maximum(x, 0) ** 2, N[2] + z * .70
        q = np.where(bien, (v[:, 1] - fr) / np.where(bien, at - fr, 1), .15); s = rayo(sp, X, Z, -.4, 1.); m = rayo(sm, X, Z, -.4, 1.); m = np.where(np.isfinite(m), m, s + .02); s = np.where(np.isfinite(s), s, m - .01); hueco = np.maximum(m - s - aire - fondo, .0004); return np.stack([X, s + aire + np.clip(q, 0, 1) * hueco, Z], 1)
    for nom, de, tej, capa, e, aire in (('Lobes of mammary gland', 'mammary_lobes', 'glandula', 'superficiales', .00016, .008), ('Lactiferous ducts', 'main_lactiferous_ducts', 'encia', 'superficiales', .00007, .0035), ('Suspensory ligaments of breast', 'suspensory_ligaments', 'ligamento', 'superficiales', .00012, .003), ('Adipose tissue of breast', 'fat', 'grasa', 'fascias', .0003, .0025)):
        v, f = H[de]; v, f, _ = G.soldar(v, f, 1e-5); w = lleva(v, aire); w = G.suavizar(G.laplaciano(w, f), w, 3)
        if de == 'mammary_lobes': w, f = engorda(w, f, .0026)
        f = f if G.volumen(w, f) > 0 else f[:, ::-1]; r = reg(nom, 'l', True, tej, capa, w, f, None, e=e); L.append(r); print(nom, len(f), '→', len(r['f0']), len(r['f1']), r['v'].min(0).round(3), r['v'].max(0).round(3))
    return L


if __name__ == '__main__':
    R = pickle.load(open(D + 'geom_campo.pkl', 'rb'))
    for r in R:
        for rx, fn in MUEVE:
            if rx.search(r['base']): r['v'] = fn(r['v'].astype(float)).astype('f4'); r['n'] = G.normales(r['v'].astype(float), r['f0'].astype(np.int64)).astype('f4')
    N = pelvis_organos() + mama(R)
    for r in N: print(r['name'], len(r['f0']), len(r['f1']))
    pickle.dump(R + N, open(D + 'geom.pkl', 'wb'))
