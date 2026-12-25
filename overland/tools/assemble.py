"""Build one vehicle configuration, export GLB, and optionally render reference views.

blender -b --factory-startup --python-exit-code 1 --python tools/assemble.py -- \
  --vehicle ultra|ibex [--config base,isr,...] [--only body,gear,payload] \
  [--paint paint_black] [--weathered [amount]] [--out build/x.glb] [--render renders/dir] [--views a.json,b.json] [--quick]
"""
import argparse
import importlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "parts")]
sys.dont_write_bytecode = True
import kit

ap = argparse.ArgumentParser()
ap.add_argument("--vehicle", required=True, choices=["ultra", "ibex"])
ap.add_argument("--config", default="base", help="label recorded in the stats; only base exists")
ap.add_argument("--only", default="body,gear")
ap.add_argument("--paint")
ap.add_argument("--weathered", nargs="?", const=1.0, type=float, help="bake dust, mud and edge wear; 1.0 is normal")
ap.add_argument("--out")
ap.add_argument("--render")
ap.add_argument("--views", default="")
ap.add_argument("--quick", action="store_true", help="skip the standard orthographic set")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
ctx = kit.Ctx(a.vehicle, a.paint or {"ultra": "paint_black", "ibex": "paint_green"}[a.vehicle])
only = a.only.split(",")
if "body" in only:
    importlib.import_module(f"{a.vehicle}_body").build(ctx)
if "gear" in only:
    getattr(importlib.import_module("running_gear"), f"build_{a.vehicle}")(ctx)

# one mesh per pivot keeps draw calls low
groups = {}
for o in list(bpy.context.scene.objects):
    if o.type == "MESH":
        groups.setdefault(o.parent, []).append(o)
for parent, objs in groups.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = f"{parent.name}_mesh"
bpy.context.view_layer.update()

lo, hi, tris = Vector((9, 9, 9)), Vector((-9, -9, -9)), 0
for o in bpy.context.scene.objects:
    if o.type == "MESH":
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
stats = dict(vehicle=a.vehicle, config=a.config, triangles=tris,
             size_xyz=[round(x, 3) for x in hi - lo], min=[round(x, 3) for x in lo], max=[round(x, 3) for x in hi],
             pivots=[o.name for o in bpy.context.scene.objects if "joint" in o.keys()])
if a.weathered:
    stats["config"] = "weathered"
    importlib.import_module("weather").apply(ctx, a.weathered)
print("STATS", json.dumps(stats))

if a.out:
    out = (ROOT / a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_extras=True, export_yup=True,
                              export_apply=True, export_animations=False, export_cameras=False,
                              export_image_format="JPEG" if a.weathered else "AUTO", export_image_quality=90)
    out.with_suffix(".json").write_text(json.dumps(stats, indent=1))

if not a.render:
    sys.exit(0)
rd = (ROOT / a.render).resolve()
rd.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 16
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
bg.inputs["Strength"].default_value = 0.9
for i, (rot, e) in enumerate([((50, 0, 35), 3.5), ((60, 0, 215), 1.8), ((20, 0, 120), 1.0)]):
    l = bpy.data.lights.new(f"sun{i}", "SUN")
    l.energy = e
    ob = bpy.data.objects.new(f"sun{i}", l)
    ob.rotation_euler = [math.radians(r) for r in rot]
    sc.collection.objects.link(ob)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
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


def shoot(path, size):
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    arr = pixels(path)
    flat = arr.copy()
    alpha = arr[..., 3:]
    flat[..., :3] = arr[..., :3] * alpha + 0.62 * (1 - alpha)
    flat[..., 3] = 1
    return arr, flat


if not a.quick:
    cam.data.type = "ORTHO"
    mid = Vector((0, 0, (lo.z + hi.z) / 2))
    tiles = []
    for name, direction, ortho in [("left", (1, 0, 0), 5.0), ("front", (0, -1, 0), 3.2),
                                   ("top", (0, 0, 1), 5.0), ("three_quarter", (0.8, -1, 0.45), 5.0),
                                   ("rear_quarter", (-0.8, 1, 0.5), 5.0)]:
        d = Vector(direction).normalized()
        cam.location = mid + d * 12
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        if name == "top":
            cam.rotation_euler = (0, 0, math.radians(90))
        cam.data.ortho_scale = ortho
        tiles.append(shoot(rd / f"{name}.png", (1000, 640))[1])
    tiles.append(np.full_like(tiles[0], 0.62))
    save(np.vstack([np.hstack(tiles[3:6]), np.hstack(tiles[0:3])]), rd / "sheet.png")

for vf in filter(None, a.views.split(",")):
    v = json.loads((ROOT / vf).read_text())
    iw, ih = v["size"]
    scale = min(1.0, 960 / iw)
    size = (round(iw * scale), round(ih * scale))
    m = Matrix(v["world_to_cv"])
    right, down, fwd = m[0], m[1], m[2]
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.data.lens = v["focal_px"] * 36 / iw
    rot = Matrix((right, -down, -fwd)).transposed().to_4x4()
    cam.matrix_world = Matrix.Translation(v["position"]) @ rot
    stem = Path(vf).stem
    raw, flat = shoot(rd / f"{stem}_model.png", size)
    img = Path(v["image"])
    ref = pixels(img if img.is_absolute() else ROOT / img, size)
    over = ref.copy()
    al = raw[..., 3:] * 0.55
    over[..., :3] = ref[..., :3] * (1 - al) + raw[..., :3] * al
    save(np.hstack([ref, flat, over]), rd / f"{stem}_compare.png")
    print("COMPARE", rd / f"{stem}_compare.png")
