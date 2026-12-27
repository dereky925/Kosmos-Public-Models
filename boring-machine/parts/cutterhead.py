"""Cutterhead: cross of four spokes with disc cutters, quadrant plates with Y webs, notched rotary shell, drive structure.

Layout measured from the Prufrock-4 photo (p4.json camera, rectified on the face plane). Everything is laid out in the
"spoke frame" (u along spoke 0, v along spoke 1), turned THETA from +X toward +Z.
"""
from kit import *

THETA = math.radians(14.4)     # best fit of 19 cutter pockets in the photo (the view file's 12.8 leaves 3-4 cm error)
Y_SPOKE, Y_PLATE = -0.03, 0.02  # front planes
R_OUT, R_SHELL = 2.114, 2.110
DISC_R = 0.20
FWD = Vector((0, -1, 0))
# track radius of the single-station cutters on each spoke (interlaced, as in the photo)
SINGLES = {0: (1.03, 1.365, 1.71), 1: (0.79, 1.133, 1.471, 1.809),
           2: (0.916, 1.24, 1.558, 1.876), 3: (0.846, 1.194, 1.532, 1.87)}
TWINS = {0: 0.62, 2: 0.50}
R_FLAT = {0: 1.86, 1: 2.0, 2: 2.03, 3: 2.02}      # where the flat spoke face ends
CENTRE = (0.28, 0.06, -0.17, -0.39)               # ring positions along the vertical spoke
# quadrant-local (along clockwise spoke, along next spoke)
TOOLS = {0: ((.72, .93), (1.0, 1.17)), 1: ((.78, .90), (1.01, 1.12), (1.22, 1.31)),
         2: ((1.11, .95), (1.35, 1.19)), 3: ((.84, .67), (1.07, .92), (1.49, .91))}
PORTS = {0: (1.19, .83), 1: (1.42, 1.0), 2: (.86, .66), 3: (1.30, 1.23)}
GAUGE_DEG = {0: (37.2, 62.4), 1: (36.5, 60.5), 2: (36.5, 60.5), 3: (29.8, 54.8)}     # quadrants 0 and 3 measured on the photo
COPY_DEG = {0: 49.2, 1: 48.5, 2: 48.5, 3: 41.9}
CONE = ((Y_PLATE, 1.90), (0.20, R_OUT))


def ang(k, deg=0.0):
    return THETA + k * math.pi / 2 + math.radians(deg)


def rad(a):
    return Vector((math.cos(a), 0, math.sin(a)))


def tan(a):
    return Vector((-math.sin(a), 0, math.cos(a)))


def fillet(pts, seg=4):
    """[(x, y, radius)...] -> rounded outline."""
    out, n = [], len(pts)
    for i, (x, y, r) in enumerate(pts):
        p, a, b = Vector((x, y)), Vector(pts[i - 1][:2]), Vector(pts[(i + 1) % n][:2])
        if r <= 0:
            out.append((x, y))
            continue
        q0, q1 = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        for s in range(seg + 1):
            t = s / seg
            q = q0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + q1 * t ** 2
            out.append((q.x, q.y))
    return out


def inset(pts, d):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    s = 1 if area > 0 else -1
    out, n = [], len(pts)
    for i in range(n):
        p, a, b = Vector(pts[i]), Vector(pts[i - 1]), Vector(pts[(i + 1) % n])
        e0, e1 = (p - a).normalized(), (b - p).normalized()
        n0, n1 = Vector((-e0.y, e0.x)) * s, Vector((-e1.y, e1.x)) * s
        m = (n0 + n1) / max(0.35, 1 + n0.dot(n1))
        q = p + m * d
        out.append((q.x, q.y))
    return out


def extr(name, parent, pts, o, e1, e2, n, d0, d1, material, chamfer=0.0, smooth=False):
    """Extrude outline (in e1,e2 at o) along n from d0 (back) to d1 (front); front edge chamfered."""
    loops = [(pts, d0), (pts, d1 - chamfer)]
    if chamfer:
        loops.append((inset(pts, chamfer), d1))
    m, o = len(pts), Vector(o)
    v = [o + e1 * x + e2 * y + n * d for lp, d in loops for x, y in lp]
    f = [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i)
         for k in range(len(loops) - 1) for i in range(m)]
    f += [tuple(range(m)), tuple(range((len(loops) - 1) * m, len(loops) * m))]
    return mesh(name, parent, v, f, material, smooth)


def boolean(obj, tools, op="DIFFERENCE"):
    """Cut obj with closed solids; cut faces take the tool's material. The tools are deleted."""
    for t in tools:
        md = obj.modifiers.new("b", "BOOLEAN")
        md.operation, md.solver, md.object = op, "EXACT", t
        md.material_mode = "TRANSFER"
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear()
    obj.data = me
    for t in tools:
        bpy.data.objects.remove(t)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-4)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(30))
    return obj


def pocket(rings, h0, h1, tin=0.145, tout=0.212, w=0.066):
    """Clover pocket outline (radial, tangential): body h0..h1 x +-tin with a slot to +-tout at each ring."""
    top = [(h0, tin)]
    for r in sorted(rings):
        top += [(r - w, tin), (r - w, tout), (r + w, tout), (r + w, tin)]
    top.append((h1, tin))
    return top + [(x, -y) for x, y in reversed(top)]


class Cutters:
    def __init__(self, hub):
        self.hub, self.n, self.info = hub, 0, []

    def disc(self, c, axle, n, track, rings, half):
        """Free-spinning disc at c. axle points outward, n = contact normal toward the rock.

        Head spin w about the forward axis moves the contact point at w*track; a disc turning wd about the outward
        axle moves its front point at -wd*DISC_R, so rolling without slip needs wd = +w*track/DISC_R.
        """
        self.n += 1
        nm = f"Cutter_{self.n:02d}"
        j = joint(f"{nm}_spin", self.hub, c, "continuous", b2g(axle), role="cutter", mimic="Cutterhead_spin",
                  ratio=track / DISC_R)
        j["track_radius"], j["disc_radius"] = float(track), DISC_R
        prof = [(-half, .062)] + [(-half, .105)]
        for r in rings:
            prof += [(r - .031, .115), (r - .027, .160), (r - .010, DISC_R), (r + .010, DISC_R), (r + .027, .160),
                     (r + .031, .115)]
        prof += [(half, .105), (half, .062)]
        revolve(f"{nm}_d", j, c, axle, prof, "cutter_black", 28)
        t = axle.cross(n)
        v, f = [], []
        for r in rings:                         # carbide inserts, which also make the rotation readable
            for i in range(10):
                a = 2 * math.pi * i / 10
                d, s = n * math.cos(a) + t * math.sin(a), t * math.cos(a) - n * math.sin(a)
                b = len(v)
                v += [Vector(c) + axle * (r + x * .008) + d * h + s * y * .015
                      for h in (.185, .2045) for x in (-1, 1) for y in (-1, 1)]
                f += [tuple(b + q for q in face) for face in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6),
                                                              (0, 2, 6, 4), (1, 5, 7, 3))]
        mesh(f"{nm}_t", j, v, f, "steel_dark")

    def saddles(self, tag, o, axle, n, blocks, ax0, ax1, top, bottom, tn=.135):
        """Fixed bearing blocks and axle. o = axle centre reference; blocks = [(x0, x1)] along the axle."""
        t = axle.cross(n)
        for i, (x0, x1) in enumerate(blocks):
            q = [(x0, -tn), (x1, -tn), (x1, tn), (x0, tn)]
            extr(f"{tag}_s{i}", self.hub, q, o, axle, t, n, bottom, top, "cutter_black", .010)
            for s in (-1, 1):
                p = Vector(o) + axle * (x0 + x1) / 2 + t * s * .095
                cyl(f"{tag}_b{i}{s}", self.hub, p + n * (top - .01), p + n * (top + .012), .016, "cutter_black", 6)
        cyl(f"{tag}_ax", self.hub, Vector(o) + axle * ax0, Vector(o) + axle * ax1, .055, "carbide", 14, caps=False)


W_NARROW = .238          # +U side of the vertical spoke, measured on the photo; the other flanks are .29


def half_w(k, s):
    """Half width of spoke k on its s*tan side."""
    return W_NARROW if (k, s) in ((1, -1), (3, 1)) else .29


def cross_body(hub, cut):
    """The four spokes as one casting with real pockets."""
    w = .29
    pts = []
    for k in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        r = R_FLAT[k]
        pts += [(c * r + s * w, s * r - c * w), (c * r - s * w, s * r + c * w), (c * w - s * w, s * w + c * w)]
    pts = [(W_NARROW if abs(u - w) < 1e-6 else u, q) for u, q in pts]
    U, V = rad(ang(0)), rad(ang(1))
    o = (0, 0, 0)
    body = extr("cross", hub, pts, o, U, V, FWD, -.44, -Y_SPOKE, "white", .022)
    tools, yc = [], Y_SPOKE - .04 + DISC_R
    top, bot = -Y_SPOKE - .012 + yc, -.41 + yc

    def cutpocket(a, rings, h0, h1):
        tools.append(extr("pk", hub, pocket(rings, h0, h1), o, rad(a), tan(a), FWD, -.41, .2, "carbide"))

    cy = Vector((0, yc, 0))
    cutpocket(ang(1), CENTRE, -.485, .375)
    cut.saddles("cc", cy, V, FWD, [(-.480, -.465), (-.313, -.247), (-.095, -.015), (.137, .203), (.357, .370)],
                -.48, .37, top, bot)
    for r in CENTRE:
        a = V if r > 0 else -V
        cut.disc(cy + V * r, a, FWD, abs(r), (0,), .070)
    for k in range(4):
        d = rad(ang(k))
        if k in TWINS:
            m = TWINS[k]
            cutpocket(ang(k), (m - .1, m + .1), m - .2, m + .2)
            cut.saddles(f"tw{k}", cy, d, FWD, [(m - .195, m - .174), (m - .026, m + .026), (m + .174, m + .195)],
                        m - .195, m + .195, top, bot)
            for s in (-.1, .1):
                cut.disc(cy + d * (m + s), d, FWD, m + s, (0,), .070)
        for i, m in enumerate(SINGLES[k]):
            cutpocket(ang(k), (m,), m - .138, m + .138)
            cut.saddles(f"sg{k}{i}", cy, d, FWD, [(m - .134, m - .078), (m + .078, m + .134)], m - .134, m + .134, top, bot)
            cut.disc(cy + d * m, d, FWD, m, (-.036, .036), .072)
    for u, v in SPOKE_PORTS:
        tools.append(cyl("pp", hub, U * u + V * v + FWD * .2, U * u + V * v - FWD * .06, .05, "carbide", 16))
    boolean(body, tools)
    # spoke ends: slope back to the shell crease at y = 0.33 (long on spoke 0, short on the others)
    for k in range(4):
        d, t, r = rad(ang(k)), tan(ang(k)), R_FLAT[k]
        face = [(r, -Y_SPOKE), (2.30, -.50)] if k == 0 else [(r, -Y_SPOKE), (2.085, -.035), (2.13, -.14)]
        prof = face + [(2.2, -.50), (r - .012, -.44), (r - .012, -Y_SPOKE - .03)]
        if k == 0:
            prof = [(r, -Y_SPOKE), (2.135, -.345), (2.2, -.40), (r - .012, -.40), (r - .012, -Y_SPOKE - .03)]
        wa, wb = half_w(k, -1), half_w(k, 1)
        e = extr(f"end{k}", hub, prof, -t * (wa - .002), d, FWD, t, 0, wa + wb - .004, "white")
        lim = revolve("lim", hub, (0, 0, 0), (0, 1, 0), [(-.2, .3), (-.2, R_OUT), (.42, R_OUT), (.42, .3)], "white", 144)
        boolean(e, [lim], "INTERSECT")
        # scraper teeth along both flanks, over the muck openings
        for s in (-1, 1):
            for i in range(9 if k % 2 else 0):              # the photo shows teeth on the vertical spokes only
                x = 1.03 + i * .104
                if x > R_FLAT[k] - .05:
                    continue
                q = [(-.047, -.02), (.047, -.02), (.030, .046), (-.030, .046)]
                extr(f"sc{k}{s}{i}", hub, q, d * x + t * s * half_w(k, s), d, t * s, FWD, -.17, -.035, "grey", .016)
            extr(f"wb{k}{s}", hub, [(.98, -.01), (R_FLAT[k] - .02, -.01), (R_FLAT[k] - .02, .014), (.98, .014)],
                 t * s * half_w(k, s), d, t * s, FWD, -.24, -.10, "steel_dark", .005)


SPOKE_PORTS = ((-.185, .56), (.185, -.60))


def plates(hub, cut):
    a_n, a_r = Vector((CONE[1][0] - CONE[0][0], CONE[1][1] - CONE[0][1])).normalized()
    side = [(.95, .215, 0), (.965, .655, .16), (1.40, .70, 0), (1.85, .80, 0), (2.25, .95, 0)]
    side_b = [(.95, .215, 0), (.965, .635, .15), (1.40, .675, 0), (1.85, .725, 0), (2.25, .79, 0)]
    out = [(.765, .215, 0)] + side + [(b, a, r) for a, b, r in reversed(side_b)] + \
          [(.215, .765, 0), (.54, .775, .05), (.775, .54, .05)]
    pts = fillet(out)
    foam = 0
    for k in range(4):
        A, B = rad(ang(k)), rad(ang(k + 1))
        body = extr(f"plate{k}", hub, pts, (0, 0, 0), A, B, FWD, -.34, -Y_PLATE, "white", .028)
        lim = revolve("lim", hub, (0, 0, 0), (0, 1, 0),
                      [(Y_PLATE - .01, .3), (Y_PLATE - .01, 1.888), *CONE[:1], CONE[1], (.6, R_OUT), (.6, .3)], "white", 144)
        boolean(body, [lim], "INTERSECT")
        tools = []
        for i, (a, b) in enumerate(TOOLS[k]):
            p = A * a + B * b
            tools.append(cyl("th", hub, p + FWD * .1, p - FWD * .12, .076, "steel_dark", 20))
            nm = f"tool{k}{i}"
            at = lambda y: Vector((p.x, y, p.z))
            cyl(nm + "a", hub, at(.115), at(.012), .070, "steel_dark", 18)
            cyl(nm + "b", hub, at(.02), at(-.040), .056, "stud", 18)
            cyl(nm + "c", hub, at(-.040), at(-.058), .056, "stud", 18, r1=.038)
            cyl(nm + "d", hub, at(-.050), at(-.066), .028, "steel", 6)
        a, b = PORTS[k]
        p = A * a + B * b
        tools.append(cyl("fp", hub, p + FWD * .1, p - FWD * .09, .054, "carbide", 18))
        foam_port(hub, foam := foam + 1, p, .02)
        boolean(body, tools)
        # gauge cutters in the chamfer
        sh = []
        for i, g in enumerate(GAUGE_DEG[k]):
            r_, t_ = rad(ang(k, g)), tan(ang(k, g))
            n = (r_ * a_n + FWD * a_r).normalized()
            ax = r_ * a_r - FWD * a_n          # outward along the cone
            mid = r_ * 2.008 + Vector((0, .110, 0))
            pk = pocket((0,), -.144, .136, .165, .235)
            for tgt in (tools2 := []), sh:
                tgt.append(extr("gp", hub, pk, mid, ax, t_, n, -.33, .15, "carbide"))
            boolean(body, tools2)
            tip = .042
            c = mid + n * (tip - DISC_R)
            tag = f"gg{k}{i}"
            cut.disc(c, ax, n, 2.008 + tip * a_n, (-.034, .034), .072)
            cut.saddles(tag, c, ax, n, [(-.138, -.078), (.078, .130)], -.138, .130, DISC_R - tip - .008, -.17, .155)
            # tub behind the plate
            tub = extr(tag + "tub", hub, [(-.16, -.243), (.10, -.243), (.10, .243), (-.16, .243)], mid, ax, t_, n, -.392, -.12, "grey")
            boolean(tub, [extr("tp", hub, [(-.143, -.232), (.084, -.232), (.084, .232), (-.143, .232)], mid, ax, t_, n, -.374, .1, "carbide")])
        COPY.setdefault(k, sh)
        g = ang(k, COPY_DEG[k])
        r_, t_ = rad(g), tan(g)
        hole = lambda: extr("cp", hub, [(1.80, -.08), (2.3, -.08), (2.3, .08), (1.80, .08)], (0, 0, 0), r_, t_, FWD,
                            -.232, -.068, "white")
        boolean(body, [hole()])
        sh.append(hole())
        copy = k in (0, 2)
        par = hub
        if copy:
            par = joint(f"CopyCutter_{k // 2 + 1:02d}_extend", hub, r_ * 1.98 + Vector((0, .15, 0)), "prismatic",
                        b2g(r_), 0, .06, "copy_cutter", speed=.02)
        prof = [(1.815, -.082), (1.972, -.082), (2.126, -.198), (2.126, -.220), (1.815, -.220)]
        extr(f"cpb{k}", par, prof, -t_ * .068, r_, FWD, t_, 0, .136, "carbide")
        extr(f"cpt{k}", par, [(1.990, -.080), (2.060, -.134), (2.052, -.146), (1.982, -.092)], -t_ * .05, r_, FWD, t_, 0, .10,
             "steel" if copy else "steel_dark")
    U, V = rad(ang(0)), rad(ang(1))
    for u, v in SPOKE_PORTS:
        foam_port(hub, foam := foam + 1, U * u + V * v, Y_SPOKE)


COPY = {}


def foam_port(hub, i, p, y):
    at = lambda d: Vector((p.x, y + d, p.z))
    cyl(f"fpn{i}", hub, at(.085), at(.030), .022, "steel", 10)
    cyl(f"fpc{i}", hub, at(.095), at(.055), .046, "steel_dark", 14)
    marker(f"Foam_{i:02d}", hub, at(-.005), "foam_nozzle", dir=b2g(FWD))


def shell(hub):
    r, gr = R_SHELL, .026
    prof = [(.12, 2.045), (.12, r - .012), (.132, r)]
    for y in (.470, .580):
        prof += [(y - .021, r), (y - .015, r - gr), (y + .015, r - gr), (y + .021, r)]
    prof += [(.650, r), (.658, r - .008), (.658, 2.045)]
    s = revolve("shell", hub, (0, 0, 0), (0, 1, 0), prof, "white", 144)
    tools = [t for l in COPY.values() for t in l]
    COPY.clear()
    for k in range(4):
        d, t = rad(ang(k)), tan(ang(k))
        tools.append(extr("nt", hub, [(-.66, .2), (.66, .2), (.61, -.13), (.55, -.235), (-.55, -.235), (-.61, -.13)],
                          (0, 0, 0), t, FWD, d, 1.7, 2.4, "white"))
        g = math.degrees(ang(k))
        tools.append(arc_plate("lip", hub, 2.086, 2.3, g - 14.8, g + 14.8, 0, .310, "white", 12))
    boolean(s, tools)
    for i, y in enumerate((.470, .580)):
        revolve(f"groove{i}", hub, (0, 0, 0), (0, 1, 0), [(y - .014, r - .040), (y - .014, r - gr + .004), (y + .014, r - gr + .004),
                                                      (y + .014, r - .040)], "seal_black", 128)
    # dark seal gap ahead of the shield, muck-stained liner inside
    revolve("seal", hub, (0, 0, 0), (0, 1, 0), [(.652, 2.02), (.652, 2.070), (.712, 2.070), (.712, 2.02)], "cutter_black", 128)
    revolve("liner", hub, (0, 0, 0), (0, 1, 0), [(.345, 2.030), (.345, 2.048), (.648, 2.048), (.648, 2.030)], "grey", 96)
    for k in range(4):                          # wear-plate seams beside each spoke
        for s in (-1, 1):
            g = math.degrees(ang(k)) + s * 12.2
            arc_plate(f"seam{k}{s}", hub, 2.10, R_SHELL + .004, g - .12, g + .12, .335, .452, "grey_light", 1)


def structure(hub):
    """Rear ring, support arms, drive flange, mixing arms and foam lines (what you see through the openings)."""
    arc_plate("rear_ring", hub, 1.34, 1.58, 0, 360, .437, .545, "grey", 72, .010)
    arc_plate("flange", hub, .80, 1.14, 0, 360, .955, 1.075, "grey", 72, .010)
    arc_plate("flange_lip", hub, .86, 1.08, 0, 360, 1.072, 1.095, "steel", 64)
    # mates with the main-drive drum (shields: r 1.715-1.785 from y 0.735)
    arc_plate("drum_flange", hub, 1.665, 1.800, 0, 360, .600, .731, "grey", 96, .006)
    for i in range(36):
        d = rad(ang(0) + 2 * math.pi * (i + .5) / 36) * 1.70
        cyl(f"db{i}", hub, d + Vector((0, .572, 0)), d + Vector((0, .602, 0)), .021, "steel_dark", 6)
    for i in range(32):
        d = rad(2 * math.pi * i / 32) * 1.10
        cyl(f"fb{i}", hub, d + Vector((0, .925, 0)), d + Vector((0, .957, 0)), .024, "steel_dark", 6)
    for k in range(4):
        d, t = rad(ang(k)), tan(ang(k))
        arm = [(1.02, -.43), (1.79, -.43), (1.79, -.625), (1.712, -.64), (1.712, -.748), (1.38, -.765), (1.10, -.965), (.84, -.965), (.90, -.70)]
        extr(f"arm{k}", hub, arm, -t * .15, d, FWD, t, 0, .30, "grey")
        for s in (-1, 1):
            extr(f"gus{k}{s}", hub, [(1.10, -.54), (1.64, -.54), (1.26, -.76), (1.08, -.92), (.98, -.92)], t * (s * .165 - .015), d, FWD, t,
                 0, .03, "grey")
        # standoff tying the quadrant plate to the ring
        m = rad(ang(k, 45)) * 1.46
        cyl(f"so{k}", hub, m + Vector((0, .335, 0)), m + Vector((0, .44, 0)), .085, "grey", 16)
        # mixing arm: round bar and hard-faced paddle; alternate radii sweep the whole chamber
        r = (1.49, 1.38)[k % 2]
        a = ang(k, 24)
        p = rad(a) * r
        y1 = (.83, .79)[k % 2]
        cyl(f"mx{k}", hub, p + Vector((0, .54, 0)), p + Vector((0, y1, 0)), .055, "steel_dark", 14)
        cyl(f"mxc{k}", hub, p + Vector((0, .54, 0)), p + Vector((0, .60, 0)), .085, "grey", 14)
        pd = [(-.085, -.045), (.085, -.045), (.075, .045), (-.075, .045)]
        extr(f"mxp{k}", hub, pd, p, rad(a), tan(a), Vector((0, 1, 0)), y1 - .16, y1 + .02, "steel_dark", .012)
    # rotary-joint stub and foam hoses to the ports
    revolve("stub", hub, (0, 0, 0), (0, 1, 0), [(.435, .05), (.435, .30), (.50, .30), (.52, .19), (.84, .19), (.86, .24),
                                             (.93, .24), (.93, .05)], "grey", 32)
    for k in range(4):
        a, b = PORTS[k]
        p = rad(ang(k)) * a + rad(ang(k + 1)) * b
        g = ang(k, 45)
        q = rad(g)
        tube(f"foam{k}", hub, [q * .18 + Vector((0, .70, 0)), q * .55 + Vector((0, .70, 0)), q * .95 + Vector((0, .60, 0)),
                               p + Vector((0, .40 if k == 2 else .62, 0)), p + Vector((0, .335, 0))], .022, "hose", 8, .08)
        cyl(f"foamn{k}", hub, p + Vector((0, .332, 0)), p + Vector((0, .375, 0)), .036, "steel", 8)


def build(ctx):
    hub = ctx.cutterhead
    cut = Cutters(hub)
    cross_body(hub, cut)
    plates(hub, cut)
    shell(hub)
    structure(hub)
    marker("CutFace", hub, (0, Y_SPOKE - .04, 0), "muck_source", radius=2.13, dir=b2g(FWD))
