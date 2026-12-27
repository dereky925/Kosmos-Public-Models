"""Build the TBM (or some of its parts), export GLB, check it, and render previews. Run through tools/bl.py.

  --only cutterhead,shields      parts to build (default: every parts/*.py that belongs to --asset)
  --asset tbm|launch|ring        tbm = whole machine; launch = cradle + trailer; ring = lining segments
  --out build/x.glb              export (always in the rest pose)
  --render renders/dir           sheet.png (left/front/rear/top/two quarters) unless --quick
  --views tools/views/p4.json    photo comparison: reference | model | overlay (needs your own photo and camera JSON; none is included)
  --cam "name=px,py,pz>tx,ty,tz>fov" (repeatable) extra perspective shots; add >size e.g. 1600x900
  --pose "Joint=val,Joint=val"   pose joints (deg or m) for the renders and the clearance check, rams follow
  --hide NodeA,NodeB             hide these nodes and all their children in renders (e.g. FrontSkin,TailSkin)
"""
import argparse
import importlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "parts")]
sys.dont_write_bytecode = True
import kit

ASSETS = {"tbm": ["cutterhead", "shields", "erector", "muck", "gantries"], "launch": ["launch"], "ring": ["ring"]}
BUDGET = {"cutterhead": 90, "shields": 110, "erector": 90, "muck": 110, "gantries": 260, "launch": 130, "ring": 30}

ap = argparse.ArgumentParser()
ap.add_argument("--asset", default="tbm", choices=list(ASSETS))
ap.add_argument("--only")
ap.add_argument("--out")
ap.add_argument("--render")
ap.add_argument("--views", default="")
ap.add_argument("--cam", action="append", default=[])
ap.add_argument("--pose", default="")
ap.add_argument("--hide", default="")
ap.add_argument("--plain", action="store_true", help="skip textures and shading")
ap.add_argument("--quick", action="store_true")
ap.add_argument("--hall", action="store_true", help="path-traced render lit like the Prufrock-4 factory hall")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
only = a.only.split(",") if a.only else [p for p in ASSETS[a.asset] if (ROOT / f"parts/{p}.py").exists()]
if a.asset == "tbm":
    ctx = kit.Ctx()
else:
    ctx = type("C", (), {})()
    ctx.S = kit.S
    ctx.root = kit.node({"launch": "LaunchRig", "ring": "LiningRing"}[a.asset], None, (0, 0, 0))

tris_by_part = {}
for part in only:
    before = {o.name for o in bpy.data.objects}
    importlib.import_module(part).build(ctx)
    n = 0
    for o in bpy.data.objects:
        if o.name not in before and o.type == "MESH":
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    tris_by_part[part] = n

# one mesh per pivot keeps draw calls low
groups = {}
for o in list(bpy.context.scene.objects):
    if o.type == "MESH":
        groups.setdefault(o.parent, []).append(o)
for parent, objs in groups.items():
    if any(o.data.uv_layers for o in objs):
        for o in objs:
            if not o.data.uv_layers:
                o.data.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = f"{parent.name}_mesh"
bpy.context.view_layer.update()

if not a.plain:
    import finish
    finish.apply(quick_ao=not a.out)

# ---- checks -------------------------------------------------------------------------------------------------
warn = []
names = {o.name for o in bpy.data.objects}
lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
rmax = {}
for o in bpy.context.scene.objects:
    if o.rotation_euler[:] != (0, 0, 0) or tuple(o.scale) != (1, 1, 1):
        warn.append(f"{o.name}: node has rotation/scale")
    if "." in o.name:
        warn.append(f"{o.name}: duplicate name")
    for key in ("mimic", "target"):
        if key in o.keys() and o[key] not in names:
            warn.append(f"{o.name}: {key} -> missing node {o[key]}")
    if "joint" in o.keys() and not any(c.type == "MESH" for c in o.children_recursive) and len(only) > 1:
        warn.append(f"{o.name}: joint moves no mesh")
    if o.type != "MESH":
        continue
    n = len(o.data.vertices)
    co = np.empty(n * 3)
    o.data.vertices.foreach_get("co", co)
    co = co.reshape(n, 3) + np.array(o.matrix_world.translation)
    lo, hi = Vector(np.minimum(lo, co.min(0))), Vector(np.maximum(hi, co.max(0)))
    if a.asset == "tbm":
        r = np.hypot(co[:, 0], co[:, 2])
        lim = np.where(co[:, 1] < 11.05, 9 if o.name.startswith("LiftLugs") else kit.S["shield_r"] + 0.06, kit.S["lining_ir"] + 0.005)
        if (r > lim).any():
            k = int((r - lim).argmax())
            warn.append(f"{o.name}: r={r[k]:.3f} exceeds {lim[k]:.3f} at y={co[k,1]:.2f}")
joints = {o.name: {k: (list(o[k]) if hasattr(o[k], "to_list") else o[k]) for k in o.keys()}
          for o in bpy.context.scene.objects if "joint" in o.keys()}
for p, n in tris_by_part.items():
    if n > BUDGET.get(p, 100) * 1000:
        warn.append(f"{p}: {n} triangles over budget {BUDGET[p]}k")
stats = dict(asset=a.asset, parts=only, triangles=sum(tris_by_part.values()), tris_by_part=tris_by_part,
             size_xyz=[round(x, 3) for x in hi - lo], min=[round(x, 3) for x in lo], max=[round(x, 3) for x in hi],
             n_joints=len(joints), markers=[o.name for o in bpy.context.scene.objects if "marker" in o.keys()],
             warnings=warn)
print("STATS", json.dumps(stats))
print("JOINTS", " ".join(f"{k}:{v['joint'][0]}" for k, v in joints.items() if v["joint"] != "aim"))

if a.out:
    out = (ROOT / a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_extras=True, export_yup=True,
                              export_apply=True, export_animations=False, export_cameras=False)
    out.with_suffix(".json").write_text(json.dumps(dict(stats, joints=joints), indent=1))

if not a.render:
    sys.exit(0)

# ---- pose ---------------------------------------------------------------------------------------------------
if a.pose:
    vals = {}
    for kv in a.pose.split(","):
        k, v = kv.split("=")
        assert k in joints, f"unknown joint {k}"
        vals[k] = float(v)
    for _ in range(4):
        for k, j in joints.items():
            if "mimic" in j and j["mimic"] in vals:
                vals[k] = j["ratio"] * vals[j["mimic"]] + j["offset"]
    for k, v in vals.items():
        o, j = bpy.data.objects[k], joints[k]
        ax = kit.g2b(j["axis"])
        if j["joint"] == "prismatic":
            o.location = o.location + ax * v
        else:
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = Quaternion(ax, math.radians(v))
    bpy.context.view_layer.update()
    for k, j in joints.items():
        if j["joint"] == "aim":
            o, t = bpy.data.objects[k], bpy.data.objects[j["target"]]
            d = t.matrix_world.translation - o.matrix_world.translation
            d = o.parent.matrix_world.to_quaternion().inverted() @ d
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = kit.g2b(j["rest_dir"]).rotation_difference(d)
    bpy.context.view_layer.update()

for h in filter(None, a.hide.split(",")):
    o = bpy.data.objects.get(h)
    assert o, f"--hide: no node {h}"
    for c in [o, *o.children_recursive]:
        c.hide_render = True

# ---- render -------------------------------------------------------------------------------------------------
rd = (ROOT / a.render).resolve()
rd.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 16
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
w = sc.world or bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.8, 0.85, 0.92, 1)
bg.inputs["Strength"].default_value = 0.55
for i, (rot, e) in enumerate([((50, 0, 35), 2.6), ((60, 0, 215), 1.2), ((75, 0, 300), 0.7)]):
    l = bpy.data.lights.new(f"sun{i}", "SUN")
    l.energy = e
    ob = bpy.data.objects.new(f"sun{i}", l)
    ob.rotation_euler = [math.radians(r) for r in rot]
    sc.collection.objects.link(ob)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.clip_start, cam.data.clip_end = 0.02, 500
sc.collection.objects.link(cam)
sc.camera = cam


def pixels(path, size=None):
    im = bpy.data.images.load(str(path))
    if size:
        im.scale(*size)
    wd, ht = im.size
    buf = np.empty(wd * ht * 4, np.float32)
    im.pixels.foreach_get(buf)
    bpy.data.images.remove(im)
    return buf.reshape(ht, wd, 4)


def save(arr, path):
    ht, wd = arr.shape[:2]
    im = bpy.data.images.new("out", wd, ht, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel())
    im.filepath_raw = str(path)
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


if a.hall:
    import hall
    hall.setup(sc, w)


def shoot(path, size):
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    arr = pixels(path)
    if a.hall:
        save(arr, Path(path).with_name(Path(path).stem + "_raw.png"))
    al = arr[..., 3:]
    flat = arr.copy()
    flat[..., :3] = arr[..., :3] * al + 0.35 * (1 - al)
    flat[..., 3] = 1
    save(flat, path)
    return arr, flat


if not a.quick:
    cam.data.type = "ORTHO"
    mid = (lo + hi) / 2
    ext = hi - lo
    tiles = []
    for name, d in [("left", (1, 0, 0)), ("front", (0, -1, 0)), ("top", (0, 0, 1)),
                    ("front_quarter", (0.9, -1, 0.45)), ("rear", (0, 1, 0)), ("rear_quarter", (-0.9, 1, 0.5))]:
        d = Vector(d).normalized()
        rot = d.to_track_quat("Z", "Y").to_matrix()
        if name == "top":
            rot = Matrix.Rotation(math.radians(90), 3, "Z")
        half = [max(abs(rot.col[k].dot(Vector((sx * ext.x, sy * ext.y, sz * ext.z)))) for sx in (-.5, .5)
                    for sy in (-.5, .5) for sz in (-.5, .5)) for k in (0, 1)]
        cam.location = mid + d * (ext.length + 2)
        cam.rotation_euler = rot.to_euler()
        cam.data.ortho_scale = 2.1 * max(half[0], half[1] * 1000 / 640)
        tiles.append(shoot(rd / f"{name}.png", (1000, 640))[1])
    save(np.vstack([np.hstack(tiles[3:6]), np.hstack(tiles[0:3])]), rd / "sheet.png")

cam.data.type = "PERSP"
cam.data.sensor_width = 36
cam.data.sensor_fit = "HORIZONTAL"
for spec in a.cam:
    name, rest = spec.split("=")
    f = rest.split(">")
    pos, tgt = (Vector([float(q) for q in f[k].split(",")]) for k in (0, 1))
    size = tuple(int(q) for q in f[3].split("x")) if len(f) > 3 else (1280, 800)
    cam.data.lens = 18 / math.tan(math.radians(float(f[2]) if len(f) > 2 else 50) / 2)
    cam.location = pos
    cam.rotation_euler = (pos - tgt).to_track_quat("Z", "Y").to_euler()
    shoot(rd / f"{name}.png", size)

for vf in filter(None, a.views.split(",")):
    v = json.loads((ROOT / vf).read_text())
    iw, ih = v["size"]
    k = min(1.0, 1100 / iw)
    size = (round(iw * k), round(ih * k))
    m = Matrix(v["world_to_cv"])
    cam.data.lens = v["focal_px"] * 36 / iw
    cam.matrix_world = Matrix.Translation(v["position"]) @ Matrix((m[0], -m[1], -m[2])).transposed().to_4x4()
    stem = Path(vf).stem
    raw, flat = shoot(rd / f"{stem}_model.png", size)
    ref = pixels(ROOT / v["image"], size)
    over = ref.copy()
    al = raw[..., 3:] * 0.55
    over[..., :3] = ref[..., :3] * (1 - al) + raw[..., :3] * al
    save(np.vstack([np.hstack([ref, flat]), np.hstack([over, np.abs(ref - flat) * [1, 1, 1, 0] + [0, 0, 0, 1]])]),
         rd / f"{stem}_compare.png")
print("RENDERED", rd)
