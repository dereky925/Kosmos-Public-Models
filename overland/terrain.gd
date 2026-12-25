class_name DemoTerrain
extends StaticBody3D
## Procedural test ground. A finely meshed course runs along +Z from the origin (staggered bumps,
## washboard, table-top ramp); rolling hills surround it. height() is the single source of shape.

const COURSE := Rect2(-12, -20, 24, 130)   # x, z, width, length
const HALF := 120.0

const SHADER := "
shader_type spatial;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float line(vec2 p, float w) {
	vec2 d = abs(fract(p - 0.5) - 0.5);
	vec2 f = fwidth(p);
	vec2 a = (1.0 - smoothstep(vec2(w), vec2(w) + f, d)) * clamp(0.5 / max(f, 1e-4) * w * 8.0, 0.0, 1.0);
	return max(a.x, a.y);
}
void fragment() {
	vec3 c = mix(vec3(0.085, 0.066, 0.042), vec3(0.19, 0.15, 0.095), clamp(world.y * 0.9 + 0.35, 0.0, 1.0));
	c = mix(c, vec3(0.03, 0.025, 0.02), 0.45 * line(world.xz, 0.012));
	c = mix(c, vec3(0.45, 0.38, 0.26), 0.5 * line(world.xz / 10.0, 0.004));
	ALBEDO = c;
	ROUGHNESS = 0.95;
}"


static func height(x: float, z: float) -> float:
	var h := 0.0
	# Bumps under alternate wheel tracks, 3 m apart.
	for i in 7:
		var bz := z - (16.0 + 3.0 * i)
		var bx := x - (0.75 if i % 2 == 0 else -0.75)
		h += 0.13 * exp(-bz * bz / 0.18) * exp(-pow(bx / 0.62, 4.0))
	# Washboard across the whole lane.
	var lane := 1.0 - smoothstep(3.0, 4.5, absf(x))
	h += 0.045 * lane * smoothstep(42.0, 45.0, z) * (1.0 - smoothstep(57.0, 60.0, z)) * (1.0 - cos(z * TAU / 1.8))
	# Table-top: 1.2 m rise over 7 m, 6 m flat, same descent.
	h += 1.2 * lane * smoothstep(70.0, 77.0, z) * (1.0 - smoothstep(83.0, 90.0, z))
	# Hills start outside the course, leaving a flat verge.
	var c := COURSE.get_center()
	var out := maxf(absf(x - c.x) - COURSE.size.x / 2.0, absf(z - c.y) - COURSE.size.y / 2.0)
	if out > 4.0:
		h += smoothstep(4.0, 24.0, out) * (1.1 + sin(x * 0.16) * 0.7 + sin(z * 0.13 + 1.0) * 0.6 + sin((x + z) * 0.31) * 0.12)
	return h


func _init() -> void:
	name = "Terrain"
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = SHADER
	_patch(COURSE, 0.25, false, mat)
	_patch(Rect2(-HALF, -HALF, 2 * HALF, 2 * HALF), 1.0, true, mat)


func _patch(area: Rect2, step: float, skip_course: bool, mat: Material) -> void:
	var nx := int(area.size.x / step) + 1
	var nz := int(area.size.y / step) + 1
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	for j in nz:
		for i in nx:
			var x := area.position.x + i * step
			var z := area.position.y + j * step
			verts.append(Vector3(x, height(x, z), z))
			normals.append(Vector3(height(x - 0.05, z) - height(x + 0.05, z), 0.1,
				height(x, z - 0.05) - height(x, z + 0.05)).normalized())
	var index := PackedInt32Array()
	var faces := PackedVector3Array()
	for j in nz - 1:
		for i in nx - 1:
			var a := j * nx + i
			if skip_course and COURSE.has_point(Vector2(verts[a].x + step / 2, verts[a].z + step / 2)):
				continue
			for k in [a, a + 1, a + nx, a + 1, a + nx + 1, a + nx]:
				index.append(k)
				faces.append(verts[k])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, mat)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	add_child(mi)
	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(faces)
	var cs := CollisionShape3D.new()
	cs.shape = shape
	add_child(cs)
