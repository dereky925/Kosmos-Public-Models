"""Eight trailing gantries: segment cars 1-3, pumps 4, HV cabinets 5-7, reels and fan 8.

Each car is built in local coordinates (x, t, z), t = metres behind its own hinge. +X carries the cabinets and the main walkway.
Cross-section (all z about the tunnel axis): sills z -0.42..-0.10, walkway -0.74, belt cross-members under z 0.80,
hoist rails 0.44..0.68, top rails 1.30..1.42. Outside |x| 1.09 the segment cars leave the segment corridor open.
"""
from kit import *

R = S["lining_ir"]
T0, T1 = 0.36, 9.74          # car body extents; the 0.62 m gap lets neighbours swing 12 degrees


# ---- mesh helpers -------------------------------------------------------------------------------------------
def boxes(name, par, items, mt, bevel=0.0):
    """Many boxes in one mesh. items: (center, size[, ry])."""
    v, f = [], []
    for it in items:
        c, s = Vector(it[0]), it[1]
        m = Matrix.Rotation(it[2], 3, "Y") if len(it) > 2 else Matrix.Identity(3)
        b = len(v)
        v += [c + m @ Vector((x * s[0] / 2, y * s[1] / 2, z * s[2] / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f += [tuple(b + k for k in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    return mesh(name, par, v, f, mt, bevel=bevel)


def bars(name, par, items, w, h, mt):
    """Many rectangular bars p0->p1 in one mesh; h along Z where possible."""
    v, f = [], []
    for p0, p1 in items:
        p0, p1 = Vector(p0), Vector(p1)
        a, b = kit_frame(p1 - p0)
        k = len(v)
        v += [p + a * i * w / 2 + b * j * h / 2 for p in (p0, p1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f += [(k, k + 1, k + 2, k + 3), (k + 4, k + 5, k + 6, k + 7)] + [(k + i, k + (i + 1) % 4, k + (i + 1) % 4 + 4, k + i + 4) for i in range(4)]
    return mesh(name, par, v, f, mt)


def kit_frame(d):
    d = d.normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    return u, d.cross(u).normalized()


def cyls(name, par, items, mt, seg=8):
    """Many capped cylinders (p0, p1, r) in one mesh."""
    v, f = [], []
    for p0, p1, r in items:
        p0, p1 = Vector(p0), Vector(p1)
        u, w = kit_frame(p1 - p0)
        b = len(v)
        v += [p + (u * math.cos(a) + w * math.sin(a)) * r for p in (p0, p1) for a in (2 * math.pi * i / seg for i in range(seg))]
        f += [(b + i, b + (i + 1) % seg, b + (i + 1) % seg + seg, b + i + seg) for i in range(seg)]
        f += [tuple(b + i for i in range(seg)), tuple(b + seg + i for i in range(seg))]
    return mesh(name, par, v, f, mt, smooth=True)


def sweeps(name, par, paths, r, mt, seg=7, n=10):
    """Smooth hoses through control points (Catmull-Rom), all in one mesh."""
    v, f = [], []
    for pts in paths:
        p = [Vector(q) for q in pts]
        p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
        path = []
        m = max(2, n // (len(p) - 3)) if len(p) > 4 else 1
        for i in range(1, len(p) - 2):
            for k in range(m):
                t = k / m
                a, b, c, d = p[i - 1:i + 3]
                path.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        path.append(p[-2])
        u, base = None, len(v)
        for i, q in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            u = kit_frame(d)[0] if u is None else (u - d * u.dot(d)).normalized()
            w = d.cross(u)
            v += [q + (u * math.cos(a) + w * math.sin(a)) * r for a in (2 * math.pi * j / seg for j in range(seg))]
        for i in range(len(path) - 1):
            f += [(base + i * seg + j, base + i * seg + (j + 1) % seg, base + (i + 1) * seg + (j + 1) % seg, base + (i + 1) * seg + j) for j in range(seg)]
        f += [tuple(base + j for j in range(seg)), tuple(base + (len(path) - 1) * seg + j for j in range(seg))]
    return mesh(name, par, v, f, mt, smooth=True)


def ext(name, par, poly, axis, a0, a1, mt, bevel=0.0):
    """Extrude a polygon: axis 'y' takes (x,z), 'z' takes (x,y)."""
    n = len(poly)
    v = [(p[0], a, p[1]) if axis == "y" else (p[0], p[1], a) for a in (a0, a1) for p in poly]
    f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh(name, par, v, f, mt, bevel=bevel)


def label(name, par, body, size, mt, p, u, up=(0, 0, 1)):
    """Flat text centred at p; u = reading direction. Normals are forced to face the reader."""
    p, u, up = Vector(p), Vector(u), Vector(up)
    o = text(name, par, body, size, mt, to_world=lambda a, b: p + u * a + up * b, align="CENTER")
    out = u.cross(up)
    for q in o.data.polygons:
        if q.normal.dot(out) < 0:
            q.flip()
    return o


# ---- shared car frame ---------------------------------------------------------------------------------------
class Car:
    def __init__(self, ctx, i):
        self.i, self.g = i, ctx.gantries[i]
        self.Y = S["y_gantry"] + i * S["gantry_pitch"]
        self.pre = f"G{i + 1:02d}"
        self.seg = i < 3
        self.xs = 1.24 if self.seg else 1.00
        self.phi = 54 if self.seg else 50
        self.n = 0

    def nm(self, s="m"):
        self.n += 1
        return f"{self.pre}_{s}{self.n}"

    def p(self, x, t, z):
        return (x, self.Y + t, z)

    def box(self, c, s, mt, bevel=0.006, rot=(0, 0, 0), par=None):
        return box(self.nm(), par or self.g, self.p(*c), s, mt, bevel, rot)

    def boxes(self, items, mt, bevel=0.0, par=None):
        return boxes(self.nm(), par or self.g, [(self.p(*it[0]), *it[1:]) for it in items], mt, bevel)

    def cyl(self, a, b, r, mt, seg=16, r1=None, par=None):
        return cyl(self.nm(), par or self.g, self.p(*a), self.p(*b), r, mt, seg, r1)

    def cyls(self, items, mt, seg=8, par=None):
        return cyls(self.nm(), par or self.g, [(self.p(*a), self.p(*b), r) for a, b, r in items], mt, seg)

    def bars(self, items, w, h, mt, par=None):
        return bars(self.nm(), par or self.g, [(self.p(*a), self.p(*b)) for a, b in items], w, h, mt)

    def hoses(self, paths, r, mt, seg=7, n=10, par=None):
        return sweeps(self.nm(), par or self.g, [[self.p(*q) for q in pts] for pts in paths], r, mt, seg, n)

    def label(self, body, size, mt, p, u, par=None):
        return label(self.nm("t"), par or self.g, body, size, mt, self.p(*p), u)

    def rev(self, c, axis, prof, mt, seg=24, par=None):
        return revolve(self.nm(), par or self.g, self.p(*c), axis, prof, mt, seg)


def frame(c):
    xs = c.xs
    for sx in (-1, 1):
        x = sx * xs
        # sill: box beam, lip, and the separate lower flange with its dark gap
        c.box((x, 5.05, -0.26), (0.22, 8.72, 0.32), "white", 0.012)
        c.box((x, 5.05, -0.445), (0.24, 8.60, 0.026), "white", 0)
        c.boxes([((x, 0.95 + 0.82 * k, -0.426), (0.16, 0.05, 0.014)) for k in range(11)], "grey_light")
        c.box((x + sx * 0.113, 5.05, -0.115), (0.010, 8.60, 0.030), "white", 0)
        # end columns with the rounded cap boxes
        for t in (0.55, 9.55):
            c.box((x, t, -0.42), (0.27, 0.32, 0.60), "white", 0.012)
            c.box((x, t, -0.02), (0.36, 0.36, 0.25), "white", 0.035)
            c.box((x, t, 0.111), (0.16, 0.16, 0.016), "grey_light", 0.004)
            c.cyls([((x + sx * 0.178, t + a, -0.02 + b), (x + sx * 0.190, t + a, -0.02 + b), 0.013) for a in (-0.11, 0.11) for b in (-0.07, 0.07)], "steel_dark", 6)
        walkway(c, sx)
        # top rail: channel, inner tube, and the cable run between them
        c.box((sx * 0.98, 5.05, 1.36), (0.10, 9.30, 0.12), "white", 0.008)
        c.box((sx * 0.98 + sx * 0.052, 5.05, 1.36), (0.006, 9.30, 0.045), "grey", 0)
        c.box((sx * 0.86, 5.05, 1.385), (0.06, 9.30, 0.06), "white", 0)
        c.hoses([[(sx * (0.905 + 0.018 * k), T0 + 0.1, 1.425), (sx * (0.905 + 0.018 * k), 3.4, 1.432 - 0.004 * k), (sx * (0.905 + 0.018 * k), 6.7, 1.425), (sx * (0.905 + 0.018 * k), T1 - 0.1, 1.43)] for k in range(3)], 0.011, "hose", 5, 6)
        c.boxes([((sx * 0.93, 0.8 + 0.93 * k, 1.428), (0.09, 0.035, 0.036)) for k in range(10)], "grey_light")
    # tall fascia on the far side, as in the photo
    c.box((-1.045, 5.05, 1.33), (0.02, 9.38, 0.22), "white", 0)
    # roof ties above the belt
    c.boxes([((0, t, 1.455), (1.90, 0.10, 0.07)) for t in (0.62, 2.7, 4.8, 6.9, 9.48)], "white", 0.006)
    c.bars([((-0.86, a, 1.44), (0.86, b, 1.44)) for a, b in ((0.7, 2.6), (6.9, 4.8))], 0.05, 0.035, "white")
    # portals and belt cross-members (pads of belts 2-8 sit at z 0.80)
    for t in ((1.0, 9.2) if c.i == 0 else (1.0, 3.5, 6.0, 8.5, 9.2)):
        full = t in (1.0, 9.2)
        cab = 4 <= c.i <= 6 and t in (3.5, 6.0, 8.5)
        if c.i and t != 9.2:
            c.box((0, t, 0.74), (1.48, 0.12, 0.12), "white", 0.006)
        for sx in (-1, 1):
            if cab:
                if sx > 0 or t == 8.5:
                    c.box((sx * 0.64, t, 0.665), (0.14, 0.12, 0.05), "white", 0)
                if sx < 0:
                    c.box((-0.98, t, 0.24), (0.12, 0.12, 0.68), "white", 0.006)
                    c.box((-0.79, t, 0.62), (0.50, 0.12, 0.12), "white", 0.006)
                continue
            c.box((sx * (xs - 0.02), t, 0.27), (0.17, 0.16, 0.74), "white", 0.008)
            c.box((sx * (xs + 0.62) / 2, t, 0.575), (xs - 0.62 + 0.16, 0.14, 0.125), "white", 0.006)
            c.boxes([((sx * xs, t + s * 0.11, -0.092), (0.21, 0.05, 0.016)) for s in (-1, 1)], "white")
            c.bars([((sx * (xs - 0.10), t, 0.38), (sx * (xs - 0.24), t, 0.52))], 0.10, 0.02, "white")
            if full:
                c.box((sx * 0.64, t, 1.03), (0.15, 0.12, 0.80), "white", 0.006)
                c.box((sx * 0.82, t, 1.27), (0.40, 0.10, 0.06), "white", 0)
            elif c.i:
                c.box((sx * 0.64, t, 0.66), (0.15, 0.12, 0.05), "white", 0)
    for sx in (-1, 1):
        for k, t in enumerate((0.55, 9.55)):
            bogie(c, "FR"[k] + "RL"[sx > 0], sx, t)
    # number plate on the rear column
    c.box((xs + 0.186, 9.55, -0.20), (0.012, 0.20, 0.20), "decal_black", 0.004)
    c.label(str(c.i + 1), 0.19, "decal_white", (xs + 0.1935, 9.55, -0.265), (0, 1, 0))
    # lights: two under the +X sill, two on the top rail
    k = 0
    for x, t, z, L in ((xs + 0.02, 1.95, -0.478, 1.2), (xs + 0.02, 8.0, -0.478, 1.2), (1.0, 1.35, 1.275, 0.9), (1.0, 6.4, 1.275, 0.9)):
        k += 1
        c.box((x, t, z), (0.07, L + 0.06, 0.022), "grey_light", 0)
        c.box((x + 0.004, t, z - 0.018), (0.045, L, 0.022), "lamp_white", 0.004)
        marker(f"{c.pre}_light_{k:02d}", c.g, c.p(x, t, z - 0.04), "light")


def walkway(c, sx):
    """Aluminium scaffold planks on posts hung from the sill, end plates over the bogies."""
    x0, x1 = c.xs - 0.06 if c.seg else c.xs + 0.02, 1.555
    w = x1 - x0
    cuts = (1.02, 3.72, 6.38, 9.08)
    n = 6 if w > 0.45 else 5
    for a, b in zip(cuts, cuts[1:]):
        m, L = (a + b) / 2, b - a - 0.02
        c.box((sx * (x0 + x1) / 2, m, -0.788), (w - 0.02, L, 0.060), "steel_dark", 0)
        sw = (w - 0.03) / n
        c.boxes([((sx * (x0 + 0.015 + sw * (j + 0.5)), m, -0.752), (sw - 0.010, L, 0.022)) for j in range(n)], "grey_light")
        c.boxes([((sx * x, m, -0.790), (0.022, L, 0.090)) for x in (x0 + 0.004, x1 - 0.004)], "grey_light")
        c.boxes([((sx * (x1 + 0.0075), a + 0.12 + (L - 0.2) * j / 7, -0.79), (0.004, 0.05 if j % 3 == 1 else 0.022, 0.026)) for j in range(8)], "decal_black")
        c.boxes([((sx * (x0 + x1) / 2, q, -0.742), (w, 0.07, 0.006)) for q in (a + 0.045, b - 0.045)], "white_dirty")
    c.boxes([((sx * (x0 + 0.014), 1.12 + 0.98 * k, -0.60), (0.014, 0.055, 0.34)) for k in range(9)], "white")
    c.boxes([((sx * (x0 + x1) / 2, 1.12 + 1.96 * k, -0.838), (w - 0.08, 0.05, 0.036)) for k in range(5)], "white")
    for t, s in ((0.55, 1), (9.55, -1)):
        q = [(c.xs - 0.10, -0.19), (1.42, -0.19), (1.56, 0.06), (1.56, 0.50), (c.xs - 0.10, 0.50)]
        ext(c.nm(), c.g, [(sx * a, c.Y + t + s * b) for a, b in q], "z", -0.735, -0.722, "white", 0.0)
        ext(c.nm(), c.g, [(sx * a, c.Y + t + s * b) for a, b in ((c.xs + 0.14, -0.19), (c.xs + 0.17, -0.19), (c.xs + 0.17, 0.2), (c.xs + 0.14, 0.2))], "z", -0.722, -0.60, "white")


def bogie(c, tag, sx, tc):
    ph = math.radians(c.phi) * sx
    s_, c_ = math.sin(ph), math.cos(ph)
    P = lambda u, t, h: c.p(s_ * (R - h) + c_ * u, tc + t, -c_ * (R - h) + s_ * u)
    ob = lambda par, it, mt, bv=0.0: boxes(c.nm(), par, [(P(*a), s, -ph) for a, s in it], mt, bv)
    # fixed: gusset from the column, clevis, pivot pin, angled shrouds
    b0, b1 = P(-0.10, 0, 0.35), P(0.10, 0, 0.35)
    ext(c.nm(), c.g, [(sx * (c.xs - 0.13), -0.70), (sx * (c.xs + 0.13), -0.70), (b1[0], b1[2]), (b0[0], b0[2])], "y", c.Y + tc - 0.13, c.Y + tc + 0.13, "white", 0.006)
    ob(c.g, [((0, 0, 0.338), (0.23, 0.42, 0.036))], "white", 0.008)
    ob(c.g, [((u, 0, 0.245), (0.018, 0.17, 0.17)) for u in (-0.103, 0.103)], "white", 0.004)
    cyls(c.nm(), c.g, [(P(-0.118, 0, 0.21), P(0.118, 0, 0.21), 0.030)], "steel", 12)
    # shroud: thick outboard cheek with its dark opening, top and end plates
    ob(c.g, [((0, 0, 0.352), (0.29, 0.67, 0.014)), ((0.138, 0, 0.245), (0.016, 0.67, 0.21)), ((-0.138, 0, 0.275), (0.012, 0.67, 0.15))]
       + [((0, t, 0.275), (0.28, 0.014, 0.15)) for t in (-0.331, 0.331)], "white")
    ob(c.g, [((0.1475, t, 0.235), (0.004, 0.17, 0.11)) for t in (-0.17, 0.17)], "decal_black")
    ob(c.g, [((0.149, 0, 0.245), (0.010, 0.10, 0.20))], "white_dirty")
    # swinging bogie frame
    ax = (c_, s_, 0)
    j = joint(f"{c.pre}_bogie_{tag}_swing", c.g, P(0, 0, 0.21), "revolute", ax, -3, 3, "suspension", speed=5)
    for u in (-0.078, 0.078):
        prof = [(-0.33, 0.075), (-0.33, 0.17), (-0.24, 0.275), (0.24, 0.275), (0.33, 0.17), (0.33, 0.075), (0.24, 0.045), (0.12, 0.045), (0.07, 0.10), (-0.07, 0.10), (-0.12, 0.045), (-0.24, 0.045)]
        v = [P(u + d, a, h) for d in (-0.009, 0.009) for a, h in prof]
        m = len(prof)
        mesh(c.nm(), j, v, [tuple(range(m)), tuple(range(m, 2 * m))] + [(k, (k + 1) % m, (k + 1) % m + m, k + m) for k in range(m)], "white_dirty")
    ob(j, [((0, 0, 0.268), (0.15, 0.46, 0.016)), ((0, -0.325, 0.125), (0.15, 0.014, 0.09)), ((0, 0.325, 0.125), (0.15, 0.014, 0.09))], "white")
    cyls(c.nm(), j, [(P(u, t, 0.10), P(u * 1.13, t, 0.10), 0.034) for u in (-0.088, 0.088) for t in (-0.17, 0.17)], "steel_dark", 8)
    ob(j, [((0.0895, t, 0.19), (0.004, 0.13, 0.05)) for t in (-0.17, 0.17)], "decal_black")
    # wheels: axle in the cross-section plane along the wall tangent; crowned tread touches r = 1.83
    drv = f"{c.pre}_wheel_FL1_spin"
    for k, t in enumerate((-0.17, 0.17)):
        nm = f"{c.pre}_wheel_{tag}{k + 1}_spin"
        w = joint(nm, j, P(0, t, 0.10), "continuous", ax, role="wheel", **({} if nm == drv else dict(mimic=drv)), speed=120)
        if nm == drv:
            w["radius_m"] = 0.10
        d = (c_, 0, s_)
        revolve(c.nm(), w, P(0, t, 0.10), d, [(-0.045, 0.072), (-0.045, 0.092), (-0.030, 0.0985), (0, 0.10), (0.030, 0.0985), (0.045, 0.092), (0.045, 0.072)], "rubber", 28)
        revolve(c.nm(), w, P(0, t, 0.10), d, [(-0.040, 0.02), (-0.040, 0.0725), (0.040, 0.0725), (0.040, 0.02)], "yellow", 18)
        cyls(c.nm(), w, [(P(q * 0.040, t + 0.048 * math.cos(a), 0.10 + 0.048 * math.sin(a)), P(q * 0.049, t + 0.048 * math.cos(a), 0.10 + 0.048 * math.sin(a)), 0.008) for q in (-1, 1) for a in (0, 2.09, 4.19)], "steel_dark", 6)


# ---- links across the hinges --------------------------------------------------------------------------------
def aim_hoses(name, ga, a, gb, b, offs, rise, r, mt, sleeve="steel"):
    """Slack hoses across a hinge: two halves that aim at each other and telescope where they overlap at the apex.
    a and b must share z and x, so the loop shape is the same seen from both ends."""
    a, b = Vector(a), Vector(b)
    n, L = (b - a).normalized(), (b - a).length
    na = node(name + "_a", ga, a, joint="aim", target=name + "_b", rest_dir=b2g(n), role="hose")
    nb = node(name + "_b", gb, b, joint="aim", target=name + "_a", rest_dir=b2g(-n), role="hose")
    up = Vector((0, 0, rise))
    for nd, o, d, k in ((na, a, n, 1.0), (nb, b, -n, 0.93)):
        paths = []
        for q, (ox, oz, rs) in enumerate(offs):
            e = Vector((ox, 0, oz))
            u = up * rs
            paths.append([o + e - d * 0.05, o + e + d * L * 0.06 + u * 0.10, o + e + d * L * 0.17 + u * 0.62, o + e + d * L * 0.31 + u * 0.98, o + e + d * L * 0.42 + u, o + e + d * (L / 2 + 0.17) + u])
        sweeps(name + "_h", nd, paths, r * k, mt, 8, 12)
        if k == 1.0:
            cyls(name + "_s", nd, [(p[-1] - d * 0.07, p[-1] + d * 0.012, r * 1.3) for p in paths], sleeve, 8)
    return na, nb


def links(cars):
    for a, b in zip(cars, cars[1:]):
        k = f"{b.i + 1:02d}"
        if b.i <= 3:                                           # segment cars: two side cylinders, corridor stays open
            for sx, s in ((1, "L"), (-1, "R")):
                pa, pb = a.p(sx * 1.13, 9.26, 0.02), b.p(sx * (1.13 if b.seg else 0.98), 0.86, 0.02)
                ram(f"Drawbar_{k}_{s}", a.g, pa, b.g, pb, 0.042, stroke=0.62)
                for c, x, t in ((a, 1.13, 9.26), (b, 1.13 if b.seg else 0.98, 0.86)):
                    c.boxes([((sx * x + q * 0.055, t, -0.045), (0.016, 0.12, 0.17)) for q in (-1, 1)], "white")
                    c.cyls([((sx * x - 0.07, t, 0.02), (sx * x + 0.07, t, 0.02), 0.018)], "steel_dark", 10)
            x1 = -1.32
        else:                                                  # central drawbar between the end beams
            ram(f"Drawbar_{k}", a.g, a.p(0, 9.66, -0.02), b.g, b.p(0, 0.44, -0.02), 0.060, stroke=0.45)
            for c, t in ((a, 9.67), (b, 0.43)):
                c.boxes([((q * 0.085, t, -0.02), (0.03, 0.16, 0.18)) for q in (-1, 1)], "white", 0.004)
                c.cyls([((-0.12, t, -0.02), (0.12, t, -0.02), 0.028)], "steel_dark", 12)
            x1 = 0.62
        # power cables, arched over the gap from tray to tray
        off = [(-0.13 + 0.065 * q, 0, 1 - 0.09 * (q % 3)) for q in range(5)]
        aim_hoses(f"Cables_{k}", a.g, a.p(x1, 9.40, 0.16), b.g, b.p(x1, 0.70, 0.16), off, 0.30, 0.023, "hose")
        for c, t, s in ((a, 9.34, 1), (b, 0.76, -1)):
            c.box((x1, t, 0.13), (0.36, 0.09, 0.14), "grey_light", 0.008)
            c.cyls([((x1 + o[0], t + s * 0.045, 0.16), (x1 + o[0], t + s * 0.085, 0.16), 0.030) for o in off], "steel", 8)
            if x1 < 0:
                c.box((x1 + 0.05, t, 0.03), (0.30, 0.12, 0.05), "white", 0)
            else:
                c.box((x1, t, 0.02), (0.30, 0.08, 0.10), "white", 0)
        # service hoses joining the pipe rack on the right side
        xp = pipe_x(a, b)
        off = [(0, 0.24 * q, 0.8 + 0.1 * q) for q in range(3)]
        aim_hoses(f"Pipes_{k}", a.g, a.p(xp, 9.42, -0.30), b.g, b.p(xp, 0.68, -0.30), off, -0.13, 0.030, "hose_red" if b.i % 2 else "hose")


def pipe_x(a, b=None):
    return -1.50


def pipe_rack(c):
    x = pipe_x(c)
    mts = ("steel", "rust", "white_dirty")
    for q, mt in enumerate(mts):
        z = -0.30 + 0.24 * q
        c.cyls([((x, 0.74, z), (x, 9.36, z), 0.034)], mt, 12)
        c.cyls([((x, t, z), (x, t + d, z), 0.050) for t, d in ((0.66, 0.09), (3.55, 0.07), (6.45, 0.07), (9.35, 0.09))], "steel_dark" if q != 1 else "red", 12)
    for t in (1.5, 3.3, 5.05, 6.8, 8.6):
        c.boxes([((x + 0.055, t, -0.06), (0.03, 0.05, 0.64)), ((-(c.xs + 0.11 - x) / 2, t, -0.36), (abs(x) - c.xs - 0.06, 0.05, 0.05))], "white")
        c.boxes([((x, t, -0.30 + 0.24 * q + 0.036), (0.085, 0.03, 0.010)) for q in range(3)], "steel_dark")


# ---- cabinets -----------------------------------------------------------------------------------------------
def face_boxes(c, s, xf, items, mt, bevel=0.0, par=None):
    """items: (t, z, w, h, depth, sink) thin boxes on the side face x = s*xf."""
    return c.boxes([((s * (xf + d / 2 - k), t, z), (d, w, h)) for t, z, w, h, d, k in items], mt, bevel, par)


def knobs(c, s, xf, pts, r, d, mt, seg=8, par=None):
    return c.cyls([((s * (xf - 0.002), t, z), (s * (xf + d), t, z), r) for t, z in pts], mt, seg, par)


def tri_sign(c, s, xf, t, z, h):
    v = [c.p(s * (xf + d), t + a * h * 0.58, z + b * h) for d in (0.0, 0.004) for a, b in ((-1, 0), (1, 0), (0, 1))]
    mesh(c.nm(), c.g, v, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "yellow")
    e = [((s * (xf + 0.004), t + a0 * h * 0.58, z + b0 * h), (s * (xf + 0.004), t + a1 * h * 0.58, z + b1 * h)) for a0, b0, a1, b1 in ((-1, 0, 1, 0), (1, 0, 0, 1), (0, 1, -1, 0))]
    c.bars(e, h * 0.09, 0.006, "decal_black")
    c.boxes([((s * (xf + 0.005), t, z + h * 0.42), (0.004, h * 0.09, h * 0.34)), ((s * (xf + 0.005), t, z + h * 0.17), (0.004, h * 0.09, h * 0.08))], "decal_black")


def danger(c, s, xf, t, z, big=True):
    if big:
        c.label("DANGER", 0.075, "decal_black", (s * (xf + 0.0022), t, z + 0.075), (0, s, 0))
        c.label("13,200 VOLTS", 0.062, "decal_black", (s * (xf + 0.0022), t, z), (0, s, 0))
    else:
        face_boxes(c, s, xf, [(t, z + 0.06, 0.16, 0.055, 0.003, 0)], "decal_red")
    face_boxes(c, s, xf, [(t, z - 0.042, 0.11, 0.045, 0.003, 0)], "yellow")
    tri_sign(c, s, xf, t, z - 0.175, 0.10)


def panel(c, s, xf, a, b, z0, z1, windows=True, big=True):
    """Bolted cover with two viewing windows and the high-voltage warning."""
    m, zm = (a + b) / 2, (z0 + z1) / 2
    face_boxes(c, s, xf, [(m, zm, b - a, z1 - z0, 0.016, 0)], "white", 0.004)
    face_boxes(c, s, xf, [(m, z1 + 0.012, b - a, 0.010, 0.022, 0)], "grey")
    xo = xf + 0.016
    knobs(c, s, xo, [(t, z) for t in (a + 0.05, m - 0.09, m + 0.09, b - 0.05) for z in (z0 + 0.045, z1 - 0.045)], 0.014, 0.006, "steel_dark", 6)
    if windows:
        for t in (m - 0.33, m + 0.33):
            face_boxes(c, s, xo, [(t, zm - 0.03, 0.20, 0.20, 0.008, 0)], "decal_white", 0.003)
            face_boxes(c, s, xo + 0.008, [(t, zm - 0.045, 0.125, 0.11, 0.003, 0)], "glass")
            knobs(c, s, xo + 0.008, [(t + i * 0.085, zm - 0.03 + j * 0.085) for i in (-1, 1) for j in (-1, 1)], 0.007, 0.003, "steel_dark", 6)
        danger(c, s, xo, m, zm + 0.02, big)


def louvre_door(c, s, xf, a, b, z0, z1, n=9, mt="white"):
    m, zm = (a + b) / 2, (z0 + z1) / 2
    face_boxes(c, s, xf, [(m, zm, b - a, z1 - z0, 0.018, 0)], mt, 0.004)
    xo = xf + 0.018
    lw = (b - a) - 0.16
    for zc in (z0 + (z1 - z0) * 0.27, z1 - (z1 - z0) * 0.24):
        face_boxes(c, s, xo, [(m, zc, lw, 0.21, 0.002, 0)], "decal_black")
        c.boxes([((s * (xo + 0.009), m, zc - 0.09 + 0.18 * k / (n - 3)), (0.020, lw, 0.007), s * 0.65) for k in range(n - 2)], mt)
    face_boxes(c, s, xo, [(b - 0.045, zm, 0.022, 0.12, 0.022, 0)], "steel_dark", 0.004)
    knobs(c, s, xo, [(a + 0.03, z) for z in (z0 + 0.08, z1 - 0.08)], 0.011, 0.012, "steel", 6)


def control(c, s, xf, a, b, z0, z1):
    """Recessed-looking control panel: frame, instrument plate, knob columns, two meters, amber readout."""
    m, zm, w, h = (a + b) / 2, (z0 + z1) / 2, b - a, z1 - z0
    face_boxes(c, s, xf, [(m, zm, w, h, 0.004, 0)], "grey")
    face_boxes(c, s, xf, [(m, z, w, 0.045, 0.030, 0) for z in (z0 + 0.0225, z1 - 0.0225)] + [(t, zm, 0.05, h, 0.030, 0) for t in (a + 0.025, b - 0.025)], "white", 0.004)
    face_boxes(c, s, xf + 0.004, [(a + w * 0.36, zm, w * 0.40, h - 0.13, 0.006, 0), (a + w * 0.74, zm, w * 0.28, h - 0.13, 0.006, 0)], "grey_light")
    xo = xf + 0.010
    n = 6
    zs = [z0 + 0.10 + (h - 0.20) * k / (n - 1) for k in range(n)]
    knobs(c, s, xo, [(a + w * 0.36, z) for z in zs[:4]] + [(a + w * 0.46, zs[5])], 0.017, 0.020, "decal_black", 8)
    knobs(c, s, xo, [(a + w * q, z) for q in (0.22, 0.51) for z in zs], 0.007, 0.007, "steel_dark", 6)
    knobs(c, s, xo, [(a + w * 0.30, zs[4])], 0.009, 0.007, "lamp_amber", 6)
    knobs(c, s, xo, [(a + w * 0.30, zs[5])], 0.009, 0.007, "lamp_green", 6)
    tm = a + w * 0.74
    face_boxes(c, s, xo, [(tm, z1 - 0.16 - 0.14 * k, 0.105, 0.105, 0.010, 0) for k in range(2)], "decal_black", 0.002)
    face_boxes(c, s, xo + 0.010, [(tm, z1 - 0.16 - 0.14 * k, 0.062, 0.062, 0.002, 0) for k in range(2)], "decal_white")
    face_boxes(c, s, xo, [(tm, z0 + 0.13, 0.08, 0.045, 0.008, 0)], "decal_black")
    face_boxes(c, s, xo + 0.008, [(tm, z0 + 0.13, 0.05, 0.022, 0.002, 0)], "lamp_amber")


CX0, CX1, CZ0, CZ1 = -0.30, 0.93, -0.085, 0.612


def cabinet(c, a, b, hole=None, mt="white"):
    """Long enclosure on the deck; hole=(t0,t1) leaves a real cavity behind a hinged door."""
    xm, w, h, zm = (CX0 + CX1) / 2, CX1 - CX0, CZ1 - CZ0, (CZ0 + CZ1) / 2
    for p, q in ([(a, hole[0]), (hole[1], b)] if hole else [(a, b)]):
        c.box((xm, (p + q) / 2, zm), (w, q - p, h), mt, 0.008)
    if hole:
        p, q = hole
        c.box(((CX0 + 0.50) / 2, (p + q) / 2, zm), (0.50 - CX0, q - p + 0.01, h - 0.02), "grey_light", 0)
        c.boxes([(((0.50 + CX1) / 2, (p + q) / 2, z), (CX1 - 0.50, q - p + 0.01, 0.05)) for z in (CZ0 + 0.025, CZ1 - 0.025)], mt)
        # what you see with the door open: contactors, busbars, wiring
        c.boxes([((0.55, p + 0.10 + 0.13 * k, z), (0.09, 0.095, 0.13)) for k in range(4) for z in (0.40, 0.20)], "decal_black", 0.004)
        c.boxes([((0.60, p + 0.10 + 0.13 * k, z + 0.02), (0.012, 0.04, 0.025)) for k in range(4) for z in (0.40, 0.20)], "decal_white")
        c.boxes([((0.53, p + 0.10 + 0.13 * k, 0.04), (0.05, 0.03, 0.17)) for k in range(4)], "duct_yellow")
        c.hoses([[(0.62, p + 0.06 + 0.055 * k, 0.13), (0.68, p + 0.08 + 0.05 * k, 0.03), (0.60, p + 0.09 + 0.05 * k, -0.04)] for k in range(8)], 0.007, "hose_red", 5, 6)
    c.box((xm, (a + b) / 2, CZ1 + 0.010), (w + 0.05, b - a + 0.05, 0.022), mt, 0.004)
    c.boxes([((xm, a + (b - a) * k / 4, CZ1 + 0.0225), (w + 0.03, 0.05, 0.004)) for k in range(1, 4)], "grey_light")
    c.box((xm, (a + b) / 2, -0.093), (w - 0.06, b - a - 0.04, 0.016), "grey", 0)
    c.cyls([((x, t, CZ1 + 0.012), (x, t, CZ1 + 0.034), 0.022) for x in (0.02, 0.86) for t in (a + 0.12, b - 0.12)], "steel_dark", 8)


def hinged(c, tag, a, b, z0, z1, louvred=False):
    """Door hinged on its rear edge; positive = opens outward."""
    j = joint(f"{c.pre}_door_{tag}_open", c.g, c.p(CX1 + 0.012, b, 0.26), "revolute", (0, 1, 0), 0, 110, "door", speed=60)
    m, zm = (a + b) / 2, (z0 + z1) / 2
    X = CX1 + 0.002
    c.boxes([((X + 0.010, m, zm), (0.020, b - a, z1 - z0))], "white", 0.003, j)
    c.boxes([((X - 0.008, m, z), (0.016, b - a - 0.09, 0.03)) for z in (z0 + 0.07, zm, z1 - 0.07)], "grey_light", 0, j)
    if louvred:
        c.boxes([((X + 0.021, m, zm), (0.002, b - a - 0.16, 0.36))], "decal_black", 0, j)
        c.boxes([((X + 0.028, m, zm - 0.16 + 0.04 * k), (0.022, b - a - 0.16, 0.007), 0.65) for k in range(9)], "white", 0, j)
    else:
        c.boxes([((X + 0.0215, m, z1 - 0.13), (0.003, 0.17, 0.07))], "yellow", 0, j)
        c.boxes([((X + 0.0215, m, zm - 0.07), (0.003, 0.22, 0.15))], "glass", 0, j)
    c.boxes([((X + 0.032, a + 0.05, zm), (0.024, 0.024, 0.15))], "steel_dark", 0.004, j)
    c.cyls([((X + 0.010, b, z - 0.04), (X + 0.010, b, z + 0.04), 0.013) for z in (z0 + 0.10, z1 - 0.10)], "steel", 8, j)


def deck(c, a=0.8, b=9.3, hole=None):
    for p, q in ([(a, hole[0]), (hole[1], b)] if hole else [(a, b)]):
        c.box((0, (p + q) / 2, -0.115), (1.80, q - p, 0.024), "white_dirty", 0)
        n = max(2, round((q - p) / 1.4) + 1)
        c.boxes([((0, p + 0.06 + (q - p - 0.12) * k / (n - 1), -0.22), (1.80, 0.09, 0.18)) for k in range(n)], "white")
    for t in (0.55, 9.55):                                    # box beams between the columns carry the drawbar
        c.box((0, t, -0.06), (1.72, 0.26, 0.24), "white", 0.025)
        c.boxes([((x, t + s * 0.132, -0.06), (0.10, 0.006, 0.10)) for x in (-0.48, 0.48) for s in (-1, 1)], "decal_black")


def end_box(c, t, x=0.93):
    """Small dark control box on a stand plus valve block, seen at the front of every cabinet car."""
    c.box((x - 0.07, t, 0.16), (0.24, 0.34, 0.46), "grey_light", 0.008)
    face_boxes(c, 1, x + 0.05, [(t, 0.18, 0.28, 0.36, 0.006, 0)], "grey", 0.002)
    face_boxes(c, 1, x + 0.056, [(t - 0.07, 0.30, 0.07, 0.07, 0.006, 0), (t + 0.05, 0.30, 0.07, 0.07, 0.006, 0)], "decal_black")
    knobs(c, 1, x + 0.056, [(t + 0.08, 0.20)], 0.018, 0.018, "lamp_amber", 8)
    knobs(c, 1, x + 0.056, [(t - 0.08 + 0.05 * k, 0.10) for k in range(4)], 0.012, 0.012, "decal_black", 8)
    c.box((x - 0.07, t, -0.07), (0.20, 0.28, 0.05), "white", 0)
    c.box((x + 0.01, t + 0.42, 0.0), (0.18, 0.30, 0.18), "white", 0.012)
    c.cyls([((x + 0.10, t + 0.32 + 0.065 * k, 0.0), (x + 0.135, t + 0.32 + 0.065 * k, 0.0), 0.02) for k in range(4)], "steel", 8)
    c.hoses([[(x + 0.13, t + 0.32 + 0.065 * k, 0.0), (x + 0.17, t + 0.30 + 0.05 * k, -0.05), (x + 0.10, t + 0.10 + 0.05 * k, -0.075), (x - 0.02, t + 0.12, -0.08)] for k in range(4)], 0.010, "hose", 6, 9)


def coupler(c, x, t, z, t2):
    """Big silver high-voltage plug and cable running into the cabinet end."""
    c.cyl((x, t, z), (x, t + 0.34, z + 0.05), 0.075, "steel", 16)
    c.cyl((x, t + 0.12, z + 0.018), (x, t + 0.19, z + 0.028), 0.092, "steel_dark", 16)
    c.cyl((x, t + 0.34, z + 0.05), (x, t2, z + 0.05), 0.060, "grey_light", 16)
    c.hoses([[(x, t + 0.02, z), (x - 0.02, t - 0.18, z - 0.04), (x - 0.12, t - 0.32, z - 0.20), (x - 0.15, t - 0.34, -0.09)]], 0.045, "yellow", 10, 12)


def tray(c, a, b, x=-0.62, z=1.00):
    """Cable ladder with a bundle, on the far side below the top rail."""
    c.boxes([((x + s * 0.13, (a + b) / 2, z), (0.018, b - a, 0.07)) for s in (-1, 1)], "grey_light")
    n = int((b - a) / 0.35)
    c.boxes([((x, a + 0.1 + (b - a - 0.2) * k / n, z - 0.02), (0.25, 0.03, 0.014)) for k in range(n + 1)], "grey_light")
    c.boxes([((x, t, (z + 1.35) / 2), (0.02, 0.04, 1.35 - z)) for t in (a + 0.3, (a + b) / 2, b - 0.3)], "white")
    c.hoses([[(x - 0.09 + 0.045 * k, a + 0.03 * k, z + 0.015), (x - 0.08 + 0.04 * k, (2 * a + b) / 3, z + 0.02), (x - 0.09 + 0.045 * k, (a + 2 * b) / 3, z + 0.012), (x - 0.09 + 0.045 * k, b, z + 0.015)] for k in range(5)], 0.019, "hose", 6, 9)


def aisle_rail(c, a, b):
    x = -1.02
    n = int((b - a) / 1.45) + 1
    c.cyls([((x, a + (b - a) * k / (n - 1), -0.10), (x, a + (b - a) * k / (n - 1), 0.42), 0.017) for k in range(n)] + [((x, a, z), (x, b, z), 0.017) for z in (0.42, 0.16)], "yellow", 8)


# ---- cars 5-7: high-voltage cabinets ------------------------------------------------------------------------
def car5(c):
    deck(c)
    a, b = 1.95, 8.62
    cabinet(c, a, b, hole=(6.50, 7.10))
    panel(c, 1, CX1, 2.25, 4.25, 0.0, 0.54)
    panel(c, 1, CX1, 4.37, 6.37, 0.0, 0.54)
    knobs(c, 1, CX1, [(2.10, 0.50), (6.43, 0.50)], 0.032, 0.045, "decal_black", 10)
    hinged(c, "01", 6.50, 7.10, -0.03, 0.55)
    control(c, 1, CX1, 7.24, 7.92, -0.01, 0.55)
    face_boxes(c, 1, CX1, [(8.22, 0.47, 0.30, 0.05, 0.003, 0)], "motor_blue")
    # end face warning, conduit plate and glands
    ye = b + 0.002
    c.label("DANGER", 0.085, "decal_red", (0.52, ye + 0.001, 0.42), (-1, 0, 0))
    c.label("13,200 VOLTS", 0.06, "decal_red", (0.52, ye + 0.001, 0.34), (-1, 0, 0))
    c.boxes([((0.52, ye, 0.26), (0.13, 0.006, 0.06))], "yellow")
    c.box((-0.02, ye + 0.02, 0.25), (0.46, 0.04, 0.42), "grey_light", 0.006)
    gl = [(-0.17 + 0.10 * i, 0.12 + 0.13 * k) for i in range(4) for k in range(3)]
    c.cyls([((x, ye + 0.04, z), (x, ye + 0.09, z), 0.034) for x, z in gl], "steel", 8)
    c.hoses([[(x, ye + 0.08, z), (x + 0.05, ye + 0.26, z - 0.03), (x * 0.8 + 0.25, ye + 0.44, z - 0.16 - 0.03 * k), (0.52 + 0.05 * (k % 4), ye + 0.60, 0.10)] for k, (x, z) in enumerate(gl)], 0.020, "hose", 7, 12)
    end_box(c, 1.12)
    coupler(c, 0.45, 1.35, 0.30, a)
    # transformer cooling fins on the far face
    c.boxes([((CX0 - 0.10, 2.4 + 0.075 * k, 0.26), (0.20, 0.018, 0.54)) for k in range(34)], "white")
    c.cyls([((CX0 - 0.10, 2.3, z), (CX0 - 0.10, 5.0, z), 0.030) for z in (0.02, 0.50)], "white", 10)
    for t in (5.5, 6.4, 7.3):
        louvre_door(c, -1, -CX0, t, t + 0.82, -0.02, 0.55)
    tray(c, 1.3, 9.0)
    aisle_rail(c, 1.2, 9.0)


def car6(c):
    deck(c)
    a, b = 1.75, 8.72
    cabinet(c, a, b, hole=(7.86, 8.46))
    control(c, 1, CX1, 2.10, 2.80, -0.01, 0.55)
    face_boxes(c, 1, CX1, [(2.94, 0.50, 0.14, 0.055, 0.003, 0)], "yellow")
    panel(c, 1, CX1, 3.10, 5.05, 0.0, 0.54)
    for k in range(4):
        louvre_door(c, 1, CX1, 5.16 + 0.66 * k, 5.78 + 0.66 * k, -0.02, 0.55)
    hinged(c, "01", 7.86, 8.46, -0.03, 0.55, louvred=True)
    face_boxes(c, 1, CX1, [(1.93, 0.49, 0.22, 0.05, 0.003, 0)], "motor_blue")
    # roof exhaust fans in the space under the belt
    for t in (2.6, 4.75, 7.2):
        c.box((0.10, t, 0.665), (0.62, 0.62, 0.075), "white", 0.008)
        c.cyl((0.10, t, 0.700), (0.10, t, 0.712), 0.25, "decal_black", 20)
        c.boxes([((0.10, t - 0.2 + 0.1 * q, 0.716), (0.50, 0.012, 0.008)) for q in range(5)], "steel")
    for k in range(7):
        louvre_door(c, -1, -CX0, 1.9 + 0.95 * k, 2.8 + 0.95 * k, -0.02, 0.55, mt="grey_light" if k % 3 == 0 else "white")
    end_box(c, 1.05)
    coupler(c, 0.35, 1.22, 0.32, a)
    # filter reactor pack at the rear end
    c.box((0.45, 9.02, 0.16), (0.70, 0.34, 0.46), "grey_light", 0.008)
    c.boxes([((0.15 + 0.06 * k, 9.02, 0.41), (0.02, 0.32, 0.06)) for k in range(11)], "steel_dark")
    tray(c, 1.3, 9.0)
    tray(c, 1.3, 9.0, z=0.88)
    aisle_rail(c, 1.2, 9.0)


def car7(c):
    deck(c)
    # dry-type transformer in a finned grey tank
    c.box((0.33, 2.72, 0.24), (1.06, 1.70, 0.62), "grey_light", 0.012)
    c.boxes([((0.915, 1.95 + 0.055 * k, 0.24), (0.11, 0.012, 0.50)) for k in range(29)], "grey_light")
    c.cyls([((0.93, 1.88, z), (0.93, 3.56, z), 0.022) for z in (0.02, 0.46)], "grey_light", 8)
    c.box((0.33, 2.72, 0.565), (1.12, 1.76, 0.030), "grey_light", 0.004)
    for k in range(3):
        c.rev((-0.02, 2.25 + 0.42 * k, 0.58), (0, 0, 1), [(0, 0.01), (0, 0.05), (0.02, 0.062), (0.035, 0.040), (0.05, 0.058), (0.065, 0.036), (0.08, 0.052), (0.10, 0.02), (0.10, 0.01)], "rust", 12)
    face_boxes(c, -1, 0.205, [(2.72, 0.30, 0.42, 0.20, 0.004, 0)], "yellow")
    # switchgear line-up: five dark cubicles with breakers
    a, b, n = 3.85, 8.62, 5
    w = (b - a) / n
    c.box((0.315, (a + b) / 2, 0.262), (1.23, b - a, 0.695), "grey", 0.008)
    c.box((0.315, (a + b) / 2, 0.622), (1.29, b - a + 0.05, 0.022), "white", 0.004)
    c.cyls([((0.45 + 0.13 * q, 3.50, 0.20 + 0.10 * r_), (0.45 + 0.13 * q, 3.90, 0.20 + 0.10 * r_), 0.035) for q in range(3) for r_ in range(2)], "hose_red", 10)
    j = None
    for k in range(n):
        m = a + w * (k + 0.5)
        if k == 2:
            hinged_grey(c, "01", m - 0.30, m + 0.30, -0.03, 0.55)
            continue
        face_boxes(c, 1, 0.93, [(m, 0.40, w - 0.06, 0.30, 0.018, 0), (m, 0.08, w - 0.06, 0.29, 0.018, 0)], "grey_light", 0.004)
        xo = 0.948
        if k % 2 == 0:
            face_boxes(c, 1, xo, [(m - 0.2 + 0.2 * q, 0.40, 0.13, 0.20, 0.012, 0) for q in range(3)], "decal_black", 0.003)
            face_boxes(c, 1, xo + 0.012, [(m - 0.2 + 0.2 * q, 0.41, 0.03, 0.08, 0.022, 0) for q in range(3)], "steel")
        else:
            face_boxes(c, 1, xo, [(m - 0.16, 0.42, 0.20, 0.16, 0.008, 0), (m + 0.16, 0.42, 0.20, 0.16, 0.008, 0)], "decal_black", 0.002)
            face_boxes(c, 1, xo + 0.008, [(m - 0.16, 0.42, 0.13, 0.10, 0.002, 0), (m + 0.16, 0.42, 0.13, 0.10, 0.002, 0)], "decal_white")
        knobs(c, 1, xo, [(m - 0.30, 0.49)], 0.011, 0.012, "decal_red", 8)
        knobs(c, 1, xo, [(m - 0.30, 0.44)], 0.011, 0.012, "lamp_green", 8)
        face_boxes(c, 1, xo, [(m + 0.36, 0.08, 0.022, 0.13, 0.03, 0)], "steel_dark", 0.004)
        face_boxes(c, 1, xo, [(m - 0.05, 0.16, 0.22, 0.045, 0.003, 0)], "yellow")
        if k != 1:
            c.boxes([((xo + 0.005, m - 0.05, 0.0 + 0.025 * q), (0.014, 0.46, 0.007), 0.6) for q in range(5)], "grey_light")
        louvre_door(c, -1, 0.30, m - w / 2 + 0.04, m + w / 2 - 0.04, -0.02, 0.55, mt="grey_light")
    danger(c, 1, 0.93 + 0.018, a + w * 1.5, 0.215, False)
    end_box(c, 1.02)
    tray(c, 1.3, 9.0)
    aisle_rail(c, 1.2, 9.0)


def hinged_grey(c, tag, a, b, z0, z1):
    # shallow breaker bay behind the door, on the face of the solid line-up
    m = (a + b) / 2
    face_boxes(c, 1, 0.93, [(m, z1 + 0.005, 0.86, 0.03, 0.02, 0), (m, z0 - 0.01, 0.86, 0.03, 0.02, 0)], "grey_light")
    c.boxes([((0.935, a + 0.12 + 0.18 * k, z), (0.012, 0.13, 0.15)) for k in range(3) for z in (0.40, 0.16)], "decal_black")
    c.boxes([((0.9425, a + 0.12 + 0.18 * k, z), (0.004, 0.03, 0.05)) for k in range(3) for z in (0.40, 0.16)], "decal_red")
    j = joint(f"{c.pre}_door_{tag}_open", c.g, c.p(0.968, b, 0.26), "revolute", (0, 1, 0), 0, 110, "door", speed=60)
    zm = (z0 + z1) / 2
    c.boxes([((0.958, m, zm), (0.018, b - a, z1 - z0))], "grey_light", 0.003, j)
    c.boxes([((0.9685, m, zm + 0.06), (0.004, 0.30, 0.20))], "glass", 0, j)
    c.boxes([((0.978, a + 0.05, zm), (0.024, 0.024, 0.15))], "steel_dark", 0.004, j)
    c.cyls([((0.968, b, z - 0.04), (0.968, b, z + 0.04), 0.012) for z in (z0 + 0.10, z1 - 0.10)], "steel", 8, j)


# ---- car 4: hydraulics and grout ----------------------------------------------------------------------------
def motor(c, x, t, z, L, r, mt, d=1):
    """Horizontal electric motor along the car with fins, fan cowl and terminal box."""
    c.cyl((x, t, z), (x, t + d * L, z), r, mt, 16)
    c.cyl((x, t + d * L, z), (x, t + d * (L + 0.07), z), r * 1.04, "steel_dark", 16)
    c.boxes([((x + r * 1.03 * math.cos(q), t + d * L / 2, z + r * 1.03 * math.sin(q)), (0.012, L * 0.86, 0.030), math.pi / 2 - q) for q in (2 * math.pi * k / 10 for k in range(10))], mt)
    c.box((x, t + d * L * 0.45, z + r + 0.035), (0.11, 0.14, 0.07), mt, 0.006)
    c.box((x, t + d * L / 2, z - r - 0.02), (r * 1.7, L * 0.7, 0.05), "grey", 0)


def car4(c):
    deck(c)
    # hydraulic power unit under a framed canopy, as on the pump car in the photo
    c.box((-0.38, 3.30, 0.20), (0.86, 3.00, 0.56), "white", 0.012)
    c.boxes([((-0.38, 2.2 + 0.55 * k, 0.485), (0.84, 0.03, 0.012)) for k in range(5)], "grey_light")
    c.cyls([((-0.55, 2.3 + 0.8 * k, 0.48), (-0.55, 2.3 + 0.8 * k, 0.60), 0.07) for k in range(3)], "steel_dark", 12)
    c.boxes([((0.063, 2.3, 0.22), (0.012, 0.09, 0.30))], "glass")
    for k in range(4):
        t = 2.10 + 0.78 * k
        motor(c, 0.50, t, 0.13, 0.36, 0.125, "motor_blue" if k % 2 == 0 else "motor_green")
        c.cyl((0.50, t - 0.02, 0.13), (0.50, t - 0.13, 0.13), 0.075, "grey", 12)
        c.box((0.50, t - 0.18, 0.13), (0.15, 0.10, 0.15), "steel_dark", 0.012)
        c.hoses([[(0.50, t - 0.19, 0.20), (0.44, t - 0.20, 0.36), (0.22, t - 0.16, 0.42), (0.06, t - 0.12, 0.34)], [(0.55, t - 0.22, 0.14), (0.68, t - 0.18, 0.20), (0.74, t - 0.05, 0.02), (0.74, t + 0.1, -0.06)]], 0.020, "hose", 7, 12)
    a, b = 1.72, 5.05
    c.boxes([((x, t, 0.26), (0.05, 0.05, 0.70)) for x in (0.90,) for t in (a, (a + b) / 2, b)], "white", 0.004)
    c.box((0.45, (a + b) / 2, 0.622), (0.96, b - a + 0.05, 0.026), "white", 0.004)
    c.boxes([((0.90, (a + b) / 2, z), (0.035, b - a, 0.035)) for z in (0.0, 0.30)], "white")
    # accumulators and valve manifold
    c.cyls([((0.72, 5.32 + 0.17 * k, -0.09), (0.72, 5.32 + 0.17 * k, 0.42), 0.062) for k in range(4)], "red", 12)
    c.cyls([((0.72, 5.32 + 0.17 * k, 0.42), (0.72, 5.32 + 0.17 * k, 0.50), 0.025) for k in range(4)], "steel", 8)
    c.boxes([((0.72, 5.57, z), (0.17, 0.72, 0.03)) for z in (0.05, 0.32)], "grey")
    c.box((-0.45, 5.35, 0.10), (0.42, 0.80, 0.34), "steel", 0.010)
    c.boxes([((-0.60 + 0.16 * q, 5.05 + 0.15 * k, 0.32), (0.09, 0.08, 0.11)) for k in range(5) for q in range(3)], "steel_dark", 0.006)
    # two grout tanks with agitators, pump at the back
    for k, t in enumerate((6.42, 7.72)):
        for x in (0.42, -0.42):
            c.rev((x, t, 0.0), (0, 0, 1), [(-0.09, 0.02), (-0.09, 0.22), (0.10, 0.385), (0.52, 0.385), (0.54, 0.40), (0.56, 0.40), (0.56, 0.02)], "white_dirty" if x < 0 else "white", 28)
            c.boxes([((x + 0.30 * q, t + 0.30 * r_, -0.03), (0.05, 0.05, 0.16)) for q in (-1, 1) for r_ in (-1, 1)], "grey")
            c.box((x, t, 0.585), (0.10, 0.62, 0.04), "grey_light", 0)
            c.box((x, t, 0.630), (0.13, 0.15, 0.05), "motor_blue", 0.006)
        o = text(c.nm("t"), c.g, "GROUT", 0.12, "decal_black", align="CENTER",
                 to_world=lambda u, w: c.p(0.42 + 0.388 * math.cos(u / 0.388), t + 0.388 * math.sin(u / 0.388), 0.27 + w))
        for q in o.data.polygons:
            if q.normal.x < 0:
                q.flip()
    c.box((0.35, 8.88, 0.08), (0.36, 0.34, 0.30), "motor_blue", 0.02)
    motor(c, -0.12, 8.70, 0.08, 0.40, 0.12, "motor_green")
    c.hoses([[(0.35, 8.72, 0.05), (0.30, 8.45, 0.0), (0.42, 8.2, -0.05), (0.42, 7.95, -0.04)], [(0.35, 8.9, 0.24), (0.1, 9.1, 0.34), (-0.7, 9.15, 0.2), (-1.0, 9.12, 0.02), (-1.44, 9.0, -0.06)]], 0.040, "hose_red", 9, 14)
    end_box(c, 1.12)
    tray(c, 1.3, 9.0)
    aisle_rail(c, 1.2, 9.0)


# ---- car 8: reels, fan, tail gate ---------------------------------------------------------------------------
def car8(c):
    deck(c, hole=(1.45, 3.65))
    g = c.g
    # HV cable reel, axle across the car
    tc, zc, ro = 2.55, 0.02, 0.66
    j = joint("G08_cable_reel_spin", g, c.p(0, tc, zc), "continuous", (1, 0, 0), role="cable_reel", speed=60)
    for s in (-1, 1):
        c.rev((s * 0.50, tc, zc), (s, 0, 0), [(0, 0.55), (0, ro), (0.03, ro), (0.03, 0.55)], "yellow", 40, j)
        c.bars([((s * 0.515, tc + 0.08 * math.cos(q), zc + 0.08 * math.sin(q)), (s * 0.515, tc + 0.57 * math.cos(q), zc + 0.57 * math.sin(q))) for q in (math.pi * k / 4 for k in range(8))], 0.05, 0.05, "yellow", j)
        c.cyl((s * 0.46, tc, zc), (s * 0.62, tc, zc), 0.11, "steel_dark", 18, par=j)
    prof = [(-0.485, 0.22)]
    n = 15
    for k in range(n):                                        # wound cable: scalloped lathe surface
        x0 = -0.485 + 0.97 * k / n
        prof += [(x0 + 0.0065, 0.47), (x0 + 0.032, 0.505), (x0 + 0.058, 0.47)]
    prof += [(0.485, 0.22)]
    c.rev((0, tc, zc), (1, 0, 0), prof, "hose_red", 32, j)
    for s in (-1, 1):
        c.box((s * 0.76, tc, 0.0), (0.12, 0.30, 0.26), "white", 0.012)
        c.boxes([((s * 0.76, tc, -0.17), (0.14, 1.9, 0.10))], "white")
        c.bars([((s * 0.76, tc + q * 0.55, -0.12), (s * 0.76, tc + q * 0.12, 0.08)) for q in (-1, 1)], 0.09, 0.07, "white")
    motor(c, 0.92, 2.95, 0.02, 0.34, 0.10, "motor_blue")
    c.box((0.86, tc, 0.02), (0.10, 0.44, 0.20), "grey", 0.01)
    c.hoses([[(0.10, tc + 0.50, zc - 0.05), (0.12, tc + 0.85, 0.12), (0.20, 4.0, -0.02), (0.25, 4.4, -0.08)]], 0.030, "hose_red", 9, 10)
    # ventilation fan: casing along the car, impeller inside, riser to the duct
    fx, fz, f0, f1, fr = 0.42, 0.225, 4.75, 6.25, 0.30
    c.rev((fx, f0, fz), (0, 1, 0), [(0, fr - 0.02), (0, fr + 0.024), (0.03, fr + 0.024), (0.03, fr), (1.47, fr), (1.47, fr + 0.024), (1.50, fr + 0.024), (1.50, fr - 0.02)], "duct_yellow", 32)
    c.boxes([((fx, t, -0.10), (0.50, 0.10, 0.06)) for t in (5.0, 6.0)], "white")
    c.rev((fx, f1 + 0.03, fz), (0, 1, 0), [(0, fr - 0.03), (0.22, fr + 0.0), (0.22, fr + 0.024), (0, fr - 0.005)], "white", 28)
    c.cyls([((fx - fr * math.cos(q), f1 + 0.24, fz + fr * math.sin(q)), (fx + fr * math.cos(q), f1 + 0.24, fz + fr * math.sin(q)), 0.005) for q in (math.pi * k / 6 for k in range(6))], "steel", 5)
    c.cyl((fx, 4.95, fz), (fx, 5.75, fz), 0.13, "grey", 16)
    c.boxes([((fx, 5.1, fz + s * 0.21), (0.02, 0.22, 0.17)) for s in (-1, 1)], "grey")
    j = joint("G08_fan_spin", g, c.p(fx, 5.92, fz), "continuous", (0, 0, 1), role="fan", speed=2400)
    c.cyl((fx, 5.80, fz), (fx, 6.02, fz), 0.12, "steel", 18, r1=0.06, par=j)
    v, f = [], []
    for k in range(9):
        q, b = 2 * math.pi * k / 9, len(v)
        for r_, tw, ch in ((0.09, 0.9, 0.075), (0.28, 0.45, 0.09)):
            for e, d in ((-1, 0), (0, 0.010), (1, 0), (0, -0.006)):
                along, side = e * ch * math.sin(tw) + d, e * ch * math.cos(tw)
                v.append(c.p(fx + r_ * math.cos(q) - side * math.sin(q), 5.92 + along, fz + r_ * math.sin(q) + side * math.cos(q)))
        f += [(b, b + 1, b + 2, b + 3), (b + 4, b + 5, b + 6, b + 7)] + [(b + i, b + (i + 1) % 4, b + (i + 1) % 4 + 4, b + i + 4) for i in range(4)]
    mesh(c.nm(), j, v, f, "motor_blue")
    c.hoses([[(fx, 4.78, fz), (fx + 0.03, 4.62, fz + 0.02), (fx + 0.25, 4.42, fz + 0.16), (0.93, 4.28, 0.50), (1.03, 4.26, 0.64)]], 0.19, "duct_yellow", 18, 16)
    # water hose reel
    hx, ht, hz = -0.55, 5.3, 0.22
    j = joint("G08_hose_reel_spin", g, c.p(hx, ht, hz), "continuous", (1, 0, 0), role="hose_reel", speed=90)
    for s in (-1, 1):
        c.rev((hx + s * 0.20, ht, hz), (s, 0, 0), [(0, 0.05), (0, 0.29), (0.014, 0.29), (0.014, 0.05)], "blue", 28, j)
    c.rev((hx, ht, hz), (1, 0, 0), [(-0.19, 0.08)] + [q for k in range(7) for q in ((-0.187 + 0.054 * k, 0.19), (-0.161 + 0.054 * k, 0.215))] + [(0.19, 0.19), (0.19, 0.08)], "hose_red", 24, j)
    c.cyl((hx - 0.27, ht, hz), (hx + 0.27, ht, hz), 0.035, "steel", 12, par=j)
    c.bars([((hx + 0.24, ht, hz), (hx + 0.24, ht + 0.18, hz + 0.10))], 0.03, 0.03, "steel_dark", j)
    for s in (-1, 1):
        c.bars([((hx + s * 0.245, ht + q * 0.28, -0.10), (hx + s * 0.245, ht, hz)) for q in (-1, 1)], 0.05, 0.03, "white")
    # tool chest, pump and the tail gate
    c.box((-0.45, 7.4, 0.12), (0.62, 1.30, 0.42), "blue", 0.012)
    c.boxes([((-0.135, 7.4, 0.0 + 0.12 * k), (0.012, 1.2, 0.008)) for k in range(3)], "decal_black")
    c.box((0.45, 7.55, 0.10), (0.70, 1.20, 0.38), "grey_light", 0.012)
    face_boxes(c, 1, 0.80, [(7.3, 0.12, 0.30, 0.22, 0.006, 0), (7.75, 0.12, 0.30, 0.22, 0.006, 0)], "decal_black", 0.002)
    c.cyls([((0.66, 8.55 + 0.22 * k, -0.09), (0.66, 8.55 + 0.22 * k, 0.36), 0.075) for k in range(2)], "red", 14)
    end_box(c, 0.98)
    tray(c, 4.0, 9.0)
    aisle_rail(c, 1.2, 8.8)
    # bumper with hazard stripes and rubber buffers
    c.box((0, 9.76, -0.27), (2.36, 0.10, 0.22), "yellow", 0.010)
    for k in range(9):
        x = -1.04 + 0.26 * k
        v = [c.p(x + a, 9.8115 + d, z) for d in (0, 0.003) for a, z in ((-0.09, -0.37), (0.03, -0.37), (0.09, -0.17), (-0.03, -0.17))]
        mesh(c.nm(), g, v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "decal_black")
    c.cyls([((x, 9.80, -0.27), (x, 9.95, -0.27), 0.075) for x in (-0.55, 0.55)], "rubber", 16)
    j = joint("G08_gate_open", g, c.p(-0.84, 9.72, 0.24), "revolute", (0, 1, 0), 0, 100, "gate", speed=40)
    c.cyls([((-0.84, 9.72, 0.09), (-0.84, 9.72, 0.56), 0.022), ((0.80, 9.72, 0.09), (0.80, 9.72, 0.56), 0.022)] + [((-0.84, 9.72, z), (0.80, 9.72, z), 0.020) for z in (0.12, 0.34, 0.56)], "yellow", 10, j)
    c.box((-0.02, 9.735, 0.34), (0.50, 0.010, 0.20), "decal_white", 0.002, par=j)
    c.label("NO ENTRY", 0.095, "decal_red", (-0.02, 9.7415, 0.31), (-1, 0, 0), par=j)
    c.boxes([((x, 9.63, 0.20), (0.05, 0.06, 0.20)) for x in (-0.90, 0.86)], "white")
    # beacons
    for n_, x in ((1, 0.80), (2, -0.80)):
        c.box((x, 9.60, 1.30), (0.12, 0.12, 0.03), "grey", 0)
        c.cyl((x, 9.60, 1.275), (x, 9.60, 1.19), 0.050, "lamp_amber", 16, r1=0.040)
        j = joint(f"G08_beacon_{n_:02d}_spin", g, c.p(x, 9.60, 1.15), "continuous", (0, 1, 0), role="beacon", speed=360, **({} if n_ == 1 else dict(mimic="G08_beacon_01_spin")))
        c.boxes([((x, 9.60, 1.165), (0.07, 0.012, 0.05)), ((x, 9.60, 1.186), (0.075, 0.075, 0.008))], "chrome", 0, j)
        marker(f"G08_beacon_{n_:02d}_lamp", g, c.p(x, 9.60, 1.15), "beacon")


# ---- cars 1-3: segment cars ---------------------------------------------------------------------------------
def mesh_guard(c, x, a, b, z0, z1, mt="blue"):
    pitch, d = 0.075, z1 - z0
    it = []
    for sgn in (1, -1):
        k = a - d
        while k < b:
            p, q = [k, z0], [k + d, z1]
            if p[0] < a:
                p = [a, z0 + a - k]
            if q[0] > b:
                q = [b, z0 + b - k]
            if q[0] - p[0] > 0.02:
                za, zb = (p[1], q[1]) if sgn > 0 else (z0 + z1 - p[1], z0 + z1 - q[1])
                it.append(((x + sgn * 0.003, p[0], za), (x + sgn * 0.003, q[0], zb)))
            k += pitch
    c.bars(it, 0.004, 0.009, mt)
    m, zm = (a + b) / 2, (z0 + z1) / 2
    c.boxes([((x, m, z), (0.03, b - a, 0.03)) for z in (z0, z1)] + [((x, t, zm), (0.03, 0.03, d)) for t in (a, b)], "white")


def side_wall(c, sx, a, b):
    """Scuffed corridor plate with strut pockets, mesh guard above it."""
    x, z0, z1 = sx * 1.108, -1.34, -0.06
    L = b - a
    n = max(1, round(L / 3.0))
    pts = [(a, z1)]
    pockets = [a + L * (k + 0.5) / n for k in range(n)]
    for t in pockets:
        pts += [(t - 0.20, z1), (t - 0.20, z1 - 0.32), (t - 0.15, z1 - 0.38), (t + 0.15, z1 - 0.38), (t + 0.20, z1 - 0.32), (t + 0.20, z1)]
    pts += [(b, z1), (b, z0 + 0.14), (b - 0.14, z0), (a + 0.14, z0), (a, z0 + 0.14)]
    m = len(pts)
    v = [c.p(x + d, t, z) for d in (-0.006, 0.006) for t, z in pts]
    mesh(c.nm(), c.g, v, [tuple(range(m)), tuple(range(m, 2 * m))] + [(k, (k + 1) % m, (k + 1) % m + m, k + m) for k in range(m)], "white")
    # scrapes, bolts, outer stiffeners
    c.boxes([((x - sx * 0.007, a + 0.35 + (L - 0.9) * ((k * 0.381) % 1), -1.18 + 0.60 * ((k * 0.7549) % 1)), (0.003, 0.12 + 0.35 * ((k * 0.27) % 1), 0.005 + 0.007 * (k % 2))) for k in range(22)], "steel_dark")
    c.cyls([((x - sx * 0.004, t, z), (x - sx * 0.014, t, z), 0.016) for t in [a + 0.2 + (L - 0.4) * k / 6 for k in range(7)] for z in (-0.92, -0.52)], "steel", 6)
    c.boxes([((x + sx * 0.012, a + 0.25 + (L - 0.5) * k / 6, -0.95), (0.012, 0.05, 0.56)) for k in range(7)], "white")
    for t in pockets:                                         # splayed struts standing in the pocket
        c.cyls([((x + sx * 0.055, t - 0.07, -0.40), (x + sx * 0.055, t - 0.20, 0.52), 0.038)], "steel_dark", 10)
        c.cyls([((x + sx * 0.055, t + 0.07, -0.40), (x + sx * 0.055, t + 0.16, 0.52), 0.038)], "white", 10)
        c.box((x + sx * 0.03, t, 0.535), (0.14, 0.56, 0.05), "white", 0.004)
    return pockets


def hoist_rails(c, a, b):
    top = 0.68 if c.i else 0.635
    for s in (-1, 1):
        x = s * 0.64
        c.box((x, (a + b) / 2, (0.44 + top) / 2), (0.16, b - a, top - 0.44), "white", 0.006)
        c.box((s * 0.51, (a + b) / 2, 0.452), (0.12, b - a, 0.024), "steel", 0)
        c.boxes([((s * 0.505, t, 0.50), (0.06, 0.04, 0.10)) for t in (a + 0.03, b - 0.03)], "red", 0.004)
        c.cyls([((s * 0.557, a + 0.5 + (b - a - 1) * k / 8, 0.60), (s * 0.550, a + 0.5 + (b - a - 1) * k / 8, 0.60), 0.014) for k in range(9)], "steel_dark", 6)


def hoist(c, pre, tr, lo, hi, d, reach):
    """Overhead segment hoist: trolley, telescoping masts, slewing pick head with a threaded spindle.
    d = -1/+1: the head slides `reach` metres off the front/rear of its trolley, out to the seat on the hinge axis."""
    g = c.g
    tv = joint(f"{pre}_travel", g, c.p(0, tr, 0.42), "prismatic", (0, 0, 1), lo, hi, "hoist", speed=0.5)
    # trolley: wheels on the inner flanges, wide chamfered spreader with red lamps
    for s in (-1, 1):
        c.boxes([((s * 0.43, tr, 0.42), (0.03, 0.78, 0.17))], "white", 0.004, tv)
        for k, t in enumerate((-0.28, 0.28)):
            r_ = 0.042
            w = joint(f"{pre}_wheel_{'L' if s > 0 else 'R'}{k + 1}_spin", tv, c.p(s * 0.48, tr + t, 0.464 + r_), "continuous", (1, 0, 0), role="hoist_wheel", mimic=f"{pre}_travel", ratio=math.degrees(1 / r_))
            c.cyl((s * 0.448, tr + t, 0.464 + r_), (s * 0.505, tr + t, 0.464 + r_), r_, "steel", 16, par=w)
            c.cyls([((s * 0.42, tr + t, 0.464 + r_), (s * 0.512, tr + t, 0.464 + r_), 0.016)], "steel_dark", 8, w)
    # slide beams overhang the hinge side of the trolley; the head carriage runs along them
    c.boxes([((s * 0.468, tr + d * 0.275, 0.325), (0.050, 1.29, 0.070)) for s in (-1, 1)], "white", 0.004, tv)
    c.boxes([((s * 0.468, tr + d * 0.915, 0.325), (0.056, 0.02, 0.078)) for s in (-1, 1)], "yellow", 0, tv)
    hd = joint(f"{pre}_reach", tv, c.p(0, tr, 0.325), "prismatic", (0, 0, -d), 0, reach, "hoist", speed=0.3)
    c.boxes([((s * 0.468, tr + d * 0.10, 0.325 + q * 0.043), (0.062, 0.40, 0.012)) for s in (-1, 1) for q in (-1, 1)]
            + [((s * 0.433, tr + d * 0.10, 0.325), (0.012, 0.40, 0.098)) for s in (-1, 1)], "steel", 0, hd)
    c.boxes([((s * 0.405, tr + q, 0.325), (0.06, 0.09, 0.09)) for s in (-1, 1) for q in (-0.05, 0.20 * d)], "white", 0, hd)
    for t, par, dz in ((-0.30 * d, tv, 0.0), (0.30 * d, hd, -0.112)):
        ext(c.nm(), par, [(-0.95, 0.375 + dz), (-0.86, 0.26 + dz), (0.86, 0.26 + dz), (0.95, 0.375 + dz), (0.95, 0.39 + dz), (-0.95, 0.39 + dz)], "y", c.Y + tr + t - 0.07, c.Y + tr + t + 0.07, "white", 0.006)
        for x in (-0.66, -0.50, 0.50, 0.66):
            c.cyl((x, tr + t, 0.262 + dz), (x, tr + t, 0.235 + dz), 0.032, "steel_dark", 12, par=par)
            c.cyl((x, tr + t, 0.236 + dz), (x, tr + t, 0.175 + dz), 0.026, "decal_red", 12, r1=0.018, par=par)
    c.boxes([((x, tr, 0.33), (0.08, 0.46, 0.10)) for x in (-0.34, 0.34)] + [((0, tr, 0.31), (0.62, 0.20, 0.03)), ((0, tr + d * 0.21, 0.31), (0.62, 0.06, 0.10))], "white", 0.004, hd)
    c.box((0.05, tr + 0.02, 0.36), (0.42, 0.26, 0.11), "grey", 0.01, par=hd)
    c.cyl((-0.17, tr - 0.17, 0.39), (0.20, tr - 0.17, 0.39), 0.045, "motor_green", 14, par=hd)
    # masts: fixed sleeve, half-speed middle stage, inner stage on the lift frame
    mx, my = 0.34, 0.20
    corners = [(sx * mx, sy * my) for sx in (-1, 1) for sy in (-1, 1)]
    c.boxes([((x, tr + y, 0.08), (0.088, 0.088, 0.66)) for x, y in corners], "white", 0.004, hd)
    st = 1.0
    mid = joint(f"{pre}_mast_lift", hd, c.p(0, tr, 0.42), "prismatic", (0, -1, 0), 0, st / 2, "hoist_mast", mimic=f"{pre}_lift", ratio=0.5)
    c.boxes([((x, tr + y, 0.065), (0.068, 0.068, 0.66)) for x, y in corners], "steel", 0, mid)
    c.boxes([((x, tr + y, -0.262), (0.094, 0.094, 0.026)) for x, y in corners], "steel_dark", 0, mid)
    lf = joint(f"{pre}_lift", hd, c.p(0, tr, 0.42), "prismatic", (0, -1, 0), 0, st, "hoist", speed=0.25)
    c.boxes([((x, tr + y, 0.02), (0.048, 0.048, 0.66)) for x, y in corners], "chrome", 0, lf)
    c.cyls([((-0.48, tr + y, -0.33), (0.48, tr + y, -0.33), 0.042) for y in (-my, my)], "white", 14, lf)
    c.cyls([((s * 0.40, tr + y, -0.33), (s * 0.44, tr + y, -0.33), 0.054) for s in (-1, 1) for y in (-my, my)], "steel", 14, lf)
    c.boxes([((s * mx, tr, -0.33), (0.06, 0.40, 0.06)) for s in (-1, 1)] + [((0, tr, -0.33), (0.24, 0.40, 0.04))], "white", 0.004, lf)
    c.box((0.03, tr, -0.20), (0.30, 0.24, 0.17), "white", 0.012, par=lf)
    c.cyls([((-0.26, tr, -0.24), (-0.12, tr, -0.24), 0.05)], "motor_blue", 12, lf)
    c.cyl((0, tr, -0.35), (0, tr, -0.385), 0.15, "steel_dark", 24, par=lf)
    # slewing head
    ro = joint(f"{pre}_rotate", lf, c.p(0, tr, -0.385), "revolute", (0, 1, 0), -100, 100, "hoist", speed=30)
    c.rev((0, tr, -0.385), (0, 0, -1), [(0.002, 0.03), (0.002, 0.17), (0.03, 0.17), (0.055, 0.11), (0.15, 0.085), (0.15, 0.03)], "white", 28, ro)
    c.boxes([((0, tr, -0.425), (0.10, 0.94, 0.045))], "white", 0.006, ro)
    for s in (-1, 1):                                         # rubber stabiliser feet, steady the segment while it hangs
        c.cyls([((0, tr + s * 0.43, -0.44), (0, tr + s * 0.43, -0.55), 0.022)], "steel", 10, ro)
        c.cyls([((0, tr + s * 0.43, -0.55), (0, tr + s * 0.43, -0.598), 0.050)], "rubber", 14, ro)
    c.boxes([((s * 0.115, tr, -0.47), (0.03, 0.05, 0.05)) for s in (-1, 1)], "decal_black", 0, ro)
    c.boxes([((s * 0.115, tr, -0.497), (0.018, 0.03, 0.006)) for s in (-1, 1)], "lamp_green", 0, ro)
    marker(f"{pre}_grip_point", ro, c.p(0, tr, -0.60), "grip", normal=[0.0, -1.0, 0.0])
    sp = joint(f"{pre}_screw_spin", ro, c.p(0, tr, -0.60), "continuous", (0, 1, 0), role="hoist_spindle", speed=180)
    c.cyl((0, tr, -0.52), (0, tr, -0.675), 0.024, "steel", 14, par=sp)
    c.cyl((0, tr, -0.675), (0, tr, -0.695), 0.024, "steel", 14, r1=0.012, par=sp)
    spring(c.nm(), sp, c.p(0, tr, -0.545), c.p(0, tr, -0.672), 0.026, 0.0075, 5, "steel_dark", 5)


def carried(c, name, par, t, cz):
    """One carried lining segment: 60 degree arc, curve down, gasket line, sockets, brown pads."""
    n = node(name, par, c.p(0, t, cz - R), role="payload")
    y0, y1 = c.Y + t - 0.762, c.Y + t + 0.762
    arc_plate(c.nm(), n, 1.83, 2.03, -120, -60, y0, y1, "concrete", 14, center=(0, cz))
    for y, s in ((y0, -1), (y1, 1)):
        arc_plate(c.nm(), n, 1.955, 1.985, -119.5, -60.5, min(y, y + s * 0.008), max(y, y + s * 0.008), "rubber", 14, center=(0, cz))
        for a in (-108, -90, -72):
            arc_plate(c.nm(), n, 1.87, 1.93, a - 4, a + 4, min(y, y + s * 0.010), max(y, y + s * 0.010), "wood_pad", 3, center=(0, cz))
    at = lambda a, r: (r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a)))
    it = [(-90, 0, 0.040)] + [(-90 + a, b, 0.045) for a, b in ((-9, 0), (9, 0), (0, -0.3), (0, 0.3))]
    cyls(c.nm(), n, [((at(a, 1.835)[0], c.Y + t + b, at(a, 1.835)[1]), (at(a, 1.8285)[0], c.Y + t + b, at(a, 1.8285)[1]), q) for a, b, q in it], "decal_black", 14)
    return n


def cradle(c, ts, m0):
    """Curved cross-beams between the wall feet; they carry the stack and leave the corridor above them clear."""
    for t in ts:
        arc_plate(c.nm(), c.g, 1.755, 1.80, -129, -51, c.Y + t - 0.05, c.Y + t + 0.05, "white", 16)
        c.boxes([((s * 1.112, t, -1.33), (0.05, 0.14, 0.16)) for s in (-1, 1)], "white", 0.004)
        c.boxes([((s * 1.00, t, -1.415), (0.11, 0.12, 0.10), s * -0.55) for s in (-1, 1)], "wood_pad")


def shelf_gear(c, sx, kind, a, b):
    """Equipment outboard of the mesh guard, standing on the sill."""
    x = sx * 1.29
    m = (a + b) / 2
    if kind == "boxes":
        for k, w in enumerate((0.55, 0.40, 0.62)):
            t = a + 0.35 + 0.68 * k
            if t + w / 2 > b:
                break
            c.box((x, t, 0.20), (0.24, w, 0.52), "white" if k != 1 else "grey_light", 0.010)
            face_boxes(c, sx, 1.41, [(t, 0.21, w - 0.06, 0.44, 0.006, 0)], "white" if k != 1 else "grey_light", 0.002)
            face_boxes(c, sx, 1.416, [(t, 0.33, 0.13, 0.09, 0.003, 0)], "glass")
            face_boxes(c, sx, 1.416, [(t + w * 0.36, 0.18, 0.02, 0.09, 0.016, 0)], "steel_dark")
            tri_sign(c, sx, 1.416, t - w * 0.15, 0.12, 0.08)
    elif kind == "grease":
        c.box((x, m, 0.0), (0.26, b - a, 0.18), "grey_light", 0.008)
        n = int((b - a) / 0.27)
        q = [(a + 0.14 + 0.27 * k) for k in range(n)]
        c.cyls([((x, t, 0.09), (x, t, 0.44), 0.115) for t in q], "yellow", 16)
        c.cyls([((x, t, 0.44), (x, t, 0.47), 0.120) for t in q] + [((x, t, 0.47), (x, t, 0.56), 0.030) for t in q], "steel_dark", 10)
    elif kind == "tank":
        for z in (0.06, 0.35):
            c.rev((x, a, z), (0, 1, 0), [(0, 0.01), (0.0, 0.05), (0.05, 0.125), (b - a - 0.05, 0.125), (b - a, 0.05), (b - a, 0.01)], "motor_blue" if z < 0.2 else "white", 18)
        c.boxes([((x, t, 0.20), (0.28, 0.04, 0.60)) for t in (a + 0.3, b - 0.3)], "grey")
    elif kind == "valves":
        c.box((x, m, 0.05), (0.22, b - a, 0.28), "steel", 0.010)
        n = int((b - a) / 0.16)
        q = [a + 0.10 + 0.16 * k for k in range(n)]
        c.boxes([((x, t, 0.25), (0.14, 0.10, 0.12)) for t in q], "steel_dark", 0.006)
        c.cyls([((x, t, 0.31), (x + sx * 0.03, t, 0.45), 0.009) for t in q], "decal_red", 6)
        c.hoses([[(x + sx * 0.10, t, 0.06), (x + sx * 0.20, t + 0.02, 0.02), (x + sx * 0.18, t + 0.03, -0.12), (x + sx * 0.08, t + 0.05, -0.16)] for t in q], 0.014, "hose", 6, 9)
    elif kind == "desk":
        prism(c.nm(), c.g, [(c.Y + a, -0.09), (c.Y + b, -0.09), (c.Y + b, 0.28), (c.Y + a, 0.28)], x - 0.13, x + 0.13, "grey_light", 0.01)
        c.boxes([((x + sx * 0.04, a + (b - a) * (k + 0.5) / 3, 0.44), (0.035, (b - a) / 3 - 0.05, 0.26)) for k in range(3)], "decal_black", 0.004)
        c.boxes([((x + sx * 0.0590, a + (b - a) * (k + 0.5) / 3, 0.44), (0.003, (b - a) / 3 - 0.09, 0.22)) for k in range(3)], "glass")
        c.cyls([((x + sx * 0.07, a + 0.12 + 0.09 * k, 0.28), (x + sx * 0.07, a + 0.12 + 0.09 * k, 0.30), 0.016) for k in range(8)], "lamp_green", 8)
    elif kind == "ext":
        c.cyls([((x, a + 0.12 + 0.25 * k, -0.09), (x, a + 0.12 + 0.25 * k, 0.36), 0.075) for k in range(int((b - a) / 0.25))], "red", 14)
        c.box((x, m, 0.10), (0.18, b - a, 0.03), "steel_dark", 0)


def segment_car(c, wall, gear, uv):
    a, b = wall
    for sx in (-1, 1):
        pk = side_wall(c, sx, a, b)
        edges = [a + 0.10] + [q for t in pk for q in (t - 0.31, t + 0.31)] + [b - 0.10]
        for p, q in zip(edges[::2], edges[1::2]):
            if q - p > 0.4:
                mesh_guard(c, sx * 1.112, p, q, -0.03, 0.50)
        for t in [a + 0.6 + (b - a - 1.2) * k / 3 for k in range(4)]:                      # lifting eyes under the side beam
            c.box((sx * 1.10, t, 0.47), (0.03, 0.10, 0.10), "white", 0.004)
            c.rev((sx * 1.10, t, 0.38), (1, 0, 0), [(-0.012, 0.028), (-0.012, 0.055), (0.012, 0.055), (0.012, 0.028)], "white", 14)
        c.box((sx * 1.19, (a + b) / 2, 0.575), (0.12, b - a, 0.11), "white", 0.006)
        c.boxes([((sx * 1.13, t, 0.50), (0.05, 0.50, 0.03)) for t in uv], "lamp_uv")
    for sx, kind, p, q in gear:
        shelf_gear(c, sx, kind, p, q)


def car1(c):
    segment_car(c, (3.20, 9.60), [(1, "desk", 1.35, 2.75), (1, "grease", 3.25, 5.15), (1, "boxes", 6.5, 8.6), (-1, "valves", 1.30, 3.20), (-1, "tank", 3.6, 5.8), (-1, "boxes", 6.4, 8.6)], (4.4, 8.0))
    # rests for muck's loading conveyor: slide beam at y 18.2, head feet at y 21.28, duct posts at y 16.6 and 19.8
    t = 18.20 - c.Y
    for s in (-1, 1):
        c.box((s * 0.90, t, 0.505), (0.62, 0.12, 0.12), "white", 0.006)
        c.box((s * 1.21, t, 0.24), (0.14, 0.14, 0.62), "white", 0.006)
        c.box((s * 0.615, t, 0.565 - 0.004), (0.06, 0.10, 0.012), "white", 0)
    t = 21.28 - c.Y
    c.box((0, t, 0.74), (1.48, 0.13, 0.118), "white", 0.006)
    for s in (-1, 1):
        c.box((s * 0.66, t, 0.655), (0.13, 0.12, 0.06), "white", 0)
        c.box((s * 0.95, t, 0.575), (0.50, 0.12, 0.11), "white", 0.006)
    for y in (16.59, 19.76):
        c.box((1.10, y - c.Y, 0.612), (0.24, 0.12, 0.066), "white", 0.004)
    hoist_rails(c, 18.30 - c.Y, 9.74)
    hoist(c, "Hoist_G01", 8.10, -1.25, 0.85, 1, 0.95)
    transfer(c)
    handover(c)


def transfer(c):
    """Low forklift-style cart: takes a segment under the car 1 hoist and hands it to the shuffler.
    Forks hold the segment by its edges, so the shuffler (|x| < 0.55) rises between them. Seat = inner-face centre."""
    g, y0, y1 = c.g, 19.00 - c.Y, 13.50 - c.Y
    zs = -1.42                                                # seat at lift 0; the shuffler seat runs -1.46 .. -1.34
    cz = R + zs
    ra, rb = 14.72 - c.Y, 21.22 - c.Y
    for s in (-1, 1):                                         # captive channel rails hung from the corridor walls
        m, L = (ra + rb) / 2, rb - ra
        c.boxes([((s * 1.094, m, -1.397), (0.012, L, 0.078)), ((s * 1.064, m, -1.431), (0.050, L, 0.010)), ((s * 1.064, m, -1.363), (0.050, L, 0.010))], "steel")
        c.boxes([((s * 1.107, ra + 0.35 + (L - 0.6) * k / 7, -1.36), (0.014, 0.10, 0.13)) for k in range(8)], "white")
        c.boxes([((s * 1.064, t, -1.397), (0.048, 0.02, 0.058)) for t in (ra + 0.011, rb - 0.011)], "yellow")
    tv = joint("Transfer_travel", g, c.p(0, y0, -1.40), "prismatic", (0, 0, 1), 0, y0 - y1, "transfer", speed=0.5)
    r_, f0, f1 = 0.027, 1.28, 1.96
    for s in (-1, 1):
        c.boxes([((s * 0.975, y0 + 1.59, -1.400), (0.07, 0.98, 0.070))], "white", 0.004, tv)
        for k, t in enumerate((f0, f1)):
            j = joint(f"Transfer_roller_{'L' if s > 0 else 'R'}{k + 1}_spin", tv, c.p(s * 1.06, y0 + t, -1.426 + r_), "continuous", (1, 0, 0),
                      role="roller", mimic="Transfer_travel", ratio=math.degrees(1 / r_))
            c.cyl((s * 1.042, y0 + t, -1.426 + r_), (s * 1.080, y0 + t, -1.426 + r_), r_, "steel_dark", 14, par=j)
            c.cyl((s * 1.005, y0 + t, -1.426 + r_), (s * 1.043, y0 + t, -1.426 + r_), 0.011, "steel", 8, par=j)
        # upright that guides the fork carriage
        c.boxes([((s * 0.80, y0 + 0.955, -1.37), (0.05, 0.045, 0.30)), ((s * 0.93, y0 + 0.955, -1.37), (0.05, 0.045, 0.19))], "white", 0.003, tv)
        c.boxes([((s * 0.88, y0 + 1.045, -1.42), (0.20, 0.15, 0.06))], "white", 0.003, tv)
    for t in (1.18, 2.02):                                    # curved cross-beams follow the invert
        arc_plate(c.nm(), tv, 1.735, 1.775, -124, -56, c.Y + y0 + t - 0.035, c.Y + y0 + t + 0.035, "white", 12)
    c.boxes([((0.30 * q, y0 + 1.60, -1.70), (0.06, 0.80, 0.05)) for q in (-1, 1)], "white", 0.003, tv)
    c.box((0, y0 + 1.60, -1.655), (0.50, 0.62, 0.10), "grey_light", 0.010, par=tv)
    c.boxes([((0, y0 + 1.60 + 0.2 * q, -1.603), (0.44, 0.02, 0.006)) for q in (-1, 0, 1)], "steel_dark", 0, tv)
    c.cyl((0.42, y0 + 1.42, -1.62), (0.42, y0 + 1.72, -1.62), 0.045, "motor_blue", 14, par=tv)
    c.boxes([((0.36, y0 + 1.57, -1.677), (0.18, 0.20, 0.024))], "white", 0, tv)
    c.boxes([((0, y0 + 2.062, -1.71), (0.70, 0.012, 0.09))], "yellow", 0, tv)
    lf = joint("Transfer_lift", tv, c.p(0, y0, -1.40), "prismatic", (0, 1, 0), 0, 0.12, "transfer", speed=0.06)
    a = math.asin(0.885 / 2.03)
    at = lambda s, q: (s * q * math.sin(a), cz - q * math.cos(a))
    for s in (-1, 1):
        x, z = at(s, 2.0775)
        c.boxes([((x, y0 + 0.08, z), (0.150, 1.60, 0.045), -s * a)], "white", 0.004, lf)
        x, z = at(s, 2.0425)
        c.boxes([((x, y0 + q, z), (0.130, 0.20, 0.025), -s * a) for q in (-0.55, 0, 0.55)], "rubber", 0, lf)
        c.boxes([((s * 0.875, y0 + 0.875, -1.36), (0.21, 0.050, 0.25))], "white", 0.004, lf)
        c.boxes([((s * 0.875, y0 + 0.846, -1.30), (0.16, 0.008, 0.08))], "rubber", 0, lf)
        c.boxes([((s * 0.80, y0 + 0.915, -1.27), (0.09, 0.030, 0.05)), ((s * 0.675, y0 + 0.875, -1.265), (0.20, 0.05, 0.05))], "white", 0, lf)
        ram(f"Transfer_ram_{'L' if s > 0 else 'R'}", tv, c.p(s * 0.62, y0 + 0.955, -1.52), lf, c.p(s * 0.62, y0 + 0.955, -1.265), 0.024, stroke=0.13, seg=10)
        c.boxes([((s * 0.70, y0 + 0.955, -1.52), (0.24, 0.05, 0.04))], "white", 0, tv)
        c.boxes([((s * 0.62, y0 + 0.915, -1.265), (0.07, 0.06, 0.04))], "white", 0, lf)
    c.boxes([((0, y0 + 0.875, -1.265), (1.20, 0.05, 0.05))], "white", 0.003, lf)
    marker("Transfer_seat", lf, c.p(0, y0, zs), "segment_grip", normal=[0.0, 1.0, 0.0])


def handover(c):
    """Fixed cradle centred on the car 2 hinge axis: both hoists reach it, and yaw of car 2 only turns it, never shifts it."""
    t, cz = S["gantry_pitch"], R - 1.42
    a = math.asin(0.885 / 2.03)
    at = lambda s, q: (s * q * math.sin(a), cz - q * math.cos(a))
    for q in (-0.74, 0.60):
        arc_plate(c.nm(), c.g, 1.745, 1.785, -128 if q < 0 else -122, -52 if q < 0 else -58, c.Y + t + q - 0.035, c.Y + t + q + 0.035, "white", 14)
    c.boxes([((s * 1.107, t - 0.74, -1.36), (0.05, 0.07, 0.14)) for s in (-1, 1)], "white")
    for s in (-1, 1):
        x, z = at(s, 2.0775)
        c.boxes([((x, t - 0.07, z), (0.150, 1.41, 0.045), -s * a)], "white", 0.004)
        x, z = at(s, 2.0425)
        c.boxes([((x, t + q, z), (0.130, 0.20, 0.025), -s * a) for q in (-0.50, 0, 0.50)], "rubber")
    marker("Handover_seat", c.g, c.p(0, t, -1.42), "segment_grip", normal=[0.0, 1.0, 0.0])


def car2(c):
    segment_car(c, (0.98, 9.50), [(1, "valves", 1.3, 3.2), (1, "boxes", 3.9, 5.8), (1, "tank", 6.4, 8.2), (-1, "grease", 1.3, 3.2), (-1, "boxes", 3.9, 5.8), (-1, "ext", 6.4, 7.6)], (2.4, 7.6))
    hoist_rails(c, 0.36, 9.55)
    hoist(c, "Hoist", 4.10, -4.85, 3.35, -1, 0.75)
    st = node("HoistStack", c.g, c.p(0, 7.35, 0.375 - R), role="payload")
    for k in range(3):
        cz = 0.375 + 0.26 * k
        n = carried(c, f"HoistStack_{k + 1:02d}", st, 7.35, cz)
        if k:                                                 # spacers under the segment edges
            zc = cz - 1.722
            boxes(c.nm(), n, [(c.p(s * 0.95, 7.35 + q * 0.5, zc - 0.115), (0.10, 0.16, 0.05), s * -0.5) for s in (-1, 1) for q in (-1, 1)], "wood_pad")
    cradle(c, (6.80, 7.90), 0)


def car3(c):
    segment_car(c, (T0 + 0.25, 9.50), [(1, "boxes", 1.3, 3.2), (1, "ext", 3.9, 4.9), (1, "desk", 6.4, 8.0), (-1, "tank", 1.3, 3.2), (-1, "valves", 3.9, 5.8), (-1, "boxes", 6.4, 8.4)], (2.4, 7.6))
    hoist_rails(c, 0.55, 9.55)
    # segment receiving bed: roller cradles low on the invert
    for t in (5.4, 6.3, 7.2, 8.1):
        arc_plate(c.nm(), c.g, 1.77, 1.81, -129, -51, c.Y + t - 0.045, c.Y + t + 0.045, "white", 14)
        c.boxes([((s * 1.112, t, -1.33), (0.05, 0.12, 0.16)) for s in (-1, 1)], "white", 0.004)
        for s in (-1, 1):
            ph = math.radians(24) * s
            q = Vector((math.sin(ph), 0, -math.cos(ph)))
            u = Vector((math.cos(ph), 0, math.sin(ph)))
            p = q * 1.735
            cyls(c.nm(), c.g, [(Vector(c.p(p.x, t + 0.10, p.z)) - u * 0.13, Vector(c.p(p.x, t + 0.10, p.z)) + u * 0.13, 0.034)], "steel", 14)
            boxes(c.nm(), c.g, [(Vector(c.p(p.x, t + 0.07, p.z)) + u * e * 0.14 + q * 0.03, (0.014, 0.12, 0.08), -ph) for e in (-1, 1)], "white")


def build(ctx):
    cars = [Car(ctx, i) for i in range(S["n_gantries"])]
    for c, f in zip(cars, (car1, car2, car3, car4, car5, car6, car7, car8)):
        frame(c)
        pipe_rack(c)
        f(c)
    links(cars)
