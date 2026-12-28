"""Empaqueta los dioramas microscópicos con el mismo formato del cuerpo: cada parte es una pieza y el color va en los canales de fibra."""

import json
import os
from multiprocessing import Pool
from pathlib import Path

import malla as G
import numpy as np
from codec import codificar, guardar, indices, octa

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(RAIZ, "assets", "datos")
N = ["musculo", "hueso", "piel", "nervio", "arteria", "alveolo"]


# The low five bits of distance from 0/255 store film gloss and diffuse wrap.
# Keep alignment close to its binary value for the lightweight shader.
FINISH = {
    "hueso": (0, 0),
    "piel": (1, 1),
    "tendon": (2, 1),
    "musculo": (3, 2),
    "organo": (4, 2),
    "nervio": (4, 1),
    "arteria": (5, 2),
    "vena": (5, 2),
    "grasa": (4, 3),
    "membrana": (5, 3),
    "sangre": (7, 2),
    "medula": (3, 1),
    "pelo": (4, 0),
}
COATING = {
    "Vagina myelini": (6, 3),
    "Bronchiolus terminalis": (7, 3),
    "Bronchiolus respiratorius": (7, 3),
    "Septum interalveolare": (6, 3),
    "Endothelium": (6, 2),
    "Folliculus pili": (4, 2),
}


def surface(part, aligned):
    gloss, wrap = COATING.get(part["latin"], FINISH[part["mat"]])
    k = gloss + 8 * wrap
    return np.where(aligned, 255 - k, k)


def uno(n):
    base = Path(RAIZ) / "work" / "micro" / n
    J = json.loads(base.with_suffix(".json").read_text(encoding="utf8"))
    with np.load(base.with_suffix(".npz")) as z:
        v, f, part, t, col = (z[k] for k in ("v", "f", "part", "t", "col"))
    v = v.astype(float)
    f = f.astype(np.int64)
    if len(col) == len(f) and len(col) != len(v):
        raise ValueError("color por cara")
    nn = G.normales(v, f)
    c = (v.min(0) + v.max(0)) / 2
    e = np.ptp(v, 0).max() / 2 * 1.001
    w = (v - c) / e
    col = col.astype(float)
    col = col / 255 if col.max() > 1.5 else col
    # Bake the display curve once. Constant low bytes compress into long runs.
    rgb = np.rint(np.clip(col, 0, 1) ** 1.72 * 255).astype(np.int64) << 8
    T = [[] for _ in range(9)]
    for p in range(int(part.max()) + 1):
        a = f[part == p]
        if len(a) == 0:
            continue
        # Preserve the color transitions of exposed sarcomeres during decimation.
        weight = {"Myofibrilla": 0.92, "Myofibra striata skeletalis": 0.15}.get(
            J["partes"][p]["latin"], 0.02
        )
        u, inv = np.unique(a, return_inverse=True)
        a = inv.reshape(-1, 3)
        vv, nv, cv, tv = v[u], nn[u], col[u], t[u]
        a = G.simplificar(
            vv,
            a,
            e * 0.0012,
            np.concatenate([nv, cv], 1),
            [e * 0.006] * 3 + [e * weight] * 3,
        )
        a, o, _ = G.ordenar(len(vv), a)
        q = np.clip(np.round((w[u][o] + 1) * 32767.5), 0, 65535).astype(np.int64)
        tl = np.linalg.norm(tv[o], axis=1)
        for stream, x in zip(
            T,
            (
                [p + 1, 40, 0, len(o), len(a) * 3, 0],
                q,
                np.round(octa(nv[o]) * 2047).astype(np.int64),
                np.round(
                    octa(np.where(tl[:, None] > 0.1, tv[o], [0, 0, 1.0])) * 127
                ).astype(np.int64),
                np.full(len(o), 255),
                surface(J["partes"][p], tl > 0.1),
                rgb[u[o]],
                indices(a),
                np.zeros(0, np.int64),
            ),
        ):
            stream.append(x)
    target = Path(OUT) / f"micro_{n}.gz.bin"
    temporary = target.with_suffix(".tmp")
    r = guardar(temporary, codificar(*T))
    temporary.replace(target)
    return (
        n,
        len(T[0]),
        sum(x[3] for x in T[0]),
        sum(x[4] for x in T[0]) // 3,
        *r,
        list(J),
        np.round(c, 2).tolist(),
        round(float(e), 3),
    )


if __name__ == "__main__":
    with Pool(6) as p:
        for r in p.imap(uno, N):
            print(*r)
