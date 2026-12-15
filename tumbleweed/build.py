"""Build three dry, centre-pivot tumbleweeds in metres. Python 3 standard library."""
import math as m, random, struct, json
from pathlib import Path

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def mul(a,f): return tuple(x*f for x in a)
def unit(a): return mul(a,1/m.hypot(*a))
def cross(a,b):
    x,y,z=a
    i,j,k=b
    return (y*k-z*j,z*i-x*k,x*j-y*i)

def build(form):
    rng=random.Random(231+form)
    r=rng.uniform
    xyz,norm,rgb,indices=[],[],[],[]
    def rod(a,b,w,t,c):
        axis=unit(add(b,mul(a,-1)))
        u=unit(cross(axis,(0,1,0) if abs(axis[1])<.9 else (1,0,0)))
        v=cross(axis,u)
        n=len(xyz)
        for i in range(3):
            angle=i*m.tau/3
            d=add(mul(u,m.cos(angle)),mul(v,m.sin(angle)))
            for center,size in [(a,w),(b,t)]:
                xyz.append(add(center,mul(d,size)))
                norm.append(d)
                rgb.append(mul((.62,.365,.146),c))
            j,k=n+2*i,n+2*((i+1)%3)
            indices.extend((j,k,j+1,k,k+1,j+1))

    def shoot(p,d,length,w,depth):
        q=p
        count=5 if depth==0 else 3 if depth==1 else 2
        shade=r(.54,1.18)*(.5+.22*depth)
        for i in range(count):
            jitter=tuple(r(-.37,.37) for _ in range(3))
            d=unit(add(d,add(jitter,mul(q,-1.16 if depth==0 else -1.3))))
            end=add(q,mul(d,length/count))
            rod(q,end,w*(1-.87*i/count),w*(1-.87*(i+1)/count),shade)
            if depth<2 and (i>0 or depth==1):
                side=unit(cross(d,tuple(r(-1,1) for _ in range(3))))
                shoot(end,unit(add(mul(d,.52),side)),length*r(.42,.66),w*.52,depth+1)
            if depth==2 and r(0,1)<.46:
                spike=add(end,mul(unit(add(d,tuple(r(-1.3,1.3) for _ in range(3)))),.028))
                rod(end,spike,.0026,.00035,r(.8,1.5))
            q=end
    root=(0,-.24,0)
    rod(root,(0,-.11,0),.025,.013,.42)
    for i in range([59,44,66][form]):
        a=2.4*i+r(-.21,.21)
        y=r(-.91,1.0)
        d=(m.cos(a)*m.sqrt(1-y*y),y,m.sin(a)*m.sqrt(1-y*y))
        shoot((0,-.15+i*.001,0),d,(.39+.105*y)*r(.9,1.06),r(.006,.010),0)
    # Bend projecting branch tips back around the outer envelope.
    def curl(p):
        r=m.hypot(*p)
        if r<.32: return p
        x,y,z=mul(p,(.32+.16*m.tanh((r-.32)/.19))/r)
        a=(r-.32)*2.5
        return (x*m.cos(a)-y*m.sin(a),x*m.sin(a)+y*m.cos(a),z)
    xyz=list(map(curl,xyz))
    center=[(max(t)+min(t))/2 for t in zip(*xyz)]
    xyz=[add(p,mul(center,-1)) for p in xyz]
    scale=.52/max(m.hypot(*p) for p in xyz)
    xyz=[mul(p,scale) for p in xyz]
    data=bytearray()
    views,acc=[],[]
    for arr in (xyz,norm,rgb,indices):
        ix=arr is indices
        raw=struct.pack('<%dH'%len(arr),*arr) if ix else b''.join(struct.pack('<3f',*p) for p in arr)
        acc.append(dict(bufferView=len(views),componentType=5123 if ix else 5126,count=len(arr),type='SCALAR' if ix else 'VEC3'))
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw)))
        data.extend(raw)
    acc[0].update(min=list(map(min,zip(*xyz))),max=list(map(max,zip(*xyz))))
    doc=dict(asset={'version':'2.0'},scenes=[dict(nodes=[0])],scene=0,nodes=[dict(mesh=0,name='Tumbleweed')],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,COLOR_0=2),indices=3,material=0)])],
        materials=[dict(name='Dry stems',doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.93))],
        buffers=[dict(byteLength=len(data))],accessors=acc,bufferViews=views)
    j=json.dumps(doc).encode()
    j+=b' '*(-len(j)%4)
    data.extend(bytes(-len(data)%4))
    out=struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(data),len(j),0x4e4f534a)+j+struct.pack('<II',len(data),0x004e4942)+data
    Path(__file__).with_name('tumbleweed_v%d.glb'%form).write_bytes(out)
    print(form,len(indices)//3)
if __name__=='__main__':
    for form in range(3): build(form)
