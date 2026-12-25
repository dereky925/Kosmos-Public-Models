"""Articulation check for parts/running_gear.py.

blender -b --factory-startup --python-exit-code 1 --python tools/check_running_gear.py -- \
  --vehicle ultra|ibex [--render renders/dir] [--body]
Poses travel -0.15/0/+0.15 with steer -32/0/+32 deg using the same formulas as the Godot rig, reports
ball-joint error, damper/rod overlap and mesh intersections (BVH), and renders close-ups.
"""
import argparse, importlib, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "parts")]
sys.dont_write_bytecode = True
import kit, running_gear as rg

ap = argparse.ArgumentParser()
ap.add_argument("--vehicle", required=True)
ap.add_argument("--render")
ap.add_argument("--paint")
ap.add_argument("--body", action="store_true")
ap.add_argument("--quiet", action="store_true")
ap.add_argument("--shots", default="articulation")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
ctx = kit.Ctx(a.vehicle, a.paint or {"ultra": "paint_black", "ibex": "paint_green"}[a.vehicle])
if a.body:
    importlib.import_module(f"{a.vehicle}_body").build(ctx)
getattr(rg, f"build_{a.vehicle}")(ctx)
P = getattr(rg, a.vehicle.upper())
N = bpy.data.objects
bpy.context.view_layer.update()
rest = {o.name: o.matrix_world.translation.copy() for o in N if o.type == "EMPTY"}
UP, HINGE_AXIS = Vector((0, 0, 1)), Vector((0, -1, 0))    # glTF +Y and +Z in Blender axes


def tris(node, skip=()):
    n = 0
    for o in node.children:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    return n


total = sum(tris(o) for o in N if o.type == "EMPTY" and o.name != "Chassis")
print("TRIS moving nodes", total, "chassis", tris(N["Chassis"]), {k: tris(N[k]) for k in ("Wheel_FL", "Steer_FL", "Arm_FL_Upper", "Arm_FL_Lower", "Arm_RL_Lower", "ShockTop_FL", "ShockBot_FL")})


def pose(travel, steer):
    """travel: dict corner -> m, steer in radians. Same maths as the rig."""
    for c, t in travel.items():
        N[f"Susp_{c}"].location.z = rest[f"Susp_{c}"].z + t
        if c[0] == "F":
            N[f"Steer_{c}"].rotation_euler.z = steer
        for w in ("Upper", "Lower"):
            o = N[f"Arm_{c}_{w}"]
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = Quaternion(HINGE_AXIS, o["sign"] * math.atan(t / o["length"]))
        for n in ("ShockTop_", "ShockBot_"):
            N[n + c].rotation_mode = "QUATERNION"
            N[n + c].rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()
    for c in travel:
        top, bot = N[f"ShockTop_{c}"], N[f"ShockBot_{c}"]
        now = bot.matrix_world.translation - top.matrix_world.translation
        r0 = rest[bot.name] - rest[top.name]
        q = r0.rotation_difference(now)
        top.rotation_quaternion = q
        bot.rotation_quaternion = N[f"Arm_{c}_Lower"].matrix_world.to_quaternion().inverted() @ q
    bpy.context.view_layer.update()


def tree(objs):
    v, f = [], []
    for o in objs:
        n = len(v)
        v += [o.matrix_world @ p.co for p in o.data.vertices]
        f += [tuple(i + n for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)


def meshes(node, *pre):
    return [o for o in N[node].children if o.type == "MESH" and (not pre or o.name.startswith(pre))]


bad = 0
for t in (-.15, 0, .15):
    for st in (-32, 0, 32):
        pose({c: t for c in ("FL", "FR", "RL", "RR")}, math.radians(st))
        for c in ("FL", "RL", "FR", "RR"):
            if c[0] == "R" and st:
                continue
            wheel = N[f"Wheel_{c}"].matrix_world.translation
            err = []
            for w, q in (("Upper", 1), ("Lower", -1)):
                arm = N[f"Arm_{c}_{w}"]
                loc = Vector((arm["sign"] * arm["length"] * rg.REACH, 0, 0))
                err.append((arm.matrix_world @ loc) - (wheel + Vector((0, 0, q * rg.BALL_DZ))))
            G = P["front" if c[0] == "F" else "rear"]
            L0 = (rest[f"ShockBot_{c}"] - rest[f"ShockTop_{c}"]).length
            L = (N[f"ShockBot_{c}"].matrix_world.translation - N[f"ShockTop_{c}"].matrix_world.translation).length
            rod_in_body = (L0 - G["spring"][0] - .055) + (G["spring"][1] + .01) - L
            seat_to_collar = L - G["spring"][1] - .016 - .070
            wh = tree(meshes(f"Wheel_{c}", "tire", "tread", "barrel", "beadlock", "spokes"))
            hits = []
            for n in (f"Arm_{c}_Upper", f"Arm_{c}_Lower", f"ShockTop_{c}", f"ShockBot_{c}", "Chassis",
                      *( [f"Steer_{c}"] if c[0] == "F" else [f"Susp_{c}"])):
                for o in meshes(n):
                    k = len(wh.overlap(tree([o])))
                    if k:
                        b = [o.matrix_world @ Vector(q) for q in o.bound_box]
                        hits.append((o.name, k) + ((tuple(round(sum(q[i] for q in b) / 8, 2) for i in range(3)),) if n == "Chassis" else ()))
            sb = [(o.name, tree([o])) for o in meshes(f"ShockBot_{c}") + meshes(f"ShockTop_{c}")]
            up = [(o.name, n) for o in meshes(f"Arm_{c}_Upper") for n, b in sb if b.overlap(tree([o]))]
            bad += len(hits) + len(up) + (rod_in_body < .02) + (seat_to_collar < 0)
            if a.quiet and not hits and not up and c[1] == "R":
                continue
            print(f"{c} t={t:+.2f} st={st:+d} ball err mm U({err[0].x*1e3:+.0f},{err[0].z*1e3:+.0f}) L({err[1].x*1e3:+.0f},{err[1].z*1e3:+.0f})"
                  f" shock {L:.3f} rod-in-body {rod_in_body*1e3:.0f}mm seat gap {seat_to_collar*1e3:.0f}mm wheel hits {hits} shock/upper {up}")
print("CHECK", "PASS" if not bad else f"{bad} issue(s)")

if a.render:
    import numpy as np
    rd = ROOT / a.render
    rd.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    sc.view_settings.view_transform = "Standard"
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (.62, .66, .72, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    for i, (r, e) in enumerate([((50, 0, 35), 5), ((60, 0, 215), 3), ((70, 0, 100), 3)]):
        l = bpy.data.lights.new(f"s{i}", "SUN"); l.energy = e
        o = bpy.data.objects.new(f"s{i}", l); o.rotation_euler = [math.radians(x) for x in r]; sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"
    y = ctx.spec["wheelbase"] / 2
    zc = ctx.spec["tire_r"]
    ALL = ("FL", "FR", "RL", "RR")

    def shot(name, target, direction, scale, size=(800, 600)):
        d = Vector(direction).normalized()
        cam.location = Vector(target) + d * 8
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        cam.data.ortho_scale = scale
        cam.data.clip_start = .1
        sc.render.resolution_x, sc.render.resolution_y = size
        sc.render.filepath = str(rd / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath)
        b = np.empty(size[0] * size[1] * 4, np.float32); im.pixels.foreach_get(b)
        return b.reshape(size[1], size[0], 4)

    def sheet(name, rows):
        arr = np.vstack([np.hstack(r) for r in reversed(rows)])
        im = bpy.data.images.new(name, arr.shape[1], arr.shape[0]); im.pixels.foreach_set(arr.ravel())
        im.filepath_raw = str(rd / f"{name}.png"); im.file_format = "PNG"; im.save()

    if a.shots == "detail":
        pose({c: 0 for c in ALL}, 0)
        x = ctx.spec["track"] / 2
        sheet("detail_sheet", [[shot("side", (x, -y, zc), (1, 0, 0), 1.0), shot("tq", (x, -y, zc), (1, -1, .35), 1.15)],
                               [shot("front", (x * .75, -y, zc + .15), (0, -1, .12), 1.25), shot("inner", (x * .6, y, zc + .1), (-.75, .8, .45), 1.4)]])
    else:
        rows = []
        for t, st in ((-.15, -32), (0, 0), (.15, 32)):
            tr = {"FL": t, "FR": -t, "RL": t, "RR": -t}
            pose(tr, math.radians(st))
            rows.append([shot(f"f{st}", (0, -y, zc + .2), (0, -1, .1), 2.2), shot(f"r{st}", (0, y, zc + .2), (0, 1, .1), 2.2),
                         shot(f"q{st}", (.4, -y, zc + .1), (-.5, -1, 1.0), 1.7)])
        sheet("articulation_sheet", rows)
