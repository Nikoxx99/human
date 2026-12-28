"""Vista rápida por trazado de rayos: ver.py geom.pkl salida.png ang cx cy cz alto [filtro] [modo fibra|normal|ao|tejido]"""
import sys, re, pickle, numpy as np, open3d as o3d
from PIL import Image
pk, out, ang, cx, cy, cz, alto = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:8])
fil = sys.argv[8] if len(sys.argv) > 8 else ''; modo = sys.argv[9] if len(sys.argv) > 9 else 'fibra'
R = pickle.load(open(pk, 'rb'))
V, F, N, Q, T, X, A, I = [], [], [], [], [], [], [], []; k = 0
for i, r in enumerate(R):
    if fil and not re.search(fil, r['capa'] + ' ' + r['tej'] + ' ' + r['name']): continue
    for m in ((0, 1) if r['espejo'] else (0,)):
        s = np.array([-1, 1, 1]) if m else 1
        V.append(r['v'] * s); N.append(r['n'] * s); Q.append(r['q'] * s); T.append(r['t'] * s); X.append(r['ten']); A.append(r.get('ao', np.ones(len(r['v'])))); I.append(np.full(len(r['f0']), i))
        F.append(r['f0'].astype(np.int64) + k); k += len(r['v'])
V, F, N, Q, T, X, A, I = map(np.concatenate, (V, F, N, Q, T, X, A, I))
print(len(F), 'tri')
sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(o3d.core.Tensor(V.astype('f4')), o3d.core.Tensor(F.astype('u4')))
H, W = 1000, 1000; a = np.radians(ang)
D = np.array([np.sin(a), np.cos(a), 0.]); R_ = np.array([np.cos(a), -np.sin(a), 0.]); U = np.array([0, 0, 1.])
y, x = np.mgrid[0:H, 0:W]; sx = (x / W - .5) * alto; sy = (.5 - y / H) * alto
O = np.array([cx, cy, cz]) - D * 3 + sx[..., None] * R_ + sy[..., None] * U
h = sc.cast_rays(o3d.core.Tensor(np.concatenate([O, np.broadcast_to(D, O.shape)], -1).astype('f4')))
t = h['t_hit'].numpy(); p = h['primitive_ids'].numpy(); uv = h['primitive_uvs'].numpy(); ok = np.isfinite(t); p = np.where(ok, p, 0).astype(np.int64)
b = np.stack([1 - uv.sum(-1), uv[..., 0], uv[..., 1]], -1); f = F[p]
g = lambda x: (x[f] * (b[..., None] if x.ndim == 2 else b)).sum(2)
n = g(N); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
def ruido(P):
    i = np.floor(P).astype(np.int64); w = P - i; w = w * w * (3 - 2 * w); r = 0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2]); j = i + d
        hsh = (np.sin((j * [127.1, 311.7, 74.7]).sum(-1)) * 43758.5453) % 1
        r = r + hsh * np.prod(np.where(d, w, 1 - w), -1)
    return r
L = np.array([-.4, -.7, .6]); L /= np.linalg.norm(L); L = R_ * L[0] + D * L[1] + U * L[2]
lam = np.clip((n * L).sum(-1), 0, 1) * .8 + .25
c = np.ones((H, W, 3))
if modo == 'fibra':
    q = g(Q); s = ruido(q * 1100) * .5 + ruido(q * 420) * .5; tn = np.clip(g(X), 0, 1)
    c = np.array([.45, .08, .06]) * (1 - tn[..., None]) + np.array([.85, .8, .7]) * tn[..., None]; c = c * (.45 + s[..., None] * 1.1)
if modo == 'ao': c = c * g(A)[..., None]; lam = 1 * np.ones_like(lam)
if modo == 'tejido': c = np.random.RandomState(3).rand(len(R), 3)[I[p]] * .8 + .2
im = np.where(ok[..., None], c * lam[..., None], .12)
Image.fromarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(out)
