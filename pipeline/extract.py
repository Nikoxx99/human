"""Extrae del .blend de Z-Anatomy cada estructura con sus modificadores aplicados.
Uso: python extract.py Startup.blend salida.npz salida.json"""
import json
import re
import sys

import bpy
import numpy as np

SKIP = re.compile(r"\.(g|j|t|i|s|st)$")


def main(blend, out_npz, out_json):
    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
    parents = {}

    def walk(c, path):
        for o in c.objects:
            parents.setdefault(o.name, []).append(path)
        for k in c.children:
            walk(k, path + [k.name])

    walk(bpy.context.scene.collection, [])
    keep = []
    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE") or SKIP.search(o.name):
            continue
        cols = [c.name for c in o.users_collection]
        if not cols or not re.match(r"[1-9]:", cols[0]):
            continue
        keep.append((o, cols))
    col = bpy.data.collections.new("__export")
    scene = bpy.data.scenes.new("__export")
    scene.collection.children.link(col)
    for o, _ in keep:
        col.objects.link(o)
        o.hide_viewport = False
    bpy.context.window.scene = scene if bpy.context.window else None
    for o, cols in keep:
        if cols[0].startswith("9"):
            for m in o.modifiers:
                if m.type in ("SOLIDIFY", "BOOLEAN"):
                    m.show_viewport = False
    dg = scene.view_layers[0].depsgraph
    dg.update()
    V, F, M, meta, nv, nf = [], [], [], [], 0, 0
    for o, cols in keep:
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            me = None
        if me is None or not len(me.polygons):
            continue
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        w = np.array(ev.matrix_world, np.float64)
        v = (v @ w[:3, :3].T + w[:3, 3]).astype(np.float32)
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", t)
        t = t.reshape(-1, 3)
        if np.linalg.det(w[:3, :3]) < 0:
            t = t[:, ::-1]
        mi = np.empty(len(t), np.int32)
        me.loop_triangles.foreach_get("material_index", mi)
        mats = [s.material.name if s.material else "" for s in o.material_slots]
        meta.append(dict(name=o.name, cols=cols, parent=o.parent.name if o.parent else "", type=o.type,
                         mats=mats, v0=nv, vn=len(v), f0=nf, fn=len(t)))
        V.append(v)
        F.append(t)
        M.append(mi.astype(np.uint8))
        nv += len(v)
        nf += len(t)
        ev.to_mesh_clear()
    np.savez(out_npz, v=np.concatenate(V), f=np.concatenate(F), m=np.concatenate(M))
    texts = {t.name: t.as_string() for t in bpy.data.texts}
    json.dump(dict(objs=meta, texts=texts), open(out_json, "w", encoding="utf8"), ensure_ascii=False)
    print("objetos", len(meta), "vertices", nv, "triangulos", nf)


main(*sys.argv[1:4])
