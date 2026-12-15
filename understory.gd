extends RefCounted
## Deterministic, metre-scale herb layer for instancing. Meshes contain only opaque
## geometry. RGB is linear reflectance, alpha is flexibility, not transparency.
## The caller supplies a two-sided vegetation material.

const UP := Vector3.UP
const GOLDEN := 2.39996323
const STEM := Color(.068, .112, .019)
const BARK := Color(.103, .055, .023)

var rng := RandomNumberGenerator.new()
var surface := SurfaceTool.new()
var fine := true
var sway := 1.0
var hue := 1.0

static func make(kind: String, form: int = 0, lod: int = 0) -> ArrayMesh:
    var plant := new()
    plant.rng.seed = kind.hash() + form * 4099
    plant.fine = lod == 0
    plant.hue = plant.rng.randf_range(.86, 1.15)
    plant.surface.begin(Mesh.PRIMITIVE_TRIANGLES)
    match kind:
        "fern": plant.fern()
        "clover": plant.clover()
        "daisy", "buttercup", "lupine": plant.flower(kind)
        "shrub", "sapling": plant.woody(kind == "sapling")
        "mushroom": plant.mushrooms()
        "agave", "sedge": plant.rosette(kind == "agave")
        "reed", "seed": plant.panicle(kind == "reed")
        "leaf", "needle", "twig": plant.litter(kind)
        _:
            push_error("Unknown understory kind: " + kind)
            return ArrayMesh.new()
    plant.surface.index()
    return plant.surface.commit()

func direction(angle: float) -> Vector3:
    return Vector3(cos(angle), 0., sin(angle))

func vertex(p: Vector3, n: Vector3, pigment: Color) -> void:
    surface.set_color(Color(pigment * hue, clampf(p.y * sway, 0., 1.)))
    surface.set_normal(n)
    surface.set_uv(Vector2(p.x + p.z, p.y))
    surface.add_vertex(p)

func tri(a: Vector3, b: Vector3, c: Vector3, ca: Color, cb: Color, cc: Color, bias: Vector3 = UP) -> void:
    var n := (c-a).cross(b-a).normalized()
    if n == Vector3.ZERO:
        return
    var flip := n.dot(bias) < 0.
    # Foliage normals follow the leaf fold but keep some of the main plant normal.
    n = ((-n if flip else n) + bias * .8).normalized()
    vertex(a, n, ca)
    vertex(c if flip else b, n, cc if flip else cb)
    vertex(b if flip else c, n, cb if flip else cc)

func strip(a: Vector3, b: Vector3, start: Vector3, end: Vector3, ca: Color, cb: Color, bias: Vector3 = UP) -> void:
    tri(a-start, a+start, b+end, ca, ca, cb, bias)
    tri(a-start, b+end, b-end, ca, cb, cb, bias)

# A small tapered branch or scape. Two crossed ribbons keep the stem visible
# from the side without a cylinder's triangle cost.
func stalk(a: Vector3, b: Vector3, r: float, pigment: Color, crossed := true) -> void:
    var axis := (b-a).normalized()
    var u := axis.cross(Vector3.RIGHT if absf(axis.x) < .85 else Vector3.FORWARD).normalized()
    var v := axis.cross(u)
    strip(a, b, u*r, u*r*.62, pigment*.68, pigment, v)
    if crossed and fine:
        strip(a, b, v*r, v*r*.62, pigment*.68, pigment, u)

# A shallow V along the midrib catches side light.
func blade(a: Vector3, b: Vector3, side: Vector3, pigment: Color, folded := true) -> void:
    var mid := a.lerp(b, .46) + UP * side.length() * .55
    if not fine or not folded:
        tri(a, mid-side, b, pigment*.54, pigment*.87, pigment*1.17)
        if fine:
            tri(a, mid+side, b, pigment*.54, pigment, pigment*1.17)
        return
    var rib := mid - UP * side.length() * .35
    for s in [-1., 1.]:
        var edge: Vector3 = mid + side*s
        var color := pigment * (.86 if s < 0 else 1.06)
        tri(a, edge, rib, pigment*.58, color, pigment)
        tri(rib, edge, b, pigment, color, pigment*1.14)

func fern() -> void:
    sway = 1.3
    var fronds := 7 if fine else 5
    var steps := 7 if fine else 4
    for i in fronds:
        var d := direction(i*GOLDEN + rng.randf_range(-.19,.19))
        var side := d.cross(UP)
        var reach := rng.randf_range(.31,.54) * (1. - .36*i/fronds)
        var rise := rng.randf_range(.18,.31) + .17*i/fronds
        var color := Color(.044,.133,.017).lerp(Color(.126,.215,.026), rng.randf()) * (.77+.28*i/fronds)
        var a := -UP*.036
        for j in range(1, steps+1):
            var t := float(j)/steps
            var b := d*reach*pow(t,1.5) + UP*(rise*t + .19*sin(PI*t))
            strip(a,b,side*.0045,side*.003,STEM*.7,STEM*1.3)
            if j > 1:
                var width := (.024 + .086*sin(PI*(t-.08))) * (1.-.48*t)
                var tangent := (b-a).normalized()
                for sign_value in [-1.,1.]:
                    var root := a.lerp(b, .13 if sign_value < 0 else .42)
                    var tip: Vector3 = root + side*sign_value*width + tangent*(.034+.041*t) + UP*.013
                    blade(root,tip,tangent*(.018 if fine else .042),color*(.65+.55*t),false)
            a = b
        tri(a-side*.016, a+side*.016, a+d*.038-UP*.014, color, color, color*1.21)

func clover() -> void:
    sway = 3.3
    for i in (4 if fine else 3):
        var d := direction(i*GOLDEN)
        var origin := d*rng.randf_range(.015,.086)
        var head := origin + d*.028 + UP*rng.randf_range(.087,.146)
        stalk(origin-UP*.018,head,.0018,STEM,false)
        for j in 3:
            var axis := direction(i+j*TAU/3.)
            var side := axis.cross(UP)
            var size := rng.randf_range(.028,.043)
            var pigment := Color(.043,.142,.024)*rng.randf_range(.7,1.12)
            for k in [-1.,1.]:
                var corner: Vector3 = head + size*(axis*.56 + side*.48*k + UP*.26)
                var notch := head + size*(axis*.93 + UP*.22)
                var line := head.lerp(notch,.54)
                if fine:
                    var end: Vector3 = head + size*(axis + side*.29*k + UP*.31)
                    tri(head,corner,line,pigment*.48,pigment,pigment*1.78)
                    tri(line,corner,end,pigment*1.78,pigment,pigment*1.08)
                    tri(line,end,notch,pigment*1.78,pigment*1.08,pigment)
                else:
                    tri(head,corner,notch,pigment*.68,pigment,pigment*1.22)

func flower(kind: String) -> void:
    var spike := kind == "lupine"
    var white := kind == "daisy"
    var h := (.62 if spike else (.38 if white else .32))*rng.randf_range(.86,1.13)
    sway = 1./h
    var tilt := direction(rng.randf()*TAU)
    var elbow := UP*h*.54 + tilt*h*.096
    var head := UP*h + tilt*h*.15
    stalk(-UP*.035,elbow,.003,STEM)
    stalk(elbow,head,.0021,STEM*1.4)
    for i in (6 if fine else 4):
        var d := direction(i*GOLDEN)
        var root := elbow*(.12+i*.114)
        blade(root,root+d*.085+UP*.038,d.cross(UP)*.013,Color(.061,.155,.021),false)
    if spike:
        var count := 34 if fine else 18
        for i in count:
            var t := float(i)/count
            var d := direction(i*GOLDEN)
            var p := elbow.lerp(head,.29+.71*t)
            var tip := p + d*(.036-.019*t) + UP*.026
            var petal := Color(.114,.046,.32).lerp(Color(.54,.43,.83),t*t)
            blade(p,tip,d.cross(UP)*.015,petal,false)
        return
    var center := Color(1.,.49,.022)
    var pigment := Color(.89,.86,.76) if white else Color(1.,.65,.024)
    var petals := (14 if fine else 9) if white else 5
    for i in petals:
        var d := direction(i*TAU/petals)
        var side := d.cross(UP)*(.0055 if white else .011)
        var tip := head + d*rng.randf_range(.024,.032) + UP*(rng.randf_range(-.009,.002) if white else .012)
        strip(head,tip,side*.32,side,center.lerp(pigment,.64),pigment)
        if fine:
            tri(tip-side,tip+side,tip+d*.003,pigment,pigment,pigment*1.1)
    for i in 7:
        tri(head+UP*.007,head+direction(i*TAU/7.)*.008,head+direction((i+1)*TAU/7.)*.008,center*1.27,center,center)

func woody(sapling: bool) -> void:
    var h := 1.12 if sapling else .64
    sway = .47/h
    var trunk := UP*h*.92 + direction(rng.randf()*TAU)*h*.079
    if sapling:
        stalk(-UP*.056,trunk,.014,BARK)
    var shoots := (7 if sapling else 10) if fine else 6
    var count := (10 if sapling else 9) if fine else 8
    for i in shoots:
        var level := float(i)/shoots
        var d := direction(i*GOLDEN + rng.randf_range(-.19,.19))
        var side := d.cross(UP)
        var base := trunk*(.24+.7*level) if sapling else -UP*.055 + d*.07
        var end := base + d*(.34-.25*level) + UP*(.195 if sapling else h*(.55+.48*level))
        var knee := base.lerp(end,.48) + d*.061
        stalk(base,knee,.006,BARK,false)
        stalk(knee,end,.004,BARK*1.32,false)
        var pigment := Color(.034,.089,.014).lerp(Color(.121,.219,.027), level*rng.randf_range(.54,1.))
        for j in count:
            var t := float(j)/count
            var u := .25+.75*t if sapling else .36+.64*t
            var p := base.lerp(knee,u*2.) if u<.5 else knee.lerp(end,u*2.-1.)
            var axis := (d*(.36+t*t) + side*(1. if j%2 else -1.) + UP*rng.randf_range(-.38,.86)).normalized()
            var extent := rng.randf_range(.084,.155)*(1.-.36*t)
            var tip := p + axis*extent
            var width := axis.cross(UP).normalized()*extent*(.31 if sapling else .26)
            blade(p,tip,width,pigment*(.68+.54*t))

func mushrooms() -> void:
    sway = 0.
    var cap := Color(.29,.099,.034).lerp(Color(.56,.298,.109),rng.randf())
    var cream := Color(.59,.48,.322)
    for i in (3 if fine else 2):
        var h := rng.randf_range(.069,.139)
        var p := direction(i*GOLDEN)*i*.056
        var head := p+UP*h*.74
        stalk(p-UP*.018,head,.093*h,cream)
        var sides := 7 if fine else 5
        for j in sides:
            var a := direction(j*TAU/sides)*h*.43
            var b := direction((j+1)*TAU/sides)*h*.43
            var top := head+UP*h*.26
            var lip := head+UP*h*.16
            if fine:
                tri(head+a,head+b,lip+a*.68,cap*.74,cap*.74,cap)
                tri(lip+a*.68,head+b,lip+b*.68,cap,cap*.74,cap)
                tri(top,lip+a*.68,lip+b*.68,cap*1.3,cap,cap)
                tri(head+a,head+b,head-UP*h*.06,cream*.62,cream*.62,cream*.29,-UP)
            else:
                tri(top,head+a,head+b,cap*1.3,cap*.8,cap*.8)

func rosette(succulent: bool) -> void:
    sway = .12 if succulent else 1.75
    var count := (22 if succulent else 14) if fine else 9
    for i in count:
        var t := float(i)/count
        var d := direction(i*GOLDEN)
        var axis := d.cross(UP)
        var w := (.036 if succulent else .0075)*(1.-.46*t)
        var base := d*.047 - UP*.044
        var end := d*(.43-.39*t) + UP*(.105+.392*t)*rng.randf_range(.79,1.15)
        var joint := base.lerp(end,.54)+UP*(.038 if succulent else .118)
        var green := Color(.074,.161,.134) if succulent else Color(.124,.174,.028)
        green *= rng.randf_range(.71,1.31)
        if fine and succulent:
            var crease := joint - UP*w*.47 + d*w*.2
            for k in [-1.,1.]:
                var edge: Vector3 = joint + axis*k*w
                var root: Vector3 = base + axis*k*w*.49
                tri(root,base,crease,green*.38,green*.24,green*.9)
                tri(root,edge,crease,green*.38,green*1.21,green*.9)
                tri(crease,edge,end,green*.9,green*1.28,green*1.16)
        else:
            strip(base,joint,axis*w*.49,axis*w,green*.3,green)
            tri(joint-axis*w,joint+axis*w,end,green,green,green*1.42)

func panicle(reed: bool) -> void:
    sway = .67 if reed else 1.55
    for i in (4 if fine else 3):
        var d := direction(i*GOLDEN)
        var foot := d*(.045 if reed else .021)*i
        var h := rng.randf_range(.77,1.2) if reed else rng.randf_range(.38,.63)
        var head := foot + UP*h + d*h*.132
        var side := d.cross(UP)
        stalk(foot-UP*.036,head,.005 if reed else .0027,STEM*1.6)
        for j in 2:
            var p := foot.lerp(head,.082+j*.19)
            var leaf := (side if j == 0 else -side)
            var knee := p + leaf*h*.126 + UP*h*.29
            var tip := knee + leaf*h*.105 + UP*h*.067
            var w := d*(.021 if reed else .008)
            strip(p,knee,w*.58,w,STEM*.76,STEM*1.4)
            tri(knee-w,knee+w,tip,STEM*1.4,STEM*1.4,STEM*1.9)
        if reed:
            var tip := head + UP*.158
            stalk(head,tip,.024,Color(.152,.053,.014))
            stalk(tip,tip+UP*.059,.004,BARK,false)
        else:
            var ochre := Color(.46,.331,.107)
            stalk(head,head+UP*.089,.0024,ochre,false)
            for k in (8 if fine else 4):
                var p := head+UP*k*.009
                var ray := direction(k*GOLDEN)
                var tip := p+UP*.034+ray*(.024-k*.002)
                tri(p,p.lerp(tip,.48)+ray.cross(UP)*.008,tip,ochre*.78,ochre,ochre*1.44)

func litter(kind: String) -> void:
    sway = 0.
    var c := BARK.lerp(Color(.34,.134,.024),rng.randf())
    if kind == "twig":
        var knee := Vector3(.12,.029,.047)
        stalk(Vector3.ZERO,knee,.012,BARK)
        stalk(knee,Vector3(.31,.014,.025),.008,BARK)
        stalk(knee,Vector3(.21,.011,.135),.006,c)
    elif kind == "needle":
        for i in 9:
            var p := direction(i*GOLDEN)*rng.randf_range(.016,.115)
            var d := direction(rng.randf()*TAU)
            tri(p,p+d.cross(UP)*.0038,p+d*.083+UP*.009,c*.73,c,c*1.54)
    else:
        var a := Vector3.ZERO
        var w := Vector3.FORWARD*.002
        for i in 7:
            var t := float(i+1)/7.
            var b := Vector3(.128*t,.014*sin(PI*t),.018*t*t)
            var span := Vector3.FORWARD*(.002+sin(PI*t)*(.025 if i%2 else .015))
            strip(a,b,w,span,c*(.61+.47*t),c*(.69+.47*t))
            a = b
            w = span
