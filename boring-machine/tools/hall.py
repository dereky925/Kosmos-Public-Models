"""Factory-hall lighting that approximates the Prufrock-4 photo: rows of ceiling lamps, pale walls, tan floor, dark mat."""
import math
import bpy
import numpy as np


def env_image(w=1024, h=512):
    """Equirect radiance. Blender: u=0.5 looks along +X?? handled by symmetry: the hall is the same on both long sides."""
    v = (np.arange(h) + 0.5) / h                       # 0 = straight down
    el = (v - 0.5) * math.pi
    az = (np.arange(w) + 0.5) / w * 2 * math.pi - math.pi
    E, A = np.meshgrid(el, az, indexing="ij")
    d = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], -1)
    im = np.zeros((h, w, 4), np.float32)
    im[..., 3] = 1
    im[..., :3] = (0.62, 0.64, 0.64)                   # walls
    col = (np.sin(A * 26) > 0.55) & (np.abs(E) < 0.55)
    im[col, :3] = (0.80, 0.82, 0.82)
    up = d[..., 2] > 0.42
    im[up, :3] = (0.42, 0.44, 0.46)                    # roof
    with np.errstate(divide="ignore", invalid="ignore"):
        x, y = 9 * d[..., 0] / d[..., 2], 9 * d[..., 1] / d[..., 2]
    lamp = up & (np.abs((x + 3) % 6 - 3) < 0.9) & (np.abs((y + 2.5) % 5 - 2.5) < 1.5)
    im[lamp, :3] = (9.5, 9.7, 9.6)
    dn = d[..., 2] < -0.05
    im[dn, :3] = (0.42, 0.385, 0.32)
    return im


def setup(sc, world):
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    pr = bpy.context.preferences.addons["cycles"].preferences
    try:
        pr.compute_device_type = "METAL"
        pr.get_devices()
        for dev in pr.devices:
            dev.use = True
        sc.cycles.device = "GPU"
    except TypeError:
        pass
    for o in list(sc.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o)
    arr = env_image()
    im = bpy.data.images.new("hall", arr.shape[1], arr.shape[0], float_buffer=True)
    im.pixels.foreach_set(arr.ravel())
    nt = world.node_tree
    t = nt.nodes.new("ShaderNodeTexEnvironment")
    t.image = im
    bg = nt.nodes["Background"]
    nt.links.new(t.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    for nm, sx, sy, z, rgb, rough in (("floor", 60, 80, -2.55, (0.33, 0.295, 0.235), 0.35), ("mat", 6.0, 16, -2.54, (0.035, 0.035, 0.037), 0.6)):
        me = bpy.data.meshes.new(nm)
        me.from_pydata([(-sx / 2, -sy / 2 + 5, z), (sx / 2, -sy / 2 + 5, z), (sx / 2, sy / 2 + 5, z), (-sx / 2, sy / 2 + 5, z)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new("hall_" + nm)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        me.materials.append(m)
        o = bpy.data.objects.new(nm, me)
        o.visible_camera = False
        sc.collection.objects.link(o)
    sc.view_settings.view_transform = "Standard"
