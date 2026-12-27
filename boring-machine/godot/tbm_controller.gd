class_name TBMController
extends Node
## Machine behaviours on top of a TBMRig: steering, mining, following a tunnel curve and building lining rings.
## Joints are looked up by name. Anything the model does not have (yet) is skipped.

signal status_changed(text: String)
signal segment_placed(ring_index: int, slot: int)
signal ring_built(ring_index: int)

const FRONT: StringName = &"FrontShield"
const MID: StringName = &"MidShield"
## Stations along the machine in metres behind the cutterhead face, and lining sizes (tools/kit.py, S).
const SHOE_Y: float = 7.90
const RING_Y: float = 8.00
const RING_W: float = 1.524
const RING_IR: float = 1.83
const SEGMENTS: int = 6
const JACK_REST_GAP: float = RING_Y - SHOE_Y      ## extension that touches a freshly built ring
const JACK_FULL: float = JACK_REST_GAP + RING_W   ## extension that touches the ring behind it (1.624 of 1.70)
const CART_CLEAR: float = 1.8    ## Shuffler_travel that leaves room for the arriving cart
const SHUFFLER_CARRY: float = 0.08   ## Shuffler_lift while travelling with a segment
const _ON_SEAT: Transform3D = Transform3D(Basis.IDENTITY, Vector3(0, RING_IR, 0))  ## seats mark the middle of the inner face
const SLOT_ORDER: Array[int] = [0, 2, 4, 1, 5, 3]  ## the three wide-rear segments, then the keys between them

@export var rig: TBMRig
## Tunnel alignment, running in the digging direction. Used while `follow` is on.
@export var path: Path3D
@export var follow: bool = false
## Metres of chainage at the cutterhead face.
@export var distance: float = 110.0
## Demo advance rate in m/s (the real machine takes minutes per ring).
@export var advance_rate: float = 0.12
## Alternate mining and ring building without stopping.
@export var auto_cycle: bool = false
## func(slot: int) -> Node3D: a lining segment whose tunnel axis is the local Z axis, mid-width at z = 0, centred on the
## invert. Without it the cycle runs with empty nodes.
var make_segment: Callable = Callable()

var mining: bool = false
var building: bool = false
var supplying: bool = false
var rings: int = 0                  ## lining rings already standing along the path
var status: String = "Idle"
var hinge_error: float = 0.0        ## worst distance of a hinge from the curve after the last solve, metres
var reach_error: float = 0.0        ## worst erector miss before the final seating move, metres

var supply_error: float = 0.0       ## worst hoist miss, metres
var supply_gap: float = 0.0         ## metres the two hoists, travel plus reach, fall short of the handover seat together
var shuffler_offset: float = 0.0    ## sideways step from cart to shuffler; grows with the bend at the first hinge, metres
var over_limit: Array[StringName] = []  ## train joints the curve would push past their limits in the last solve

var _jacks: Array[StringName] = []
var _wheels: Dictionary[StringName, float] = {}  ## driving wheel of each car: degrees per metre of advance
var _jack_angle: Dictionary[StringName, float] = {}
var _chain: Array[Dictionary] = []  ## hinges, front to back: yaw, pitch, rest origin and offset to the next hinge
var _nose: float = 0.0              ## cutterhead face to articulation hinge
var _mid_rest: Vector3
var _rate: Dictionary[StringName, float] = {}
var _cancel: bool = false
var _cancel_supply: bool = false
var _shuffler_claimed: bool = false     ## the supply cycle is loading the shuffler
var _loaded: Node3D = null              ## segment waiting on the shuffler for the next ring
var _loaded_hidden: Array[Node3D] = []  ## sample segments it stands in for
var _stack_taken: Array[Node3D] = []
var _ring_nodes: Array[Node3D] = []


func _ready() -> void:
	if rig != null:
		rig.model_loaded.connect(bind_model)
		if rig.model_root != null:
			bind_model()


## Find the hinges and jacks of the loaded model (called with the model at rest).
func bind_model() -> void:
	_chain.clear()
	_jacks.clear()
	_jack_angle.clear()
	var front: Node3D = rig.find_part(FRONT)
	if front == null:
		return
	_mid_rest = _rest_origin(rig.find_part(MID), front)
	var i: int = 0
	var yaw: StringName = &"Artic_yaw"
	var pitch: StringName = &"Artic_pitch"
	while rig.has_joint(yaw) and rig.has_joint(pitch):
		_chain.append({"yaw": yaw, "pitch": pitch, "rest": _rest_origin(rig.find_part(yaw), front)})
		i += 1
		yaw = StringName("Gantry_%02d_yaw" % i)
		pitch = StringName("Gantry_%02d_pitch" % i)
	if not _chain.is_empty():
		_nose = -(_chain[0]["rest"] as Vector3).z
		for k: int in _chain.size():
			var here: Vector3 = _chain[k]["rest"]
			var next: Vector3 = _chain[k + 1]["rest"] if k + 1 < _chain.size() else here + Vector3(0, 0, -10.1)
			_chain[k]["link"] = next - here
	_wheels.clear()
	for n: StringName in rig.joint_names("wheel"):
		var info: Dictionary = rig.joint_info(n)
		var radius: float = float((info["extras"] as Dictionary).get("radius_m", 0.0))
		if info["mimic"] == &"" and radius > 0.0:
			_wheels[n] = rad_to_deg(1.0 / radius) * signf((info["axis"] as Vector3).x)
	for n: StringName in rig.joint_names("thrust"):
		if String(n).begins_with("ThrustJack_") and String(n).ends_with("_extend"):
			_jacks.append(n)
			var p: Vector3 = _rest_origin(rig.find_part(n), front)
			_jack_angle[n] = wrapf(Vector2(p.x, p.y).angle() + PI / 2.0, -PI, PI)


# ---- steering -----------------------------------------------------------------------------------------------

## Steer by hand: +1 left / up, -1 right / down, 0 holds. Ignored while following a tunnel.
func steer(yaw_input: float, pitch_input: float) -> void:
	if follow:
		return
	# Artic_* turn the tail relative to the nose, so the nose swings the other way.
	_drive_scaled(&"Artic_yaw", -yaw_input)
	_drive_scaled(&"Artic_pitch", pitch_input)


func _drive_scaled(joint_name: StringName, input: float) -> void:
	if rig.has_joint(joint_name):
		rig.drive(joint_name, input * float(rig.joint_info(joint_name)["speed"]) * rig.speed_scale)


# ---- mining -------------------------------------------------------------------------------------------------

func set_mining(on: bool) -> void:
	mining = on
	if rig.has_joint(&"Screw_gate_L_open"):
		rig.move_to(&"Screw_gate_L_open", _far_limit(&"Screw_gate_L_open") if on else 0.0)
	for role: String in ["fan", "beacon"]:
		for n: StringName in rig.joint_names(role):
			if rig.joint_info(n)["mimic"] == &"":
				rig.drive(n, float(rig.joint_info(n)["speed"]) if on else 0.0)
	if not building:
		_say("Mining" if on else "Idle")


func _process(delta: float) -> void:
	if rig == null or rig.model_root == null:
		return
	_spin(delta)
	if not follow or path == null or _chain.is_empty():
		return
	if mining and not building and _rate.get(&"Cutterhead_spin", 0.0) > 0.6:
		distance = minf(distance + advance_rate * delta, _ring_station() + JACK_FULL)
		if distance >= path.curve.get_baked_length() - 1.0:
			set_mining(false)
			_say("End of the alignment")
		elif jack_extension() >= JACK_FULL - 1e-4:
			if auto_cycle:
				build_ring()
				supply_cycle()
			else:
				_say("Stroke complete: build a ring to go on")
		else:
			_say("Mining")
	if not building:
		for j: StringName in _jacks:
			rig.set_joint(j, jack_extension())
	for w: StringName in _wheels:
		rig.set_joint(w, distance * _wheels[w])
	place_on_curve(distance)


## Belt first, then the screw, then the cutterhead, so muck always has somewhere to go.
func _spin(delta: float) -> void:
	var names: Array[StringName] = [&"Belt_G01_drive", &"Screw_auger_spin", &"Cutterhead_spin"]
	var ready: bool = true
	for n: StringName in names:
		if not rig.has_joint(n):
			continue
		var r: float = _rate.get(n, 0.0)
		if mining or r > 0.0:
			r = move_toward(r, 1.0 if mining and ready else 0.0, delta / 2.5)
			_rate[n] = r
			rig.drive(n, r * maxf(float(rig.joint_info(n)["speed"]), 20.0))
		ready = r > 0.5


# ---- following the tunnel -----------------------------------------------------------------------------------

## Put the machine on the path with the lining complete behind it and the jacks touching the last ring.
func start_on_path(chainage: float) -> void:
	rings = maxi(0, floori((chainage - RING_Y) / RING_W))
	distance = _ring_station() + JACK_REST_GAP
	follow = true
	place_on_curve(distance)


## How far the thrust jacks reach to press on the last standing ring.
func jack_extension() -> float:
	return distance - _ring_station()


func _ring_station() -> float:
	return SHOE_Y + rings * RING_W


## Pose the train so the face, the articulation and every gantry hinge lie on the curve. Returns the worst miss (m).
func place_on_curve(chainage: float) -> float:
	var front: Node3D = rig.find_part(FRONT)
	if path == null or front == null or _chain.is_empty():
		return INF
	var here: Vector3 = sample(chainage)
	var u: float = _chainage_behind(chainage, here, _nose + rig.get_joint(&"Artic_extend"))
	var hinge: Vector3 = sample(u)
	var z: Vector3 = (here - hinge).normalized()
	var x: Vector3 = Vector3.UP.cross(z).normalized()
	var frame: Transform3D = Transform3D(Basis(x, z.cross(x), z), here)
	rig.global_transform = frame * (rig.global_transform.affine_inverse() * front.global_transform).affine_inverse()
	var basis: Basis = frame.basis
	hinge_error = 0.0
	over_limit.clear()
	for link: Dictionary in _chain:
		var rest: Vector3 = link["link"]
		u = _chainage_behind(u, hinge, rest.length())
		var want: Vector3 = sample(u)
		var d: Vector3 = (basis.inverse() * (want - hinge)).normalized()
		var r: Vector3 = rest.normalized()
		var pitch: float = asin(clampf(d.y, -1.0, 1.0)) - asin(clampf(r.y, -1.0, 1.0))
		var yaw: float = wrapf(atan2(-d.x, -d.z) - atan2(-r.x, -r.z), -PI, PI)
		yaw = deg_to_rad(_set_about(link["yaw"], Vector3.UP, rad_to_deg(yaw)))
		pitch = deg_to_rad(_set_about(link["pitch"], Vector3.RIGHT, rad_to_deg(pitch)))
		basis = basis * Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch)
		hinge += basis * rest
		hinge_error = maxf(hinge_error, hinge.distance_to(want))
	return hinge_error


## Yaw and pitch joints of the train, front to back, as [[yaw, pitch], ...].
func train_joints() -> Array[Array]:
	var out: Array[Array] = []
	for link: Dictionary in _chain:
		out.append([link["yaw"], link["pitch"]])
	return out


func _set_about(joint_name: StringName, axis: Vector3, degrees: float) -> float:
	var s: float = signf((rig.joint_info(joint_name)["axis"] as Vector3).dot(axis))
	var got: float = rig.set_joint(joint_name, degrees * s)
	if absf(got - degrees * s) > 1e-3:
		over_limit.append(joint_name)
	return got * s


## World point at a chainage; straight on past either end.
func sample(u: float) -> Vector3:
	var c: Curve3D = path.curve
	var length: float = c.get_baked_length()
	var k: float = clampf(u, 0.0, length)
	var p: Vector3 = c.sample_baked(k, true)
	if k != u:
		var q: Vector3 = c.sample_baked(clampf(k + (0.5 if u < 0.0 else -0.5), 0.0, length), true)
		p += (p - q).normalized() * absf(u - k)
	return path.global_transform * p


func _chainage_behind(from: float, point: Vector3, chord: float) -> float:
	var lo: float = from - chord * 1.3
	var hi: float = from - chord * 0.9
	for _i: int in 26:
		var m: float = (lo + hi) * 0.5
		if sample(m).distance_to(point) > chord:
			lo = m
		else:
			hi = m
	return (lo + hi) * 0.5


# ---- ring building ------------------------------------------------------------------------------------------

func cancel_build() -> void:
	_cancel = building


## Build one ring: for each segment, clear its jacks, fetch, turn, place, and push the jacks back on it.
func build_ring() -> void:
	if building or (_jacks.is_empty() and not rig.has_joint(&"Erector_rotate")):
		return
	building = true
	_cancel = false
	# The model carries sample segments; the ones handled here replace them for the length of the build.
	var samples: Array[Node3D] = _hide_visible([&"Erector_segment", &"Shuffler_segment"])
	var mid: Node3D = rig.find_part(MID)
	clear_ring()
	if not follow:  # in the hangar, show the ring the jacks are standing on
		for i: int in SEGMENTS:
			if absf(slot_angle(i, rings - 1)) > deg_to_rad(65.0):
				continue  # leave its upper half off, to see in
			var old: Node3D = _new_segment(i)
			mid.add_child(old)
			old.transform = slot_transform(i, -1)
			_ring_nodes.append(old)
		_say("Jacks to the last ring")
		await _go(_all_jacks(JACK_FULL))
	for step: int in SEGMENTS:
		if _cancel:
			break
		await _place_segment(SLOT_ORDER[step], step, mid)
	await _go(_only_existing({&"Erector_arm_L_extend": 0.0}))
	await _go(_only_existing({&"Erector_grip": 0.0, &"Erector_travel": 0.0, &"Erector_rotate": 0.0, &"Shuffler_travel": 0.0, &"Shuffler_lift": 0.0}))
	building = false
	for n: Node3D in samples + _loaded_hidden:
		n.visible = true
	_loaded_hidden.clear()
	if _cancel:
		_say("Ring build stopped")
		if follow:
			clear_ring()
		return
	rings += 1
	_say("Ring %d complete" % rings)
	ring_built.emit(rings - 1)
	if follow:
		clear_ring()  # the tunnel lining now shows this ring


## Segment supply, alongside mining and ring building. The rear hoist takes a segment off the stack to the handover seat,
## the front hoist sets it on the transfer cart, the cart meets the shuffler, and the next ring starts with that segment.
func supply_cycle() -> void:
	var needed: Array[StringName] = [&"Handover_seat", &"Transfer_seat", &"Shuffler_seat", &"Hoist_grip_point", &"Hoist_G01_grip_point"]
	for m: StringName in needed:
		if rig.marker(m) == null:
			return
	for j: StringName in [&"Hoist_travel", &"Hoist_lift", &"Hoist_G01_travel", &"Hoist_G01_lift", &"Transfer_travel", &"Shuffler_travel", &"Shuffler_lift"]:
		if not rig.has_joint(j):
			return
	var top: Node3D = _next_on_stack()
	if supplying or top == null:
		return
	supplying = true
	_cancel_supply = false
	supply_gap = 0.0
	var cart: Node3D = rig.marker(&"Transfer_seat")
	var handover: Node3D = rig.marker(&"Handover_seat")
	var shuffler: Node3D = rig.marker(&"Shuffler_seat")
	var hidden: Array[Node3D] = _hide_visible([&"Transfer_segment"])
	var seg: Node3D = _new_segment(SLOT_ORDER[0])
	await _supply_go({&"Transfer_lift": 0.0, &"Transfer_travel": _limit(&"Transfer_travel", -1.0)})
	await _hoist_to(&"Hoist", top)
	if not _cancel_supply:
		_stack_taken.append_array(_hide_visible([top.name]))
	rig.marker(&"Hoist_grip_point").add_child(seg)
	seg.transform = _ON_SEAT
	await _hoist_clear(&"Hoist")
	supply_gap += await _hoist_to(&"Hoist", handover)
	await _settle(seg, handover)
	await _hoist_clear(&"Hoist")
	supply_gap += await _hoist_to(&"Hoist_G01", handover)
	await _settle(seg, rig.marker(&"Hoist_G01_grip_point"))
	await _hoist_clear(&"Hoist_G01")
	await _hoist_to(&"Hoist_G01", cart)
	await _settle(seg, cart)
	await _hoist_clear(&"Hoist_G01")
	await _supply_go({&"Hoist_travel": 0.0, &"Hoist_G01_travel": 0.0})
	# Wait until the shuffler is free, and the first hinge straight enough for the cart to reach it.
	while not _cancel_supply and (building or is_instance_valid(_loaded) or absf(rig.get_joint(&"Gantry_01_yaw")) > 4.5):
		await get_tree().process_frame
	_shuffler_claimed = true
	await _supply_go({&"Shuffler_lift": 0.0})
	await _supply_go({&"Shuffler_travel": CART_CLEAR})
	# Bring the cart forward, then the shuffler back under the segment.
	await _supply_go({&"Transfer_travel": _limit(&"Transfer_travel", 1.0)})
	await _supply_go(rig.plan_reach([&"Shuffler_travel"] as Array[StringName], shuffler, cart.global_position)["pose"])
	var lift: Dictionary = rig.plan_reach([&"Shuffler_lift"] as Array[StringName], shuffler, cart.global_position)
	if not _cancel_supply:
		shuffler_offset = lift["error"]
	await _supply_go(lift["pose"])
	hidden.append_array(_hide_visible([&"Shuffler_segment"]))
	await _settle(seg, shuffler)
	await _supply_go({&"Shuffler_lift": _far_limit(&"Shuffler_lift")})
	await _supply_go({&"Transfer_travel": _limit(&"Transfer_travel", -1.0)})
	if _cancel_supply:
		seg.queue_free()
		for n: Node3D in hidden:
			n.visible = true
	else:
		_loaded = seg
		_loaded_hidden = hidden
	_shuffler_claimed = false
	supplying = false


## Stop the supply cycle and take its segment off the machine.
func cancel_supply() -> void:
	_cancel_supply = supplying
	if is_instance_valid(_loaded):
		_loaded.queue_free()
	_loaded = null
	for n: Node3D in _loaded_hidden + _stack_taken:
		n.visible = true
	_loaded_hidden.clear()
	_stack_taken.clear()


## Highest segment still on the stack; an empty stack is refilled.
func _next_on_stack() -> Node3D:
	for _try: int in 2:
		for k: int in range(9, 0, -1):
			var n: Node3D = rig.find_part(StringName("HoistStack_%02d" % k))
			if n != null and not _stack_taken.has(n):
				return n
		for n: Node3D in _stack_taken:
			n.visible = true
		_stack_taken.clear()
	return null


## Run a hoist over a seat and lower onto it, turning the head to match. The slide out (_reach) is used only when the
## runway ends short. Returns how far the grip stays from the seat, metres.
func _hoist_to(hoist: String, seat: Node3D) -> float:
	if _cancel_supply:
		return 0.0
	var grip: Node3D = rig.marker(hoist + "_grip_point")
	var travel: StringName = hoist + "_travel"
	var reach: StringName = hoist + "_reach"
	var lift: StringName = hoist + "_lift"
	var turn: StringName = hoist + "_rotate"
	await _supply_go({lift: 0.0})
	await _supply_go({reach: 0.0})
	if _cancel_supply:
		return 0.0
	var plan: Dictionary = rig.plan_reach([travel, lift] as Array[StringName], grip, seat.global_position)
	var pose: Dictionary = plan["pose"]
	if float(plan["error"]) > 0.005 and rig.has_joint(reach):
		var was: float = rig.get_joint(travel)
		rig.set_joint(travel, pose[travel])
		plan = rig.plan_reach([reach, lift] as Array[StringName], grip, seat.global_position)
		rig.set_joint(travel, was)
		pose.merge(plan["pose"], true)
	supply_error = maxf(supply_error, plan["error"])
	await _supply_go({travel: pose[travel]})
	await _supply_go({reach: pose.get(reach, 0.0)})
	if rig.has_joint(turn):
		var ahead: Vector3 = (rig.find_part(turn).get_parent() as Node3D).global_basis.inverse() * seat.global_basis.z
		await _supply_go({turn: rad_to_deg(atan2(ahead.x, ahead.z)) * signf((rig.joint_info(turn)["axis"] as Vector3).y)})
	await _supply_go({lift: pose[lift]})
	await _supply_go({StringName(hoist + "_screw_spin"): 360.0 - rig.get_joint(StringName(hoist + "_screw_spin"))})
	return plan["error"]


func _hoist_clear(hoist: String) -> void:
	await _supply_go({StringName(hoist + "_lift"): 0.0})
	await _supply_go({StringName(hoist + "_reach"): 0.0, StringName(hoist + "_rotate"): 0.0})


func _supply_go(pose: Dictionary) -> void:
	if not _cancel_supply:
		await _go(_only_existing(pose), true)


## Hand a segment over to another seat, easing out the last millimetres and any hinge angle.
func _settle(seg: Node3D, seat: Node3D) -> void:
	if _cancel_supply:
		return
	seg.reparent(seat)
	var from: Transform3D = seg.transform
	var t: float = 0.0
	while t < 1.0 and not _cancel_supply:
		await get_tree().process_frame
		t = minf(1.0, t + get_process_delta_time() * rig.speed_scale)
		seg.transform = from.interpolate_with(_ON_SEAT, t)


func _hide_visible(names: Array) -> Array[Node3D]:
	var out: Array[Node3D] = []
	for k: Variant in names:
		var n: Node3D = rig.find_part(StringName(str(k)))
		if n != null and n.visible:
			n.visible = false
			out.append(n)
	return out


## Remove the loose segments this controller spawned.
func clear_ring() -> void:
	for n: Node3D in _ring_nodes:
		if is_instance_valid(n):
			n.queue_free()
	_ring_nodes.clear()


## Where a segment sits, in MidShield space. ring_offset -1 is the ring behind the one being built.
func slot_transform(slot: int, ring_offset: int = 0) -> Transform3D:
	var station: float = RING_Y + RING_W * (0.5 - ring_offset)
	return Transform3D(Basis(Vector3.BACK, slot_angle(slot, rings + ring_offset)), Vector3(0, 0, -station) - _mid_rest)


## Radians from the invert about +Z. Alternate rings are turned half a segment so the joints are staggered.
static func slot_angle(slot: int, ring: int) -> float:
	return wrapf(TAU * slot / SEGMENTS + (PI / SEGMENTS if posmod(ring, 2) == 1 else 0.0), -PI, PI)


func _place_segment(slot: int, step: int, mid: Node3D) -> void:
	var angle: float = slot_angle(slot, rings)
	var label: String = "Segment %d of %d: " % [step + 1, SEGMENTS]
	var sector: Dictionary[StringName, float] = {}
	for j: StringName in _jacks:
		if absf(wrapf(_jack_angle[j] - angle, -PI, PI)) < deg_to_rad(36.0):
			sector[j] = 0.0
	_say(label + "jacks clear")
	await _go(sector)
	while _shuffler_claimed and not _cancel:
		await get_tree().process_frame
	var seg: Node3D
	if step == 0 and is_instance_valid(_loaded):
		seg = _loaded  # brought up by the supply cycle
		_loaded = null
	else:
		seg = _new_segment(slot)
	var goal: Transform3D = slot_transform(slot)
	var grip: Node3D = rig.marker(&"Erector_grip_point")
	if grip == null or not rig.has_joint(&"Erector_rotate"):
		_put(seg, mid, goal)
	else:
		await _carry_segment(seg, goal, angle, grip, mid, label)
	if _cancel:
		seg.queue_free()
		return
	_ring_nodes.append(seg)
	segment_placed.emit(rings, slot)
	_say(label + "jacks on")
	for j: StringName in sector:
		sector[j] = JACK_REST_GAP
	await _go(sector)
	if grip != null:
		await _go(_only_existing({&"Erector_grip": _far_limit(&"Erector_grip")}))  # 0 is engaged
		await _go(_only_existing({&"Erector_arm_L_extend": 0.0}))


func _carry_segment(seg: Node3D, goal: Transform3D, angle: float, grip: Node3D, mid: Node3D, label: String) -> void:
	var reach: Array[StringName] = [&"Erector_travel", &"Erector_arm_L_extend"]
	var seat: Node3D = rig.marker(&"Shuffler_seat")
	_say(label + "shuffler feeds")
	await _go(_only_existing({&"Erector_arm_L_extend": 0.0, &"Erector_grip": _far_limit(&"Erector_grip")}))
	await _go(_only_existing({&"Erector_rotate": 0.0}))
	if seat != null and seg.get_parent() == seat:
		await _go(_only_existing({&"Shuffler_lift": SHUFFLER_CARRY}))
		await _go(_only_existing({&"Shuffler_travel": _limit(&"Shuffler_travel", 1.0)}))
	elif seat != null:
		# Load at the back of the shuffler's stroke, lift, then bring the segment under the erector.
		await _go(_only_existing({&"Shuffler_lift": 0.0}))
		await _go(_only_existing({&"Shuffler_travel": _limit(&"Shuffler_travel", -1.0)}))
		seat.add_child(seg)
		seg.transform = _ON_SEAT
		await _go(_only_existing({&"Shuffler_lift": SHUFFLER_CARRY}))
		await _go(_only_existing({&"Shuffler_travel": _limit(&"Shuffler_travel", 1.0)}))
	else:
		mid.add_child(seg)
		seg.transform = Transform3D(Basis.IDENTITY, goal.origin)
	_say(label + "erector grips")
	var pick: Dictionary = rig.plan_reach(reach, grip, seg.global_transform * Vector3(0, -RING_IR, 0))
	reach_error = maxf(reach_error, pick["error"])
	await _go(pick["pose"])
	await _go(_only_existing({&"Erector_grip": 0.0}))
	seg.reparent(grip)
	_say(label + "lift and turn")
	await _go(_only_existing({&"Erector_arm_L_extend": 0.0}))
	await _go(_only_existing({&"Shuffler_lift": 0.0}))
	await _go(_only_existing({&"Shuffler_travel": 0.0}))
	# Work out the placing pose with the ring already turned, then move in clean strokes.
	var sense: float = signf((rig.joint_info(&"Erector_rotate")["axis"] as Vector3).z)
	var was: float = rig.get_joint(&"Erector_rotate")
	var turn: float = rig.set_joint(&"Erector_rotate", rad_to_deg(angle) * sense)
	var held: Vector3 = seg.transform.affine_inverse().origin
	var place: Dictionary = rig.plan_reach(reach, grip, mid.global_transform * goal * held)
	reach_error = maxf(reach_error, place["error"])
	rig.set_joint(&"Erector_rotate", was)
	var pose: Dictionary = place["pose"]
	await _go(_only_existing({&"Erector_travel": pose.get(&"Erector_travel", 0.0)}))
	await _go(_only_existing({&"Erector_rotate": turn}))  # arms stay retracted until the slot
	_say(label + "place")
	await _go(_only_existing({&"Erector_arm_L_extend": pose.get(&"Erector_arm_L_extend", 0.0)}))
	# Last few millimetres: the segment seats itself on its neighbours.
	seg.reparent(mid)
	var from: Transform3D = seg.transform
	var t: float = 0.0
	while t < 1.0 and not _cancel:
		await get_tree().process_frame
		t = minf(1.0, t + get_process_delta_time() * maxf(rig.speed_scale, 1.0) * 0.5)
		seg.transform = from.interpolate_with(goal, smoothstep(0.0, 1.0, t))


static func _put(seg: Node3D, parent: Node3D, at: Transform3D) -> void:
	if seg.get_parent() != null:
		seg.get_parent().remove_child(seg)
	parent.add_child(seg)
	seg.transform = at


## The limit of a travel joint that is furthest forward (sign +1) or rearward (-1).
func _limit(joint_name: StringName, sign_z: float) -> float:
	if not rig.has_joint(joint_name):
		return 0.0
	var info: Dictionary = rig.joint_info(joint_name)
	var forward: bool = (info["axis"] as Vector3).z >= 0.0
	return info["max"] if forward == (sign_z > 0.0) else info["min"]


func _far_limit(joint_name: StringName) -> float:
	if not rig.has_joint(joint_name):
		return 0.0
	var info: Dictionary = rig.joint_info(joint_name)
	return info["max"] if absf(info["max"]) >= absf(info["min"]) else info["min"]


func _all_jacks(value: float) -> Dictionary[StringName, float]:
	var d: Dictionary[StringName, float] = {}
	for j: StringName in _jacks:
		d[j] = value
	return d


func _only_existing(pose: Dictionary) -> Dictionary:
	var d: Dictionary = {}
	for k: Variant in pose:
		if rig.has_joint(StringName(str(k))):
			d[k] = pose[k]
	return d


func _new_segment(slot: int) -> Node3D:
	return make_segment.call(slot) as Node3D if make_segment.is_valid() else Node3D.new()


## Move joints at their own speed and wait for all of them.
func _go(pose: Dictionary, for_supply: bool = false) -> void:
	for k: Variant in pose:
		rig.move_to(StringName(str(k)), float(pose[k]))
	var busy: bool = not pose.is_empty()
	while busy and not (_cancel_supply if for_supply else _cancel):
		await get_tree().process_frame
		busy = false
		for k: Variant in pose:
			busy = busy or rig.is_moving(StringName(str(k)))


func _say(text: String) -> void:
	if text != status:
		status = text
		status_changed.emit(text)


## Contract: nodes carry no rotation at rest, so origins simply add up.
static func _rest_origin(n: Node3D, ancestor: Node3D) -> Vector3:
	var p: Vector3 = Vector3.ZERO
	var at: Node = n
	while at is Node3D and at != ancestor:
		p += (at as Node3D).position
		at = at.get_parent()
	return p
