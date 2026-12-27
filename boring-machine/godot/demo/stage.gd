class_name Stage
extends Node3D
## Hangar floor, stands and lights for a white machine; switches to a dark setting for the tunnel.

const FLOOR_Y: float = -2.55
const BACKDROP: Color = Color(0.45, 0.48, 0.52)

var environment: Environment = Environment.new()
var stands: Node3D = Node3D.new()     ## saddles and invert track under the machine
var _floor: MeshInstance3D = MeshInstance3D.new()
var _key: DirectionalLight3D = DirectionalLight3D.new()
var _fill: DirectionalLight3D = DirectionalLight3D.new()
var _sky_material: ShaderMaterial = ShaderMaterial.new()


func _init() -> void:
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = environment
	add_child(we)
	_sky_material.shader = preload("res://shaders/softbox_sky.gdshader")
	var sky: Sky = Sky.new()
	sky.sky_material = _sky_material
	environment.sky = sky
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = BACKDROP
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	environment.tonemap_white = 6.0
	environment.ssao_enabled = true
	environment.ssao_radius = 0.6
	environment.ssao_intensity = 2.2
	environment.glow_enabled = true
	environment.glow_intensity = 0.35
	environment.glow_hdr_threshold = 1.4
	_key.rotation_degrees = Vector3(-52, 38, 0)
	_key.light_energy = 0.95
	_key.light_color = Color(1.0, 0.975, 0.94)
	_key.shadow_enabled = true
	_key.light_angular_distance = 2.0
	_key.directional_shadow_max_distance = 90.0
	add_child(_key)
	_fill.rotation_degrees = Vector3(-25, -120, 0)
	_fill.light_energy = 0.22
	_fill.light_color = Color(0.85, 0.92, 1.0)
	add_child(_fill)
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(500, 500)
	var fm: ShaderMaterial = ShaderMaterial.new()
	fm.shader = preload("res://shaders/floor.gdshader")
	fm.set_shader_parameter(&"backdrop", BACKDROP)
	plane.material = fm
	_floor.mesh = plane
	_floor.position = Vector3(0, FLOOR_Y, -40)
	add_child(_floor)
	add_child(stands)


func set_tunnel(on: bool) -> void:
	_floor.visible = not on
	_key.light_energy = 0.55 if on else 0.95
	_fill.light_energy = 0.12 if on else 0.22
	_sky_material.set_shader_parameter(&"strength", 0.42 if on else 0.72)
	environment.background_color = Color(0.035, 0.032, 0.030) if on else BACKDROP


## Saddles under the shield and a track of invert segments under the gantries.
func build_stands(segments: LiningSegments) -> void:
	var white: StandardMaterial3D = _paint(Color(0.86, 0.87, 0.87), 0.45)
	var pad: StandardMaterial3D = _paint(Color(0.08, 0.08, 0.085), 0.8)
	for z: float in [-1.7, -5.2, -9.6]:
		stands.add_child(_saddle(z, white))
		stands.add_child(_box(Vector3(4.2, 0.03, 1.5), Vector3(0, FLOOR_Y + 0.015, z), pad))
	var count: int = 54
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = segments.slots[0]["mesh"]
	mm.instance_count = count
	for i: int in count:
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(0, 0, -12.4 - i * 1.53)) * (segments.slots[0]["place"] as Transform3D))
	var track: MultiMeshInstance3D = MultiMeshInstance3D.new()
	track.multimesh = mm
	stands.add_child(track)
	var concrete: StandardMaterial3D = _paint(Color(0.55, 0.54, 0.52), 0.9)
	for s: float in [-1.0, 1.0]:
		stands.add_child(_box(Vector3(0.3, 0.70, count * 1.53), Vector3(s * 0.72, FLOOR_Y + 0.31, -12.4 - (count - 1) * 0.765), concrete))


## Two cheeks cut to the shield radius on a base plate, extruded along Z.
func _saddle(z: float, m: Material) -> MeshInstance3D:
	var pts: PackedVector2Array = []
	for i: int in 25:
		var a: float = deg_to_rad(-128.0 + 76.0 * i / 24.0)
		pts.append(Vector2(cos(a), sin(a)) * 2.112)
	pts.append(Vector2(1.75, FLOOR_Y + 0.12))
	pts.append(Vector2(1.95, FLOOR_Y + 0.03))
	pts.append(Vector2(-1.95, FLOOR_Y + 0.03))
	pts.append(Vector2(-1.75, FLOOR_Y + 0.12))
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var face: Callable = func(corners: Array[Vector3], normal: Vector3) -> void:
		st.set_normal(normal)  # Godot front faces are clockwise seen from outside
		if (corners[1] - corners[0]).cross(corners[2] - corners[0]).dot(normal) > 0.0:
			corners.reverse()
		for v: Vector3 in corners:
			st.add_vertex(v)
	var tri: PackedInt32Array = Geometry2D.triangulate_polygon(pts)
	for side: float in [-0.45, 0.45]:
		for t: int in range(0, tri.size(), 3):
			var c: Array[Vector3] = []
			for k: int in 3:
				c.append(Vector3(pts[tri[t + k]].x, pts[tri[t + k]].y, side))
			face.call(c, Vector3(0, 0, signf(side)))
	var turn: float = -1.0 if Geometry2D.is_polygon_clockwise(pts) else 1.0
	for i: int in pts.size():
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[(i + 1) % pts.size()]
		var out: Vector2 = Vector2((b - a).y, -(b - a).x).normalized() * turn
		var n: Vector3 = Vector3(out.x, out.y, 0)
		var quad: Array[Vector3] = [Vector3(a.x, a.y, -0.45), Vector3(b.x, b.y, -0.45), Vector3(b.x, b.y, 0.45), Vector3(a.x, a.y, 0.45)]
		face.call([quad[0], quad[1], quad[2]] as Array[Vector3], n)
		face.call([quad[0], quad[2], quad[3]] as Array[Vector3], n)
	st.set_material(m)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.position.z = z
	return mi


static func _paint(c: Color, rough: float) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	return m


static func _box(size: Vector3, at: Vector3, m: Material) -> MeshInstance3D:
	var b: BoxMesh = BoxMesh.new()
	b.size = size
	b.material = m
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = b
	mi.position = at
	return mi
