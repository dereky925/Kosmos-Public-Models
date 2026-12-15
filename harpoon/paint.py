"""Regenerate the included artwork with Python, Pillow and NumPy."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).resolve().parent
rng = np.random.default_rng(84)
size = (4096, 1024)


def grain(w, h):
    a = rng.normal(size=(h, w)).astype('float32')
    return np.asarray(Image.fromarray(a).resize(size, Image.BICUBIC))


noise = grain(38, 14)*2.2 + grain(420, 125)*1.8 + grain(*size)*2
colors = np.zeros((1024, 4096, 3), dtype='float32')
colors[:] = (222, 221, 213)
colors[:, :603] = (240, 238, 234)
colors[:, 1834:2068] = (211, 210, 202)
colors[:, 3500:] = (212, 214, 210)
im = Image.fromarray((colors+noise[:,:,None]).clip(0,255).astype('uint8'))
d = ImageDraw.Draw(im)
ink = (43, 49, 56)
for x in (625, 1165, 1803, 2030, 2840, 3478, 3880):
    for y in range(16,1024,32):
        d.ellipse((x-4,y-4,x+4,y+4), fill=(159,158,151),outline=(123,125,126))
        d.arc((x-4,y-4,x+4,y+4), 30,150,fill='white')
        d.line((x-2,y+1,x+2,y-1),fill=(90,91,91))
for y in [256,768]:
    d.line((608,y,3880,y),fill=(151,151,151),width=2)
    d.line((608,y+2,3880,y+2),fill=(252,250,249))
for x,y in [(1030,365),(1610,496),(3190,510),(1910,638)]:
    for v in (y, y-512, y+512):
        d.rounded_rectangle((x-74,v-36,x+74,v+36),10,outline=(139,142,140),width=2)
        for dx in (-63,63):
            for dy in (-25,25):
                d.ellipse((x+dx-3,v+dy-3,x+dx+3,v+dy+3),fill=(109,110,112))
for x,y,label,pt in [(845,510,'AGM-84L',56),(1556,488,'KOSMOS   /   084',14),
                     (1556,508,'DISPLAY SERIES',14),(1850,511,'INERT',22),
                     (3140,512,'K   •   0084',16)]:
    try:
        font = ImageFont.truetype('Arial Bold.ttf',pt)
    except OSError:
        font = ImageFont.load_default(size=pt)
    tile = Image.new('L',(320,80))
    ImageDraw.Draw(tile).text((0,40),label,font=font,anchor='lm',fill=255)
    im.paste(ink,(x,y-40,x+320,y+40),tile.transpose(Image.FLIP_TOP_BOTTOM))
    back = tile.crop(tile.getbbox()).transpose(Image.FLIP_LEFT_RIGHT)
    im.paste(ink,(x,y-520,x+back.width,y-520+back.height),back)
    im.paste(ink,(x,y+504,x+back.width,y+504+back.height),back)
from PIL import ImageChops
im = ImageChops.offset(im, 0, 256)
im.save(folder/'enamel.png')
rough = Image.fromarray((111+noise*3+grain(66,32)*8).clip(60,185).astype('uint8'))
rough.resize((1024,256)).save(folder/'satin.png')
