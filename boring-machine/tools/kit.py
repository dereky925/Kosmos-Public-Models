"""Shared Blender helpers for the Prufrock-style TBM. Axes and stations are described in README.md.

Frame: metres, +Z up, -Y forward (digging direction), +X vehicle-left.
Origin = tunnel axis at the front plane of the cutterhead. The machine extends to +Y.
glTF/Godot then has +X left, +Y up, +Z forward: godot = (bx, bz, -by).
All helpers take WORLD coordinates at the rest pose. Nodes carry no rotation or scale.
"""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

S = dict(
    cut_r=2.13, shield_r=2.10, skin_t=0.04, lining_or=2.03, lining_ir=1.83,   # radii
    ring_w=1.524, segments=6,
    y_face=0.0, y_shield=0.72, y_bulkhead=1.25, y_band0=3.30, y_artic=3.565, y_band1=3.83,
    y_erector=6.90, y_shoe=7.90, jack_stroke=1.70, n_jacks=16, y_weld=8.00, y_tail=11.00,
    screw_p0=(0, 1.20, -1.15), screw_p1=(0, 14.0, 0.25), screw_r=0.40,
    y_gantry=11.60, gantry_pitch=10.30, n_gantries=8,
    belt_z=1.05, belt_w=0.62,
)

# name: (linear RGB, metallic, roughness, emission strength)
PALETTE = {
    "white": ((0.74, 0.75, 0.75), 0.1, 0.42, 0),
    "white_dirty": ((0.52, 0.51, 0.47), 0.1, 0.62, 0),
    "grey_light": ((0.40, 0.41, 0.42), 0.2, 0.5, 0),
    "grey": ((0.16, 0.165, 0.17), 0.3, 0.55, 0),
    "steel_dark": ((0.055, 0.057, 0.060), 0.8, 0.45, 0),
    "steel": ((0.42, 0.43, 0.44), 0.9, 0.35, 0),
    "chrome": ((0.75, 0.76, 0.78), 1.0, 0.12, 0),
    "carbide": ((0.012, 0.012, 0.013), 0.6, 0.5, 0),
    "rust": ((0.17, 0.065, 0.028), 0.4, 0.8, 0),
    "rubber": ((0.012, 0.012, 0.012), 0.0, 0.85, 0),
    "seal_black": ((0.007, 0.008, 0.009), 0.0, 0.42, 0),
    "hose": ((0.016, 0.016, 0.017), 0.0, 0.6, 0),
    "hose_red": ((0.33, 0.018, 0.014), 0.0, 0.55, 0),
    "motor_blue": ((0.020, 0.24, 0.50), 0.2, 0.4, 0),
    "motor_green": ((0.10, 0.62, 0.05), 0.1, 0.45, 0),
    "red": ((0.36, 0.014, 0.018), 0.0, 0.5, 0),
    "blue": ((0.02, 0.06, 0.40), 0.1, 0.45, 0),
    "yellow": ((0.80, 0.50, 0.01), 0.1, 0.5, 0),
    "belt": ((0.022, 0.022, 0.023), 0.0, 0.8, 0),
    "concrete": ((0.50, 0.49, 0.46), 0.0, 0.85, 0),
    "wood_pad": ((0.42, 0.26, 0.10), 0.0, 0.85, 0),
    "duct_yellow": ((0.55, 0.50, 0.16), 0.0, 0.7, 0),
    "muck": ((0.24, 0.16, 0.09), 0.0, 0.95, 0),
    "decal_black": ((0.006, 0.006, 0.007), 0.0, 0.85, 0),
    "cutter_black": ((0.005, 0.005, 0.0065), 0.0, 0.95, 0),
    "stud": ((0.10, 0.088, 0.066), 0.5, 0.6, 0),
    "skin_front": ((0.76, 0.765, 0.74), 0.0, 0.42, 0),
    "skin_tail": ((0.76, 0.765, 0.74), 0.0, 0.42, 0),
    "white_worn": ((0.72, 0.725, 0.71), 0.0, 0.48, 0),
    "wall_scuffed": ((0.74, 0.75, 0.75), 0.0, 0.45, 0),
    "white_cast": ((0.70, 0.70, 0.67), 0.0, 0.5, 0),
    "grey_pocket": ((0.40, 0.40, 0.38), 0.0, 0.6, 0),
    "decal_white": ((0.80, 0.80, 0.78), 0.0, 0.5, 0),
    "decal_red": ((0.60, 0.015, 0.012), 0.0, 0.5, 0),
    "glass": ((0.010, 0.014, 0.020), 0.3, 0.08, 0),
    "lamp_white": ((0.95, 0.97, 1.0), 0.0, 0.2, 4.0),
    "lamp_uv": ((0.22, 0.10, 1.0), 0.0, 0.2, 4.0),
    "lamp_amber": ((0.95, 0.45, 0.02), 0.0, 0.25, 3.0),
    "lamp_green": ((0.03, 0.9, 0.12), 0.0, 0.25, 3.0),
}


def b2g(v):
    """Blender vector -> Godot vector."""
    return [float(v[0]), float(v[2]), float(-v[1])]


def g2b(a):
    """Godot vector -> Blender vector."""
    return Vector((a[0], -a[2], a[1]))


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


def joint(name, parent, pos, kind, axis, lo=None, hi=None, role="", mimic=None, ratio=1.0, offset=0.0, speed=None):
    """Articulation pivot. axis is in GODOT coords (X left, Y up, Z forward), unit length.

    kind: "continuous" | "revolute" (min/max in DEGREES) | "prismatic" (min/max in METRES).
    Rest pose is value 0, and 0 must lie inside [lo, hi].
    mimic: name of another joint; value = ratio * that value + offset (not user-driven).
    speed: suggested max rate, deg/s or m/s.
    """
    assert kind in ("continuous", "revolute", "prismatic"), kind
    e = dict(joint=kind, axis=[float(c) for c in Vector(axis).normalized()], role=role)
    if kind != "continuous":
        assert lo is not None and hi is not None and lo <= 0 <= hi, f"{name}: limits must contain 0"
        e["min"], e["max"] = float(lo), float(hi)
    if mimic:
        e.update(mimic=mimic, ratio=float(ratio), offset=float(offset))
    if speed is not None:
        e["speed"] = float(speed)
    return node(name, parent, pos, **e)


def marker(name, parent, pos, role, **extras):
    """Named attach/emit point with no motion (muck spout, grip point, spray nozzle...)."""
    return node(name, parent, pos, marker=role, **extras)


def ram(name, parent_a, a, parent_b, b, r, stroke=None, barrel_mat="white", rod_mat="chrome", seg=14):
    """Hydraulic cylinder pinned to two moving parts.

    Makes <name>_barrel at a (child of parent_a) and <name>_rod at b (child of parent_b). The Godot rig
    aims each at the other every frame, so a ram is never driven directly.
    """
    a, b = Vector(a), Vector(b)
    n, L = (b - a).normalized(), (b - a).length
    stroke = 0.45 * L if stroke is None else stroke
    na = node(f"{name}_barrel", parent_a, a, joint="aim", target=f"{name}_rod", rest_dir=b2g(n), role="ram")
    nb = node(f"{name}_rod", parent_b, b, joint="aim", target=f"{name}_barrel", rest_dir=b2g(-n), role="ram")
    bl = 0.62 * L
    cyl(f"{name}_b0", na, a, a + n * bl, r, barrel_mat, seg)
    cyl(f"{name}_b1", na, a + n * (bl - 0.06 * L), a + n * bl, r * 1.18, "steel_dark", seg)
    cyl(f"{name}_r0", nb, b, b - n * min(L * 0.96, L - bl + stroke), r * 0.58, rod_mat, seg)
    u, _ = _frame(n)
    for nm, nd, p in (("ea", na, a), ("eb", nb, b)):
        cyl(f"{name}_{nm}", nd, p - u * r * 0.9, p + u * r * 0.9, r * 0.95, barrel_mat, seg)
    return na, nb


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


def arc_plate(name, parent, r0, r1, a0, a1, y0, y1, material, seg=24, bevel=0.0, center=(0, 0)):
    """Solid ring sector about the tunnel (Y) axis. Angles in degrees from +X toward +Z. Span 360 = closed ring."""
    full = abs((a1 - a0) - 360) < 1e-6
    n = seg if full else seg + 1
    v = []
    for i in range(n):
        t = math.radians(a0 + (a1 - a0) * i / seg)
        c, s = math.cos(t), math.sin(t)
        v += [(center[0] + r * c, y, center[1] + r * s) for r, y in ((r0, y0), (r1, y0), (r1, y1), (r0, y1))]
    f = []
    for i in range(seg):
        p, q = i * 4, ((i + 1) % n) * 4
        f += [(p + k, p + (k + 1) % 4, q + (k + 1) % 4, q + k) for k in range(4)]
    if not full:
        f += [(0, 1, 2, 3), tuple((n - 1) * 4 + k for k in range(4))]
    return _obj(name, parent, v, f, material, True, bevel)


def _from_curve(cu, name):
    tmp = bpy.data.objects.new(name + "_c", cu)
    bpy.context.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return bm


def _take(bm):
    bm.verts.index_update()
    v = [p.co.copy() for p in bm.verts]
    f = [tuple(q.index for q in fc.verts) for fc in bm.faces]
    bm.free()
    return v, f


def plate(name, parent, outline_xz, y0, y1, material, holes=(), bevel=0.0):
    """Flat plate normal to Y: outline [(x,z)...] with optional hole outlines, extruded y0..y1."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", abs(y1 - y0) / 2
    for loop in (outline_xz, *holes):
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for p, (x, z) in zip(sp.points, loop):
            p.co = (x, z, 0, 1)
        sp.use_cyclic_u = True
    v, f = _take(_from_curve(cu, name))
    ym = (y0 + y1) / 2
    return _obj(name, parent, [(p.x, ym + p.z, p.y) for p in v], f, material, False, bevel)


def circle(r, n=32, c=(0, 0), a0=0.0):
    """Outline for plate(): n points on a circle of radius r at c."""
    return [(c[0] + r * math.cos(a0 + 2 * math.pi * i / n), c[1] + r * math.sin(a0 + 2 * math.pi * i / n))
            for i in range(n)]


def belt(name, parent, path_yz, x0, x1, material="belt", vscale=1.0):
    """Closed belt loop through [(y,z)...]. UV v = travel distance in metres * vscale, so the rig can scroll it."""
    n = len(path_yz)
    v = [(x, y, z) for y, z in path_yz for x in (x0, x1)]
    f = [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)) for i in range(n)]
    o = _obj(name, parent, v, f, material, True)
    acc = [0.0]
    for i in range(n):
        acc.append(acc[-1] + math.dist(path_yz[i], path_yz[(i + 1) % n]) * vscale)
    uv = o.data.uv_layers.new(name="UVMap")
    for poly in o.data.polygons:
        i = poly.index
        for li in poly.loop_indices:
            vi = o.data.loops[li].vertex_index
            uv.data[li].uv = (vi % 2, acc[i if vi // 2 == i else i + 1])
    return o


def text(name, parent, body, size, material="decal_black", to_world=None, depth=0.0, font=None, align="LEFT"):
    """Text mesh. to_world(u, v) maps text-plane metres (u right, v up) to a world point; use it to wrap on a cylinder."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.resolution_u = body, size, depth, align, 4
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    bm = _from_curve(cu, name)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(3):
        long = [e for e in bm.edges if e.calc_length() > 0.12]
        if long:
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
            bmesh.ops.triangulate(bm, faces=bm.faces)
    v, f = _take(bm)
    return _obj(name, parent, [Vector(to_world(p.x, p.y)) if to_world else p for p in v], f, material)


class Ctx:
    """Shared frames. Every part hangs its nodes from these and never creates or moves them."""

    def __init__(self):
        s = self.S = S
        self.root = node("TBM", None, (0, 0, 0), model="prufrock4_style_tbm", length_m=94.0, bore_m=2 * s["cut_r"])
        self.front = node("FrontShield", self.root, (0, 0, 0))
        self.cutterhead = joint("Cutterhead_spin", self.front, (0, s["y_shield"], 0), "continuous", (0, 0, 1),
                                role="cutterhead", speed=30)
        c = (0, s["y_artic"], 0)
        self.artic_extend = joint("Artic_extend", self.front, c, "prismatic", (0, 0, -1), 0, 0.15, "articulation",
                                  speed=0.02)
        self.artic_yaw = joint("Artic_yaw", self.artic_extend, c, "revolute", (0, 1, 0), -3, 3, "steer", speed=1)
        self.artic_pitch = joint("Artic_pitch", self.artic_yaw, c, "revolute", (1, 0, 0), -2, 3, "steer", speed=1)
        self.mid = node("MidShield", self.artic_pitch, c)
        self.gantries, parent = [], self.mid
        for i in range(s["n_gantries"]):
            p = (0, s["y_gantry"] + i * s["gantry_pitch"], 0)
            yaw = joint(f"Gantry_{i+1:02d}_yaw", parent, p, "revolute", (0, 1, 0), -6 if i == 0 else -8, 6 if i == 0 else 8, "train", speed=5)
            parent = joint(f"Gantry_{i+1:02d}_pitch", yaw, p, "revolute", (1, 0, 0), -3 if i == 0 else -8, 4, "train", speed=5)
            self.gantries.append(parent)
