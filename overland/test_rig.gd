extends SceneTree
## Contract and physics test for every GLB in models/. Exits 1 on any failure.
##
##     godot --headless --path . --import
##     godot --headless --path . --fixed-fps 120 -s test_rig.gd [-- --models=<dir> --no-drive]
##
## A file with "stub" in its name may omit arms, shocks and lidar (they become warnings).

const Rig := preload("res://vehicle_rig.gd")
const Vehicle := preload("res://vehicle.gd")
const Terrain := preload("res://terrain.gd")
const Demo := preload("res://demo.gd")
const CORNERS := ["FL", "FR", "RL", "RR"]

var fails := 0
var warns := 0
var checks := 0
var worst_gap := 0.0


func check(ok: bool, what: String, detail := "") -> bool:
	checks += 1
	if not ok:
		fails += 1
		print("  FAIL  ", what, "  ", detail)
	return ok


func warn(ok: bool, what: String, detail := "") -> void:
	if not ok:
		warns += 1
		print("  warn  ", what, "  ", detail)


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var dir := "res://models"
	var drive := true
	Engine.max_physics_steps_per_frame = 1   # keep visuals and physics in lockstep
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--models="):
			dir = a.get_slice("=", 1)
		drive = drive and a != "--no-drive"
	var files: PackedStringArray = Demo.list_models(dir)
	check(not files.is_empty(), "at least one .glb in " + dir)
	var terrain: Node = null
	if drive:
		terrain = Terrain.new()
		root.add_child(terrain)
	for f in files:
		var before := fails
		print("== ", f.get_file())
		var ok := contract(f)
		if ok:
			motion(f)
			if drive:
				await physics(f)
		print("  ", "PASS" if fails == before else "FAILED (%d)" % (fails - before))
	if terrain:
		terrain.free()
	print("RESULT %s: %d files, %d checks, %d failures, %d warnings" % [
		"PASS" if fails == 0 else "FAIL", files.size(), checks, fails, warns])
	quit(1 if fails else 0)


# ---- structure ---------------------------------------------------------------------------------

func contract(path: String) -> bool:
	var rig: Rig = Rig.from_file(path)
	if not check(rig != null, "loads"):
		return false
	var stub := "stub" in path.get_file()
	for p in rig.problems:
		check(false, "rig setup", p)
	if not check(rig.info.has("vehicle"), "root node has vehicle extras"):
		rig.free()
		return false
	var root_name := String(rig.root.name)
	for k in ["wheelbase", "track", "tire_r", "tire_w", "length", "width", "height", "clearance"]:
		check(rig.info.has(k), "root extra " + k)
	node(rig, "Chassis", root_name, "", Vector3.ZERO)
	var ok := true
	for c in CORNERS:
		var side := 1.0 if c[1] == "L" else -1.0
		var front: bool = c[0] == "F"
		ok = node(rig, "Susp_" + c, root_name, "prismatic", Vector3.UP) and ok
		if front:
			ok = node(rig, "Steer_" + c, "Susp_" + c, "revolute", Vector3.UP) and ok
		ok = node(rig, "Wheel_" + c, ("Steer_" if front else "Susp_") + c, "continuous", Vector3.RIGHT) and ok
		for a: String in ["Arm_%s_Upper" % c, "Arm_%s_Lower" % c]:
			if node(rig, a, root_name, "revolute", Vector3.BACK, stub):
				var e: Dictionary = rig.joints[a].extras
				check(e.get("role", "") == "arm", a + " role is 'arm'", str(e.get("role")))
				check(e.get("corner", "") == c, a + " corner", str(e.get("corner")))
				check(e.get("sign", 0) == side, a + " sign is %+d" % side, str(e.get("sign")))
				check(e.get("length", 0.0) > 0.05 and e.get("length", 0.0) < 1.0, a + " length", str(e.get("length")))
		aim(rig, "ShockTop_" + c, root_name, "ShockBot_" + c, stub)
		aim(rig, "ShockBot_" + c, "Arm_%s_Lower" % c, "ShockTop_" + c, stub)
	node(rig, "Lidar_Spin", "Chassis", "continuous", Vector3.UP, stub)
	if not ok:
		rig.free()
		return false
	for j in rig.joints.values():
		if j.limited:
			check(j.lo <= 0.0 and j.hi >= 0.0 and j.lo < j.hi, j.name + " limits contain rest", "%s..%s" % [j.lo, j.hi])
		elif j.kind != "continuous" and j.role != "arm":
			check(false, j.name + " has limits")
	rest(rig.model, rig)
	# Placement against the vehicle's own declared dimensions.
	for c in CORNERS:
		var p := rig.pose_of(rig.joints["Wheel_" + c].node).origin
		var want := Vector3(rig.info.track / 2 * (1 if c[1] == "L" else -1), rig.info.tire_r,
			rig.info.wheelbase / 2 * (1 if c[0] == "F" else -1))
		check(p.distance_to(want) < 0.002, "Wheel_%s centre" % c, "%s, expected %s" % [p, want])
		var pts := points(rig, rig.joints["Wheel_" + c].node, p)
		if check(not pts.is_empty(), "Wheel_%s has geometry" % c):
			var r := 0.0
			for q in pts:
				r = maxf(r, Vector2(q.y, q.z).length())
			check(absf(r - rig.info.tire_r) < 0.025, "Wheel_%s mesh radius" % c, "%.3f, tire_r %.3f" % [r, rig.info.tire_r])
	clearance(rig)
	rig.free()
	return true


func node(rig: Rig, n: String, parent: String, kind: String, axis: Vector3, optional := false) -> bool:
	var x := rig.model.find_child(n, true, false) as Node3D
	if x == null:
		if optional:
			warn(false, "no " + n)
		else:
			check(false, "node " + n + " exists")
		return false
	check(x.get_parent().name == parent, n + " parent is " + parent, x.get_parent().name)
	if kind == "":
		return true
	if not check(rig.joints.has(n), n + " is a joint", str(x.get_meta("extras", {}))):
		return false
	var j: Rig.Joint = rig.joints[n]
	check(j.kind == kind, n + " joint is " + kind, j.kind)
	check(j.axis.is_equal_approx(axis), n + " axis is %s" % axis, str(j.axis))
	return true


func aim(rig: Rig, n: String, parent: String, target: String, optional: bool) -> void:
	var x := rig.model.find_child(n, true, false) as Node3D
	if x == null:
		if optional:
			warn(false, "no " + n)
		else:
			check(false, "node " + n + " exists")
		return
	var e: Dictionary = x.get_meta("extras", {})
	check(x.get_parent().name == parent, n + " parent is " + parent, x.get_parent().name)
	check(e.get("joint", "") == "aim" and e.get("target", "") == target, n + " aims at " + target, str(e))


func rest(n: Node, rig: Rig) -> void:
	if n is Node3D:
		check((n as Node3D).transform.basis.is_equal_approx(Basis.IDENTITY), "%s rest rotation/scale is identity" % n.name,
			str((n as Node3D).transform.basis))
	for c in n.get_children():
		rest(c, rig)


## Vertices of the meshes directly on a pivot, in rig space relative to `origin`.
func points(rig: Rig, pivot: Node, origin: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	for c in pivot.get_children():
		if c is MeshInstance3D:
			var t: Transform3D = rig.pose_of(c)
			for s in c.mesh.get_surface_count():
				for v: Vector3 in c.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
					out.append(t * v - origin)
	return out


## Body vertices inside a tire at any travel and steer angle. Vertex-only, so a warning.
func clearance(rig: Rig) -> void:
	var body := points(rig, rig.model.find_child("Chassis", true, false), Vector3.ZERO)
	for c in CORNERS:
		var j: Rig.Joint = rig.joints["Susp_" + c]
		var hub := rig.pose_of(j.node).origin
		var r: float = rig.info.tire_r
		var hw: float = rig.info.tire_w / 2
		var hits := 0
		for v in body:
			var d := v - hub
			if Vector2(d.x, d.z).length() > r + hw or d.y > r + j.hi or d.y < -r + j.lo:
				continue
			var hit := false
			for steer in ([-1.0, 0.0, 1.0] if c in rig.steered else [0.0]):
				var angle: float = steer * rig.joints["Steer_" + c].hi if steer else 0.0
				var q := d.rotated(Vector3.UP, -angle)
				for k in 7:
					hit = hit or absf(q.x) < hw and Vector2(q.y - lerpf(j.lo, j.hi, k / 6.0), q.z).length() < r
			hits += int(hit)
		warn(hits == 0, "body inside swept tire " + c, "%d vertices" % hits)


# ---- kinematics --------------------------------------------------------------------------------

func motion(path: String) -> void:
	var rig: Rig = Rig.from_file(path)
	for c in CORNERS:
		var wheel: Node3D = rig.joints["Wheel_" + c].node
		rig.set_wheel_spin(c, 0.1)
		var b := rig.pose_of(wheel).basis
		check((b * Vector3.UP).z > 0.09, "Wheel_%s: top of tire moves forward" % c, str(b * Vector3.UP))
		rig.set_wheel_spin(c, 0.0)

	rig.steer = 0.2
	for c in rig.steered:
		var fwd := rig.pose_of(rig.joints["Wheel_" + c].node).basis * Vector3.BACK
		check(fwd.x > 0.1, "Steer_%s: positive steers left (+X)" % c, str(fwd))
	check(rig.joints.Steer_FL.value > rig.joints.Steer_FR.value, "Ackermann: inner wheel turns more")
	# Both front axle lines must cross the rear axle line at one point.
	var xs := []
	for c in rig.steered:
		xs.append(rig.info.track / 2 * (1 if c == "FL" else -1) + rig.info.wheelbase / tan(rig.joints["Steer_" + c].value))
	check(absf(xs[0] - xs[1]) < 0.01, "Ackermann: common turn centre", str(xs))
	rig.steer = 9.0
	check(is_equal_approx(rig.joints.Steer_FL.value, rig.joints.Steer_FL.hi), "full lock reaches the inner limit",
		"%.3f" % rig.joints.Steer_FL.value)
	rig.steer = 0.0

	for c in CORNERS:
		var hub: Node3D = rig.joints["Wheel_" + c].node
		var susp: Rig.Joint = rig.joints["Susp_" + c]
		var top := rig.model.find_child("ShockTop_" + c, true, false) as Node3D
		var bot := rig.model.find_child("ShockBot_" + c, true, false) as Node3D
		var y0 := rig.pose_of(hub).origin.y
		var len0 := 0.0
		var dir0 := Vector3.ZERO
		if top and bot:
			dir0 = rig.pose_of(bot).origin - rig.pose_of(top).origin
			len0 = dir0.length()
		check(is_equal_approx(rig.set_suspension(c, 9.0), susp.hi), "Susp_%s clamps" % c)
		check(rig.pose_of(hub).origin.y > y0 + 0.1, "Susp_%s: compression raises the wheel" % c)
		for a in rig.joints.values():
			if a.role == "arm" and a.extras.get("corner") == c:
				var side := 1.0 if c[1] == "L" else -1.0
				var tip: Vector3 = a.node.basis * Vector3(side * a.extras.length, 0, 0)
				check(tip.y > 0.0, a.name + ": outer end rises in compression", str(tip))
				if a.limited:
					check(absf(atan(susp.hi / a.extras.length)) <= a.hi + 1e-4, a.name + " limit allows full travel",
						"needs %.3f, max %.3f" % [atan(susp.hi / a.extras.length), a.hi])
		if top and bot:
			var dir := rig.pose_of(bot).origin - rig.pose_of(top).origin
			check(dir.length() < len0 - 0.01, "shock %s shortens" % c, "%.3f -> %.3f" % [len0, dir.length()])
			for s in [top, bot]:
				var want: Vector3 = dir.normalized()
				var got: Vector3 = rig.pose_of(s).basis * dir0.normalized()
				check(got.distance_to(want) < 1e-3, "%s stays aimed" % s.name, "%s vs %s" % [got, want])
		rig.set_suspension(c, 0.0)
		check(absf(rig.pose_of(hub).origin.y - y0) < 1e-5, "Susp_%s returns to rest" % c)

	if rig.joints.has("Lidar_Spin"):
		rig.set_joint("Lidar_Spin", 0.5)
		check((rig.pose_of(rig.joints.Lidar_Spin.node).basis * Vector3.BACK).x > 0.4, "Lidar_Spin positive is left")
	rig.free()


# ---- physics -----------------------------------------------------------------------------------

func physics(path: String) -> void:
	var v: Vehicle = Vehicle.from_file(path)
	root.add_child(v)
	var travel_log: Array[float] = []
	worst_gap = 0.0

	# Settle on the flat: ride height should match the modelled rest pose.
	v.place(Vector3(0, 0.15, 0))
	await step(2.5, v, travel_log)
	check(absf(v.position.y) < 0.03, "settles at ride height", "y %.3f" % v.position.y)
	for c in CORNERS:
		check(v.wheels[c].is_in_contact(), "wheel %s on the ground" % c)
		check(absf(v.rig.joints["Susp_" + c].value) < 0.03, "wheel %s static travel near 0" % c,
			"%.3f" % v.rig.joints["Susp_" + c].value)
	var start := v.position
	await step(1.0, v, travel_log)
	check(v.position.distance_to(start) < 0.05, "stays parked", "%.3f m" % v.position.distance_to(start))

	# Straight ahead, over the staggered bumps.
	var spin0: float = v.rig.joints.Wheel_FL.value
	v.throttle = 0.5
	await step(0.15, v, travel_log)
	check(wrapf(v.rig.joints.Wheel_FL.value - spin0, -PI, PI) > 0.0, "visual wheel rolls forward")
	var limit := 12.0
	while v.position.z < 38.0 and limit > 0.0:
		v.throttle = 0.5 if v.forward_speed() < 5.0 else 0.0
		v.steer_input = clampf(-v.position.x * 0.3 - v.global_basis.z.x * 1.5, -1, 1)
		await step(0.1, v, travel_log)
		limit -= 0.1
	check(v.position.z > 38.0, "drives forward (+Z)", "z %.1f" % v.position.z)
	travel_log.sort()
	check(travel_log[-1] - travel_log[0] > 0.06, "suspension works over bumps", "%.3f..%.3f m" % [travel_log[0], travel_log[-1]])
	print("  bumps: travel %+.3f..%+.3f m, speed %.1f m/s" % [travel_log[0], travel_log[-1], v.forward_speed()])

	v.throttle = 0.0
	v.steer_input = 0.0
	v.brake_input = 1.0
	await step(2.5, v, travel_log)
	check(v.linear_velocity.length() < 0.1, "brakes to a stop", "%.2f m/s" % v.linear_velocity.length())
	v.brake_input = 0.0

	# Turn each way on the flat verge behind the start.
	for turn in [1.0, -1.0]:
		v.place(Vector3(0, 0.02, -12))
		v.steer_input = turn
		await step(0.6, v, travel_log)
		v.throttle = 0.35
		var z_dir := v.global_basis.z
		await step(2.5, v, travel_log)
		var yaw := z_dir.signed_angle_to(v.global_basis.z, Vector3.UP)
		check(yaw * turn > 0.3, "steers %s" % ("left" if turn > 0 else "right"), "yaw %.2f rad" % yaw)
		v.throttle = 0.0
	v.steer_input = 0.0

	# Reverse.
	v.place(Vector3(0, 0.02, 0))
	v.throttle = -0.5
	await step(2.0, v, travel_log)
	check(v.position.z < -1.5, "reverses", "z %.1f" % v.position.z)

	# Washboard, ramp and top speed in one straight run.
	v.place(Vector3(0, 0.02, 38))
	limit = 25.0
	while v.position.z < 95.0 and limit > 0.0:
		v.throttle = 1.0 if v.forward_speed() < 7.0 else 0.0
		v.steer_input = clampf(-v.position.x * 0.2 - v.global_basis.z.x * 1.5, -1, 1)
		await step(0.1, v, travel_log)
		limit -= 0.1
	check(v.position.z > 95.0, "clears washboard and ramp", "z %.1f" % v.position.z)
	print("  worst tire-to-ground gap %.3f m" % worst_gap)
	v.free()


## Runs the physics for a while, checking at every tick that nothing went badly wrong.
func step(seconds: float, v: Vehicle, travel: Array[float]) -> void:
	var worst_up := 1.0
	var worst_y := INF
	var gap := 0.0
	for i in int(seconds * Engine.physics_ticks_per_second):
		await physics_frame
		worst_up = minf(worst_up, v.global_basis.y.y)
		worst_y = minf(worst_y, v.position.y - Terrain.height(v.position.x, v.position.z))
		for c in CORNERS:
			var w: VehicleWheel3D = v.wheels[c]
			travel.append(v.rig.joints["Susp_" + c].value)
			var s: Rig.Joint = v.rig.joints["Susp_" + c]
			if s.value > s.lo + 0.001 and s.value < s.hi - 0.001:
				if w.is_in_contact():
					var tire := v.to_global(v.rig.pose_of(s.node).origin) - v.global_basis.y * w.wheel_radius
					gap = maxf(gap, tire.distance_to(w.get_contact_point()))
	if worst_up < 0.7:
		check(false, "stays upright", "up.y %.2f" % worst_up)
	if worst_y < -0.35:
		check(false, "does not fall through", "%.2f m below ground" % worst_y)
	worst_gap = maxf(worst_gap, gap)
	if gap > 0.06:
		check(false, "tires meet the ground", "%.3f m" % gap)
