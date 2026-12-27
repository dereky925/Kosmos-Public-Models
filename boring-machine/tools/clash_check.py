"""Whole-machine clash check on an exported GLB. Lists mesh pairs that touch in a pose but not at rest.
usage: Blender -b --factory-startup --python tools/clash_check.py -- build/tbm.glb hinges|inside
Aim-driven parts (rams, hoses, bellows) are skipped: they are solved at run time."""
import bpy, math, sys, time
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
glb, part = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
O = bpy.data.objects; bpy.context.view_layer.update()
g2b = lambda a: Vector((a[0], -a[2], a[1]))
J = {o.name: o for o in O if 'joint' in o.keys() and o['joint'] != 'aim'}
def chain(o):
    while o: yield o; o = o.parent
def aimed(o): return any('joint' in p.keys() and p['joint'] == 'aim' for p in chain(o))
M = [o for o in O if o.type == 'MESH' and not aimed(o)]
anc = {o.name: {p.name for p in chain(o)} for o in M}
loc = {o.name: ([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in M}
ybb = {o.name: [(o.matrix_world @ Vector(c)).y for c in o.bound_box] for o in M}
def fk(v):
    for k in v:
        assert k in J, k
        assert J[k]['min'] - 1e-4 <= v[k] <= J[k]['max'] + 1e-4, (k, v[k], J[k]['min'], J[k]['max'])
    v = dict(v)
    for _ in range(4):
        for k, o in J.items():
            if o.get('mimic') in v: v[k] = o.get('ratio', 1) * v[o['mimic']] + o.get('offset', 0)
    W = {}
    def w(o):
        if o.name not in W:
            m = (w(o.parent) if o.parent else Matrix.Identity(4)) @ o.matrix_local
            if v.get(o.name):
                a = g2b(o['axis'])
                m = m @ (Matrix.Translation(a * v[o.name]) if o['joint'] == 'prismatic' else Matrix.Rotation(math.radians(v[o.name]), 4, a))
            W[o.name] = m
        return W[o.name]
    return w
def tree(ms, w):
    vs, fs, own = [], [], []
    for o in ms:
        b = len(vs); m = w(o); V, F = loc[o.name]
        vs += [m @ c for c in V]; fs += [[b + i for i in f] for f in F]; own += [o.name] * len(F)
    return (BVHTree.FromPolygons(vs, fs), own, vs, fs) if fs else None
def hits(A, B, w):
    a, b = tree(A, w), tree(B, w); r = {}
    if a and b:
        for i, k in a[0].overlap(b[0]):
            d = r.setdefault((a[1][i], b[1][k]), [0, a[2][a[3][i][0]]]); d[0] += 1
    return r
nposes = nclash = 0
def check(node, poses, span=3.0, drop=()):
    global nposes, nclash
    keep = [o for o in M if not any(n.startswith(drop) for n in anc[o.name])] if drop else M
    assert node in O, node
    A = [o for o in keep if node in anc[o.name]]
    if node.startswith(('Gantry', 'Artic')):          # a long train: only look near the hinge
        h = O[node].matrix_world.translation.y; lo, hi = h - 11, h + 11
        A = [o for o in A if min(ybb[o.name]) < hi]
    else:
        lo = min(min(ybb[o.name]) for o in A) - span; hi = max(max(ybb[o.name]) for o in A) + span
    an = {o.name for o in A}
    B = [o for o in keep if node not in anc[o.name] and max(ybb[o.name]) > lo and min(ybb[o.name]) < hi]
    base = hits(A, B, fk({}))
    for p in poses:
        nposes += 1
        new = {k: d for k, d in hits(A, B, fk(p)).items() if k not in base}
        if new:
            nclash += 1
            print('CLASH', node, p)
            for k, d in sorted(new.items(), key=lambda t: -t[1][0])[:6]: print('CLASH     ', k, d[0], [round(x, 2) for x in d[1]])
t0 = time.time()
if part == 'hinges':
    y, p, e = 'Artic_yaw', 'Artic_pitch', 'Artic_extend'
    Y, P, Q = J[y]['max'], J[p]['max'], J[p]['min']
    check(y, [{y: a, p: b} for a, b in ((Y, P), (-Y, P), (Y, Q), (-Y, Q), (Y, 0), (-Y, 0), (0, P), (0, Q))] + [{e: J[e]['max']}, {e: J[e]['min']}])
    for i in range(1, 9):
        y, p = f'Gantry_{i:02d}_yaw', f'Gantry_{i:02d}_pitch'
        a0, a1, b0, b1 = J[y]['min'], J[y]['max'], J[p]['min'], J[p]['max']
        c = [(a1, b1), (a0, b1), (a1, b0), (a0, b0), (a1, 0), (0, b0), (0, b1), (a1, b1 / 2), (a0, b1 / 2)]
        check(y, [{y: a, p: b} for a, b in c])
else:
    R, T, X = 'Erector_rotate', 'Erector_travel', 'Erector_arm_L_extend'
    check(R, [{R: a, T: t} for a in range(-180, 180, 30) for t in (-0.4, 1.6)] , drop=('Shuffler_segment',))
    check(R, [{R: a, T: 0, X: 0.45} for a in range(-180, 180, 60)], drop=('Shuffler_segment',))
    check('ThrustJack_01_extend', [{'ThrustJack_01_extend': 1.62}])
    for j, vals in (('Shuffler_travel', (-0.5, 1.5, 3.14)), ('Transfer_travel', (2.75, 5.25)), ('Hoist_travel', (-4.85, 3.35)),
                    ('Hoist_G01_travel', (-1.25, 0.70)), ('Cutterhead_spin', (15, 30, 45, 60, 75))):
        if j in J and J[j]['joint'] == 'continuous': J[j]['min'], J[j]['max'] = -1e9, 1e9
        check(j, [dict({j: v}, **({'Shuffler_lift': 0.08} if j == 'Shuffler_travel' else {})) for v in vals])
print(f'CLASH done {part}: {nposes} poses, {nclash} with new contacts, {len(M)} meshes, {time.time()-t0:.0f} s')
