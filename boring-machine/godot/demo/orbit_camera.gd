class_name OrbitCamera
extends Camera3D
## Orbits a pivot that rides on a node of the machine. Left drag turns, right or middle drag pans, wheel zooms.

var anchor: Node3D
var pivot: Vector3          ## in anchor space
var yaw: float = 0.6
var pitch: float = -0.2
var reach: float = 14.0

var _shown_pivot: Vector3
var _shown: Vector3         ## yaw, pitch, reach on screen, easing toward the values above
var _fov_goal: float = 40.0


func _init() -> void:
	near = 0.05
	far = 600.0
	process_priority = 200  # after the rig has moved


## Look from `eye` to `target`, both in the anchor's space.
func frame(on: Node3D, eye: Vector3, target: Vector3, fov_deg: float, instant: bool = false) -> void:
	if is_instance_valid(anchor) and on != anchor:
		_shown_pivot = on.global_transform.affine_inverse() * (anchor.global_transform * _shown_pivot)
	anchor = on
	pivot = target
	var d: Vector3 = eye - target
	reach = d.length()
	yaw = _shown.x + wrapf(atan2(d.x, d.z) - _shown.x, -PI, PI)
	pitch = asin(d.y / reach)
	_fov_goal = fov_deg
	if instant:
		_shown_pivot = pivot
		_shown = Vector3(yaw, pitch, reach)
		fov = fov_deg


func _process(delta: float) -> void:
	var k: float = 1.0 - exp(-delta * 8.0)
	_shown_pivot = _shown_pivot.lerp(pivot, k)
	_shown = _shown.lerp(Vector3(yaw, pitch, reach), k)
	fov = lerpf(fov, _fov_goal, k)
	var base: Transform3D = anchor.global_transform if is_instance_valid(anchor) else Transform3D.IDENTITY
	var dir: Vector3 = Vector3(sin(_shown.x) * cos(_shown.y), sin(_shown.y), cos(_shown.x) * cos(_shown.y))
	var at: Vector3 = base * _shown_pivot
	look_at_from_position(at + base.basis * dir * _shown.z, at, Vector3.UP)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var m: InputEventMouseMotion = event
		if m.button_mask & MOUSE_BUTTON_MASK_LEFT and not m.shift_pressed:
			yaw -= m.relative.x * 0.005
			pitch = clampf(pitch + m.relative.y * 0.005, -1.5, 1.5)
		elif m.button_mask & (MOUSE_BUTTON_MASK_RIGHT | MOUSE_BUTTON_MASK_MIDDLE | MOUSE_BUTTON_MASK_LEFT):
			var move: Vector3 = global_basis * Vector3(-m.relative.x, m.relative.y, 0) * reach * 0.0011 * fov / 40.0
			pivot += anchor.global_basis.inverse() * move if is_instance_valid(anchor) else move
	elif event is InputEventMouseButton and event.is_pressed():
		var b: InputEventMouseButton = event
		if b.button_index == MOUSE_BUTTON_WHEEL_UP:
			reach = maxf(reach * 0.9, 0.3)
		elif b.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			reach = minf(reach * 1.1, 200.0)
	elif event is InputEventMagnifyGesture:
		reach = clampf(reach / (event as InputEventMagnifyGesture).factor, 0.3, 200.0)
	elif event is InputEventPanGesture:
		reach = clampf(reach * (1.0 + (event as InputEventPanGesture).delta.y * 0.03), 0.3, 200.0)
