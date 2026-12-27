"""Precast lining ring: six trapezoidal segments (three keys, three counter-keys), asset "ring".

segment() is shared with erector.py. A segment is modelled once at the invert (centre angle -90 deg, y 0..1.524)
and rotated about the tunnel axis into place, so nodes stay unrotated. Neighbours alternate between wide-rear and
wide-front, so a 120 deg turn maps the ring on to itself and a 60 deg turn swaps the two types.
"""
from kit import *

IR, OR, W = S["lining_ir"], S["lining_or"], S["ring_w"]
Y0, Y1 = 0.005, W - 0.005            # concrete end faces; gasket, pads fill the last 5 mm
TAPER = 2.4                          # joint skew, deg at each ring face
GAP = 0.09                           # half joint gap, deg
PADS, DOWELS = (-25.6, -18.7, -9.0, 0, 9.0, 18.7, 25.6), (-14.0, 14.0)
_cache = {}


def _half(y, t):
    return 30 - GAP + t * TAPER * (2 * y / W - 1)


def _p(phi, r, y):
    a = math.radians(phi)
    return Vector((r * math.sin(a), y, -r * math.cos(a)))


def _body(t, n=26):
    c = 0.009
    k = 6                                       # rows along y: the skewed joint faces are helicoids, not planes
    ys = [Y0 + c + (Y1 - Y0 - 2 * c) * i / k for i in range(k + 1)]
    prof = [(IR, y) for y in ys] + [(IR + c, Y1), (OR - c, Y1)] + [(OR, y) for y in reversed(ys)] + [(OR - c, Y0), (IR + c, Y0)]
    m = len(prof)
    v = [_p(_half(y, t) * (2 * i / n - 1), r, y) for i in range(n + 1) for r, y in prof]
    f = [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for i in range(n) for k in range(m)]
    for b in (0, n * m):
        f += [(b + i, b + i + 1, b + 2 * k + 2 - i, b + 2 * k + 3 - i) for i in range(k)]
        f += [(b + k, b + k + 1, b + k + 2, b + k + 3), (b + 0, b + 2 * k + 3, b + 2 * k + 4, b + 2 * k + 5)]
    return v, f


def _cutters(t):
    """Grip sockets (centre + diamond) and two wedge-shaped bolt pockets."""
    v, f = [], []

    def add(vs, fs):
        b = len(v)
        v.extend(vs)
        f.extend(tuple(b + i for i in q) for q in fs)

    for u, y, r, d in SOCKETS:
        c, n = _p(math.degrees(u / IR), IR, y), 14
        o = _p(math.degrees(u / IR), 1, 0)
        s = Vector((-o.z, 0, o.x))
        vs = [c + o * h + (s * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * r for h in (-0.04, d)
              for a in (2 * math.pi * i / n for i in range(n))]
        add(vs, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))])
    for sx in (-1, 1):
        for y in (0.30, W - 0.30):
            a, b = sx * 23.6, sx * 17.5
            add([_p(a, IR - .02, y - .055), _p(a, IR - .02, y + .055), _p(a, IR + .075, y + .045), _p(a, IR + .075, y - .045),
                 _p(b, IR - .012, y - .012), _p(b, IR - .012, y + .012)],
                [(0, 1, 2, 3), (0, 1, 5, 4), (3, 2, 5, 4), (0, 3, 4), (1, 2, 5)])
    return v, f


SOCKETS = [(0, W / 2, 0.034, 0.10), (-0.22, W / 2, 0.046, 0.075), (0.22, W / 2, 0.046, 0.075),
           (0, W / 2 - 0.22, 0.046, 0.075), (0, W / 2 + 0.22, 0.046, 0.075)]


def _boolean(body, cut):
    obs = []
    for nm, (v, f) in (("seg_tmp", body), ("seg_cut", cut)):
        me = bpy.data.meshes.new(nm)
        me.from_pydata([tuple(p) for p in v], [], f)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(nm, me)
        bpy.context.collection.objects.link(o)
        obs.append(o)
    m = obs[0].modifiers.new("b", "BOOLEAN")
    m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", obs[1]
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = obs[0].evaluated_get(dg).to_mesh()
    out = [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
    for o in obs:
        d = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(d)
    return out


def _parts(t):
    if t in _cache:
        return _cache[t]
    acc = {}

    def add(material, vs, fs):
        v, f = acc.setdefault(material, ([], []))
        b = len(v)
        v.extend(vs)
        f.extend(tuple(b + i for i in q) for q in fs)

    def block(material, p, us, vs, ws, n=1):
        """Box in curved coordinates: p(u, v, w) -> point; n divisions along u."""
        pts = [p(us[0] + (us[1] - us[0]) * i / n, b, c) for i in range(n + 1)
               for b, c in ((vs[0], ws[0]), (vs[1], ws[0]), (vs[1], ws[1]), (vs[0], ws[1]))]
        add(material, pts, [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k)
                            for i in range(n) for k in range(4)] + [(0, 1, 2, 3), tuple(4 * n + k for k in range(4))])

    def disc(material, c, d, r0, r1, h, n=12):
        d = d.normalized()
        u = d.cross(Vector((0.3, 0.2, 1))).normalized()
        w = d.cross(u)
        add(material, [c + d * k + (u * math.cos(a) + w * math.sin(a)) * r for k, r in ((0, r0), (h, r1))
                       for a in (2 * math.pi * i / n for i in range(n))],
            [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))])

    arc = lambda u, r, y: _p(u * _half(y, t), r, y)
    # gasket frame round all four edge faces
    for y0, y1 in ((0.001, Y0 + .004), (Y1 - .004, W - .001)):
        block("rubber", arc, (-.999, .999), (1.952, 2.000), (y0, y1), 20)
    for s in (-1, 1):
        side = lambda y, r, e, s=s: _p(s * (_half(y, t) + e), r, y)
        block("rubber", side, (.003, W - .003), (1.952, 2.000), (-.10, .055), 6)
        block("grey_light", side, (.22, W - .22), (1.905, 1.935), (-.10, .035), 4)                 # guide-rod groove
        block("wood_pad", side, (.10, .42), (1.862, 1.890), (-.10, .030), 2)
        block("wood_pad", side, (W - .42, W - .10), (1.862, 1.890), (-.10, .030), 2)
        for y in (.30, W - .30):
            c = side(y, 1.900, .036)
            disc("carbide", c, side(y, 1.900, 1.0) - c, .021, .021, .0008, 10)
    ang = lambda u, r, y: _p(u, r, y)
    for a in PADS:
        block("wood_pad", ang, (a - 2.0, a + 2.0), (1.856, 1.940), (Y1 - .004, W - .0012), 2)
    for a in DOWELS:
        c = _p(a, 1.905, Y1 - .004)
        disc("decal_white", c, Vector((0, 1, 0)), .034, .034, .012, 12)
        disc("decal_white", c, Vector((0, 1, 0)), .024, .021, .070, 10)
        disc("decal_white", c + Vector((0, .070, 0)), Vector((0, 1, 0)), .029, .018, .035, 10)
        disc("carbide", _p(a, 1.905, .0035), Vector((0, 1, 0)), .032, .032, .004, 12)
    # socket inserts and the cast-in cross that the pick camera aims at
    for u, y, r, d in SOCKETS:
        o = _p(math.degrees(u / IR), 1, 0)
        disc("steel_dark", _p(math.degrees(u / IR), IR + d - .004, y), o, r * .97, r * .97, .008)
    k = math.degrees(1 / IR)
    for s in (-1, 1):
        block("grey", ang, (s * .045 * k, s * .165 * k), (IR - .001, IR + .003), (W / 2 - .003, W / 2 + .003), 2)
        block("grey", ang, (-.003 * k, .003 * k), (IR - .001, IR + .003), (W / 2 + s * .045, W / 2 + s * .165))
    _cache[t] = [("concrete", *_boolean(_body(t), _cutters(t)))] + [(m, v, f) for m, (v, f) in acc.items()]
    return _cache[t]


def _radial_normals(o, origin, axis_pt):
    """The sockets split the curved faces into thin triangles: give those true cylinder normals, everything else flat."""
    me = o.data
    out = [None] * len(me.loops)
    for p in me.polygons:
        c = p.center + origin - axis_pt
        c.y = 0
        curved = abs(p.normal.dot(c.normalized())) > .995 and (abs(c.length - IR) < .004 or abs(c.length - OR) < .004)
        for li in p.loop_indices:
            q = me.vertices[me.loops[li].vertex_index].co + origin - axis_pt
            q.y = 0
            out[li] = q.normalized() * (1 if p.normal.dot(c) > 0 else -1) if curved else p.normal.copy()
    me.normals_split_custom_set(out)


def segment(name, parent, turn=0.0, kind=1, dy=0.0, lift=0.0, mark=None):
    """Lining segment under `parent`. turn: deg about the tunnel axis from the invert, + toward +X. kind +1 = wide rear,
    -1 = wide front. dy: axial shift. lift: radial shift toward the axis (retracted or riding on the shuffler)."""
    a = math.radians(turn)
    rot = Matrix.Rotation(-a, 3, "Y")
    fix = lambda p: rot @ (Vector(p) + Vector((0, dy, lift)))
    for m, v, f in _parts(kind):
        o = mesh(f"{name}_{m}", parent, [fix(p) for p in v], f, m, smooth=(m == "concrete"))
        if m == "concrete":
            _radial_normals(o, world(parent), fix(Vector()))
    if mark:
        text(f"{name}_mark", parent, mark, .075, "grey", to_world=lambda u, v: fix(_p(9 - math.degrees(u / IR), IR - .0012, W - .16 - v)))


def build(ctx):
    for i in range(6):
        a = math.radians(-90 + 60 * i)
        n = node(f"Segment_{i+1:02d}", ctx.root, (IR * math.cos(a), W / 2, IR * math.sin(a)), marker="ring_segment", index=i + 1,
                 angle_deg=float(60 * i), kind="wide_rear" if i % 2 == 0 else "wide_front")
        segment(f"sg{i+1}", n, 60 * i, 1 if i % 2 == 0 else -1, mark=f"{'ABCDEF'[i]} 0512{i+1}")
