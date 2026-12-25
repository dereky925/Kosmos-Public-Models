"""Original, procedural exterior finishes. Run in regular Python with Pillow and NumPy."""
from pathlib import Path
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
out=Path(__file__).resolve().parent.parent/'textures'
out.mkdir(exist_ok=True)
# Rest-space artwork coordinates. Paint stops mark changes of tint and finish.
# Each colour stop includes the linear roughness and metallic channel (0..255).
liveries={
'aim9': (2.87, .127, [(0,'37474B',87,149),(.585,'BFC9CF',117,31)],
 [.276,.433,.5,.58,.76,.92,1.195,1.28,1.656,2.10,2.265,2.82],
 [(.685,-.05,'09M'),(1.053,.03,'CATM'),(1.535,-.28,'K09'),(2.19,.02,'09M'),(2.53,.06,'K09')], 'B4C0C7'),
'aim7': (3.66,.203,[(0,'F2EEE2',82,4),(.349,'A4A8A9',129,47),(.44,'B9BEC1',121,27),
 (1.095,'BDC1C3',127,32),(1.509,'A0A5A9',104,54),(2.025,'B6BABE',126,32),(3.14,'C0C3C4',126,30)],
 [.35,.44,1.095,1.16,1.51,2.025,2.11,2.98,3.14,3.61],
 [(.566,-.05,'07M'),(1.65,.12,'CATM'),(2.26,-.35,'K07'),(2.86,-.36,'K07'),(3.34,-.35,'07M')],'696867'),
'aim120': (3.66,.178,[(0,'F3F0E5',77,2),(.488,'A4ABB3',126,42),(.94,'B6BDC1',115,39),
 (1.543,'A9AFB4',129,41),(2.255,'B2BBC3',114,36),(3.276,'C3C6C9',126,38)],
 [.49,.94,1.54,1.71,2.25,2.31,3.085,3.28,3.59],
 [(.642,.0,'12C'),(1.192,.01,'CATM'),(1.42,-.38,'K12'),(2.06,.53,'12C'),(2.91,-.17,'K12'),(3.46,.02,'12C')],'7F807D'),
'agm84': (3.84,.342,[(0,'E94421',88,6),(.364,'B7BDC1',119,26),(.9,'AFB6BC',125,34),
 (1.77,'B7BEC3',132,25),(2.628,'B2B8BE',130,35),(3.37,'A5ADB2',115,50)],
 [.364,.857,.9,1.569,1.766,1.80,2.628,3.224,3.265,3.37,3.79],
 [(1.30,.03,'84D'),(1.676,-.08,'K84'),(2.29,.01,'USN'),(2.776,-.055,'84D'),(3.557,.02,'K84')],'BDC4C7'),
'agm65': (2.47,.284,[(0,'C0CAD1',107,24),(.413,'B1BBC4',108,34),(.79,'ACB8C2',124,26),
 (1.45,'B4BDC4',115,34),(2.23,'9DA8B0',110,58)],
 [.416,.79,.835,.943,1.451,1.978,2.166,2.201,2.24],
 [(.557,.29,'65E'),(1.076,-.07,'AGM'),(1.345,-.10,'K65'),(1.655,-.23,'65E'),(2.345,.0,'K65')],'BCC8CE')
}

def font(size):
    for f in ['/System/Library/Fonts/Supplemental/Arial Bold.ttf','DejaVuSans-Bold.ttf','arialbd.ttf']:
        try: return ImageFont.truetype(f,size)
        except OSError: pass
    return ImageFont.load_default(size)

def maps(code,wing):
    length,diam,stops,rings,decals,alloy=liveries[code]
    w,h=(1024,512) if wing else (4096,1024)
    rng=np.random.default_rng(sum(map(ord,code))+int(wing))
    dice=random.Random(code+str(wing))
    def noise(x,y):
        return np.asarray(Image.fromarray(rng.standard_normal((y,x),dtype=np.float32)).resize((w,h),Image.Resampling.BICUBIC))
    def ix(y):return round(y*w/length)
    colour=Image.new('RGB',(w,h))
    relief=Image.new('L',(w,h),128)
    c=ImageDraw.Draw(colour)
    bump=ImageDraw.Draw(relief)
    r=np.zeros((h,w),np.float32)
    m=r.copy()
    shade=r.copy()
    if wing:
        stops=[(0,alloy,103 if code.startswith('aim') else 120,147 if code in ('aim7','aim120') else 46)]
    for start,tint,rough,metal in stops:
        x=ix(start)
        c.rectangle((x,0,w,h),fill='#'+tint)
        r[:,x:]=rough
        m[:,x:]=metal
    def seam(x):
        a=np.arange(w,dtype=np.float32)-x
        shade[:]-=13*np.exp(-np.abs(a)/14)+6*np.exp(-np.abs(a)/42)
        bump.line((x,0,x,h),fill=55,width=3)
        c.line((x,0,x,h),fill='#555E64',width=2)
        c.line((x+3,0,x+3,h),fill='#CACDD0')
    if not wing:
        for y in rings: seam(ix(y))
        # A pair of longitudinal joints, faded centre lines and fretting at the edges.
        for yy in (89,423,600,935):
            for lo,hi in zip(rings[1::2],rings[2::2]):
                if hi-lo<.12:continue
                a,b=ix(lo)+3,ix(hi)-3
                c.line((a,yy,b,yy),fill='#767E80',width=2)
                c.line((a,yy+2,b,yy+2),fill='#CFD1CE',width=2)
                bump.line((a,yy,b,yy),fill=78,width=3)
                for x in range(a+13,b-6,42):
                    c.ellipse((x-2,yy+6,x+2,yy+10),fill='#606568')
                    bump.ellipse((x-3,yy+5,x+3,yy+11),fill=87)
        # Lay out each stencil in planar pixels before wrapping the opposite sides.
        for j,(pos,offset,tag) in enumerate(decals):
            wide=tag in ('CATM','USN','AGM')
            W=round((.132 if wide else .085)*w/length)
            H=round(W*(.36 if wide else .48))
            badge=Image.new('RGBA',(W,H))
            d=ImageDraw.Draw(badge)
            ink='#262F32'
            if j%3==0:
                d.rounded_rectangle((0,0,W-1,H-1),radius=3,fill='#C3C7C3',outline=ink,width=2)
                d.rectangle((2,2,W*.20,H-3),fill='#394248')
                d.line((W*.27,H*.52,W*.92,H*.52),fill=ink)
                d.text((W*.27,H*.07),tag+'  /  0'+str(j+1),font=font(round(H*.32)),fill=ink)
                for k in range(2):
                    d.text((W*.27,H*(.55+.18*k)),['KOSMOS   0719','INSPECTED   A'][k],font=font(max(7,round(H*.15))),fill=ink)
                d.ellipse((W*.065,H*.4,W*.14,H*.57),fill='#EAC458')
            elif j%3==1:
                d.text((0,0),tag+'   0'+str(j+1),font=font(round(H*.38)),fill=ink)
                d.text((1,H*.45),'KOSMOS   26',font=font(round(H*.20)),fill=ink)
                for x in range(2,W-4,4):
                    d.rectangle((x,H*.76,x+dice.randint(0,2),H*.98),fill=ink)
            else:
                d.polygon([(3,H*.66),(H*.40,2),(H*.76,H*.66)],fill='#953929')
                d.polygon([(9,H*.58),(H*.40,10),(H*.63,H*.58)],fill='#C5C7C3')
                d.text((H*.88,2),'QC',font=font(round(H*.38)),fill=ink)
                d.text((H*.88,H*.42),tag+'  26',font=font(round(H*.21)),fill=ink)
                d.line((0,H*.84,W*.98,H*.84),fill=ink,width=2)
            ratio=h*length/(math.pi*diam*w)
            badge=badge.resize((W,round(H*ratio)),Image.Resampling.LANCZOS)
            for sx in (1,-1):
                decal=badge if sx==1 else badge.rotate(180)
                cy=(.5-sx*.25+offset*sx/math.tau)*h
                colour.paste(decal,(ix(pos)-W//2,round(cy-decal.height/2)),decal)
        # Short witness strokes at joints, alternating sides and azimuths.
        for j,y in enumerate(rings[1:-1]):
            x=ix(y)
            for a in (179,316,716,834):
                v=a+dice.randint(-19,19)
                c.rectangle((x-12,v,x-4,v+4),fill='#883F34' if j%3==0 else '#444C4F')
                c.rectangle((x+4,v,x+10,v+4),fill='#D9D6C8')
    else:
        shade-=27*np.exp(-np.arange(h,0,-1,dtype=np.float32)[:,None]/54)
        for y in (16,454):
            c.line((0,y,w,y),fill='#646E74',width=2)
            bump.line((0,y,w,y),fill=86,width=4)
            c.line((0,y-2,w,y-2),fill='#BBC0C2',width=2)
        for x in range(58,w-20,58):
            c.ellipse((x-3,467,x+3,473),fill='#495157')
            c.ellipse((x-2,468,x+2,472),fill='#9EA3A3')
            bump.ellipse((x-3,467,x+3,473),fill=58)
        shade+=noise(7,h)*2.8
    # Abrasions follow the long direction. Group fine scratches into local patches.
    for j in range(48 if wing else 360):
        x,y=dice.randrange(w),dice.randrange(h)
        for _ in range(dice.randrange(1,6)):
            x+=dice.randint(-6,6)
            y+=dice.randint(-4,4)
            line=(x,y,x+dice.randint(2,25),y+dice.randint(-4,4))
            c.line(line,fill=dice.choice(['#97A0A1','#818787','#CDD0CB']),width=1)
            bump.line(line,fill=dice.randrange(103,121),width=1)
    cloud=noise(w//135,h//65)
    mottling=noise(w//32,h//23)
    grain=noise(w,h)
    dust=np.clip(noise(w//10,h//6)*.35+cloud*.6+mottling*.38+.22*grain-1,0,2)
    shade+=4.2*cloud+3.1*mottling+grain*4.1-14*dust+2.6*noise(w//12,h//9)
    rgb=np.asarray(colour,dtype=np.float32)
    rgb+=shade[:,:,None]
    rgb[:,:,2]-=dust*6
    r+=8*cloud+8*mottling+8*grain+15*dust
    m+=4*cloud-8*dust
    base=out/(code+('_Airfoil_' if wing else '_Shell_'))
    Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(str(base)+'Paint.jpg',quality=94,subsampling=0)
    def reduced(a):
        return np.asarray(Image.fromarray(a).resize((w//2,h//2),Image.Resampling.BILINEAR))
    def store(name,components):
        im=np.stack(components,axis=-1)
        Image.fromarray(np.clip(im,0,255).astype('uint8')).save(str(base)+name+'.png')
    rr=reduced(r)
    store('ORM',[np.full_like(rr,255),np.round(rr/3)*3,np.round(reduced(m)/4)*4])
    height=reduced(np.asarray(relief,dtype=np.float32)+grain*3)
    dy,dx=np.gradient(height)
    store('Normal',[128-2*np.round(dx*.75),128+2*np.round(dy*.75),255-np.minimum(55,(dx*dx+dy*dy)/105)])
if __name__=='__main__':
    for model in (sys.argv[1:] or liveries):
        for foil in [False,True]: maps(model,foil)
        print('Painted',model,flush=True)
