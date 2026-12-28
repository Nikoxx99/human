"""Validate the exported files, including winding at every shared edge."""

import json
import sys

import numpy as np
from build import NAMES, OUT

MATS = [
    "musculo",
    "tendon",
    "hueso",
    "piel",
    "arteria",
    "vena",
    "nervio",
    "grasa",
    "organo",
    "sangre",
    "membrana",
    "pelo",
    "medula",
]


def check(name):
    data = json.loads((OUT / (name + ".json")).read_text(encoding="utf8"))
    assert data["escala_um"] > 0 and data["titulo"]
    for p in data["partes"]:
        assert (
            p["mat"] in MATS
            and p["nombre"]
            and p["latin"]
            and 0 < len(p["texto"]) <= 180
        ), p
    with np.load(OUT / (name + ".npz")) as source:
        v, f, p, t, c = [source[k] for k in ("v", "f", "part", "t", "col")]
    assert [a.dtype for a in (v, f, p, t, c)] == list(
        map(np.dtype, ("f4", "i4", "u2", "f4", "u1"))
    )
    assert v.shape == c.shape == t.shape == (len(v), 3)
    assert f.shape == (len(p), 3) and p.ndim == 1
    assert np.isfinite(v).all() and np.max(abs(v)) <= 1
    assert f.min() == 0 and f.max() == len(v) - 1
    assert np.array_equal(np.unique(p), np.arange(len(data["partes"])))
    lengths = np.linalg.norm(t, axis=1)
    assert np.all((lengths == 0) | (abs(lengths - 1) < 1e-5))
    # Material bits share the alignment byte. It must not interpolate across a face.
    aligned = (lengths > 0.1)[f]
    assert np.all(aligned == aligned[:, :1]), name
    a, b, d = v.astype(float)[f].transpose(1, 0, 2)
    normals = np.cross(b - a, d - a)
    area = np.linalg.norm(normals, axis=1)
    assert area.min() > 1e-13, (np.where(area <= 1e-13), p[area.argmin()])
    vertex_normal = np.zeros_like(v, dtype=float)
    for j in range(3):
        np.add.at(vertex_normal, f[:, j], normals)
    assert np.all(np.linalg.norm(vertex_normal, axis=1) > 1e-13)
    # Closed meshes, two opposite uses per edge, no zero-volume parts.
    i, j = f.astype("i8").ravel(), np.roll(f, -1, axis=1).astype("i8").ravel()
    e = np.sort(i * len(v) + j)
    assert np.array_equal(e, np.sort(j * len(v) + i)) and np.all(np.diff(e) > 0)
    volumes = np.bincount(p, weights=(a * normals).sum(1) / 6)
    assert volumes.min() > 0, volumes
    # A small inside-out component can hide in the total volume of a part.
    labels = np.arange(len(v))
    while True:
        previous = labels.copy()
        np.minimum.at(labels, i, labels[j])
        labels = labels[labels]
        if np.array_equal(previous, labels):
            break
    _components, idx = np.unique(labels[f[:, 0]], return_inverse=True)
    volume = np.bincount(idx, weights=((a - v[labels[f[:, 0]]]) * normals).sum(1) / 6)
    assert volume.min() > 0, (name, np.unique(p[volume[idx] <= 0]), volume.min())
    assert 150000 <= len(f) <= 280000, len(f)
    print(name, len(f), "faces,", len(volumes), "parts, OK")


if __name__ == "__main__":
    for name in sys.argv[1:] or NAMES:
        check(name)
