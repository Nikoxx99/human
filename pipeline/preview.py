"""Render rápido con Cycles de un grupo de colecciones. Uso: preview.py salida.png "4,1" [cx cy cz alto] [ang]"""
import json, sys, math
import bpy, numpy as np
out, groups = sys.argv[1], sys.argv[2].split(",")
cx, cy, cz, h = (map(float, sys.argv[3:7]) if len(sys.argv) > 6 else (0, 0, .86, 1.85))
ang = math.radians(float(sys.argv[7])) if len(sys.argv) > 7 else 0
z = np.load("work/za.npz"); V, F, M = z["v"], z["f"], z["m"]
J = json.load(open("work/za.json", encoding="utf8"))["objs"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = dict(tendon=(.75,.70,.6), muscle=(.45,.08,.06), bone=(.72,.62,.45), skin=(.6,.36,.26), art=(.6,.03,.03), vein=(.08,.1,.35), nerve=(.8,.7,.25), org=(.5,.18,.14), hair=(.03,.02,.015), lymph=(.2,.45,.2))
mats = {}
for k, c in COL.items():
    m = bpy.data.materials.new(k); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .45; mats[k] = m
def kind(o):
    g = o["cols"][0][0]; n = o["name"].lower()
    return {"1": "bone", "2": "bone", "3": "tendon", "4": "muscle", "6": "lymph", "7": "nerve", "8": "org", "9": "hair" if "hair" in n else "skin"}.get(g) or ("vein" if "vein" in n or "vena" in n else "art" if "arter" in n or "aorta" in n else "org")
acc = {}
for o in J:
    if o["cols"][0][0] not in groups: continue
    f = F[o["f0"]:o["f0"]+o["fn"]] + o["v0"]; mi = M[o["f0"]:o["f0"]+o["fn"]]; k = kind(o)
    if k == "muscle":
        acc.setdefault("muscle", []).append(f[mi == 0]); acc.setdefault("tendon", []).append(f[mi != 0])
    else: acc.setdefault(k, []).append(f)
for k, fs in acc.items():
    f = np.concatenate(fs)
    if not len(f): continue
    u, inv = np.unique(f, return_inverse=True); inv = inv.reshape(-1).astype(np.int32)
    me = bpy.data.meshes.new(k); me.vertices.add(len(u)); me.vertices.foreach_set("co", V[u].ravel())
    me.loops.add(len(inv)); me.loops.foreach_set("vertex_index", inv)
    n = len(inv)//3; me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, 3*n, 3, dtype=np.int32))
    me.update(calc_edges=True); me.shade_smooth(); me.materials.append(mats[k])
    ob = bpy.data.objects.new(k, me); sc.collection.objects.link(ob)
def light(loc, s, e):
    l = bpy.data.lights.new("l", "AREA"); l.size = s; l.energy = e; o = bpy.data.objects.new("l", l); o.location = loc
    from mathutils import Vector
    o.rotation_euler = (Vector((cx, cy, cz)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
R = lambda x, y: (cx + x*math.cos(ang) - y*math.sin(ang), cy + x*math.sin(ang) + y*math.cos(ang))
light((*R(-2, -2.5), 2.6), 1.2, 110); light((*R(2.4, 1.5), 1.6), .8, 90)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .37, .42, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = h; co = bpy.data.objects.new("c", cam)
co.location = (*R(0, -3), cz); co.rotation_euler = (math.pi/2, 0, ang); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"; sc.cycles.max_bounces = 3
sc.render.threads_mode = "FIXED"; sc.render.threads = 4
sc.render.resolution_x, sc.render.resolution_y = (520, 1000) if h > 1.2 else (800, 800)
sc.view_settings.view_transform = "AgX"; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
