"""Muck handling: screw conveyor, discharge gate, chute, one belt section per gantry, vent duct.

Screw parts are drawn in a SCREW-LOCAL frame: x = vehicle-left, y = distance along the screw axis from S.screw_p0,
z = perpendicular "up". tilt() then rotates the finished mesh onto the real axis, so nodes stay unrotated.
"""
import math
import random
from kit import *

P0, P1 = Vector(S["screw_p0"]), Vector(S["screw_p1"])
D = (P1 - P0).normalized()
R = Matrix(((1, 0, 0), (0, D.y, -D.z), (0, D.z, D.y)))      # local -> world, proper rotation about X
AX_REAR = b2g(D)                                            # screw axis pointing rearward, Godot coords
YELLOW, BLACK = "duct_yellow", "hose"


def L(y):
    """World station y on the screw axis -> local distance along the axis."""
    return (y - P0.y) / D.y


def W(x, s, z):
    """Screw-local point -> world."""
    return P0 + R @ Vector((x, s, z))


def tilt(o):
    org = world(o.parent)
    for v in o.data.vertices:
        v.co = P0 + R @ (v.co + org) - org
    return o


def face(o, outward):
    """Open surfaces: make normals agree with outward(center) (Godot culls back faces)."""
    org = world(o.parent)
    if sum(p.normal.dot(outward(p.center + org)) * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()
    return o


def bolts(name, parent, items, r, h, material="steel_dark"):
    """Many hex heads in one mesh. items: [(base point, direction)]."""
    v, f = [], []
    for p, d in items:
        p, d = Vector(p), Vector(d).normalized()
        u = d.orthogonal().normalized()
        w, b = d.cross(u), len(v)
        for hh in (-0.002, h):
            v += [p + d * hh + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * r for k in range(6)]
        f += [(b + k, b + (k + 1) % 6, b + 6 + (k + 1) % 6, b + 6 + k) for k in range(6)]
        f.append(tuple(range(b + 6, b + 12)))               # seat side left open: it is buried in the flange
    o = mesh(name, parent, v, f, material)
    org = world(parent)
    for p, poly in enumerate(o.data.polygons):              # open shells: point each one away from its own axis
        q, d = items[p // 7]
        c = poly.center + org - Vector(q)
        d = Vector(d).normalized()
        want = d if p % 7 == 6 else c - d * c.dot(d)
        if poly.normal.dot(want) < 0:
            poly.flip()
    return o


def beam(name, parent, p0, p1, w, h, material, up=(0, 0, 1), bevel=0.0):
    """Rectangular bar from p0 to p1; h is measured along `up`."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    s = d.cross(Vector(up)).normalized()
    t = s.cross(d)
    v = [p + s * a * w / 2 + t * b * h / 2 for p in (p0, p1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    return mesh(name, parent, v, f, material, bevel=bevel)


def shell(name, parent, s0, s1, r0, r1, t, a0, a1, material, seg=16):
    """Pipe / cone sector about the local axis: outer radius r0 -> r1, wall t, angles in degrees from +x to +z."""
    full = abs(a1 - a0 - 360) < 1e-6
    n = seg if full else seg + 1
    v = []
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / seg)
        c, z = math.cos(a), math.sin(a)
        v += [(r * c, s, r * z) for r, s in ((r0 - t, s0), (r0, s0), (r1, s1), (r1 - t, s1))]
    f = [(i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) % n * 4 + (k + 1) % 4, (i + 1) % n * 4 + k)
         for i in range(seg) for k in range(4)]
    if not full:
        f += [(0, 1, 2, 3), tuple((n - 1) * 4 + k for k in range(4))]
    return tilt(mesh(name, parent, v, f, material, smooth=True))


def polar(a, r, s):
    a = math.radians(a)
    return Vector((r * math.cos(a), s, r * math.sin(a)))


def sheet(name, parent, grid, off, material):
    """Flexible sheet: grid[row][col] of points, thickness given by the offset vector."""
    nr, nc, off = len(grid), len(grid[0]), Vector(off)
    top = [Vector(p) for row in grid for p in row]
    v, N = top + [p + off for p in top], nr * nc
    f = []
    for i in range(nr - 1):
        for j in range(nc - 1):
            q = (i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j)
            f += [q, tuple(N + k for k in reversed(q))]
    rim = [j for j in range(nc)] + [i * nc + nc - 1 for i in range(1, nr)] + \
          [(nr - 1) * nc + j for j in range(nc - 2, -1, -1)] + [i * nc for i in range(nr - 2, 0, -1)]
    f += [(a, b, b + N, a + N) for a, b in zip(rim, rim[1:] + rim[:1])]
    return mesh(name, parent, v, f, material, smooth=True)


# ---- screw conveyor -----------------------------------------------------------------------------------------
RF, RM = 0.345, 0.40            # casing outer radius: front pipe (passes the bulkhead with steering play), main
Y_PIPE, Y_CONE, Y_GB0, Y_GB1, Y_GATE = 3.55, 4.15, 9.75, 10.55, 13.86
Y_ROD = 4.55
COVERS = [(1.95, Y_PIPE, RF, RF), (Y_PIPE, Y_CONE, RF, RM), (Y_CONE, 6.20, RM, RM), (6.20, 8.20, RM, RM),
          (8.20, Y_GB0, RM, RM), (Y_GB1, 12.15, RM, RM), (12.15, 13.55, RM, RM)]


def flange(name, low, top, y, r, n=16, ro=0.055):
    """Bolted casing joint, split like the casing so the upper half leaves with the cover."""
    s = L(y)
    for tag, par, a0 in (("u", top, 0), ("l", low, 180)):
        shell(f"{name}{tag}", par, s - 0.018, s + 0.018, r + ro, r + ro, ro + 0.002, a0 + 0.4, a0 + 179.6, "white", 18)
        it = [(polar(a0 + 180 * (k + 0.5) / (n // 2), r + ro * 0.55, s + e), (0, e, 0))
              for k in range(n // 2) for e in (-0.018, 0.018)]
        tilt(bolts(f"{name}{tag}b", par, it, 0.012, 0.011))


def hatch(name, par, y0, y1, amid, half, handles=2):
    s0, s1 = L(y0), L(y1)
    shell(name, par, s0, s1, RM + 0.012, RM + 0.012, 0.010, amid - half, amid + half, "white", 6)
    it = [(polar(amid + e * (half - 4), RM + 0.012, s0 + 0.04 + (s1 - s0 - 0.08) * k / 3), polar(amid + e * (half - 4), 1, 0))
          for e in (-1, 1) for k in range(4)]
    tilt(bolts(name + "b", par, it, 0.011, 0.009))
    for k in range(handles):
        sc = s0 + (s1 - s0) * (0.3 + 0.4 * k if handles == 2 else 0.5)
        pts = [polar(amid, RM + 0.008, sc - 0.075), polar(amid, RM + 0.062, sc - 0.07),
               polar(amid, RM + 0.062, sc + 0.07), polar(amid, RM + 0.008, sc + 0.075)]
        tilt(tube(f"{name}h{k}", par, pts, 0.0075, "grey_light", 6, 0.02))


def screw(mid):
    low = node("ScrewCasing", mid, W(0, L(7.0), 0), role="structure")
    top = node("ScrewCover", mid, W(0, L(7.0), 0), role="skin")

    # casing: lower half stays, upper half is the cover
    shell("sc_nose", low, L(1.22), L(1.95), RF, RF, 0.014, 0, 360, "steel", 28)
    shell("sc_seal", low, L(1.60), L(1.72), RF + 0.014, RF + 0.014, 0.012, 0, 360, "rubber", 28)
    for i, (y0, y1, r0, r1) in enumerate(COVERS):
        shell(f"sc_l{i}", low, L(y0), L(y1), r0, r1, 0.012, 180, 360, "white", 16)
        shell(f"sc_u{i}", top, L(y0), L(y1), r0, r1, 0.012, 0.3, 179.7, "white", 16)
        if r0 != r1:
            continue
        a, b, it_u, it_l = L(y0) + 0.03, L(y1) - 0.03, [], []
        n = max(2, round((b - a) / 0.33))
        for sx in (-1, 1):                                   # longitudinal split flanges
            xc = sx * (r0 + 0.018)
            tilt(box(f"sc_su{i}{sx}", top, (xc, (a + b) / 2, 0.009), (0.05, b - a, 0.014), "white", 0))
            tilt(box(f"sc_sl{i}{sx}", low, (xc, (a + b) / 2, -0.009), (0.05, b - a, 0.014), "white", 0))
            for k in range(n):
                s = a + (b - a) * (k + 0.5) / n
                it_u.append(((sx * (r0 + 0.026), s, 0.016), (0, 0, 1)))
                it_l.append(((sx * (r0 + 0.026), s, -0.016), (0, 0, -1)))
        tilt(bolts(f"sc_sub{i}", top, it_u, 0.010, 0.012))
        tilt(bolts(f"sc_slb{i}", low, it_l, 0.010, 0.010))
    shell("sc_tail", low, L(13.55), L(Y_GATE) - 0.05, RM, RM, 0.012, 0, 360, "white", 28)
    for nm, y, r in (("f0", 1.95, RF), ("f1", Y_PIPE, RF), ("f2", Y_CONE, RM), ("f3", 6.20, RM), ("f4", 8.20, RM),
                     ("f5", 12.15, RM), ("f6", 13.55, RM)):
        flange("sc_" + nm, low, top, y, r)

    # inspection hatches with pull handles (erec_13), one blanked round port, conditioning ports on top
    for i, (y0, y1) in enumerate(((4.40, 5.15), (6.50, 7.60), (8.45, 9.45), (12.40, 13.30))):
        for sd, am in (("a", 48), ("b", 132)):
            hatch(f"sh_{i}{sd}", top, y0, y1, am, 24, 1 if y1 - y0 < 0.8 else 2)
    s = L(5.70)
    for sd, am in (("a", 40), ("b", 140)):
        c, n = polar(am, RM - 0.01, s), polar(am, 1, 0)
        tilt(cyl(f"sp_{sd}0", top, c, c + n * 0.045, 0.125, "white", 18))
        tilt(cyl(f"sp_{sd}1", top, c + n * 0.045, c + n * 0.060, 0.145, "white_dirty", 18))
        u = n.cross(Vector((0, 1, 0)))
        tilt(bolts(f"sp_{sd}b", top, [(c + n * 0.060 + (u * math.cos(t) + Vector((0, 1, 0)) * math.sin(t)) * 0.122, n)
                                      for t in (2 * math.pi * k / 10 for k in range(10))], 0.010, 0.010))
    for i, y in enumerate((2.6, 6.35, 8.32, 11.7)):
        s, r = L(y), RF if y < 3.5 else RM
        tilt(cyl(f"si_{i}a", top, (0, s, r - 0.01), (0, s, r + 0.05), 0.022, "steel", 10))
        tilt(cyl(f"si_{i}b", top, (0, s, r + 0.022), (0, s, r + 0.036), 0.034, "motor_blue", 10))
        tilt(box(f"si_{i}c", top, (0.035, s, r + 0.052), (0.09, 0.014, 0.008), "red", 0))

    # ring-gear drive: gearbox round the casing, four planetary hydraulic motors on the upper half
    a, b = L(Y_GB0), L(Y_GB1)
    tilt(revolve("sg_box", low, (0, 0, 0), (0, 1, 0),
                 [(a, 0.388), (a, 0.455), (a + 0.04, 0.455), (a + 0.05, 0.43), (a + 0.24, 0.43), (a + 0.30, 0.47),
                  (b - 0.06, 0.47), (b - 0.05, 0.478), (b, 0.478), (b, 0.388)], "white", 36))
    tilt(bolts("sg_b", low, [(polar(360 * k / 28, 0.459, b - 0.0), (0, 1, 0)) for k in range(28)] +
               [(polar(360 * k / 24, 0.425, a), (0, -1, 0)) for k in range(24)], 0.012, 0.012))
    for k, am in enumerate((28, 70, 110, 152)):
        c = polar(am, 0.505, 0)
        at = lambda ds: c + Vector((0, b + ds, 0))
        tilt(cyl(f"sm_{k}a", low, at(-0.34), at(-0.02), 0.098, "white", 16))
        tilt(cyl(f"sm_{k}b", low, at(-0.02), at(0.02), 0.108, "steel_dark", 16))
        tilt(cyl(f"sm_{k}c", low, at(0.02), at(0.23), 0.082, "motor_blue", 16))
        tilt(cyl(f"sm_{k}d", low, at(0.23), at(0.25), 0.090, "steel_dark", 16))
        tilt(cyl(f"sm_{k}e", low, at(0.25), at(0.41), 0.062, "motor_blue", 14))
        n = polar(am, 1, 0)
        q = at(0.34) + n * 0.062
        tilt(beam(f"sm_{k}f", low, q - Vector((0, 0.05, 0)), q + Vector((0, 0.05, 0)), 0.07, 0.035, "steel", n))
        t = Vector((0, 1, 0)).cross(n)
        sd = 1 if am < 90 else -1
        for m, e in enumerate((-0.028, 0.028)):              # pressure / return hoses run back beside the casing
            p = q + Vector((0, e, 0)) + n * 0.012
            end = polar(90 - sd * (62 + 5 * k % 10 + 6 * m), 0.445, b + 0.95)
            tilt(tube(f"sm_{k}h{m}", low, [p, p + n * 0.05, p + n * 0.055 + Vector((0, 0.22, 0)),
                                          end - Vector((0, 0.30, 0)), end], 0.013, "hose", 6, 0.05))
    for sx in (-1, 1):                                       # hose manifold and the pair on to the gate
        am = 90 - sx * 68
        c = polar(am, 0.440, b + 1.00)
        tilt(beam(f"sv_{sx}", low, c - Vector((0, 0.06, 0)), c + Vector((0, 0.06, 0)), 0.19, 0.07, "steel_dark", polar(am, 1, 0)))
        for m in range(2):
            tilt(tube(f"sv_{sx}h{m}", low, [polar(am + sx * (6 - 12 * m), 0.45, b + 1.05), polar(am + sx * (6 - 12 * m), 0.44, L(12.0)),
                                            polar(am + sx * (6 - 12 * m), 0.47, L(12.15)), polar(am + sx * (6 - 12 * m), 0.44, L(12.4)),
                                            polar(am - sx * 4 * m, 0.44, L(13.4)), polar(am - sx * 4 * m, 0.50, L(13.62)),
                                            polar(am - sx * 4 * m, 0.50, L(Y_GATE) - 0.03)], 0.012, "hose", 6, 0.05))

    # stay rods to the mid-shield ring, ahead of the erector; tie rods from the drive flange to the gate frame
    for k, (al, aw) in enumerate(((50, 52), (130, 128), (-38, -50), (218, 230))):
        p = W(*polar(al, 0.47, L(5.35)))
        q = Vector((1.57 * math.cos(math.radians(aw)), Y_ROD, 1.57 * math.sin(math.radians(aw))))   # shields' ring web, r 1.62
        n = (q - p).normalized()
        cyl(f"st_{k}r", low, p, q, 0.020, "steel", 10)
        m = p.lerp(q, 0.45)
        cyl(f"st_{k}t", low, m - n * 0.09, m + n * 0.09, 0.034, "yellow", 8)
        for e, c in enumerate((p, q)):
            cyl(f"st_{k}e{e}", low, c - Vector((0, 0.03, 0)), c + Vector((0, 0.03, 0)), 0.038, "steel_dark", 10)
        tilt(beam(f"st_{k}l", low, polar(al, RM - 0.005, L(5.35)), polar(al, 0.485, L(5.35)), 0.09, 0.03, "white", (0, 1, 0)))
        beam(f"st_{k}p", low, q - Vector((0, 0.0, 0)), q + Vector((q.x, 0, q.z)).normalized() * 0.055, 0.12, 0.10, "white", (0, 1, 0))
    shell("st_band", low, L(5.30), L(5.40), RM + 0.014, RM + 0.014, 0.012, 0, 360, "white", 28)      # full strap: the rods keep a mount with the cover off

    # auger: shaft + closed helical flight. Handedness checked numerically (see report / check_auger)
    aug = joint("Screw_auger_spin", mid, P0, "continuous", AX_REAR, role="muck", speed=120)
    s0, s1 = 0.10, L(13.4)                  # the nose stops short of the cutterhead paddles when the shield pitches down
    tilt(cyl("au_shaft", aug, (0, s0, 0), (0, s1, 0), 0.105, "steel_dark", 16))
    tilt(cyl("au_tip", aug, (0, s0 - 0.07, 0), (0, s0, 0), 0.04, "steel_dark", 16, 0.105))
    pitch, n = 0.46, 18
    N = int(s1 / pitch * n)
    v = []
    for i in range(N + 1):
        s = s0 + (s1 - s0) * i / N
        a = 2 * math.pi * s / pitch
        k = min(1, max(0, (s - L(Y_PIPE) - 0.10) / (L(Y_CONE) - L(Y_PIPE) - 0.05)))
        ro = 0.318 + 0.055 * k
        for r, e in ((0.095, -0.012), (ro, -0.008), (ro, 0.008), (0.095, 0.012)):
            v.append((r * math.cos(a), max(s0, min(s1, s + e)), r * math.sin(a)))
    f = [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(N) for k in range(4)]
    tilt(mesh("au_flight", aug, v, f + [(0, 1, 2, 3), tuple(4 * N + k for k in range(4))], "steel", smooth=True))
    return low


# ---- discharge gate and chute -------------------------------------------------------------------------------
RA = 0.388                      # aperture
PIV = (0.38, -0.50)             # leaf hinge, gate-plane coords for the +X (left) leaf
ARM = (0.80, 0.06)              # ram pin on the leaf
FIX = (0.22, 0.50)              # ram pin on the frame
GATE_OPEN = 28.0


def gate(mid, low):
    g = L(Y_GATE)
    # closed leaves meet on an arc bulging toward +X, as in cm_40
    seam = []
    for k in range(13):
        z = 0.42 - 0.84 * k / 12
        seam.append((0.02 + 0.12 * (1 - (z / 0.42) ** 2), z))
    rim = lambda a0, a1, n: [(0.42 * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                              0.42 * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    outl = {1: seam + rim(-80, -58, 2) + [(0.33, -0.55), (0.43, -0.55), (0.50, -0.38), (0.86, 0.02), (0.86, 0.10), (0.76, 0.12)]
            + rim(20, 80, 5),
            -1: [(x - 0.004, z) for x, z in reversed(seam)] + rim(100, 160, 5) +
            [(-0.76, 0.12), (-0.86, 0.10), (-0.86, 0.02), (-0.50, -0.38), (-0.43, -0.55), (-0.33, -0.55)] + rim(238, 260, 2)}
    hexp = [(-0.62, 0.30), (-0.30, 0.575), (0.30, 0.575), (0.62, 0.30), (0.62, 0.02), (0.44, -0.545), (-0.44, -0.545), (-0.62, 0.02)]
    front = [(-0.47, 0.36), (-0.30, 0.575), (0.30, 0.575), (0.47, 0.36), (0.50, 0.0), (0.46, -0.545), (-0.46, -0.545), (-0.50, 0.0)]
    tilt(plate("ga_back", low, hexp, g - 0.030, g - 0.012, "white", [circle(RA, 36)]))
    tilt(plate("ga_front", low, front, g + 0.021, g + 0.037, "white", [circle(RA, 36)]))
    shell("ga_cf", low, g - 0.050, g - 0.030, 0.465, 0.465, 0.077, 0, 360, "white", 32)
    shell("ga_ring", low, g + 0.037, g + 0.075, 0.458, 0.458, 0.070, 0, 360, "rust", 40)
    shell("ga_lip", low, g + 0.075, g + 0.105, 0.412, 0.412, 0.022, 0, 360, "rust", 40)
    tilt(bolts("ga_rb", low, [(polar(360 * k / 24 + 7.5, 0.436, g + 0.075), (0, 1, 0)) for k in range(24)], 0.011, 0.010, "rust"))
    tilt(box("ga_sp0", low, (0, g + 0.0045, 0.535), (0.42, 0.034, 0.06), "white", 0))
    tilt(box("ga_sp1", low, (0, g + 0.0045, -0.515), (0.50, 0.034, 0.05), "white", 0))
    tilt(bolts("ga_fb", low, [((x, g + 0.037, z), (0, 1, 0)) for x in (-0.17, -0.06, 0.06, 0.17) for z in (0.545, -0.522)], 0.013, 0.012))
    # rubber retainer bars on the lower quadrants
    for sx, a0 in ((1, -72), (-1, 192)):
        shell(f"ga_bar{sx}", low, g + 0.082, g + 0.092, 0.490, 0.490, 0.050, a0, a0 + 60, "white", 10)
        tilt(bolts(f"ga_barb{sx}", low, [(polar(a0 + 4 + 52 * k / 3, 0.465, g + 0.092), (0, 1, 0)) for k in range(4)], 0.012, 0.012))

    axis = AX_REAR
    names = {1: "Screw_gate_L_open", -1: "Screw_gate_R_open"}
    for sx in (1, -1):
        piv = W(sx * PIV[0], g, PIV[1])
        # positive opens L: its top swings toward +X. Rotation about -D takes +z toward -x, so L turns about +D.
        kw = {} if sx > 0 else dict(mimic=names[1], ratio=-1.0)
        lo, hi = (0, GATE_OPEN) if sx > 0 else (-GATE_OPEN, 0)
        j = joint(names[sx], mid, piv, "revolute", axis, lo, hi, "muck_gate", speed=20, **kw)
        tilt(plate(f"gl_{sx}", j, outl[sx], g - 0.006, g + 0.015, "steel"))
        tilt(cyl(f"gl_{sx}p", j, (sx * PIV[0], g - 0.045, PIV[1]), (sx * PIV[0], g + 0.060, PIV[1]), 0.032, "steel_dark", 12))
        tilt(cyl(f"gl_{sx}a", j, (sx * ARM[0], g + 0.013, ARM[1]), (sx * ARM[0], g + 0.150, ARM[1]), 0.026, "steel_dark", 12))
        tilt(cyl(f"gl_{sx}c", j, (sx * ARM[0], g + 0.015, ARM[1]), (sx * ARM[0], g + 0.048, ARM[1]), 0.045, "white", 12))
        # ram: barrel on the frame, rod on the leaf
        fx, ar = W(sx * FIX[0], g + 0.105, FIX[1]), W(sx * ARM[0], g + 0.105, ARM[1])
        ram(f"Screw_gate_{'L' if sx > 0 else 'R'}_ram", low, fx, j, ar, 0.052)
        nb = bpy.data.objects[f"Screw_gate_{'L' if sx > 0 else 'R'}_ram_barrel"]
        for e, o in enumerate((0.060, 0.150)):
            tilt(plate(f"gc_{sx}{e}", low, [(sx * x, z) for x, z in ((0.14, 0.46), (0.14, 0.555), (0.24, 0.56), (0.275, 0.50), (0.22, 0.445))],
                       g + o - 0.008 if e else g + 0.037, g + o if not e else g + o + 0.006, "white"))
        tilt(cyl(f"gc_{sx}p", low, (sx * FIX[0], g + 0.037, FIX[1]), (sx * FIX[0], g + 0.172, FIX[1]), 0.022, "steel_dark", 12))
        # warning label on the barrel, facing the rear (cm_40)
        n = (ar - fx).normalized()
        up = D.cross(n) if D.cross(n).z > 0 else -D.cross(n)
        c = fx + n * 0.25
        q = lambda a, b, e: c + n * a + up * b + D * e
        beam(f"gd_{sx}w", nb, q(-0.07, 0, 0.049), q(0.07, 0, 0.049), 0.012, 0.062, "decal_white", up)
        beam(f"gd_{sx}r", nb, q(-0.062, 0.015, 0.054), q(0.062, 0.015, 0.054), 0.008, 0.024, "decal_red", up)
        rt = -n if n.x > 0 else n                            # reads left to right seen from behind (+X is on the left)
        text(f"gd_{sx}t", nb, "DANGER", 0.024, "decal_white", lambda a, b: c + rt * a + up * (b + 0.007) + D * 0.0595, align="CENTER")
        beam(f"gd_{sx}l", nb, q(-0.05, -0.012, 0.0560), q(0.05, -0.012, 0.0560), 0.003, 0.005, "decal_black", up)
        beam(f"gd_{sx}m", nb, q(-0.04, -0.022, 0.0560), q(0.04, -0.022, 0.0560), 0.003, 0.005, "decal_black", up)
        # hydraulic line along the barrel
        tube(f"gd_{sx}h", nb, [q(-0.16, 0.05, 0.0), q(-0.12, 0.085, 0.0), q(0.14, 0.085, 0.0), q(0.19, 0.055, 0)], 0.010, "hose", 6, 0.03)
        # side brackets behind the leaves, rubber-wrapped skirt arms reaching back over the belt
        tilt(box(f"ge_{sx}a", low, (sx * 0.665, g - 0.045, 0.24), (0.10, 0.022, 0.36), "white", 0.004))
        tilt(box(f"ge_{sx}b", low, (sx * 0.712, g - 0.10, 0.24), (0.012, 0.13, 0.36), "white", 0.004))
        tilt(cyl(f"ge_{sx}h", low, (sx * 0.703, g - 0.11, 0.36), (sx * 0.722, g - 0.11, 0.36), 0.022, "decal_black", 10))
        p, e = W(sx * 0.495, g + 0.04, 0.115), Vector((sx * 0.545, 14.74, 0.36))
        beam(f"gk_{sx}", low, p, e, 0.075, 0.085, "rubber", bevel=0.008)
        beam(f"gk_{sx}u", low, p + Vector((0, 0, -0.046)), e + Vector((0, -0.03, -0.046)), 0.055, 0.010, "rust")
        cyl(f"gk_{sx}c", low, e.lerp(p, 0.10) - Vector((0, 0.012, 0)), e.lerp(p, 0.10) + Vector((0, 0.012, 0)), 0.060, "hose_red", 10)
        # rubber skirt: from the retainer bar at the gate, funnelling down inside the belt skirts
        rows = []
        for k in range(5):
            t = k / 4
            y0 = [W(sx * x, g + 0.080, z) for x, z in ((0.500, 0.075), (0.452, -0.12), (0.375, -0.275), (0.225, -0.405))]
            y1 = [Vector((sx * x, 14.74, z)) for x, z in ((0.535, 0.32), (0.360, 0.150), (0.250, 0.025), (0.165, -0.020))]
            sag = [0.0, -0.02, -0.035, -0.012]
            rows.append([a.lerp(b, t) + Vector((sx * sg * math.sin(math.pi * t), 0, 0)) for a, b, sg in zip(y0, y1, sag)])
        sheet(f"gr_{sx}", low, rows, (sx * 0.012, 0, 0.004), "rubber")
        # second, outer flap hanging from the arm like the torn sheets in cm_40
        fl = [[p.lerp(e, t) + Vector((sx * 0.047, 0, 0.02 - dz * (1 - 0.25 * t))) + Vector((sx * 0.05 * dz, 0, 0))
               for dz in (0, 0.16, 0.30)] for t in (0.06, 0.40, 0.62)]
        sheet(f"gr_{sx}o", low, fl, (sx * 0.009, 0, 0), "rubber")

    # steel lip handing over to the belt
    prism("ga_apron", low, [(13.99, -0.150), (14.27, -0.186), (14.27, -0.192), (13.99, -0.160)], -0.165, 0.165, "rust", 0)
    # beacon, sensor bracket, valve block, hoses on top of the frame
    tilt(box("gt_pl", low, (0, g + 0.045, 0.585), (0.38, 0.13, 0.012), "white", 0))
    for sx in (1, -1):
        tilt(box(f"gt_b{sx}", low, (sx * 0.125, g + 0.112, 0.555), (0.13, 0.010, 0.075), "white", 0.004))
    tilt(cyl("gt_bb", low, (-0.09, g + 0.05, 0.591), (-0.09, g + 0.05, 0.632), 0.050, "grey_light", 18))
    tilt(cyl("gt_bl", low, (-0.09, g + 0.05, 0.632), (-0.09, g + 0.05, 0.690), 0.046, "lamp_amber", 18, 0.042))
    marker("Screw_beacon", low, W(-0.09, g + 0.05, 0.66), "beacon")
    tilt(cyl("gt_sn", low, (0.045, g + 0.13, 0.50), (0.045, g + 0.13, 0.66), 0.013, "steel", 8))
    tilt(box("gt_sb", low, (0.045, g + 0.085, 0.60), (0.03, 0.10, 0.03), "yellow", 0))
    tilt(box("gt_vb", low, (0.17, g - 0.09, 0.565), (0.17, 0.13, 0.11), "red", 0.006))
    tilt(box("gt_vs", low, (0.0, g - 0.09, 0.525), (0.60, 0.16, 0.012), "white", 0))
    tilt(box("gt_jb", low, (-0.17, g - 0.09, 0.575), (0.15, 0.12, 0.09), "grey_light", 0.006))
    rnd = random.Random(4)
    for k in range(5):
        x0, sx = 0.11 + 0.03 * k, 1 if k < 3 else -1
        st = Vector((x0, g - 0.09, 0.618))
        en = Vector((sx * (0.30 + 0.015 * k), g + 0.03 - 0.03 * k, 0.53))
        tilt(tube(f"gt_h{k}", low, [st, st + Vector((0, 0, 0.05 + 0.012 * k)),
                                   Vector((sx * (0.26 + 0.02 * k), g - 0.03, 0.62 + 0.015 * k + 0.02 * rnd.random())), en],
                  0.012, "hose_red" if k == 2 else "hose", 6, 0.06))
    marker("Muck_spout", low, W(0, g + 0.13, -0.24), "muck_emitter", dir=b2g((0, 0.5, -0.85)), width_m=0.35)
    # residue on the lip; hide it with the other payloads
    mk = node("Muck_lip", low, W(0, g + 0.13, -0.33), role="payload")
    rnd, rows = random.Random(8), []
    for i in range(9):
        y = 13.965 + 0.039 * i
        base = -0.150 - 0.13 * (y - 13.99)
        hw = 0.175 + 0.015 * math.sin(i * 0.8)
        rows.append([Vector((hw * u, y, base + (0.070 - 0.006 * i) * (1 - u * u) ** 0.7 * rnd.uniform(0.75, 1.2) + 0.004)) for u in
                     (-1, -0.85, -0.6, -0.35, -0.1, 0.15, 0.4, 0.65, 0.87, 1)])
    sheet("mk_lip", mk, rows, (0, 0, -0.004), "muck")


# ---- belt sections ------------------------------------------------------------------------------------------
BT, HW, FLAT, TROUGH = 0.008, S["belt_w"] / 2, 0.13, 0.065


class Line:
    """Side view of one belt: top surface through [(y,z)...], tail pulley radius, head pulley radius."""

    def __init__(self, pts, rt, rh, y_sk0, y_sk1):
        self.pts, self.rt, self.rh, self.sk = pts, rt, rh, (y_sk0, y_sk1)
        self.y0, self.y1 = pts[0][0], pts[-1][0]
        self.flat = 0.0 if rt < rh else 0.34     # stays flat under the previous section's head pulley

    def z(self, y):
        p = self.pts
        for a, b in zip(p, p[1:]):
            if y <= b[0] or b is p[-1]:
                return a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0])

    def rise(self, y):
        t = min(1, max(0, min(y - self.y0 - self.flat, self.y1 - y) / 0.55))
        return TROUGH * t * t * (3 - 2 * t)


def sweep(name, parent, ln, ys, prof, material, sx=1):
    """Extrude an (x, dz) outline along the belt line."""
    n = len(prof)
    v = [(sx * x, y, ln.z(y) + dz) for y in ys for x, dz in prof]
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(ys) - 1) for k in range(n)]
    return mesh(name, parent, v, f + [tuple(range(n)), tuple((len(ys) - 1) * n + k for k in range(n))], material)


def belt_loop(name, parent, ln):
    """Closed troughed belt, 8 mm thick. UV v = travel in metres, growing the way the belt runs (kit.belt convention)."""
    pt, ph = ln.y0, ln.y1
    zt, zh = ln.z(pt) - BT - ln.rt, ln.z(ph) - BT - ln.rh
    ys = [pt] + [pt + ln.flat + 0.14 * k for k in range(0 if ln.flat else 1, 5)] + [p[0] for p in ln.pts[1:-1]] + [ph - 0.14 * k for k in range(4, -1, -1)]
    row = [(y, ln.z(y), 0, -1, ln.rise(y)) for y in ys]                      # y, z outer, direction to inner face, rise
    na = 7
    row += [(ph + math.sin(a) * (ln.rh + BT), zh + math.cos(a) * (ln.rh + BT), -math.sin(a), -math.cos(a), 0)
            for a in (math.pi * k / na for k in range(1, na))]
    dr = 2 * (ln.rh + BT)
    row += [(y, ln.z(y) - dr, 0, 1, 0) for y in [ph] + [p[0] for p in reversed(ln.pts[1:-1])]]
    row += [(pt - math.sin(a) * (ln.rt + BT), zt - math.cos(a) * (ln.rt + BT), math.sin(a), math.cos(a), 0)
            for a in (math.pi * k / na for k in range(0, na))]
    xs, n = (-HW, -FLAT, FLAT, HW), len(row)
    v = []
    for y, z, iy, iz, h in row:
        v += [(x, y, z + (h if abs(x) == HW else 0)) for x in xs]
        v += [(x, y + iy * BT, z + iz * BT + (h if abs(x) == HW else 0)) for x in reversed(xs)]
    f = [(8 * i + k, 8 * i + (k + 1) % 8, 8 * ((i + 1) % n) + (k + 1) % 8, 8 * ((i + 1) % n) + k) for i in range(n) for k in range(8)]
    o = mesh(name, parent, v, f, "belt", smooth=True)
    acc = [0.0]
    for i in range(n):
        acc.append(acc[-1] + math.dist(row[i][:2], row[(i + 1) % n][:2]))
    uv, us = o.data.uv_layers.new(name="UVMap"), (0, 0.29, 0.71, 1, 1, 0.71, 0.29, 0)
    for p in o.data.polygons:
        i = p.index // 8
        for li in p.loop_indices:
            r, c = divmod(o.data.loops[li].vertex_index, 8)
            uv.data[li].uv = (us[c], acc[i if r == i else i + 1])


def skirt_panel(name, parent, ln, y0, y1, sx, material):
    """Sloping side skirt panel with one slot through it."""
    (xa, da), (xb, db) = (0.283, 0.072), (0.408, 0.236)
    ym, gy = (y0 + y1) / 2, 0.017
    ys, us = (y0, ym - gy, ym + gy, y1), (0, 0.36, 0.80, 1)
    nx, nz = 0.795 * 0.006, -0.606 * 0.006
    v = []
    for side in (0, 1):
        for y in ys:
            for u in us:
                v.append((sx * (xa + (xb - xa) * u + side * nx), y, ln.z(y) + da + (db - da) * u + side * nz))
    I = lambda s, i, j: s * 16 + i * 4 + j
    f = []
    for i in range(3):
        for j in range(3):
            if (i, j) != (1, 1):
                f += [tuple(I(s, a, b) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))) for s in (0, 1)]
    hole = [(1, 1), (2, 1), (2, 2), (1, 2)]
    rim = [(i, 0) for i in range(3)] + [(3, j) for j in range(3)] + [(i, 3) for i in range(3, 0, -1)] + [(0, j) for j in range(3, 0, -1)]
    for loop in (hole, rim):
        f += [(I(0, *a), I(0, *b), I(1, *b), I(1, *a)) for a, b in zip(loop, loop[1:] + loop[:1])]
    mesh(name, parent, v, f, material)


def roller(name, parent, y, z, r, half, drive_r, drive, sign=1, material="steel", seg=12):
    """Spinning pulley/idler. +value runs the top of the roller rearward."""
    if name == drive:
        j = joint(name, parent, (0, y, z), "continuous", (-1, 0, 0), role="belt_drive", speed=1400)
    else:
        j = joint(name, parent, (0, y, z), "continuous", (-1, 0, 0), role="belt_roller", mimic=drive, ratio=sign * drive_r / r)
    cyl(name + "_c", j, (-half, y, z), (half, y, z), r, material, seg)
    cyl(name + "_s", j, (-half - 0.05, y, z), (half + 0.05, y, z), min(0.018, r * 0.6), "steel_dark", 6)
    return j


def belt_section(i, par, ln, mat_side):
    t, drive, rd = f"G{i+1:02d}", "Belt_G01_drive", 0.060
    belt_loop(f"bl_{t}", par, ln)
    s0, s1 = ln.sk
    kinks = [p[0] for p in ln.pts[1:-1]]
    ys = lambda a, b: [a] + [k for k in kinks if a < k < b] + [b]

    # pulleys and rollers
    zt, zh = ln.z(ln.y0) - BT - ln.rt, ln.z(ln.y1) - BT - ln.rh
    roller(drive if i == 0 else f"Belt_{t}_head_spin", par, ln.y1, zh, ln.rh, HW + 0.015, rd, drive, seg=18)
    roller(f"Belt_{t}_tail_spin", par, ln.y0, zt, ln.rt, HW + 0.015, rd, drive, seg=16)
    n = 5 if i == 0 else 6
    a, b = ln.y0 + ln.flat + 0.65, ln.y1 - 0.75
    stations = [a + (b - a) * k / (n - 1) for k in range(n)]
    ri = 0.034
    for k, y in enumerate(stations):
        zc = ln.z(y)
        roller(f"Belt_{t}_idler_{k+1:02d}_spin", par, y, zc - BT - ri - 0.001, ri, FLAT - 0.006, rd, drive)
        for sx in (-1, 1):                                   # wing rollers and their frame
            q0 = Vector((sx * (FLAT + 0.012), y + 0.05, zc - BT - ri + 0.004))
            q1 = Vector((sx * (HW - 0.010), y + 0.05, zc - BT - ri + ln.rise(y) - 0.003))
            cyl(f"bw_{t}{k}{sx}", par, q0, q1, ri, "steel", 10)
            box(f"bu_{t}{k}{sx}", par, (sx * 0.335, y + 0.05, zc - 0.035), (0.012, 0.05, 0.10), "white", 0)
            box(f"bv_{t}{k}{sx}", par, (sx * (FLAT + 0.003), y + 0.02, zc - 0.062), (0.006, 0.07, 0.052), "white", 0)
        box(f"bx_{t}{k}", par, (0, y + 0.02, zc - 0.094), (0.87, 0.07, 0.012), "white", 0)
    dr = 2 * (ln.rh + BT)
    ret = [kinks[0], 16.7] if i == 0 else [ln.y0 + 3.6, ln.y0 + 7.4]
    for k, y in enumerate(ret):                              # return idlers hang under the lower strand
        zr = ln.z(y) - dr - 0.029
        roller(f"Belt_{t}_return_{k+1:02d}_spin", par, y, zr, 0.028, HW + 0.01, rd, drive, -1, seg=10)
        for sx in (-1, 1):
            box(f"br_{t}{k}{sx}", par, (sx * 0.385, y, zr + 0.040), (0.012, 0.05, 0.115), "white", 0)
            box(f"bq_{t}{k}{sx}", par, (sx * 0.418, y, ln.z(y) - 0.070), (0.07, 0.05, 0.010), "white", 0)

    # side channels, sloping skirts with slots, white top rail with clips
    f0, f1 = ln.y0 - 0.05, ln.y1 - 0.30
    chan = [(0.435, -0.125), (0.470, -0.125), (0.470, -0.118), (0.442, -0.118), (0.442, -0.027), (0.470, -0.027), (0.470, -0.020), (0.435, -0.020)]
    rail = [(0.400, 0.236), (0.470, 0.236), (0.470, 0.170), (0.476, 0.170), (0.476, 0.244), (0.400, 0.244)]
    wear = [(0.262, 0.052), (0.270, 0.046), (0.296, 0.080), (0.288, 0.086)]
    np_ = max(1, round((s1 - s0) / 1.02))
    for sx in (-1, 1):
        sweep(f"bc_{t}{sx}", par, ln, ys(f0, f1), chan, "white", sx)
        sweep(f"bt_{t}{sx}", par, ln, ys(s0 - 0.03, s1 + 0.03), rail, "white", sx)
        sweep(f"be_{t}{sx}", par, ln, ys(s0, s1), wear, "rubber", sx)
        for k in range(np_):
            ya, yb = s0 + (s1 - s0) * k / np_, s0 + (s1 - s0) * (k + 1) / np_
            pm = "red" if sx > 0 or (k + i) % 4 != 1 else "white_dirty"
            for kk in kinks:                                 # keep a panel joint on the kink
                if ya < kk < yb:
                    ya, yb = (ya, kk) if kk - ya > yb - kk else (kk, yb)
            skirt_panel(f"bp_{t}{sx}{k}", par, ln, ya + 0.004, yb - 0.004, sx, pm)
            yc = ya + 0.10
            box(f"bg_{t}{sx}{k}", par, (sx * 0.452, yc, ln.z(yc) + 0.262), (0.045, 0.09, 0.040), "white", 0)
            yc = ya + 0.03                                   # post from channel to rail
            box(f"bo_{t}{sx}{k}", par, (sx * 0.456, yc, ln.z(yc) + 0.075), (0.022, 0.045, 0.195), "white", 0)
        # head: hanger plates and bearings past the skirts
        zz = ln.z(ln.y1)
        prism(f"bh_{t}{sx}", par, [(f1 - 0.04, ln.z(f1) - 0.115), (f1 - 0.04, ln.z(f1) - 0.025), (ln.y1 + 0.045, zz - 0.020), (ln.y1 + 0.045, zz - 0.112)],
              sx * 0.408, sx * 0.420, "white", 0)
        prism(f"bj_{t}{sx}", par, [(f1 - 0.04, ln.z(f1) - 0.10), (f1 - 0.04, ln.z(f1) - 0.04), (f1, ln.z(f1) - 0.04), (f1, ln.z(f1) - 0.10)],
              sx * 0.418, sx * 0.437, "white", 0)
        cyl(f"bk_{t}{sx}", par, (sx * 0.362, ln.y1, zh), (sx * 0.407, ln.y1, zh), 0.040, "motor_blue", 12)
        cyl(f"bl_{t}{sx}t", par, (sx * 0.362, ln.y0, zt), (sx * 0.434, ln.y0, zt), 0.036, "motor_blue", 12)
        # take-up screw at the tail
        cyl(f"by_{t}{sx}", par, (sx * 0.400, ln.y0 + 0.02, zt), (sx * 0.400, ln.y0 + 0.34, ln.z(ln.y0 + 0.34) - BT - ln.rt), 0.009, "steel", 6)
        if i > 0:                                            # rubber curtain round the transfer point, wider than the head above it
            y = ln.y0 + 0.20
            sheet(f"bz_{t}{sx}", par, [[(sx * 0.452, yy, ln.z(yy) + dz) for dz in (0.03, 0.13, 0.235)] for yy in (y - 0.02, y + 0.10, s0 + 0.02)],
                  (sx * 0.008, 0, 0), "rubber")
    # scraper under the head pulley
    zs = ln.z(ln.y1 - 0.09) - dr - 0.010
    box(f"bs_{t}", par, (0, ln.y1 - 0.10, zs), (0.60, 0.030, 0.014), "red", 0)
    for sx in (-1, 1):
        box(f"bsa_{t}{sx}", par, (sx * 0.355, ln.y1 - 0.10, zs + 0.012), (0.12, 0.03, 0.012), "steel_dark", 0)

    # lumpy muck load
    mk = node(f"BeltMuck_{t}", par, (0, (ln.y0 + ln.y1) / 2, ln.z((ln.y0 + ln.y1) / 2)), role="payload")
    rnd, y = random.Random(40 + i), ln.y0 + (0.64 if i == 0 else 0.34)
    us, rows, h0, w0 = (-1, -0.72, -0.36, 0.05, 0.42, 0.76, 1), [], 0.045, 0.17
    while y < ln.y1 + 0.01:
        h0 += (0.050 - h0) * 0.35 + rnd.uniform(-0.022, 0.022)
        w0 += (0.185 - w0) * 0.35 + rnd.uniform(-0.030, 0.030)
        r = []
        for u in us:
            x = u * w0 + 0.012 * math.sin(y * 1.7)
            bz = max(0, abs(x) - FLAT) / (HW - FLAT) * ln.rise(y)
            r.append((x, y, ln.z(y) + bz + (h0 * (1 - abs(u) ** 2.2) * rnd.uniform(0.55, 1.35) if abs(u) < 1 else -0.003)))
        rows.append(r)
        y += rnd.uniform(0.09, 0.145)
    v = [p for r in rows for p in r]
    m = len(us)
    f = [(a * m + c, a * m + c + 1, (a + 1) * m + c + 1, (a + 1) * m + c) for a in range(len(rows) - 1) for c in range(m - 1)]
    f += [tuple(range(m)), tuple((len(rows) - 1) * m + c for c in range(m))]
    face(mesh(f"mk_{t}", mk, v, f, "muck", smooth=True), lambda c: Vector((0, 0, 1)))


def belts(ctx):
    s = ctx.S
    hy = [s["y_gantry"] + k * s["gantry_pitch"] for k in range(s["n_gantries"] + 1)]
    # Gantry 1: loading conveyor. It pivots at its head and follows the screw so its tail stays under the spout.
    ln = Line([(14.22, -0.215), (19.20, 1.020), (hy[1], 1.150)], 0.050, 0.060, 14.84, hy[1] - 0.38)
    piv = (0, hy[1], 1.082)
    k = (ln.y0 - hy[0]) / (hy[1] - ln.y0)
    sw = joint("Belt_G01_swing", ctx.gantries[0], piv, "revolute", (0, 1, 0), -4.5, 4.5, "belt_follow", mimic="Gantry_01_yaw", ratio=k)
    lf = joint("Belt_G01_luff", sw, piv, "revolute", (1, 0, 0), -4.5, 4.5, "belt_follow", mimic="Gantry_01_pitch", ratio=k)
    belt_section(0, lf, ln, None)
    d = bpy.data.objects["Belt_G01_drive"]
    d["belt_m_per_deg"] = math.radians(0.060 + BT / 2)
    # its supports, fixed to the gantry: swivel saddle under the head end and a slide beam it sweeps across
    g = ctx.gantries[0]
    y = hy[1] - 0.62
    zb = ln.z(y) - 0.125
    box("b1_sad", g, (0, y, zb - 0.030), (1.00, 0.12, 0.050), "white", 0.006)
    for sx in (-1, 1):
        box(f"b1_pad{sx}", g, (sx * 0.445, y, zb - 0.004), (0.09, 0.10, 0.006), "rubber", 0)
        box(f"b1_ft{sx}", g, (sx * 0.47, y, (zb - 0.055 + 0.80) / 2), (0.06, 0.10, zb - 0.055 - 0.80), "white", 0.004)
    y = 18.20
    zb = ln.z(y) - 0.125
    box("b1_sl", g, (0, y, zb - 0.050), (1.30, 0.10, 0.060), "white", 0.006)
    box("b1_slp", g, (0, y, zb - 0.016), (1.28, 0.07, 0.008), "steel", 0)

    for i in range(1, s["n_gantries"]):
        y1 = hy[i + 1] if i < s["n_gantries"] - 1 else hy[i] + 10.02
        ln = Line([(hy[i] - 0.22, 0.940), (y1, 1.150)], 0.060, 0.060, hy[i] + 0.44, y1 - 0.38)
        belt_section(i, ctx.gantries[i], ln, None)
        for k, dy in enumerate((1.0, 3.5, 6.0, 8.5)):        # feet: constant underside z = 0.80 for the gantry frame
            y = hy[i] + dy
            zt = ln.z(y) - 0.125
            for sx in (-1, 1):
                box(f"bf_{i}{k}{sx}", ctx.gantries[i], (sx * 0.455, y, (zt + 0.808) / 2), (0.05, 0.06, zt - 0.808), "white", 0)
                box(f"bfp_{i}{k}{sx}", ctx.gantries[i], (sx * 0.455, y, 0.804), (0.09, 0.14, 0.008), "white", 0)
    marker("Muck_belt_end", ctx.gantries[-1], (0, hy[-2] + 10.10, 1.05), "muck_dump")


# ---- vent duct ----------------------------------------------------------------------------------------------
DX, DZ, DR = 1.05, 0.95, 0.262


def duct_run(name, parent, y0, y1, arched, seg=14, pitch=0.125):
    """Yellow hose with a black helical rib."""
    cyl(name, parent, (DX, y0, DZ), (DX, y1, DZ), DR - 0.008, YELLOW, seg, caps=False)
    N = int((y1 - y0 - 0.06) / pitch * seg)
    # raised rib near the working area, flat stripe (half the triangles) further back
    prof = ((0, DR - 0.009), (pitch * 0.27, DR + 0.006), (pitch * 0.54, DR - 0.009)) if arched else \
        ((0, DR - 0.003), (pitch * 0.54, DR - 0.003))
    v, m = [], len(prof)
    for i in range(N + 1):
        a, y = 2 * math.pi * i / seg, y0 + pitch * i / seg
        for dy, r in prof:
            v.append((DX + r * math.cos(a), y + dy, DZ + r * math.sin(a)))
    f = [(m * i + k, m * i + k + 1, m * (i + 1) + 1 + k, m * (i + 1) + k) for i in range(N) for k in range(m - 1)]
    face(mesh(name + "r", parent, v, f, BLACK, smooth=True), lambda c: Vector((c.x - DX, 0, c.z - DZ)))


def duct(ctx):
    s = ctx.S
    e, half = 0.55, 0.74
    for i, g in enumerate(ctx.gantries):
        h = s["y_gantry"] + i * s["gantry_pitch"]
        last = i == s["n_gantries"] - 1
        y0 = 15.0 if i == 0 else h + e
        y1 = h + 10.05 if last else h + s["gantry_pitch"] - e
        duct_run(f"dc_{i}", g, y0, y1, i < 3)
        for k, y in enumerate((y0, y1)):                     # clamped cuffs
            d = 1 if k == 0 else -1
            revolve(f"dq_{i}{k}", g, (DX, y, DZ), (0, d, 0), [(-0.02, 0.22), (-0.02, DR + 0.018), (0.07, DR + 0.018), (0.07, 0.22)], "grey_light", 16)
        # saddles; from gantry 2 back an arm ties them to the belt channel
        n = 2 if i == 0 else 3
        for k in range(n):
            y = y0 + (y1 - y0) * (k + 0.5) / n
            arc_plate(f"ds_{i}{k}", g, DR + 0.008, DR + 0.018, 188, 352, y - 0.035, y + 0.035, "white", 10, center=(DX, DZ))
            box(f"dt_{i}{k}", g, (DX, y, DZ - DR - 0.030), (0.20, 0.09, 0.026), "white", 0)
            if i:
                zc = 0.94 + 0.21 * (y - h + 0.22) / 10.52 - 0.072
                beam(f"du_{i}{k}", g, (0.440, y, zc), (0.80, y, zc), 0.05, 0.04, "white")
                beam(f"dv_{i}{k}", g, (0.785, y, zc), (DX - 0.06, y, DZ - DR - 0.030), 0.05, 0.026, "white")
        if last:
            continue
        # bellows: two telescoping halves that aim at each other, so any hinge angle stays connected
        nh, y2 = ctx.gantries[i + 1], h + s["gantry_pitch"] + e
        nm = f"Vent_bellows_{i+1:02d}"
        A = node(nm + "_a", g, (DX, y1, DZ), joint="aim", target=nm + "_b", rest_dir=b2g((0, 1, 0)), role="bellows")
        B = node(nm + "_b", nh, (DX, y2, DZ), joint="aim", target=nm + "_a", rest_dir=b2g((0, -1, 0)), role="bellows")
        for nd, y, d, r, c in ((A, y1, 1, 0.268, "hose"), (B, y2, -1, 0.232, "hose")):
            m = 8 if d > 0 else 5
            pr = [(half * j / (2 * m), r if j % 2 else r - 0.030) for j in range(2 * m + 1)]
            pr = [(0.0, r - 0.045)] + pr + [(half, r - 0.045)]
            revolve(f"dw_{i}{d}", nd, (DX, y, DZ), (0, d, 0), pr, c, 14)
        revolve(f"dw_{i}y", A, (DX, y1 + half, DZ), (0, 1, 0), [(-0.05, 0.240), (-0.05, 0.276), (0.0, 0.276), (0.0, 0.240)], "yellow", 16)
    # intake at the front of gantry 1
    revolve("di_bell", ctx.gantries[0], (DX, 15.0, DZ), (0, -1, 0), [(0.0, 0.225), (0.0, 0.272), (0.05, 0.278), (0.05, 0.250)], "white", 18)
    cyl("di_dark", ctx.gantries[0], (DX, 14.99, DZ), (DX, 15.01, DZ), 0.24, "decal_black", 16)
    for k in range(-2, 3):
        x = 0.085 * k
        w = math.sqrt(0.25 ** 2 - x * x)
        beam(f"di_g{k}", ctx.gantries[0], (DX + x, 14.965, DZ - w), (DX + x, 14.965, DZ + w), 0.012, 0.012, "steel", (0, 1, 0))


def build(ctx):
    low = screw(ctx.mid)
    gate(ctx.mid, low)
    belts(ctx)
    duct(ctx)
