"""IBEX body: faceted hull, tube cage, sensor bar, deck, hoop, rear frame.

Coordinates come from a joint multi-view camera fit (see notes/ibex_body.md).
World frame: +X vehicle-left, -Y forward, +Z up, metres. Everything hangs off Chassis
except the lidar head, which hangs off the Lidar_Spin pivot.
"""
import math
import kit
from kit import Vector

N = 0


def _n(tag):
    global N
    N += 1
    return f"{tag}_{N}"


def _m(p, s):
    return (p[0] * s, p[1], p[2])


def _area(pts):
    """Newell normal of a polygon (length = 2 * area)."""
    n = Vector()
    for i, p in enumerate(pts):
        n += Vector(p).cross(Vector(pts[(i + 1) % len(pts)]))
    return n


class Body:
    def __init__(self, ctx):
        self.p, self.paint = ctx.chassis, ctx.paint

    # ---- primitives -------------------------------------------------------
    def slab(self, pts, t, material=None, toward=(0, 0, 0.7), bevel=0.003):
        """Sheet of thickness t; pts lie on the face pointing away from `toward`."""
        pts = [Vector(p) for p in pts]
        n = _area(pts).normalized()
        c = sum(pts, Vector()) / len(pts)
        if n.dot(c - Vector(toward)) < 0:
            n = -n
        self.ext(pts, -n * t, material, bevel)

    def ext(self, pts, vec, material=None, bevel=0.003):
        pts, vec, k = [Vector(p) for p in pts], Vector(vec), len(pts)
        f = [tuple(range(k)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)]
        kit.mesh(_n("slab"), self.p, pts + [p + vec for p in pts], f, material or self.paint, bevel=bevel)

    def loft(self, rings, material=None, bevel=0.0, cap=True):
        k, r = len(rings[0]), len(rings)
        v = [p for ring in rings for p in ring]
        f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)
             for i in range(r - 1) for j in range(k)]
        if cap:
            f += [tuple(range(k)), tuple(range((r - 1) * k, r * k))]
        kit.mesh(_n("loft"), self.p, v, f, material or self.paint, bevel=bevel)

    def box(self, c, s, material=None, bevel=0.003, rot=(0, 0, 0)):
        kit.box(_n("box"), self.p, c, s, material or self.paint, bevel, rot)

    def cyl(self, a, b, r, material=None, seg=12, r1=None):
        kit.cyl(_n("cyl"), self.p, a, b, r, material or self.paint, seg, r1)

    def tube(self, pts, r, material=None, seg=12, bend=0.06, closed=False):
        kit.tube(_n("tube"), self.p, pts, r, material or self.paint, seg, bend, closed)

    def ring(self, c, axis, rx, rz, r, material="steel_dark", seg=20, tseg=8):
        """Closed link in the plane normal to axis (elongated along z by rz)."""
        c, d = Vector(c), Vector(axis).normalized()
        u = Vector((0, 0, 1)).cross(d).normalized()
        w = d.cross(u)
        self.tube([c + u * rx * math.cos(a) + w * rz * math.sin(a)
                   for a in (2 * math.pi * i / seg for i in range(seg))], r, material, tseg, 0.004, True)

    def bolt(self, p, d, r=0.007, h=0.005, material="steel_dark", seg=6):
        p, d = Vector(p), Vector(d).normalized()
        self.cyl(p - d * 0.002, p + d * h, r, material, seg)

    def holed(self, outline, hole_c, hole_r, x0, x1, material="plastic", seg=24):
        """Plate in a yz plane, between x0 and x1, with one round hole.
        outline: function angle -> radius around hole_c, so any star-shaped edge works."""
        ang = [2 * math.pi * i / seg for i in range(seg)]
        y, z = hole_c
        prof = []
        for x, inner in ((x0, False), (x1, False), (x1, True), (x0, True)):
            prof.append([(x, y + (hole_r if inner else outline(a)) * math.cos(a),
                          z + (hole_r if inner else outline(a)) * math.sin(a)) for a in ang])
        self.loft(prof + [prof[0]], material, cap=False)


def _sym(f):
    for s in (1, -1):
        f(s)


def hull(b):
    def side(s):
        m = lambda *q: [_m(p, s) for p in q]
        tw = (0, 0, 0.75)
        # two door skins, split along the slanted seam; 4 mm shut line
        door_f = m((0.655, -1.000, 1.046), (0.694, -0.098, 1.046), (0.694, -0.276, 0.560), (0.672, -0.842, 0.626))
        door_r = m((0.695, -0.092, 1.046), (0.721, 0.823, 1.051), (0.723, 0.788, 0.752), (0.724, 0.632, 0.752),
                   (0.714, 0.289, 0.528), (0.695, -0.270, 0.560))
        b.slab(door_f, 0.014, toward=tw)
        b.slab(door_r, 0.014, toward=tw)
        b.slab(m((0.640, -0.99, 1.03), (0.675, -0.09, 1.03), (0.70, 0.82, 1.03), (0.70, 0.82, 0.46), (0.67, -0.09, 0.46),
                 (0.635, -0.99, 0.46)), 0.02, "paint_olive_dark", tw)
        # folded rear edge of the door skin
        b.slab(m((0.722, 0.800, 1.050), (0.740, 0.822, 1.050), (0.742, 0.800, 0.760), (0.724, 0.778, 0.760)), 0.006, toward=(0, 2, .9))
        for y, z in ((-0.77, 0.99), (-0.45, 0.97), (0.22, 0.93), (-0.16, 0.95), (-0.03, 0.94), (-0.21, 0.74), (-0.04, 0.72),
                     (-0.30, 0.61), (-0.76, 0.63), (-0.20, 0.585), (0.27, 0.58)):
            b.bolt((s * (0.697 + 0.0275 * y if y > -0.1 else 0.699 + 0.043 * y), y, z), (s, 0, 0), 0.006, 0.004)
        b.box((s * 0.697, -0.20, 0.745), (0.012, 0.02, 0.012), "steel_dark")

        # front fender post: outer face, dark inward bevel, wheel-well return
        o, i_ = (0.733, -1.167, 1.094), (0.626, -1.049, 1.169)
        q, sill = (0.735, -0.843, 0.624), (0.688, -1.070, 0.470)
        b.slab(m(o, q, (0.712, -0.99, 0.52), sill, (0.625, -1.172, 0.472), (0.692, -1.135, 0.792), (0.712, -1.205, 0.995)),
               0.012, toward=tw)
        b.slab(m(o, i_, (0.648, -0.998, 1.050), (0.668, -0.835, 0.628), q), 0.010, toward=tw)
        b.slab(m((0.712, -1.205, 0.995), (0.692, -1.135, 0.792), (0.625, -1.172, 0.472), (0.41, -1.19, 0.45),
                 (0.41, -1.215, 1.03), (0.60, -1.215, 1.03)), 0.010, "paint_olive_dark", toward=(0, 0, .75))
        for p in ((0.737, -1.06, 0.95), (0.737, -0.95, 0.79), (0.715, -0.99, 0.60)):
            b.bolt(_m(p, s), (s, 0, 0), 0.008)

        # fender top plate with a rolled lip
        tip, out1 = (0.540, -1.712, 1.034), (0.618, -1.480, 1.040)
        inner = [i_, (0.548, -1.170, 1.140), (0.500, -1.420, 1.110), (0.470, -1.700, 1.055)]
        top = m(o, *inner, tip, out1)
        b.ext(top, (0, 0, -0.010))
        for p0, p1 in ((o, out1), (out1, tip)):
            b.slab(m(p0, p1, (p1[0] - 0.012, p1[1], p1[2] - 0.038), (p0[0] - 0.016, p0[1], p0[2] - 0.088 if p0 is o else p0[2] - 0.038)),
                   0.008, toward=(0, -1.3, 1.0))
        b.slab(m(i_, (0.548, -1.170, 1.140), (0.535, -1.165, 1.165), (0.612, -1.040, 1.195)), 0.006, toward=(0, -1.1, 1.1))
        b.box((s * 0.575, -1.33, 1.118), (0.09, 0.16, 0.003), "paint_olive_dark", 0, (0.10, 0, s * 0.35))
        for p in ((0.60, -1.17, 1.125), (0.53, -1.45, 1.095)):
            b.bolt(_m(p, s), (0, 0, 1), 0.010)

        # stepped rocker: section = inner-top, outer-top, mid, bottom, inner-bottom
        def sec(y, xi, zi, xo, zo, xm, zm, xb, zb):
            return m((xi, y, zi), (xo, y, zo), (xm, y, zm), (xb, y, zb), (xb - 0.12, y, zb))
        b.loft([sec(-1.068, 0.672, 0.480, 0.690, 0.474, 0.694, 0.452, 0.680, 0.425),
                sec(-0.840, 0.668, 0.634, 0.736, 0.612, 0.748, 0.490, 0.700, 0.413),
                sec(-0.095, 0.690, 0.558, 0.746, 0.532, 0.757, 0.482, 0.703, 0.403)], bevel=0.003)
        b.loft([sec(-0.093, 0.690, 0.556, 0.733, 0.538, 0.741, 0.482, 0.700, 0.403),
                sec(0.300, 0.700, 0.537, 0.744, 0.512, 0.752, 0.462, 0.700, 0.403),
                sec(0.600, 0.700, 0.520, 0.742, 0.500, 0.750, 0.455, 0.700, 0.405)], bevel=0.003)
        b.loft([m((0.742, y, z0), (0.757, y, z0 - 0.012), (0.757, y, 0.486), (0.742, y, 0.474))
                for y, z0 in ((-0.03, 0.522), (0.02, 0.510), (0.335, 0.502))], bevel=0.002)
        b.ext(m((0.700, -0.200, 0.552), (0.700, -0.085, 0.608), (0.700, -0.070, 0.606), (0.700, -0.070, 0.545)), (s * 0.036, 0, 0))
        for y, z in ((-0.72, 0.619), (-0.42, 0.596), (0.12, 0.541)):
            b.bolt((s * 0.715, y, z), (0, 0, 1), 0.008)

        # rear step: tiedown plate and raised jack block
        b.ext(m((0.700, 0.289, 0.530), (0.700, 0.632, 0.756), (0.700, 1.03, 0.772), (0.700, 0.93, 0.690), (0.700, 0.838, 0.640),
                (0.700, 0.737, 0.652), (0.700, 0.588, 0.556), (0.700, 0.400, 0.580)), (s * 0.044, 0, 0), bevel=0.008)
        b.ext(m((0.700, 0.360, 0.584), (0.700, 0.588, 0.554), (0.700, 0.737, 0.651), (0.700, 0.838, 0.638), (0.700, 0.816, 0.560),
                (0.700, 0.569, 0.424), (0.700, 0.484, 0.448), (0.700, 0.462, 0.512), (0.700, 0.360, 0.512)), (s * 0.060, 0, 0), bevel=0.010)
        b.box((s * 0.732, 0.404, 0.473), (0.058, 0.112, 0.074), "plastic")
        b.ring((s * 0.735, 0.41, 0.415), (0.35 * s, 1, 0), 0.026, 0.034, 0.006)
        b.box((s * 0.705, -0.02, 0.425), (0.05, 0.05, 0.04), "plastic")
        b.box((s * 0.700, -0.905, 0.445), (0.03, 0.04, 0.03), "steel_dark")
        b.ring((s * 0.710, -0.900, 0.412), (1, 0.3, 0), 0.032, 0.040, 0.005)
        b.bolt((s * 0.764, 0.50, 0.53), (s, 0, 0))

        # rear quarter panel, its lower vented return, diagonal stay
        b.ext(m((0.700, 0.826, 1.052), (0.700, 0.900, 1.082), (0.700, 1.200, 1.086), (0.700, 1.222, 1.070), (0.700, 1.219, 0.875),
                (0.700, 1.09, 0.780), (0.700, 0.826, 0.756)), (s * 0.027, 0, 0), bevel=0.004)
        b.slab(m((0.727, 1.219, 0.876), (0.742, 1.045, 0.775), (0.742, 0.85, 0.640), (0.735, 0.60, 0.430), (0.700, 0.585, 0.406),
                 (0.700, 0.820, 0.410)), 0.015, toward=tw)
        vent = [(0.734, 1.219, 0.876), (0.742, 1.262, 0.662), (0.742, 1.255, 0.440), (0.700, 0.820, 0.410)]
        b.slab(m(*vent), 0.014, toward=tw)
        # vent slots: slanted slots with louvre ribs on the vented face
        def slot(y0, z0, w, lean, h, k_):
            fx = lambda y: 0.7445 - (1.258 - y) * 0.0955
            q = lambda u, v: (fx(y0 + u * w + v * lean), y0 + u * w + v * lean, z0 + v * h)
            b.slab(m(q(0, 0), q(1, 0), q(1, 1), q(0, 1)), 0.006, "rubber", tw, 0)
            for i in range(k_):
                v = (i + 0.5) / k_
                b.slab(m(*[(p[0] + 0.0015, p[1], p[2]) for p in (q(0, v - 0.03), q(1, v - 0.03), q(1, v + 0.03), q(0, v + 0.03))]), 0.004,
                       "paint_olive_dark", tw, 0)
        for k_ in range(4):
            slot(1.030 + 0.050 * k_, 0.600, 0.030, 0.036, 0.095, 6)
            slot(0.895 + 0.075 * k_, 0.462, 0.044, 0.082, 0.088, 5)
        for y in (0.910, 1.011):
            b.box((s * 0.729, y, 0.848), (0.018, 0.050, 0.050), "steel_dark")
            b.box((s * 0.736, y, 0.848), (0.008, 0.034, 0.034), "rubber", 0)
        for y, z in ((0.87, 0.99), (0.98, 1.06), (1.07, 1.065), (1.10, 1.062), (1.055, 1.02), (1.06, 0.94), (0.90, 0.915), (0.865, 0.835),
                     (0.98, 0.665)):
            b.bolt((s * 0.728, y, z), (s, 0, 0), 0.008)
        b.box((s * 0.7275, 1.045, 0.980), (0.003, 0.10, 0.030), "paint_olive_dark", 0)
        b.tube(m((0.730, 1.190, 1.055), (0.742, 1.040, 0.790)), 0.021)
        b.tube(m((0.742, 1.042, 0.795), (0.744, 0.985, 0.672)), 0.021, "rubber")
        # mudguard in front of the rear tyre
        g = [(1.224, 0.880), (1.254, 0.662), (1.250, 0.440)]
        b.loft([m((0.42, y, z), (0.758, y, z), (0.758, y - 0.008, z), (0.42, y - 0.008, z)) for y, z in g], "rubber")
        b.tube(m(*[(0.757, y - 0.004, z) for y, z in g], (0.735, 1.080, 0.430)), 0.006, "rubber", 6, 0.02)
        b.slab(m((0.757, 1.250, 0.438), (0.735, 1.080, 0.428), (0.60, 1.08, 0.428), (0.60, 1.25, 0.438)), 0.006, "rubber", (0, 1, 3))
        b.slab(m((0.42, 1.225, 1.03), (0.72, 1.225, 1.03), (0.74, 1.235, 0.80), (0.42, 1.235, 0.80)), 0.008, "plastic")
    _sym(side)


def underframe(b):
    k = "plastic"
    # belly pan between the axles, narrow keels under the suspension bays
    b.loft([[(x * w, y, z), (x * w, y, z + h), (-x * w, y, z + h), (-x * w, y, z)] for x, w, y, z, h in
            ((0.34, 1, -1.24, 0.400, 0.05), (0.60, 1, -1.10, 0.385, 0.05), (0.62, 1, -0.50, 0.358, 0.06),
             (0.62, 1, 0.60, 0.365, 0.06), (0.60, 1, 1.05, 0.378, 0.05), (0.36, 1, 1.24, 0.385, 0.05))], "plastic", 0.003)
    b.loft([[(x, y, z), (x, y, z + 0.03), (-x, y, z + 0.03), (-x, y, z)] for x, y, z in
            ((0.13, -2.02, 0.42), (0.24, -1.90, 0.395), (0.27, -1.24, 0.395))], "plastic", 0.003)
    b.loft([[(x, y, z), (x, y, z + 0.03), (-x, y, z + 0.03), (-x, y, z)] for x, y, z in
            ((0.27, 1.24, 0.385), (0.22, 2.03, 0.40))], "plastic", 0.003)

    def side(s):
        m = lambda *q: [_m(p, s) for p in q]
        b.tube(m((0.16, -2.03, 0.50), (0.27, -1.86, 0.45), (0.27, -1.24, 0.44), (0.58, -1.04, 0.44), (0.60, 1.05, 0.44), (0.30, 1.26, 0.44),
                 (0.24, 2.02, 0.45)), 0.022, k, 10)
        # front bay: lower rail to upper rail
        b.tube(m((0.27, -1.24, 0.44), (0.36, -1.24, 0.95)), 0.020, k)
        b.tube(m((0.27, -1.86, 0.45), (0.33, -1.82, 0.93), (0.345, -1.24, 0.98)), 0.020, k)
        b.tube(m((0.27, -1.24, 0.46), (0.325, -1.80, 0.90)), 0.015, k)
        # engine and equipment seen above the front tyres
        b.box((s * 0.325, -1.42, 0.850), (0.05, 0.095, 0.125), "steel", 0.006, (0.1, 0, 0))
        b.box((s * 0.265, -1.41, 0.72), (0.09, 0.12, 0.07), k)
        b.cyl((s * 0.385, -1.40, 0.92), (s * 0.382, -1.40, 0.80), 0.008, k, 6)
        # rear truss
        b.tube(m((0.45, 1.290, 1.05), (0.45, 1.363, 0.877), (0.43, 1.537, 0.764), (0.34, 1.70, 0.56), (0.28, 1.76, 0.45)), 0.024, k)
        b.tube(m((0.42, 2.060, 1.02), (0.42, 2.054, 0.93), (0.38, 1.896, 0.695), (0.30, 1.80, 0.52)), 0.022, k)
        b.tube(m((0.43, 1.37, 0.87), (0.41, 1.62, 1.03)), 0.016, k)
        b.tube(m((0.42, 1.24, 0.55), (0.42, 1.24, 1.02)), 0.018, k)
        b.tube(m((0.43, 1.25, 1.02), (0.43, 2.12, 1.02)), 0.022, k)
        b.box((s * 0.37, 1.965, 0.80), (0.012, 0.05, 0.14), "aluminium", 0.003, (0.35, 0, 0))
    _sym(side)
    for y, z, w in ((-1.24, 0.95, 0.72), (-1.82, 0.93, 0.70), (1.25, 1.02, 0.86), (1.62, 1.03, 0.82), (2.08, 1.02, 0.84), (2.04, 0.45, 0.48)):
        b.cyl((-w / 2, y, z), (w / 2, y, z), 0.02, k)
    # firewall and closed lower tub
    b.box((0, -1.02, 0.72), (1.20, 0.03, 0.62), "plastic")
    b.box((0, 1.215, 0.74), (1.36, 0.02, 0.58), "plastic")
    b.box((0, -0.1, 0.44), (1.20, 1.9, 0.02), "plastic")
    # powertrain masses
    b.box((0, -1.47, 0.70), (0.60, 0.42, 0.46), "plastic", 0.02)
    b.cyl((0.31, -1.56, 0.82), (0.332, -1.56, 0.82), 0.07, "plastic", 16)
    b.cyl((-0.31, -1.56, 0.82), (-0.332, -1.56, 0.82), 0.07, "plastic", 16)
    b.cyl((0, -1.62, 0.66), (0, -1.76, 0.66), 0.09, k, 16)
    b.box((0.0, 1.50, 0.74), (0.62, 0.36, 0.40), "plastic", 0.025)
    for s in (1, -1):
        b.box((s * 0.345, 1.46, 0.86), (0.08, 0.16, 0.10), k, 0.012)
        b.cyl((s * 0.31, 1.60, 0.66), (s * 0.37, 1.60, 0.66), 0.075, k, 18)
        b.cyl((s * 0.37, 1.60, 0.66), (s * 0.38, 1.60, 0.66), 0.035, "steel", 14)
        b.tube([(s * 0.36, 1.27, 0.93), (s * 0.37, 1.36, 0.95), (s * 0.36, 1.46, 0.94), (s * 0.33, 1.56, 0.985)], 0.012, "rubber", 8)
        b.tube([(s * 0.34, 1.27, 0.76), (s * 0.375, 1.40, 0.72), (s * 0.36, 1.52, 0.75)], 0.016, "rubber", 8)
        b.box((s * 0.36, 1.86, 0.90), (0.10, 0.24, 0.10), "plastic", 0.01)
        b.box((s * 0.33, 1.90, 0.70), (0.13, 0.20, 0.14), "plastic", 0.015)
    b.box((-0.05, 1.52, 0.965), (0.44, 0.28, 0.05), k, 0.015)
    for i in range(4):
        b.cyl((0.15 - 0.1 * i, 1.34, 0.93), (0.15 - 0.1 * i, 1.27, 0.86), 0.020, "aluminium", 10)
    b.box((0, 1.87, 0.905), (0.76, 0.32, 0.12), "plastic", 0.012)
    b.box((0, 1.87, 0.72), (0.46, 0.26, 0.20), "plastic", 0.02)
    b.cyl((0.33, 1.72, 0.92), (0.33, 1.72, 0.74), 0.045, "rubber", 14)
    for i in range(5):
        b.cyl((0.33, 1.72, 0.755 + i * 0.035), (0.33, 1.72, 0.765 + i * 0.035), 0.053, "rubber", 14)
    b.tube([(0.47, 1.62, 0.99), (0.46, 1.80, 0.965), (0.46, 2.02, 0.995)], 0.010, "rope_blue", 8)


def cage(b):
    def side(s):
        m = lambda *q: [_m(p, s) for p in q]
        # main hoop: skid, shackle node, top bend, back to the lift-eye clamp
        b.tube(m((0.16, -2.04, 0.565), (0.300, -2.085, 0.610), (0.392, -2.072, 0.760), (0.545, -1.752, 1.098), (0.550, -1.60, 1.150),
                 (0.549, -1.395, 1.196)), 0.027, seg=14, bend=0.075)
        # V brace from bumper post to node
        b.tube(m((0.125, -2.135, 0.905), (0.383, -2.070, 0.770)), 0.019)
        # bumper post
        b.tube(m((0.080, -2.035, 1.018), (0.100, -2.120, 0.945), (0.168, -2.120, 0.640), (0.185, -2.050, 0.560)), 0.0265, seg=14)
        b.loft([m((x - 0.036, y + 0.030, z), (x - 0.036, y - 0.030, z), (x - 0.018, y - 0.047, z), (x + 0.018, y - 0.047, z),
                  (x + 0.036, y - 0.030, z), (x + 0.036, y + 0.030, z)) for x, y, z in ((0.104, -2.125, 0.940), (0.167, -2.125, 0.660))],
               "rubber", 0.006)
        for t in (0.10, 0.80):
            b.cyl((s * (0.104 + 0.063 * t), -2.166, 0.94 - 0.28 * t), (s * (0.104 + 0.063 * t), -2.1735, 0.94 - 0.28 * t), 0.012, "steel_dark")
        # storage-wheel bracket: fin plus square socket
        b.ext(m((0.030, -2.045, 1.010), (0.030, -2.085, 0.985), (0.030, -2.128, 0.905), (0.030, -2.045, 0.905)), (s * 0.006, 0, 0), bevel=0)
        b.box((s * 0.056, -2.105, 0.928), (0.050, 0.05, 0.046))
        b.box((s * 0.056, -2.128, 0.928), (0.036, 0.008, 0.032), "plastic", 0)
        # tow shackles
        b.box((s * 0.396, -2.098, 0.742), (0.030, 0.045, 0.060), "steel_dark", 0.006)
        b.cyl((s * 0.355, -2.105, 0.722), (s * 0.440, -2.105, 0.722), 0.009, "steel_dark", 10)
        b.ring((s * 0.396, -2.110, 0.656), (0.12 * s, 1, 0), 0.045, 0.068, 0.0095, "steel_dark", 24, 10)
        b.box((s * 0.107, -2.015, 0.425), (0.018, 0.04, 0.05), "steel_dark")
        b.ring((s * 0.107, -2.045, 0.374), (0.25 * s, 1, 0), 0.040, 0.044, 0.006)
        # crossbar tab that carries the grille-guard feet
        b.box((s * 0.206, -2.010, 1.055), (0.052, 0.035, 0.005))
        b.box((s * 0.206, -2.018, 1.040), (0.006, 0.030, 0.030))
        b.bolt((s * 0.206, -2.015, 1.057), (0, 0, 1), 0.010, 0.014, "steel")
        # clamp where the hoop meets the hood
        b.cyl((s * 0.550, -1.600, 1.150), (s * 0.550, -1.560, 1.160), 0.036, "steel_dark", 14)
        b.box((s * 0.555, -1.47, 1.205), (0.075, 0.10, 0.010), None, 0.003, (0.22, 0, 0))
    _sym(side)
    b.tube([(0.530, -1.785, 1.090), (0.205, -2.000, 1.024), (0.08, -2.030, 1.014), (-0.08, -2.030, 1.014), (-0.205, -2.000, 1.024),
            (-0.530, -1.785, 1.090)], 0.027, seg=14, bend=0.12)
    b.box((0, -2.108, 0.902), (0.165, 0.05, 0.007))
    b.box((0, -2.055, 1.034), (0.17, 0.008, 0.014), "plastic", 0, (0.7, 0, 0))
    # bumper plate and lower skid
    b.ext([(x, -2.075, z) for x, z in ((-0.30, 0.640), (-0.165, 0.650), (0.165, 0.650), (0.30, 0.640), (0.205, 0.545), (0.150, 0.460),
                                      (-0.150, 0.460), (-0.205, 0.545))], (0, 0.012, 0))
    b.loft([[(0.30 * k, -2.08, 0.645), (0.30 * k, -1.95, 0.635), (-0.30 * k, -1.95, 0.635), (-0.30 * k, -2.08, 0.645)],
            [(0.30 * k, -2.08, 0.637), (0.30 * k, -1.95, 0.627), (-0.30 * k, -1.95, 0.627), (-0.30 * k, -2.08, 0.637)]] if (k := 1) else [])
    b.slab([(-0.09, -2.078, 0.50), (0.09, -2.078, 0.50), (0.085, -2.04, 0.39), (-0.085, -2.04, 0.39)], 0.01, "paint_olive_dark", (0, 0, .6))
    for x in (-0.135, 0.135):
        for z in (0.475, 0.505):
            b.bolt((x, -2.075, z), (0, -1, 0), 0.007)
    for x in (-0.047, 0.047):
        b.bolt((x, -2.078, 0.475), (0, -1, 0), 0.008, 0.006, "decal_yellow")
    # receiver socket
    b.box((0.0, -2.080, 0.615), (0.076, 0.04, 0.076))
    b.box((0.0, -2.101, 0.615), (0.056, 0.004, 0.056), "plastic", 0)
    # winch: drum, rope, motor, gearbox, tie bars, fairlead
    b.cyl((-0.062, -2.055, 0.737), (0.062, -2.055, 0.737), 0.028, "rope_blue", 16)
    for i in range(9):
        x = -0.056 + i * 0.014
        kit.revolve(_n("rope"), b.p, (x, -2.055, 0.737), (1, 0, 0), [(-0.007, 0.026), (-0.004, 0.033), (0, 0.035), (0.004, 0.033), (0.007, 0.026)],
                    "rope_blue", 16)
    for x in (-0.072, 0.072):
        b.box((x, -2.055, 0.735), (0.018, 0.085, 0.088), "plastic", 0.006)
    b.cyl((0.08, -2.045, 0.728), (0.215, -2.045, 0.728), 0.040, "plastic", 18)
    b.cyl((0.215, -2.045, 0.728), (0.222, -2.045, 0.728), 0.026, "steel", 16)
    b.cyl((0.222, -2.045, 0.728), (0.224, -2.045, 0.728), 0.015, "plastic", 16)
    b.cyl((-0.08, -2.045, 0.728), (-0.195, -2.045, 0.728), 0.041, "plastic", 18)
    b.box((-0.165, -2.045, 0.752), (0.05, 0.075, 0.06), "plastic", 0.006)
    for z in (0.776, 0.768):
        b.cyl((-0.078, -2.090, z), (0.078, -2.090, z), 0.004, "steel", 8)
    b.box((0, -2.000, 0.690), (0.34, 0.12, 0.010), "steel_dark")
    b.ext([(x, -2.112, z) for x, z in ((-0.105, 0.665), (0.105, 0.665), (0.105, 0.702), (-0.105, 0.702))], (0, 0.012, 0), "plastic", 0.004)
    b.box((0, -2.113, 0.683), (0.10, 0.004, 0.014), "rubber", 0)
    for x in (-0.085, 0.085):
        b.bolt((x, -2.112, 0.683), (0, -1, 0), 0.009, 0.006, "steel")
    b.tube([(0.02, -2.07, 0.708), (0.045, -2.112, 0.685), (0.055, -2.135, 0.665)], 0.006, "rope_blue", 8)
    b.tube([(-0.20, -2.03, 0.76), (-0.25, -2.04, 0.755), (-0.27, -2.03, 0.71), (-0.27, -1.98, 0.66)], 0.006, "rope_blue", 8)
    b.tube([(-0.235, -2.04, 0.690), (-0.255, -2.045, 0.698)], 0.008, "decal_yellow", 8)
    # clevis hook with latch
    hx, hy, hz = 0.058, -2.135, 0.592
    for dx in (-0.013, 0.013):
        b.box((hx + dx, hy, 0.655), (0.006, 0.018, 0.034), "steel", 0.002)
    b.cyl((hx - 0.02, hy, 0.662), (hx + 0.02, hy, 0.662), 0.006, "steel", 8)
    pts = [(hx - 0.004, hy, 0.645)] + [(hx + 0.026 * math.cos(math.radians(a)), hy, hz - 0.004 + 0.030 * math.sin(math.radians(a)))
                                      for a in (135, 170, 205, 240, 270, 300, 330, 0, 25)]
    b.tube(pts, 0.0095, "decal_white", 10, 0.01)
    b.cyl((hx + 0.004, hy, 0.632), (hx + 0.024, hy, 0.595), 0.003, "steel", 6)


def nose(b):
    """Fascia, headlamps, radiator louvres, grille-guard box, hood and dash."""
    def side(s):
        m = lambda *q: [_m(p, s) for p in q]
        tw = (0, -1.2, 0.9)
        # fascia sheets round the lamp
        b.slab(m((0.500, -1.765, 1.045), (0.510, -1.760, 1.045), (0.388, -1.880, 0.850), (0.372, -1.890, 0.835)),
               0.010, toward=tw)
        b.slab(m((0.375, -1.880, 0.840), (0.408, -1.850, 0.905), (0.265, -1.925, 0.900), (0.210, -1.945, 0.850), (0.340, -1.905, 0.770),
                 (0.375, -1.890, 0.770)), 0.010, toward=tw)
        b.ext(m((0.150, -1.985, 0.990), (0.115, -1.990, 0.975), (0.265, -1.965, 0.865), (0.300, -1.960, 0.880)), (0, 0.02, 0))
        # lamp: dark bezel, clear lens, projectors, vertical running light
        A, B, C, D = (0.208, -1.960, 0.958), (0.480, -1.785, 1.040), (0.402, -1.845, 0.916), (0.262, -1.950, 0.918)
        b.slab(m(A, B, C, D), 0.030, "plastic", tw, 0.002)
        cen = sum((Vector(p) for p in (A, B, C, D)), Vector()) / 4
        n = _area([Vector(p) for p in (A, B, C, D)]).normalized()
        n = n if n.y < 0 else -n
        lens = [cen + (Vector(p) - cen) * 0.90 + n * 0.003 for p in (A, B, C, D)]
        b.slab(m(*lens), 0.004, "glass", tw, 0)
        e1 = (Vector(B) - Vector(A)).normalized()
        for px, pz, r in ((0.278, 0.940, 0.0095), (0.306, 0.941, 0.0105), (0.334, 0.942, 0.0105), (0.376, 0.941, 0.0095), (0.384, 0.966, 0.0090),
                          (0.414, 0.988, 0.0090)):
            t = (px - A[0]) / (B[0] - A[0])
            y = A[1] + t * (B[1] - A[1]) - 0.004 + (0.958 + t * 0.082 - pz) * (-0.12)
            c = Vector((s * px, y, pz))
            d = Vector((s * n.x, n.y, n.z))
            b.cyl(c - d * 0.004, c + d * 0.004, r * 0.45, "lamp_white", 12)
            b.cyl(c - d * 0.004, c + d * 0.001, r * 1.2, "steel", 14)
        b.slab(m((0.488, -1.790, 1.030), (0.498, -1.782, 1.030), (0.382, -1.882, 0.835), (0.366, -1.892, 0.838)), 0.022, "plastic", tw, 0.002)
        b.slab(m((0.484, -1.7975, 1.012), (0.489, -1.7935, 1.012), (0.382, -1.8865, 0.850), (0.376, -1.8905, 0.850)), 0.004, "glass", tw, 0)
        # sensor-bar feet
        b.box((s * 0.183, -2.005, 1.100), (0.006, 0.030, 0.092))
        b.box((s * 0.183, -2.005, 1.146), (0.070, 0.035, 0.006))
        # hood sheets beside the panel
        b.slab(m((0.30, -1.70, 1.085), (0.47, -1.68, 1.060), (0.505, -1.40, 1.115), (0.50, -1.18, 1.15), (0.30, -1.30, 1.17)), 0.008, toward=(0, -1.4, .6))
        b.slab(m((0.30, -1.33, 1.175), (0.50, -1.15, 1.155), (0.485, -1.135, 1.185), (0.30, -1.31, 1.205)), 0.006, toward=(0, -1.6, 1.0))
        b.box((s * 0.40, -1.39, 1.135), (0.075, 0.014, 0.008), "plastic", 0.002)
    _sym(side)
    # radiator with hex-ish louvre screen
    b.box((0, -1.875, 0.80), (0.66, 0.03, 0.34), "plastic")
    for i in range(17):
        b.box((0, -1.893, 0.650 + i * 0.019), (0.64, 0.006, 0.004), "steel_dark", 0)
    for i in range(14):
        b.box((-0.312 + i * 0.048, -1.895, 0.80), (0.005, 0.006, 0.31), "steel_dark", 0)
    # grille box over the crossbar: honeycomb plate
    x0, z0, z1, y = 0.132, 1.036, 1.132, -1.992
    b.loft([[(x0 + e, yy, z0), (x0 + e, yy, z1 - 0.012), (x0 + e - 0.014, yy, z1), (-x0 - e + 0.014, yy, z1), (-x0 - e, yy, z1 - 0.012),
             (-x0 - e, yy, z0)] for e, yy in ((0.0, y + 0.004), (0.018, y + 0.06))], "plastic")
    for p, q in (((-x0, z0), (x0, z0 + 0.008)), ((-x0, z1 - 0.016), (x0, z1)), ((-x0, z0), (-x0 + 0.028, z1)), ((x0 - 0.028, z0), (x0, z1))):
        b.box(((p[0] + q[0]) / 2, y, (p[1] + q[1]) / 2), (q[0] - p[0], 0.008, q[1] - p[1]), None, 0.002)
    for i in (-1, 1):
        b.box((i * 0.035, y, 1.080), (0.004, 0.007, 0.08), None, 0)
    for z, f in ((1.103, 1), (1.084, -1), (1.065, 1)):
        for k in range(3):
            c = (k - 1) * 0.070
            for sx in (-1, 1):
                b.ext([(c + sx * p, y - 0.003, z + f * q) for p, q in ((0.035, -0.004), (0.035, 0), (0.020, 0.006), (0, 0.006), (0, 0.002),
                                                                      (0.020, 0.002))], (0, 0.006, 0), bevel=0)

    # dash moulding (Polaris cab dash kept under the arms)
    def prof(y, w, zc, zs, zb):
        half = [(w, zb), (w, zs - 0.03), (w - 0.05, zs), (0.19, zs + 0.004), (0.14, zc)]
        return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half)]
    b.loft([prof(-1.315, 0.30, 1.215, 1.205, 1.08), prof(-1.18, 0.46, 1.240, 1.215, 1.06), prof(-1.00, 0.52, 1.252, 1.215, 1.06),
            prof(-0.90, 0.520, 1.238, 1.190, 1.06), prof(-0.825, 0.515, 1.105, 1.095, 1.06)], "plastic", 0.006)

    # raised pads, centre screen between ridges, glovebox lid
    def pad(x0, x1, y0, y1, z0, z1, t=0.012):
        b.ext([(x0, y0 + 0.03, z0), (x0 + 0.03, y0, z0), (x1 - 0.03, y0, z0), (x1, y0 + 0.03, z0), (x1, y1 - 0.02, z1), (x1 - 0.02, y1, z1),
               (x0 + 0.02, y1, z1), (x0, y1 - 0.02, z1)], (0, 0, t), "rubber", 0.004)
    pad(-0.47, -0.21, -1.20, -0.955, 1.216, 1.212)
    pad(-0.110, 0.110, -1.19, -0.965, 1.238, 1.244, 0.018)
    pad(0.21, 0.47, -1.20, -1.05, 1.212, 1.212)
    b.slab([(-0.090, -0.893, 1.232), (0.090, -0.893, 1.232), (0.090, -0.832, 1.125), (-0.090, -0.832, 1.125)], 0.006, "rubber", (0, -1.2, 1))
    for x in (-0.150, 0.150):
        b.slab([(x - 0.018, -0.905, 1.240), (x + 0.018, -0.905, 1.240), (x + 0.022, -0.815, 1.085), (x - 0.022, -0.815, 1.085)], 0.02, "plastic", (0, -1.2, 1), 0.006)
    b.slab([(-0.47, -0.888, 1.182), (-0.20, -0.888, 1.190), (-0.20, -0.846, 1.130), (-0.44, -0.846, 1.125)], 0.006, "rubber", (0, -1.2, 1))
    # instrument pod, tilted back towards where a driver sat
    c, ax = Vector((0.36, -0.925, 1.218)), Vector((0, 0.72, 0.69)).normalized()
    vv = Vector((0, -0.69, 0.72))

    def ell(r, d):
        return [c + ax * d + Vector((1, 0, 0)) * 0.138 * r * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t)) + vv * 0.066 * r * math.sin(t)
                for t in (2 * math.pi * i / 28 for i in range(28))]
    b.loft([ell(0.70, -0.10), ell(1.03, -0.02), ell(1.06, 0.012), ell(0.97, 0.018)], "plastic")
    b.loft([ell(0.92, 0.016), ell(0.92, 0.0195)], "glass")
    b.slab([c + ax * 0.021 + Vector((x, 0, 0)) + vv * z for x, z in ((-0.045, -0.028), (0.045, -0.028), (0.045, 0.024), (-0.045, 0.024))],
           0.002, "steel_dark", (0, -1.2, 1), 0)
    for s in (-1, 1):
        kit.revolve(_n("dial"), b.p, c + ax * 0.020 + Vector((s * 0.085, 0, 0)), ax, [(0, 0.030), (0, 0.033), (0.002, 0.033), (0.002, 0.030)], "steel_dark", 24)
    b.cyl((0.36, -0.865, 1.150), (0.36, -0.815, 1.165), 0.010, "steel", 10)
    b.cyl((0.36, -0.818, 1.150), (0.36, -0.808, 1.190), 0.014, "steel", 10)
    # communications panel, cross arms and GPS dome
    b.box((0.0, -1.510, 1.268), (0.622, 0.396, 0.010), "decal_white", 0.004)
    b.box((0.0, -1.503, 1.254), (0.626, 0.404, 0.020), None, 0.003)
    b.box((0, -1.50, 1.215), (0.40, 0.24, 0.06), "plastic")
    for s in (1, -1):
        b.ext([_m(p, s) for p in ((0.28, -1.60, 1.244), (0.28, -1.45, 1.244), (0.555, -1.525, 1.232), (0.555, -1.565, 1.232))], (0, 0, -0.008))
    kit.revolve(_n("gps"), b.p, (0.005, -1.795, 0), (0, 0, 1), [(1.258, 0.0), (1.258, 0.072), (1.272, 0.072), (1.284, 0.062), (1.293, 0.040), (1.297, 0.0)],
                "decal_white", 32)
    b.box((0, -1.80, 1.253), (0.30, 0.16, 0.008))


def sensor_bar(b, ctx):
    F, O, R = (0.225, -2.035), (0.512, -1.742), (0.530, -1.600)
    IF, IO = (0.150, -1.870), (0.395, -1.625)

    def shelf(z, t, back=True, e=0.0):
        for pts in ([(F[0], F[1] - e), (-F[0], F[1] - e), (-IF[0], IF[1]), IF],):
            b.ext([(x, y, z) for x, y in pts], (0, 0, -t), bevel=0.0015)
        for s in (1, -1):
            b.ext([(s * x, y, z) for x, y in ((F[0], F[1] - e), (O[0], O[1] - e), R, IO, IF)], (0, 0, -t), bevel=0.0015)
    shelf(1.336, 0.006)
    shelf(1.228, 0.007)
    shelf(1.150, 0.007)
    d = Vector((O[0] - F[0], O[1] - F[1], 0))
    L = d.length
    d = d / L

    def facing(s, along, out=0.0):
        """Point on the angled face: `along` metres from the front corner, `out` metres outward."""
        n = Vector((-d.y, d.x, 0)) * -1
        p = Vector((F[0], F[1], 0)) + d * along + n * out
        return Vector((p.x * s, p.y, 0))

    def panel(pt, a0, a1, z0, z1, o, t, material, bevel=0.0015):
        """Flat plate on a face; pt(along, out) gives plan position."""
        p = [pt(a0, o), pt(a1, o), pt(a1, o - t), pt(a0, o - t)]
        b.ext([(q.x, q.y, z0) for q in p], (0, 0, z1 - z0), material, bevel)

    front = lambda a, o: Vector((a, F[1] - o, 0))
    faces = [front] + [(lambda a, o, s=s: facing(s, a, o)) for s in (1, -1)]

    def lidar_window(pt, a0, a1):
        panel(pt, a0 - 0.010, a1 + 0.010, 1.232, 1.300, -0.012, 0.085, "plastic", 0.004)
        panel(pt, a0, a1, 1.254, 1.290, -0.008, 0.006, "glass_red", 0)
        panel(pt, a0 - 0.004, a1 + 0.004, 1.236, 1.240, -0.007, 0.006, "steel", 0)
        for k in range(4):
            a = a0 + (a1 - a0) * (k + 0.5) / 4
            panel(pt, a - 0.012, a + 0.012, 1.300, 1.306, -0.03, 0.05, "plastic", 0)

    def stereo(pt, a0, a1):
        panel(pt, a0, a1, 1.156, 1.210, -0.022, 0.060, "plastic", 0.004)
        panel(pt, a0 - 0.004, a1 + 0.004, 1.206, 1.214, -0.018, 0.066, "plastic", 0.002)
        w = a1 - a0
        for u, half in ((0.13, 0.018), (0.80, 0.036)):
            a = a0 + w * u
            panel(pt, a - half, a + half, 1.165, 1.197, -0.010, 0.014, "plastic", 0.004)
            for q in ((0,) if half < 0.02 else (-0.017, 0.017)):
                c = pt(a + q, -0.010)
                e = pt(a + q, -0.0075)
                b.cyl((c.x, c.y, 1.181), (e.x, e.y, 1.181), 0.009, "glass", 12)
        for u in (0.34, 0.66):
            panel(pt, a0 + w * u - 0.004, a0 + w * u + 0.004, 1.156, 1.206, -0.012, 0.012, "plastic", 0.001)
        for k in range(5):
            panel(pt, a0 + w * (0.39 + 0.035 * k), a0 + w * (0.39 + 0.035 * k) + 0.004, 1.157, 1.176, -0.014, 0.01, "steel_dark", 0)
        for u in (0.02, 0.35, 0.65, 0.98):
            c = pt(a0 + w * u, -0.030)
            b.cyl((c.x, c.y, 1.212), (c.x, c.y, 1.221), 0.004, "steel_dark", 6)

    lidar_window(front, -0.126, 0.126)
    stereo(front, -0.165, 0.165)
    for pt in faces[1:]:
        lidar_window(pt, 0.115, 0.365)
        stereo(pt, 0.050, 0.370)
    # folded guard clips
    for s in (1, -1):
        for pt, a0, a1 in ((front, s * 0.136, s * 0.206), (faces[1 if s > 0 else 2], 0.030, 0.100)):
            a0, a1 = min(a0, a1), max(a0, a1)
            panel(pt, a0, a1, 1.214, 1.330, 0.006, 0.004, None, 0.002)
            panel(pt, a0, a1, 1.326, 1.330, 0.004, 0.05, None, 0)
            panel(pt, a0, a1, 1.214, 1.219, 0.004, 0.04, None, 0)
        c = front(s * 0.171, 0.0065)
        b.cyl((c.x, c.y, 1.272), (c.x, c.y - 0.002, 1.272), 0.013, "rubber", 16)
        for k in (-0.021, 0.021):
            b.cyl((c.x + k, c.y, 1.272), (c.x + k, c.y - 0.002, 1.272), 0.0035, "rubber", 8)
        c, e = facing(s, 0.065, 0.0065), facing(s, 0.065, 0.0085)
        b.cyl((c.x, c.y, 1.272), (e.x, e.y, 1.272), 0.012, "rubber", 4)     # generic cut-out, no logo
        # end cheeks
        b.ext([(s * O[0], O[1], 1.330), (s * R[0], R[1], 1.330), (s * R[0], R[1], 1.215), (s * O[0], O[1], 1.215)], (-s * 0.005, 0, 0), bevel=0)
        b.box((s * 0.523, -1.668, 1.272), (0.010, 0.060, 0.060), None, 0.004, (0, 0, -s * 0.12))
        b.cyl((s * 0.527, -1.668, 1.272), (s * 0.531, -1.668, 1.272), 0.012, "rubber", 16)
        b.ext([(s * O[0], O[1], 1.222), (s * R[0], R[1], 1.222), (s * R[0], R[1], 1.150), (s * O[0], O[1], 1.150)], (-s * 0.005, 0, 0), bevel=0)
        # lower-box corner webs
        w = facing(s, 0.0, 0.0)
        b.ext([(w.x, w.y, 1.150), (w.x, w.y, 1.224), (s * 0.19, -1.93, 1.224), (s * 0.19, -1.93, 1.150)], (s * 0.005, 0, 0), bevel=0)
        # triangular struts down to the tube clamp
        b.ext([(s * 0.530, -1.72, 1.222), (s * 0.535, -1.585, 1.222), (s * 0.560, -1.555, 1.170), (s * 0.560, -1.580, 1.165)], (-s * 0.006, 0, 0), bevel=0)
        for a in (0.03, 0.20, 0.36):
            p = facing(s, a, -0.02)
            b.bolt((p.x, p.y, 1.336), (0, 0, 1), 0.006, 0.004)
        b.bolt((s * 0.12, -2.01, 1.336), (0, 0, 1), 0.006, 0.004)
        # rear guard rod joining the cheeks to the bracket bar
        b.tube([(s * 0.530, -1.60, 1.332), (s * 0.530, -1.50, 1.332), (s * 0.545, -1.485, 1.28)], 0.006, None, 8, 0.02)

    # lidar: fixed base, bracket, spinning head
    y = -1.990
    b.box((0, y, 1.345), (0.105, 0.100, 0.018), "steel_dark")
    b.box((0, y, 1.361), (0.118, 0.112, 0.014), "decal_white", 0.005)
    kit.revolve(_n("lidar"), b.p, (0, y, 0), (0, 0, 1), [(1.366, 0.0), (1.366, 0.049), (1.374, 0.046), (1.396, 0.041), (1.402, 0.037), (1.402, 0.0)],
                "aluminium", 32)
    for i in range(20):
        a = 2 * math.pi * i / 20
        b.box((0.0455 * math.cos(a), y + 0.0455 * math.sin(a), 1.383), (0.010, 0.004, 0.026), "decal_white", 0, (0, -0.2, a))
    b.box((0, y + 0.085, 1.398), (0.076, 0.045, 0.125), "plastic", 0.004)
    b.box((0, y + 0.075, 1.345), (0.15, 0.10, 0.012), "plastic", 0.004)
    head = kit.joint("Lidar_Spin", ctx.chassis, (0, y, 1.402), "continuous", (0, 1, 0), role="spinner")
    kit.cyl("lidar_window", head, (0, y, 1.402), (0, y, 1.436), 0.0365, "glass", 32)
    kit.cyl("lidar_collar", head, (0, y, 1.4335), (0, y, 1.4365), 0.0385, "aluminium", 32)
    kit.cyl("lidar_cap", head, (0, y, 1.436), (0, y, 1.4615), 0.050, "plastic", 8)
    kit.box("lidar_index", head, (0, y - 0.0462, 1.449), (0.020, 0.002, 0.010), "steel_dark", 0)


def arms(b):
    """Lift eyes and bolted truss arms beside the dash."""
    def side(s):
        c, r = (-1.359, 1.288), 0.063
        def edge(a):
            # round eye that runs down into a rectangular foot
            if math.sin(a) >= -0.05:
                return r
            dy, dz = abs(math.cos(a)), -math.sin(a)
            return min(0.066 / max(dy, 1e-6), 0.135 / dz)
        b.holed(edge, c, 0.043, s * 0.541, s * 0.576, "plastic", 40)
        kit.revolve(_n("eye"), b.p, (s * 0.5585, *c), (1, 0, 0), [(-0.022, 0.044), (-0.022, 0.058), (0.022, 0.058), (0.022, 0.044)], "plastic", 32)
        for y, z in ((-1.408, 1.215), (-1.310, 1.215), (-1.408, 1.165), (-1.310, 1.165)):
            for q in (0.576, 0.541):
                b.bolt((s * q, y, z), (s if q > .56 else -s, 0, 0), 0.010, 0.007, "steel")
        b.box((s * 0.515, -1.345, 1.185), (0.055, 0.10, 0.085), "plastic", 0.012)
        b.cyl((s * 0.576, -1.355, 1.190), (s * 0.602, -1.355, 1.190), 0.026, "plastic", 16)
        b.cyl((s * 0.602, -1.355, 1.190), (s * 0.604, -1.355, 1.190), 0.012, "steel", 10)
        prof = [(-1.300, 1.165), (-1.300, 1.250), (-1.230, 1.272), (-0.963, 1.272), (-0.770, 1.054), (-0.890, 1.050), (-1.030, 1.187),
                (-1.215, 1.200), (-1.245, 1.165)]
        for x in (0.572, 0.614):
            b.ext([(s * x, y, z) for y, z in prof], (s * 0.008, 0, 0), "plastic", 0.002)
            for y, z in ((-1.18, 1.236), (-1.09, 1.236), (-0.995, 1.234), (-0.930, 1.165), (-0.870, 1.095)):
                b.cyl((s * (x - 0.0006), y, z), (s * (x + 0.0086), y, z), 0.017, "rubber", 14)
        for y, z in ((-1.135, 1.236), (-1.04, 1.236), (-0.955, 1.215), (-0.90, 1.130), (-0.83, 1.070)):
            b.cyl((s * 0.572, y, z), (s * 0.622, y, z), 0.011, "plastic", 10)
        for y, z in ((-1.275, 1.215), (-1.275, 1.180)):
            b.bolt((s * 0.622, y, z), (s, 0, 0), 0.010, 0.007, "steel")
        b.cyl((s * 0.597, -0.800, 1.072), (s * 0.597, -0.735, 1.072), 0.008, "steel", 10)
        b.box((s * 0.597, -0.775, 1.053), (0.075, 0.09, 0.012), "plastic")
    _sym(side)


def deck(b):
    zt, zr = 1.060, 1.077
    olive = "paint_olive_dark"
    hw = lambda y: 0.640 + (y + 0.82) * (0.722 - 0.640) / 1.60

    def outline(s, y0, y1):
        return [(s * 0.002, y0), (s * (hw(y0)), y0), (s * hw(y1), y1), (s * 0.002, y1)]
    for s in (1, -1):
        f = [(s * 0.002, -0.822), (s * 0.592, -0.822), (s * 0.592, -0.755), (s * 0.634, -0.755), (s * hw(-0.07), -0.070), (s * 0.002, -0.070)]
        # convex pieces only: long concave n-gons triangulate badly
        r = [(s * 0.002, -0.066), (s * hw(-0.066), -0.066), (s * 0.724, 0.785), (s * 0.002, 0.785)]
        r1 = [(s * 0.002, 0.785), (s * 0.632, 0.785), (s * 0.632, 0.838), (s * 0.002, 0.838)]
        r2 = [(s * 0.165, 0.838), (s * 0.632, 0.838), (s * 0.632, 0.900), (s * 0.230, 0.900)]
        b.box((s * 0.672, 0.845, 1.030), (0.10, 0.13, 0.012), "plastic", 0)
        for o in (f, r, r1, r2):
            b.ext([(x, y, zt) for x, y in o], (0, 0, -0.012), bevel=0)
        # rubber seal between deck and door skins
        b.ext([(s * 0.635, -0.80, 1.050), (s * 0.668, -0.80, 1.050), (s * 0.735, 0.785, 1.050), (s * 0.700, 0.785, 1.050)], (0, 0, -0.012), "rubber", 0)
        # rear deck half
        for o in ([(0, 0.843), (0.160, 0.843), (0.226, 0.905), (0, 0.905)], [(0, 0.905), (0.632, 0.905), (0.632, 1.600), (0, 1.600)],
                  [(0, 1.600), (0.728, 1.600), (0.728, 2.185), (0, 2.185)]):
            b.ext([(s * x, y, zr) for x, y in o], (0, 0, -0.012), bevel=0)
        b.ext([(s * 0.60, 0.92, 1.064), (s * 0.63, 0.92, 1.064), (s * 0.63, 1.60, 1.064), (s * 0.60, 1.60, 1.064)], (0, 0, -0.03), olive, 0)
        b.box((s * 0.690, 1.86, 1.055), (0.07, 0.52, 0.024), olive)
    b.box((0, -0.0, 1.036), (1.24, 1.55, 0.020), "plastic", 0)
    b.box((0, 1.52, 1.040), (1.22, 1.28, 0.030), "plastic", 0)

    # L-track inserts: (x, y, length, along) read off the overhead frame
    def track(x, y, n, along):
        z = zt if y < 0.84 else zr
        size = (0.030, n) if along == "y" else (n, 0.030)
        b.box((x, y, z + 0.0005), (size[0] + 0.006, size[1] + 0.006, 0.002), "rubber", 0)
        b.box((x, y, z + 0.0015), (size[0], size[1], 0.003), "aluminium", 0)
        cnt = max(3, round(n / 0.0508))
        for i in range(cnt):
            t = -n / 2 + n * (i + 0.5) / cnt
            c = (x + (t if along == "x" else 0), y + (t if along == "y" else 0))
            b.cyl((*c, z + 0.002), (*c, z + 0.0045), 0.0085, "rubber", 8)
    for s in (1, -1):
        track(s * 0.553, -0.44, 0.250, "y")
        track(s * 0.595, 0.215, 0.150, "y")
        track(s * 0.600, 0.680, 0.150, "y")
        track(s * 0.590, 1.225, 0.265, "y")
        track(s * 0.605, 2.000, 0.265, "y")
        track(s * 0.130, -0.435, 0.150, "x")
        track(s * 0.130, 0.370, 0.150, "x")
    track(0, -0.595, 0.150, "y")
    track(0, -0.275, 0.150, "y")
    track(0, 0.215, 0.150, "y")
    track(0, 0.535, 0.150, "y")
    track(-0.440, -0.078, 0.150, "x")
    track(0, -0.075, 0.155, "x")
    track(0, 0.735, 0.262, "x")
    track(0, 0.872, 0.262, "x")
    track(0, 2.150, 0.262, "x")
    # threaded inserts and screws
    for y in (-0.715, -0.440, -0.162, 0.006, 0.370, 0.735):
        for x in (-0.460, -0.155, 0.155, 0.460):
            if y == 0.370 and abs(x) < 0.2 or y == -0.44 and abs(x) < 0.2:
                continue
            b.cyl((x, y, zt), (x, y, zt + 0.0015), 0.014, "rubber", 12)
            b.cyl((x, y, zt + 0.001), (x, y, zt + 0.002), 0.007, "steel_dark", 8)
    for y in (-0.715, -0.435, -0.165, 0.012, 0.372, 0.735):
        for x in (-0.275, 0.275):
            b.bolt((x, y, zt), (0, 0, 1), 0.007, 0.004)
    for y, z in ((-0.63, zt), (-0.17, zt), (0.04, zt), (0.50, zt), (0.81, zt)):
        for s in (1, -1):
            b.bolt((s * 0.565, y, z), (0, 0, 1), 0.007, 0.004)
    for s in (1, -1):
        for y in (-0.52, -0.26, 0.09, 0.30, 0.51):
            b.bolt((s * (hw(y) - 0.030), y, zt), (0, 0, 1), 0.007, 0.004)
        for y in (0.93, 1.45, 1.66, 2.10):
            b.bolt((s * 0.59, y, zr), (0, 0, 1), 0.007, 0.004)
        for y in (1.23, 1.65, 1.85, 2.05):
            b.bolt((s * 0.24, y, zr), (0, 0, 1), 0.007, 0.004)
    # access covers and slots on the rear deck (slots are on the left half only)
    for x, y, sx, sy in ((0.205, 1.355, 0.17, 0.18), (-0.180, 1.470, 0.175, 0.19), (-0.440, 1.960, 0.19, 0.19)):
        x = -x
        b.box((x, y, zr + 0.0005), (sx, sy, 0.0015), olive, 0)
        b.box((x, y, zr + 0.001), (sx - 0.006, sy - 0.006, 0.0018), None, 0)
        for dy in (-0.08, 0.08):
            b.bolt((x - 0.07, y + dy, zr + 0.001), (0, 0, 1), 0.006, 0.003)
    for i in range(4):
        y = 1.090 + i * 0.222
        for x, sx, sy in ((0.272, 0.095, 0.026), (0.488, 0.095, 0.026), (0.380, 0.026, 0.088)):
            if i == 2 and x == 0.272:
                continue            # hidden by an access cover on the vehicle
            r_, h = min(sx, sy) / 2, (max(sx, sy) - min(sx, sy)) / 2
            pts = [(r_ * math.cos(a) + (h if math.cos(a) > 0 else -h), r_ * math.sin(a)) for a in (math.pi * (j + 0.5) / 6 for j in range(12))]
            b.ext([(x + (p if sx > sy else q), y + (q if sx > sy else p), zr + 0.0012) for p, q in pts], (0, 0, -0.002), "rubber", 0)


def hoop(b):
    k = "plastic"
    # left: marker post, bent hoop, louvred box
    b.cyl((0.710, 0.878, 1.120), (0.710, 0.880, 1.508), 0.0265, None, 18)
    b.cyl((0.710, 0.880, 1.508), (0.710, 0.880, 1.514), 0.0275, "plastic", 18)
    b.cyl((0.710, 0.880, 1.514), (0.710, 0.880, 1.528), 0.0255, "steel", 18)
    b.tube([(0.710, 0.885, 1.435), (0.714, 0.925, 1.458), (0.720, 0.986, 1.464), (0.725, 1.055, 1.440), (0.727, 1.108, 1.385), (0.727, 1.150, 1.282),
            (0.727, 1.186, 1.155), (0.727, 1.205, 1.060)], 0.024, None, 14, 0.05)
    box = [(0.722, 0.972, 1.080), (0.722, 1.168, 1.080), (0.700, 1.110, 1.285), (0.700, 1.000, 1.285)]
    b.ext(box, (-0.105, 0, 0), None, 0.004)
    A, B, C, D = (Vector(p) for p in box)
    for i in range(7):
        v = 0.07 + i * 0.128
        l, r = A.lerp(D, v), B.lerp(C, v)
        p0, p1 = l.lerp(r, 0.15), l.lerp(r, 0.80)
        q0, q1 = l.lerp(r, 0.15) + Vector((0, 0, 0.018)), l.lerp(r, 0.80) + Vector((0, 0, 0.018))
        o = Vector((0.011, 0, 0))
        kit.mesh(_n("louvre"), b.p, [p0, p1, q1, q0, p0 + o, p1 + o], [(0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)], b.paint)
        b.box(((p0 + p1) / 2 + Vector((0.004, 0, -0.004))), (0.010, (p1 - p0).length, 0.005), "rubber", 0)
    for u, v in ((0.07, 0.06), (0.93, 0.06), (0.10, 0.93), (0.90, 0.93)):
        b.bolt(A.lerp(B, u).lerp(D.lerp(C, u), v), (1, 0, 0), 0.007)

    # right: folded antenna or beacon bracket in the same station
    b.ext([(-0.665, y, z) for y, z in ((0.985, 1.075), (1.125, 1.075), (1.075, 1.275), (1.055, 1.300), (1.020, 1.300), (1.005, 1.275))], (-0.022, 0, 0), k, 0.004)
    b.box((-0.700, 1.055, 1.180), (0.050, 0.085, 0.120), "plastic", 0.008)
    b.cyl((-0.655, 1.040, 1.270), (-0.735, 1.040, 1.270), 0.013, "steel", 10)
    b.box((-0.645, 1.05, 1.13), (0.03, 0.10, 0.10), "plastic", 0.006)

    def side(s):
        # over-centre bracket ahead of the hoop
        for x in (0.672, 0.722):
            b.ext([(s * x, y, z) for y, z in ((0.755, 1.056), (0.845, 1.150), (0.860, 1.160), (0.935, 1.150), (0.945, 1.080), (0.880, 1.080), (0.850, 1.108),
                                             (0.815, 1.066))], (s * 0.007, 0, 0), k, 0.002)
        b.box((s * 0.700, 0.915, 1.112), (0.045, 0.045, 0.060), "plastic")
        for z in (1.135, 1.110):
            b.bolt((s * 0.729, 0.920, z), (s, 0, 0), 0.011, 0.008, "steel")
        # rear lift eye with cast foot running into the rail
        cy, cz = 1.279, 1.230
        def edge(a):
            c, z = math.cos(a), math.sin(a)
            if z > -0.35:
                return 0.057
            return min(0.057 / max(abs(c), 1e-6), 0.120 / -z) if c > 0 else 0.057
        b.holed(edge, (cy, cz), 0.038, s * 0.690, s * 0.730, k, 36)
        kit.revolve(_n("eye"), b.p, (s * 0.710, cy, cz), (1, 0, 0), [(-0.026, 0.038), (-0.026, 0.052), (0.026, 0.052), (0.026, 0.038)], k, 28)
        b.ext([(s * 0.700, y, z) for y, z in ((1.300, 1.190), (1.345, 1.205), (1.425, 1.130), (1.395, 1.080), (1.320, 1.130))], (s * 0.020, 0, 0), k, 0.004)
        b.ext([(s * 0.695, y, z) for y, z in ((1.185, 1.105), (1.185, 1.195), (1.225, 1.190), (1.300, 1.150), (1.330, 1.120), (1.240, 1.080))], (s * 0.030, 0, 0), k, 0.004)
        b.box((s * 0.716, 1.205, 1.165), (0.045, 0.035, 0.055), "plastic")
        # tie ring
        b.cyl((s * 0.725, 1.240, 1.150), (s * 0.765, 1.240, 1.150), 0.010, k, 10)
        b.ring((s * 0.748, 1.250, 1.110), (1, 0.25 * s, 0), 0.038, 0.040, 0.007, k, 24)
        # upper rail
        b.tube([(s * 0.710, 1.325, 1.165), (s * 0.708, 1.415, 1.100), (s * 0.700, 1.550, 1.030), (s * 0.700, 2.165, 1.030)], 0.026, k, 14, 0.08)
        b.tube([(s * 0.690, 1.330, 1.140), (s * 0.60, 1.345, 1.04), (s * 0.45, 1.355, 0.95)], 0.024, k)
    _sym(side)


def tail(b):
    k = "plastic"
    y = 2.200
    # tailgate plate with slanted centre notch
    top, lo, mid = 1.062, 0.897, 0.950
    b.ext([(x, y, z) for x, z in ((-0.755, top), (0.755, top), (0.755, lo), (0.372, lo), (0.325, mid), (-0.325, mid), (-0.372, lo), (-0.755, lo))],
          (0, -0.010, 0), None, 0.002)
    b.box((0, 2.186, 1.068), (1.45, 0.034, 0.012))
    b.ext([(x, 2.185, z) for x, z in ((-0.36, 1.05), (0.36, 1.05), (0.36, 0.80), (-0.36, 0.80))], (0, -0.008, 0), "plastic", 0)

    def side(s):
        m = lambda *q: [_m(p, s) for p in q]
        # lamps
        b.box((s * 0.577, y + 0.002, 0.945), (0.236, 0.008, 0.022), "plastic")
        for i in range(12):
            b.box((s * (0.470 + i * 0.0195), y + 0.007, 0.945), (0.013, 0.006, 0.010), "lamp_white" if i in (0, 11) else "lamp_red", 0)
        # slots, square sockets, pairs of cap screws
        for x in (0.155, 0.200):
            b.ext(m((x - 0.010, y + 0.0015, 0.966), (x, y + 0.0015, 0.963), (x + 0.016, y + 0.0015, 1.004), (x + 0.004, y + 0.0015, 1.006)), (0, -0.004, 0), "rubber", 0)
        b.box((s * 0.055, y + 0.008, 0.990), (0.040, 0.020, 0.040), k)
        b.box((s * 0.055, y + 0.017, 0.990), (0.028, 0.004, 0.028), "rubber", 0)
        for x, z in ((0.115, 1.043), (0.141, 1.043), (0.330, 1.048), (0.400, 1.048)):
            b.bolt((s * x, y, z), (0, 1, 0), 0.010, 0.007, "steel")
        for x, z in ((0.500, 1.035), (0.235, 1.035), (0.250, 0.968)):
            b.bolt((s * x, y, z), (0, 1, 0), 0.007)
        b.box((s * 0.365, y + 0.001, 1.065), (0.12, 0.006, 0.010), "rubber", 0)
        # corner post with bolted tab
        b.box((s * 0.737, 2.133, 1.100), (0.012, 0.068, 0.080), k)
        b.box((s * 0.700, 2.215, 1.045), (0.115, 0.014, 0.055), k)
        for z in (1.120, 1.085):
            b.cyl((s * 0.740, 2.133, z), (s * 0.7455, 2.133, z), 0.009, "steel", 12)
        b.box((s * 0.735, 2.165, 0.975), (0.012, 0.060, 0.150), k, 0.002)
        # tie shackle
        b.box((s * 0.672, 2.228, 1.050), (0.026, 0.022, 0.035), k)
        b.cyl((s * 0.640, 2.235, 1.050), (s * 0.704, 2.235, 1.050), 0.007, k, 10)
        b.ring((s * 0.672, 2.242, 0.978), (0, 1, 0), 0.047, 0.075, 0.0075, k, 24)
        # rear sensor pod cheeks
        b.ext(m((0.250, 2.205, 0.952), (0.250, 2.205, 0.792), (0.250, 2.120, 0.792), (0.250, 2.120, 0.952)), (-s * 0.005, 0, 0), bevel=0)
    _sym(side)
    # sensor pod: lidar window over a stereo unit
    b.box((0, 2.165, 0.952), (0.50, 0.09, 0.006))
    b.box((0, 2.165, 0.858), (0.50, 0.09, 0.006))
    b.box((0, 2.165, 0.792), (0.50, 0.09, 0.006))
    b.box((0, 2.170, 0.915), (0.320, 0.065, 0.060), "plastic", 0.004)
    b.box((0, 2.204, 0.918), (0.272, 0.004, 0.036), "glass_red", 0)
    b.box((0, 2.203, 0.884), (0.300, 0.004, 0.005), "steel", 0)
    b.box((0, 2.165, 0.826), (0.340, 0.060, 0.052), "plastic", 0.004)
    for x, w in ((-0.105, 0.075), (0.115, 0.045)):
        b.box((x, 2.198, 0.828), (w, 0.012, 0.030), "plastic")
        for q in ((-0.017, 0.017) if w > 0.05 else (0,)):
            b.cyl((x + q, 2.204, 0.828), (x + q, 2.2065, 0.828), 0.009, "glass", 12)
    for x in (-0.05, 0.05):
        b.box((x, 2.198, 0.826), (0.008, 0.014, 0.050), "plastic")
    b.box((0, 2.140, 0.872), (0.49, 0.010, 0.155))
    # bent rear bumper tube
    b.tube([(0.40, 1.98, 0.74), (0.465, 2.150, 0.762), (-0.465, 2.150, 0.762), (-0.40, 1.98, 0.74)], 0.027, k, 14, 0.09)
    # hitch frame: uprights, beam with socket, lower tie-down bar
    hy = 2.050
    for s in (1, -1):
        b.box((s * 0.215, hy, 0.490), (0.034, 0.012, 0.295), k)
        b.box((s * 0.215, hy - 0.03, 0.490), (0.006, 0.06, 0.295), k)
        for z in (0.625, 0.585, 0.550):
            b.bolt((s * 0.215, hy + 0.006, z), (0, 1, 0), 0.011, 0.008, "steel")
        b.box((s * 0.125, hy + 0.007, 0.515), (0.095, 0.004, 0.028), "rubber", 0)
        b.ring((s * 0.155, hy + 0.022, 0.352), (0, 1, 0), 0.040, 0.042, 0.005, "steel_dark", 24)
        b.box((s * 0.155, hy + 0.012, 0.394), (0.022, 0.022, 0.022), k)
    b.box((0, hy, 0.515), (0.41, 0.012, 0.066), k)
    b.box((0, hy, 0.440), (0.12, 0.012, 0.095), k)
    b.box((0, hy, 0.378), (0.41, 0.012, 0.042), k)
    b.box((0, hy + 0.006, 0.515), (0.066, 0.05, 0.066), k)
    b.box((0, hy + 0.031, 0.515), (0.050, 0.004, 0.050), "rubber", 0)
    b.cyl((-0.34, hy - 0.012, 0.600), (0.34, hy - 0.012, 0.600), 0.011, k, 10)
    b.box((0, hy - 0.012, 0.600), (0.026, 0.026, 0.026), "aluminium")


def build(ctx):
    b = Body(ctx)
    hull(b)
    underframe(b)
    cage(b)
    nose(b)
    sensor_bar(b, ctx)
    arms(b)
    deck(b)
    hoop(b)
    tail(b)
