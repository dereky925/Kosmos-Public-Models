class_name OverlandRig
extends Node3D
## Articulates one vehicle GLB. Everything is discovered from the glTF node extras, which
## Godot exposes as a Dictionary in node.get_meta("extras"); nothing here knows a dimension.
##
## Frame: +Y up, +Z forward, +X vehicle-left, metres and radians.
## Positive means: speed forward, steer left, suspension compression.
##
##     var rig := OverlandRig.from_file("res://models/ultra.glb")
##     add_child(rig)
##     rig.speed = 5.0                          # wheels roll by themselves in _process
##     rig.steer = 0.3                          # Ackermann split across the steered wheels
##     rig.set_suspension("FL", 0.08)           # arms and shocks follow
##     rig.set_rate("Lidar_Spin", TAU)          # keep a joint moving, rad/s


class Joint:
	var name: String
	var node: Node3D
	var kind: String          # "continuous", "revolute" or "prismatic"
	var role: String
	var axis: Vector3
	var limited := false
	var lo := 0.0
	var hi := 0.0
	var extras: Dictionary
	var rest: Transform3D
	var value := 0.0
	var rate := 0.0

	func apply(v: float) -> void:
		value = clampf(v, lo, hi) if limited else v
		if kind == "continuous":
			value = wrapf(value, -PI, PI)
		if kind == "prismatic":
			node.position = rest.origin + rest.basis * axis * value
		else:
			node.transform = Transform3D(rest.basis * Basis(axis, value), rest.origin)


class Aim:
	var node: Node3D
	var target: Node3D
	var rest_dir: Vector3     # towards the target at rest, in rig space
	var rest_basis: Basis     # rest orientation in rig space


## Forward ground speed in m/s; rolls every wheel by speed / radius. Leave at 0 when something
## else (such as a physics wheel) calls set_wheel_spin().
var speed := 0.0

## Bicycle-model steer angle in radians, clamped so no wheel passes its own limit.
var steer := 0.0:
	set(v):
		steer = clampf(v, -max_steer, max_steer)
		for c in steered:
			joints["Steer_" + c].apply(wheel_steer_angle(c, steer))

var model: Node3D                  # the instantiated GLB
var root: Node3D                   # node carrying the vehicle extras (ULTRA / IBEX)
var info := {}                     # those extras: vehicle, wheelbase, track, length, ...
var joints := {}                   # name -> Joint, every articulated node
var corners: Array[String] = []    # wheel corners found, e.g. ["FL", "FR", "RL", "RR"]
var steered: Array[String] = []    # corners that have a Steer_ joint
var max_steer := 0.0
var problems: PackedStringArray = []

var _arms := {}                    # corner -> Array[Joint]
var _aims: Array[Aim] = []
var _wheelbase := 0.0


## Works for imported res:// scenes and, if there is no import, for raw .glb files anywhere.
static func load_glb(path: String) -> Node3D:
	if ResourceLoader.exists(path):
		var scene := load(path) as PackedScene
		if scene:
			return scene.instantiate() as Node3D
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return null
	return doc.generate_scene(state) as Node3D


static func from_file(path: String) -> OverlandRig:
	var scene := load_glb(path)
	if scene == null:
		return null
	var rig := OverlandRig.new()
	rig.name = path.get_file().get_basename()
	rig.setup(scene)
	return rig


func setup(scene: Node3D) -> void:
	model = scene
	add_child(model)
	_discover(model)
	if root == null:
		problems.append("no node with a 'vehicle' extra")
		root = model
	for c in corners:
		if joints.has("Steer_" + c):
			steered.append(c)
		_arms[c] = []
	for j: Joint in joints.values():
		if j.role == "arm":
			if _arms.has(j.extras.get("corner", "")):
				_arms[j.extras.corner].append(j)
			else:
				problems.append("%s: no wheel corner '%s'" % [j.name, j.extras.get("corner", "")])
	_find_aims(model)
	_measure_steering()


func _discover(n: Node) -> void:
	var e: Dictionary = n.get_meta("extras", {})
	if n is Node3D and e.has("vehicle"):
		root = n
		info = e
	if n is Node3D and e.get("joint", "") in ["continuous", "revolute", "prismatic"]:
		var j := Joint.new()
		j.name = n.name
		j.node = n
		j.kind = e.joint
		j.role = e.get("role", "")
		j.extras = e
		j.rest = n.transform
		var a: Array = e.get("axis", [])
		if a.size() == 3 and Vector3(a[0], a[1], a[2]).length() > 0.001:
			j.axis = Vector3(a[0], a[1], a[2]).normalized()
			j.limited = e.has("min") and e.has("max")
			if j.limited:
				j.lo = e.min
				j.hi = e.max
			joints[j.name] = j
			if j.role == "suspension":
				corners.append(j.name.trim_prefix("Susp_"))
		else:
			problems.append("%s: missing or zero axis" % n.name)
	for c in n.get_children():
		_discover(c)


func _find_aims(n: Node) -> void:
	var e: Dictionary = n.get_meta("extras", {})
	if n is Node3D and e.get("joint", "") == "aim":
		var t := model.find_child(str(e.get("target", "")), true, false) as Node3D
		if t == null:
			problems.append("%s: aim target '%s' not found" % [n.name, e.get("target", "")])
		else:
			var a := Aim.new()
			a.node = n
			a.target = t
			var here := pose_of(n)
			a.rest_basis = here.basis
			a.rest_dir = here.origin.direction_to(pose_of(t).origin)
			if a.rest_dir == Vector3.ZERO:
				problems.append("%s: coincides with its aim target" % n.name)
			else:
				_aims.append(a)
	for c in n.get_children():
		_find_aims(c)


func _measure_steering() -> void:
	if steered.is_empty() or steered.size() == corners.size():
		return
	var front := 0.0
	var rear := 0.0
	for c in corners:
		var z := pose_of(joints["Susp_" + c].node).origin.z
		if c in steered:
			front += z / steered.size()
		else:
			rear += z / (corners.size() - steered.size())
	_wheelbase = front - rear
	# The inner wheel turns furthest: pick the centre angle that puts it exactly on its limit.
	max_steer = PI / 2
	for c in steered:
		var j: Joint = joints["Steer_" + c]
		var lim := minf(-j.lo, j.hi) if j.limited else deg_to_rad(35.0)
		var x := absf(pose_of(j.node).origin.x)
		max_steer = minf(max_steer, atan(_wheelbase / (_wheelbase / tan(lim) + x)))


## Transform of a node in rig space. Valid outside the scene tree too.
func pose_of(n: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	var p := n
	while p != self and p is Node3D:
		t = (p as Node3D).transform * t
		p = p.get_parent()
	return t


## Ackermann angle of one steered wheel for a bicycle-model angle.
func wheel_steer_angle(corner: String, centre_angle: float) -> float:
	if absf(centre_angle) < 1e-5:
		return 0.0
	var t := tan(centre_angle)
	var x := pose_of(joints["Susp_" + corner].node).origin.x
	return atan(_wheelbase * t / (_wheelbase - x * t))


func wheel_radius(corner: String) -> float:
	return joints["Wheel_" + corner].extras.get("radius", info.get("tire_r", 0.4))


## Accumulated wheel angle in radians, positive rolling forward.
func set_wheel_spin(corner: String, angle: float) -> void:
	joints["Wheel_" + corner].apply(angle)


## Suspension travel in metres from ride height, positive in compression. Control arms swing by
## sign * atan(travel / length) and shocks re-aim. Returns the clamped travel.
func set_suspension(corner: String, travel: float) -> float:
	var s: Joint = joints["Susp_" + corner]
	s.apply(travel)
	for a: Joint in _arms[corner]:
		a.apply(a.extras.get("sign", 1.0) * atan(s.value / a.extras.get("length", 1.0)))
	for a in _aims:
		var dir := pose_of(a.node).origin.direction_to(pose_of(a.target).origin)
		if dir != Vector3.ZERO:
			var want := Basis(Quaternion(a.rest_dir, dir)) * a.rest_basis
			a.node.basis = pose_of(a.node.get_parent()).basis.inverse() * want
	return s.value


## Any single joint by name: radians, or metres if prismatic. Returns the value after clamping.
func set_joint(joint_name: String, value: float) -> float:
	var j: Joint = joints.get(joint_name)
	if j == null:
		push_warning("%s has no joint %s" % [name, joint_name])
		return 0.0
	j.apply(value)
	return j.value


## Keeps a joint moving at rad/s (m/s if prismatic) until it meets a limit. 0 stops it.
func set_rate(joint_name: String, rate: float) -> void:
	if joints.has(joint_name):
		joints[joint_name].rate = rate


func reset() -> void:
	speed = 0.0
	steer = 0.0
	for j: Joint in joints.values():
		j.rate = 0.0
		j.apply(0.0)
	for c in corners:
		set_suspension(c, 0.0)


func _process(delta: float) -> void:
	if speed != 0.0:
		for c in corners:
			set_wheel_spin(c, joints["Wheel_" + c].value + speed / wheel_radius(c) * delta)
	for j: Joint in joints.values():
		if j.rate != 0.0:
			j.apply(j.value + j.rate * delta)
