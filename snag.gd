extends RefCounted
## Standing dead wood, with a broken leader and short remnants of side branches.
static func limb(st,a,b,base,tip,tone):
    var up=(b-a).normalized()
    var u=up.cross(Vector3.FORWARD if absf(up.z)<.8 else Vector3.RIGHT).normalized()
    var v=up.cross(u)
    for i in 6:
        var d=u*cos(TAU*i/6.)+v*sin(TAU*i/6.)
        var e=u*cos(TAU*(i+1)/6.)+v*sin(TAU*(i+1)/6.)
        var points=[a+base*d,b+tip*d,b+tip*e,a+base*e]
        for k in [0,1,2,0,2,3]:
            st.set_normal(d if k<2 else e)
            st.set_color(tone*(.7+.3*absf(d.z)))
            st.add_vertex(points[k])

static func build(style):
    var rng=RandomNumberGenerator.new()
    rng.seed=730+style
    var st=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var a=Vector3.ZERO
    var color=Color(.29,.26,.19)
    for j in 17:
        var b=a+Vector3(rng.randf_range(-.15,.16),1.,rng.randf_range(-.12,.16))
        limb(st,a,b,.25-j*.012,.24-j*.012,color)
        if j>1:
            for k in rng.randi_range(1,3):
                var angle=j*2.39+k*2.12+rng.randf_range(-.6,.6)
                var axis=Vector3(sin(angle),rng.randf_range(-.4,.24),cos(angle))
                var c=b+axis*rng.randf_range(.19,1.65)
                limb(st,b,c,.064,.017,color)
                if rng.randf()<.56:
                    limb(st,c,c+axis*.43+Vector3.UP*.34,.02,.006,color)
        a=b
    var mat=StandardMaterial3D.new()
    mat.cull_mode=BaseMaterial3D.CULL_DISABLED
    mat.vertex_color_use_as_albedo=true
    mat.roughness=.94
    st.set_material(mat)
    st.index()
    return st.commit()
