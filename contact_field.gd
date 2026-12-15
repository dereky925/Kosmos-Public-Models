extends RefCounted
## Static contact shadows for the 48 m review cell. R is visibility, G is litter.
const SIZE = 768
static func stamp(img:Image, p:Vector2, radius:float, strength:float, litter:bool=false):
    var c=(p+Vector2(24.,24.))*16.
    var r=radius*16.
    var inv=1./(r*r)
    for y in range(maxi(0,int(c.y-r)),mini(SIZE,int(c.y+r+1.))):
        for x in range(maxi(0,int(c.x-r)),mini(SIZE,int(c.x+r+1.))):
            var falloff=1.-Vector2(x+.5,y+.5).distance_squared_to(c)*inv
            if falloff<=0.: continue
            var pixel=img.get_pixel(x,y)
            pixel.r=maxf(.14,pixel.r*(1.-strength*falloff*falloff))
            if litter: pixel.g=maxf(pixel.g,falloff*falloff)
            img.set_pixel(x,y,pixel)

static func bake(parent:Node3D,roots:Array)->Texture2D:
    var field=Image.create(SIZE,SIZE,false,Image.FORMAT_RG8)
    field.fill(Color(1,0,0))
    for p in roots:
        stamp(field,p,3.2,.36,true)
        stamp(field,p,.86,.9)
    for node in parent.get_node("GroundCover").get_children():
        var batch=node.multimesh
        var grass=node.name.begins_with("blade") or node.name.begins_with("tuft")
        var box=batch.mesh.get_aabb()
        for k in batch.instance_count:
            var xf=batch.get_instance_transform(k)
            var c=Vector2(xf.origin.x,xf.origin.z)
            var s=xf.basis.x.length()
            if grass:
                stamp(field,c+Vector2(.045,.02),.21*s,.44)
            elif node.name.begins_with("log"):
                var axis=Vector2(xf.basis.x.x,xf.basis.x.z)
                for j in range(-4,5):stamp(field,c+axis*j*.20,.34*s,.71)
            else:
                stamp(field,c,maxf(.06,maxf(box.size.x,box.size.z)*.62*s),.68)
    field.generate_mipmaps()
    return ImageTexture.create_from_image(field)
