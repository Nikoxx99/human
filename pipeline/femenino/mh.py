"""Cuerpos adultos de MakeHuman (CC0): malla base, formas masculina y femenina, articulaciones y pesos del esqueleto."""
import json, os, numpy as np
D = os.path.expanduser('~/human-geo/f/mh/')
E = np.array([[1., 0, 0], [0, 0, -1.], [0, 1., 0]])  # de «y arriba, z al frente» a «z arriba, −y al frente»


def objetivo(ruta, n):
    d = np.zeros((n, 3))
    for l in open(D + 'targets/macrodetails/' + ruta + '.target'):
        if l[0] in '#\n' or not l.strip(): continue
        a = l.split(); d[int(a[0])] = [float(x) for x in a[1:4]]
    return d


def leer():
    v, caras, grupo, g = [], [], {}, ''
    for l in open(D + '3dobjs/base.obj'):
        a = l.split()
        if not a: continue
        if a[0] == 'v': v.append([float(x) for x in a[1:4]])
        elif a[0] == 'g': g = a[1]
        elif a[0] == 'f':
            i = [int(x.split('/')[0]) - 1 for x in a[1:]]; grupo.setdefault(g, set()).update(i)
            if g == 'body': caras += [[i[0], i[1], i[2]], [i[0], i[2], i[3]]] if len(i) == 4 else [i]
    return np.array(v), np.array(caras), {k: np.array(sorted(x)) for k, x in grupo.items()}


def forma(v, sexo, prop=0., alto=0.):
    n = len(v); s = f'{sexo}-young-averagemuscle-averageweight'
    w = v + objetivo(f'universal-{s}', n) + objetivo(f'caucasian-{sexo}-young', n)
    if prop: w = w + prop * objetivo(f'proportions/{s}-idealproportions', n)
    if alto: w = w + alto * objetivo(f'height/{s}-maxheight', n)
    return w


def cargar(prop=0.):
    """(caras, hombre, mujer, articulaciones de cada uno), en metros."""
    v, f, g = leer(); J = [k for k in g if k.startswith('joint')]
    out = [f]
    for s in ('male', 'female'):
        w = forma(v, s, prop) @ E.T * .1; w[:, 2] -= w[g['body'], 2].min()
        out.append((w, {k[6:]: w[g[k]].mean(0) for k in J}))
    return out[0], out[1], out[2], g['body']


def pesos(n):
    W = json.load(open(D + 'rigs/default_weights.mhw'))['weights']; return {b: (np.array([int(x[0]) for x in L]), np.array([x[1] for x in L])) for b, L in W.items()}


if __name__ == '__main__':
    f, (m, jm), (w, jw), cu = cargar()
    for n, x, j in (('hombre', m, jm), ('mujer', w, jw)):
        b = x[cu]; h = np.ptp(b[:, 2]); print(n, 'alto', round(h, 3), {k: j[k].round(3).tolist() for k in ('l-shoulder', 'l-elbow', 'l-hand', 'l-upper-leg', 'l-knee', 'l-ankle', 'neck', 'l-eye', 'mouth')})
