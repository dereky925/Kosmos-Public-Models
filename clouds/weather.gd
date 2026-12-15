extends RefCounted
# Each row controls vertical extent, horizontal drift, density and lighting.
const NAMES = ["Fair cumulus","Cirrus","Altocumulus","Stratocumulus","Low stratus","Towering cumulus","Lenticular","Rain front","Broken cumulus","Cumulonimbus","Shelf cloud","Mammatus"]
const BASE = [1100.,8400.,4200.,1200.,480.,1050.,3100.,700.,1250.,1300.,1150.,2400.]
const DEPTH = [1250.,600.,530.,620.,320.,4800.,1600.,1800.,1450.,9500.,9600.,8400.]
const WIND = [Vector2(17,3),Vector2(42,9),Vector2(24,-8),Vector2(15,6),Vector2(10,0),Vector2(8,-2),Vector2(20,2),Vector2(25,8),Vector2(-11,3),Vector2(9,2),Vector2(15,6),Vector2(8,1)]
const COVER = [.54,.49,.54,.65,.78,.56,.54,.76,.40,.55,.55,.55]
const OFFSETS = [Vector2(4.35,0),Vector2(1,2),Vector2(1,0),Vector2(2,2),Vector2(0,5),Vector2(0,0),Vector2(0,0),Vector2(-1,0),Vector2(2,1),Vector2.ZERO,Vector2.ZERO,Vector2.ZERO]
const SUN = [1.,1.,.9,.55,.15,.84,1.,.11,1.,.65,.25,.39]
const EXTINCTION = [13.,1.,7.,11.,15.,7.,11.,9.,12.,3.8,4.4,4.]
const VEIL = [.08,1.,.17,.08,0.,.12,.20,.03,.63,.14,.12,.1]
const FOG = [.002,.0018,.002,.0027,.009,.0026,.0018,.006,.002,.0023,.004,.003]

static func apply(mat: ShaderMaterial, kind: int, variation := 0, amount := 0.0):
    var shift := Vector2(3.31,2.17)*variation
    if kind in [5,6,7,9,10,11]:
        shift=Vector2(sin(variation*1.7)*1.8,sin(variation*2.35)*.7)
    mat.set_shader_parameter("formation",kind)
    mat.set_shader_parameter("base_m",BASE[kind])
    mat.set_shader_parameter("depth_m",DEPTH[kind])
    mat.set_shader_parameter("wind_mps",WIND[kind])
    mat.set_shader_parameter("cover",clampf(COVER[kind]+amount,0.,1.))
    mat.set_shader_parameter("offset_km",OFFSETS[kind]+shift)
    mat.set_shader_parameter("extinction",EXTINCTION[kind])
    mat.set_shader_parameter("veil",VEIL[kind])
    mat.set_shader_parameter("pattern",float(variation))
    mat.set_shader_parameter("steps",[40,16,32,36,24,56,48,44,36,68,68,72][kind])
