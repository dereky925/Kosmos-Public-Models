class_name OverlandVehicle
extends VehicleBody3D
## Drivable physics body built around an OverlandRig. VehicleWheel3D does the suspension and tire
## work; each step its results are copied onto the visual pivots. The GLB supplies all geometry.
##
## The body origin is the model origin (ground level, midway between the axles).

const LB := 0.45359237
## Mass is the published GVW (overland.ai, read 2026-12-25): 3,500 lb and 5,075 lb. Subtract the
## rated load (1,000 / 2,000 lb) for an empty vehicle. ULTRA power is the published 114 HP;
## no IBEX figure is published, so the same value stands in.
const PUBLISHED := {
	"ultra": {"mass": 3500 * LB, "power": 85e3, "top_speed": 15.6},
	"ibex": {"mass": 5075 * LB, "power": 85e3, "top_speed": 15.6},
}
const GRAVITY := 9.81

## Tuning. Stiffness is per unit mass (Godot multiplies it by body mass), so the ride frequency
## sqrt(4 * stiffness) and the static sag are the same at any mass.
const STIFFNESS := 25.0
const DAMPING_COMPRESSION := 3.0
const DAMPING_RELAXATION := 4.0
const SPRING_REST := 0.45
const GRIP := 1.3

var throttle := 0.0        # -1..1, negative drives backwards
var steer_input := 0.0     # -1..1, positive left
var brake_input := 0.0     # 0..1

var rig: OverlandRig
var wheels := {}           # corner -> VehicleWheel3D
var top_speed := 0.0
var power := 0.0
var _spin := {}
var _hub_y := {}
var _travel := {}
var _droop := {}           # travel at which the spring is fully extended


static func from_file(path: String) -> OverlandVehicle:
	var r := OverlandRig.from_file(path)
	if r == null:
		return null
	if r.corners.is_empty():
		r.free()
		return null
	var v := OverlandVehicle.new()
	v._build(r)
	return v


func _build(r: OverlandRig) -> void:
	rig = r
	name = r.name
	add_child(rig)
	var pub: Dictionary = PUBLISHED.get(rig.info.get("vehicle", ""), PUBLISHED.ultra)
	mass = pub.mass
	power = pub.power
	top_speed = pub.top_speed
	can_sleep = false

	var front := -INF
	var rear := INF
	var radius := 0.0
	for c in rig.corners:
		var s: OverlandRig.Joint = rig.joints["Susp_" + c]
		var hub := rig.pose_of(s.node).origin
		radius = rig.wheel_radius(c)
		front = maxf(front, hub.z)
		rear = minf(rear, hub.z)
		var w := VehicleWheel3D.new()
		w.name = "Physics_" + c
		# Mounted so that the spring, sagging under the static load, holds the hub at ride height.
		# Godot 4.8 measures the ray from one radius above the mount but scales the hit fraction by
		# rest + radius only, so real sag exceeds g / 4k by `quirk`, and the wheel node it reports
		# sits up to 5 cm too low. Measured, not documented; test_rig.gd checks the ride height.
		var quirk := 1.0 + radius / (SPRING_REST + radius)
		var sag := GRAVITY / (4.0 * STIFFNESS) * quirk
		w.position = hub + Vector3.UP * (SPRING_REST - sag)
		w.wheel_radius = radius
		w.wheel_rest_length = SPRING_REST
		w.suspension_travel = (s.hi + sag) / quirk
		w.suspension_stiffness = STIFFNESS
		w.suspension_max_force = mass * 40.0
		w.damping_compression = DAMPING_COMPRESSION
		w.damping_relaxation = DAMPING_RELAXATION
		w.wheel_friction_slip = GRIP
		w.wheel_roll_influence = 0.3
		w.use_as_traction = true
		w.use_as_steering = c in rig.steered
		add_child(w)
		wheels[c] = w
		_hub_y[c] = hub.y
		_droop[c] = -sag
		_spin[c] = 0.0

	# Hull: full footprint above the wheels, tapered underneath for approach and departure angle.
	var hw: float = rig.info.get("width", 1.6) / 2.0
	var hl: float = rig.info.get("length", 4.0) / 2.0
	var bottom: float = rig.info.get("clearance", 0.35)
	var top: float = rig.info.get("height", 1.5) * 0.85
	var mid := maxf(bottom + 0.1, radius * 1.6)
	var pts := PackedVector3Array()
	for x in [-1.0, 1.0]:
		pts.append_array([
			Vector3(x * hw * 0.5, bottom, front - radius), Vector3(x * hw * 0.5, bottom, rear + radius),
			Vector3(x * hw, mid, hl), Vector3(x * hw, mid, -hl),
			Vector3(x * hw, top, hl * 0.8), Vector3(x * hw, top, -hl * 0.8)])
	var hull := ConvexPolygonShape3D.new()
	hull.points = pts
	var cs := CollisionShape3D.new()
	cs.shape = hull
	add_child(cs)
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3(0, bottom + 0.25, 0)
	# Solid-box inertia of the footprint: the hull is a collision proxy, not the real mass shape.
	var h := top - bottom
	inertia = Vector3(h * h + 4 * hl * hl, 4 * hw * hw + 4 * hl * hl, 4 * hw * hw + h * h) * mass / 12.0


## Forward speed in m/s.
func forward_speed() -> float:
	return linear_velocity.dot(global_basis.z)


func _physics_process(delta: float) -> void:
	var v := forward_speed()
	# Less lock at speed, and a finite steering rate.
	var lock := rig.max_steer / (1.0 + maxf(absf(v) - 4.0, 0.0) * 0.12)
	rig.steer = move_toward(rig.steer, clampf(steer_input, -1, 1) * lock, 1.2 * delta)
	var force := minf(mass * 4.5, power * 0.75 / maxf(absf(v), 1.0)) * clampf(throttle, -1, 1)
	if absf(v) > top_speed and signf(force) == signf(v):
		force = 0.0
	# Opposite throttle brakes first; no input at all holds the vehicle like a parked one.
	var stop := brake_input
	if throttle * v < 0.0 and absf(v) > 0.5:
		stop = maxf(stop, absf(throttle))
		force = 0.0
	elif throttle == 0.0:
		stop = maxf(stop, 1.0 if absf(v) < 0.3 else 0.06)
	for c in wheels:
		var w: VehicleWheel3D = wheels[c]
		w.engine_force = force / wheels.size()
		w.brake = stop * mass * 6.0 * delta / wheels.size()   # an impulse per step, unlike engine_force
		if c in rig.steered:
			w.steering = rig.joints["Steer_" + c].value
		_spin[c] = wrapf(_spin[c] + w.get_rpm() / 60.0 * TAU * delta, -PI, PI)


## Suspension travel that puts the tire exactly on its contact point, from ride height.
func wheel_travel(corner: String) -> float:
	var w: VehicleWheel3D = wheels[corner]
	if not w.is_in_contact():
		return _droop[corner]
	return to_local(w.get_contact_point()).y + w.wheel_radius - _hub_y[corner]


## Copies the latest physics result onto the pivots. Done per rendered frame, after the physics
## step: the wheels update during that step, so doing it in _physics_process lags one tick.
func _process(delta: float) -> void:
	for c in wheels:
		rig.set_wheel_spin(c, _spin[c])
		# A ray meets an edge all at once; limit hub speed so the wheel does not teleport.
		_travel[c] = move_toward(_travel.get(c, 0.0), wheel_travel(c), 4.0 * delta)
		rig.set_suspension(c, _travel[c])


## Teleports to rest at a ground position.
func place(pos: Vector3, yaw := 0.0) -> void:
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	global_transform = Transform3D(Basis(Vector3.UP, yaw), pos)
	# From an input callback the node's own update reaches the physics server only after this
	# frame's step, which would overwrite it with the old position. Tell the server now.
	PhysicsServer3D.body_set_state(get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, global_transform)
