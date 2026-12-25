"""Running gear for ULTRA and IBEX: tires, rims, brakes, uprights, arms, coilovers, half shafts, diffs.

Wheel-local frame used below: a = metres outboard from the wheel centre plane, y/z as in the vehicle frame.
Kinematics (see notes/running_gear.md): every arm hinges at |x| = HINGE and its ball joint sits on the
kingpin axis at the wheel-centre plane, so arm angle = sign * atan(travel / length) carries it with the hub.
"""
import math
from bisect import bisect_right

import kit
from kit import Vector

HINGE = 0.30          # |x| of every arm hinge line
BALL_DZ = 0.070       # ball joints sit this far above/below the hub
REACH = 1.02          # ball joint radius / length; splits the arc error evenly over +-0.15 m
TAU = 2 * math.pi

ULTRA = dict(
    # carcass half profile (a, r), crown to bead; tread height is added on top
    carcass=[(0, .421), (.07, .418), (.108, .405), (.124, .377), (.130, .335), (.124, .270), (.112, .225), (.102, .196)],
    pitches=44, tread="ultra", ring_r=.204, ring_in=.156, bolt_r=.181, bolts=16, bolt_mat="aluminium",
    lip_a=.108, barrel_r=.178, rim_mat="paint_black", lugs=4, lug_r=.072, spokes="ultra",
    front=dict(style="tube", legs=[(0, .19), (.20, .175), (.49, .076), (.72, .017)], r=.0165, top=(.36, .150, .575), bot=(.535, .0, -.035), spring=(.195, .48)),
    rear=dict(style="link", top=(.38, -.435, .485), bot=(.55, -.265, -.030), spring=(.070, .405)),
    spring_r=.050, wire=.0085, turns=8.5, body_r=.029)
IBEX = dict(
    carcass=[(0, .377), (.06, .374), (.094, .362), (.110, .339), (.116, .300), (.110, .250), (.102, .222), (.096, .202)],
    pitches=36, tread="ibex", ring_r=.208, ring_in=.170, bolt_r=.185, bolts=20, bolt_mat="steel_dark",
    lip_a=.100, barrel_r=.182, rim_mat="paint_green", lugs=5, lug_r=.057, spokes="ibex",
    front=dict(style="tube", legs=[(0, .13), (.12, .122), (.36, .069), (.64, .015)], r=.0145, top=(.335, .080, .54), bot=(.415, .0, -.046), spring=(.19, .43)),
    rear=dict(style="tube", legs=[(0, .15), (.12, .140), (.36, .071), (.64, .016)], r=.0155, top=(.335, -.080, .54), bot=(.415, .0, -.046), spring=(.19, .43)),
    spring_r=.040, wire=.007, turns=9, body_r=.025)


class Soup:
    """Collects many small shells into one object."""
    def __init__(self):
        self.v, self.f = [], []

    def add(self, verts, faces):
        n = len(self.v)
        self.v += verts
        self.f += [tuple(i + n for i in f) for f in faces]

    def loft(self, loops, cap0=True, cap1=True):
        k = len(loops[0])
        f = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)
             for j in range(len(loops) - 1) for i in range(k)]
        if cap0:
            f.append(tuple(range(k)))
        if cap1:
            f.append(tuple(range((len(loops) - 1) * k, len(loops) * k)))
        self.add([p for loop in loops for p in loop], f)

    def emit(self, name, parent, material, smooth=False):
        return kit.mesh(name, parent, self.v, self.f, material, smooth)


def sweep(name, parent, pts, r, material, seg=8):
    """Constant-radius sweep without kit.tube's per-point bend subdivision (used for coil springs)."""
    pts = [Vector(p) for p in pts]
    loops, u = [], None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = kit._frame(d)[0] if u is None else (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        loops.append([p + (u * math.cos(TAU * j / seg) + w * math.sin(TAU * j / seg)) * r for j in range(seg)])
    s = Soup()
    s.loft(loops)
    return s.emit(name, parent, material, True)


# ---------------------------------------------------------------- tire

class Surface:
    """Maps (t, s, h) = (tread metres round the crown, signed arc across the profile, height) to the tire."""
    def __init__(self, center, prof, radius):
        self.c, self.R, self.p = center, radius, [Vector((a, r)) for a, r in prof]
        self.arc = [0]
        for a, b in zip(self.p, self.p[1:]):
            self.arc.append(self.arc[-1] + (b - a).length)
        seg = [(b - a).normalized() for a, b in zip(self.p, self.p[1:])]
        nrm = [Vector((-d.y, d.x)) for d in seg]
        self.n = [Vector((0, 1))] + [(m + n).normalized() for m, n in zip(nrm, nrm[1:])] + [nrm[-1]]

    def __call__(self, t, s, h):
        q = abs(s)
        i = min(max(bisect_right(self.arc, q) - 1, 0), len(self.p) - 2)
        k = (q - self.arc[i]) / (self.arc[i + 1] - self.arc[i])
        a, r = self.p[i].lerp(self.p[i + 1], k) + self.n[i].lerp(self.n[i + 1], k).normalized() * h
        th = t / self.R
        return self.c + Vector((math.copysign(a, s), -math.sin(th) * r, math.cos(th) * r))


def block(soup, surf, t0, poly, height, inset=.88):
    """Tread block: polygon [(t, s)], chamfered top, open (buried) underside."""
    mt = sum(p[0] for p in poly) / len(poly)
    ms = sum(p[1] for p in poly) / len(poly)
    def ring(k, h):
        return [surf(t0 + mt + (t - mt) * k, ms + (s - ms) * k, h) for t, s in poly]
    soup.loft([ring(1.06, -.003), ring(1.0, height - .003), ring(inset, height)], cap0=False)


def shoulder(soup, surf, t0, side, stations):
    """Lug wrapping over the shoulder and down the sidewall: stations (s, t offset, width, height)."""
    loops = [[surf(t0 + t - w * .56, side * s, -.003), surf(t0 + t - w * .5, side * s, h),
              surf(t0 + t + w * .5, side * s, h), surf(t0 + t + w * .56, side * s, -.003)] for s, t, w, h in stations]
    v = [p for q in loops for p in q]
    f = [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(len(loops) - 1) for i in range(3)]
    e = (len(loops) - 1) * 4
    soup.add(v, f + [(0, 1, 2, 3), (e, e + 1, e + 2, e + 3)])


def tire(wheel, c, P, R):
    half = P["carcass"]
    prof = [(-a, r) for a, r in reversed(half[1:])] + list(half)
    kit.revolve(f"tire_{wheel.name}", wheel, c, (1, 0, 0), prof, "rubber", 56, closed_profile=False)
    surf, soup, n = Surface(c, half, R), Soup(), P["pitches"]
    pitch = TAU * R / n
    for i in range(n):
        for side in (1, -1):
            t0 = (i + (.5 if side < 0 else 0)) * pitch
            alt = i % 2
            if P["tread"] == "ultra":
                shoulder(soup, surf, t0, side, [(.071, 0, .038, .024), (.106, .001, .040, .0235), (.138, .002, .037, .0165),
                                                (.182, .004, .030, .011), (.240 - .026 * alt, .007, .018, .005)])
                poly = [(-.021, .066), (.021, .066), (.025, .030), (.005, .007), (-.019, .020)]
                if alt:
                    poly = [(-t, s) for t, s in poly]
            else:
                d = side  # claws sweep the same way round on both sidewalls once mirrored
                shoulder(soup, surf, t0, side, [(.058, 0, .044, .023), (.092, .002 * d, .043, .022), (.122, .007 * d, .038, .015),
                                                (.154, .016 * d, .027, .011), (.192 - .024 * alt, .030 * d, .007, .005)])
                poly = [(-.026 * d, .053), (.010 * d, .053), (.027 * d, .030), (.012 * d, .004), (-.024 * d, .004), (-.008 * d, .030)]
            block(soup, surf, t0, [(t, side * s) for t, s in poly], R - half[0][1])
    soup.emit(f"tread_{wheel.name}", wheel, "rubber")


# ---------------------------------------------------------------- rim, hub, brake

def rim(wheel, c, out, P):
    n, m = wheel.name, P["rim_mat"]
    lip, br, ro, ri = P["lip_a"], P["barrel_r"], P["ring_r"], P["ring_in"]
    ax = (out, 0, 0)
    at = lambda a, r, th: c + Vector((out * a, r * math.sin(th), r * math.cos(th)))
    # drop-centre barrel, one closed shell; the outboard end steps in to the spoke seat
    kit.revolve(f"barrel_{n}", wheel, c, ax, [
        (-lip, ro - .004), (-lip, br), (.050, br - .002), (.072, br - .012), (lip - .002, br - .010),
        (lip - .002, ro - .006), (lip - .022, br + .010), (-lip + .03, br + .008)], m, 48)
    # beadlock ring
    k = 80 if P["spokes"] == "ibex" else 48
    loops = []
    for a, inner in ((lip - .004, 0), (lip + .010, 0), (lip + .013, .004), (lip + .013, None), (lip + .009, "o"), (lip - .004, "o")):
        loop = []
        for i in range(k):
            th = TAU * i / k
            scallop = .013 * (1 + math.cos(P["bolts"] * th)) / 2 if k == 80 else 0
            r = ri - scallop + .011 * (k == 80) + inner if isinstance(inner, (int, float)) else (ro - .004 if inner is None else ro)
            loop.append(at(a, r, th))
        loops.append(loop)
    s = Soup()
    s.loft(loops + [loops[0]], False, False)
    s.emit(f"beadlock_{n}", wheel, m, True)
    s = Soup()
    for i in range(P["bolts"]):
        th = TAU * i / P["bolts"]
        q = at(0, P["bolt_r"], th)
        hexa = lambda a, r: [q + Vector((out * a, r * math.sin(TAU * j / 6), r * math.cos(TAU * j / 6))) for j in range(6)]
        s.loft([hexa(lip + .010, .0082), hexa(lip + .0195, .0082), hexa(lip + .0220, .006)], cap0=False)
    s.emit(f"bolts_{n}", wheel, P["bolt_mat"])
    # spokes: polygons in (radius, tangential) with a dished face
    s = Soup()
    if P["spokes"] == "ultra":
        end = br - .008
        straight = [(.03, -.015), (.095, -.018), (end, -.029), (end, .029), (.095, .018), (.03, .015)]
        fork = [(.03, -.013), (.092, -.017), (end, -.045), (end, -.024), (.122, 0), (end, .024), (end, .045), (.092, .017), (.03, .013)]
        spokes = [(TAU * i / 8, straight if i % 2 == 0 else fork) for i in range(8)]
        face = lambda r: .066 + .10 * r
    else:
        end = br - .008
        fork = [(.03, -.009), (.068, -.020), (.106, -.0095), (end, -.037), (end, -.024), (.124, 0), (end, .024), (end, .037), (.106, .0095), (.068, .020), (.03, .009)]
        spokes = [(TAU * i / 10, fork) for i in range(10)]
        face = lambda r: .060 + .12 * r
    for th, poly in spokes:
        e, g = Vector((math.sin(th), math.cos(th))), Vector((math.cos(th), -math.sin(th)))
        mr = sum(p[0] for p in poly) / len(poly)
        def ring(da, k):
            lp = []
            for r, w in poly:
                rr = r if r in (.03, end) else mr + (r - mr) * k
                q = e * rr + g * w * k
                lp.append(c + Vector((out * (face(r) + da), q.x, q.y)))
            return lp
        s.loft([ring(-.020, 1.12), ring(-.005, 1.0), ring(0, .82)])
    s.emit(f"spokes_{n}", wheel, m)
    f0 = face(.05)
    hub_r = P["lug_r"] + .016 if P["spokes"] == "ibex" else .052
    kit.revolve(f"hub_{n}", wheel, c, ax, [(.030, 0), (.030, .050), (f0 - .022, hub_r), (f0 - .003, hub_r), (f0, hub_r - .005), (f0 + .001, .026), (f0 - .004, .022), (f0 - .004, 0)], m, 32, False)
    kit.cyl(f"hubnut_{n}", wheel, c + Vector((out * (f0 - .006), 0, 0)), c + Vector((out * (f0 + .014), 0, 0)), .0165, "steel", 6)
    kit.cyl(f"stub_{n}", wheel, c + Vector((out * (f0 + .012), 0, 0)), c + Vector((out * (f0 + .022), 0, 0)), .009, "steel", 10)
    for i in range(P["lugs"]):
        q = at(0, P["lug_r"], TAU * i / P["lugs"])
        fz = face(P["lug_r"])
        o = lambda a: q + Vector((out * a, 0, 0))
        kit.cyl(f"lug{i}_{n}", wheel, o(fz - .008), o(fz + .014), .0095, "steel" if P["lugs"] == 4 else "steel_dark", 6, .008)
    # brake disc, bell and the outer CV cup turn with the wheel
    kit.revolve(f"disc_{n}", wheel, c, ax, [(.030, .068), (.030, .126), (.036, .126), (.036, .068)], "steel_dark", 40)
    kit.revolve(f"bell_{n}", wheel, c, ax, [(.024, 0), (.024, .070), (.036, .072), (.040, .050), (.040, 0)], "steel_dark", 24, False)
    kit.revolve(f"cv_{n}", wheel, c, ax, [(.032, 0), (.032, .034), (-.012, .042), (-.040, .043), (-.043, .036), (-.043, 0)], "steel_dark", 20, False)


def upright(parent, c, out, front):
    """Knuckle: bearing ring with ball-joint bosses, caliper on the aft side (front) or fore side (rear)."""
    n = parent.name
    X = lambda a, y=0., z=0.: c + Vector((out * a, y, z))
    kit.revolve(f"bearing_{n}", parent, c, (out, 0, 0), [(-.020, .047), (-.020, .062), (.022, .064), (.026, .058), (.026, .047)], "steel_dark", 24)
    for q in (1, -1):
        kit.box(f"boss{q}_{n}", parent, X(.002, 0, q * .070), (.040, .046, .040), "steel_dark", .008)
        kit.cyl(f"stud{q}_{n}", parent, X(-.002, 0, q * .052), X(-.002, 0, q * (BALL_DZ + .030)), .012, "steel", 10)
    sy = 1 if front else -1
    kit.box(f"calbracket_{n}", parent, X(.014, sy * .078, 0), (.018, .060, .060), "steel_dark", .006)
    kit.box(f"caliper_{n}", parent, X(.025, sy * .116, 0), (.040, .044, .090), "steel_dark", .010)
    if front:
        kit.box(f"steerarm_{n}", parent, X(-.004, -.055, -.030), (.022, .050, .020), "steel_dark", .005)


# ---------------------------------------------------------------- arms

def arms(ctx, corner, c, P, G):
    out = 1 if corner[1] == "L" else -1
    length = abs(c.x) - HINGE
    ball_x = HINGE + length * REACH
    W = lambda x, y, z: Vector((out * x, c.y + y, c.z + z))
    node = {}
    for which, q in (("Upper", 1), ("Lower", -1)):
        node[which] = kit.joint(f"Arm_{corner}_{which}", ctx.root, W(HINGE, 0, q * BALL_DZ), "revolute", (0, 0, 1), role="arm")
        node[which]["corner"], node[which]["length"], node[which]["sign"] = corner, length, out
    paint = "steel_dark"

    def bush(par, tag, y, z, r=.024, w=.046):
        kit.cyl(f"bush_{tag}_{par.name}", par, W(HINGE, y - w / 2, z), W(HINGE, y + w / 2, z), r, paint, 14)
        kit.cyl(f"pin_{tag}_{par.name}", par, W(HINGE, y - w / 2 - .012, z), W(HINGE, y + w / 2 + .012, z), .009, "steel", 8)

    def ball(par, y, z):
        kit.cyl(f"ball_{par.name}{y}", par, W(ball_x, y, z - .015), W(ball_x, y, z + .015), .021, paint, 14)

    fronty = corner[0] == "F"
    zu, zl = BALL_DZ, -BALL_DZ
    if G["style"] == "tube":
        legs = G["legs"]                  # (fraction of length, half spread); both legs meet at the ball joint
        r = G["r"]
        for which, z in (("Upper", zu), ("Lower", zl)):
            par = node[which]
            crank = (0, .004, .003, -.004)  # shallow vertical crank, tucking toward the hub inside the rim
            for j in (-1, 1):
                bush(par, j, j * legs[0][1], z)
                kit.tube(f"leg{j}_{par.name}", par, [W(HINGE + length * k, j * y, z + dz * (1 if z > 0 else -1))
                                                     for (k, y), dz in zip(legs, crank)] + [W(ball_x, 0, z)], r, paint, 10, .05)
            ball(par, 0, z)
            k0, k1 = legs[2][0] + .09, legs[3][0]
            y0 = legs[2][1] + (legs[3][1] - legs[2][1]) * .09 / (k1 - legs[2][0])
            g = [(k0, -y0), (k0, y0), (k1, .012), (k1, -.012)]
            s = Soup()
            s.loft([[W(HINGE + length * k, y, z - .004) for k, y in g], [W(HINGE + length * k, y, z + .004) for k, y in g]])
            s.emit(f"gusset_{par.name}", par, paint)
        par = node["Lower"]
        bx, by, bz = G["bot"]
        kit.tube(f"shockbar_{par.name}", par, [W(bx, -legs[2][1], zl), W(bx, legs[2][1], zl)], .012, paint, 10)
        for dy in (-.044, .044):
            kit.box(f"shocktab{dy}_{par.name}", par, W(bx, by + dy, (zl + bz) / 2), (.036, .007, bz - zl + .030), paint, .003)
        if fronty:
            # tie rod rides on the lower arm: parallel to it, so it follows travel (not steer) exactly
            zt = -.030
            kit.tube(f"tierod_{par.name}", par, [W(HINGE - .02, -.056, zt), W(ball_x - .012, -.056, zt)], .008, "steel", 8)
            kit.cyl(f"tieboot_{par.name}", par, W(HINGE - .03, -.056, zt), W(HINGE + length * .30, -.056, zt), .021, "rubber", 12, .012)
    else:
        # high-clearance radius rods behind the axle, plus a trailing leg that carries the shock
        ya = .088
        up, lo = node["Upper"], node["Lower"]
        def link(par, path, hw, name):
            """Boxed link: path [(x, z, half height)] at y = ya."""
            s = Soup()
            s.loft([[W(x, ya + sy * hw, z + sz * hh) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, z, hh in path])
            s.emit(name, par, "steel_dark")
            s = Soup()  # raised rib on the aft face, as on the billet links
            s.loft([[W(x, ya + hw + o, z + sz * hh * .28) for o, sz in ((-.002, -1), (.003, -1), (.003, 1), (-.002, 1))] for x, z, hh in path[1:-1]])
            s.emit(name + "_rib", par, "steel")
        link(up, [(HINGE, zu, .017), (HINGE + .04, zu, .019), (ball_x - .07, zu, .019), (ball_x, zu, .015)], .016, f"link_{up.name}")
        link(lo, [(HINGE, zl, .020), (HINGE + .035, zl, .024), (HINGE + .125, zl + .062, .024), (ball_x - .17, zl + .062, .024),
                  (ball_x - .075, zl + .012, .021), (ball_x, zl, .016)], .018, f"link_{lo.name}")
        for par, z in ((up, zu), (lo, zl)):
            bush(par, 0, ya, z)
            kit.cyl(f"pivot_{par.name}", par, W(ball_x, 0, z), W(ball_x, ya + .026, z), .013, "steel", 12)
        bx, by, bz = G["bot"]
        pts = [(ball_x, -.010, zl), (.700, -.045, zl), (.590, -.110, zl), (bx, by, zl), (HINGE + .055, -.50, zl), (HINGE, -.555, zl)]
        half = [.018, .024, .032, .040, .030, .020]
        wide = [.016, .018, .022, .026, .022, .018]
        s, loops = Soup(), []
        for i, (x, y, z) in enumerate(pts):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            d = Vector((b[0] - a[0], b[1] - a[1])).normalized() * wide[i]
            loops.append([W(x + o * d.y, y - o * d.x, z + q * half[i]) for o, q in ((-1, -1), (1, -1), (1, .8), (.6, 1), (-.6, 1), (-1, .8))])
        s.loft(loops)
        s.emit(f"trailing_{lo.name}", lo, paint)
        bush(lo, 1, -.555, zl, .028, .05)
        for dx in (-.026, .026):
            kit.box(f"shocktab{dx}_{lo.name}", lo, W(bx + dx, by, bz - .012), (.007, .038, .062), paint, .003)
    # half shaft rides on the upper arm: same hinge x and radius, so it stays parallel to the arms and plunges
    # in the fixed diff cup exactly as a real CV shaft does
    up = node["Upper"]
    kit.cyl(f"shaft_{corner}", up, W(HINGE - .045, 0, 0), W(HINGE + length - .015, 0, 0), .0135, "steel_dark", 12)
    for tag, x, d in (("in", HINGE + .012, .070), ("out", HINGE + length - .040, -.066)):
        prof = [(0, .036), (.010, .039), (.018, .030), (.026, .034), (.034, .025), (.042, .029), (.052, .019), (.070, .0165)]
        if tag == "in" and P is IBEX:     # shorter arms: compress the boot so it clears the shock fork at bump
            prof = [(q * .72, r) for q, r in prof]
        kit.revolve(f"boot_{tag}_{corner}", up, W(x, 0, 0), (out * (1 if d > 0 else -1), 0, 0), prof, "rubber", 16, False)

    # coilover: damper on ShockTop, rod + spring on ShockBot
    trim = "aluminium" if P is ULTRA else "steel_dark"
    top, bot = W(*G["top"]), W(*G["bot"])
    st = kit.node(f"ShockTop_{corner}", ctx.root, top, joint="aim", target=f"ShockBot_{corner}", role="shock")
    sb = kit.node(f"ShockBot_{corner}", node["Lower"], bot, joint="aim", target=f"ShockTop_{corner}", role="shock")
    d = (bot - top)
    L = d.length
    d.normalize()
    u, w = kit._frame(d)
    s0, s1 = G["spring"]              # spring span measured from the lower eye
    R, br = P["spring_r"], P["body_r"]
    for nd, p in ((st, top), (sb, bot)):
        eye = Vector((0, 1, 0)) if G["style"] == "tube" else Vector((1, 0, 0))
        ew = .036 if G["style"] == "tube" and nd is sb else .022
        kit.cyl(f"eye_{nd.name}", nd, p - eye * ew, p + eye * ew, .012, "steel_dark", 14)
        kit.cyl(f"eyebolt_{nd.name}", nd, p - eye * (ew + .014), p + eye * (ew + .014), .008, "steel", 8)
    body_end = L - s0 - .055          # stays clear of the lower perch at full bump
    kit.cyl(f"cap_{corner}", st, top + d * .008, top + d * .050, br * .75, "steel_dark", 16, br * 1.12)
    kit.cyl(f"body_{corner}", st, top + d * .045, top + d * body_end, br, "steel_dark", 18)
    kit.revolve(f"collar_{corner}", st, top + d * .058, d, [(0, br), (0, br + .010), (.012, br + .010), (.012, br)], trim, 18)
    side = (u if abs(u.y) > abs(w.y) else w)
    side = side * (1 if side.y * (1 if fronty else -1) > 0 else -1)
    res = top + side * (br + .030)
    kit.cyl(f"reservoir_{corner}", st, res + d * -.010, res + d * .135, .023, trim, 16)
    kit.box(f"resclamp_{corner}", st, top + side * (br * .5 + .018) + d * .035, (.030, .050, .024), "steel_dark", .004)
    kit.cyl(f"rod_{corner}", sb, bot - d * (s0 - .03), bot - d * (s1 + .01), .0095, "steel", 12)
    if G["style"] == "tube":
        # fork straddling the half shaft, as on most double-wishbone driven axles
        for e in (-.029, .029):
            kit.box(f"fork{e}_{corner}", sb, bot - d * .066 + Vector((0, e, 0)), (.024, .012, .150), trim, .004,
                    (math.atan2(d.y, -d.z), math.atan2(-d.x, -d.z), 0))
        kit.cyl(f"clevis_{corner}", sb, bot - d * .122, bot - d * (s0 - .006), .033, trim, 16, .024)
    else:
        kit.cyl(f"clevis_{corner}", sb, bot, bot - d * (s0 - .006), .016, trim, 14, .022)
    seat = [(0, .012), (0, R + .009), (.007, R + .011), (.012, R + .004), (.012, .012)]
    kit.revolve(f"seat_lo_{corner}", sb, bot - d * (s0 - .010), -d, seat, trim, 24)
    kit.revolve(f"seat_hi_{corner}", sb, bot - d * (s1 - .002), -d, [(0, br + .003), (0, R + .004), (.010, R + .008), (.016, br + .010), (.016, br + .003)], trim, 24)
    n = int(P["turns"] * 12)
    coil = []
    for i in range(n + 1):
        k = i / n
        # closed, ground end coils like the real springs
        kk = (k * k * (3 - 2 * k)) * .15 + k * .85
        th = TAU * P["turns"] * k
        coil.append(bot - d * (s0 + P["wire"] + (s1 - s0 - 2 * P["wire"]) * kk) + (u * math.cos(th) + w * math.sin(th)) * R)
    sweep(f"spring_{corner}", sb, coil, P["wire"], ("steel_dark" if fronty else "steel") if ctx.paint == "paint_black" else ("spring_orange" if P is ULTRA else "steel_dark"), 7)


def driveline(ctx, axle, c, P):
    """Fixed diff housing, CV cups, arm-hinge rails and shock-top tabs."""
    y, z, par = c.y, c.z, ctx.chassis
    prof = [(-.185, 0), (-.185, .043), (-.12, .052), (-.085, .070), (.045, .074), (.085, .062), (.13, .048), (.185, .043), (.185, 0)]
    kit.revolve(f"diff_{axle}", par, (0, y, z), (1, 0, 0), prof, "steel_dark", 24, False)
    for i in range(8):
        th = TAU * i / 8
        q = Vector((.046, y + .066 * math.sin(th), z + .066 * math.cos(th)))
        kit.cyl(f"diffbolt{i}_{axle}", par, q, q + Vector((.010, 0, 0)), .006, "steel", 6)
    inward = 1 if axle == "F" else -1
    kit.cyl(f"pinion_{axle}", par, (0, y + inward * .05, z + .012), (0, y + inward * .17, z + .012), .050, "steel_dark", 18, .034)
    kit.cyl(f"yoke_{axle}", par, (0, y + inward * .165, z + .012), (0, y + inward * .21, z + .012), .026, "steel", 12)
    G = P["front" if axle == "F" else "rear"]
    ys = [-G["legs"][0][1], G["legs"][0][1]] if G["style"] == "tube" else [.088]
    for out in (1, -1):
        X = lambda a: Vector((out * a, y, z))
        kit.revolve(f"cup_{axle}{out}", par, X(0), (out, 0, 0), [(.18, 0), (.18, .032), (.215, .044), (HINGE + .010, .044), (HINGE + .010, .037), (HINGE - .06, .034), (HINGE - .06, 0)], "steel_dark", 20, False)
        for q in (1, -1):
            for yy in ys:
                for e in (-.031, .031):
                    kit.box(f"tab{axle}{out}{q}{yy:.3f}{e}", par, (out * (HINGE - .016), y + yy + e, z + q * BALL_DZ), (.070, .008, .052), "steel_dark", .003)
        if G["style"] == "link":
            for e in (-.034, .034):
                kit.box(f"tabT{axle}{out}{e}", par, (out * (HINGE - .016), y - .555 + e, z - BALL_DZ), (.070, .008, .058), "steel_dark", .003)
        tx, ty, tz = G["top"]
        for e in (-.029, .029):
            off = (0, e) if G["style"] == "tube" else (e, 0)
            kit.box(f"toptab{axle}{out}{e}", par, (out * (tx + off[0] - (.018 if off[0] == 0 else 0)), y + ty + off[1], z + tz + .010),
                    (.070, .007, .056) if off[0] == 0 else (.007, .060, .060), "steel_dark", .003)


def _build(ctx, P):
    R = ctx.spec["tire_r"]
    for corner in ("FL", "FR", "RL", "RR"):
        c = ctx.wheel_center(corner)
        out = 1 if corner[1] == "L" else -1
        front = corner[0] == "F"
        parent = kit.joint(f"Susp_{corner}", ctx.root, c, "prismatic", (0, 1, 0), -0.15, 0.15, "suspension")
        if front:
            parent = kit.joint(f"Steer_{corner}", parent, c, "revolute", (0, 1, 0), -math.radians(32), math.radians(32), "steer")
        wheel = kit.joint(f"Wheel_{corner}", parent, c, "continuous", (1, 0, 0), role="wheel_spin")
        wheel["radius"] = R
        tire(wheel, c, P, R)
        rim(wheel, c, out, P)
        upright(parent, c, out, front)
        arms(ctx, corner, c, P, P["front" if front else "rear"])
    for axle in "FR":
        driveline(ctx, axle, ctx.wheel_center(axle + "L"), P)


def build_ultra(ctx):
    _build(ctx, ULTRA)


def build_ibex(ctx):
    _build(ctx, IBEX)
