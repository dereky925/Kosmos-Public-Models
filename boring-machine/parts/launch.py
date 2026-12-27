"""Launch/reception cradle with four folding legs, thrust carriage, and a red 8-line self-propelled trailer.

Origin: on the ground, centred under the machine. Shield axis at z = AX. Rest pose = legs planted, trailer under the bed.
Leg maths uses (u, z): u = distance outboard from mid-bed along Y, so front and rear legs share one description.
"""
import json
import math
import os
from kit import *

AX = 3.40                  # shield axis height
SEAT_Y = -5.00             # cutterhead face when loaded
BED_Z = 1.03               # underside of the bed
CR_U0, CR_U1 = 4.30, 4.80  # cross-member depth
RAIL_A = 35.0              # rail angle off bottom dead centre
ROLL_R = 0.085
# leg points (u, z)
H, K, A = (4.55, 1.62), (1.60, 1.45), (4.80, 0.34)
T = (3.95, 2.323)
SHIN_F = {-1: 0.68, 1: 0.30}   # where the lift rams push on the shin (rear: nearer the knee, for the 16 deg launch tilt)
SHIN_OFF = 0.10
WHEEL_R, ARM = 0.34, 0.45
DECK_Z, DECK_Y0, DECK_Y1, PITCH = 1.00, -6.20, 5.00, 1.40


# ---- leg kinematics -----------------------------------------------------------------------------------------
def _rot(p, c, t):
    dx, dz = p[0] - c[0], p[1] - c[1]
    return c[0] + dx * math.cos(t) - dz * math.sin(t), c[1] + dx * math.sin(t) + dz * math.cos(t)


def _shin(f, off):
    """Point on the shin at fraction f knee->ankle, lifted off its centreline."""
    L = math.dist(K, A)
    ux, uz = (A[0] - K[0]) / L, (A[1] - K[1]) / L
    return K[0] + ux * L * f - uz * off, K[1] + uz * L * f + ux * off


def solve_leg(sy, lift=0.0, tilt=0.0):
    """hip, knee, foot (deg) that keep the ankle at its rest spot with a level pad. tilt <= 0 = nose down."""
    t = math.radians(-tilt) * sy                       # bed rotation seen in (u, z)
    piv = (4.80 * -sy, BED_Z)                          # front end of the bed, in this leg's u
    h = _rot(H, piv, t)
    k0 = _rot(K, piv, t)
    h, k0 = (h[0], h[1] + lift), (k0[0], k0[1] + lift)
    a, b, d = math.dist(H, K), math.dist(K, A), math.dist(h, A)
    ang = math.acos((a * a + d * d - b * b) / (2 * a * d))
    th = math.atan2(A[1] - h[1], A[0] - h[0]) - ang
    hip = (th - math.atan2(k0[1] - h[1], k0[0] - h[0]) + math.pi) % (2 * math.pi) - math.pi
    k2 = _rot(k0, h, hip)
    total = math.atan2(A[1] - k2[1], A[0] - k2[0]) - math.atan2(A[1] - K[1], A[0] - K[0])
    return [round(math.degrees(v), 3) for v in (hip, total - hip - t, -total)]


def _pose(lift, tilt, front, rear):
    p = {"Cradle_lift": lift, "Cradle_tilt": tilt}
    for c, v in (("FL", front), ("FR", front), ("RL", rear), ("RR", rear)):
        p.update({f"Leg_{c}_{j}": x for j, x in zip(("hip", "knee", "foot"), v)})
    return p


# ---- small helpers ------------------------------------------------------------------------------------------
def bolts(name, par, pts, d, r=0.016, h=0.014, m="steel_dark"):
    """Hex bolt heads at pts, standing along direction d."""
    d = Vector(d).normalized()
    for i, p in enumerate(pts):
        p = Vector(p)
        cyl(f"{name}{i}", par, p - d * 0.004, p + d * h, r, m, 6)


def pin(name, par, x0, x1, y, z, r, m="steel"):
    """Cross pin with retaining caps and a dark centre."""
    s = 1 if x1 > x0 else -1
    cyl(name, par, (x0, y, z), (x1, y, z), r, m, 18)
    cyl(name + "c", par, (x1 - s * 0.004, y, z), (x1 + s * 0.022, y, z), r * 1.35, "grey_light", 18)
    cyl(name + "d", par, (x1 + s * 0.02, y, z), (x1 + s * 0.028, y, z), r * 0.55, "steel_dark", 12)


def hm(q):
    """Head outline drawing coordinates -> final (squashed to the height seen in the footage)."""
    return (H[0] + (q[0] - H[0]) * (.88 if q[0] > H[0] else 1), 1.46 + (q[1] - 1.46) * .83)


def soft(pts):
    """One round of corner cutting."""
    out = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        out += [(p[0] * .78 + q[0] * .22, p[1] * .78 + q[1] * .22), (p[0] * .22 + q[0] * .78, p[1] * .22 + q[1] * .78)]
    return out


def disc_uz(c, r, a0, a1, n=10):
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def polar(r, deg):
    """Point (x, z) on radius r about the shield axis; deg from straight down toward +X."""
    return r * math.sin(math.radians(deg)), AX - r * math.cos(math.radians(deg))


# ---- cradle bed ---------------------------------------------------------------------------------------------
def crossmember(bed, tag, sy):
    ya, yb = sorted((sy * CR_U0, sy * CR_U1))
    out = sy * CR_U1
    rs = 2.17
    amax = math.degrees(math.asin(1.40 / rs))
    arc = [polar(rs, -amax + 2 * amax * i / 28) for i in range(29)]
    right = [(1.58, 1.70), (1.60, 1.46), (1.97, 1.46), (1.97, 1.26), (1.62, BED_Z)]
    prof = arc + right + [(-x, z) for x, z in reversed(right)]
    # two profile plates and a core set back from them make a visible box section
    plate(f"xm{tag}a", bed, prof, ya, ya + 0.05, "white", bevel=0.006)
    plate(f"xm{tag}b", bed, prof, yb - 0.05, yb, "white", bevel=0.006)
    core = [(x, z - 0.035) for x, z in arc] + [(1.55, 1.66), (1.57, 1.43), (1.94, 1.43), (1.94, 1.29), (1.60, 1.055)]
    core += [(-x, z) for x, z in reversed(core[29:])]
    plate(f"xm{tag}c", bed, core, ya + 0.045, yb - 0.045, "white_dirty")
    # round pivot plates on the outer face: two pairs and one big one a side
    for s in (-1, 1):
        for i, (x, z, r) in enumerate([(0.42, 1.145, .062), (0.60, 1.16, .062), (1.12, 1.27, .085), (1.72, 1.26, .085)]):
            cyl(f"xmp{tag}{s}{i}", bed, (s * x, out - sy * .01, z), (s * x, out + sy * .022, z), r, "grey_light", 18)
            cyl(f"xmq{tag}{s}{i}", bed, (s * x, out + sy * .018, z), (s * x, out + sy * .03, z), r * .58, "steel_dark", 14)
        # blue helical rotary actuator that turns the hip, coaxial with it, bedded in the notch
        y, z = sy * H[0], H[1]
        cyl(f"act{tag}{s}", bed, (s * 1.62, y, z), (s * 1.965, y, z), .135, "blue", 20)
        box(f"actf{tag}{s}", bed, (s * 1.79, y, 1.485), (.33, .40, .05), "blue")
        for i in range(4):
            x = s * (1.66 + i * .088)
            box(f"actl{tag}{s}{i}", bed, (x, y, 1.70), (.040, .20, .13), "blue")
            bolts(f"actb{tag}{s}{i}", bed, [(x, y + e, 1.51) for e in (-.17, .17)], (0, 0, 1))
        # bearing boss carrying the hip pin
        cyl(f"boss{tag}{s}", bed, (s * 1.955, y, z), (s * 2.005, y, z), .20, "white", 24)
        # end gusset under the boss
        box(f"gus{tag}{s}", bed, (s * 1.985, y, 1.40), (.035, .42, .26), "white")


def bed_build(bed):
    crossmember(bed, "F", -1)
    crossmember(bed, "R", 1)
    ye = 7.25
    for s in (-1, 1):
        t = "L" if s > 0 else "R"
        spans = [(-4.31, 4.31), (4.79, ye)]
        for k, (y0, y1) in enumerate(spans):
            ym, ln = (y0 + y1) / 2, y1 - y0
            z0 = BED_Z if k == 0 else 1.22
            box(f"rbi{t}{k}", bed, (s * 1.02, ym, (z0 + 1.52) / 2), (.04, ln, 1.52 - z0), "white")
            box(f"rbo{t}{k}", bed, (s * 1.44, ym, (z0 + 1.70) / 2), (.04, ln, 1.70 - z0), "white")
            box(f"rbb{t}{k}", bed, (s * 1.23, ym, z0 + .02), (.46, ln - .01, .04), "white_dirty")
            box(f"rbt{t}{k}", bed, (s * 1.23, ym, 1.40), (.39, ln - .02, .03), "white_dirty")
            n = max(2, round(ln / .95))
            for i in range(n + 1):
                y = y0 + .10 + (ln - .20) * i / n
                prism(f"rib{t}{k}{i}", bed, [(y - .012, z0 + .03), (y + .012, z0 + .03), (y + .012, 1.66), (y - .012, 1.66)],
                      s * 1.455, s * 1.52, "white", 0)
        # two running strips a side, r 2.112, so the skin clears them by 12 mm and sits on the rollers
        for j, (a0, a1) in enumerate(((29.2, 31.0), (39.0, 40.8))):
            b0, b1 = (270 + a0, 270 + a1) if s > 0 else (270 - a1, 270 - a0)
            arc_plate(f"strip{t}{j}", bed, 2.112, 2.158, b0, b1, -4.27, ye, "steel", 2, center=(0, AX))
        # rack for the thrust carriage
        box(f"rack{t}", bed, (s * 1.51, (-1.0 + ye) / 2, 1.735), (.09, ye + 1.0, .062), "steel_dark")
        nt = 82
        for i in range(nt):
            y = -.95 + i * .10
            box(f"rt{t}{i}", bed, (s * 1.51, y, 1.774), (.08, .05, .026), "steel", 0)
        # inboard walkway / service tray between rail beam and legs
        box(f"tray{t}", bed, (s * 1.70, 0, 1.13), (.36, 5.6, .03), "grey")
        for i in range(5):
            box(f"trb{t}{i}", bed, (s * 1.68, -2.6 + 1.3 * i, 1.085), (.42, .08, .06), "white")
        for i in range(3):
            pts = [(s * (1.60 + .06 * i), -4.35, 1.30 - .03 * i), (s * (1.60 + .06 * i), -3.5, 1.18),
                   (s * (1.60 + .06 * i), 3.4, 1.18), (s * (1.60 + .06 * i), 4.35, 1.30 - .03 * i)]
            tube(f"bh{t}{i}", bed, pts, .017, "hose", 6, .2)
        # blue valve block on the tray
        box(f"vb{t}", bed, (s * 1.72, 0, 1.25), (.26, .62, .20), "blue")
        for i in range(5):
            cyl(f"vs{t}{i}", bed, (s * 1.72, -.24 + .12 * i, 1.34), (s * 1.72, -.24 + .12 * i, 1.42), .025, "steel", 8)
            tube(f"vh{t}{i}", bed, [(s * 1.84, -.24 + .12 * i, 1.27), (s * 1.93, -.24 + .12 * i, 1.27),
                                    (s * 1.93, -.24 + .12 * i, 1.10)], .014, "hose", 6)
        # sheet end shoe at the front of the rail
        box(f"shoe{t}", bed, (s * 1.23, -4.30, 1.36), (.44, .04, .22), "white")
    for i, y in enumerate((-3.4, -1.7, 0, 1.7, 3.4)):
        box(f"tie{i}", bed, (0, y, 1.135), (2.02, .24, .17), "white")
        for s in (-1, 1):
            box(f"tief{i}{s}", bed, (s * .97, y, 1.17), (.06, .36, .25), "white")
    for i in range(4):
        y0, y1 = -3.3 + 1.7 * i, -1.8 + 1.7 * i
        s = 1 if i % 2 else -1
        cyl(f"diag{i}", bed, (-s * .95, y0, 1.13), (s * .95, y1, 1.13), .045, "white", 10)
    box("tieE", bed, (0, 7.12, 1.30), (2.02, .16, .14), "white")
    for s in (-1, 1):      # hard rubber packing under the bed, sits on the trailer deck
        for i, y in enumerate((-4.55, -3.4, -1.7, 0, 1.7, 3.4, 4.55)):
            box(f"pk{s}{i}", bed, (s * 1.23, y, 1.0175), (.44, .30, .031), "rubber", .003)
    # rollers
    a = math.radians(RAIL_A)
    ys = [-3.95 + .95 * i for i in range(12)]
    ratio = 360 / (2 * math.pi * ROLL_R)
    for s, t in ((1, "L"), (-1, "R")):
        for i, y in enumerate(ys):
            n = Vector((-s * math.sin(a), 0, math.cos(a)))
            tan = Vector((s * math.cos(a), 0, math.sin(a)))
            c = Vector((0, y, AX)) - n * (2.101 + ROLL_R)
            j = joint(f"Cradle_roller_{t}{i+1:02d}_spin", bed, c, "continuous", b2g(n.cross(Vector((0, -1, 0)))),
                      role="roller", mimic="Cradle_push", ratio=ratio)
            cyl(f"rl{t}{i}", j, c - tan * .105, c + tan * .105, ROLL_R, "steel", 20)
            for e in (-1, 1):
                cyl(f"rle{t}{i}{e}", j, c + tan * e * .10, c + tan * e * .165, .030, "steel_dark", 10)
            for k in range(2):  # drive dogs make the spin readable
                w = Vector((0, 1, 0)) if k else n
                cyl(f"rld{t}{i}{k}", j, c + w * .055 + tan * .10, c + w * .055 + tan * .112, .014, "steel_dark", 6)
            for e in (-1, 1):
                q = c + tan * e * .142 - n * .05
                box(f"rlb{t}{i}{e}", bed, q, (.036, .15, .17), "grey", rot=(0, -s * a, 0))


# ---- thrust carriage ----------------------------------------------------------------------------------------
def carriage(bed):
    y = 6.02
    push = joint("Cradle_push", bed, (0, y, AX), "prismatic", (0, 0, 1), 0, 6.0, "thrust", speed=.05)
    c = (0, AX)
    arc_plate("cp0", push, 1.87, 2.092, 215, 325, y + .035, y + .11, "white", 40, center=c)
    arc_plate("cp1", push, 1.87, 2.092, 215, 325, y + .66, y + .74, "white", 40, center=c)
    arc_plate("cpi", push, 1.875, 1.915, 216, 324, y + .10, y + .67, "white", 40, center=c)
    for s in (-1, 1):  # sole plates that ride on the rollers
        b = 270 + s * RAIL_A
        arc_plate(f"cs{s}", push, 2.05, 2.10, b - 7, b + 7, y + .005 + .03, y + .86, "steel", 8, center=c)
    for i in range(11):
        t = 218 + 10.4 * i
        arc_plate(f"cw{i}", push, 1.91, 2.088, t - .5, t + .5, y + .10, y + .67, "white", 1, center=c)
    for i in range(12):
        t = 217 + 9 * i
        arc_plate(f"cpad{i}", push, 1.90, 2.085, t + .8, t + 7.2, y - .012, y + .037, "steel_dark", 4, center=c)
    px, pz, pr = 1.51, 1.787 + .125, .125
    for s, t in ((1, "L"), (-1, "R")):
        box(f"cbr{t}", push, (s * 1.625, y + .39, 2.05), (.07, .72, .26), "white")
        cyl(f"cgb{t}", push, (s * 1.655, y + .385, pz + .04), (s * 1.74, y + .385, pz + .04), .125, "grey", 20)
        cyl(f"cmo{t}", push, (s * 1.735, y + .385, pz + .04), (s * 1.95, y + .385, pz + .04), .092, "motor_blue", 18)
        for i in range(4):
            cyl(f"cmf{t}{i}", push, (s * (1.78 + .04 * i), y + .385, pz + .04), (s * (1.79 + .04 * i), y + .385, pz + .04), .102, "motor_blue", 18)
        j = joint(f"Cradle_pinion_{t}_spin", push, (s * px, y + .385, pz), "continuous", (1, 0, 0), role="pinion",
                  mimic="Cradle_push", ratio=360 / (2 * math.pi * pr))
        cyl(f"pi{t}", j, (s * (px - .04), y + .385, pz), (s * (px + .04), y + .385, pz), pr - .012, "steel", 20)
        cyl(f"pis{t}", j, (s * (px + .03), y + .385, pz), (s * (px + .15), y + .385, pz), .035, "steel_dark", 10)
        for i in range(8):
            q = 2 * math.pi * i / 8
            box(f"pit{t}{i}", j, (s * px, y + .385 + math.cos(q) * pr * .95, pz + math.sin(q) * pr * .95), (.078, .03, .04),
                "steel", 0, rot=(q - math.pi / 2, 0, 0))
        tube(f"cho{t}", push, [(s * 1.90, y + .46, pz + .10), (s * 1.90, y + .62, pz + .20), (s * 1.62, y + .72, 2.10),
                               (s * 1.45, y + .78, 1.98)], .015, "hose", 6)
    marker("Shield_seat", push, (0, SEAT_Y, AX), "tbm_mount")


# ---- legs ---------------------------------------------------------------------------------------------------
def leg(bed, code):
    sy, sx = (-1 if code[0] == "F" else 1), (1 if code[1] == "L" else -1)
    n = f"lg{code}"
    P = lambda x, uz: (sx * x, sy * uz[0], uz[1])
    prof = lambda pts: [(sy * u, z) for u, z in pts]
    ax = (sy, 0, 0)     # +hip drops the knee (machine goes up), +knee folds the shin up
    hip = joint(f"Leg_{code}_hip", bed, P(2.35, H), "revolute", ax, -14, 10 if sy < 0 else 24, "leg", speed=4)
    knee = joint(f"Leg_{code}_knee", hip, P(2.50, K), "revolute", ax, -9 if sy < 0 else -46, 13.5, "leg", speed=6)
    foot = joint(f"Leg_{code}_foot", knee, P(2.50, A), "revolute", ax, -20, 20, "leg", speed=8)

    # thigh: box section inboard of the shin, tapering to the knee
    top = [(H[0] - .10, 1.86), (3.4, 1.80), (K[0] + .2, 1.66)] + disc_uz(K, .20, 90, 270) + \
          [(K[0] + .2, 1.27), (3.4, 1.38), (H[0] - .10, 1.41)]
    prism(n + "th", hip, prof(top), sx * 2.03, sx * 2.19, "white", .012)
    for i, (u, w) in enumerate(((2.15, .20), (2.65, .23), (3.15, .25), (3.65, .27))):   # flush access plates
        box(f"{n}ta{i}", hip, P(2.194, (u, 1.53)), (.012, .30, w), "grey_light", .004)
        bolts(f"{n}tb{i}_", hip, [P(2.198, (u + du, 1.53 + dz)) for du in (-.12, .12) for dz in (-w * .36, w * .36)], (sx, 0, 0), .011, .010)
    # knee clevis wraps behind the shin
    cheek = disc_uz(K, .20, 60, 300)[:] + [(K[0] - .02, 1.27), (K[0] - .34, 1.22), (K[0] - .36, 1.70)]
    cheek = [(K[0] - .42, 1.22), (K[0] - .42, 1.68), (K[0] - .10, 1.70)] + disc_uz(K, .20, 80, -80, 12) + [(K[0] - .10, 1.20)]
    prism(n + "kc", hip, prof(cheek), sx * 2.79, sx * 2.85, "white")
    prism(n + "ki", hip, prof(cheek), sx * 2.18, sx * 2.23, "white")
    box(n + "kb", hip, P(2.51, (K[0] - .355, 1.45)), (.58, .12, .44), "white")
    pin(n + "kp", hip, sx * 2.03, sx * 2.86, sy * K[0], K[1], .075)
    # hip knuckle: pin and rounded fingers
    pin(n + "hp", hip, sx * 1.99, sx * 2.84, sy * H[0], H[1], .105)
    for i, x in enumerate((2.02, 2.28, 2.41, 2.54, 2.67, 2.80)):
        r = .235 if i else .26
        prism(f"{n}hf{i}", hip, prof(disc_uz(H, r, 0, 345, 22)), sx * (x - .032), sx * (x + .032), "white", .010)
    # head: convex shell at the outboard end, open at the back so the red rams show
    side = [(4.36, 1.62), (4.40, 1.46), (4.60, 1.42), (4.80, 1.62), (4.93, 1.86), (4.97, 2.12), (4.91, 2.38), (4.76, 2.60),
            (4.52, 2.74), (4.24, 2.79), (3.98, 2.74), (3.82, 2.60), (3.80, 2.44), (3.92, 2.34), (4.10, 2.30), (4.22, 2.16),
            (4.30, 1.95)]
    for i, (x0, x1) in enumerate(((2.215, 2.255), (2.745, 2.785))):
        prism(f"{n}hs{i}", hip, prof(soft([hm(q) for q in side])), sx * x0, sx * x1, "white", .010)
    ro = [(4.74, 1.64), (4.86, 1.88), (4.90, 2.12), (4.85, 2.35), (4.71, 2.55), (4.49, 2.68), (4.24, 2.73), (4.02, 2.69)]
    ri = [(u - (u - 4.2) * .09 - .02, z - .035) for u, z in ro]
    prism(n + "hsh", hip, prof([hm(q) for q in ro + ri[::-1]]), sx * 2.25, sx * 2.75, "white", 0)
    crest = [(4.86, 1.80), (5.07, 2.10), (5.03, 2.44), (4.86, 2.73), (4.57, 2.91), (4.24, 2.95), (3.96, 2.86), (4.02, 2.69),
             (4.24, 2.72), (4.49, 2.67), (4.70, 2.54), (4.84, 2.35), (4.89, 2.12)]
    for i, x in enumerate((2.37, 2.50, 2.63)):
        prism(f"{n}hc{i}", hip, prof(soft([hm(q) for q in crest])), sx * (x - .024), sx * (x + .024), "white", 0)
    pin(n + "tp", hip, sx * 2.20, sx * 2.79, sy * T[0], T[1], .06)
    box(n + "hw", hip, P(2.205, (4.36, 1.86)), (.03, .24, .22), "white")
    # hoses over the head
    for i, x in enumerate((2.31, 2.435, 2.565, 2.69)):
        pts = [P(x, (4.80, 1.60)), P(x, (4.95, 1.86)), P(x, (5.02, 2.13)), P(x, (4.96, 2.43)), P(x, (4.77, 2.68)),
               P(x, (4.50, 2.81)), P(x, (4.22, 2.85)), P(x, (3.96, 2.78)), P(x, (3.84, 2.60))]
        pts = [P(x, hm((sy * q[1], q[2]))) for q in pts]
        tube(f"{n}ho{i}", hip, pts, .019, "hose", 7, .10)
    for i, uz in enumerate(((5.03, 2.10), (4.80, 2.70), (4.24, 2.89))):
        box(f"{n}hb{i}", hip, P(2.50, hm(uz)), (.44, .05, .05), "steel_dark")
    for k, (u, z) in enumerate(((4.62, 2.30), (4.52, 2.05))):
        u, z = hm((u, z))
        cyl(f"{n}hd{k}", hip, P(2.78, (u, z)), P(2.80, (u, z)), .085 - .02 * k, "grey_light", 18)
        cyl(f"{n}hx{k}", hip, P(2.796, (u, z)), P(2.806, (u, z)), .05 - .01 * k, "steel_dark", 14)

    # shin: two deep rails with an open slot, solid nose at the toe
    S_ = _shin
    rail = [S_(-.055, .02), S_(-.03, .11), S_(.08, .13), S_(.45, .17), S_(.80, .14), S_(.93, .10), S_(1.02, .06), S_(1.03, -.05),
            S_(.95, -.08), S_(.72, -.15), S_(.40, -.14), S_(.06, -.12), S_(-.04, -.10)]
    for i, (x0, x1) in enumerate(((2.25, 2.315), (2.685, 2.75))):
        prism(f"{n}sr{i}", knee, prof(rail), sx * x0, sx * x1, "white", .012)
        for q, f in enumerate((.22, .50)):   # flange doublers
            prism(f"{n}sd{i}{q}", knee, prof([S_(f - .09, -.07), S_(f - .09, .07), S_(f + .09, .08), S_(f + .09, -.08)]),
                  sx * (x1 - .002 if i else x0 + .002), sx * (x1 + .010 if i else x0 - .010), "grey_light", .004)
    f = SHIN_F[sy]
    prism(n + "sn", knee, prof([S_(.84, .11), S_(.93, .085), S_(.985, .05), S_(.965, -.06), S_(.90, -.075), S_(.84, -.09)]),
          sx * 2.31, sx * 2.69, "white")
    prism(n + "sk", knee, prof([S_(.055, .10), S_(.12, .11), S_(.12, -.11), S_(.055, -.10)]), sx * 2.31, sx * 2.69, "white")
    g = f - .20 if sy < 0 else .62
    prism(n + "sm", knee, prof([S_(g, .13), S_(g + .035, .13), S_(g + .035, -.11), S_(g, -.11)]), sx * 2.31, sx * 2.69, "white")
    cyl(n + "se", knee, P(2.255, K), P(2.745, K), .125, "white", 20)
    pin(n + "bp", knee, sx * 2.24, sx * 2.765, sy * S_(f, SHIN_OFF)[0], S_(f, SHIN_OFF)[1], .055, "red")
    for i, x in enumerate((2.30, 2.70)):
        c = S_(f, SHIN_OFF)
        cyl(f"{n}bl{i}", knee, P(x - .03, c), P(x + .03, c), .115, "red", 16)
    pin(n + "ap", knee, sx * 2.24, sx * 2.765, sy * A[0], A[1], .055)

    # foot: dark skid with white ears
    pad = [(A[0] - .55, .0), (A[0] + .42, .0), (A[0] + .56, .10), (A[0] + .50, .135), (A[0] - .48, .135), (A[0] - .60, .08)]
    prism(n + "fp", foot, prof(pad), sx * 2.13, sx * 2.87, "steel_dark", .010)
    box(n + "ft", foot, P(2.50, (A[0] - .02, .147)), (.60, .74, .03), "white")
    ear = [(A[0] - .28, .15), (A[0] + .28, .15)] + disc_uz(A, .115, 10, 170, 8)
    for i, x in enumerate((2.345, 2.655)):
        prism(f"{n}fe{i}", foot, prof(ear), sx * (x - .022) if 0 else sx * (x + (-.155 if i == 0 else .105)),
              sx * (x + (-.110 if i == 0 else .150)), "white", .006)
    bolts(n + "fb", foot, [P(x, (A[0] + du, .16)) for x in (2.30, 2.70) for du in (-.33, .29)], (0, 0, 1), .022, .02)
    marker(f"Leg_{code}_sole", foot, P(2.50, (A[0], 0)), "ground_contact")

    b = S_(f, SHIN_OFF)
    stow = ram_len(sy, 13)
    L0 = math.dist(T, b)
    for i, x in enumerate((2.402, 2.598)):
        nm = f"Leg_{code}_ram_{i+1}"
        na, _ = ram(nm, hip, P(x, T), knee, P(x, b), .088, stroke=stow - .03 - .38 * L0, barrel_mat="red", seg=18)
        ta, tb = Vector(P(x, T)), Vector(P(x, b))
        d = (tb - ta).normalized()
        q = Vector((0, sy, 0))
        q = (q - d * q.dot(d)).normalized() * .098
        tube(nm + "_pipe", na, [ta + d * .16 + q, ta + d * (.55 * L0) + q], .013, "steel", 6)


def ram_len(sy, knee_deg):
    return math.dist(T, _rot(_shin(SHIN_F[sy], SHIN_OFF), K, math.radians(knee_deg)))


# ---- trailer ------------------------------------------------------------------------------------------------
def axle(deck, i, side, y):
    sx = 1 if side == "L" else -1
    n, x, t = f"Axle_{i+1:02d}_{side}", sx * .96, f"ax{i}{side}"
    st = joint(n + "_steer", deck, (x, y, .83), "revolute", (0, 1, 0), -60, 60, "trailer_steer",
               mimic="Trailer_steer", ratio=(3.5 - i) / 3.5)
    ys, zs = y - .24, WHEEL_R
    cyl(t + "sl", st, (x, y, .80), (x, y, .835), .19, "steel_dark", 20)
    neck = [(ys - .13, .80), (y + .14, .80), (y + .14, .72), (ys + .10, .69), (ys + .075, .42)] + \
           [(ys + .075 * math.cos(a), zs + .075 * math.sin(a)) for a in (0, -.8, -1.57, -2.35, -3.14)] + [(ys - .10, .50)]
    prism(t + "nk", st, neck, x - .065, x + .065, "red")
    for e in (-1, 1):
        prism(f"{t}nc{e}", st, [(ys - .11, .50), (ys - .075, .29), (ys + .06, .29), (ys + .06, .46)], x + e * .066, x + e * .15, "red")
    cyl(t + "sp", st, (x - .17, ys, zs), (x + .17, ys, zs), .032, "steel", 12)
    sw = joint(n + "_swing", st, (x, ys, zs), "revolute", (-1, 0, 0), -14, 27, "suspension",
               mimic="Trailer_deck_lift", ratio=math.degrees(1 / ARM))
    ya = ys + ARM
    arm = [(ys + .09, zs - .05), (ya, zs - .07), (ya + .07, zs), (ya, zs + .07), (ys + .26, zs + .085), (ys + .09, zs + .06)]
    prism(t + "am", sw, arm, x - .055, x + .055, "red")
    sp = joint(n + "_spin", sw, (x, ya, zs), "continuous", (1, 0, 0), role="wheel", mimic="Trailer_drive",
               ratio=360 / (2 * math.pi * WHEEL_R))
    cyl(t + "ax", sp, (x - .30, ya, zs), (x + .30, ya, zs), .045, "steel_dark", 12)
    R = WHEEL_R
    tyre = [(-.105, .20), (-.122, .25), (-.120, .305), (-.095, R), (-.035, R), (-.030, R - .014), (.030, R - .014), (.035, R),
            (.095, R), (.120, .305), (.122, .25), (.105, .20)]
    for e in (-1, 1):
        c = (x + e * .20, ya, zs)
        revolve(f"{t}ty{e}", sp, c, (1, 0, 0), tyre, "rubber", 26)
        o = e
        rim = [(-.10 * o, .203), (.112 * o, .203), (.112 * o, .182), (.05 * o, .170), (.03 * o, .085), (.05 * o, .075), (.05 * o, .02), (-.10 * o, .02)]
        revolve(f"{t}ri{e}", sp, c, (1, 0, 0), rim, "grey_light", 18)
        cyl(f"{t}hb{e}", sp, (c[0] + e * .02, ya, zs), (c[0] + e * .10, ya, zs), .060, "steel_dark", 12)
        for k in range(6):
            q = math.pi * k / 3
            cyl(f"{t}nu{e}{k}", sp, (c[0] + e * .034, ya + .115 * math.cos(q), zs + .115 * math.sin(q)),
                (c[0] + e * .058, ya + .115 * math.cos(q), zs + .115 * math.sin(q)), .014, "steel_dark", 6)
    ram(n + "_ram", st, (x, y - .02, .70), sw, (x, ys + .33, zs + .05), .042, barrel_mat="grey", seg=10)


def trailer(root):
    tr = node("Trailer", root, (0, 0, 0), role="trailer", wheel_radius=WHEEL_R)
    drv = joint("Trailer_drive", tr, (0, 0, 0), "prismatic", (0, 0, 1), -40, 40, "trailer_drive", speed=.8)
    deck = joint("Trailer_deck_lift", drv, (0, 0, DECK_Z), "prismatic", (0, 1, 0), -.10, .20, "trailer_lift", speed=.02)
    ym, ln = (DECK_Y0 + DECK_Y1) / 2, DECK_Y1 - DECK_Y0
    for k in range(4):     # deck plates with visible seams
        l4 = ln / 4
        box(f"dk{k}", deck, (0, DECK_Y0 + l4 * (k + .5), .975), (2.98, l4 - .012, .05), "red")
    box("dkc", deck, (0, ym, .935), (2.90, ln - .04, .04), "steel_dark")
    box("spine", deck, (0, ym, .70), (.44, ln - .10, .44), "red")
    box("spf", deck, (0, ym, .475), (.52, ln - .10, .03), "red")
    for s in (-1, 1):
        box(f"edge{s}", deck, (s * 1.475, ym, .905), (.045, ln, .11), "red")
        box(f"edgef{s}", deck, (s * 1.455, ym, .845), (.085, ln, .018), "red")
        for i in range(8):
            y = DECK_Y0 + .70 + PITCH * i
            y2 = y - .62     # transverse bracket between axle lines, tapered
            plate(f"cb{s}{i}", deck, [(s * .20, .92), (s * 1.46, .92), (s * 1.46, .85), (s * .60, .74), (s * .20, .56)], y2 - .02, y2 + .02, "red")
            box(f"cbv{s}{i}", deck, (s * 1.485, y2, .87), (.05, .13, .16), "red")
            cyl(f"cbr{s}{i}", deck, (s * 1.50, y2, .85), (s * 1.525, y2, .85), .032, "steel_dark", 10)
            cyl(f"slew{s}{i}", deck, (s * .96, y, .835), (s * .96, y, .922), .22, "red", 22)
            box(f"rf{s}{i}", deck, (s * 1.501, y + .25, .925), (.006, .10, .035), "lamp_amber" if i % 2 else "decal_white", 0)
            for q in (-.12, 0):
                tube(f"dh{s}{i}{q}", deck, [(s * .21, y + .30 + q, .66), (s * .27, y + .30 + q, .70), (s * .29, y + .28 + q, .815),
                                            (s * .60, y + .20 + q, .82), (s * .78, y + .10 + q * .5, .845)], .013, "hose", 6)
        tube(f"line{s}", deck, [(s * 1.40, DECK_Y0 + .05, .88), (s * 1.40, DECK_Y1 - .05, .88)], .012, "hose", 6)
    for i in range(7):     # lashing pockets and lids
        for s in (-1, 1):
            box(f"lp{s}{i}", deck, (s * 1.25, DECK_Y0 + 1.3 + 1.4 * i, 1.001), (.12, .20, .006), "steel_dark", 0)
    for s in (-1, 1):
        box(f"lid{s}", deck, (s * .55, DECK_Y0 + .75, 1.004), (.18, .62, .012), "decal_red", .004)
    box("tailp", deck, (0, DECK_Y1 + .02, .80), (2.9, .05, .30), "red")
    for s in (-1, 1):
        cyl(f"tl{s}", deck, (s * 1.25, DECK_Y1 + .04, .82), (s * 1.25, DECK_Y1 + .06, .82), .05, "decal_red", 14)
        for k in (-1, 1):
            box(f"cpl{s}{k}", deck, (s * .9 + k * .05, DECK_Y1 + .10, .80), (.035, .16, .20), "red")

    # power pack
    p0, p1 = -11.10, -6.52
    yc, pl = (p0 + p1) / 2, p1 - p0
    box("pp", deck, (0, yc, .645), (2.90, pl - .06, .62), "red")
    box("ppt", deck, (0, yc, .985), (2.99, pl, .07), "red")
    box("ppb", deck, (0, yc, .335), (2.99, pl, .07), "red")
    box("ppw", deck, (0, yc, 1.022), (2.86, pl - .12, .010), "white", .003)
    for i, (x, y, w, l, m) in enumerate(((-.9, -10.3, .6, .5, "steel_dark"), (.9, -10.3, .6, .5, "steel_dark"), (.85, -9.2, .7, .9, "grey_light"),
                                         (-.85, -9.2, .7, .9, "grey_light"), (0, -8.4, .8, .5, "grey_light"), (.8, -7.4, .9, .9, "grey_light"),
                                         (-.8, -7.4, .9, .9, "grey_light"))):
        box(f"pth{i}", deck, (x, y, 1.030), (w, l, .012), m, .004)
        if m == "steel_dark":
            for k in range(6):
                box(f"ptg{i}{k}", deck, (x, y - .2 + .08 * k, 1.040), (w - .06, .025, .014), "grey", 0)
        else:
            box(f"ptk{i}", deck, (x, y - l * .38, 1.041), (.12, .03, .014), "steel_dark", 0)
    posts = [p0 + .06, -10.02, -8.86, -7.70, p1 - .06]
    for s in (-1, 1):
        t = "L" if s > 0 else "R"
        X = s * 1.455
        for i, y in enumerate(posts):
            box(f"pps{t}{i}", deck, (s * 1.468, y, .66), (.055, .10, .60), "red")
        for i in range(4):
            a, b = posts[i] + .06, posts[i + 1] - .06
            c, w = (a + b) / 2, b - a
            if i == 1:      # two round lifting ports
                box(f"ppd{t}{i}", deck, (X, c, .655), (.03, w, .50), "grey_light")
                for k in (-1, 1):
                    cyl(f"ppo{t}{k}", deck, (X, c + k * w * .34, .66), (X + s * .025, c + k * w * .34, .66), .11, "steel_dark", 20)
                    cyl(f"ppq{t}{k}", deck, (X + s * .02, c + k * w * .34, .66), (X + s * .03, c + k * w * .34, .66), .075, "rubber", 18)
            elif i == 2:    # radiator grille
                box(f"ppd{t}{i}", deck, (X, c, .655), (.03, w, .50), "grey_light")
                box(f"ppg{t}", deck, (X + s * .012, c, .62), (.02, w - .14, .36), "steel_dark")
                for k in range(9):
                    box(f"ppl{t}{k}", deck, (X + s * .026, c, .47 + .038 * k), (.014, w - .18, .013), "grey", 0)
            else:
                for k in (-1, 1):
                    box(f"ppd{t}{i}{k}", deck, (X, c + k * w * .27, .655), (.03, w * .44, .50), "grey_light")
                    box(f"pph{t}{i}{k}", deck, (X + s * .022, c + k * w * .10, .66), (.02, .03, .12), "steel_dark", .003)
                    for q in (-.17, .17):
                        cyl(f"ppi{t}{i}{k}{q}", deck, (X + s * .02, c + k * w * .485, .655 + q - .03), (X + s * .02, c + k * w * .485, .655 + q + .03), .012, "steel", 8)
                for k in range(3):
                    cyl(f"ppr{t}{i}{k}", deck, (X, c, .50 + .15 * k), (X + s * .015, c, .50 + .15 * k), .035, "steel", 12)
        wm = lambda u, v, y0=0, s=s: (s * 1.4965, y0 + s * u, .958 + v)
        text(f"ptx{t}", deck, "SPMT 08", .085, "decal_white", lambda u, v: wm(u, v, -10.95 if s > 0 else -10.3), .002)
        text(f"pty{t}", deck, "60 t / AXLE", .055, "decal_white", lambda u, v: wm(u, v + .01, -8.6 if s > 0 else -8.1), .002)
        box(f"pyl{t}", deck, (s * 1.497, -11.02, .985), (.006, .11, .05), "yellow", 0)
        # hose tangle at the joint, and coupling lugs
        for k in range(6):
            z = .45 + .075 * k
            tube(f"pj{t}{k}", deck, [(s * (1.10 + .05 * (k % 3)), p1 - .04, z), (s * (1.18 + .05 * (k % 3)), p1 + .12, z - .10),
                                     (s * (1.05 + .06 * (k % 2)), p1 + .24, z + .02), (s * 1.0, DECK_Y0 + .10, .70 + .03 * k)],
                 .017, "hose_red" if k == 2 else "hose", 6, .10)
        for k in (-1, 1):
            box(f"pc{t}{k}", deck, (s * .55 + k * .06, (p1 + DECK_Y0) / 2, .75), (.035, .42, .22), "red")
        cyl(f"pcp{t}", deck, (s * .55 - .10, -6.36, .75), (s * .55 + .10, -6.36, .75), .04, "steel", 12)
        cyl(f"hl{t}", deck, (s * 1.15, p0 + .02, .70), (s * 1.15, p0 - .02, .70), .07, "lamp_white", 16)
        cyl(f"hr{t}", deck, (s * 1.15, p0 + .02, .70), (s * 1.15, p0 - .012, .70), .085, "steel_dark", 16)
        cyl(f"bc{t}", deck, (s * 1.25, p0 + .18, 1.02), (s * 1.25, p0 + .18, 1.14), .045, "lamp_amber", 12)
        for k in (-1, 1):
            box(f"tow{t}{k}", deck, (s * .45 + k * .04, p0 - .05, .42), (.025, .14, .14), "red")
    box("fgr", deck, (0, p0 + .015, .66), (1.5, .05, .40), "steel_dark")
    for k in range(9):
        box(f"fgl{k}", deck, (0, p0 - .012, .50 + .04 * k), (1.44, .014, .016), "grey", 0)
    box("rcv", deck, (.95, p0 + .22, 1.11), (.22, .16, .18), "yellow")
    tube("ant", deck, [(.95, p0 + .22, 1.18), (.95, p0 + .22, 1.42)], .008, "steel_dark", 6)
    tube("exh", deck, [(-.35, -7.9, 1.0), (-.35, -7.9, 1.18), (-.35, -7.70, 1.26)], .04, "steel_dark", 10)

    # virtual steering input, shown as a pointer on a dial
    sc = (0, -10.35, 1.028)
    cyl("dial", deck, sc, (0, -10.35, 1.042), .20, "grey", 24)
    for k in range(-2, 3):
        q = math.radians(30 * k)
        box(f"dt{k}", deck, (.17 * math.sin(q), -10.35 - .17 * math.cos(q), 1.044), (.012, .04, .008), "decal_white", 0, rot=(0, 0, q))
    js = joint("Trailer_steer", deck, (0, -10.35, 1.042), "revolute", (0, 1, 0), -60, 60, "trailer_steer_input", speed=15)
    v = [(-.025, -10.30), (.025, -10.30), (.02, -10.42), (.045, -10.42), (0, -10.51), (-.045, -10.42), (-.02, -10.42)]
    mesh("ptr", js, [(x, y, z) for z in (1.046, 1.062) for x, y in v],
         [tuple(range(7)), tuple(range(7, 14))] + [(i, (i + 1) % 7, (i + 1) % 7 + 7, i + 7) for i in range(7)], "yellow")
    for i in range(8):
        for side in "LR":
            axle(deck, i, side, DECK_Y0 + .70 + PITCH * i)


# ---- assembly -----------------------------------------------------------------------------------------------
STOWED = [-3.0, 13.0, -10.0]


def _fit_check():
    """LAUNCH_FIT=1: hang the real cutterhead and shields on Shield_seat to check fit. Never set it for an export."""
    import cutterhead
    import shields
    c = Ctx()
    cutterhead.build(c)
    shields.build(c)
    c.root.parent = bpy.data.objects["Shield_seat"]


def build(ctx):
    lift = joint("Cradle_lift", ctx.root, (0, 0, BED_Z), "prismatic", (0, 1, 0), -.50, .40, "cradle", speed=.03)
    tilt = joint("Cradle_tilt", lift, (0, -4.80, BED_Z), "revolute", (-1, 0, 0), -16, 0, "cradle", speed=1)
    bed_build(tilt)
    carriage(tilt)
    for c in ("FL", "FR", "RL", "RR"):
        leg(tilt, c)
    trailer(ctx.root)
    sol = lambda l, t=0: _pose(l, t, solve_leg(-1, l, t), solve_leg(1, l, t))
    r = ctx.root
    r["pose_planted"] = json.dumps(sol(0))
    r["pose_stowed"] = json.dumps(_pose(0, 0, STOWED, STOWED))
    r["pose_raised"] = json.dumps(sol(.40))
    r["pose_launch"] = json.dumps(sol(LAUNCH_LIFT, -16))
    # feet stay flat and still only along these solved keys: interpolate between neighbours, not end to end
    r["pose_lift_track"] = json.dumps([sol(l) for l in (-.5, -.4, -.3, -.2, -.1, 0, .1, .2, .3, .4)])
    r["pose_launch_track"] = json.dumps([sol(round(LAUNCH_LIFT * i / 8, 4), -2 * i) for i in range(9)])
    if os.environ.get("LAUNCH_FIT"):
        _fit_check()


LAUNCH_LIFT = -.42
