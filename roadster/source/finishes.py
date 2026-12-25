"""Generate tileable PBR maps in linear space. Pack them in both deliverables."""
import bpy
import numpy as np
from math import pi

def tile(name, rgb, normal=False):
    h,w=rgb.shape[:2]
    im=bpy.data.images.new(name,width=w,height=h,alpha=False)
    im.colorspace_settings.name='Non-Color' if normal else 'sRGB'
    rgba=np.ones((h,w,4),dtype=np.float32)
    rgba[:,:,:3]=rgb
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.pack()
    return im

def maps(name,pattern,tint,depth):
    # Use actual sRGB bytes in colour maps and unsigned tangent-space normals.
    col=np.clip(pattern[:,:,None]*np.array(tint),0,1)
    rgb=np.where(col<.0031308,12.92*col,1.055*col**(1/2.4)-.055)
    def slope(axis):
        return depth*(np.roll(pattern,1,axis)-np.roll(pattern,-1,axis))
    norm=np.stack([slope(1),slope(0),np.ones_like(pattern)],axis=-1)
    norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
    return tile(name+' albedo',rgb),tile(name+' relief',.5+.5*norm,True)

def apply(scene):
    rng=np.random.default_rng(762)
    y,x=np.mgrid[:512,:512]/512
    u=(x+y)*16
    v=(y-x)*16
    warp=((np.floor(u)-np.floor(v))%4)<2
    strand=np.where(warp,u,v)
    weave=.65+.36*np.sin(pi*(strand%1))**.5+.085*np.cos(strand*10*pi)+.16*warp
    twill=maps('2x2 Twill',weave,(.026,.029,.036),.72)
    bead=rng.normal(1,.085,x.shape)
    rubber=maps('Mould grain',bead,(.012,.012,.014),.49)
    fine=rng.normal(1,.022,x.shape)+rng.normal(0,.026,(512,1))
    finish=maps('Satin cut',fine,(.39,.381,.38),.23)
    grain=rng.normal(1,.046,x.shape)
    leather=maps('Seat grain',grain,(.77,.745,.711),.76)
    alloy=maps('Pearl',rng.normal(1,.018,x.shape),(.887,.892,.90),.115)
    layers={
        'Wheels | Tire':(rubber,.11),
        'Wheels | Satin':(finish,.17),
        'Cabin • Ceramic hide':(leather,.094),
        'Alloy':(alloy,.39),
    }
    for name in ['Aero | forged carbon','Diffuser | graphite','Carbon','Nose | satin carbon','Cabin • Carbon','Front lip | ceramic graphite']:
        layers[name]=(twill,.135)
    for name,(images,period) in layers.items():
        mat=bpy.data.materials[name]
        tree=mat.node_tree
        bs=tree.nodes.get('Principled BSDF')
        for j,im in enumerate(images):
            tex=tree.nodes.new('ShaderNodeTexImage')
            tex.image=im
            tex.location=(-700,280-j*350)
            if j:
                bump=tree.nodes.new('ShaderNodeNormalMap')
                bump.location=(-350,-90)
                tree.links.new(tex.outputs[0],bump.inputs['Color'])
                tree.links.new(bump.outputs[0],bs.inputs['Normal'])
            else:
                tree.links.new(tex.outputs[0],bs.inputs['Base Color'])
    for ob in scene.objects:
        if ob.type!='MESH': continue
        me=ob.data
        if not any(m.name in layers for m in me.materials):continue
        uv=me.uv_layers.new(name='Finish')
        # Box project in assembled rest space so adjacent parts have matching grain.
        coords=[ob.matrix_world@v.co for v in me.vertices]
        for face in me.polygons:
            choice=layers.get(me.materials[face.material_index].name)
            if not choice:continue
            n=ob.matrix_world.to_3x3()@face.normal
            axis=max(range(3),key=lambda k:abs(n[k]))
            for i in face.loop_indices:
                p=coords[me.loops[i].vertex_index]
                uv.data[i].uv=(p[(axis+1)%3]/choice[1],p[(axis+2)%3]/choice[1])

def film():
    # Cycles representation of the attenuated reflections in bronze laminated glass.
    # Keep the Principled surface as the portable material for glTF.
    tree=bpy.data.materials['Solar glass'].node_tree
    out=tree.nodes.new('ShaderNodeOutputMaterial')
    out.target='CYCLES'
    out.location=(680,-460)
    def node(kind,x,y):
        a=tree.nodes.new('ShaderNode'+kind)
        a.location=(x,y)
        return a
    gl=node('BsdfAnisotropic',-180,-520)
    gl.inputs['Color'].default_value=(.0045,.0034,.0030,1)
    gl.inputs['Roughness'].default_value=.11
    body=node('BsdfDiffuse',-180,-750)
    body.inputs['Color'].default_value=(.011,.0075,.007,1)
    clear=node('BsdfTransparent',-180,-910)
    clear.inputs['Color'].default_value=(.008,.005,.004,1)
    for i,other in enumerate([body,clear]):
        add=node('AddShader',120+i*210,-590-i*50)
        tree.links.new(gl.outputs[0],add.inputs[0])
        tree.links.new(other.outputs[0],add.inputs[1])
        gl=add
    tree.links.new(gl.outputs[0],out.inputs['Surface'])
