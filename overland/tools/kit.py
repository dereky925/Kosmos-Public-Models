"""Shared Blender helpers for the Overland vehicle generators.

Frame: metres, +Z up, -Y forward, +X vehicle-left. Ground is z=0, origin midway
between the axles. glTF/Godot then has +Y up, +Z forward, +X left.
All helpers take WORLD coordinates. Nodes carry no rotation or scale.
"""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

SPECS = {
    "ultra": dict(wheelbase=3.05, track=1.80, tire_r=0.445, tire_w=0.28, length=3.937, width=2.08,
                  height=1.524, clearance=0.368),
    "ibex": dict(wheelbase=3.391, track=1.266, tire_r=0.40, tire_w=0.25, length=4.46, width=1.517,
                 height=1.524, clearance=0.33),
}

# name: (linear RGB, metallic, roughness, emission strength)
PALETTE = {
    "paint_black": ((0.014, 0.015, 0.016), 0.1, 0.55, 0),
    "paint_green": ((0.048, 0.072, 0.030), 0.1, 0.55, 0),
    "paint_tan": ((0.36, 0.27, 0.14), 0.05, 0.6, 0),
    "paint_olive_dark": ((0.030, 0.042, 0.022), 0.1, 0.6, 0),
    "plastic": ((0.020, 0.020, 0.021), 0.0, 0.7, 0),
    "rubber": ((0.012, 0.012, 0.012), 0.0, 0.88, 0),
    "steel_dark": ((0.055, 0.057, 0.060), 0.8, 0.45, 0),
    "steel": ((0.42, 0.43, 0.44), 0.9, 0.35, 0),
    "aluminium": ((0.62, 0.63, 0.64), 0.85, 0.4, 0),
    "glass": ((0.010, 0.014, 0.020), 0.3, 0.08, 0),
    "glass_red": ((0.20, 0.028, 0.020), 0.4, 0.12, 0),
    "lens_dark": ((0.022, 0.002, 0.002), 0.3, 0.12, 0),
    "lamp_white": ((0.85, 0.88, 0.92), 0.0, 0.2, 2.0),
    "lamp_red": ((0.75, 0.012, 0.006), 0.0, 0.25, 3.0),
    "lamp_amber": ((0.85, 0.33, 0.01), 0.0, 0.25, 1.5),
    "spring_orange": ((0.62, 0.075, 0.008), 0.35, 0.4, 0),
    "rope_blue": ((0.010, 0.13, 0.62), 0.0, 0.6, 0),
    "strap_orange": ((0.85, 0.16, 0.01), 0.0, 0.65, 0),
    "decal_yellow": ((0.82, 0.55, 0.01), 0.0, 0.5, 0),
    "decal_white": ((0.72, 0.72, 0.70), 0.0, 0.5, 0),
}


# darker finish used only by black builds: (linear RGB, metallic, roughness, emission strength)
BLACK_FINISH = {
    "paint_black": ((0.0045, 0.0048, 0.0052), 0.1, 0.55, 0),
    "plastic": ((0.0065, 0.0065, 0.007), 0.0, 0.68, 0),
    "rubber": ((0.0045, 0.0045, 0.0045), 0.0, 0.85, 0),
    "steel_dark": ((0.022, 0.023, 0.025), 0.8, 0.42, 0),
    "steel": ((0.20, 0.21, 0.22), 0.9, 0.38, 0),
    "decal_white": ((0.17, 0.17, 0.17), 0.0, 0.55, 0),
}


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    rgb, metal, rough, emit = PALETTE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*rgb, 1)
    return m


def world(obj):
    p = Vector()
    while obj:
        p += obj.location
        obj = obj.parent
    return p


def node(name, parent=None, pos=None, **extras):
    """Empty pivot at world pos (default: parent's origin). extras -> glTF extras."""
    o = bpy.data.objects.new(name, None)
    assert o.name == name, f"duplicate node name {name}"
    bpy.context.collection.objects.link(o)
    o.empty_display_size = 0.08
    if parent:
        o.parent = parent
    base = world(parent) if parent else Vector()
    o.location = (Vector(pos) - base) if pos is not None else (0, 0, 0)
    for k, v in extras.items():
        o[k] = v
    return o


def joint(name, parent, pos, kind, axis, lo=None, hi=None, role=""):
    """Articulation pivot. axis is in glTF/Godot local coords (X left, Y up, Z forward)."""
    e = dict(joint=kind, axis=[float(a) for a in axis], role=role)
    if lo is not None:
        e["min"], e["max"] = float(lo), float(hi)
    return node(name, parent, pos, **e)


def _obj(name, parent, verts, faces, material, smooth=False, bevel=0.0):
    origin = world(parent)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(Vector(v) - origin) for v in verts], [], faces)
    me.materials.append(mat(material))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(40))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    return o


def mesh(name, parent, verts, faces, material, smooth=False, bevel=0.0):
    return _obj(name, parent, verts, faces, material, smooth, bevel)


def box(name, parent, center, size, material, bevel=0.006, rot=(0, 0, 0)):
    """Box of full size (x,y,z) at center, optional XYZ euler rotation (radians)."""
    c = Vector(center)
    m = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X")
    hx, hy, hz = (s / 2 for s in size)
    v = [c + m @ Vector((sx * hx, sy * hy, sz * hz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return _obj(name, parent, v, f, material, False, bevel)


def prism(name, parent, profile_yz, x0, x1, material, bevel=0.008):
    """Extrude a side-view polygon [(y,z),...] from x0 to x1."""
    n = len(profile_yz)
    v = [(x, y, z) for x in (x0, x1) for y, z in profile_yz]
    f = [tuple(range(n)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return _obj(name, parent, v, f, material, False, bevel)


def _frame(d):
    d = d.normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    return u, d.cross(u).normalized()


def cyl(name, parent, p0, p1, r, material, seg=16, r1=None, caps=True):
    """Cylinder or cone from p0 to p1."""
    p0, p1 = Vector(p0), Vector(p1)
    u, w = _frame(p1 - p0)
    r1 = r if r1 is None else r1
    v = [p + (u * math.cos(a) + w * math.sin(a)) * rr for p, rr in ((p0, r), (p1, r1))
         for a in (2 * math.pi * i / seg for i in range(seg))]
    f = [(i, (i + 1) % seg, (i + 1) % seg + seg, i + seg) for i in range(seg)]
    if caps:
        f += [tuple(range(seg)), tuple(range(seg, 2 * seg))]
    return _obj(name, parent, v, f, material, True)


def tube(name, parent, points, r, material, seg=10, bend=0.06, closed=False):
    """Welded round tubing through points, with rounded bends of radius `bend`."""
    pts = [Vector(p) for p in points]
    path = []
    n = len(pts)
    for i, p in enumerate(pts):
        if not closed and i in (0, n - 1):
            path.append(p)
            continue
        a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        d0, d1 = (a - p), (b - p)
        k = min(bend, d0.length * 0.45, d1.length * 0.45)
        q0, q1 = p + d0.normalized() * k, p + d1.normalized() * k
        for s in range(6):
            t = s / 5
            path.append(q0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + q1 * t ** 2)
    m = len(path)
    verts, u = [], None
    for i, p in enumerate(path):
        prev = path[(i - 1) % m] if (closed or i) else p
        nxt = path[(i + 1) % m] if (closed or i < m - 1) else p
        d = (nxt - prev).normalized()
        u = _frame(d)[0] if u is None else (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        verts += [p + (u * math.cos(a) + w * math.sin(a)) * r for a in (2 * math.pi * j / seg for j in range(seg))]
    rings = m if closed else m - 1
    f = [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % m) * seg + (j + 1) % seg, ((i + 1) % m) * seg + j)
         for i in range(rings) for j in range(seg)]
    if not closed:
        f += [tuple(range(seg)), tuple(range((m - 1) * seg, m * seg))]
    return _obj(name, parent, verts, f, material, True)


def revolve(name, parent, center, axis, profile, material, seg=48, closed_profile=True):
    """Lathe profile [(along_axis, radius),...] about axis through center."""
    c, d = Vector(center), Vector(axis).normalized()
    u, w = _frame(d)
    n = len(profile)
    v = [c + d * a + (u * math.cos(t) + w * math.sin(t)) * r
         for t in (2 * math.pi * i / seg for i in range(seg)) for a, r in profile]
    last = n if closed_profile else n - 1
    f = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % seg) * n + (k + 1) % n, ((i + 1) % seg) * n + k)
         for i in range(seg) for k in range(last)]
    return _obj(name, parent, v, f, material, True)


def spring(name, parent, p0, p1, radius, wire, turns, material, seg=8):
    p0, p1 = Vector(p0), Vector(p1)
    u, w = _frame(p1 - p0)
    n = int(turns * 16)
    pts = [p0.lerp(p1, i / n) + (u * math.cos(2 * math.pi * turns * i / n) +
                                 w * math.sin(2 * math.pi * turns * i / n)) * radius for i in range(n + 1)]
    return tube(name, parent, pts, wire, material, seg=seg, bend=0.004)


class Ctx:
    """Passed to every part builder."""
    def __init__(self, vehicle, paint):
        self.vehicle, self.paint = vehicle, paint
        if paint == "paint_black":
            PALETTE.update(BLACK_FINISH)  # materials are created later, on first use
        self.spec = SPECS[vehicle]
        self.root = node({"ultra": "ULTRA", "ibex": "IBEX"}[vehicle], vehicle=vehicle, **self.spec)
        self.chassis = node("Chassis", self.root, (0, 0, 0))

    def wheel_center(self, corner):
        """corner in FL, FR, RL, RR."""
        s = self.spec
        x = s["track"] / 2 * (1 if corner[1] == "L" else -1)
        y = s["wheelbase"] / 2 * (-1 if corner[0] == "F" else 1)
        return Vector((x, y, s["tire_r"]))
