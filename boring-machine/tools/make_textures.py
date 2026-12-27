"""Paint every texture from scratch (no photo pixels). -> textures/*.jpg  run: uv run --no-project --with numpy,pillow python tools/make_textures.py
NAME_c = colour multiplier (sRGB jpg), NAME_r = roughness+metal (G,B), NAME_n = normal (OpenGL). Tiles wrap."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
T = Path(__file__).resolve().parents[1] / "textures"; T.mkdir(exist_ok=True)
rng = np.random.default_rng(7)

def noise(h, w, lo, hi, ax=1.0, slope=1.0):
    """Periodic noise with wavelengths lo..hi pixels; ax>1 stretches it along x."""
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None] * ax
    f = np.hypot(fy, fx); a = np.where((f > 1 / hi) & (f < 1 / lo), 1 / np.maximum(f, 1e-6) ** slope, 0)
    n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((h, w))) * a, (h, w))
    return n / n.std()
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lines(h, w, n, lmin, lmax, wd=1, ang=None, spread=np.pi):
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, l = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(lmin, lmax); a = (ang if ang is not None else 0) + rng.uniform(-spread, spread)
        c = int(rng.uniform(60, 255)); dx, dy = l * np.cos(a), l * np.sin(a)
        for ox in (-w, 0, w):
            for oy in (-h, 0, h): d.line((x + ox, y + oy, x + dx + ox, y + dy + oy), fill=c, width=wd)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), float) / 255
def normal(hm, k):
    dx, dy = (np.roll(hm, -1, 1) - np.roll(hm, 1, 1)) * k, (np.roll(hm, 1, 0) - np.roll(hm, -1, 0)) * k
    n = np.stack([-dx, dy * -1, np.ones_like(hm)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5
def save(name, c=None, r=None, m=None, n=None, q=88):
    if c is not None:
        c = np.clip(c, 0, 1); c = np.repeat(c[..., None], 3, -1) if c.ndim == 2 else c
        Image.fromarray((np.where(c < .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055) * 255).astype(np.uint8)).save(T / f"{name}_c.jpg", quality=q)
    if r is not None:
        m = np.zeros_like(r) if m is None else m
        Image.fromarray((np.clip(np.stack([np.ones_like(r), r, m], -1), 0, 1) * 255).astype(np.uint8)).save(T / f"{name}_r.jpg", quality=q)
    if n is not None: Image.fromarray((n * 255).astype(np.uint8)).save(T / f"{name}_n.jpg", quality=92)
def tint(v, rgb, k):  # blend toward rgb by mask k
    return v * (1 - k[..., None]) + np.array(rgb) * k[..., None]
N = 1024
W3 = lambda a: np.repeat(a[..., None], 3, -1)

# paint: sprayed plate, 2 m tile
mot, pe = noise(N, N, 60, 700), noise(N, N, 4, 14)
scr = lines(N, N, 70, 20, 160); chip = sm(noise(N, N, 5, 40, slope=.6), 3.0, 3.5)
c = tint(W3(.93 + .035 * mot), (.55, .52, .46), .35 * scr); c = tint(c, (.16, .13, .11), .8 * chip)
save("paint", c, .42 + .05 * mot + .25 * scr + .3 * chip, chip * .3, normal(pe * .12 + mot * .6 - chip * 1.2 - scr * .5, .55))
# cast: painted casting / weldment, rougher
mot, gr = noise(N, N, 40, 500), noise(N, N, 3, 9, slope=.3)
scr = lines(N, N, 160, 15, 130); chip = sm(noise(N, N, 6, 60, slope=.7), 2.4, 3.0)
c = tint(W3(.90 + .026 * mot + .010 * gr), (.42, .39, .34), .45 * scr); c = tint(c, (.13, .10, .08), .8 * chip)
save("cast", c, .5 + .06 * mot + .2 * scr + .25 * chip, chip * .4, normal(gr * .35 + mot * .8 - chip * 1.5, .6))
# worn: working-tunnel paint. Chips to dark primer with rust halos, hand grime, thin scuffs
mot, gr = noise(N, N, 40, 600), noise(N, N, 3, 10); q = noise(N, N, 5, 90, slope=.9) + .5 * noise(N, N, 100, 700)
chip, halo = sm(q, 3.35, 3.5), sm(q, 2.6, 3.5); scr = lines(N, N, 220, 15, 180); gm = sm(noise(N, N, 40, 500), .4, 2.4) * (.6 + .4 * np.clip(gr, -1, 1))
c = tint(W3(.86 + .035 * mot + .008 * gr) * np.array([1, .985, .94]), (.40, .36, .29), .50 * gm); c = tint(c, (.30, .27, .23), .45 * scr); c = tint(c, (.42, .24, .12), .35 * halo); c = tint(c, (.10, .075, .06), .85 * chip)
save("worn", c, .5 + .05 * mot + .2 * gm + .2 * chip, .3 * chip, normal(mot * .5 + gr * .1 - chip * 2.2, .55))
# scuffed: corridor wall panels rubbed black along the travel direction (u = along the machine), as in the video
patch = sm(noise(N, N, 130, 900, ax=1.4), .35, 1.25)                                     # where loads rub; most of the wall stays white
st = noise(N, N, 3, 60, ax=16) + .55 * noise(N, N, 12, 160, ax=7); fr = noise(N, N, 2, 14, ax=9)
rub = np.clip(patch * sm(st + .25 * fr, .15, .95), 0, 1); long = lines(N, N, 260, 60, 420, 1, 0, .03); long2 = lines(N, N, 26, 80, 380, 3, 0, .04)
c = tint(W3(.88 + .035 * mot), (.50, .47, .42), .40 * gm); c = tint(c, (.020, .020, .022), .96 * rub)
c = tint(c, (.09, .09, .09), .7 * np.clip(long * (.25 + patch) + long2 * .7, 0, 1)); c = tint(c, (.32, .17, .09), .6 * chip)
save("scuffed", c, .48 + .25 * rub + .1 * gm, None, normal(-rub * .7 - long * .4 + mot * .5, .5))
# metal: worn dark steel
mot, br = noise(N, N, 30, 500), noise(N, N, 2, 40, ax=.08)
scr = lines(N, N, 260, 20, 200); rs = sm(noise(N, N, 6, 160), 1.3, 2.6)
c = W3(.82 + .10 * mot + .04 * br) + W3(scr) * .5; c = tint(np.clip(c, 0, 1), (.62, .30, .14), .55 * rs)
save("metal", c, np.clip(.45 + .10 * mot - .12 * scr + .35 * rs, .1, 1), 1 - .8 * rs, normal(br * .25 + scr * 1.2 + rs * .5, .5))
# rust / jack shoes
a, b2 = noise(N, N, 5, 120), noise(N, N, 2, 7, slope=.2)
save("rust", tint(W3(.78 + .16 * a), (1, .62, .35), sm(a, .2, 1.8) * .6), .8 + .08 * a, sm(-a, 1, 2) * .5, normal(a * .8 + b2 * .4, .8))
# rubber: long crumpled folds along x (the hoop)
w = noise(N, N, 14, 150, ax=2.2, slope=1.5); f = 1 - np.abs(np.tanh(w * 1.3)); f2 = 1 - np.abs(np.tanh(noise(N, N, 10, 70, ax=1.6) * 1.2))
dust = sm(noise(N, N, 20, 400), .4, 2.2)
save("rubber", tint(W3(.75 + .25 * f), (6., 5.8, 5.2), .02 * dust), .36 + .16 * sm(noise(N, N, 40, 300), -1, 1.5) + .2 * dust, None, normal(noise(N, N, 60, 300, ax=2.) * 5 + f * 1.3 + f2 * .4, .8))
# concrete: cast segment, pores, formwork stains
mot, pores = noise(N, N, 80, 900), sm(noise(N, N, 3, 8, slope=.2), 3.0, 3.5); st = sm(noise(N, N, 30, 500, ax=.25), .9, 2.4)
c = tint(W3(.88 + .06 * mot + .02 * noise(N, N, 2, 6)), (.50, .45, .37), .45 * st); c = tint(c, (.25, .23, .2), .7 * pores)
sp = sm(noise(N, N, 3, 14, slope=.5), 2.6, 3.2) * sm(noise(N, N, 60, 500), .2, 1.4); c = tint(c, (.13, .10, .08), .8 * sp)      # drill slurry spatter
save("concrete", c, .85 + .05 * mot - .2 * st, None, normal(-pores * 3 + noise(N, N, 3, 20) * .25 + mot, .6))
# muck: wet clods
a, b2 = noise(N, N, 12, 130, slope=1.3), noise(N, N, 3, 16)
save("muck", tint(W3(.72 + .2 * a), (1, .86, .68), sm(b2, 0, 2) * .4), .75 - .25 * sm(-a, 0, 2), None, normal(a * 3 + b2 * 1.2, .8))

# ---- unique unwraps of the two shield cans: x = angle 0..360 (from +X toward +Z), y = along the machine, front at the bottom row
def skin(name, L, W, H, seams, long_seams, seed, bleed):
    global rng; rng = np.random.default_rng(seed)
    X = (np.arange(W) + .5) / W * 360; Y = L[0] + (H - .5 - np.arange(H)) / H * (L[1] - L[0]); px = 13.195 / W
    A, Yg = np.meshgrid(X, Y); z = np.sin(np.radians(A))
    m = lambda x: x / px
    big, mid, fine = noise(H, W, m(.6), m(3.5)), noise(H, W, m(.10), m(.6)), noise(H, W, 3, 9)
    v = .925 + .030 * big + .010 * mid + .002 * fine
    # hand-sprayed passes: soft hoop bands and rectangular touch-up patches
    v += .012 * noise(H, W, m(.15), m(.9), ax=6)
    pm = Image.new("L", (W, H), 128); d = ImageDraw.Draw(pm)
    for _ in range(int(9 * (L[1] - L[0]))):
        x, y, pw, ph = rng.uniform(0, W), rng.uniform(0, H), m(rng.uniform(.15, .9)), m(rng.uniform(.12, .7)); d.rectangle((x, y, x + pw, y + ph), fill=int(rng.normal(128, 26)))
    v += (np.asarray(pm.filter(ImageFilter.GaussianBlur(m(.035))), float) - 128) / 128 * .10
    c = W3(v) * np.array([1.0, .995, .972]); h = big * .5 + mid * .25 + fine * .03; r = .40 + .035 * big + .04 * mid
    # weld seams: ground flat, ghost through the paint as a slightly dark, wavering halo with a fine line
    wob = noise(1, W, m(.3), m(3))[0] * .006
    for ys, k in seams:
        e = np.abs(Yg - ys - wob[None]); hal = np.exp(-(e / .05) ** 2) * (.55 + .45 * np.clip(noise(H, W, m(.08), m(.5)), -1, 1))
        c = tint(c, (.60, .58, .53), k * .42 * np.clip(hal, 0, 1)); c = tint(c, (.30, .29, .27), k * .45 * np.exp(-(e / .005) ** 2)); h += 1.8 * k * np.exp(-(e / .016) ** 2)
    for a, y0, y1, k in long_seams:
        e = np.abs((A - a + 180) % 360 - 180) * np.pi / 180 * 2.1; on = (Yg > y0) & (Yg < y1)
        c = tint(c, (.30, .29, .27), on * k * .75 * np.exp(-(e / .007) ** 2)); c = tint(c, (.58, .56, .51), on * k * .35 * np.exp(-(e / .06) ** 2)); h += on * 2.2 * k * np.exp(-(e / .014) ** 2)
    # rain and coolant runs: follow gravity, so they run toward the bottom on both flanks
    run = np.clip(noise(H, W, m(.02), m(.22), ax=14), 0, 3) * sm(noise(H, W, m(.3), m(2)), .1, 1.6) * (1 - np.abs(z) ** 3)
    c = tint(c, (.52, .47, .38), np.clip(.13 * run, 0, .5)); r += .05 * run
    # warm dust film low down, handling scuffs, black sling marks near the crown
    c = tint(c, (.60, .53, .41), .30 * sm(-z, .35, 1.0) * np.clip(.7 + .3 * mid, 0, 1.2))
    s = lines(H, W, int(38 * (L[1] - L[0])), m(.05), m(.5)); c = tint(c, (.35, .33, .30), .28 * s * sm(noise(H, W, m(.2), m(1.5)), 0, 1)); r += .15 * s
    if name == "skin_front":                                 # lower wear plate between the stitched seams: duller, dusty steel-grey paint
        c = tint(c, (.60, .575, .53), .55 * sm(-z, .585, .60) * (Yg > .87)); r += .12 * sm(-z, .585, .60)
        for a0, y0 in ((-27, 2.62), (203, 2.0)):             # yellowed patch
            c = tint(c, (.66, .57, .36), .35 * np.exp(-(((A - a0 + 180) % 360 - 180) / 7) ** 2 - ((Yg - y0) / .22) ** 2))
    # soot bleeding out of the joints
    for ys, wd, k in bleed: c = tint(c, (.22, .21, .19), k * np.exp(-np.abs(Yg - ys) / wd) * np.clip(.6 + .4 * mid, 0, 1))
    ch = sm(noise(H, W, 5, 40, slope=.6), 3.5, 3.9); c = tint(c, (.20, .15, .11), .8 * ch)
    save(name, c, r + .3 * ch, .3 * ch, normal(h - ch, .35), q=86)
if "--tiles" not in sys.argv:
    skin("skin_front", (.735, 3.300), 4096, 796, [(1.877, .7), (2.32, .5)], [(324, .9, 3.2, .8), (314, .9, 3.2, .8), (216, .9, 3.2, .8), (226, .9, 3.2, .8), (100, .9, 1.87, .25), (52, 1.88, 3.2, .2)], 11, [(.86, .03, .35), (3.24, .035, .45)])
    skin("skin_tail", (3.830, 10.985), 4096, 2220, [(7.945, 1.0), (5.9, .2), (9.6, .15)], [(336, 7.95, 10.9, .8), (90, 7.95, 10.9, .8), (204, 7.95, 10.9, .8), (300, 3.9, 7.9, .25), (75, 3.9, 5.9, .2), (120, 5.9, 7.9, .2)], 23, [(3.835, .05, .5), (10.98, .05, .4)])
print("textures", sum(p.stat().st_size for p in T.glob("*.jpg")) // 1024, "KB")
