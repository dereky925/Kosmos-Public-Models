extends RefCounted
## Ground cover for a local, metre-scale flyby. Supply a surface sampler in local
## coordinates and optionally a 0..1 planting mask (paths, water, pavement).
const Plants = preload("res://understory.gd")
const Surface = preload("res://ground_cover.gdshader")
var rng := RandomNumberGenerator.new()
var moisture := FastNoiseLite.new()
var root_grid := {}
var clusters := {}
var surface: Callable
var allowed: Callable
var style: String
var density: float
var vegetation: Node3D
var budget := 0

static func field(x: float, z: float) -> float:
    return .5 + .5 * sin(.39*x + .25*z + .6*sin(.92*z))

func populate(parent: Node3D, point: Callable, biome: String = "forest", amount: float = 1.,
        mask: Callable = Callable(), trunks: Array = []) -> void:
    if amount <= 0.: return
    rng.seed = 219831
    density = amount
    surface = point
    style = biome
    allowed = mask
    moisture.seed = 520
    moisture.frequency = .13
    clusters.clear()
    root_grid.clear()
    budget = 0
    vegetation = Node3D.new()
    vegetation.name = "GroundCover"
    parent.add_child(vegetation)
    for p in trunks:
        var center := Vector2i(floori(p.x*.33),floori(p.y*.33))
        for dz in range(-1,2):
            for dx in range(-1,2):
                var cell := center + Vector2i(dx,dz)
                if !root_grid.has(cell): root_grid[cell] = []
                root_grid[cell].append(p)
    _grassland()
    _colonies(trunks)
    _outcrops()
    _emit()
    print("GroundCover ",biome,": ",budget," triangles in ",vegetation.get_child_count()," batches")
    clusters.clear()
    root_grid.clear()

func _edge(x: float,z: float) -> float:
    return clampf(allowed.call(x,z),0.,1.) if allowed.is_valid() else 1.

func _root(p: Vector2) -> float:
    var cell := Vector2i(floori(p.x*.33),floori(p.y*.33))
    var d := 9.
    if root_grid.has(cell):
        for trunk in root_grid[cell]: d=minf(d,p.distance_squared_to(trunk))
    return sqrt(d)

func _put(key: String, p: Vector2, size: float, follow: bool = false, width: float = 1.) -> void:
    var pos: Vector3 = surface.call(p.x,p.y)
    var b := Basis(Vector3.UP, rng.randf()*TAU)
    if follow:
        var a: Vector3 = surface.call(p.x+.18,p.y)
        var c: Vector3 = surface.call(p.x,p.y+.18)
        var n := (c-pos).cross(a-pos).normalized()
        if n.y > .6: b=Basis(Quaternion(Vector3.UP,n))*b
    if not clusters.has(key): clusters[key] = []
    clusters[key].append(Transform3D(b.scaled_local(Vector3(width,1.,width)*size),pos))

func _grassland() -> void:
    # Two overlapping fields. A lower layer hides exposed soil between taller
    # rosettes. Give only the near layer extra joints to bend in the wind.
    var desert := style=="desert"
    var scale_factor := .16 if desert else 1.
    var fine := FastNoiseLite.new()
    fine.frequency = 1.45
    fine.seed = 1191
    for near in [false,true]:
        var count := roundi((9640 if near else 13400)*density*scale_factor)
        for i in count:
            var z := rng.randf_range(-6.,19.) if near else 20.-pow(rng.randf(),1.27)*54.
            var center := clampf(3.1-.36*z,1.4,3.1) if z<4. else 3.1-.36*z
            var x := rng.randf_range(-4.3,4.3)+center if near else rng.randf_range(-1.,1.)*(26.-z)*.94-2.5
            var p := Vector2(x,z)
            var d := _root(p)
            if d<.32 or rng.randf()>_edge(x,z): continue
            var m := moisture.get_noise_2d(x,z)
            var detail := fine.get_noise_2d(x,z)
            var s := (.95+.42*m+.53*detail)*rng.randf_range(.7,1.24)
            if style=="park": s*=.64
            if desert: s*=1.3
            if !near: s*=.78
            s *= lerpf(.32,1.,smoothstep(.3,2.,d))
            # Scale height separately to avoid very wide leaves in tall grass.
            var r := clampf(s,.33,1.65)
            var breadth := (1. if near else 1.23)/sqrt(r)
            var key := "blade" if near else "tuft"
            # Depth bands let Godot reject groups as the camera passes them.
            _put(key+str(floori((20.-z)/7.)),p,r,false,breadth)

func _patch(kind: String, p: Vector2, count: int, radius: float, scale_factor: float = 1.) -> void:
    var ground := kind in ["leaf","needle","twig","moss","log"]
    var form := rng.randi_range(0,1)
    for i in count:
        var q := p + Vector2.from_angle(rng.randf()*TAU)*radius*sqrt(rng.randf())
        if _edge(q.x,q.y) < .58 or _root(q) < .32: continue
        var center := 2.-.31*maxf(0.,q.y)
        var near := absf(q.x-center)<6. and q.y> -7.
        var lod := 0 if near or ground else 1
        var key := kind+"_"+str(form if lod==0 else 0)+"_"+str(lod)
        var s := scale_factor*rng.randf_range(.68,1.31)
        if kind in ["sapling","shrub","log","reed"] and absf(q.x-center)<1.35 and q.y> -3.: continue
        _put(key,q,s,ground)

func _colonies(trunks: Array) -> void:
    var park := style=="park"
    var desert := style=="desert"
    var wet := style=="wetland"
    # Keep prairie, woodland and shade species in irregular colonies with
    # bare lanes, rather than drawing every species on every square metre.
    for i in roundi(156*density):
        var z := rng.randf_range(-18.,18.)
        var p := Vector2(rng.randf_range(-1.,1.)*minf(18.,26.-z)-2.,z)
        var m := moisture.get_noise_2d(p.x,p.y)
        if desert:
            _patch("agave" if i%4==0 else "seed",p,3,1.2)
        elif wet:
            _patch("reed" if m>.1 else "sedge",p,9,1.1)
        elif m<-.14 and !park:
            _patch("sedge" if i%3 else "fern",p,4,.95)
        elif i%4==0:
            _patch("clover",p,10,.71,1.2)
        elif i%3==0:
            _patch("seed",p,4,.69,.75 if park else 1.)
        else:
            var kind := "buttercup" if i%2 else "daisy"
            if !park and i%7==0: kind="lupine"
            _patch(kind,p,rng.randi_range(4,10),.8,.81 if park else 1.)
    if desert: return
    # Distinct sunny flowering edges and moist islands around wood and stone.
    for t in [Vector2(-2.,13.),Vector2(0.,7.),Vector2(2.,4.),Vector2(1.,-1.8)]:
        var side := -1. if t.y>11. or t.y==4. else 1.
        var edge: Vector2 = t + Vector2(side*.82,.36)
        _patch("clover",t,24,.54,1.38)
        _patch("clover",edge,13,.38,1.31)
        _patch("daisy" if side<0 else "buttercup",edge,12,.37,1.06)
        _patch("seed",t+Vector2(-.22,-.29),5,.43,.78)
        if !park:
            _patch("fern",t+Vector2(-side*.47,.04),4,.5,1.12)
            _patch("mushroom",t+Vector2(-side*.16,.26),2,.19,1.4)
            _patch("leaf",t,18,.62,1.)
            _patch("lupine",t+Vector2(side*1.48,.13),5,.33,.91)
            _patch("twig",t,6,.52)
    for t in trunks:
        if absf(t.x)>24. or t.y>19. or t.y< -24.: continue
        if rng.randf()>density: continue
        _patch("leaf" if park else "needle",t,16,1.45)
        _patch("moss",t,4,.9)
        _patch("twig",t,3,1.54)
        var center: Vector2 = t + Vector2.from_angle(TAU*rng.randf())*1.2
        _patch("fern",center,3 if park else 6,1.)
        if rng.randf()<.45: _patch("mushroom",center,2,.35)
        if !park:
            _patch("shrub" if rng.randf()<.65 else "sapling",center,2,1.7)
    if !park:
        for t in [Vector2(-2.86,12.6),Vector2(.63,6.57),Vector2(1.14,3.37)]:
            _patch("moss",t,8,.69)
            _patch("log",t,1,.18,1.16)
            _patch("fern",t+Vector2(.51,-.42),4,.36)
        for t in [Vector2(-6.7,10.),Vector2(5.,6.),Vector2(-2.,-5.),Vector2(10.,-14.)]:
            _patch("log",t,1,.4)
            _patch("fern",t,4,1.2)
            _patch("shrub",t,2,1.8)
            _patch("moss",t,9,1.2)
            _patch("twig",t,6,1.5)
            _patch("leaf",t,16,1.9)

func _outcrops() -> void:
    var places := [Vector2(6.,10.),Vector2(-12.,1.),Vector2(14.,-6.),Vector2(-6.,-10.),Vector2(1.,-23.)]
    if style!="park": places.append_array([Vector2(-6.7,13.),Vector2(4.,3.),Vector2(-2.,-4.)])
    for t in [Vector2(-1.42,12.52),Vector2(-.72,6.71),Vector2(2.97,3.58)]:
        for i in 11:
            var q: Vector2=t+Vector2(rng.randfn(0.,.38),rng.randfn(0.,.21))
            if _edge(q.x,q.y)>.9:
                _put("stone_"+str(i%3),q,(.39 if i<2 else .16)*rng.randf_range(.41,1.29),true)
    for p in places:
        for i in 14:
            var q: Vector2=p+Vector2(rng.randfn(0.,.92),rng.randfn(0.,.46))
            if _edge(q.x,q.y)<.88: continue
            var s := rng.randf_range(.42,.94) if i<3 else rng.randf_range(.055,.35)
            _put("stone_"+str(i%3),q,s,true)

func _emit() -> void:
    var mesh_cache := {}
    var materials := {}
    for key: String in clusters:
        var pieces := key.split("_")
        var blades := key.begins_with("blade")
        var grass := blades or key.begins_with("tuft")
        var kind := key.left(-1) if grass else pieces[0]
        var static_prop := kind in ["stone","moss","log","twig","needle","mushroom","leaf"]
        var type := "grass" if grass else ("stone" if static_prop else "plant")
        if !materials.has(type):
            var mat := ShaderMaterial.new()
            mat.shader = Surface
            mat.set_shader_parameter("grass",grass)
            mat.set_shader_parameter("stone",static_prop)
            mat.set_shader_parameter("air",0. if static_prop else 1.)
            materials[type]=mat
        var id := key if !grass else kind+str(int(key.right(1))%3)
        if !mesh_cache.has(id):
            var mesh: ArrayMesh
            if grass: mesh=_tuft(blades)
            elif kind=="stone" or kind=="moss": mesh=_rock(kind=="moss")
            elif kind=="log": mesh=_log()
            else: mesh=Plants.make(kind,int(pieces[1]),int(pieces[2]))
            mesh.surface_set_material(0,materials[type])
            mesh_cache[id]=mesh
        var mesh: ArrayMesh = mesh_cache[id]
        var data := MultiMesh.new()
        data.transform_format=MultiMesh.TRANSFORM_3D
        data.mesh=mesh
        data.instance_count=clusters[key].size()
        for i in data.instance_count: data.set_instance_transform(i,clusters[key][i])
        var indices := mesh.surface_get_array_index_len(0)
        budget += int((indices if indices>0 else mesh.surface_get_array_len(0))/3.)*data.instance_count
        var node := MultiMeshInstance3D.new()
        node.multimesh=data
        node.name=key
        if kind not in ["stone","log","shrub","sapling"]:
            node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        vegetation.add_child(node)

func _v(st: SurfaceTool, pos: Vector3, n: Vector3, c: Color, flex: float = 0.) -> void:
    c.a=flex
    st.set_normal(n)
    st.set_color(c)
    st.add_vertex(pos)

func _tuft(near: bool) -> ArrayMesh:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in (11 if near else 8):
        var angle := i*2.4+rng.randf_range(-.41,.41)
        var dir := Vector3(cos(angle),0,sin(angle))
        var side := dir.cross(Vector3.UP)
        var start := dir*rng.randf_range(.003,.091 if near else .136)
        var width := rng.randf_range(.0029,.0066) if near else rng.randf_range(.0045,.009)
        var h := rng.randf_range(.13,.284)
        var hanging := near and i%4==0
        var lean := dir*h*(rng.randf_range(.76,1.26) if hanging else rng.randf_range(.22,.84))
        var twist := side*rng.randf_range(-.19,.19)*h
        var norm := (Vector3.UP+dir*.53).normalized()
        var shade := rng.randf_range(.78,1.14)
        var base := Color(.033,.053,.012)*shade
        var mid := Color(.112,.158,.038)*shade
        var tip := Color(.19,.257,.069)*shade
        if style=="desert" or (i==7 and style!="park"):
            base=Color(.058,.039,.015)*shade
            mid=Color(.206,.14,.043)*shade
            tip=Color(.33,.276,.115)*shade
        var root := start-Vector3.UP*.053
        var w := side*width
        _v(st,root+w,norm,base)
        _v(st,root-w,norm,base)
        if near:
            var knee := start+Vector3.UP*h*.59+lean*.18+twist*.19
            var w1 := (side+dir*.17)*width*.78
            _v(st,knee+w1,norm,mid,.39)
            _v(st,root-w,norm,base)
            _v(st,knee-w1,norm,mid,.39)
            _v(st,knee+w1,norm,mid,.39)
            _v(st,knee+w1,norm,mid,.39)
            _v(st,knee-w1,norm,mid,.39)
            if hanging:
                var crest := start+Vector3.UP*h*.77+lean*.59+twist*.6
                var w2 := (side+dir*.43)*width*.51
                var sunlit := mid.lerp(tip,.71)
                _v(st,crest+w2,norm,sunlit,.75)
                _v(st,knee-w1,norm,mid,.39)
                _v(st,crest-w2,norm,sunlit,.75)
                _v(st,crest+w2,norm,sunlit,.75)
                _v(st,crest+w2,norm,sunlit,.75)
                _v(st,crest-w2,norm,sunlit,.75)
        var end := start+Vector3.UP*h*(rng.randf_range(.38,.62) if hanging else .98)+lean+twist
        _v(st,end,(norm+dir*.25).normalized(),tip,1.)
    st.index()
    return st.commit()

func _rock(moss: bool) -> ArrayMesh:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var axis := Vector3(.26,.13,.2) if moss else Vector3(.79,.54,.53)
    var bottom := Color(.021,.033,.007) if moss else Color(.068,.056,.038)
    var top := Color(.101,.145,.024) if moss else Color(.291,.262,.211)
    const SIDES = 9
    for j in 5:
        var angle := lerpf(-.31,PI*.5,j*.25)
        for i in SIDES:
            var a := TAU*i/SIDES
            var dir := Vector3(cos(a)*cos(angle),sin(angle),sin(a)*cos(angle))
            var pos := dir*axis*rng.randf_range(.86,1.12)
            if j==4: pos=Vector3.UP*axis.y
            pos.x += .33*pos.y
            var color := bottom.lerp(top,clampf(dir.y+.17,0.,1.))*rng.randf_range(.71,1.13)
            _v(st,pos,(dir/axis).normalized(),color)
            if j>0:
                var k := j*SIDES+i
                var q := j*SIDES+(i+1)%SIDES
                for index in [k-SIDES,q-SIDES,k]: st.add_index(index)
                if j<4:
                    for index in [k,q-SIDES,q]: st.add_index(index)
    return st.commit()

func _log() -> ArrayMesh:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    const SIDES = 18
    var knots := []
    for i in SIDES: knots.append(rng.randf_range(.75,1.06))
    for j in 7:
        var x := clampf((j-3)*.44,-.88,.88)
        for i in SIDES:
            var a := TAU*i/SIDES
            var n := Vector3(0,cos(a),sin(a))
            var r: float = 0. if j==0 or j==6 else (.135+x*.023)*knots[i]
            var c := Color(.104,.054,.018) if i%2 else Color(.046,.027,.013)
            if j==0 or j==6: c=Color(.28,.172,.072)
            elif n.y>.45 and rng.randf()<.6: c=Color(.072,.096,.022)
            var pos := Vector3(x,.063+.025*sin(x*2.),.02*sin(x*5.))+n*r
            _v(st,pos,n,c*rng.randf_range(.81,1.14))
            if j>0:
                var k := j*SIDES+i
                var q := j*SIDES+(i+1)%SIDES
                if j>1:
                    for index in [k-SIDES,q-SIDES,k]: st.add_index(index)
                if j<6:
                    for index in [k,q-SIDES,q]: st.add_index(index)
    return st.commit()
