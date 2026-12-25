"""Weathered finish: procedural dust, mud and edge wear baked into two texture atlases.

Everything is computed here from the model's own geometry (position, normal, material, edges), so no
photo pixels are used. Runs after the per-pivot join; emissive (lamp) faces keep their own materials.
"""
import math

import bpy
import numpy as np

import kit

DUST = np.array((0.150, 0.110, 0.068), np.float32)      # pale desert dust, linear RGB
MUD = np.array((0.070, 0.044, 0.023), np.float32)       # damp dirt thrown by the tires
CAKED = np.array((0.160, 0.112, 0.062), np.float32)     # dried dirt in the tread
WORN = np.array((0.115, 0.108, 0.098), np.float32)      # paint rubbed off an edge
RUST = np.array((0.105, 0.052, 0.026), np.float32)      # heat-stained exhaust


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(p, seed):
    """Value noise in [0, 1] at points p (n, 3)."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    f = f * f * (3 - 2 * f)
    out = 0
    for c in range(8):
        o = np.array(((c >> 0) & 1, (c >> 1) & 1, (c >> 2) & 1))
        q = i + o
        h = (q[:, 0] * 374761393 + q[:, 1] * 668265263 + q[:, 2] * 1440662683 + seed * 1274126177) & 0x7FFFFFFF
        h = ((h ^ (h >> 13)) * 1103515245) & 0x7FFFFFFF
        val = ((h >> 7) & 0xFFFF).astype(np.float32) / 65535
        w = np.prod(np.where(o, f, 1 - f), axis=1)
        out = out + val * w
    return out


def fbm(p, freq, seed, octaves=3):
    total, amp, norm = 0, 1.0, 0
    for k in range(octaves):
        total = total + noise(p * (freq * 2 ** k), seed + k) * amp
        norm += amp
        amp *= 0.55
    return total / norm


def material_info(m):
    b = m.node_tree.nodes.get("Principled BSDF")
    v = lambda n: b.inputs[n].default_value
    return (tuple(v("Base Color"))[:3], v("Metallic"), v("Roughness"), v("Emission Strength"), m.name)


def unwrap(objs, usable):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        me = o.data
        sel = np.array([usable[o.name][p.material_index] for p in me.polygons])
        me.polygons.foreach_set("select", sel)
        me.edges.foreach_set("select", np.zeros(len(me.edges), bool))
        me.vertices.foreach_set("select", np.zeros(len(me.vertices), bool))
        for p in me.polygons:
            if p.select:
                for k in p.edge_keys:
                    me.vertices[k[0]].select = me.vertices[k[1]].select = True
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), margin_method="FRACTION", island_margin=0.0006)
    bpy.ops.object.mode_set(mode="OBJECT")


def raster(objs, usable, size):
    """Per-texel world position, normal, material id, wheel centre and distance to sharp edges."""
    pos = np.zeros((size, size, 3), np.float32)
    nrm = np.zeros((size, size, 3), np.float32)
    mid = np.full((size, size), -1, np.int16)
    convex = np.full((size, size), 9.0, np.float32)
    concave = np.full((size, size), 9.0, np.float32)
    wheel = np.zeros((size, size, 3), np.float32)
    mats, area3d, areauv = [], 0.0, 0.0
    for o in objs:
        me = o.data
        M = np.array(o.matrix_world, np.float32)
        co = np.array([v.co for v in me.vertices], np.float32) @ M[:3, :3].T + M[:3, 3]
        uv = np.array([d.uv for d in me.uv_layers.active.data], np.float32) * size
        centre = np.array(o.parent.matrix_world.translation, np.float32) if o.parent.name.startswith("Wheel_") else None
        # sharp edges, split into ridges (wear) and inside corners (dirt traps)
        faces = {}
        for p in me.polygons:
            for k in p.edge_keys:
                faces.setdefault(k, []).append(p)
        kind = {}
        for k, fs in faces.items():
            if len(fs) != 2 or fs[0].normal.dot(fs[1].normal) > math.cos(math.radians(35)):
                continue
            n1 = fs[0].normal
            kind[k] = 1 if (fs[1].center - me.vertices[k[0]].co).dot(n1) < 0 else -1
        ids = []
        for m in me.materials:
            info = material_info(m)
            if info not in mats:
                mats.append(info)
            ids.append(mats.index(info))
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            if not usable[o.name][t.material_index]:
                continue
            a, b, c = (uv[i] for i in t.loops)
            A, B, C = (co[i] for i in t.vertices)
            cross = np.cross(B - A, C - A)
            twice = float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
            length = float(np.linalg.norm(cross))
            area3d += length / 2
            areauv += abs(twice) / 2
            if abs(twice) < 1e-9 or length < 1e-12:
                continue
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 1).astype(int).clip(0, size - 1)
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 1).astype(int).clip(0, size - 1)
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / twice
            w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / twice
            w0 = 1 - w1 - w2
            # accept texels up to 0.75 px outside so thin triangles and seams are covered
            tol = [0.75 * float(np.linalg.norm(q - r)) / abs(twice) for q, r in ((b, c), (c, a), (a, b))]
            inside = (w0 >= -tol[0]) & (w1 >= -tol[1]) & (w2 >= -tol[2])
            if not inside.any():
                continue
            xi, yi = (X[inside] - 0.5).astype(int), (Y[inside] - 0.5).astype(int)
            P = np.outer(w0[inside], A) + np.outer(w1[inside], B) + np.outer(w2[inside], C)
            pos[yi, xi] = P
            nrm[yi, xi] = cross / length
            mid[yi, xi] = ids[t.material_index]
            if centre is not None:
                wheel[yi, xi] = centre
            cv, cc = np.full(len(P), 9.0, np.float32), np.full(len(P), 9.0, np.float32)
            verts = list(t.vertices)
            for i in range(3):
                k = tuple(sorted((verts[i], verts[(i + 1) % 3])))
                if k in kind:
                    q, e = co[k[0]], co[k[1]] - co[k[0]]
                    h = np.clip((P - q) @ e / max(float(e @ e), 1e-12), 0, 1)
                    d = np.linalg.norm(P - q - np.outer(h, e), axis=1)
                    if kind[k] > 0:
                        cv = np.minimum(cv, d)
                    else:
                        cc = np.minimum(cc, d)
            convex[yi, xi] = cv
            concave[yi, xi] = cc
    print(f"WEATHER atlas {size}px: {1000 * math.sqrt(area3d / max(areauv, 1)):.1f} mm/texel, {areauv / size ** 2:.0%} filled")
    return pos, nrm, mid, convex, concave, wheel, mats


def paint(p, n, mid, convex, concave, centre, mats, wheels, tire_r, amount):
    """Dirt model for one block of texels; returns (rgb, roughness, metallic)."""
    base = np.array([m[0] for m in mats], np.float32)[mid]
    metal = np.array([m[1] for m in mats], np.float32)[mid]
    rough = np.array([m[2] for m in mats], np.float32)[mid]
    names = np.array([m[4] for m in mats])[mid]
    rubber = names == "rubber"
    glassy = np.isin(names, ("glass", "glass_red", "lens_dark"))
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    up = np.clip(n[:, 2], 0, 1)
    big, med, fine = fbm(p, 2.2, 1), fbm(p, 8, 11), fbm(p, 34, 23, 2)

    # thin film everywhere, heavier only where it can settle or be splashed; the black must still read
    grain = fbm(p, 90, 71, 2)
    dust = 0.035 + 0.07 * smooth(.42, .72, big) + 0.05 * (med - .5)
    dust += smooth(.45, .95, up) * (0.07 + 0.22 * smooth(.40, .70, med))
    dust += smooth(.95, .30, z) * (0.08 + 0.30 * smooth(.40, .68, big))
    dust += np.exp(-concave / .016) * (0.16 + 0.28 * med)
    # faint rain streaks down upright faces
    streak = fbm(p * np.array((1, 1, .07), np.float32), 28, 41, 2)
    dust += (np.abs(n[:, 2]) < .45) * smooth(.58, .74, streak) * smooth(.3, 1.3, z) * 0.11
    dust *= 0.55 + 0.9 * grain

    # mud: a fan thrown up behind each wheel, plus speckle low down
    fan = np.zeros(len(p), np.float32)
    for c in wheels:
        dy, dz = y - c[1], z - c[2]
        ring = np.exp(-((np.hypot(dy, dz) - .60) / .25) ** 2)
        aft = 0.35 + 0.65 * smooth(-.25, .35, dy)
        fan = np.maximum(fan, ring * aft * smooth(.22, .55, x * np.sign(c[0])))
    splat = smooth(.56, .76, fbm(p, 48, 29, 3))
    mud = fan * (0.06 + 0.70 * splat) + smooth(.80, .30, z) * splat * 0.40

    spin = centre[:, 0] != 0
    mud[spin] = 0
    r = np.hypot(y - centre[:, 1], z - centre[:, 2])
    tyre = spin & rubber
    groove = smooth(tire_r - .012, tire_r - .030, r) * smooth(tire_r - .085, tire_r - .050, r)
    lug = smooth(tire_r - .014, tire_r - .004, r)
    wall = smooth(tire_r - .045, tire_r - .085, r)
    tyre_dirt = 0.03 + groove * (0.28 + 0.35 * med) + wall * (0.05 + 0.24 * smooth(.42, .70, big)) + 0.05 * lug * med
    dust = np.where(tyre, tyre_dirt, dust)
    dust = np.where(spin & ~rubber, 0.05 + 0.14 * med + np.exp(-concave / .012) * 0.35, dust)
    dust = np.where(glassy, dust * 0.45, dust)
    mud = np.where(glassy, mud * 0.5, mud)
    body_gain = np.where(spin, 1.0, 1.35)
    dust, mud = np.clip(dust * body_gain * amount, 0, .92), np.clip(mud * 1.25 * amount, 0, .95)

    # ridges lose paint in broken patches
    wear = np.exp(-convex / .0045) * smooth(.50, .68, fbm(p, 19, 57)) * (~rubber & ~glassy)
    # bare metal ages: a rusty exhaust behind the cab, a film on springs and pipes
    steel = np.isin(names, ("steel", "steel_dark")) & ~spin
    exhaust = steel & (y > 1.45) & (z > .55) & (z < 1.05)
    base[exhaust] = RUST * (0.6 + 0.8 * fbm(p[exhaust], 14, 83))[:, None]
    metal[exhaust] *= 0.45
    rough[exhaust] = 0.75
    dust = np.where(steel & ~exhaust, np.clip(dust + 0.16 + 0.2 * med, 0, .92), dust)
    rgb = base * (0.93 + 0.14 * med)[:, None]
    rgb += (WORN - rgb) * (wear * 0.85)[:, None]
    soil = np.where(tyre[:, None], CAKED, DUST * (0.86 + 0.28 * med)[:, None])
    rgb += (soil - rgb) * dust[:, None]
    rgb += (MUD - rgb) * mud[:, None]
    cover = np.clip(dust + mud, 0, 1)
    metal = metal + (0.55 - metal) * wear
    rough = rough + (0.45 - rough) * wear
    metal = metal * (1 - cover)
    rough = rough + (0.93 - rough) * cover
    return rgb, rough, metal


def dilate(img, filled, steps=6):
    for _ in range(steps):
        for axis, shift in ((0, 1), (0, -1), (1, 1), (1, -1)):
            take = ~filled & np.roll(filled, shift, axis)
            img[take] = np.roll(img, shift, axis)[take]
            filled = filled | take
    return img


def texture(name, rgb, srgb):
    size = rgb.shape[0]
    if srgb:
        rgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * np.power(np.clip(rgb, 0, 1), 1 / 2.4) - .055)
    im = bpy.data.images.new(name, size, size, alpha=False)
    if not srgb:
        im.colorspace_settings.name = "Non-Color"
    rgba = np.ones((size, size, 4), np.float32)
    rgba[..., :3] = rgb
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im


def atlas_material(name, colour, orm):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    t = nodes.new("ShaderNodeTexImage")
    t.image = colour
    links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    d = nodes.new("ShaderNodeTexImage")
    d.image = orm
    split = nodes.new("ShaderNodeSeparateColor")
    links.new(d.outputs["Color"], split.inputs["Color"])
    links.new(split.outputs["Green"], bsdf.inputs["Roughness"])
    links.new(split.outputs["Blue"], bsdf.inputs["Metallic"])
    return m


def apply(ctx, amount=1.0, size=2048):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    body = [o for o in meshes if o.parent.name in ("Chassis", "Lidar_Spin")]
    wheels = [np.array(ctx.wheel_center(c), np.float32) for c in ("FL", "FR", "RL", "RR")]
    for group, objs, res in (("body", body, size * 2), ("gear", [o for o in meshes if o not in body], size)):
        usable = {o.name: [material_info(m)[3] == 0 for m in o.data.materials] for o in objs}
        unwrap(objs, usable)
        pos, nrm, mid, convex, concave, centre, mats = raster(objs, usable, res)
        filled = mid >= 0
        rgb = np.zeros((res, res, 3), np.float32)
        orm = np.ones((res, res, 3), np.float32)
        idx = np.nonzero(filled)
        for k in range(0, len(idx[0]), 400_000):
            s = (idx[0][k:k + 400_000], idx[1][k:k + 400_000])
            c, rough, metal = paint(pos[s], nrm[s], mid[s], convex[s], concave[s], centre[s], mats, wheels, ctx.spec["tire_r"], amount)
            rgb[s] = c
            orm[s[0], s[1], 1], orm[s[0], s[1], 2] = rough, metal
        mat = atlas_material(f"weathered_{group}", texture(f"weathered_{group}_color", dilate(rgb, filled), True),
                             texture(f"weathered_{group}_orm", dilate(orm, filled), False))
        for o in objs:
            me = o.data
            keep = usable[o.name]
            me.materials.append(mat)
            new = len(me.materials) - 1
            for p in me.polygons:
                if keep[p.material_index]:
                    p.material_index = new
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.material_slot_remove_unused()
