"""ULTRA body: frame, bodywork, deck, rails, lamps and autonomy kit.

Coordinates marked in notes/ultra_body.md were triangulated from several photos
(tools/views/ultra_bundle.py). Metal add-on parts take the vehicle paint; the donor
side-by-side's fenders and hood stay black plastic, as on the real green vehicles.
"""
import math

import kit
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

V = Vector
PL, RB, SD, ST, AL = "plastic", "rubber", "steel_dark", "steel", "aluminium"


# ---------------------------------------------------------------- geometry helpers
def flip(p, s):
    return (p[0] * s, p[1], p[2])


def grid(name, par, rows, material, thick=None, bevel=0.0, smooth=False):
    """Skin over rows of points; `thick` (vector or per-row vectors) closes it into a solid."""
    n, m = len(rows), len(rows[0])
    top = [V(p) for r in rows for p in r]
    quads = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    if thick is None:
        return kit.mesh(name, par, top, quads, material, smooth, bevel)
    per = thick if isinstance(thick[0], (tuple, list)) else [thick] * n
    k = n * m
    bot = [top[i * m + j] + V(per[i]) for i in range(n) for j in range(m)]
    rim = [i * m for i in range(n)] + [(n - 1) * m + j for j in range(1, m)]
    rim += [i * m + m - 1 for i in range(n - 2, -1, -1)] + list(range(m - 2, 0, -1))
    f = quads + [tuple(k + a for a in reversed(q)) for q in quads]
    f += [(a, b, b + k, a + k) for a, b in zip(rim, rim[1:] + rim[:1])]
    return kit.mesh(name, par, top + bot, f, material, smooth, bevel)


def plate(name, par, pts, thick, material, bevel=0.0):
    """Flat or nearly flat polygon with a thickness vector."""
    n = len(pts)
    a = [V(p) for p in pts]
    v = a + [p + V(thick) for p in a]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return kit.mesh(name, par, v, f, material, False, bevel)


def holed(name, par, outer, holes, thick, material):
    """Flat plate with through holes; all loops are lists of coplanar points."""
    loops = [[V(p) for p in outer]] + [[V(p) for p in h] for h in holes]
    pts = [p for loop in loops for p in loop]
    tris = tessellate_polygon(loops)
    n, t = len(pts), V(thick)
    verts = pts + [p + t for p in pts]
    faces = [tuple(tri) for tri in tris] + [tuple(n + i for i in reversed(tri)) for tri in tris]
    k = 0
    for loop in loops:
        m = len(loop)
        faces += [(k + i, k + (i + 1) % m, k + (i + 1) % m + n, k + i + n) for i in range(m)]
        k += m
    return kit.mesh(name, par, verts, faces, material)


def bars(name, par, segs, w, h, normal, material):
    """Many straight rectangular bars in one mesh; w lies in the plane, h along `normal`."""
    nrm, v, f = V(normal).normalized(), [], []
    for a, b in segs:
        a, b = V(a), V(b)
        side = (b - a).normalized().cross(nrm) * (w / 2)
        k = len(v)
        v += [p + sg * side + t * nrm * h for p in (a, b) for t in (0, 1) for sg in (-1, 1)]
        f += [tuple(k + i for i in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    return kit.mesh(name, par, v, f, material)


def discs(name, par, centers, normal, r, h, material, seg=6, squash=1.0, up=(0, 0, 1)):
    """Many low studs (bolts, perforation dots) in one mesh."""
    nrm = V(normal).normalized()
    u = V(up) - nrm * V(up).dot(nrm)
    u.normalize()
    w, v, f = nrm.cross(u), [], []
    for c in centers:
        k, c = len(v), V(c)
        for t in (0, 1):
            v += [c + nrm * h * t + (w * math.cos(a) + u * squash * math.sin(a)) * r
                  for a in (2 * math.pi * i / seg for i in range(seg))]
        f += [tuple(range(k + seg, k + 2 * seg))]
        f += [(k + i, k + (i + 1) % seg, k + (i + 1) % seg + seg, k + i + seg) for i in range(seg)]
    return kit.mesh(name, par, v, f, material)


def ribbon(name, par, pts, normal, w, h, material):
    """Mitred strip through pts lying in the plane with `normal` (LED signatures)."""
    nrm, p = V(normal).normalized(), [V(q) for q in pts]
    v = []
    for i, q in enumerate(p):
        a = (p[i] - p[i - 1]).normalized() if i else (p[1] - p[0]).normalized()
        b = (p[i + 1] - p[i]).normalized() if i < len(p) - 1 else a
        n1, n2 = a.cross(nrm), b.cross(nrm)
        mit = (n1 + n2).normalized()
        d = mit * (w / 2 / max(0.5, mit.dot(n1)))
        v += [q - d, q + d, q + d + nrm * h, q - d + nrm * h]
    f = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(len(p) - 1) for j in range(4)]
    f += [(0, 1, 2, 3), tuple(4 * len(p) - 4 + j for j in range(4))]
    return kit.mesh(name, par, v, f, material)


def lerp(a, b, t):
    return V(a).lerp(V(b), t)


# ---------------------------------------------------------------- frame and belly
def frame(c, paint):
    belly = [(-1.62, .20), (-1.02, .27), (-.90, .62), (.60, .68), (.84, .60), (.90, .25), (1.88, .22)]
    v = [(s * x, y, z) for z in (.370, .392) for s in (1, -1) for y, x in belly]
    n = len(belly)
    f = [tuple(range(n)) + tuple(range(2 * n - 1, n - 1, -1)), tuple(range(2 * n, 3 * n)) + tuple(range(4 * n - 1, 3 * n - 1, -1))]
    ring = list(range(n)) + list(range(2 * n - 1, n - 1, -1))
    f += [(a, b, b + 2 * n, a + 2 * n) for a, b in zip(ring, ring[1:] + ring[:1])]
    kit.mesh("belly", c, v, f, PL)
    kit.box("tunnel", c, (0, -.12, .50), (1.28, 1.60, .20), SD, .01)
    for s in (1, -1):
        kit.tube("rail_main", c, [(s * .225, -1.72, .402), (s * .235, -1.15, .402), (s * .60, -.88, .440), (s * .60, .66, .440),
                                  (s * .245, .93, .402), (s * .215, 1.90, .402)], .024, SD, 8)     # passes under the half shafts
        kit.tube("rail_up", c, [(s * .255, -1.80, .560), (s * .262, -1.25, .568), (s * .262, -1.05, .568)], .018, SD, 8)
        kit.tube("rail_up_r", c, [(s * .262, 1.20, .568), (s * .255, 1.86, .568)], .018, SD, 8)
        kit.tube("front_up", c, [(s * .22, -1.66, .46), (s * .27, -1.60, .95), (s * .29, -1.05, 1.12)], .021, SD, 8)
        kit.tube("front_back", c, [(s * .27, -1.05, .44), (s * .29, -1.05, 1.12)], .021, SD, 8)
        kit.tube("front_diag", c, [(s * .27, -1.05, .52), (s * .26, -1.62, .92)], .016, SD, 8)
        kit.tube("rear_up", c, [(s * .29, 1.02, .44), (s * .50, .86, .95), (s * .55, .90, 1.24), (s * .55, 1.38, 1.25),
                                (s * .50, 1.40, 1.05), (s * .48, 1.36, .80), (s * .28, 1.33, .52)], .021, SD, 8, .10)
        kit.tube("rear_diag", c, [(s * .52, 1.40, 1.12), (s * .30, 1.86, 1.02), (s * .22, 1.90, .44)], .019, SD, 8)
        kit.box("tower", c, (s * .25, -1.33, .93), (.05, .16, .20), SD)
        kit.box("tower_r", c, (s * .37, 1.36, .98), (.08, .12, .14), SD)
    # bulkheads carrying the wishbone and radius-rod brackets
    for y in (-1.765, -1.285, 1.565, 1.663):
        for z, h in ((.368, .034), (.560, .030)):                    # open frame, not a slab: the photos show daylight here
            kit.box("arm_bulkhead", c, (0, y, z), (.550, .012, h), SD, .003)
        for s in (1, -1):
            kit.box("arm_gusset", c, (s * .262, y, .462), (.024, .030, .225), SD, .003)
    kit.box("trail_cross", c, (0, .970, .402), (.520, .050, .050), SD, .004)
    for s in (1, -1):                                                # shock tower tops
        kit.tube("tower_leg", c, [(s * .262, -1.18, .568), (s * .330, -1.36, 1.085), (s * .262, -1.56, .568)], .018, SD, 8, .05)
        kit.tube("tower_leg_r", c, [(s * .262, 1.22, .568), (s * .318, 1.10, 1.000), (s * .262, .96, .47)], .018, SD, 8, .05)
    kit.tube("tower_bar", c, [(.330, -1.36, 1.085), (-.330, -1.36, 1.085)], .018, SD, 8)
    kit.box("front_gusset", c, (0, -1.38, .88), (.46, .50, .05), SD)
    kit.box("radiator", c, (0, -1.60, .82), (.50, .05, .36), SD)
    kit.box("diff_skid", c, (0, -1.35, .43), (.44, .50, .05), SD)
    kit.box("steer_box", c, (.17, -1.16, .98), (.14, .16, .12), "paint_olive_dark")   # exposed bracketed module
    kit.box("steer_box_r", c, (.31, -1.17, .93), (.12, .13, .13), SD)


# ---------------------------------------------------------------- cargo deck and sides
DY0, DY1, DZ, DX = -.83, .655, .830, .715


def deck(c, paint):
    kit.box("deck_tray", c, (0, (DY0 + DY1) / 2, DZ - .035), (2 * DX - .02, DY1 - DY0, .05), paint, .004)
    panels = [(-.815, -.455), (-.415, .245), (.285, .640)]
    tracks = [-.665, -.225, .225, .665]
    holes = []
    for y0, y1 in panels:
        for a, b in zip(tracks, tracks[1:]):
            w = (b - a - .040)
            kit.box("slat", c, ((a + b) / 2, (y0 + y1) / 2, DZ - .006), (w, y1 - y0, .012), PL, .002)
        for x in tracks:
            kit.box("track", c, (x, (y0 + y1) / 2, DZ - .004), (.030, y1 - y0, .012), AL, .002)
            n = int((y1 - y0) / .030)
            holes += [(x, y0 + (i + .5) * (y1 - y0) / n, DZ + .0015) for i in range(n)]
    discs("track_slots", c, holes, (0, 0, 1), .0095, .001, RB, 4, 1.0, (1, 1, 0))
    seams = []
    for y in (-.435, .265):
        kit.box("seam", c, (0, y, DZ - .005), (2 * DX - .03, .036, .012), paint, .002)
        seams += [(x * .11, y, DZ + .001) for x in range(-6, 7)]
    seams += [(s * .695, y, DZ - .010) for s in (1, -1) for y in (-.78, -.62, -.30, -.10, .10, .42, .58)]
    discs("deck_bolts", c, seams, (0, 0, 1), .007, .005, SD)


def shackle(c, s, y):
    x = s * .735
    kit.box("shk_pad", c, (s * .722, y, .742), (.022, .060, .070), SD)
    kit.cyl("shk_lug", c, (s * .728, y, .760), (s * .752, y, .738), .016, SD, 10)
    kit.cyl("shk_pin", c, (x + s * .018, y - .040, .745), (x + s * .018, y + .040, .745), .0095, ST, 10)
    for e in (-1, 1):
        kit.cyl("shk_pin_end", c, (x + s * .018, y + e * .040, .745), (x + s * .018, y + e * .052, .745), .013, "glass_red", 10)
    pts = [(x + s * .018, y + .028, .748)]
    pts += [(x + s * .018, y + .036 * math.cos(a), .690 + .036 * math.sin(a) * 1.0) for a in (math.radians(d) for d in range(20, -201, -20))]
    pts += [(x + s * .018, y - .028, .748)]
    kit.tube("shk_bow", c, pts, .0085, ST, 8, .008)


def sides(c, paint):
    for s in (1, -1):
        X = lambda v: s * v
        # upper side box under the deck edge
        kit.box("side_box", c, (X(.690), -.115, .715), (.050, 1.43, .200), paint, .005)
        kit.box("side_lip", c, (X(.694), -.085, .820), (.062, 1.49, .014), paint, .003)
        for y in (-.642, .214):
            kit.box("strap", c, (X(.722), y, .712), (.016, .072, .216), paint, .003)
            kit.box("strap_cap", c, (X(.716), y, .822), (.032, .076, .012), paint, .002)
        kit.box("side_plaque", c, (X(.716), -.105, .705), (.004, .056, .060), RB, .001)
        discs("box_bolts", c, [(X(.714), y, z) for y in (-.80, -.42, -.24, .06, .30, .56) for z in (.640, .795)], (s, 0, 0), .007, .005, SD)
        for y in (-.515, .372):
            shackle(c, s, y)
        # lower box, set back slightly
        kit.box("low_box", c, (X(.680), -.165, .510), (.050, 1.25, .150), paint, .004)
        for y in (-.500, .285):
            kit.box("low_strap", c, (X(.708), y, .512), (.012, .080, .150), paint, .003)
            discs("low_strap_b", c, [(X(.713), y, z) for z in (.490, .530)], (s, 0, 0), .009, .006, ST)
        discs("low_bolts", c, [(X(.705), y, .515) for y in (-.68, -.58, -.33, .13)], (s, 0, 0), .008, .006, ST)
        kit.cyl("drain", c, (X(.704), -.735, .505), (X(.712), -.735, .505), .020, "paint_olive_dark", 14)
        kit.tube("mid_tube", c, [(X(.728), -.795, .606), (X(.728), .245, .610), (X(.728), .350, .672), (X(.728), .600, .810)], .0135, paint, 10, .05)
        kit.tube("low_tube", c, [(X(.722), -.745, .449), (X(.722), .420, .455)], .0165, paint, 10)
        for y in (-.70, -.25, .02, .38):
            kit.box("tube_tab", c, (X(.712), y, .452), (.030, .022, .040), paint, .002)
        for y in (-.775, -.560):                                    # over-centre latches
            for z in (.632, .572):
                kit.box("latch_plate", c, (X(.722), y, z), (.010, .026, .026), AL, .002)
            for e in (-.007, .007):
                kit.cyl("latch_link", c, (X(.742), y + e, .636), (X(.740), y + e, .568), .003, AL, 6)
        for y, z in ((.415, .720), (.500, .765)):
            kit.box("tube_clip", c, (X(.732), y, z), (.030, .016, .034), AL, .002, (math.radians(-28), 0, 0))
        # accessory receiver plate at mid span
        y0 = -.125
        for dy, w in ((-.072, .046), (.072, .046)):
            kit.box("recv_plate", c, (X(.735), y0 + dy, .507), (.014, w, .142), paint, .003)
        for z in (.560, .452):
            kit.box("recv_plate2", c, (X(.735), y0, z), (.014, .100, .036), paint, .002)
        kit.box("recv_tube", c, (X(.700), y0, .505), (.040, .090, .076), SD, .003)
        kit.box("recv_bore", c, (X(.7205), y0, .505), (.004, .064, .054), RB, .001)
        discs("recv_holes", c, [(X(.742), y0 + dy, z) for dy in (-.072, .072) for z in (.462, .507, .552)], (s, 0, 0), .012, .0015, RB, 10)
        for dy in (-.045, .045):
            kit.box("recv_ear", c, (X(.728), y0 + dy, .620), (.026, .020, .034), paint, .003)
            kit.cyl("recv_ring", c, (X(.728), y0 + dy - .012, .607), (X(.728), y0 + dy + .012, .607), .020, SD, 12)
        kit.box("skirt", c, (X(.690), -.18, .425), (.012, 1.20, .030), RB, .002)


def rails(c, paint):
    for s in (1, -1):
        top = [(s * .647, -1.285, 1.357), (s * .690, -.72, 1.357), (s * .722, .795, 1.354)]
        kit.tube("rail_top", c, top, .0245, paint, 14, .25)
        kit.cyl("rail_tip", c, (s * .6453, -1.307, 1.357), (s * .647, -1.285, 1.357), .013, paint, 14, .0245)
        low = [(s * .688, -.655, 1.216), (s * .696, .740, 1.215)]
        kit.tube("rail_low", c, low, .0215, paint, 14)
        for y in (-.523, .027, .560):
            x = s * (.694 + .008 * (y + .5))
            kit.box("rail_plate", c, (x, y, 1.286), (.010, .116, .130), paint, .002)
            for e in (-1, 1):
                kit.box("rail_flange", c, (x - s * .018, y + e * .056, 1.286), (.036, .006, .120), paint, .001)
            discs("rail_holes", c, [(x + s * .005, y, z) for z in (1.262, 1.304)], (s, 0, 0), .009, .004, AL, 8)
        # front bracket with stencilled unit number, foot on the hood
        plate("rail_brkt", c, [(s * .662, -1.180, 1.345), (s * .676, -.930, 1.345), (s * .676, -.930, 1.240), (s * .662, -1.180, 1.245)],
              (-s * .008, 0, 0), paint, .001)
        kit.box("rail_foot", c, (s * .640, -1.055, 1.243), (.075, .24, .010), paint, .002)
        digits(c, s)
        # front cargo post (channel) carrying the lower rail
        kit.box("post", c, (s * .690, -.770, 1.045), (.045, .105, .390), paint, .006)
        kit.box("post_cap", c, (s * .685, -.755, 1.262), (.050, .075, .050), paint, .010)
        kit.box("post_rib", c, (s * .716, -.752, 1.045), (.014, .030, .380), paint, .004)
        kit.box("post_mesh", c, (s * .660, -.850, 1.040), (.010, .075, .360), RB, .002)
        kit.cyl("low_end", c, (s * .688, -.700, 1.216), (s * .688, -.650, 1.216), .012, AL, 8)
        # rear rail bracket
        plate("rail_rb", c, [(s * .69, .770, 1.375), (s * .69, .850, 1.350), (s * .69, .850, 1.270), (s * .69, .760, 1.200)], (-s * .012, 0, 0), paint, .001)
        kit.box("rail_rb2", c, (s * .700, .815, 1.352), (.080, .060, .010), paint, .002)
    kit.tube("rail_cross", c, [(.71, .790, 1.352), (-.71, .790, 1.352)], .0175, paint, 12)
    kit.tube("rail_cross_low", c, [(.68, .775, 1.265), (-.68, .775, 1.265)], .0160, paint, 10)


def digits(c, s):
    """Generic stencil '01' from bars; reads left to right on both sides."""
    x, z0, h, w = s * .6725, 1.278, .034, .018
    d = s                      # reading direction: +y on the left side, -y on the right
    y0 = -1.055 - d * .030
    P = lambda i, a, b: (x + s * .0002 * i, y0 + d * a, z0 + b)
    zero = [(P(0, 0, 0), P(0, 0, h)), (P(0, w, 0), P(0, w, h)), (P(0, 0, h), P(0, w, h)), (P(0, 0, 0), P(0, w, 0))]
    one = [(P(0, .042, 0), P(0, .042, h)), (P(0, .034, h), P(0, .042, h))]
    bars("stencil", c, zero + one, .006, .0015, (s, 0, 0), "decal_white")


def bulkheads(c, paint):
    # electronics bay behind the hood, sloped rear face with rounded lower edge
    kit.prism("bay", c, [(-.885, .86), (-.885, 1.235), (-.600, 1.235), (-.545, 1.190), (-.556, .945), (-.590, .902), (-.84, .86)], -.615, .615, PL, .010)
    kit.box("bay_lid", c, (0, -.735, 1.243), (1.18, .24, .018), paint, .004)
    kit.box("bay_frame", c, (0, -.556, 1.215), (1.22, .020, .040), paint, .003)
    for x in (-.40, 0, .40):
        kit.box("bay_rib", c, (x, -.546, 1.075), (.035, .012, .20), PL, .004)
    discs("bay_bolts", c, [(x, -.545, z) for x in (-.56, -.22, .22, .56) for z in (.98, 1.16)], (0, 1, 0), .008, .006, AL)
    # rear seat-back wall in front of the engine, leaning back, with kick plate
    wall = [[(-.635, .665, .835), (.635, .665, .835)], [(-.635, .690, .915), (.635, .690, .915)], [(-.600, .815, 1.265), (.600, .815, 1.265)]]
    grid("rear_wall", c, wall, PL, (0, .025, 0), .004)
    kit.box("kick", c, (0, .668, .872), (1.29, .016, .075), paint, .003)
    kit.box("wall_vent", c, (.20, .735, 1.07), (.30, .010, .16), RB, .004, (math.radians(-19.5), 0, 0))
    kit.box("wall_pad", c, (-.24, .728, 1.06), (.34, .020, .24), PL, .010, (math.radians(-19.5), 0, 0))
    kit.box("wall_tag", c, (.52, .775, 1.185), (.055, .004, .016), "strap_orange", .001, (math.radians(-19.5), 0, 0))
    for s in (1, -1):
        kit.box("wall_wing", c, (s * .625, .755, 1.03), (.020, .16, .40), PL, .004)


# ---------------------------------------------------------------- donor bodywork
def front_body(c, paint):
    for s in (1, -1):
        F = lambda pts: [flip(p, s) for p in pts]
        rows = [F([(.45, -1.56, 1.140), (.45, -1.42, 1.180), (.45, -1.25, 1.218), (.45, -1.12, 1.240), (.45, -1.04, 1.255), (.45, -.89, 1.262)]),
                F([(.620, -1.505, 1.140), (.625, -1.40, 1.174), (.640, -1.25, 1.212), (.660, -1.12, 1.232), (.690, -1.055, 1.243), (.690, -.875, 1.252)]),
                F([(.675, -1.470, 1.115), (.690, -1.36, 1.148), (.705, -1.24, 1.182), (.722, -1.12, 1.216), (.740, -1.053, 1.240), (.715, -.875, 1.250)]),
                F([(.690, -1.450, 1.087), (.715, -1.34, 1.100), (.735, -1.23, 1.122), (.748, -1.14, 1.150), (.760, -1.085, 1.180), (.715, -.875, 1.160)])]
        grid("ff_top", c, rows[:3], PL, (0, 0, -.016), .003)
        grid("ff_lip", c, [[*r[:5]] for r in rows[2:]], PL, (-s * .016, 0, 0), .003)
        side = [F([(.755, -1.110, 1.165), (.762, -1.150, 1.100), (.766, -1.052, .915), (.766, -.985, .731), (.760, -.975, .440)]),
                F([(.740, -1.053, 1.241), (.780, -.985, 1.105), (.788, -.915, .900), (.778, -.868, .640), (.755, -.775, .462)]),
                F([(.712, -.875, 1.250), (.722, -.882, 1.060), (.718, -.876, .870), (.716, -.845, .640), (.712, -.765, .470)])]
        grid("ff_side", c, side, PL, (-s * .018, 0, 0), .004)
        plate("ff_toe", c, F([(.760, -.975, .440), (.755, -.775, .462), (.735, -.860, .408)]), (-s * .03, 0, 0), PL)
        # inner splash liner behind the wheel
        grid("ff_liner", c, [side[0], F([(.40, -1.02, 1.165), (.38, -1.03, 1.10), (.36, -1.00, .915), (.34, -.96, .731), (.34, -.95, .440)])], PL, (0, .012, 0))
        # amber side marker, pasted on the panel face
        a = F([(.7635, -1.066, 1.172), (.783, -.978, 1.062), (.779, -1.010, 1.062), (.768, -1.070, 1.132)])
        plate("marker", c, a, (s * .004, 0, 0), "decal_yellow")
        # hood flank facets
        grid("hood_flank", c, [F([(.45, -1.56, 1.140), (.45, -1.25, 1.218), (.45, -1.04, 1.255), (.45, -.89, 1.262)]),
                               F([(.27, -1.62, 1.150), (.27, -1.25, 1.236), (.27, -1.04, 1.272), (.27, -.89, 1.280)]),
                               F([(.205, -1.62, 1.165), (.205, -1.25, 1.268), (.205, -1.04, 1.312), (.205, -.93, 1.322)])], PL, (0, 0, -.014), .003)
        plate("hood_patch", c, F([(.30, -1.30, 1.230), (.42, -1.18, 1.236), (.42, -1.06, 1.256), (.31, -1.12, 1.260)]), (0, 0, .004), RB)
        kit.box("hood_vent", c, (s * .36, -.93, 1.270), (.13, .05, .010), RB, .002)
        for y, x, z in ((-1.445, .702, 1.103), (-1.36, .722, 1.112), (-1.20, .748, 1.150)):
            discs("ff_bolt", c, [(s * x, y, z)], (s, 0, .3), .007, .005, AL, 8)
        # nose filler behind the lamps
        nose = [F([(.270, -1.712, .900), (.400, -1.630, .925), (.560, -1.520, 1.046), (.650, -1.462, 1.090)]),
                F([(.270, -1.708, 1.050), (.400, -1.625, 1.100), (.530, -1.540, 1.165), (.610, -1.490, 1.172)]),
                F([(.270, -1.650, 1.110), (.400, -1.580, 1.145), (.500, -1.530, 1.180), (.590, -1.480, 1.182)])]
        grid("nose", c, nose, PL, (0, .02, 0), .002)
    crown = [[(-.205, -1.62, 1.165), (-.205, -1.25, 1.268), (-.205, -1.04, 1.312), (-.205, -.93, 1.322), (-.205, -.90, 1.24)],
             [(-.10, -1.62, 1.172), (-.125, -1.25, 1.285), (-.14, -1.04, 1.330), (-.15, -.93, 1.340), (-.15, -.90, 1.24)],
             [(.10, -1.62, 1.172), (.125, -1.25, 1.285), (.14, -1.04, 1.330), (.15, -.93, 1.340), (.15, -.90, 1.24)],
             [(.205, -1.62, 1.165), (.205, -1.25, 1.268), (.205, -1.04, 1.312), (.205, -.93, 1.322), (.205, -.90, 1.24)]]
    grid("hood_crown", c, crown, PL, (0, .0, -.014), .003)


def rear_body(c, paint):
    for s in (1, -1):
        F = lambda pts: [flip(p, s) for p in pts]
        aft = lambda pts: [(x, y + max(0, y - .90) * .055, z) for x, y, z in pts]    # rear three-quarter views put the tail 4 cm further aft
        # A: front/top edge of the flare, B: seam, C: wheel-opening edge, sharing a parameter
        A = [(.765, .455, .662), (.772, .589, .734), (.778, .725, .762), (.782, .797, .848), (.812, .860, 1.020), (.868, .915, 1.196),
             (.866, 1.090, 1.262), (.858, 1.400, 1.297), (.845, 1.625, 1.300)]
        B = [(.800, .455, .584), (.812, .650, .612), (.826, .800, .632), (.838, .905, .790), (.852, .990, .945), (.872, 1.075, 1.085),
             (.880, 1.205, 1.222), (.878, 1.400, 1.262), (.868, 1.590, 1.290)]
        C = [(.782, .455, .449), (.795, .725, .515), (.815, .815, .552), (.858, .935, .755), (.874, 1.010, .925), (.884, 1.115, 1.085),
             (.888, 1.235, 1.188), (.888, 1.420, 1.226), (.862, 1.652, 1.184)]
        D = [(.700, .455, .445), (.710, .725, .510), (.740, .815, .555), (.800, .945, .755), (.820, 1.020, .925), (.830, 1.125, 1.080),
             (.835, 1.245, 1.170), (.835, 1.420, 1.205), (.810, 1.640, 1.175)]
        A, B, C, D = aft(A), aft(B), aft(C), aft(D)
        grid("flare", c, [F(A), F(B), F(C), F(D)], PL, [(-s * .020, 0, 0), (-s * .022, 0, 0), (-s * .026, 0, .006), (0, 0, .012)], .004)
        # raised lip along the opening, the second highlight line in the side photo
        E1 = [lerp(b, k, .30) + V((.007, 0, 0)) for b, k in zip(B[4:], C[4:])]
        E2 = [lerp(b, k, .62) + V((.012, 0, 0)) for b, k in zip(B[4:], C[4:])]
        grid("flare_lip", c, [F([tuple(p) for p in E1]), F([tuple(p) for p in E2])], PL, (-s * .014, 0, 0), .002)
        # fender top from the flare edge up to the shoulder pod
        T = [(.735, .800, 1.212), (.735, 1.090, 1.300), (.725, 1.400, 1.318), (.700, 1.640, 1.312)]
        T = aft(T)
        grid("rf_top", c, [F([A[5], A[6], A[7], A[8]]), F(T)], PL, (0, 0, -.018), .004)
        # tail end cap down to the lamp
        plate("tail_cap", c, F([A[8], C[8], (.690, 1.808, 1.128), (.690, 1.812, 1.292), T[3]]), (0, -.018, 0), PL)
        # inner blade of the B-pillar, window with two ties
        W = [(.745, .475, .697), (.745, .629, .787), (.745, .710, .969), (.745, .757, 1.190), (.745, .800, 1.212)]
        W2 = [(.740, .560, .716), (.742, .690, .770), (.748, .775, .955), (.760, .822, 1.150), (.760, .905, 1.196)]
        grid("blade", c, [F(W), F(W2)], PL, (-s * .060, 0, 0), .005)
        grid("blade_shadow", c, [F([(.700, y, z) for _, y, z in W2]), F([(.700, y, z) for _, y, z in A[1:6]])], RB, (-s * .008, 0, 0))
        for y, z, w in ((.842, 1.065, .070), (.762, .900, .070)):
            kit.box("blade_tie", c, (s * .772, y, z), (.050, w, .040), PL, .004, (math.radians(-8), 0, 0))
        plate("rocker_ledge", c, F([(.765, .455, .662), (.772, .589, .734), (.710, .600, .745), (.705, .455, .680)]), (0, 0, -.012), PL)
        # shoulder pod
        ys = (.765, .800, .900, 1.150, 1.212, 1.575, 1.690, 1.745)
        zt = (1.250, 1.310, 1.350, 1.364, 1.404, 1.392, 1.368, 1.335)
        zo = (1.205, 1.215, 1.245, 1.300, 1.306, 1.316, 1.314, 1.306)
        pod = [F([(.735, y, z) for y, z in zip(ys, zo)]), F([(.692, y, z) for y, z in zip(ys, zt)]),
               F([(.500, y, z + .010) for y, z in zip(ys, zt)]), F([(.400, y, min(z - .030, 1.300)) for y, z in zip(ys, zt)])]
        grid("pod", c, pod, PL, (0, 0, -.030), .005)
        kit.box("pod_vent", c, (s * .596, 1.395, 1.4085), (.120, .240, .006), RB, .002, (math.radians(2), math.radians(-3 * s), 0))
        hx = []
        for i in range(6):
            for j in range(3):
                hx.append((s * (.560 + .036 * j), 1.300 + .038 * i + (.019 if j % 2 else 0), 1.4115))
        discs("pod_mesh", c, hx, (0, 0, 1), .014, .003, PL)
        # lamp panel on a vertical plane swept back 17 degrees: bezel, dark red lens, LED signature
        n = V((s * .313, 1.0, 0)).normalized()
        lp = lambda x, z, d=0.0: tuple(V((s * x, 1.930 - (x - .323) * .313, z)) + n * d)
        brow = [F([(.690, 1.745, 1.312), (.500, 1.755, 1.335), (.400, 1.765, 1.290), (0, 1.780, 1.235)]),
                [lp(.690, 1.300, -.004), lp(.500, 1.256, -.004), lp(.330, 1.216, -.004), (0, 1.950, 1.206)]]
        grid("brow", c, brow, PL, (0, -.004, -.018), .003)
        plate("tl_bezel", c, [lp(.692, 1.298), lp(.690, 1.120), lp(.386, 1.060), lp(.262, 1.110), lp(.300, 1.222)], tuple(-n * .03), PL, .003)
        plate("tl_lens", c, [lp(.655, 1.286, .001), lp(.640, 1.140, .001), lp(.392, 1.078, .001), lp(.323, 1.202, .001)], tuple(n * .008), "lens_dark")
        ribbon("tl_led", c, [lp(.632, 1.270, .009), lp(.359, 1.130, .009), lp(.328, 1.192, .009)], n, .010, .004, "lamp_red")
        ribbon("tl_rim", c, [lp(.655, 1.286, .009), lp(.640, 1.140, .009), lp(.392, 1.078, .009), lp(.323, 1.202, .009)], n, .005, .003, "glass_red")
        # chamfered lower lip running out to the tail corner
        lip = [[lp(.262, 1.118, .002), lp(.386, 1.070, .002), lp(.660, 1.132, .002), lp(.700, 1.150, .002)],
               F([(.262, 1.965, 1.062), (.390, 1.930, 1.040), (.640, 1.840, 1.092), (.840, 1.738, 1.180)]),
               F([(.262, 1.900, 1.050), (.390, 1.860, 1.040), (.620, 1.760, 1.092), (.810, 1.690, 1.175)])]
        grid("tl_lip", c, lip, PL, None, .0)
    # centre light bar and tailgate
    kit.box("bar_back", c, (0, 1.938, 1.166), (.560, .030, .076), PL, .004)
    kit.box("bar_lens", c, (0, 1.954, 1.170), (.545, .008, .024), "lens_dark", .002)
    kit.box("bar_led", c, (0, 1.959, 1.170), (.540, .005, .009), "lamp_red", .001)
    gate = [[(-.290, 1.920, 1.135), (-.210, 1.942, 1.140), (.210, 1.942, 1.140), (.290, 1.920, 1.135)],
            [(-.265, 1.905, 1.040), (-.200, 1.935, 1.035), (.200, 1.935, 1.035), (.265, 1.905, 1.040)],
            [(-.215, 1.895, .930), (-.160, 1.920, .935), (.160, 1.920, .935), (.215, 1.895, .930)],
            [(-.185, 1.885, .820), (-.135, 1.915, .825), (.135, 1.915, .825), (.185, 1.885, .820)],
            [(-.145, 1.860, .640), (-.105, 1.885, .640), (.105, 1.885, .640), (.145, 1.860, .640)]]
    grid("gate", c, gate, PL, (0, -.020, 0), .006)
    for i in range(4):
        kit.box("gate_louvre", c, (0, 1.910 - .0055 * i, .790 - .032 * i), (.200, .014, .012), PL, .003)
    kit.box("gate_step", c, (0, 1.932, .985), (.34, .020, .016), PL, .004)
    kit.box("gate_step2", c, (0, 1.922, .875), (.28, .020, .016), PL, .004)
    discs("gate_cam", c, [(0, 1.938, 1.095)], (0, 1, 0), .016, .010, "glass", 14)
    # engine cover deck between the pods
    kit.box("aft_deck", c, (0, 1.24, 1.272), (.84, .90, .025), PL, .006)
    for x in (-.30, -.10, .10, .30):
        kit.box("aft_rib", c, (x, 1.00, 1.290), (.10, .34, .014), PL, .004)
    kit.box("aft_box", c, (.31, 1.36, 1.325), (.15, .46, .085), PL, .008)       # radio box beside the panel antenna


def bumpers(c, paint):
    # ---- front: folded steel box with perforated face, side plates, chin
    tl, tr = (.305, -1.794, .899), (-.305, -1.794, .899)
    bl, br = (.251, -1.774, .581), (-.251, -1.774, .581)
    plate("fb_face", c, [tl, tr, br, bl], (0, .008, 0), paint, .001)
    plate("fb_lip", c, [tl, tr, (-.275, -1.735, .925), (.275, -1.735, .925)], (0, .002, -.008), paint, .001)
    plate("fb_chin", c, [bl, br, (-.159, -1.850, .476), (.159, -1.850, .476)], (0, .010, -.002), paint, .001)
    plate("fb_under", c, [(.159, -1.850, .476), (-.159, -1.850, .476), (-.21, -1.56, .415), (.21, -1.56, .415)], (0, 0, .008), paint, .001)
    face = lambda x, z, d=0.0: (x, -1.774 - .020 * (z - .581) / .318 - d, z)
    for name, z0, z1, w in (("fb_mesh_up", .712, .853, .232), ("fb_mesh_lo", .598, .690, .218)):
        plate(name, c, [face(-w, z1, .001), face(w, z1, .001), face(w, z0, .001), face(-w, z0, .001)], (0, .002, 0), RB)
        nx, nz = int(2 * w / .019), max(2, int((z1 - z0) / .019))
        grid_segs = [(face(-w + 2 * w * i / nx, z0, .003), face(-w + 2 * w * i / nx, z1, .003)) for i in range(nx + 1)]
        grid_segs += [(face(-w, z0 + (z1 - z0) * j / nz, .003), face(w, z0 + (z1 - z0) * j / nz, .003)) for j in range(nz + 1)]
        bars(name + "_bars", c, grid_segs, .0065, .004, (0, -1, 0), SD)
    for s in (1, -1):
        F = lambda pts: [flip(p, s) for p in pts]
        # armour wing traced from the XTECH front photo and projected on to one plane, with through slots
        nrm = (V((.695, -1.505, 1.030)) - V(tl)).cross(V(bl) - V(tl)).normalized()
        nrm = -nrm if nrm.x < 0 else nrm
        on = lambda x, z: V((x, tl[1] - (nrm.x * (x - tl[0]) + nrm.z * (z - tl[2])) / nrm.y, z))
        outline = [on(*q) for q in ((.305, .899), (.668, 1.040), (.695, 1.028), (.648, .955), (.388, .705), (.270, .606), (.251, .581))]

        def slot(x0, z0, x1, z1, r=.0145):
            a0, a1 = V((x0, 0, z0)), V((x1, 0, z1))
            ax = (a1 - a0).normalized()
            side = V((-ax.z, 0, ax.x))
            arc = [(a1, math.radians(d)) for d in range(0, 181, 36)] + [(a0, math.radians(d)) for d in range(180, 361, 36)]
            return [on((o + side * (r * math.cos(t)) + ax * (r * math.sin(t))).x, (o + side * (r * math.cos(t)) + ax * (r * math.sin(t))).z)
                    for o, t in arc]

        slots = [slot(.348, .730, .365, .852), slot(.428, .808, .440, .890), slot(.507, .884, .513, .927), slot(.576, .944, .581, .970)]
        holed("fb_side", c, [flip(p, s) for p in outline], [[flip(p, s) for p in h] for h in slots], flip(tuple(-nrm * .009), s), paint)
        kit.tube("fb_flange", c, [flip(on(x, z) - nrm * .004, s) for x, z in ((.305, .899), (.668, 1.040), (.695, 1.028), (.648, .955))], .0085, paint, 8, .008)
        plate("fb_side_lip", c, F([tl, on(.668, 1.040), (.600, -1.560, 1.040), (.275, -1.735, .925)]), (0, 0, -.006), paint, .001)
        plate("fb_chin_side", c, F([bl, (.159, -1.850, .476), (.21, -1.56, .415), (.30, -1.62, .60)]), (-s * .008, 0, 0), paint, .001)
        # tow eye: rounded lug with a dark bore
        kit.box("eye_base", c, (s * .202, -1.805, .730), (.030, .050, .052), paint, .004)
        kit.cyl("eye", c, (s * .187, -1.842, .730), (s * .217, -1.842, .730), .027, paint, 16)
        kit.cyl("eye_bore", c, (s * .1862, -1.846, .730), (s * .2178, -1.846, .730), .0115, RB, 12)
        # brush tubes: outer loop over the lamp
        kit.tube("fb_loop", c, F([(.245, -1.740, 1.085), (.420, -1.672, 1.128), (.612, -1.588, 1.172), (.668, -1.535, 1.140), (.668, -1.512, 1.092)]), .0205, paint, 12, .055)
        kit.box("fb_clamp", c, (s * .485, -1.643, 1.143), (.012, .050, .050), paint, .003)
    kit.tube("fb_hoop", c, [(.392, -1.735, .935), (.258, -1.790, 1.078), (-.258, -1.790, 1.078), (-.392, -1.735, .935)], .0205, paint, 12, .055)
    kit.box("fb_clamp0", c, (0, -1.790, 1.078), (.012, .048, .048), paint, .003)
    # ---- rear hoop: rounded top corners under the lamps, legs converging at the hitch
    T = .0225
    kit.tube("rb_top", c, [(.680, 1.832, 1.302), (.340, 1.998, 1.222), (-.340, 1.998, 1.222), (-.680, 1.832, 1.302)], T, paint, 12, .06)
    for s in (1, -1):
        F = lambda pts: [flip(p, s) for p in pts]
        kit.tube("rb_lamp_loop", c, F([(.680, 1.832, 1.302), (.690, 1.835, 1.135), (.645, 1.865, 1.090), (.345, 1.995, 1.022)]), T, paint, 12, .05)
        kit.tube("rb_leg", c, F([(.305, 1.998, 1.222), (.347, 2.004, 1.003), (.320, 2.000, .902), (.245, 1.975, .730), (.076, 1.880, .372)]),
                 T, paint, 12, .06)
    kit.tube("rb_cross", c, [(.235, 1.968, .712), (-.235, 1.968, .712)], .0195, paint, 12)
    kit.tube("rb_cross_low", c, [(.130, 1.918, .500), (-.130, 1.918, .500)], .0185, paint, 12)
    for s in (1, -1):
        kit.box("rb_mount", c, (s * .14, 1.900, .520), (.05, .10, .05), SD)
        kit.box("rb_mount_top", c, (s * .300, 1.930, 1.045), (.04, .08, .03), SD)
    # rear winch-style hitch plate and receiver
    kit.box("rb_plate", c, (0, 1.895, .490), (.20, .030, .22), SD, .006)
    kit.box("hitch", c, (0, 1.925, .470), (.080, .090, .080), SD, .006)
    kit.box("hitch_bore", c, (0, 1.9705, .470), (.052, .003, .052), RB, .001)
    kit.box("hitch_tag", c, (0, 1.913, .575), (.11, .006, .022), AL, .002)
    discs("hitch_bolts", c, [(x, 1.910, z) for x in (-.075, .075) for z in (.41, .572)], (0, 1, 0), .010, .008, ST)


def lamps(c, paint):
    # hexagon-mesh grille between the lamps
    kit.box("gr_back", c, (0, -1.690, .980), (.56, .012, .19), RB, .002)
    zs, hw = (.925, 1.035), .245
    fins = [((-hw, -1.700, .915 + .012 * i), (hw, -1.700, .915 + .012 * i)) for i in range(9)]
    bars("gr_fins", c, fins, .003, .006, (0, -1, 0), SD)
    segs, W, H = [], .088, .046
    for r in range(3):
        for k in range(-3, 4):
            cx, cz = k * W + (W / 2 if r % 2 else 0), .932 + r * H * .74
            p = [(cx - W * .32, cz + H * .37), (cx + W * .32, cz + H * .37), (cx + W * .5, cz), (cx + W * .32, cz - H * .37)]
            p.append((cx - W * .5, cz))
            for a, b in ((0, 1), (1, 2), (2, 3), (0, 4)):
                if max(abs(p[a][0]), abs(p[b][0])) < .285 - .5 * max(0, max(p[a][1], p[b][1]) - .95):
                    segs.append(((p[a][0], -1.722, p[a][1]), (p[b][0], -1.722, p[b][1])))
    bars("gr_hex", c, segs, .0055, .010, (0, -1, 0), PL)
    kit.box("gr_strip", c, (0, -1.725, 1.030), (.400, .018, .020), PL, .003)
    kit.box("gr_lamp", c, (0, -1.7352, 1.030), (.380, .003, .008), "glass", .001)
    kit.box("gr_sill", c, (0, -1.722, .912), (.56, .030, .014), PL, .003)
    d = V((.38, .24, 0)).normalized()
    for s in (1, -1):
        F = lambda pts: [flip(p, s) for p in pts]
        n = V((d.y, -d.x, 0))
        P = lambda x, z, k=0.0: V((x, -1.72 + (x - .28) * .24 / .38, z)) + n * k
        glass = [P(.290, 1.050, .004), P(.535, 1.158, .004), P(.592, 1.158, .004), P(.645, 1.090, .004), P(.470, .990, .004), P(.392, .962, .004)]
        plate("hl_lens", c, F([tuple(p) for p in glass]), flip(tuple(n * .012), s), "glass", .002)
        rim = glass + glass[:1]
        ribbon("hl_rim", c, F([tuple(p + n * .010) for p in rim]), flip(tuple(n), s), .008, .006, PL)
        led = [P(.545, 1.135, .017), P(.568, 1.134, .017), P(.608, 1.080, .017), P(.505, 1.032, .017), P(.455, .986, .017)]
        ribbon("hl_led", c, F([tuple(p) for p in led]), flip(tuple(n), s), .015, .004, "lamp_white")
        for x, z, r in ((.562, 1.097, .0165), (.527, 1.084, .0175), (.493, 1.069, .0165), (.462, 1.055, .0150), (.436, 1.043, .0135)):
            a, b = P(x, z, .012), P(x, z, .020)
            kit.cyl("hl_proj", c, flip(a, s), flip(b, s), r, AL, 14, r * .92)
            b2 = P(x, z, .0215)
            kit.cyl("hl_eye", c, flip(b, s), flip(b2, s), r * .45, "lamp_white", 12)


# ---------------------------------------------------------------- powertrain detail behind the wall
def engine(c, paint):
    kit.box("eng_block", c, (0, 1.262, .650), (.50, .40, .36), SD, .02)
    kit.box("eng_head", c, (0, 1.44, .905), (.46, .24, .17), SD, .02)
    for i in range(5):
        kit.box("eng_fin", c, (0, 1.32 + .055 * i, .985), (.40, .018, .035), ST, .003)
    kit.box("gearbox", c, (0, 1.68, .600), (.36, .34, .28), SD, .03)
    kit.cyl("cvt", c, (.24, 1.24, .74), (.300, 1.24, .74), .125, PL, 24)
    kit.cyl("cvt2", c, (.24, 1.50, .74), (.300, 1.50, .74), .110, PL, 24)
    kit.box("cvt_mid", c, (.268, 1.37, .74), (.06, .26, .19), PL, .01)
    kit.cyl("alt", c, (-.27, 1.60, .60), (-.38, 1.60, .60), .062, ST, 18)
    kit.cyl("alt_pulley", c, (-.38, 1.60, .60), (-.395, 1.60, .60), .040, SD, 14)
    # silencer across the tail, with elbow and tip
    kit.cyl("muffler", c, (-.27, 1.80, .860), (.27, 1.80, .860), .085, SD, 24)
    for x in (-.27, .27):
        kit.cyl("muffler_band", c, (x - .012, 1.80, .860), (x + .012, 1.80, .860), .090, SD, 24)
    kit.tube("ex_pipe", c, [(-.10, 1.52, .84), (-.30, 1.55, .80), (-.42, 1.66, .79), (-.43, 1.84, .79), (-.28, 1.86, .84)], .034, ST, 14, .07)
    kit.tube("ex_tip", c, [(.27, 1.83, .890), (.375, 1.84, .905), (.385, 1.945, .900)], .036, ST, 14, .06)
    kit.cyl("ex_bore", c, (.385, 1.944, .900), (.385, 1.947, .900), .030, RB, 14)
    # inner arch boxes and corrugated ducts, visible in both rear wheel openings
    for s in (1, -1):
        kit.box("arch_box", c, (s * .515, 1.660, 1.035), (.150, .280, .165), SD, .012)
        duct = [V((s * .44, 1.46, .93)), V((s * .53, 1.33, .98)), V((s * .56, 1.26, 1.10)), V((s * .54, 1.36, 1.22))]
        kit.tube("duct", c, duct, .040, RB, 14, .08)
        for a, b in zip(duct, duct[1:]):
            for t in (.2, .4, .6, .8):
                kit.cyl("duct_ring", c, a.lerp(b, t), a.lerp(b, t + .07), .045, RB, 14)
        kit.cyl("duct_clamp", c, duct[0].lerp(duct[1], .05), duct[0].lerp(duct[1], .15), .047, ST, 14)


# ---------------------------------------------------------------- autonomy kit
def stereo(c, pos, yaw):
    """Dark camera bar: one single and one double lens module, vent ribs. Faces -Y at yaw 0."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    W = lambda x, y, z: (pos[0] + x * ca - y * sa, pos[1] + x * sa + y * ca, pos[2] + z)
    B = lambda n, p, sz, m, b=.002: kit.box(n, c, W(*p), sz, m, b, (0, 0, yaw))
    B("cam_body", (0, .030, 0), (.318, .050, .056), PL, .004)
    B("cam_brow", (0, .004, .026), (.318, .020, .006), PL, .001)
    nrm = (sa, -ca, 0)
    for x, w in ((-.125, .040), (.108, .064)):
        B("cam_mod", (x, .002, -.002), (w, .014, .036), SD, .003)
        for dx in ((0,) if w < .05 else (-.014, .014)):
            discs("cam_lens", c, [W(x + dx, -.0052, -.002)], nrm, .011, .003, "glass", 14)
    for x in (-.075, .045):
        B("cam_rib", (x, .000, -.004), (.005, .016, .046), PL, .001)
    bars("cam_fins", c, [(W(-.052 + .013 * i, .005, -.022), W(-.052 + .013 * i, .005, .000)) for i in range(6)], .006, .008, nrm, RB)
    for x in (-.10, .10):
        B("cam_screw", (x, .000, .031), (.010, .012, .008), AL, .001)


def puck(par, chassis, x, y, z0, paint):
    """Ribbed lidar puck. Rotating part goes on `par`; base and sunshade stay on `chassis`."""
    kit.box("ld_plate", chassis, (x, y, z0 + .006), (.150, .135, .012), SD, .003)
    kit.box("ld_base", chassis, (x, y, z0 + .021), (.122, .122, .018), AL, .006)
    discs("ld_screw", chassis, [(x + a, y + b, z0 + .030) for a in (-.050, .050) for b in (-.050, .050)], (0, 0, 1), .007, .005, ST, 8)
    ring, n = [], 40
    for lvl_r, z in ((.050, z0 + .030), (.052, z0 + .062)):
        ring += [(x + (lvl_r - (.004 if i % 2 else 0)) * math.cos(2 * math.pi * i / n), y + (lvl_r - (.004 if i % 2 else 0)) * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))]
    kit.mesh("ld_ribs", par, ring, f, AL)
    kit.cyl("ld_window", par, (x, y, z0 + .062), (x, y, z0 + .102), .0430, "glass", 28)
    kit.cyl("ld_collar", par, (x, y, z0 + .102), (x, y, z0 + .110), .0445, AL, 28)
    kit.box("ld_tick", par, (x, y - .0505, z0 + .048), (.018, .003, .008), RB, .001)


def shade(c, x, y, z0, back, paint):
    """Flat cap with clipped corners on a rear upright; `back` = +1 if the upright is aft."""
    hw, f, r = .058, -.060 * back, .060 * back
    pts = [(-hw + .022, f), (hw - .022, f), (hw, f + .022 * back), (hw, r), (-hw, r), (-hw, f + .022 * back)]
    plate("ld_cap", c, [(x + a, y + b, z0 + .112) for a, b in pts], (0, 0, .028), paint, .003)
    kit.box("ld_upright", c, (x, y + back * .078, z0 + .070), (.105, .040, .138), paint, .004)
    kit.box("ld_foot", c, (x, y + back * .100, z0 + .004), (.115, .060, .008), paint, .002)


def autonomy(ctx, paint):
    c = ctx.chassis
    # armoured wedge under the sensor tray
    lo, hi = (.247, -1.754, 1.086), (.253, -1.722, 1.264)
    plate("aw_front", c, [lo, hi, flip(hi, -1), flip(lo, -1)], (0, .006, 0), paint, .001)
    discs("aw_bolts", c, [(x, -1.7275, 1.236) for x in (-.21, -.10, .10, .21)] + [(0, -1.7525, 1.103)], (0, -1, .2), .0065, .005, SD)
    discs("aw_eye", c, [(0, -1.7265, 1.2435)], (0, -1, .15), .0165, .010, ST, 18)
    discs("aw_eye2", c, [(0, -1.7365, 1.2450)], (0, -1, .15), .0105, .002, "glass", 14)
    for s in (1, -1):
        F = lambda pts: [flip(p, s) for p in pts]
        plate("aw_side", c, F([lo, hi, (.590, -1.292, 1.264), (.585, -1.285, 1.236)]), (-s * .006, .004, 0), paint, .001)
        plate("aw_flap", c, F([lo, (.585, -1.285, 1.236), (.500, -1.26, 1.215), (.255, -1.60, 1.155)]), (0, 0, -.005), paint, .001)
        discs("aw_sbolt", c, [flip(p, s) for p in ((.330, -1.632, 1.236), (.450, -1.475, 1.240), (.555, -1.340, 1.246))], (s * .78, -.62, 0), .0065, .006, SD)
    # tray: floor, divider posts, top plate. Six-sided plan, open toward the hood.
    plan = [(.247, -1.708), (.598, -1.285), (.598, -1.215), (.500, -1.130), (.300, -1.390)]
    ring = [(x, y) for x, y in plan] + [(-x, y) for x, y in reversed(plan)]
    n = len(ring)
    tops = lambda y: 1.345 - .020 * max(0, (y + 1.708) / .42)
    plate("tray_floor", c, [(x * .985, y + .004, 1.264) for x, y in ring], (0, 0, .006), paint)
    plate("tray_top", c, [(x * 1.012, y * 1.003, tops(y)) for x, y in ring], (0, 0, .006), paint, .001)
    for s in (1, -1):
        for (x, y), t in (((.247, -1.704), .020), ((.592, -1.283), .020)):
            kit.box("tray_post", c, (s * x, y + .016, (1.267 + tops(y)) / 2), (.007, .036, tops(y) - 1.266), paint, .001)
        plate("tray_end", c, [(s * .598, -1.285, 1.266), (s * .598, -1.215, 1.266), (s * .598, -1.215, tops(-1.215)), (s * .598, -1.285, tops(-1.285))], (-s * .006, 0, 0), paint)
        plate("tray_back", c, [(s * .500, -1.130, 1.266), (s * .300, -1.390, 1.266), (s * .300, -1.390, tops(-1.39)), (s * .500, -1.130, tops(-1.13))], (0, .006, 0), paint)
        yaw = s * math.atan2(.423, .351)
        mx, my = s * .4225, -1.4965
        stereo(c, (mx - s * .018, my + .016, 1.302), yaw)
    plate("tray_back0", c, [(-.300, -1.390, 1.266), (.300, -1.390, 1.266), (.300, -1.390, 1.330), (-.300, -1.390, 1.330)], (0, .006, 0), paint)
    stereo(c, (0, -1.690, 1.304), 0.0)
    discs("tray_screws", c, [(x, y, tops(y) + .005) for x, y in ((-.20, -1.67), (.20, -1.67), (-.10, -1.67), (.10, -1.67), (.33, -1.55), (-.33, -1.55), (.53, -1.31), (-.53, -1.31))], (0, 0, 1), .006, .004, SD)
    # front lidar: rotating puck on its pivot
    ly, lz = -1.655, 1.350
    spin = kit.joint("Lidar_Spin", c, (0, ly, lz + .070), "continuous", (0, 1, 0), role="spinner")
    puck(spin, c, 0, ly, lz, paint)
    shade(c, 0, ly, lz, 1, paint)
    # rear camera box, blanking panel below, second (static) puck above
    kit.box("rc_low", c, (0, 1.840, 1.262), (.430, .220, .085), paint, .004)
    for z in (1.386, 1.306):
        kit.box("rc_shelf", c, (0, 1.865, z), (.460, .230, .006), paint, .001)
    for s in (1, -1):
        kit.box("rc_end", c, (s * .227, 1.865, 1.346), (.006, .230, .080), paint, .001)
    kit.box("rc_back", c, (0, 1.760, 1.346), (.450, .010, .078), PL, .001)
    stereo(c, (0, 1.965, 1.346), math.pi)
    puck(c, c, 0, 1.915, 1.389, paint)
    shade(c, 0, 1.915, 1.389, -1, paint)        # its upright sits forward of the puck
    # GPS dome on a stalk, centre of the hood
    kit.cyl("gps_stalk", c, (0, -1.075, 1.322), (0, -1.075, 1.352), .022, RB, 14)
    kit.revolve("gps_rim", c, (0, -1.075, 1.350), (0, 0, 1), [(0, .001), (.000, .064), (.005, .068), (.009, .067), (.009, .001)], "glass_red", 28)
    kit.revolve("gps_dome", c, (0, -1.075, 1.359), (0, 0, 1), [(0, .001), (0, .066), (.007, .060), (.013, .042), (.016, .018), (.0165, .001)], "decal_white", 28)
    # flat panel antenna on the aft deck, slightly right of centre and tilted nose-down
    kit.box("sat_panel", c, (-.10, 1.330, 1.424), (.430, .600, .016), "decal_white", .006, (math.radians(3), 0, 0))
    for sx in (-.26, .06):
        for y in (1.12, 1.54):
            kit.cyl("sat_leg", c, (sx, y, 1.284), (sx, y, 1.418 + (y - 1.33) * .05), .010, AL, 8)
    kit.box("sat_frame", c, (-.10, 1.33, 1.402), (.30, .46, .014), SD, .002, (math.radians(3), 0, 0))
    # stop-button cylinders at the rail ends
    for s in (1, -1):
        kit.box("es_foot", c, (s * .660, .812, 1.366), (.075, .075, .010), paint, .002)
        kit.cyl("es_body", c, (s * .660, .812, 1.370), (s * .660, .812, 1.462), .024, SD, 18)
        kit.cyl("es_cap", c, (s * .660, .812, 1.462), (s * .660, .812, 1.484), .025, "glass_red", 18)
    # whip antennas
    for x, y, h in ((-.565, .900, .72), (.545, .930, .24), (.575, .930, .20)):
        kit.cyl("whip_base", c, (x, y, 1.345), (x, y, 1.395), .016, SD, 12)
        kit.cyl("whip_spring", c, (x, y, 1.395), (x, y, 1.435), .010, ST, 10)
        kit.cyl("whip", c, (x, y, 1.435), (x, y, 1.435 + h), .0050, RB, 8, .0028)


def build(ctx):
    c, paint = ctx.chassis, ctx.paint
    frame(c, paint)
    engine(c, paint)
    deck(c, paint)
    sides(c, paint)
    bulkheads(c, paint)
    front_body(c, paint)
    rear_body(c, paint)
    bumpers(c, paint)
    lamps(c, paint)
    rails(c, paint)
    autonomy(ctx, paint)
