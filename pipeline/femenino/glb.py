"""Lee las mallas de un .glb sin compresión, ya en los ejes del atlas (z arriba, −y al frente)."""
import json, struct, numpy as np
TIPO = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def leer(ruta):
    b = open(ruta, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bi = b[28 + n:]
    def acc(i):
        a = j['accessors'][i]; w = j['bufferViews'][a['bufferView']]; k = N[a['type']]; t = np.dtype(TIPO[a['componentType']]); o = w.get('byteOffset', 0) + a.get('byteOffset', 0); s = w.get('byteStride') or t.itemsize * k
        return np.ndarray((a['count'], k), t, bi, o, (s, t.itemsize)).copy()
    out = {}
    def nodo(i, m):
        x = j['nodes'][i]; l = np.eye(4)
        if 'matrix' in x: l = np.array(x['matrix']).reshape(4, 4).T
        else:
            q = x.get('rotation', [0, 0, 0, 1]); a, b_, c, d = q; r = np.array([[1 - 2 * (b_ * b_ + c * c), 2 * (a * b_ - c * d), 2 * (a * c + b_ * d)], [2 * (a * b_ + c * d), 1 - 2 * (a * a + c * c), 2 * (b_ * c - a * d)], [2 * (a * c - b_ * d), 2 * (b_ * c + a * d), 1 - 2 * (a * a + b_ * b_)]])
            l[:3, :3] = r * x.get('scale', [1, 1, 1]); l[:3, 3] = x.get('translation', [0, 0, 0])
        m = m @ l
        if 'mesh' in x:
            M = j['meshes'][x['mesh']]; V, F, k = [], [], 0
            for p in M['primitives']: v = acc(p['attributes']['POSITION']).astype(float); V.append(v); F.append(acc(p['indices']).reshape(-1, 3).astype(np.int64) + k); k += len(v)
            v = np.concatenate(V) @ m[:3, :3].T + m[:3, 3]; out[M['name']] = (np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1), np.concatenate(F))
        for c in x.get('children', []): nodo(c, m)
    for i in j['scenes'][j.get('scene', 0)]['nodes']: nodo(i, np.eye(4))
    return out
