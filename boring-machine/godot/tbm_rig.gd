class_name TBMRig
extends Node3D
## Drives every articulated node of a TBM GLB from the joint metadata stored in its glTF extras.
##
## Values are degrees (revolute, continuous) or metres (prismatic), relative to the rest pose (0).
## Axes are in the node's own rest space: +X vehicle-left, +Y up, +Z forward (digging direction).
## Nothing here is specific to one model: any node with a "joint" extra becomes a joint.

signal limit_reached(joint_name: StringName, at_max: bool)
signal target_reached(joint_name: StringName)
signal model_loaded

enum Kind { CONTINUOUS, REVOLUTE, PRISMATIC }

const LIMIT_EPS: float = 1e-6
const BELT_SHADER: Shader = preload("res://shaders/belt.gdshader")
const MUCK_SHADER: Shader = preload("res://shaders/muck.gdshader")
const DIRT_SHADER: Shader = preload("res://shaders/dirt.gdshader")


class Joint:
	var name: StringName
	var node: Node3D
	var kind: Kind
	var axis: Vector3
	var lo: float = -INF
	var hi: float = INF
	var role: String = ""
	var speed: float = 0.0            ## suggested max rate, 0 = unlimited
	var mimic: StringName = &""
	var ratio: float = 1.0
	var offset: float = 0.0
	var rest: Transform3D
	var extras: Dictionary
	var followers: Array[Joint] = []  ## joints that mimic this one
	var value: float = 0.0
	var target: float = 0.0
	var velocity: float = 0.0
	var moving: bool = false          ## travelling to target
	var driven: bool = false          ## constant velocity
	var side: int = 0                 ## -1 at min, +1 at max, 0 between


class Aim:
	var name: StringName
	var node: Node3D
	var target: Node3D
	var rest: Transform3D
	var rest_dir: Vector3
	var depth: int = 0


class Belt:
	var material: ShaderMaterial
	var sense: float = 1.0            ## +1 when UV v decreases rearward along the top run


## Imported GLB scene to instance. Leave empty to adopt a model that is already a child, or to use model_path.
@export var model: PackedScene
## GLB to load when `model` is empty. res:// files use the import cache; any other path is parsed at run time.
@export_file("*.glb") var model_path: String = ""
## Multiplies every joint's speed limit. Real rates are slow, so demos run faster than 1.
@export var speed_scale: float = 1.0
## Clay coating, see set_dirt().
var dirt: float = 0.0
var _dirt_material: ShaderMaterial
## Joint whose travel scrolls the belt material.
@export var belt_joint: StringName = &"Belt_G01_drive"

var model_root: Node3D
var problems: PackedStringArray = []  ## metadata faults found while loading

var _joints: Dictionary[StringName, Joint] = {}
var _aims: Array[Aim] = []
var _nested_aims: bool = false
var _belts: Array[Belt] = []
var _nodes: Dictionary[StringName, Node3D] = {}
var _markers: Dictionary[StringName, Node3D] = {}


func _init() -> void:
	process_priority = 100  # after controllers, so rams see this frame's pose


func _ready() -> void:
	if model_root == null:
		if model != null:
			adopt(model.instantiate() as Node3D)
		elif model_path != "":
			load_model(model_path)
		elif get_child_count() > 0 and get_child(0) is Node3D:
			adopt(get_child(0) as Node3D)


func _process(delta: float) -> void:
	step(delta)


## Load a GLB (imported resource or any file on disk). Returns false when it cannot be read.
func load_model(path: String) -> bool:
	var root: Node3D = load_glb(path)
	if root == null:
		push_error("TBMRig: cannot load %s" % path)
		return false
	adopt(root)
	return true


## Read a GLB as a node tree, through the import cache when there is one.
static func load_glb(path: String) -> Node3D:
	if path.begins_with("res://") and ResourceLoader.exists(path) and _is_imported(path):
		var packed: PackedScene = load(path) as PackedScene
		if packed != null:
			return packed.instantiate() as Node3D
	if not FileAccess.file_exists(path):
		return null
	var doc: GLTFDocument = GLTFDocument.new()
	var state: GLTFState = GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return null
	return doc.generate_scene(state) as Node3D


static func _is_imported(path: String) -> bool:
	var cfg: ConfigFile = ConfigFile.new()
	if cfg.load(path + ".import") != OK:
		return true  # exported project: the .import file is remapped away
	return FileAccess.file_exists(str(cfg.get_value("remap", "path", "")))


## Take over a node tree in its rest pose and index its joints, rams, markers and belts.
func adopt(root: Node3D) -> void:
	if model_root != null and model_root != root:
		model_root.queue_free()
	model_root = root
	if root.get_parent() == null:
		add_child(root)
	_joints.clear()
	_aims.clear()
	_belts.clear()
	_nodes.clear()
	_markers.clear()
	problems.clear()
	var aim_targets: Dictionary[Aim, String] = {}
	_walk(root, 0, aim_targets)
	for a: Aim in aim_targets:
		a.target = _nodes.get(StringName(aim_targets[a])) as Node3D
		if a.target == null:
			problems.append("%s: aim target %s does not exist" % [a.name, aim_targets[a]])
		else:
			_aims.append(a)
	_aims.sort_custom(func(p: Aim, q: Aim) -> bool: return p.depth < q.depth)
	_nested_aims = _find_nested_aims()
	_link_mimics()
	for j: Joint in _joints.values():
		if j.mimic == &"":
			_apply(j)
	if is_inside_tree():
		solve_aims()
	for p: String in problems:
		push_warning("TBMRig: " + p)
	model_loaded.emit()


# ---- joint API ----------------------------------------------------------------------------------------------

## Pose a joint now, clamped to its limits. Joints that mimic it follow. Returns the value actually set.
func set_joint(joint_name: StringName, value: float) -> float:
	var j: Joint = _user_joint(joint_name)
	if j == null:
		return 0.0
	j.moving = false
	j.driven = false
	_set_value(j, value)
	return j.value


## Travel to a value at no more than the joint's own speed. target_reached fires on arrival.
func move_to(joint_name: StringName, value: float) -> void:
	var j: Joint = _user_joint(joint_name)
	if j == null:
		return
	j.driven = false
	j.target = clampf(value, j.lo, j.hi)
	j.moving = true


## Run at a constant rate (deg/s or m/s, held under the joint's speed) until a limit or drive(name, 0).
func drive(joint_name: StringName, velocity: float) -> void:
	var j: Joint = _user_joint(joint_name)
	if j == null:
		return
	j.moving = false
	j.velocity = velocity
	j.driven = velocity != 0.0


func get_joint(joint_name: StringName) -> float:
	var j: Joint = _joints.get(joint_name)
	return j.value if j != null else 0.0


func has_joint(joint_name: StringName) -> bool:
	return _joints.has(joint_name)


func is_moving(joint_name: StringName) -> bool:
	var j: Joint = _joints.get(joint_name)
	return j != null and (j.moving or j.driven)


## All joints (no aim nodes), optionally of one role, in model order.
func joint_names(role: String = "") -> Array[StringName]:
	var out: Array[StringName] = []
	for j: Joint in _joints.values():
		if role == "" or j.role == role:
			out.append(j.name)
	return out


## name, kind, axis, min, max, role, speed, mimic, ratio, offset, value, node, extras. Empty if unknown.
func joint_info(joint_name: StringName) -> Dictionary:
	var j: Joint = _joints.get(joint_name)
	if j == null:
		return {}
	return {
		"name": j.name, "kind": ["continuous", "revolute", "prismatic"][j.kind], "axis": j.axis,
		"min": j.lo, "max": j.hi, "role": j.role, "speed": j.speed, "mimic": j.mimic, "ratio": j.ratio,
		"offset": j.offset, "value": j.value, "node": j.node, "extras": j.extras,
	}


## Return every user joint to 0, instantly or at joint speed.
func reset_pose(instant: bool = true) -> void:
	for j: Joint in _joints.values():
		if j.mimic != &"":
			continue
		if instant:
			set_joint(j.name, 0.0)
		elif j.kind == Kind.CONTINUOUS:
			drive(j.name, 0.0)
		else:
			move_to(j.name, 0.0)


## Apply {joint: value}; unknown names are skipped.
func set_pose(pose: Dictionary, instant: bool = true) -> void:
	for k: Variant in pose:
		var n: StringName = StringName(str(k))
		if not has_joint(n):
			continue
		if instant:
			set_joint(n, float(pose[k]))
		else:
			move_to(n, float(pose[k]))


# ---- nodes --------------------------------------------------------------------------------------------------

func find_part(node_name: StringName) -> Node3D:
	return _nodes.get(node_name)


func marker(marker_name: StringName) -> Node3D:
	return _markers.get(marker_name)


func marker_names() -> Array[StringName]:
	return _markers.keys()


## Ram and bellows ends, as [{name, node, target, rest_dir}].
func aim_infos() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for a: Aim in _aims:
		out.append({"name": a.name, "node": a.node, "target": a.target, "rest_dir": a.rest_dir})
	return out


## Show or hide every node with this role ("skin" for a cutaway, "payload" for muck and segments).
func set_role_visible(role: String, shown: bool) -> void:
	for n: Node3D in _nodes.values():
		if str(extras_of(n).get("role", "")) == role:
			n.visible = shown


## Cake the machine in dried clay: 0 = factory clean, 1 = straight out of the ground. The head and shield get
## the most, the trailing cars progressively less. Costs one extra draw per mesh while above zero.
func set_dirt(amount: float) -> void:
	dirt = clampf(amount, 0.0, 1.0)
	if model_root == null:
		return
	if _dirt_material == null:
		_dirt_material = ShaderMaterial.new()
		_dirt_material.shader = DIRT_SHADER
	_dirt_material.set_shader_parameter(&"amount", dirt)
	for n: Node in model_root.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n as MeshInstance3D
		if String(mi.get_parent().name).begins_with("BeltMuck"):
			continue  # already muck, and its shader moves the surface
		mi.material_overlay = _dirt_material if dirt > 0.0 else null
		var back: float = (global_transform.affine_inverse() * mi.global_transform * mi.get_aabb().get_center()).z if is_inside_tree() else 0.0
		mi.set_instance_shader_parameter(&"exposure", lerpf(1.0, 0.45, smoothstep(8.0, 22.0, absf(back))))


static func extras_of(n: Node) -> Dictionary:
	var e: Variant = n.get_meta(&"extras", {})
	return e if e is Dictionary else {}


# ---- per-frame ----------------------------------------------------------------------------------------------

## Advance motion by delta seconds, then aim the rams and scroll the belts. Called from _process.
func step(delta: float) -> void:
	for j: Joint in _joints.values():
		var cap: float = j.speed * speed_scale if j.speed > 0.0 else INF
		if j.moving:
			var v: float = j.target if cap == INF else move_toward(j.value, j.target, cap * delta)
			_set_value(j, v)
			if is_equal_approx(j.value, j.target):
				j.moving = false
				target_reached.emit(j.name)
		elif j.driven:
			_set_value(j, j.value + clampf(j.velocity, -cap, cap) * delta)
			if j.side != 0 and j.side == int(signf(j.velocity)):
				j.driven = false
	solve_aims()
	_scroll_belts()


## Point both ends of every ram (any node with joint="aim") at each other.
func solve_aims() -> void:
	for _pass: int in (3 if _nested_aims else 1):
		for a: Aim in _aims:
			var frame: Transform3D = (a.node.get_parent() as Node3D).global_transform * a.rest
			var d: Vector3 = frame.basis.inverse() * (a.target.global_position - frame.origin)
			if d.length_squared() > 1e-10:
				a.node.transform = a.rest * Transform3D(Basis(_arc(a.rest_dir, d.normalized())), Vector3.ZERO)


## Numeric inverse kinematics: move `joints` (instantly, inside their limits) so `tip` reaches a world point.
## Returns the remaining distance in metres. Damped least squares, so unreachable points give the closest pose.
func solve_reach(joints: Array[StringName], tip: Node3D, world_point: Vector3, iterations: int = 60) -> float:
	var js: Array[Joint] = []
	for n: StringName in joints:
		if has_joint(n) and _joints[n].mimic == &"":
			js.append(_joints[n])
	var damping: float = 1e-3
	var err: Vector3 = world_point - tip.global_position
	for _i: int in iterations:
		if err.length() < 5e-4 or js.is_empty():
			break
		var before: Array[float] = []
		var cols: Array[Vector3] = []
		var a: Basis = Basis.from_scale(Vector3.ONE * damping)
		for j: Joint in js:
			before.append(j.value)
			var h: float = 1e-3 if j.kind == Kind.PRISMATIC else 0.05
			if j.value + h > j.hi:
				h = -h
			var p0: Vector3 = tip.global_position
			var v0: float = j.value
			_set_value(j, v0 + h, false)
			# Column in metres per metre, or per radian, so both kinds of joint are scaled alike.
			var c: Vector3 = (tip.global_position - p0) / (h if j.kind == Kind.PRISMATIC else deg_to_rad(h))
			_set_value(j, v0, false)
			if (v0 >= j.hi and c.dot(err) > 0.0) or (v0 <= j.lo and c.dot(err) < 0.0):
				c = Vector3.ZERO
			cols.append(c)
			a.x += c * c.x
			a.y += c * c.y
			a.z += c * c.z
		var w: Vector3 = a.inverse() * err
		for k: int in js.size():
			var dq: float = cols[k].dot(w)
			if js[k].kind != Kind.PRISMATIC:
				dq = clampf(rad_to_deg(dq), -20.0, 20.0)
			_set_value(js[k], js[k].value + dq, false)
		var now: Vector3 = world_point - tip.global_position
		if now.length() > err.length() + 1e-7:
			for k: int in js.size():
				_set_value(js[k], before[k], false)
			damping *= 10.0
			if damping > 1e3:
				break
		else:
			damping = maxf(damping * 0.3, 1e-6)
			err = now
	return err.length()


## Like solve_reach, but leaves the machine as it was. Returns {"pose": {joint: value}, "error": metres}.
func plan_reach(joints: Array[StringName], tip: Node3D, world_point: Vector3) -> Dictionary:
	var before: Dictionary[StringName, float] = {}
	for n: StringName in joints:
		if has_joint(n) and _joints[n].mimic == &"":
			before[n] = _joints[n].value
	var error: float = solve_reach(joints, tip, world_point)
	var pose: Dictionary[StringName, float] = {}
	for n: StringName in before:
		pose[n] = _joints[n].value
		_set_value(_joints[n], before[n], false)
	return {"pose": pose, "error": error}


## Metres the belt has run rearward.
func belt_travel() -> float:
	var j: Joint = _joints.get(belt_joint)
	return j.value * float(j.extras.get("belt_m_per_deg", 0.00112)) if j != null else 0.0


# ---- internals ----------------------------------------------------------------------------------------------

func _user_joint(joint_name: StringName) -> Joint:
	var j: Joint = _joints.get(joint_name)
	if j == null:
		push_warning("TBMRig: no joint %s" % joint_name)
	elif j.mimic != &"":
		push_warning("TBMRig: %s follows %s and cannot be driven" % [joint_name, j.mimic])
		return null
	return j


func _set_value(j: Joint, value: float, notify: bool = true) -> void:
	j.value = clampf(value, j.lo, j.hi)
	var side: int = 1 if j.value >= j.hi - LIMIT_EPS else (-1 if j.value <= j.lo + LIMIT_EPS else 0)
	if notify:
		if side != 0 and side != j.side:
			limit_reached.emit(j.name, side > 0)
		j.side = side
	_apply(j)


func _apply(j: Joint) -> void:
	match j.kind:
		Kind.PRISMATIC:
			j.node.transform = j.rest.translated_local(j.axis * j.value)
		_:
			var a: float = deg_to_rad(fmod(j.value, 360.0))
			j.node.transform = j.rest * Transform3D(Basis(j.axis, a), Vector3.ZERO)
	for f: Joint in j.followers:
		f.value = clampf(j.value * f.ratio + f.offset, f.lo, f.hi)
		_apply(f)


static func _arc(from: Vector3, to: Vector3) -> Quaternion:
	if from.dot(to) < -0.999999:
		var side: Vector3 = from.cross(Vector3.UP if absf(from.y) < 0.9 else Vector3.RIGHT).normalized()
		return Quaternion(side, PI)
	return Quaternion(from, to)


static func _vec(v: Variant) -> Vector3:
	var a: Array = v if v is Array else []
	return Vector3(float(a[0]), float(a[1]), float(a[2])) if a.size() == 3 else Vector3.ZERO


func _walk(n: Node, depth: int, aim_targets: Dictionary[Aim, String]) -> void:
	if n is Node3D:
		var n3: Node3D = n as Node3D
		var e: Dictionary = extras_of(n)
		if _nodes.has(n.name):
			problems.append("%s: node name used twice" % n.name)
		_nodes[n.name] = n3
		if e.has("marker"):
			_markers[n.name] = n3
		if e.has("joint"):
			_read_joint(n3, e, depth, aim_targets)
		if n is MeshInstance3D:
			_read_belts(n as MeshInstance3D)
	for c: Node in n.get_children():
		_walk(c, depth + 1, aim_targets)


func _read_joint(n: Node3D, e: Dictionary, depth: int, aim_targets: Dictionary[Aim, String]) -> void:
	var kind: String = str(e["joint"])
	if kind == "aim":
		var a: Aim = Aim.new()
		a.name = n.name
		a.node = n
		a.rest = n.transform
		a.rest_dir = _vec(e.get("rest_dir")).normalized()
		a.depth = depth
		if a.rest_dir == Vector3.ZERO:
			problems.append("%s: bad rest_dir" % n.name)
			return
		aim_targets[a] = str(e.get("target", ""))
		return
	var k: int = ["continuous", "revolute", "prismatic"].find(kind)
	var axis: Vector3 = _vec(e.get("axis")).normalized()
	if k < 0 or axis == Vector3.ZERO:
		problems.append("%s: bad joint kind or axis" % n.name)
		return
	var j: Joint = Joint.new()
	j.name = n.name
	j.node = n
	j.kind = k as Kind
	j.axis = axis
	j.rest = n.transform
	j.extras = e
	j.role = str(e.get("role", ""))
	j.speed = float(e.get("speed", 0.0))
	if j.kind != Kind.CONTINUOUS:
		j.lo = float(e.get("min", 0.0))
		j.hi = float(e.get("max", 0.0))
	if e.has("mimic"):
		j.mimic = StringName(str(e["mimic"]))
		j.ratio = float(e.get("ratio", 1.0))
		j.offset = float(e.get("offset", 0.0))
	j.side = 1 if j.hi <= LIMIT_EPS else (-1 if j.lo >= -LIMIT_EPS else 0)
	_joints[j.name] = j


func _link_mimics() -> void:
	for j: Joint in _joints.values():
		if j.mimic == &"":
			continue
		var seen: Dictionary[StringName, bool] = {j.name: true}
		var at: Joint = j
		var fault: String = ""
		while at.mimic != &"":
			var up: Joint = _joints.get(at.mimic)
			if up == null:
				fault = "mimics missing joint %s" % at.mimic
				break
			if seen.has(up.name):
				fault = "mimic chain loops through %s" % up.name
				break
			seen[up.name] = true
			at = up
		if fault != "":
			problems.append("%s: %s; treated as independent" % [j.name, fault])
			j.mimic = &""
	for j: Joint in _joints.values():
		if j.mimic != &"":
			_joints[j.mimic].followers.append(j)


func _find_nested_aims() -> bool:
	var ends: Dictionary[Node, bool] = {}
	for a: Aim in _aims:
		ends[a.node] = true
	for a: Aim in _aims:
		for start: Node in [a.node, a.target]:
			var p: Node = start.get_parent()
			while p != null and p != self:
				if ends.has(p):
					return true
				p = p.get_parent()
	return false


func _read_belts(mi: MeshInstance3D) -> void:
	if mi.mesh == null:
		return
	for s: int in mi.mesh.get_surface_count():
		var m: Material = mi.mesh.surface_get_material(s)
		if m != null and m.resource_name == "muck" and String(mi.get_parent().name).begins_with("BeltMuck"):
			var spoil: Belt = Belt.new()  # muck riding the belt runs with it
			spoil.material = ShaderMaterial.new()
			spoil.material.shader = MUCK_SHADER
			mi.set_surface_override_material(s, spoil.material)
			_belts.append(spoil)
		if m == null or m.resource_name != "belt":
			continue
		var b: Belt = Belt.new()
		b.sense = _belt_sense(mi.mesh, s)
		b.material = ShaderMaterial.new()
		b.material.shader = BELT_SHADER
		mi.set_surface_override_material(s, b.material)
		_belts.append(b)


## Which way UV v runs along the carrying (upward-facing) side: +1 when it falls toward the rear.
static func _belt_sense(mesh: Mesh, surface: int) -> float:
	var arr: Array = mesh.surface_get_arrays(surface)
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	if arr[Mesh.ARRAY_TEX_UV] == null or arr[Mesh.ARRAY_INDEX] == null:
		return 1.0
	var uv: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]
	var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	# The return run also has an upward face, so only the highest one in each half-metre counts.
	var top: Dictionary[int, float] = {}
	var tris: Array[int] = []
	for t: int in range(0, idx.size() - 2, 3):
		if nrm[idx[t]].y > 0.5:
			tris.append(t)
			for k: int in 3:
				var at: Vector3 = v[idx[t + k]]
				var bin: int = floori(at.z * 2.0)
				top[bin] = maxf(top.get(bin, -INF), at.y)
	var score: float = 0.0
	for t: int in tris:
		var a: Vector3 = v[idx[t]]
		if a.y < top[floori(a.z * 2.0)] - 0.12:
			continue
		for e: int in 3:
			var p: int = idx[t + e]
			var q: int = idx[t + (e + 1) % 3]
			score += (uv[q].y - uv[p].y) * (v[q].z - v[p].z)
	return -1.0 if score < 0.0 else 1.0


func _scroll_belts() -> void:
	if _belts.is_empty() or not _joints.has(belt_joint):
		return
	var d: float = belt_travel()
	for b: Belt in _belts:
		b.material.set_shader_parameter(&"travel", fposmod(d * b.sense, 64.0))
