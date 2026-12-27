"""Shields, main drive, articulation and thrust jacks.

Angles are degrees from +X (vehicle left) toward +Z, like kit.arc_plate. Jack 01 is at the crown (90 deg) and numbers
rise clockwise seen from the rear, i.e. toward -X.
"""
import random

from kit import *

R, RI = S["shield_r"], S["shield_r"] - S["skin_t"]
YP = S["y_artic"]
AX = (0, 1, 0)

# main drive: internal ring gear (turns with the cutterhead) driven by 8 pinions. Same direction, ratio 126/14 = 9.
Z_RING, Z_PIN = 126, 14
R_MOTOR = 1.48
MODULE = 2 * R_MOTOR / (Z_RING - Z_PIN)
R_RING, R_PIN = MODULE * Z_RING / 2, MODULE * Z_PIN / 2
MOTOR_ANGLES = [56, 26, -4, -34, 214, 184, 154, 124]       # 01-04 left side top to bottom, 05-08 right side bottom to top

RAM_R, RAM_Y0, RAM_Y1 = 1.88, 2.62, 4.36
JACK_R = 1.93
Y_WEB0, Y_WEB1, Y_WEB2 = 2.40, 4.54, 7.10                  # front frame, mid frame, jack gland frame


# ---- small geometry helpers -----------------------------------------------------------------------------------
def pol(a, r, y, t=0.0):
    """Point at angle a (deg), radius r, station y, shifted t metres along the tangent (toward rising angle)."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return Vector((c * r - s * t, y, s * r + c * t))


def er(a):
    return Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))


def et(a):
    return Vector((-math.sin(math.radians(a)), 0, math.cos(math.radians(a))))


class Batch:
    """Collects many small solids into one mesh (bolts, chain links, blocks)."""

    def __init__(self, name, parent, material, smooth=False):
        self.a, self.v, self.f, self.smooth = (name, parent), [], [], smooth
        self.m = material

    def add(self, verts, faces):
        n = len(self.v)
        self.v += [Vector(p) for p in verts]
        self.f += [tuple(i + n for i in f) for f in faces]

    def bolt(self, p, d, r=0.016, h=0.014, seg=6):
        """Bolt head seated on a surface; the underside is buried in the part, so it has no face."""
        p, d = Vector(p), Vector(d).normalized()
        u, w = _uw(d)
        q = p - d * 0.004
        ring = [u * math.cos(2 * math.pi * i / seg) * r + w * math.sin(2 * math.pi * i / seg) * r for i in range(seg)]
        self.add([q + k for k in ring] + [p + d * h + k for k in ring],
                 [(i, (i + 1) % seg, (i + 1) % seg + seg, i + seg) for i in range(seg)] + [tuple(range(seg, 2 * seg))])

    def circle(self, n, r, y, d=1, br=0.016, bh=0.014, c=(0, 0), a0=0.0, a1=360.0):
        """n bolts on a circle in a plane normal to Y; d = +1 heads point aft, -1 forward."""
        full = abs(a1 - a0 - 360) < 1e-6
        for i in range(n):
            t = math.radians(a0 + (a1 - a0) * i / (n if full else n - 1))
            self.bolt((c[0] + r * math.cos(t), y, c[1] + r * math.sin(t)), (0, d, 0), br, bh)

    def block(self, a, r0, r1, y0, y1, t0, t1):
        """Box in the local radial/axial/tangential frame at angle a."""
        self.add([pol(a, r, y, t) for r in (r0, r1) for y in (y0, y1) for t in (t0, t1)],
                 [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

    def arc(self, r0, r1, a0, a1, y0, y1, seg=1):
        v, f = [], []
        for i in range(seg + 1):
            a = a0 + (a1 - a0) * i / seg
            v += [pol(a, r0, y0), pol(a, r1, y0), pol(a, r1, y1), pol(a, r0, y1)]
        for i in range(seg):
            p, q = i * 4, i * 4 + 4
            f += [(p + k, p + (k + 1) % 4, q + (k + 1) % 4, q + k) for k in range(4)]
        self.add(v, f + [(0, 1, 2, 3), tuple(seg * 4 + k for k in range(4))])

    def link(self, c, d, side, ln=0.05, wd=0.032, r=0.0055):
        """One chain link: flattened loop, long axis d, lying in the plane d/side."""
        d, side = Vector(d).normalized(), Vector(side).normalized()
        n = d.cross(side)
        pts = [Vector(c) + d * x * ln / 2 + side * y * wd / 2
               for x, y in ((1, 0), (.5, 1), (-.5, 1), (-1, 0), (-.5, -1), (.5, -1))]
        v = []
        for p in pts:
            o = (p - Vector(c)).normalized()
            v += [p + o * r, p + n * r - o * r * .6, p - n * r - o * r * .6]
        self.add(v, [(i * 3 + k, i * 3 + (k + 1) % 3, (i + 1) % 6 * 3 + (k + 1) % 3, (i + 1) % 6 * 3 + k)
                     for i in range(6) for k in range(3)])

    def emit(self):
        return mesh(*self.a, self.v, self.f, self.m, self.smooth) if self.v else None


def _uw(d):
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    return u, d.cross(u).normalized()


def pipe(name, parent, points, r, material, seg=6, bend=0.05, nb=3, closed=False):
    """Like kit.tube, with nb points per bend (kit.tube always spends six). nb=1 keeps the given points."""
    pts = [Vector(p) for p in points]
    n, path = len(pts), []
    for i, p in enumerate(pts):
        if nb == 1 or (not closed and i in (0, n - 1)):
            path.append(p)
            continue
        d0, d1 = pts[i - 1] - p, pts[(i + 1) % n] - p
        k = min(bend, d0.length * .45, d1.length * .45)
        q0, q1 = p + d0.normalized() * k, p + d1.normalized() * k
        path += [q0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + q1 * t ** 2 for t in (j / (nb - 1) for j in range(nb))]
    m, v, u = len(path), [], None
    for i, p in enumerate(path):
        a = path[i - 1] if (closed or i) else p
        b = path[(i + 1) % m] if (closed or i < m - 1) else p
        d = (b - a).normalized()
        u = _uw(d)[0] if u is None else (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        v += [p + (u * math.cos(2 * math.pi * j / seg) + w * math.sin(2 * math.pi * j / seg)) * r for j in range(seg)]
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) % m * seg + (j + 1) % seg, (i + 1) % m * seg + j)
         for i in range(m if closed else m - 1) for j in range(seg)]
    if not closed:
        f += [tuple(range(seg)), tuple(range((m - 1) * seg, m * seg))]
    return mesh(name, parent, v, f, material, True)


def ring(name, parent, r0, r1, y0, y1, material, seg=64):
    return revolve(name, parent, (0, 0, 0), AX, [(y0, r0), (y0, r1), (y1, r1), (y1, r0)], material, seg)


def dark_front(*names):
    """Muck-chamber side of a part in steel_dark; the crew side keeps its own paint."""
    for nm in names:
        me = bpy.data.objects[nm].data
        me.materials.append(mat("steel_dark"))
        for q in me.polygons:
            if q.normal.y < -0.5:
                q.material_index = 1


def ycyl(name, parent, c, y0, y1, r, material, seg=18, r1=None):
    return cyl(name, parent, (c[0], y0, c[1]), (c[0], y1, c[1]), r, material, seg, r1)


def yring(name, parent, c, y0, y1, r0, r1, material, seg=32):
    return revolve(name, parent, (c[0], 0, c[1]), AX, [(y0, r0), (y0, r1), (y1, r1), (y1, r0)], material, seg)


# ---- lettering ------------------------------------------------------------------------------------------------
# centre lines on a unit cell; each letter: (first y, last y, strokes). Stations read off the unwrapped photo.
_P = [(0, 1), (.80, 1), (1, .84), (1, .60), (.82, .44), (.07, .44), (.07, 0)]
LETTERS = [
    (4.05, 4.42, [_P]),
    (4.46, 4.87, [_P, [(.52, .27), (1, 0)]]),
    (4.89, 5.25, [[(0, 1), (0, .22), (.19, 0), (.81, 0), (1, .22), (1, 1)]]),
    (5.28, 5.58, [[(1, 1), (.05, 1), (.05, 0)], [(.42, .47), (.92, .47)]]),
    (5.61, 6.01, [_P, [(.52, .27), (1, 0)]]),
    (6.03, 6.40, [[(0, .40), (0, .80), (.19, 1), (.81, 1), (1, .80), (1, .60)],
                  [(1, .38), (1, .20), (.81, 0), (.19, 0), (0, .20), (0, .18)]]),
    (6.45, 6.80, [[(1, 1), (.19, 1), (0, .80), (0, .20), (.19, 0), (1, 0)]]),
    (6.84, 7.12, [[(0, 1), (0, 0)], [(.98, 1), (.46, .52), (1, 0)]]),
    (7.29, 7.65, [[(1.02, .22), (.0, .22), (.62, 1), (.74, 1), (.74, .46)], [(.74, .02), (.74, -.09)]]),
]
LET_V0, LET_H, LET_T = math.radians(8.5) * R, 0.315, 0.064


def lettering(parent):
    v, f = [], []
    h = LET_T / 2

    def wrap(u, w, r):
        t = w / R
        return Vector((r * math.cos(t), u, r * math.sin(t)))

    for y0, y1, strokes in LETTERS:
        for st in strokes:
            p = [Vector((y0 + h + x * (y1 - y0 - LET_T), LET_V0 + h + z * (LET_H - LET_T))) for x, z in st]
            n = len(p)
            dirs = [(p[i + 1] - p[i]).normalized() for i in range(n - 1)]
            nor = [Vector((-d.y, d.x)) for d in dirs]
            off = []
            for i in range(n):
                a, b = nor[max(i - 1, 0)], nor[min(i, n - 2)]
                m = (a + b).normalized()
                off.append(m * min(h / max(m.dot(a), 0.2), 1.9 * h))
            # square ends
            p[0] = p[0] - dirs[0] * (h if n > 2 else h * .6)
            p[-1] = p[-1] + dirs[-1] * (h if n > 2 else h * .6)
            left, right = [], []
            for i in range(n - 1):
                k = max(1, math.ceil((p[i + 1] - p[i]).length / 0.07))
                for j in range(k + (i == n - 2)):
                    t = j / k
                    left.append((p[i] + off[i]).lerp(p[i + 1] + off[i + 1], t))
                    right.append((p[i] - off[i]).lerp(p[i + 1] - off[i + 1], t))
            b = len(v)
            for l, r in zip(left, right):
                v += [wrap(*l, R - .002), wrap(*l, R + .004), wrap(*r, R + .004), wrap(*r, R - .002)]
            for i in range(len(left) - 1):
                q = b + i * 4
                f += [(q + k, q + (k + 1) % 4, q + 4 + (k + 1) % 4, q + 4 + k) for k in range(4)]
            e = b + (len(left) - 1) * 4
            f += [(b, b + 1, b + 2, b + 3), (e, e + 1, e + 2, e + 3)]
    mesh("lettering", parent, v, f, "decal_black")


# ---- outer shells ---------------------------------------------------------------------------------------------
def crinkle(t, y, seed):
    """Deterministic wrinkle height 0..1 for the rubber band: long hoop folds, broken up around the hoop."""
    k = (math.sin(52 * y + 1.6 * math.sin(5 * t + seed) + .9 * math.sin(13 * t + 2 * seed)) * .5
         + math.sin(97 * y + 2.6 * math.sin(9 * t + 3 * seed) + 11 * t) * .3
         + math.sin(29 * t + 31 * y + seed) * .2)
    return max(0.0, min(1.0, .5 + .6 * k))


def rubber_sleeve(name, parent, y0, y1, r_out, r_in, amp, rows, seed, seg=112, ys=None):
    """Lathed sleeve with a crinkled outside. r_out / r_in are functions of y."""
    v, f = [], []
    n = rows + 3
    ys = y0 + (y1 - y0) / rows if ys is None else ys        # ys: where the fine rows start
    for i in range(seg):
        t = 2 * math.pi * i / seg
        prof = []
        for k in range(rows + 1):
            y = y0 if k == 0 else ys + (y1 - ys) * (k - 1) / (rows - 1)
            edge = min(1.0, 4 * min(k, rows - k) / rows)
            prof.append((y, r_out(y) + amp * edge * crinkle(t, y, seed)))
        prof += [(y1, r_in(y1)), (y0, r_in(y0))]
        v += [(r * math.cos(t), y, r * math.sin(t)) for y, r in prof]
    for i in range(seg):
        for k in range(n):
            f.append((i * n + k, i * n + (k + 1) % n, (i + 1) % seg * n + (k + 1) % n, (i + 1) % seg * n + k))
    mesh(name, parent, v, f, "seal_black", True)


def lift_lug(parent, tag, a_in, y_in, a_out, y_out):
    """Upright red pad-eye radiating from the crown pick point: rounded tall end with the eye inboard, blunt low end outboard."""
    p, q = pol(a_in, R, y_in), pol(a_out, R, y_out)
    d = Vector((q.x - p.x, q.y - p.y, 0))
    L = d.length
    d.normalize()
    side, th = Vector((-d.y, d.x, 0)), .022
    skin = lambda t: math.sqrt(max(0, R * R - (p.x + d.x * t) ** 2)) - .012
    n = 8
    base = [(L * i / n, skin(L * i / n)) for i in range(n + 1)]
    z0 = skin(0)
    top = [(L, skin(L) + .055), (L * .93, skin(L * .93) + .075), (.17, z0 + .165), (.13, z0 + .188), (.08, z0 + .196), (.035, z0 + .186), (.005, z0 + .155), (-.012, z0 + .10)]
    o = [Vector((p.x, p.y, 0)) + d * t + Vector((0, 0, z)) for t, z in base + top]
    m = len(o)
    # stay clear of the articulation band behind the rear pair
    v = [c + side * s for s in (-th, th) for c in o]
    f = [tuple(range(m)), tuple(range(m, 2 * m))] + [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)]
    mesh(f"{tag}_p", parent, v, f, "red", bevel=.004)
    eye = Vector((p.x, p.y, 0)) + d * .085 + Vector((0, 0, z0 + .118))
    for s in (-1, 1):
        cyl(f"{tag}_e{s}", parent, eye + side * s * (th - .002), eye + side * s * (th + .008), .056, "red", 20)
        cyl(f"{tag}_h{s}", parent, eye + side * s * (th + .006), eye + side * s * (th + .0095), .034, "white_dirty", 18)


def front_skin(ctx):
    k = node("FrontSkin", ctx.front, (0, 0, 0), role="skin")
    g = 0.010                                                # grooves have square walls so the skin shades flat between them
    revolve("fs_shell", k, (0, 0, 0), AX, [
        (.756, RI), (.756, R - .004), (.761, R),
        (1.874, R), (1.874, R - .003), (1.880, R - .003), (1.880, R),
        (3.225, R), (3.225, R - g), (3.240, R - g), (3.240, R - .002), (3.300, R - .002), (3.300, RI)], "white", 112)
    for i, (y, w, r) in enumerate(((3.2255, .014, R - g + .0035),)):
        revolve(f"fs_groove{i}", k, (0, 0, 0), AX, [(y, r), (y + w, r), (y + w / 2, r - .012)], "seal_black", 112)

    # stitch welds along the lower plate seams, plus two mounting pads on the panel line
    w = Batch("fs_weld", k, "grey_light")
    bead = Batch("fs_bead", k, "white")                       # bright stitch beads on the upper seam, dull ones below
    for a in (-36, -46, 216, 226):
        for i in range(21):
            y = .92 + i * .11
            (bead if a in (-36, 216) else w).block(a, R - .003, R + .0075, y, y + .075, -.010, .010)
    bead.emit()
    for a in (22, 158, 66, 114):
        w.block(a, R - .003, R + .004, 1.80, 1.96, -.011, .011)
    w.emit()

    lugs = node("LiftLugs", ctx.front, (0, 0, 0), role="transport")          # bolted on for lifting only: hidden in the tunnel
    for sgn in (1, -1):
        m = (lambda a: a) if sgn > 0 else (lambda a: 180 - a)
        for i, (a_in, y_in, a_out, y_out) in enumerate(((74, 1.52, 62, 1.17), (71, 2.60, 58, 2.86))):
            lift_lug(lugs, f"ll{sgn}{i}", m(a_in), y_in, m(a_out), y_out)

    lug = Batch("fs_side_lug", k, "white")
    for a in (-35, 215):
        side_lug(lug, a, 2.72)
    lug.emit()
    plugs(k, "fs", [(90, y) for y in (1.05, 3.05)])

    # front half of the articulation band: outer sleeve, slides over the ball sleeve on the tail skin
    rubber_sleeve("band_front", k, 3.301, 3.655, lambda y: 2.0850, lambda y: 2.0815, .0130, 11, 1.3)


def side_lug(b, a, y):
    """Small white cast lug low on the side: a wedge with a flat top."""
    v = [pol(a, r, yy, t) for r, dy, dt in ((R - .006, .085, .05), (R + .052, .035, .018)) for yy, t in
         ((y - dy, -dt), (y + dy, -dt), (y + dy, dt), (y - dy, dt))]
    b.add(v, [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])


def plugs(parent, tag, spots):
    """Recessed threaded plugs: dark well inside a thin machined rim."""
    dark, rim = Batch(tag + "_plug", parent, "carbide"), Batch(tag + "_plugrim", parent, "grey_light")
    for a, y in spots:
        p, d = pol(a, R, y), er(a)
        u, w = _uw(d)
        dark.bolt(p, d, .040, .0032, 12)
        rim.bolt(p, d, .014, .006, 6)
        n = 10
        v = [p + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r + d * h
             for i in range(n) for r, h in ((.038, -.004), (.038, .006), (.052, .005), (.052, -.004))]
        rim.add(v, [(i * 4 + q, i * 4 + (q + 1) % 4, (i + 1) % n * 4 + (q + 1) % 4, (i + 1) % n * 4 + q)
                    for i in range(n) for q in range(4)])
    dark.emit(), rim.emit()


def tail_skin(ctx):
    k = node("TailSkin", ctx.mid, (0, 0, 0), role="skin")
    revolve("ts_shell", k, (0, 0, 0), AX, [
        (3.830, RI), (3.830, R), (7.937, R), (7.937, R - .004), (7.953, R - .004), (7.953, R),
        (10.96, R), (10.985, R - .010), (10.985, RI)], "white", 112)
    w = Batch("ts_weld", k, "grey_light")
    for i in range(40):
        w.arc(R - .006, R + .002, i * 9, i * 9 + 5.6, 7.939, 7.951)
    for a in (-24, 90, 204):                                  # longitudinal plate seams of the tail can
        for i in range(25):
            w.block(a, R - .003, R + .002, 8.05 + i * .115, 8.05 + i * .115 + .08, -.005, .005)
    w.emit()
    lug = Batch("ts_side_lug", k, "white")
    for a in (-31, 211):
        for y in (4.23, 7.46, 8.33):
            side_lug(lug, a, y)
    lug.emit()
    plugs(k, "ts", [(a, y) for a, y0 in ((59, 4.60), (56, 6.75)) for a, y in ((a, y0), (180 - a, y0))]
          + [(33, 8.60), (147, 8.60), (90, 5.6)])
    lettering(k)

    # rear half of the band: a slice of a ball centred on the steer pivot, so it stays inside the front sleeve at any
    # steer angle, and is long enough to stay covered when the joint opens 0.15 m
    ball = lambda rr: (lambda y: math.sqrt(rr * rr - (y - YP) ** 2))
    rubber_sleeve("band_rear", k, 3.13, 3.850, ball(2.066), ball(2.052), .0085, 10, 4.1, ys=3.56)


# ---- bulkhead and main drive ----------------------------------------------------------------------------------
def gear(name, parent, c, y0, y1, r_pitch, n, r_other, material, phase=0.0, internal=False):
    """Spur gear about Y. r_other = bore (external) or outside radius (internal). phase = angle of a tooth centre, rad."""
    ad, de = (-MODULE, MODULE * 1.15) if internal else (MODULE, -MODULE * 1.15)
    v, f = [], []
    p = 2 * math.pi / n
    for i in range(n):
        t = phase + i * p
        pts = [(t - .27 * p, r_pitch + de), (t - .13 * p, r_pitch + ad), (t + .13 * p, r_pitch + ad),
               (t + .27 * p, r_pitch + de), (t - .27 * p, r_other)]
        for y in (y0, y1):
            v += [(c[0] + r * math.cos(q), y, c[1] + r * math.sin(q)) for q, r in pts]
    for i in range(n):
        a, b = i * 10, (i + 1) % n * 10
        for o in (0, 5):
            f.append((a + o, a + o + 1, a + o + 2, a + o + 3, b + o, b + o + 4, a + o + 4))
        for q in range(3):
            f.append((a + q, a + q + 1, a + q + 6, a + q + 5))
        f += [(a + 3, b, b + 5, a + 8), (a + 4, b + 4, b + 9, a + 9)]
    mesh(name, parent, v, f, material)


def main_drive(ctx):
    fr = ctx.front
    rot = joint("MainDrive_Ring_spin", fr, (0, 1.03, 0), "continuous", (0, 0, 1), role="main_drive",
                mimic="Cutterhead_spin", ratio=1.0)
    gear("md_ring", rot, (0, 0), 1.005, 1.155, R_RING, Z_RING, 1.80, "steel", 0, True)
    ring("md_drum", rot, 1.715, 1.785, .735, 1.010, "grey", 96)
    b = Batch("md_drum_bolts", rot, "steel_dark")
    b.circle(24, 1.75, 1.155, 1, .017, .02)
    for i in range(16):
        b.bolt(pol(i * 22.5 + 4, 1.785, .86), er(i * 22.5 + 4), .020, .009)
    b.emit()

    # drive dogs: carry the torque from the drum into the four cutterhead support arms (parts/cutterhead.py, 14.4 deg + 90k)
    dog = Batch("md_dogs", rot, "grey")
    for k in range(4):
        dog.block(14.4 + 90 * k, 1.345, 1.72, .74, .84, -.11, .11)
        for t in (-.09, .09):
            dog.block(14.4 + 90 * k, 1.58, 1.72, .838, .95, t - .015, t + .015)
    dog.emit()
    # fixed centre bearing seat behind the cutterhead flange (r 0.80-1.14, y to 1.095), open over the screw inlet
    arc_plate("md_seat", fr, .90, 1.16, -58, 238, 1.125, 1.252, "grey", 48)
    arc_plate("md_seat1", fr, .94, 1.12, -57, 237, 1.099, 1.127, "steel", 48)

    # fixed bearing housing: seal carrier in front, race ring, inspection windows between the wall segments
    revolve("md_seal", fr, (0, 0, 0), AX, [(.80, 1.800), (.80, 1.835), (.845, 2.056), (.885, 2.056), (.885, 1.800)],
            "steel_dark", 72)
    ring("md_race0", fr, 1.812, 1.90, .93, 1.00, "steel_dark", 64)
    ring("md_race1", fr, 1.812, 1.90, 1.15, 1.252, "steel_dark", 64)
    hs = Batch("md_wall", fr, "white_dirty")
    for i in range(16):
        hs.arc(1.90, 1.955, i * 22.5 - 7, i * 22.5 + 7, .884, 1.252, 3)
    hs.emit()
    # inner housing over the pinions, open at the bottom where the muck reaches the screw
    arc_plate("md_cover", fr, 1.249, 1.60, -60, 240, .975, .995, "steel_dark", 60)
    arc_plate("md_inner", fr, 1.249, 1.263, -60, 240, .990, 1.252, "steel_dark", 60)
    b = Batch("md_cover_bolts", fr, "steel_dark")
    for r in (1.285, 1.575):
        b.circle(20, r, .975, -1, .013, .012, a0=-58, a1=238)
    hb = Batch("md_end", fr, "steel_dark")
    for a in (-59, 239):
        hb.block(a, 1.249, 1.60, .990, 1.252, -.012, .012)
    hb.emit(), b.emit()

    for i, a in enumerate(MOTOR_ANGLES):
        motor(ctx, i + 1, a)


def motor(ctx, no, a):
    fr, nm = ctx.front, f"md{no:02d}"
    cx, cz = R_MOTOR * math.cos(math.radians(a)), R_MOTOR * math.sin(math.radians(a))
    c = (cx, cz)
    sx = 1 if cx > 0 else -1
    j = joint(f"MainDrive_{no:02d}_spin", fr, (cx, 1.62, cz), "continuous", (0, 0, 1), role="main_drive",
              mimic="Cutterhead_spin", ratio=Z_RING / Z_PIN)
    # pinion meshes with the ring gear at rest: its tooth gap sits where the nearest ring tooth is
    t = math.radians(a)
    pr = 2 * math.pi / Z_RING
    delta = round(t / pr) * pr - t
    gear(nm + "_pinion", j, c, 1.010, 1.150, R_PIN, Z_PIN, .06, "chrome", t + delta * Z_RING / Z_PIN + math.pi / Z_PIN)
    ycyl(nm + "_shaft", j, c, 1.000, 1.70, .062, "steel", 12)
    ycyl(nm + "_coup0", j, c, 1.575, 1.612, .135, "steel", 16)
    ycyl(nm + "_coup1", j, c, 1.628, 1.665, .135, "steel", 16)
    ycyl(nm + "_coupr", j, c, 1.612, 1.628, .125, "rubber", 12)
    m = Batch(nm + "_mark", j, "yellow")
    m.block(a, R_MOTOR + .128, R_MOTOR + .139, 1.577, 1.663, -.016, .016)
    m.emit()
    b = Batch(nm + "_cbolts", j, "steel_dark")
    b.circle(6, .10, 1.665, 1, .015, .016, c)
    b.emit()

    # fixed: flange, planetary gearbox, open lantern, motor
    ycyl(nm + "_flange", fr, c, 1.30, 1.345, .232, "grey_light", 24)
    b = Batch(nm + "_bolts", fr, "steel_dark")
    b.circle(10, .212, 1.345, 1, .014, .014, c)
    revolve(nm + "_gear", fr, (cx, 0, cz), AX, [(1.34, .185), (1.40, .185), (1.40, .200), (1.425, .200), (1.425, .180),
            (1.495, .180), (1.495, .200), (1.52, .200), (1.52, .072), (1.34, .072)], "white_dirty", 20)
    for k in range(4):
        q = math.radians(a + 45 + 90 * k)
        p = (cx + .172 * math.cos(q), cz + .172 * math.sin(q))
        ycyl(f"{nm}_post{k}", fr, p, 1.515, 1.735, .021, "white_dirty", 6)
    revolve(nm + "_body", fr, (cx, 0, cz), AX, [(1.72, 0.0), (1.72, .205), (1.755, .205), (1.755, .192), (2.30, .192),
            (2.30, .205), (2.335, .205), (2.37, .152), (2.72, .152), (2.80, .140), (2.815, .125), (2.815, 0.0)], "motor_blue", 18)
    b.circle(6, .178, 2.335, 1, .012, .02, c)
    fins = Batch(nm + "_fins", fr, "motor_blue")
    for k in range(10):
        q = 2 * math.pi * k / 10
        ex = Vector((math.cos(q), 0, math.sin(q)))
        ty = Vector((-math.sin(q), 0, math.cos(q)))
        o = Vector((cx, 0, cz))
        pts = [o + ex * r + ty * s + Vector((0, y, 0)) for r in (.185, .204) for y in (1.77, 2.285) for s in (-.007, .007)]
        fins.add(pts, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    fins.emit()
    cap = "motor_green" if no in (2, 3, 6) else "motor_blue"
    ycyl(nm + "_cap", fr, c, 2.812, 2.850, .118, cap, 18, .105)
    b.emit()

    # terminal box facing the crawl space with two big plugs, cables dropping and running aft to the frame
    jx = cx - sx * .245
    box(nm + "_jb", fr, (jx, 2.02, cz + .02), (.135, .40, .22), "motor_blue", .012)
    box(nm + "_jbl", fr, (jx - sx * .072, 2.02, cz + .05), (.012, .34, .13), "white_dirty", .003)
    text(nm + "_tag", fr, f"MD{(no + 1) // 2}{'AB'[(no + 1) % 2]}", .075,
         to_world=lambda u, v: (jx - sx * .0795, 2.02 - sx * (u - .085), cz + .025 + v))
    for k, y in enumerate((1.92, 2.12)):
        px = jx - sx * .012
        col = ("motor_green", "motor_blue")[(k + no) % 2]
        cyl(f"{nm}_pl{k}h", fr, (px, y, cz - .085), (px, y, cz - .13), .058, "motor_blue", 10)
        cyl(f"{nm}_pl{k}", fr, (px, y, cz - .13), (px, y, cz - .265), .056, col, 10, .042)
        cyl(f"{nm}_pl{k}g", fr, (px, y, cz - .265), (px, y, cz - .30), .047, "grey_light", 8)
        box(f"{nm}_pl{k}lv", fr, (px - sx * .045, y, cz - .108), (.07, .085, .012), "motor_blue", 0)
        # low motors: the cable turns aft early so it clears the screw casing
        drop = .40 + .05 * k
        end_a = a - 15 * sx if abs(a % 180) > 1 else a
        e = pol(end_a + (3 if k else -3), 1.745, Y_WEB0 + .01)
        pipe(f"{nm}_pl{k}c", fr, [(px, y, cz - .29), (px, y + .01, cz - drop), (px + sx * .06, y + .20, cz - drop - .03),
                                  (e.x, Y_WEB0 - .10, e.z), e], .021, "hose", 7, .09)


def bulkhead(ctx):
    fr, y0, y1 = ctx.front, S["y_bulkhead"], 1.30
    scz = -1.147
    door_z, door_r = .14, .43
    plate("bh_plate", fr, circle(2.054, 96), y0, y1, "white_dirty", [circle(.602, 40, (0, scz)), circle(door_r - .02, 36, (0, door_z))])
    dk, st = Batch("bh_bolts", fr, "steel_dark"), Batch("bh_bolts2", fr, "steel")
    # screw inlet collar
    yring("bh_collar", fr, (0, scz), y1 - .004, 1.352, .600, .690, "grey", 40)
    # the screw swings with the mid shield (up to 0.17 m here at full yaw + pitch): wide hole, closed by a rubber gaiter
    revolve("bh_gaiter", fr, (0, 0, scz), AX, [(1.262, .605), (1.300, .605), (1.338, .545), (1.318, .499), (1.300, .499), (1.310, .540)], "rubber", 32)
    st.circle(28, .645, 1.352, 1, .019, .020, (0, scz))
    # man door: seat ring, dished door, hinge arms, dog bolts
    yring("bh_seat", fr, (0, door_z), 1.23, 1.335, door_r - .03, door_r + .085, "white_dirty", 48)
    revolve("bh_door", fr, (0, 0, door_z), AX, [(1.245, 0.0), (1.245, door_r - .032), (1.338, door_r - .032), (1.338, door_r + .055), (1.365, door_r + .055),
            (1.365, door_r - .06), (1.39, door_r - .16), (1.40, 0.0)], "white_dirty", 48)
    st.circle(24, door_r + .024, 1.365, 1, .017, .022, (0, door_z), a0=7.5, a1=367.5)
    for dz in (-.20, .20):
        box(f"bh_hinge{dz}", fr, (.29, 1.425, door_z + dz), (.50, .035, .07), "white_dirty", .008)
        cyl(f"bh_hpin{dz}", fr, (.555, 1.40, door_z + dz - .07), (.555, 1.40, door_z + dz + .07), .030, "steel", 12)
        box(f"bh_hlug{dz}", fr, (.575, 1.34, door_z + dz), (.07, .10, .09), "white_dirty", .006)
    pipe("bh_handle", fr, [(-.24, 1.39, door_z - .12), (-.24, 1.46, door_z - .12), (-.24, 1.46, door_z + .12), (-.24, 1.39, door_z + .12)], .012, "steel", 8, .03)
    ycyl("bh_port", fr, (-.05, door_z + .02), 1.395, 1.43, .075, "grey", 20)
    dk.circle(8, .058, 1.43, 1, .009, .010, (-.05, door_z + .02))

    # box arch over the door, radial stiffeners between the motors
    arc_plate("bh_arch", fr, .78, .86, -16, 196, y1 - .004, 1.50, "white_dirty", 40, center=(0, .10))
    arc_plate("bh_archcap", fr, .74, .90, -16, 196, 1.50, 1.525, "white_dirty", 40, center=(0, .10))
    dk.circle(22, .885, 1.525, 1, .012, .012, (0, .10), -12, 192)
    rib = Batch("bh_ribs", fr, "white_dirty")
    for a in (90, 74, 106, 41, 139, 11, 169, -19, 199):
        r0 = .93 if 60 < a < 120 else .86
        rib.block(a, r0, 2.05, y1 - .004, 1.50, -.014, .014)
        rib.block(a, r0 + .06, 2.05, 1.50, 1.518, -.045, .045)
    for a in (-52, 232):
        rib.block(a, 1.50, 2.05, y1 - .004, 1.45, -.014, .014)
    rib.emit()
    dk.circle(40, 2.012, y1, 1, .014, .014)

    # pressure cells with cables, ports and soil-conditioning lines
    for i, a in enumerate((82, 98, -50, 230, 18.5, 161.5)):
        r = (1.22, 1.22, 1.80, 1.80, 1.80, 1.80)[i]
        p = pol(a, r, 0)
        c = (p.x, p.z)
        ycyl(f"bh_pc{i}", fr, c, y1 - .004, 1.325, .075, "steel", 16)
        dk.circle(6, .058, 1.325, 1, .009, .010, c)
        ycyl(f"bh_pcb{i}", fr, c, 1.32, 1.42, .030, "steel_dark", 10)
        q = pol(a + (6 if a > 90 or a < 0 else -6), r + .11, 1.36)
        pipe(f"bh_pcc{i}", fr, [(p.x, 1.415, p.z), (p.x, 1.47, p.z), (q.x, 1.47, q.z), (q.x, y1, q.z)], .008, "yellow", 6, .04)
    for i, (x, z) in enumerate(((-.17, 1.13), (.17, 1.13), (.0, 1.66), (-.33, 1.62), (.33, 1.62))):
        ycyl(f"bh_port{i}", fr, (x, z), y1 - .004, 1.33, .062, "grey", 14)
        dk.circle(6, .045, 1.33, 1, .008, .009, (x, z))
    for i, r in enumerate((1.80, 1.86, 1.92)):                # foam / grease rails around the crown with drops to the wall
        y = 1.56 + .012 * i
        pts = [pol(a, r, y) for a in range(47, 134, 6)]
        pipe(f"bh_rail{i}", fr, [pol(47, r, y1)] + pts + [pol(131, r, y1)], .013, ("steel", "steel_dark", "hose_red")[i], 6, nb=1)
    for i, a in enumerate((62, 82, 98, 118)):
        p = pol(a, 1.86, 1.575)
        box(f"bh_valve{i}", fr, p, (.07, .075, .07), "steel", .01, (0, -math.radians(a), 0))
        h = pol(a, 1.80, 1.63)
        cyl(f"bh_valveh{i}", fr, p, (p.x, 1.655, p.z), .010, "steel", 6)
        box(f"bh_valvel{i}", fr, (p.x, 1.655, p.z), (.10, .012, .022), "red", .003, (0, -math.radians(a), 0))
    dk.emit(), st.emit()
    dark_front("bh_plate", "bh_seat", "bh_door", "bh_collar")


def front_frame(ctx):
    """Rear ring frame of the front shield, cabinets and covers around the crawl space."""
    fr = ctx.front
    ring("ff_web", fr, 1.70, 2.055, Y_WEB0, Y_WEB0 + .06, "white_dirty", 72)
    ring("ff_rim", fr, 1.690, 1.715, Y_WEB0 - .05, Y_WEB0 + .11, "white_dirty", 72)
    b = Batch("ff_bolts", fr, "steel_dark")
    b.circle(48, 2.015, Y_WEB0 + .06, 1, .014, .014)
    gus = Batch("ff_gus", fr, "white_dirty")
    for i in range(12):
        gus.block(30 * i, 1.72, 2.05, Y_WEB0 + .055, Y_WEB0 + .20, -.011, .011)
        gus.block(30 * i + 4, 1.98, 2.055, 1.32, Y_WEB0, -.012, .012)
    # cable glands where the motor cables pass the web
    for a in MOTOR_ANGLES:
        s = 1 if math.cos(math.radians(a)) > 0 else -1
        for d in (-3, 3):
            b.bolt(pol(a - 15 * s + d, 1.745, Y_WEB0 - .035), (0, 1, 0), .030, .034, 8)
    gus.emit(), b.emit()

    # control cabinets hung from the crown either side of the walkway, each with a clear lid and latches
    for i, a in enumerate((78, 102)):
        s = 1 if a < 90 else -1
        cx, cz = s * .47, 1.50
        rot = (0, s * .35, 0)
        box(f"ff_cab{i}", fr, (cx, 2.06, cz), (.46, .62, .20), "white_dirty", .014, rot)
        n = Matrix.Rotation(rot[1], 3, "Y") @ Vector((0, 0, -1))
        box(f"ff_lid{i}", fr, Vector((cx, 2.06, cz)) + n * .104, (.38, .52, .014), "glass", .004, rot)
        box(f"ff_cabm{i}", fr, (cx * 1.03, 2.06, cz + .22), (.06, .40, .30), "grey", .006, rot)
    # perforated guards (the white punched plates in the crawl-space frames)
    for i, (x, z, w, h) in enumerate(((.0, 1.40, .24, .40), (.88, .52, .22, .40), (-.88, .52, .22, .40))):
        hs = [[(x + (u - 1.5) * w * .22 + du, z + (v - 2) * h * .17 + dv) for du, dv in ((-.013, -.018), (.013, -.018), (.013, .018), (-.013, .018))]
              for u in range(4) for v in range(5)]
        plate(f"ff_perf{i}", fr, [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)],
              1.66, 1.668, "white", hs)
        for k, (u, v) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            ycyl(f"ff_perf{i}s{k}", fr, (x + u * (w / 2 - .02), z + v * (h / 2 - .02)), 1.30, 1.668, .008, "steel_dark", 6)
    # wall boxes and small-bore hydraulic lines beside the door, as in cm_25
    for s in (1, -1):
        box(f"ff_wall{s}", fr, (s * 1.0, 1.47, -.02), (.20, .34, .30), "white_dirty", .012)
        for k in range(5):
            z = -.24 - .055 * k
            pipe(f"ff_line{s}{k}", fr, [(s * 1.02, 1.30, z), (s * 1.02, 1.52 - .012 * k, z), (s * .74, 1.52 - .012 * k, z - .14),
                                        (s * .74, 1.30, z - .14)], .012, "steel", 5, .05)
            ycyl(f"ff_fit{s}{k}", fr, (s * 1.02, z), 1.30, 1.345, .021, "steel_dark", 6)
    lights(fr, "ff", [(60, 1.79, Y_WEB0 + .06), (120, 1.79, Y_WEB0 + .06), (0, 1.79, Y_WEB0 + .06), (180, 1.79, Y_WEB0 + .06)])


def lights(parent, tag, spots, half=.23):
    """Hoop-wise strip lights on an aft-facing web: grey tray, glowing tube, end clips."""
    h, l = Batch(tag + "_lh", parent, "grey"), Batch(tag + "_ll", parent, "lamp_white")
    for a, r, y in spots:
        h.block(a, r - .03, r + .03, y - .003, y + .022, -half - .02, half + .02)
        l.block(a, r - .016, r + .016, y + .02, y + .042, -half, half)
        for s in (-1, 1):
            h.block(a, r - .022, r + .022, y + .02, y + .046, s * (half - .02) - .012, s * (half - .02) + .012)
    h.emit(), l.emit()


# ---- articulation ---------------------------------------------------------------------------------------------
def articulation(ctx):
    for i in range(12):
        a = 75 + 30 * i                                      # 01 just left of the crown, clockwise from the rear
        p0, p1 = pol(a, RAM_R, RAM_Y0), pol(a, RAM_R, RAM_Y1)
        nm = f"ArticRam_{i + 1:02d}"
        ram(nm, ctx.front, p0, ctx.mid, p1, .072, stroke=.62, seg=14)
        for par, p, web, tag in ((ctx.front, p0, Y_WEB0 + .058, "a"), (ctx.mid, p1, Y_WEB1 + .002, "b")):
            s = 1 if p.y > web else -1
            for k, dx in enumerate((-.088, .088)):
                prof = [(web, p.z - .095), (web, p.z + .095), (p.y + s * .025, p.z + .055), (p.y + s * .058, p.z + .022),
                        (p.y + s * .058, p.z - .022), (p.y + s * .025, p.z - .055)]
                prism(f"{nm}_lug{tag}{k}", par, prof, p.x + dx - .012, p.x + dx + .012, "white_dirty", 0)
            cyl(f"{nm}_pin{tag}", par, (p.x - .112, p.y, p.z), (p.x + .112, p.y, p.z), .030, "steel_dark", 10)
        # short pigtails from the barrel: they ride on the barrel node
        nb = bpy.data.objects[f"{nm}_barrel"]
        q = -er(a) * .085
        cyl(f"{nm}_port", nb, p0 + Vector((0, .25, 0)) - er(a) * .06, p0 + Vector((0, .25, 0)) + q * 1.12, .018, "steel_dark", 8)
        cyl(f"{nm}_line", nb, p0 + Vector((0, .25, 0)) + q, p0 + Vector((0, .98, 0)) + q, .009, "steel_dark", 6)


# ---- mid shield -----------------------------------------------------------------------------------------------
def jack_angle(i):
    return 90 + 22.5 * i


def mid_frame(ctx):
    mid = ctx.mid
    # joint flange with its bolt circle, as on the opened shield joint
    ring("mf_flange", mid, 1.965, 2.055, 3.90, 3.96, "steel_dark", 64)
    dk = Batch("mf_bolts", mid, "steel_dark")
    lt = Batch("mf_bolts2", mid, "steel")
    lt.circle(48, 2.005, 3.90, -1, .019, .020)
    # main frame: takes the articulation rams in front and the jack feet behind
    ring("mf_web", mid, 1.64, 2.055, Y_WEB1, Y_WEB1 + .07, "white_dirty", 72)
    ring("mf_rim", mid, 1.622, 1.648, Y_WEB1 - .07, Y_WEB1 + .16, "white_dirty", 72)
    dk.circle(48, 1.70, Y_WEB1 + .07, 1, .015, .014)
    gus = Batch("mf_gus", mid, "white_dirty")
    for i in range(24):
        if i % 2 == 0:
            gus.block(15 * i, 1.65, 2.05, Y_WEB1 - .15, Y_WEB1 + .004, -.012, .012)
    # gland frame around the jack noses
    holes = [circle(.098, 10, (JACK_R * math.cos(math.radians(jack_angle(i))), JACK_R * math.sin(math.radians(jack_angle(i))))) for i in range(16)]
    plate("mf_gland", mid, circle(2.055, 72), Y_WEB2, Y_WEB2 + .06, "white_dirty", [circle(1.79, 64), *holes])

    # erector support ring (erector.py bolts its bearing to the inner face, r 1.50, and the aft face, y 6.88)
    ring("mf_erec", mid, 1.50, 1.70, 6.64, 6.86, "grey_light", 72)
    ring("mf_erecf", mid, 1.52, 1.74, 6.86, 6.885, "grey_light", 72)
    ring("mf_erecg", mid, 1.52, 1.74, 6.615, 6.64, "grey_light", 72)
    dk.circle(48, 1.62, 6.885, 1, .015, .015)

    ribs, slot, rail = Batch("mf_ribs", mid, "white"), Batch("mf_slots", mid, "carbide"), Batch("mf_rails", mid, "grey_light")
    for i in range(16):
        a = jack_angle(i) + 11.25
        ribs.block(a, 1.93, 2.054, Y_WEB1 + .06, 7.93, -.065, .065)
        ribs.block(a, 1.90, 1.932, Y_WEB1 + .06, 7.86, -.045, .045)
        # welded-in struts that carry the erector ring between the jacks
        ribs.block(a, 1.69, 1.935, 6.65, 6.85, -.022, .022)
        ribs.block(a, 1.76, 1.78, 6.63, 6.87, -.07, .07)
        for s in (-1, 1):
            for k in range(4):
                y = 4.85 + k * .76
                slot.block(a, 1.955, 1.990, y, y + .44, s * .0655 - .0035, s * .0655 + .0035)
            # low-profile guide strips in the ring-build area, clear of the lining (r 2.03)
            rail.block(a, 2.044, 2.063, 7.93, 10.40, s * .055 - .014, s * .055 + .014)
        for k in range(6):
            slot.block(a, 2.050, 2.0575, 8.02 + k * .39, 8.02 + k * .39 + .25, -.012, .012)
        for y in (5.1, 6.3, 7.35):
            dk.bolt(pol(a, 1.90, y), -er(a), .014, .012)
    ribs.emit(), slot.emit(), rail.emit(), gus.emit()

    # tail seal: three wire-brush rows on backing rings with grease between them
    for k in range(3):
        y = 10.60 + .135 * k
        br = Batch(f"ts_brush{k}", mid, "steel" if k % 2 == 0 else "rust")
        n = 36
        for i in range(n):
            a0 = 360 / n * i
            v = []
            for a in (a0 + .15, a0 + 360 / n - .15):
                v += [pol(a, 2.052, y), pol(a, 2.058, y + .02), pol(a + .25, 2.036, y + .115), pol(a + .25, 2.0325, y + .105)]
            br.add(v, [(0, 1, 2, 3), (4, 5, 6, 7)] + [(q, (q + 1) % 4, (q + 1) % 4 + 4, q + 4) for q in range(4)])
        br.emit()
    ring("ts_brushb", mid, 2.052, 2.0635, 10.58, 10.92, "steel_dark")
    ring("ts_grease", mid, 2.044, 2.0635, 10.45, 10.50, "white_dirty", 72)
    for i in range(36):
        dk.bolt(pol(i * 10, 2.044, 10.475), -er(i * 10), .011, .005)

    # hydraulics: two supply rails around the frame, a drop to every jack
    for k, (y, m) in enumerate(((4.80, "steel_dark"), (4.88, "hose_red"))):
        pipe(f"mf_rail{k}", mid, [pol(a, 1.735, y) for a in range(0, 360, 8)], .017, m, 6, nb=1, closed=True)
    for i in range(16):
        a = jack_angle(i)
        pipe(f"mf_drop{i}", mid, [pol(a - 1.2, 1.735, 4.80), pol(a - 1.2, 1.775, 4.80), pol(a - .4, JACK_R - .10, 4.74)], .013, "hose", 6, .03)
        pipe(f"mf_dropr{i}", mid, [pol(a + 1.6, 1.735, 4.88), pol(a + 1.6, 1.79, 4.95), pol(a, JACK_R - .108, 5.05), pol(a, JACK_R - .108, 6.55), pol(a, JACK_R - .085, 6.90)],
             .010, "steel_dark", 6, .04)
    # valve banks on the frame rim
    for n, a in enumerate((25, 155, -28, 208)):
        blk, sol = Batch(f"mf_vb{n}", mid, "grey_light"), Batch(f"mf_vs{n}", mid, "carbide")
        blk.block(a, 1.50, 1.626, 4.62, 4.80, -.30, .30)
        blk.block(a, 1.47, 1.50, 4.64, 4.78, -.27, .27)
        for k in range(6):
            t = -.235 + .094 * k
            sol.block(a, 1.405, 1.47, 4.645, 4.775, t - .032, t + .032)
            sol.block(a, 1.42, 1.46, 4.775, 4.845, t - .022, t + .022)
            pipe(f"mf_vh{n}{k}", mid, [pol(a, 1.56, 4.795, t), pol(a, 1.56, 4.90 + .012 * k, t), pol(a, 1.70, 4.95 + .012 * k, t * 1.05),
                                      pol(a, 1.735, 4.80 + .08 * (k % 2), t * 1.1)], .012, "hose", 6, .05)
            lt.bolt(pol(a, 1.56, 4.80, t), (0, 1, 0), .019, .025)
        blk.emit(), sol.emit()
    lights(mid, "mf", [(a, 1.76, Y_WEB1 + .07) for a in (55, 125, 5, 175)])
    # long strip lights on the ribs over the ring-build area and the crawl way
    h, l = Batch("mf_ribl_h", mid, "grey"), Batch("mf_ribl", mid, "lamp_white")
    for i in (0, 15, 3, 12):
        a = jack_angle(i) + 11.25
        for y in (5.35, 7.22):
            h.block(a, 1.872, 1.904, y, y + .60, -.032, .032)
            l.block(a, 1.856, 1.873, y + .03, y + .57, -.016, .016)
    h.emit(), l.emit()
    dk.emit(), lt.emit()


def thrust_jacks(ctx):
    mid = ctx.mid
    for i in range(S["n_jacks"]):
        thrust_jack(mid, i + 1, jack_angle(i))


def thrust_jack(mid, no, a):
    nm = f"ThrustJack_{no:02d}"
    n = f"tj{no:02d}"
    c = pol(a, JACK_R, 0)
    c = (c.x, c.z)
    yp, yb0, yb1 = 7.70, Y_WEB1 + .07, 7.25                   # shoe pivot, barrel foot, barrel nose
    er_, et_ = er(a), et(a)
    # fixed barrel: foot flange, tube, bolted gland that the rod slides through
    revolve(n + "_barrel", mid, (c[0], 0, c[1]), AX, [
        (yb0 - .004, 0.0), (yb0 - .004, .094), (Y_WEB2 + .058, .094), (Y_WEB2 + .058, .121),
        (Y_WEB2 + .10, .121), (Y_WEB2 + .10, .095), (yb1, .095), (yb1, 0.0)], "white_dirty", 16)
    b = Batch(n + "_gb", mid, "steel_dark")
    b.circle(6, .108, Y_WEB2 + .10, 1, .010, .012, c)
    b.emit()
    ycyl(n + "_wiper", mid, c, yb1 - .004, yb1 + .012, .084, "seal_black", 10)

    # rod reaches 2.30 m into the barrel at rest, so 0.6 m of overlap is left at 1.70 m stroke
    ex = joint(nm + "_extend", mid, (c[0], yp, c[1]), "prismatic", (0, 0, -1), 0, S["jack_stroke"], role="thrust", speed=.1)
    ycyl(n + "_rod", ex, c, yb1 - 2.30, yp - .015, .070, "chrome", 18)
    ycyl(n + "_ball", ex, c, yp - .075, yp - .045, .083, "steel_dark", 14)

    sh = joint(nm + "_shoe", ex, (c[0], yp, c[1]), "revolute", (et_.x, et_.z, 0), -4, 4, role="thrust", speed=5)

    def lp(r, y, t):
        return er_ * r + et_ * t + Vector((0, y, 0))
    # hub, trapezoid casting, pad plate; the pad face is at y 7.90
    revolve(n + "_hub", sh, (c[0], 0, c[1]), AX, [(yp - .03, .0), (yp - .03, .100), (yp + .005, .100), (yp + .005, .086), (yp + .05, .086), (yp + .05, .0)], "rust", 10)
    bb = Batch(n + "_hubb", sh, "steel_dark")
    for k in range(6):
        q = 2 * math.pi * (k + .5) / 6
        bb.bolt(lp(JACK_R + .091 * math.sin(q), yp - .03, .091 * math.cos(q)), (0, -1, 0), .008, .008)
    prof = [(.250, 7.852), (.250, 7.835), (.150, 7.765), (.105, 7.722)]
    v, f = [], []
    for r in (1.853, 1.997):
        v += [lp(r, y, t) for t, y in prof] + [lp(r, y, -t) for t, y in reversed(prof)]
    k = len(prof) * 2
    f = [tuple(range(k)), tuple(range(k, 2 * k))] + [(q, (q + 1) % k, (q + 1) % k + k, q + k) for q in range(k)]
    mesh(n + "_cast", sh, v, f, "rust")
    arc_plate(n + "_back", sh, 1.832, 2.020, a - 8.1, a + 8.1, 7.848, 7.874, "rust", 5)
    arc_plate(n + "_pad", sh, 1.836, 2.016, a - 8.0, a + 8.0, 7.872, 7.900, "grey_light", 5)
    for t in (-6.6, 6.6):
        bb.bolt(pol(a + t, 1.925, 7.848), (0, -1, 0), .012, .010)
    bb.emit()
    # safety chain from the casting ear down to the rod collar
    ch = Batch(n + "_chain", sh, "steel_dark")
    p0, p1 = lp(1.862, 7.80, .16), lp(1.872, 7.665, .055)
    for q in range(5):
        t = (q + .5) / 5
        pt = p0.lerp(p1, t) + (et_ * .045 + Vector((0, -.03, 0))) * math.sin(math.pi * t) - er_ * .012
        d = (p1 - p0).normalized() + (et_ * .9 * math.cos(math.pi * t))
        ch.link(pt, d, er_ if q % 2 else d.cross(er_), .046, .028, .005)
    ch.emit()


def build(ctx):
    random.seed(4)
    front_skin(ctx)
    tail_skin(ctx)
    bulkhead(ctx)
    main_drive(ctx)
    front_frame(ctx)
    articulation(ctx)
    mid_frame(ctx)
    thrust_jacks(ctx)
