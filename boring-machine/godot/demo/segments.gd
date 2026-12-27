class_name LiningSegments
extends RefCounted
## Lining segments taken from ring.glb (or a plain concrete arc when that file is missing).
## Every mesh is offered in one frame: tunnel axis = local Z, mid-width at z = 0, segment centred on the invert.

const IR: float = 1.83
const OR: float = 2.03
const WIDTH: float = 1.524

## Per slot 0..5: {"mesh": Mesh, "place": Transform3D from mesh space to the common frame}
var slots: Array[Dictionary] = []


func _init(path: String = "res://assets/ring.glb") -> void:
	var root: Node3D = TBMRig.load_glb(path) if FileAccess.file_exists(path) or ResourceLoader.exists(path) else null
	if root != null:
		for n: Node in root.find_children("Segment_*", "Node3D", true, false):
			var e: Dictionary = TBMRig.extras_of(n)
			if not e.has("angle_deg"):
				continue
			for c: Node in n.get_children():
				if c is MeshInstance3D:
					var turn: Basis = Basis(Vector3.BACK, -deg_to_rad(float(e["angle_deg"])))
					var centred: Vector3 = (n as Node3D).position + (c as Node3D).position + Vector3(0, 0, WIDTH / 2.0)
					slots.append({"mesh": (c as MeshInstance3D).mesh, "place": Transform3D(turn, turn * centred)})
		root.free()
	if slots.size() != 6:
		slots.clear()
		var plain: Mesh = _plain_arc()
		for i: int in 6:
			slots.append({"mesh": plain, "place": Transform3D.IDENTITY})


func make(slot: int) -> Node3D:
	var holder: Node3D = Node3D.new()
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = slots[slot]["mesh"]
	mi.transform = slots[slot]["place"]
	holder.add_child(mi)
	return holder


static func _plain_arc() -> Mesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n: int = 14
	var ring: Array[Vector2] = [Vector2(IR, -0.755), Vector2(OR, -0.755), Vector2(OR, 0.755), Vector2(IR, 0.755)]
	var at: Callable = func(i: int, k: int) -> Vector3:
		var a: float = deg_to_rad(-29.8 + 59.6 * i / n) - PI / 2.0
		return Vector3(cos(a) * ring[k].x, sin(a) * ring[k].x, ring[k].y)
	var quad: Callable = func(a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
		st.set_normal((c - a).cross(b - a).normalized())
		for v: Vector3 in [a, b, c, a, c, d]:
			st.add_vertex(v)
	for i: int in n:
		for k: int in 4:
			quad.call(at.call(i, k), at.call(i + 1, k), at.call(i + 1, (k + 1) % 4), at.call(i, (k + 1) % 4))
	quad.call(at.call(0, 0), at.call(0, 1), at.call(0, 2), at.call(0, 3))
	quad.call(at.call(n, 3), at.call(n, 2), at.call(n, 1), at.call(n, 0))
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.resource_name = "concrete"
	m.albedo_color = Color(0.73, 0.72, 0.70)
	m.roughness = 0.85
	st.set_material(m)
	return st.commit()
