"""Segment erector and shuffler. Everything hangs from ctx.mid.

Erector chain, as read from the footage:
  Erector_rotate   slewing ring bolted to the shields' support ring (y 6.64-6.885)
    Erector_arm_L_extend / _R_extend   radial slides, pushed by the lift rams; each carries one telescopic axial column
      Erector_travel   outer column tubes, saddle and the curved yoke plate that ties the tube ends together
        Erector_head_roll > _pitch > _yaw   gripper box on a gimbal
          Erector_grip   threaded pick
At rest the head points straight down, retracted by STROKE, over the place where the ring is built.
"""
import kit
import ring
from kit import *

STROKE = 0.45
SEG_Y = 8.76                          # segment centre at rest = centre of the ring being built (8.0 - 9.52)
GRIP_Z = -(S["lining_ir"] - STROKE)   # -1.38
CZ = STROKE                           # retracted segment's centre of curvature, (0, CZ)
COL = (0.65, -0.97)                   # column centres (+-x, z) at rest
D_COL = math.hypot(COL[0], CZ - COL[1])
TH_COL = math.degrees(math.atan2(COL[0], CZ - COL[1]))


# ---- small helpers ------------------------------------------------------------------------------------------
def loc(th, d):
    """Polar about the retracted segment's centre of curvature; th from straight down toward +X."""
    a = math.radians(th)
    return d * math.sin(a), CZ - d * math.cos(a)


def pol(a, r, y):
    """Polar about the tunnel axis; a from +X toward +Z."""
    return r * math.cos(math.radians(a)), y, r * math.sin(math.radians(a))


def bolts(name, parent, pts, d, r, h, material="steel_dark", n=6):
    d = Vector(d).normalized()
    u, w = kit._frame(d)
    v, f = [], []
    for c in pts:
        b, c = len(v), Vector(c)
        v += [c + d * k + (u * math.cos(a) + w * math.sin(a)) * r for k in (0, h) for a in (2 * math.pi * i / n for i in range(n))]
        f += [(b + i, b + (i + 1) % n, b + (i + 1) % n + n, b + i + n) for i in range(n)]
        f += [tuple(b + i for i in range(n)), tuple(b + n + i for i in range(n))]
    return mesh(name, parent, v, f, material)


def obox(name, parent, a, b, w, h, material, up=(0, 1, 0), bevel=0.004):
    """Box from a to b; h along `up`, w across."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    s = d.cross(Vector(up)).normalized()
    t = s.cross(d)
    v = [p + s * i * w / 2 + t * j * h / 2 for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return mesh(name, parent, v, [(0, 1, 2, 3), (4, 5, 6, 7)] + [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)],
                material, bevel=bevel)


def panel(name, parent, outline, holes, t, to_world, material):
    """Plate with holes on any plane: to_world(u, v, w), w across the thickness."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", t / 2
    for lp in (outline, *holes):
        sp = cu.splines.new("POLY")
        sp.points.add(len(lp) - 1)
        for p, (x, z) in zip(sp.points, lp):
            p.co = (x, z, 0, 1)
        sp.use_cyclic_u = True
    v, f = kit._take(kit._from_curve(cu, name))
    return mesh(name, parent, [to_world(p.x, p.y, p.z) for p in v], f, material)


def polar_block(name, parent, a0, a1, r0, r1, y0, y1, material, n=2):
    return arc_plate(name, parent, r0, r1, a0, a1, y0, y1, material, n)


def yoke_outline(ri, ro, boss, horn=None, neck=0.0):
    """Curved plate from boss to boss, bosses bulging inward. horn: end angle of the +X hook past the boss."""
    hw = math.degrees(math.asin(boss / D_COL))
    circ = lambda c, a: (c[0] + boss * math.cos(math.radians(a)), c[1] + boss * math.sin(math.radians(a)))
    L, R = loc(TH_COL, D_COL), loc(-TH_COL, D_COL)
    out = []
    # outer edge from the right boss to the left end
    aR = -90 - TH_COL
    e = horn if horn else TH_COL
    n = max(28, int((e + TH_COL) / 2))
    out += [loc(-TH_COL + (e + TH_COL) * i / n, ro) for i in range(n + 1)]
    aL = -90 + TH_COL
    if horn:
        wh = ro - neck
        mid = (ro + neck) / 2
        c = loc(horn, mid)
        t = -90 + horn
        out += [(c[0] + wh / 2 * math.cos(math.radians(t + k)), c[1] + wh / 2 * math.sin(math.radians(t + k))) for k in (45, 90, 135)]
        m = 14
        th0 = TH_COL + hw + 5.0
        out += [loc(horn + (th0 - horn) * i / m, neck) for i in range(m + 1)]
        # rounded notch up on to the boss
        for q, dd in ((3.4, -.004), (2.0, -.018), (.9, -.045)):
            out.append(loc(TH_COL + hw + q, neck + dd))
        a0 = 105
    else:
        a0 = 15
    out += [circ(L, aL + a) for a in range(a0, 226, 8)]
    m = 24
    t1 = TH_COL - hw - 2.6
    out += [loc(TH_COL - hw - .4, ri - .028), loc(TH_COL - hw - 1.4, ri - .008)]
    out += [loc(t1 - 2 * t1 * i / m, ri) for i in range(m + 1)]
    out += [loc(-(TH_COL - hw - 1.4), ri - .008), loc(-(TH_COL - hw - .4), ri - .028)]
    out += [circ(R, aR + a) for a in range(135, 346, 8)]
    return out


# ---- slewing ring -------------------------------------------------------------------------------------------
def slew_ring(mid):
    g = .006
    pr = [(6.66, 1.375), (6.93, 1.375), (6.93, 1.43), (6.93 - g, 1.43), (6.93 - g, 1.442), (6.93, 1.442), (6.93, 1.535),
          (6.93 - g, 1.535), (6.93 - g, 1.547), (6.93, 1.547), (6.93, 1.70), (6.888, 1.70), (6.888, 1.497), (6.66, 1.497)]
    revolve("er_fix", mid, (0, 0, 0), (0, 1, 0), pr, "white", 128)
    bolts("er_fixb", mid, [pol(i * 10 + 5, 1.62, 6.928) for i in range(36)], (0, 1, 0), .017, .014)
    bolts("er_fixc", mid, [pol(i * 15, 1.485, 6.928) for i in range(24)], (0, 1, 0), .010, .008)
    # cam followers that hold the rotating race
    bolts("er_cam", mid, [pol(i * 30 + 12, 1.396, 6.928) for i in range(12)], (0, 1, 0), .027, .030, "steel", 12)
    bolts("er_camp", mid, [pol(i * 30 + 12, 1.396, 6.957) for i in range(12)], (0, 1, 0), .011, .012, "steel_dark", 8)
    rot = joint("Erector_rotate", mid, (0, 6.90, 0), "revolute", (0, 0, 1), -200, 200, "erector", speed=12)
    pr = [(6.64, 1.225), (6.98, 1.225), (6.98, 1.345), (6.965, 1.366), (6.64, 1.366)]
    revolve("er_race", rot, (0, 0, 0), (0, 1, 0), pr, "white", 128)
    # external ring gear ahead of the race
    nt, rp = 105, 1.312
    o = []
    for i in range(nt):
        for f, r in ((-.27, rp - .015), (-.14, rp + .012), (.14, rp + .012), (.27, rp - .015)):
            a = 2 * math.pi * (i + f) / nt
            o.append((r * math.cos(a), r * math.sin(a)))
    plate("er_gear", rot, o, 6.555, 6.638, "steel_dark", [circle(1.235, 48)])
    # two slew motors with pinions
    np_, pp = 8, .100
    for k, a in enumerate((20, 160)):
        c = pol(a, rp + pp + .001, 0)
        pj = joint(f"Erector_pinion_{k+1:02d}_spin", mid, (c[0], 6.58, c[2]), "continuous", (0, 0, 1), role="gear",
                   mimic="Erector_rotate", ratio=-nt / np_)
        ph = math.radians(a) + math.pi + math.pi / np_
        o = [(c[0] + r * math.cos(ph + 2 * math.pi * (i + f) / np_), c[2] + r * math.sin(ph + 2 * math.pi * (i + f) / np_))
             for i in range(np_) for f, r in ((-.30, pp - .015), (-.13, pp + .012), (.13, pp + .012), (.30, pp - .015))]
        plate(f"er_pin{k}", pj, o, 6.545, 6.605, "steel")
        cyl(f"er_pins{k}", pj, (c[0], 6.50, c[2]), (c[0], 6.606, c[2]), .034, "steel", 10)
        polar_block(f"er_mm{k}", mid, a - 7, a + 7, 1.30, 1.70, 6.500, 6.535, "white", 5)
        for s in (-1, 1):
            polar_block(f"er_ms{k}{s}", mid, a + s * 5.8 - .9, a + s * 5.8 + .9, 1.56, 1.69, 6.53, 6.616, "white", 1)
        for (r, y0, y1, m) in ((.105, 6.40, 6.50, "white"), (.086, 6.24, 6.40, "white"), (.070, 6.08, 6.24, "motor_blue"),
                               (.078, 6.06, 6.085, "steel_dark")):
            cyl(f"er_m{k}{y0}", mid, (c[0], y0, c[2]), (c[0], y1, c[2]), r, m, 16)
        bolts(f"er_mb{k}", mid, [(c[0] + .09 * math.cos(q), 6.40, c[2] + .09 * math.sin(q)) for q in (i * math.pi / 4 for i in range(8))],
              (0, -1, 0), .008, .008)
    # work lamps on the fixed ring
    for a in (35, 145, 215, 325):
        p, q = pol(a - 2.6, 1.66, 6.944), pol(a + 2.6, 1.66, 6.944)
        obox(f"er_lh{a}", mid, p, q, .050, .045, "grey")
        obox(f"er_ll{a}", mid, Vector(p) + Vector((0, .024, 0)), Vector(q) + Vector((0, .024, 0)), .030, .012, "lamp_white", bevel=0)
    return rot


def triangles(u0, u1, v0, v1, n, m=.021):
    """Truss pattern: row of alternating triangular holes."""
    w = (u1 - u0) / n
    out = []
    for i in range(n):
        a, b = u0 + i * w, u0 + (i + 1) * w
        out.append([(a + m, v0), (b - m, v0), ((a + b) / 2, v1 - m)])
        if i < n - 1:
            out.append([(b - w / 2 + m, v1), (b + w / 2 - m, v1), (b, v0 + m)])
    return out


def rotor(rot):
    """What turns with the ring but never slides: radial slideways, ram feet, cable boxes, arc covers."""
    for s, t in ((-1, "R"), (1, "L")):
        a = -90 + s * 45
        arc_plate(f"rt_ch{t}", rot, 1.15, 1.66, a - 19, a + 19, 6.984, 7.016, "white", 10)
        arc_plate(f"rt_chr{t}", rot, 1.60, 1.66, a - 18, a + 18, 7.016, 7.040, "white", 8)
        bolts(f"rt_chb{t}", rot, [pol(a + k, 1.30, 7.015) for k in (-17, -13, -9, 9, 13, 17)], (0, 1, 0), .014, .012)
        x = s * .865
        box(f"rt_rail{t}", rot, (x, 7.045, -1.045), (.085, .060, .75), "white", .006)
        box(f"rt_way{t}", rot, (x, 7.083, -1.045), (.055, .018, .72), "steel", .002)
        # ram foot: bracket standing off the race
        fx, fz = s * 1.20, -.15
        for dy in (7.215, 7.405):
            plate(f"rt_ft{t}{dy}", rot, [(fx + s * .10, fz - .10), (fx - s * .02, fz - .10), (fx - s * .07, fz), (fx - s * .02, fz + .10), (fx + s * .10, fz + .10)],
                  dy, dy + .03, "white", bevel=.003)
        box(f"rt_fb{t}", rot, (fx + s * .085, 7.21, fz), (.05, .46, .22), "white", .006)
        cyl(f"rt_pin{t}", rot, (fx, 7.20, fz), (fx, 7.45, fz), .028, "steel", 12)
        # valve/junction cabinet and the perforated square cable carrier behind it
        cx, cz, h = s * 1.18, .44, .11
        box(f"rt_cab{t}", rot, (cx, 7.26, cz), (.25, .50, .25), "white", .010)
        box(f"rt_cabl{t}", rot, (cx, 7.26, cz + .131), (.19, .42, .014), "grey_light", .003)
        obox(f"rt_cabw{t}", rot, (cx + s * .1255, 7.10, cz + .02), (cx + s * .1255, 7.22, cz + .02), .10, .003, "decal_white", up=(1, 0, 0), bevel=0)
        obox(f"rt_cabw2{t}", rot, (cx + s * .1275, 7.10, cz + .055), (cx + s * .1275, 7.22, cz + .055), .03, .003, "decal_red", up=(1, 0, 0), bevel=0)
        for dy in (-.15, .15):
            tube(f"rt_cabh{t}{dy}", rot, [(cx - .035, 7.26 + dy, cz + .13), (cx - .035, 7.26 + dy, cz + .162), (cx + .035, 7.26 + dy, cz + .162),
                                          (cx + .035, 7.26 + dy, cz + .13)], .005, "steel_dark", 5, .01)
        y0, y1 = 7.53, 8.92
        for k, (ux, uz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
            f = lambda u, v, w, ux=ux, uz=uz: Vector((cx + ux * (h - .003 + w) - uz * v, u, cz + uz * (h - .003 + w) + ux * v))
            panel(f"rt_cc{t}{k}", rot, [(y0, -h + .004), (y1, -h + .004), (y1, h - .004), (y0, h - .004)],
                  triangles(y0 + .03, y1 - .03, -h + .022, h - .022, 9), .006, f, "white")
        X = [[(-.045, .080), (.045, .080), (0, .022)], [(-.045, -.080), (.045, -.080), (0, -.022)],
             [(-.082, .062), (-.082, -.062), (-.022, 0)], [(.082, .062), (.082, -.062), (.022, 0)]]
        q = h + .012
        plate(f"rt_cce{t}", rot, [(cx + a, cz + b) for a, b in ((-q, -q), (q, -q), (q, q), (-q, q))], y1, y1 + .010, "white",
              [[(cx + a, cz + b) for a, b in hh] for hh in X])
        for i in range(3):
            tube(f"rt_cab{t}{i}", rot, [(cx + (i - 1) * .055, 7.50, cz - .02), (cx + (i - 1) * .05, 8.2, cz - .05), (cx + (i - 1) * .055, 8.86, cz - .03)],
                 .021, "hose_red" if i == 1 else "hose", 7)
        # hoses from cabinet to ram foot
        for i in range(3):
            tube(f"rt_h{t}{i}", rot, [(cx + s * .02, 7.10 + .07 * i, cz - .11), (cx + s * (.05 + .02 * i), 7.10 + .07 * i, .12),
                                      (fx + s * .06, 7.16 + .05 * i, -.04)], .013, "hose", 7, .10)
    # arc covers on the far half of the ring
    for i, (a0, a1) in enumerate(((38, 66), (69, 111), (114, 142))):
        arc_plate(f"rt_cv{i}", rot, 1.17, 1.345, a0, a1, 6.984, 7.022, "white", 10)
        bolts(f"rt_cvb{i}", rot, [pol(a, r, 7.021) for a in (a0 + 2.5, a1 - 2.5) for r in (1.20, 1.315)], (0, 1, 0), .012, .010)
    arc_plate("rt_cvl", rot, 1.20, 1.32, 82, 98, 7.022, 7.055, "grey_light", 4)
    for i in range(3):
        r = 1.165 - .0 * i
        tube(f"rt_ringh{i}", rot, [pol(a, 1.19 + .034 * i, 7.045 + .004 * i) for a in range(34, 147, 7)], .014, "hose" if i else "hose_red", 6, .04)
    bolts("rt_b", rot, [pol(i * 12 + 6, 1.29, 6.978) for i in range(30) if not 200 < i * 12 + 6 < 340 and not 36 < i * 12 + 6 < 144],
          (0, 1, 0), .013, .012)


# ---- arms, columns, lift rams -------------------------------------------------------------------------------
def arms(rot):
    out = {}
    for s, t in ((1, "L"), (-1, "R")):
        x, z = s * COL[0], COL[1]
        kw = dict(mimic="Erector_arm_L_extend", ratio=1.0) if t == "R" else {}
        arm = joint(f"Erector_arm_{t}_extend", rot, (x, 7.14, z), "prismatic", (0, -1, 0), 0, STROKE, "erector", speed=.12, **kw)
        out[t] = arm
        # column socket, slide shoe, ram lug
        cyl(f"ar_so{t}", arm, (x, 7.075, z), (x, 7.30, z), .118, "white", 24)
        cyl(f"ar_sof{t}", arm, (x, 7.185, z), (x, 7.205, z), .158, "white", 24)
        bolts(f"ar_sob{t}", arm, [(x + .138 * math.cos(q), 7.204, z + .138 * math.sin(q)) for q in (i * math.pi / 5 for i in range(10))],
              (0, 1, 0), .010, .010)
        cyl(f"ar_sog{t}", arm, (x, 7.299, z), (x, 7.318, z), .098, "seal_black", 24)
        box(f"ar_sh{t}", arm, (s * .865, 7.128, z + .06), (.145, .062, .13), "white", .006)
        for d in (-1, 1):
            box(f"ar_shg{t}{d}", arm, (s * .865 + d * .058, 7.082, z + .06), (.024, .050, .13), "steel_dark", .002)
        obox(f"ar_web{t}", arm, (x + s * .08, 7.13, z), (s * .83, 7.13, z + .05), .11, .060, "white")
        for y in (7.232, 7.388):
            plate(f"ar_lug{t}{y}", arm, [(x + s * .06, z - .085), (s * .80, z - .075), (s * .872, z - .035), (s * .872, z + .035), (s * .80, z + .075), (x + s * .06, z + .085)],
                  y, y + .022, "white")
        obox(f"ar_lugw{t}", arm, (x + s * .11, 7.21, z), (x + s * .11, 7.41, z), .05, .15, "white", up=(0, 0, 1))
        # telescopic column: fixed rod, floating stage (half the travel), outer tube belongs to Erector_travel
        cyl(f"ar_rod{t}", arm, (x, 7.30, z), (x, 8.80, z), .068, "chrome", 24)
        st = joint(f"Erector_column_{t}_stage", arm, (x, 8.0, z), "prismatic", (0, 0, -1), -.2, .8, "erector",
                   mimic="Erector_travel", ratio=.5)
        cyl(f"st_t{t}", st, (x, 7.56, z), (x, 9.20, z), .087, "chrome", 24)
        cyl(f"st_c{t}", st, (x, 7.545, z), (x, 7.60, z), .099, "steel_dark", 24)
        cyl(f"st_d{t}", st, (x, 7.60, z), (x, 7.612, z), .094, "seal_black", 24)
        # lift ram with the square guide frame and white cross-pin seen beside each column
        a, b = Vector((s * 1.20, 7.32, -.15)), Vector((s * .835, 7.32, z))
        na, nb = ram(f"Erector_lift_ram_{t}", rot, a, arm, b, .052, stroke=.50)
        n = (b - a).normalized()
        L = (b - a).length
        side = n.cross(Vector((0, 1, 0)))
        for d in (-1, 1):
            o = Vector((0, d * .074, 0))
            obox(f"lr_g{t}{d}", nb, b + o, b - n * .56 + o, .058, .018, "white")
            box(f"lr_p{t}{d}", na, a + n * .50 + Vector((0, d * .056, 0)), (.05, .016, .05), "steel_dark", .002)
        obox(f"lr_y{t}", nb, b - n * .105 - Vector((0, .083, 0)), b - n * .105 + Vector((0, .083, 0)), .035, .058, "white", up=n)
        cyl(f"lr_x{t}", nb, b - Vector((0, .066, 0)), b + Vector((0, .066, 0)), .050, "white", 18)
        cyl(f"lr_x2{t}", nb, b - Vector((0, .125, 0)), b + Vector((0, .125, 0)), .024, "steel", 12)
        cyl(f"lr_hs{t}", na, a + n * .10 + side * .045 * s, a + n * .10 + side * .082 * s, .015, "steel_dark", 8)
        tube(f"lr_h{t}", na, [a + n * .10 + side * .07 * s, a + n * .16 + side * .085 * s, a + n * .52 + side * .072 * s], .011, "hose", 6)
    # cross plate that ties both sockets (the lower twin of the yoke, zpit_44)
    L = out["L"]
    holes = [circle(.032, 14, loc(th, 1.565)) for th in (-15.5, 15.5)] + [circle(.017, 10, loc(th, 1.60)) for th in (-10.5, 10.5)] \
        + [circle(.050, 16, loc(0, 1.57))]
    plate("ar_cross", L, yoke_outline(1.485, 1.645, .162), 7.135, 7.182, "white", holes)
    arc_plate("ar_crossw", L, 1.485, 1.515, -90 - 17, -90 + 17, 7.182, 7.26, "white", 10, center=(0, CZ))
    box("ar_valve", L, (0, 7.235, -1.125), (.22, .10, .07), "grey", .004)
    for i in range(4):
        x = -.075 + .05 * i
        cyl(f"ar_vs{i}", L, (x, 7.285, -1.125), (x, 7.335, -1.125), .016, "steel_dark", 8)
        s = -1 if i < 2 else 1
        tube(f"ar_vh{i}", L, [(x, 7.33, -1.125), (x, 7.37, -1.12), (s * .30, 7.35, -1.06 + .02 * (i % 2)), (s * .55, 7.33, -1.075)], .010, "hose", 6, .05)
    return out


# ---- travelling carriage ------------------------------------------------------------------------------------
def carriage(armL):
    tr = joint("Erector_travel", armL, (0, SEG_Y, COL[1]), "prismatic", (0, 0, -1), -.4, 1.6, "erector", speed=.25)
    Y = 9.43                                                    # yoke plate front face
    for s, t in ((1, "L"), (-1, "R")):
        x, z = s * COL[0], COL[1]
        cyl(f"tr_t{t}", tr, (x, 8.0, z), (x, Y, z), .106, "chrome", 28)
        cyl(f"tr_g{t}", tr, (x, 7.985, z), (x, 8.04, z), .118, "steel_dark", 28)
        cyl(f"tr_c{t}", tr, (x, 8.05, z), (x, 8.25, z), .134, "white", 28)
        cyl(f"tr_f{t}", tr, (x, Y - .022, z), (x, Y, z), .124, "steel", 28)
        cyl(f"tr_f2{t}", tr, (x, Y - .045, z), (x, Y - .020, z), .114, "rust", 28)
        # bolted round end cap: dark counterbores and the domed plug
        bolts(f"tr_bk{t}", tr, [(x + .083 * math.cos(q), Y + .032, z + .083 * math.sin(q)) for q in (math.radians(45 + 90 * i) for i in range(4))],
              (0, 1, 0), .0165, .0195, "carbide", 10)
        revolve(f"tr_dm{t}", tr, (x, Y + .045, z), (0, 1, 0), [(0, .001), (0, .036), (.012, .036), (.020, .026), (.023, .001)], "white", 14)
        # clamps for the head rams
        for y in (8.44, 9.10):
            cyl(f"tr_cl{t}{y}", tr, (x, y - .035, z), (x, y + .035, z), .119, "white", 24)
            box(f"tr_cll{t}{y}", tr, (x - s * .115, y, z - .055), (.05, .06, .07), "white", .004)
    # yoke
    yo = yoke_outline(1.605, 1.725, .160, horn=74, neck=1.640)
    ex = [circle(.020, 10, loc(TH_COL - 8.6, 1.655)), circle(.020, 10, loc(-TH_COL + 8.6, 1.655)), circle(.018, 10, loc(TH_COL + 8.8, 1.683))]
    plate("tr_yoke", tr, yo, Y, Y + .05, "white", ex)
    for i in range(2):                                          # hose bundle clipped along the hook
        tube(f"tr_yh{i}", tr, [(p[0], Y - .018 - .026 * i, p[1]) for p in (loc(th, 1.685) for th in range(74, 33, -4))]
             + [(.60, 9.30, -1.13), (.56, 9.0 - .05 * i, -1.115), (.555, 8.32, -1.12)], .013, "hose_red" if i else "hose", 6, .04)
    for th in (68, 56, 44):
        p = loc(th, 1.685)
        box(f"tr_yc{th}", tr, (p[0], Y - .030, p[1]), (.035, .060, .035), "steel_dark", .003, rot=(0, math.radians(-th), 0))
    # saddle between the tube collars, and the spine that carries the gimbal
    def saddle(top, bot):
        return [(-.60, top - .0), (-.33, top - .085), (-.12, top - .11), (.12, top - .11), (.33, top - .085), (.60, top - .0),
                (.60, bot), (.33, bot - .035), (.12, bot - .045), (-.12, bot - .045), (-.33, bot - .035), (-.60, bot)]
    hol = [circle(.026, 12, (sx * .36, -1.005)) for sx in (-1, 1)]
    for y in (8.050, 8.148):
        plate(f"tr_sd{y}", tr, saddle(-.86, -1.03), y, y + .028, "white", hol)
    plate("tr_sdw", tr, saddle(-.872, -1.018), 8.07, 8.155, "white_dirty")
    prism("tr_spine", tr, [(8.165, -.965), (8.60, -.965), (8.95, -.985), (8.95, -1.035), (8.165, -1.050)], -.115, .115, "white", .008)
    for s in (-1, 1):
        prism(f"tr_spg{s}", tr, [(8.17, -.950), (8.52, -.962), (8.52, -1.05), (8.17, -1.065)], s * .13 - .009, s * .13 + .009, "white", .003)
    cyl("tr_ball", tr, (0, SEG_Y, -1.03), (0, SEG_Y, -1.075), .082, "steel_dark", 18)
    cyl("tr_ball2", tr, (0, SEG_Y, -1.075), (0, SEG_Y, -1.12), .055, "chrome", 16)
    bolts("tr_spb", tr, [(sx * .085, y, -.968) for sx in (-1, 1) for y in (8.30, 8.42, 8.54)], (0, 0, 1), .011, .012)
    return tr


# ---- gripper head -------------------------------------------------------------------------------------------
def head(tr):
    P = (0, SEG_Y, -1.095)
    roll = joint("Erector_head_roll", tr, P, "revolute", (0, 0, 1), -3, 3, "erector", speed=2)
    pitch = joint("Erector_head_pitch", roll, P, "revolute", (1, 0, 0), -2.5, 2.5, "erector", speed=2)
    yaw = joint("Erector_head_yaw", pitch, P, "revolute", (0, 1, 0), -3, 3, "erector", speed=2)
    cyl("hd_cross", roll, (0, SEG_Y - .10, P[2] - .02), (0, SEG_Y + .10, P[2] - .02), .030, "steel", 12)
    cyl("hd_cross2", pitch, (-.10, SEG_Y, P[2] - .02), (.10, SEG_Y, P[2] - .02), .030, "steel", 12)
    # box body: faceted top, notch at the bottom edge for the cross cylinder
    top = [(.43, -1.035), (.245, -1.085), (.11, -1.125), (-.11, -1.125), (-.245, -1.085), (-.43, -1.035)]
    end = top + [(-.43, -1.275), (-.30, -1.335), (-.215, -1.335), (-.185, -1.262), (.185, -1.262), (.215, -1.335), (.30, -1.335), (.43, -1.275)]
    hol = [circle(r, 14, (x, z)) for x, z, r in ((-.268, -1.140, .021), (-.07, -1.185, .012), (.012, -1.185, .021), (.27, -1.140, .021))]
    ins = [(x * .965, z - .012) for x, z in top] + [(-.415, -1.262), (.415, -1.262)]
    plate("hd_body", yaw, ins, 8.24, 9.29, "white_dirty")
    plate("hd_end", yaw, end, 9.29, 9.325, "white", hol)
    plate("hd_endd", yaw, [(-.33, -1.12), (.33, -1.12), (.33, -1.22), (-.33, -1.22)], 9.2905, 9.296, "carbide")
    plate("hd_endf", yaw, end, 8.205, 8.24, "white", hol)
    bolts("hd_eb", yaw, [(x, 9.324, z) for x in (-.40, -.33, -.20, -.14, .09, .15, .20, .33, .40) for z in (-1.165 - .0 * x, -1.215)], (0, 1, 0), .0055, .006, n=5)
    # bracket with two latch blocks on the rear plate (zpit_32, right side)
    plate("hd_br", yaw, [(-.13, -1.205), (-.15, -1.165), (-.41, -1.075), (-.41, -1.125), (-.28, -1.175)], 9.325, 9.340, "white", bevel=.002)
    for x, z in ((-.25, -1.115), (-.35, -1.080)):
        box(f"hd_la{x}", yaw, (x, 9.352, z), (.030, .040, .075), "white", .004, rot=(0, .3, 0))
    # armoured covers on the faceted top
    for (x0, z0), (x1, z1), nm in ((top[0], top[1], "a"), (top[1], top[2], "b"), (top[3], top[4], "c"), (top[4], top[5], "d"), (top[2], top[3], "e")):
        n = Vector((z0 - z1, 0, x1 - x0)).normalized()
        n = n if n.z > 0 else -n
        d = Vector((x1 - x0, 0, z1 - z0))
        w = d.length / 2 - .007
        c, u = Vector(((x0 + x1) / 2, 0, (z0 + z1) / 2)), d.normalized()
        for k, (y0, y1) in enumerate(((8.95, 9.28),) if nm == "e" else ((8.25, 8.60), (8.612, 8.92), (8.932, 9.28))):
            f = lambda a, b, h: Vector((0, b, 0)) + c + u * a + n * (h - .002)
            ov = [[(.036 * math.cos(q) + dx, (y0 + y1) / 2 + .020 * math.sin(q)) for q in (i * math.pi / 5 for i in range(10))]
                  for dx in ((0,) if nm in "bc" else (-.045, .045))] if k == 1 else []
            panel(f"hd_cv{nm}{k}", yaw, [(-w, y0), (w, y0), (w, y1), (-w, y1)], ov, .012, f, "white")
            bolts(f"hd_cvb{nm}{k}", yaw, [f(a * (w - .014), b, .006) for a in (-1, 1) for b in (y0 + .016, y1 - .016)], n, .006, .005, n=5)
    box("hd_hinge", yaw, (-.33, 9.06, -1.040), (.16, .24, .030), "grey_light", .004, rot=(0, .26, 0))
    # cross cylinder in the notch, front and rear
    for y in (9.27, 8.262):
        cyl(f"hd_cc{y}", yaw, (-.115, y, -1.297), (.055, y, -1.297), .026, "seal_black", 14)
        cyl(f"hd_cd{y}", yaw, (.050, y, -1.297), (.075, y, -1.297), .030, "steel_dark", 14)
        cyl(f"hd_ce{y}", yaw, (.07, y, -1.297), (.205, y, -1.297), .013, "chrome", 10)
        cyl(f"hd_cf{y}", yaw, (-.205, y, -1.297), (-.11, y, -1.297), .014, "steel", 10)
    box("hd_foot", yaw, (0, 8.765, -1.340), (.60, 1.02, .014), "white", .003)
    # rusty six-hole thrust blocks on the four corners
    for sx in (-1, 1):
        for y0, y1 in ((9.20, 9.392), (8.138, 8.33)):
            c = (sx * .335, -1.258)
            o = [(c[0] + .078 * math.cos(q), c[1] + .070 * math.sin(q)) for q in (math.radians(22.5 + 45 * i) for i in range(8))]
            plate(f"hd_bl{sx}{y0}", yaw, o, y0, y1, "rust", bevel=.006)
            ye, d = (y1, 1) if y0 > 9 else (y0, -1)
            bolts(f"hd_blh{sx}{y0}", yaw, [(c[0] + .049 * math.cos(q), ye - d * .003, c[1] + .047 * math.sin(q)) for q in (math.radians(60 * i + (180 if sx > 0 else 0)) for i in range(1, 6))],
                  (0, d, 0), .0145, .004, "carbide", 10)
            bolts(f"hd_blr{sx}{y0}", yaw, [(c[0] - sx * -.049, ye - d * .003, c[1])], (0, d, 0), .017, .006, "steel", 12)
    # rubber contact pads that follow the segment's inner face
    for sx in (-1, 1):
        for y in (8.42, 9.10):
            a = -90 + sx * 7.6
            arc_plate(f"hd_pad{sx}{y}", yaw, 1.795, 1.8275, a - 1.7, a + 1.7, y - .055, y + .055, "rubber", 2, center=(0, CZ))
            arc_plate(f"hd_pads{sx}{y}", yaw, 1.770, 1.796, a - 2.0, a + 2.0, y - .065, y + .065, "steel_dark", 2, center=(0, CZ))
    # laser/camera pods that line the pick up with the cast-in cross
    for sx in (-1, 1):
        box(f"hd_cam{sx}", yaw, (sx * .05, 9.305 - .30, -1.356), (.045, .06, .020), "seal_black", .003)
        cyl(f"hd_caml{sx}", yaw, (sx * .05, 9.005, -1.366), (sx * .05, 9.005, -1.371), .010, "lamp_green", 8)
    # pick drive and threaded pick
    cyl("hd_pd", yaw, (0, SEG_Y, -1.262), (0, SEG_Y, -1.352), .085, "steel_dark", 18)
    cyl("hd_pd2", yaw, (0, SEG_Y, -1.35), (0, SEG_Y, -1.372), .062, "steel", 16)
    for sx in (-1, 1):                                          # hydraulic pick motors showing through the top
        cyl(f"hd_pm{sx}", yaw, (sx * .188, 8.56, -1.115), (sx * .188, 8.56, -1.035), .034, "motor_blue", 12)
        cyl(f"hd_pn{sx}", yaw, (sx * .188, 8.56, -1.037), (sx * .188, 8.56, -1.028), .026, "steel_dark", 10)
        tube(f"hd_ph{sx}", yaw, [(sx * .20, 8.56, -1.06), (sx * .235, 8.52, -1.045), (sx * .245, 8.40, -1.05), (sx * .25, 8.27, -1.055)], .010, "hose", 6, .03)
    box("hd_man", yaw, (.33, 8.42, -1.040), (.11, .20, .050), "grey_light", .004, rot=(0, -.26, 0))
    for i in range(4):
        y = 8.35 + .046 * i
        cyl(f"hd_mf{i}", yaw, (.33, y, -1.025), (.322, y, -.997), .012, "steel", 8)
        tube(f"hd_mh{i}", yaw, [(.322, y, -.999), (.314, y, -.978), (.23, y + .03, -1.02), (.215, 8.70 + .05 * i, -1.063), (.20, 9.0 + .06 * i, -1.075)],
             .0095, "hose_red" if i == 2 else "hose", 6, .035)
    box("hd_np", yaw, (-.33, 8.42, -1.0425), (.13, .09, .004), "decal_white", 0, rot=(0, .264, 0))
    box("hd_nq", yaw, (-.33, 8.452, -1.0395), (.13, .022, .004), "decal_red", 0, rot=(0, .264, 0))
    box("hd_mb", yaw, (.20, 9.10, -1.077), (.050, .26, .034), "steel_dark", .004)
    grip = joint("Erector_grip", yaw, (0, SEG_Y, GRIP_Z), "prismatic", (0, 1, 0), 0, .10, "grip", speed=.05)
    pick = joint("Erector_pick_spin", grip, (0, SEG_Y, GRIP_Z), "continuous", (0, 1, 0), role="grip", mimic="Erector_grip", ratio=360 / .025)
    z0, z1, v = -1.335, GRIP_Z - .088, []
    n, seg = 13, 12
    prof = [(z0, .012)] + [(z0 + (z1 + .012 - z0) * i / n, .0285 if i % 2 else .0225) for i in range(n + 1)] + [(z1, .012)]
    revolve("pk", pick, (0, SEG_Y, 0), (0, 0, 1), prof + [(z1, .001), (z0, .001)], "steel", seg)
    marker("Erector_grip_point", yaw, (0, SEG_Y, GRIP_Z), "segment_grip")
    # four corner rams tilt the head, a fifth turns it
    k = 0
    for y in (8.44, 9.10):
        for s in (1, -1):
            k += 1
            b = Vector((s * .455, y, -1.225))
            ram(f"Erector_head_ram_{k:02d}", tr, (s * .535, y, -1.030), yaw, b, .021, stroke=.09)
            box(f"hd_rl{k}", yaw, (s * .437, y, -1.225), (.030, .050, .060), "white", .003)
    ram("Erector_head_ram_05", tr, (.11, 8.27, -1.085), yaw, (.115, 8.60, -1.095), .018, stroke=.10)
    box("hd_rl5", yaw, (.115, 8.62, -1.112), (.05, .03, .04), "white", .003)
    seg_n = node("Erector_segment", yaw, (0, SEG_Y, GRIP_Z), role="payload", kind="wide_rear")
    ring.segment("esg", seg_n, 0, 1, dy=SEG_Y - ring.W / 2, lift=STROKE, mark="BA 05122")


# ---- shuffler -----------------------------------------------------------------------------------------------
SY, SZ = 13.5, -1.46                  # seat (segment inner-face centre) at rest


def shuffler(mid):
    ya, yb, yg, yc = 9.62, 14.76, 12.62, 12.70      # guides and walkways stop ahead of car 1's transfer forks (y 12.78)
    for s in (-1, 1):
        box(f"sf_r{s}", mid, (s * .36, (ya + yb) / 2, -1.775), (.05, yb - ya, .026), "steel", .003)
        # checker-plate walkways and side guide rails, laid on the lining
        a = -90 + s * 24
        arc_plate(f"sf_ck{s}", mid, 1.812, 1.8285, a - 5.0, a + 5.0, ya, yc, "grey_light", 4)
        v, f = [], []
        for i in range(int((yc - ya) / .055)):
            for j in range(6):
                b, y, q = len(v), ya + .04 + i * .055 + (.027 if j % 2 else 0), a - 4.0 + 1.6 * j
                e = 1 if (i + j) % 2 else -1
                v += [pol(q - .45, 1.8125, y - e * .016), pol(q + .10, 1.8125, y - e * .006), pol(q + .45, 1.8125, y + e * .016),
                      pol(q - .10, 1.8125, y + e * .006), pol(q, 1.8075, y)]
                f += [(b, b + 1, b + 4), (b + 1, b + 2, b + 4), (b + 2, b + 3, b + 4), (b + 3, b, b + 4), (b + 3, b + 2, b + 1, b)]
        mesh(f"sf_ckl{s}", mid, v, f, "steel")
        x = s * 1.115
        box(f"sf_g{s}", mid, (x, (ya + yg) / 2 + .12, -1.355), (.020, yg - ya - .24, .11), "white", .004)
        box(f"sf_gf{s}", mid, (s * 1.135, (ya + yg) / 2 + .12, -1.305), (.055, yg - ya - .24, .012), "white", .002)
        box(f"sf_gw{s}", mid, (s * 1.101, (ya + yg) / 2 + .12, -1.372), (.010, yg - ya - .30, .045), "steel", .002)
        obox(f"sf_ge{s}", mid, (x, ya + .125, -1.355), (s * 1.165, ya, -1.355), .020, .108, "white", up=(0, 0, 1))
        for i in range(4):
            y = ya + .35 + i * .78
            arc_plate(f"sf_gp{s}{i}", mid, 1.795, 1.829, -90 + s * 38.2 - 2.6, -90 + s * 38.2 + 2.6, y - .06, y + .06, "white", 2)
            prism(f"sf_gq{s}{i}", mid, [(y - .045, -1.425), (y + .045, -1.425), (y + .02, -1.32), (y - .02, -1.32)], s * 1.125 if s > 0 else -1.137,
                  1.137 if s > 0 else s * 1.125, "white", .002)
    arc_plate("sf_mid", mid, 1.813, 1.8285, -90 - 8.5, -90 + 8.5, ya, 14.40, "white_dirty", 4)
    for i in range(9):
        y = ya + .10 + i * .590
        arc_plate(f"sf_tie{i}", mid, 1.805, 1.8285, -90 - 13.5, -90 + 13.5, y - .035, y + .035, "white", 6)
        bolts(f"sf_tieb{i}", mid, [(sx * .30, y, -1.783) for sx in (-1, 1)], (0, 0, 1), .012, .010)
    for y in (ya + .01, yb - .01):
        for s in (-1, 1):
            box(f"sf_stop{y}{s}", mid, (s * .36, y, -1.769), (.07, .02, .036), "yellow", .003)

    tr = joint("Shuffler_travel", mid, (0, SY, -1.72), "prismatic", (0, 0, 1), -.5, 3.2, "shuffler", speed=.5)
    R = .030
    k = 0
    for s in (1, -1):
        for x in (.415, .305):
            box(f"sh_b{s}{x}", tr, (s * x, SY, -1.722), (.022, 1.46, .052), "white", .003)
        for dy in (-.62, -.31, .31, .62):
            k += 1
            c = (s * .36, SY + dy, -1.762 + R)
            j = joint(f"Shuffler_roller_{k:02d}_spin", tr, c, "continuous", (1, 0, 0), role="roller", mimic="Shuffler_travel", ratio=math.degrees(1 / R))
            cyl(f"sh_w{k}", j, (c[0] - .030, c[1], c[2]), (c[0] + .030, c[1], c[2]), R, "steel", 16)
            bolts(f"sh_wb{k}", j, [(c[0] + s * .029, c[1] + .017 * math.cos(q), c[2] + .017 * math.sin(q)) for q in (0, 2.1, 4.2)], (s, 0, 0), .005, .003, "carbide")
            cyl(f"sh_a{k}", tr, (s * .300, c[1], c[2]), (s * .432, c[1], c[2]), .010, "steel_dark", 8)
    for y in (-.715, 0, .715):
        box(f"sh_x{y}", tr, (0, SY + y, -1.735), (.62, .035, .026), "white", .003)
    box("sh_x1", tr, (0, SY - .725, -1.722), (.85, .016, .050), "white", .003)
    box("sh_x2", tr, (0, SY + .725, -1.722), (.85, .016, .050), "white", .003)
    # drive: gearmotor on the +X side
    cyl("sh_m1", tr, (.60, SY - .50, -1.652), (.60, SY - .27, -1.652), .042, "motor_blue", 14)
    cyl("sh_m2", tr, (.60, SY - .27, -1.652), (.60, SY - .16, -1.652), .046, "white", 14)
    box("sh_m3", tr, (.505, SY - .20, -1.700), (.165, .10, .024), "white", .003)
    tube("sh_mh", tr, [(.60, SY - .16, -1.652), (.60, SY + .05, -1.66), (.50, SY + .30, -1.705), (.46, SY + .70, -1.712)], .012, "hose", 7, .06)
    lift = joint("Shuffler_lift", tr, (0, SY, -1.68), "prismatic", (0, 1, 0), 0, .12, "shuffler", speed=.06)
    for s in (1, -1):
        box(f"sl_a{s}", lift, (s * .20, SY, -1.677), (.060, 1.36, .022), "white", .003)
        box(f"sl_b{s}", lift, (s * .50, SY, -1.637), (.050, 1.36, .046), "white", .003)
        for dy in (-.45, 0, .45):
            zz = lambda x: CZS - math.sqrt(ring.OR ** 2 - x * x)
            box(f"sl_p{s}{dy}", lift, (s * .50, SY + dy, (zz(.5) - 1.614) / 2), (.060, .16, zz(.5) + 1.614 - .001), "rubber", .002)
            box(f"sl_q{s}{dy}", lift, (s * .20, SY + dy, (zz(.2) - 1.666) / 2), (.060, .16, zz(.2) + 1.666 - .001), "rubber", .002)
    for y in (-.56, .56):
        plate(f"sl_x{y}", lift, [(-.52, -1.648), (-.22, -1.688), (.22, -1.688), (.52, -1.648), (.52, -1.626), (.22, -1.668), (-.22, -1.668), (-.52, -1.626)],
              SY + y - .03, SY + y + .03, "white")
    for s in (-1, 1):
        box(f"sl_st{s}", lift, (s * .20, SY - .772, -1.635), (.10, .014, .085), "white", .003)
        box(f"sl_sr{s}", lift, (s * .20, SY - .7675 + .0, -1.62), (.08, .002, .05), "rubber", 0)
        box(f"sl_sl{s}", lift, (s * .20, SY - .73, -1.681), (.07, .10, .014), "white", .002)
    # four lift arms, geared to the lift; sin() is within 3 mm of linear over this range
    k = 0
    for s in (1, -1):
        for d in (-1, 1):
            k += 1
            p = Vector((s * .245, SY + d * .10, -1.735))
            e = p + Vector((0, d * .2985, .030))
            j = joint(f"Shuffler_lift_arm_{k:02d}", tr, p, "revolute", (d, 0, 0), 0, 24.3, "shuffler", mimic="Shuffler_lift", ratio=24.26 / .12)
            obox(f"sa_{k}", j, p, e, .022, .024, "steel_dark", up=(0, 0, 1), bevel=.002)
            cyl(f"sa_p{k}", j, p - Vector((.020, 0, 0)), p + Vector((.020, 0, 0)), .016, "steel", 12)
            cyl(f"sa_e{k}", j, e - Vector((.016, 0, 0)), e + Vector((.016, 0, 0)), .016, "steel", 12)
    for s, t in ((1, "L"), (-1, "R")):
        ram(f"Shuffler_lift_ram_{t}", tr, (s * .12, SY - .40, -1.728), lift, (s * .12, SY + .22, -1.690), .018, stroke=.12)
        box(f"sr_f{t}", tr, (s * .12, SY - .40, -1.744), (.07, .07, .010), "white", .002)
        box(f"sr_g{t}", lift, (s * .155, SY + .22, -1.680), (.09, .05, .012), "white", .002)
    marker("Shuffler_seat", lift, (0, SY, SZ), "segment_seat")
    sn = node("Shuffler_segment", lift, (0, SY, SZ), role="payload", kind="wide_rear")
    ring.segment("ssg", sn, 0, 1, dy=SY - ring.W / 2, lift=S["lining_ir"] + SZ, mark="BA 05123")


CZS = S["lining_ir"] + SZ


def build(ctx):
    rot = slew_ring(ctx.mid)
    rotor(rot)
    head(carriage(arms(rot)["L"]))
    shuffler(ctx.mid)
