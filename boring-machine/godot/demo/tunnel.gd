class_name LinedTunnel
extends Path3D
## A curved bored tunnel: concrete rings (one MultiMesh per segment slot) up to the machine, bare ground beyond.

const RING_W: float = 1.524
const BORE_R: float = 2.17
const KEEP: Array[String] = ["concrete", "rubber", "carbide", "grey_light"]  ## materials worth drawing 800 times

var _lining: Array[MultiMeshInstance3D] = []
var _materials: Array[ShaderMaterial] = []
var _bore: ShaderMaterial = ShaderMaterial.new()
var _face: MeshInstance3D = MeshInstance3D.new()


func _init() -> void:
	curve = alignment(260.0)


## Straight, then an eased left curve that also dips and levels out.
static func alignment(length: float, radius: float = 210.0) -> Curve3D:
	var c: Curve3D = Curve3D.new()
	c.bake_interval = 0.1
	var step: float = 5.0
	var heading: float = 0.0
	var p: Vector3 = Vector3.ZERO
	for i: int in int(length / step) + 1:
		var s: float = i * step
		var grade: float = -0.035 * smoothstep(20.0, 70.0, s) * smoothstep(230.0, 170.0, s)
		var d: Vector3 = Vector3(sin(heading), grade, cos(heading)).normalized()
		c.add_point(p, -d * step / 3.0, d * step / 3.0)
		var bend: float = step / radius * smoothstep(15.0, 60.0, s)
		p += Vector3(sin(heading + bend / 2.0), grade, cos(heading + bend / 2.0)).normalized() * step
		heading += bend
	return c


func build(segments: LiningSegments) -> void:
	var rings: int = floori(curve.get_baked_length() / RING_W)
	for slot: int in 6:
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _shaded(segments.slots[slot]["mesh"])
		mm.instance_count = rings
		for r: int in rings:
			var turn: Basis = Basis(Vector3.BACK, TBMController.slot_angle(slot, r))
			var frame: Transform3D = ring_frame((r + 0.5) * RING_W) * Transform3D(turn, Vector3.ZERO)
			mm.set_instance_transform(r, frame * (segments.slots[slot]["place"] as Transform3D))
			var out: Vector3 = frame.basis * Vector3.DOWN
			mm.set_instance_custom_data(r, Color(out.x, out.y, out.z))
		mm.visible_instance_count = 0
		var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
		node.multimesh = mm
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.custom_aabb = AABB(Vector3(-20, -40, -20), Vector3(320, 60, 320))
		add_child(node)
		_lining.append(node)
	_build_bore()


## Frame on the tunnel axis: +Z along the drive, +Y up.
func ring_frame(chainage: float) -> Transform3D:
	var z: Vector3 = (curve.sample_baked(chainage + 0.2, true) - curve.sample_baked(chainage - 0.2, true)).normalized()
	var x: Vector3 = Vector3.UP.cross(z).normalized()
	return Transform3D(Basis(x, z.cross(x), z), curve.sample_baked(chainage, true))


func show_progress(rings: int, face: float, camera: Vector3) -> void:
	for n: MultiMeshInstance3D in _lining:
		n.multimesh.visible_instance_count = clampi(rings, 0, n.multimesh.instance_count)
	_bore.set_shader_parameter(&"face_at", face + 0.05)
	# The disc's visible side (+Y) turns to face the machine.
	_face.transform = ring_frame(minf(face + 0.05, curve.get_baked_length() - 0.3)) * Transform3D(Basis(Vector3.RIGHT, -PI / 2.0), Vector3.ZERO)
	var local: Vector3 = to_local(camera)
	var outside: bool = local.distance_to(curve.get_closest_point(local)) > 2.0
	for m: ShaderMaterial in _materials:
		m.set_shader_parameter(&"camera_at", camera)
		m.set_shader_parameter(&"open_near_side", outside)


func _shaded(source: Mesh) -> Mesh:
	var out: ArrayMesh = ArrayMesh.new()
	for s: int in source.get_surface_count():
		var base: BaseMaterial3D = source.surface_get_material(s) as BaseMaterial3D
		if base == null or not base.resource_name in KEEP:
			continue
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, source.surface_get_arrays(s))
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = preload("res://shaders/lining.gdshader")
		m.set_shader_parameter(&"albedo", base.albedo_color)
		m.set_shader_parameter(&"roughness", base.roughness)
		m.set_shader_parameter(&"metallic", base.metallic)
		if base.albedo_texture != null:
			m.set_shader_parameter(&"albedo_map", base.albedo_texture)
		if base.roughness_texture != null:
			m.set_shader_parameter(&"roughness_map", base.roughness_texture)
		if base.normal_enabled and base.normal_texture != null:
			m.set_shader_parameter(&"normal_map", base.normal_texture)
			m.set_shader_parameter(&"normal_depth", base.normal_scale)
		out.surface_set_material(out.get_surface_count() - 1, m)
		_materials.append(m)
	return out


func _build_bore() -> void:
	_bore.shader = preload("res://shaders/bore.gdshader")
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sides: int = 48
	var step: float = 1.0
	var n: int = int(curve.get_baked_length() / step)
	for i: int in n + 1:
		var f: Transform3D = ring_frame(clampf(i * step, 0.3, curve.get_baked_length() - 0.3))
		for k: int in sides + 1:
			var a: float = TAU * k / sides
			var out: Vector3 = f.basis * Vector3(cos(a), sin(a), 0)
			st.set_normal(-out)
			st.set_uv(Vector2(float(k) / sides, i * step))
			st.add_vertex(f.origin + out * BORE_R)
	for i: int in n:
		for k: int in sides:
			var a: int = i * (sides + 1) + k
			var b: int = a + sides + 1
			for v: int in [a, a + 1, b, a + 1, b + 1, b]:
				st.add_index(v)
	st.set_material(_bore)
	var tube: MeshInstance3D = MeshInstance3D.new()
	tube.mesh = st.commit()
	tube.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(tube)
	var disc: CylinderMesh = CylinderMesh.new()  # the uncut ground; seen from ahead it is culled with the near wall
	disc.top_radius = 0.0
	disc.bottom_radius = BORE_R
	disc.height = 0.001
	disc.cap_top = false
	disc.cap_bottom = false
	disc.radial_segments = 48
	var soil: StandardMaterial3D = StandardMaterial3D.new()
	soil.albedo_color = Color(0.42, 0.33, 0.25)
	soil.roughness = 1.0
	disc.material = soil
	_face.mesh = disc
	_face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_face)
