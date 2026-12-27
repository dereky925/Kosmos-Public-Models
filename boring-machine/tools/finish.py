"""Surface finish for every part: metre-true UVs, painted textures, and contact shading baked into vertex colours.
Runs after the meshes are joined. Belts keep their own UVs, because the rig scrolls them."""
import math
from pathlib import Path
import bpy
import numpy as np
import kit
TEX = Path(__file__).resolve().parents[1] / "textures"
#            texture, tile (m), normal strength
FIN = dict(white=("paint", 2.0, .6), white_dirty=("cast", 1.5, .8), grey_light=("paint", 2.0, .6), grey=("cast", 1.5, .8), white_cast=("cast", 1.7, .7), white_worn=("worn", 1.6, .7), wall_scuffed=("scuffed", 1.9, .6),
           grey_pocket=("cast", 1.1, 1.0), red=("paint", 1.2, .6), blue=("paint", 1.2, .6), yellow=("paint", 1.2, .6), motor_blue=("paint", .9, .6),
           motor_green=("paint", .9, .6), cutter_black=("metal", .6, .5), stud=("metal", .5, .6), steel_dark=("metal", .8, .7), steel=("metal", .8, .5), carbide=("metal", .6, .6), rust=("rust", .8, 1.0),
           rubber=("rubber", 1.0, .5), seal_black=("rubber", 1.3, 1.0), concrete=("concrete", 2.0, .8), muck=("muck", .7, 1.0),
           skin_front=("skin_front", None, .45), skin_tail=("skin_tail", None, .45))
SPAN = dict(skin_front=(.735, 3.300), skin_tail=(3.830, 10.985))


def _img(n, data):
    im = bpy.data.images.load(str(TEX / f"{n}.jpg"), check_existing=True)
    if data:
        im.colorspace_settings.name = "Non-Color"
    return im


def dress(m, key):
    rgb, metal, rough, emit = kit.PALETTE[key]
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"

    def mul(a, c):
        x = nt.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs["Factor"].default_value = 1
        nt.links.new(a, x.inputs["A"])
        if hasattr(c, "links"):
            nt.links.new(c, x.inputs["B"])
        else:
            x.inputs["B"].default_value = (*c, 1)
        return x.outputs["Result"]
    if key in FIN:
        t, _, ns = FIN[key]
        ic = nt.nodes.new("ShaderNodeTexImage")
        ic.image = _img(t + "_c", False)
        nt.links.new(mul(mul(ic.outputs["Color"], rgb), vc.outputs["Color"]), b.inputs["Base Color"])
        ir, sep = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeSeparateColor")
        ir.image = _img(t + "_r", True)
        nt.links.new(ir.outputs["Color"], sep.inputs["Color"])
        for out, inp, k in (("Green", "Roughness", min(1.0, rough / .45)), ("Blue", "Metallic", 1.0)):
            q = nt.nodes.new("ShaderNodeMath")
            q.operation = "MULTIPLY"
            q.inputs[1].default_value = k if out == "Green" else (metal if t == "metal" else 1.0)
            nt.links.new(sep.outputs[out], q.inputs[0])
            nt.links.new(q.outputs[0], b.inputs[inp])
        i_n, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        i_n.image = _img(t + "_n", True)
        nm.inputs["Strength"].default_value = ns
        nt.links.new(i_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    else:
        nt.links.new(mul(vc.outputs["Color"], rgb), b.inputs["Base Color"])


def _up(o):
    while o:
        yield o
        o = o.parent


def _get(coll, attr, n, dt=np.float32):
    a = np.empty(n, dt)
    coll.foreach_get(attr, a)
    return a


def apply(quick_ao=False):
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons)]
    packs = []
    for o in objs:
        me = o.data
        nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
        co = _get(me.vertices, "co", nv * 3).reshape(-1, 3) + np.array(o.matrix_world.translation, np.float32)
        lv, ls, lt = _get(me.loops, "vertex_index", nl, np.int32), _get(me.polygons, "loop_start", nf, np.int32), _get(me.polygons, "loop_total", nf, np.int32)
        fn, fc = _get(me.polygons, "normal", nf * 3).reshape(-1, 3), _get(me.polygons, "center", nf * 3).reshape(-1, 3) + np.array(o.matrix_world.translation, np.float32)
        mi = _get(me.polygons, "material_index", nf, np.int32)
        names = [m.name for m in me.materials]
        key = np.array(names, object)[mi]
        rc = np.hypot(fc[:, 0], fc[:, 2])
        # re-assign finishes that depend on where a face sits
        if o.name == "Cutterhead_spin_mesh":
            w = key == "white"
            key[w] = "white_cast"
            key[w & (fn[:, 1] > -.45) & (rc < 1.95) & (fc[:, 1] > .035)] = "grey_pocket"
        if o.name == "TailSkin_mesh":                                  # the lip beside the articulation band is seal, not paint
            key[(key == "white") & (fc[:, 1] < 3.85) & (np.abs(fn[:, 1]) > .7)] = "seal_black"
        w = key == "white"
        top = {p.name for p in _up(o)}
        if top & {"MidShield", "FrontShield"} and not top & {"Gantry_01_yaw", "FrontSkin", "TailSkin", "LiftLugs"} or "HoistStack" in top:
            key[w] = "white_worn"                                      # crew-worn erector, screw and shield interior
        elif top & {"Gantry_01_yaw"} and not top & {"Gantry_04_yaw"}:
            key[w] = "white_worn"                                      # segment cars take the beating
            key[w & (np.abs(fn[:, 0]) > .95) & (np.abs(fc[:, 0]) < 1.13) & (np.abs(fc[:, 0]) > 1.05) & (fc[:, 0] * fn[:, 0] < 0)] = "wall_scuffed"
        for nm, k in (("FrontSkin_mesh", "skin_front"), ("TailSkin_mesh", "skin_tail")):
            if o.name == nm:
                key[(key == "white") & (rc > 2.06) & (np.abs(fn[:, 1]) < .7)] = k
        used = list(dict.fromkeys(key.tolist()))
        if used != names:
            me.materials.clear()
            for u in used:
                me.materials.append(kit.mat(u))
            idx = {u: i for i, u in enumerate(used)}
            me.polygons.foreach_set("material_index", np.array([idx[k] for k in key], np.int32))
        # UVs in metres / tile: round the machine axis on big shells, dominant axis elsewhere
        fi = np.repeat(np.arange(nf), lt)
        order = np.concatenate([np.arange(s, s + t) for s, t in zip(ls, lt)]) if not np.array_equal(ls, np.cumsum(lt) - lt) else np.arange(nl)
        P = co[lv[order]]
        tile = np.array([FIN[k][1] or 1 if k in FIN else 1 for k in key], np.float32)[fi]
        N = fn[fi]
        ax = np.abs(N).argmax(1)
        uv = np.where((ax == 0)[:, None], P[:, [1, 2]], np.where((ax == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]])) / tile[:, None]
        ca = np.arctan2(fc[:, 2], fc[:, 0])
        rad = np.abs(fn[:, 0] * np.cos(ca) + fn[:, 2] * np.sin(ca))
        cyl = ((rc > 1.25) & (rad > .85))[fi]
        a = np.arctan2(P[:, 2], P[:, 0])
        a = ca[fi] + (a - ca[fi] + np.pi) % (2 * np.pi) - np.pi
        uv = np.where(cyl[:, None], np.stack([a * rc[fi], P[:, 1]], 1) / tile[:, None], uv)
        for k, (y0, y1) in SPAN.items():
            s = (key == k)[fi]
            uv[s] = np.stack([a[s] / (2 * np.pi) % 1 if False else a[s] / (2 * np.pi), (P[s, 1] - y0) / (y1 - y0)], 1)
        lay = me.uv_layers.active
        keep = np.zeros(nl, bool)
        if lay:
            old = _get(lay.data, "uv", nl * 2).reshape(-1, 2)
            keep[order] = np.isin(key, ["belt"])[fi]
        else:
            lay, old = me.uv_layers.new(name="UVMap"), np.zeros((nl, 2), np.float32)
        full = np.empty((nl, 2), np.float32)
        full[order] = uv
        lay.data.foreach_set("uv", np.where(keep[:, None], old, full).astype(np.float32).ravel())
        # paint is lost first on edges: the narrow bevel faces of worn parts go dark and rusty, unevenly
        A = _get(me.polygons, "area", nf)
        nx = np.empty(nl, np.int32)
        nx[:-1] = np.arange(1, nl)
        nx[ls + lt - 1] = ls
        el = np.linalg.norm(co[lv] - co[lv[nx]], axis=1)
        per = np.add.reduceat(el, ls)
        slim = (2 * A / np.maximum(per, 1e-6) < .009) & (per > .10) & np.isin(key, ["white_worn", "wall_scuffed", "yellow"])
        rnd = np.modf(np.abs(np.sin(fc @ np.array([127.1, 311.7, 74.7])) * 43758.5453))[0]
        edge = np.where(slim, .25 + .75 * rnd, 1.0)[fi]
        eo = np.empty(nl, np.float32)
        eo[order] = edge
        packs.append((o, co, lv, ls, lt, nl, eo))
    for m in list(bpy.data.materials):
        if m.name in kit.PALETTE:
            dress(m, m.name)
    # contact shading: bake once on a merged copy of the whole model at rest
    vo = np.cumsum([0] + [len(p[1]) for p in packs])
    lo = np.cumsum([0] + [p[5] for p in packs])
    me = bpy.data.meshes.new("ao")
    me.vertices.add(int(vo[-1]))
    me.vertices.foreach_set("co", np.concatenate([p[1] for p in packs]).ravel())
    me.loops.add(int(lo[-1]))
    me.loops.foreach_set("vertex_index", np.concatenate([p[2] + v for p, v in zip(packs, vo)]).astype(np.int32))
    st = np.concatenate([p[3] + l for p, l in zip(packs, lo)]).astype(np.int32)
    me.polygons.add(len(st))
    me.polygons.foreach_set("loop_start", st)
    me.update(calc_edges=True)
    me.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
    me.materials.append(bpy.data.materials.new("ao"))
    ob = bpy.data.objects.new("ao", me)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    hid = [p[0] for p in packs]
    for o in hid:
        o.hide_render = True
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    eng = sc.render.engine
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12 if quick_ao else 32
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = .45
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    ao = np.empty(len(me.loops) * 4, np.float32)
    me.color_attributes["ao"].data.foreach_get("color", ao)
    ao = ao.reshape(-1, 4)[:, 0]
    sc.render.engine = eng
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    for p in hid:
        p.hide_render = False
    for (o, co, lv, ls, lt, nl, eo), l in zip(packs, lo):
        q = np.clip(ao[l:l + nl], 0, 1)
        k = .42 + .58 * q ** .8                                      # never black: hidden corners sit inside other solids
        skin = o.name in ("FrontSkin_mesh", "TailSkin_mesh")
        if skin:
            k = np.ones_like(k)
        g = (1 - k)[:, None]
        rgb = k[:, None] * (1 - g * np.array([[.02, .10, .24]]))    # crevice grime is slightly warm
        rgb = rgb * np.stack([eo ** .8, eo, eo ** 1.12], 1)
        at = o.data.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color", np.concatenate([rgb, np.ones((nl, 1))], 1).astype(np.float32).ravel())
        o.data.color_attributes.active_color = at
    print("FINISH", len(packs), "meshes", int(lo[-1]), "corners, mean AO %.2f" % ao.mean())
