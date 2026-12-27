extends SceneTree
## Headless checks, started by tests/run.gd (which imports first).
## Default: the synced assets (tbm, launch, ring) plus build/stub. --all: every build/*.glb with a .json beside it.

const RigScript: GDScript = preload("res://tbm_rig.gd")
const ControllerScript: GDScript = preload("res://tbm_controller.gd")
const POS_TOL: float = 0.002       ## metres
const HINGE_TOL: float = 0.02      ## metres
const RAM_TOL: float = 0.5         ## degrees

var _checks: int = 0
var _failures: int = 0
var _shown: int = 0


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var t0: int = Time.get_ticks_msec()
	seed(4)
	_test_synthetic()
	var pairs: Array[PackedStringArray] = []  # glb, json
	var build: String = ProjectSettings.globalize_path("res://").path_join("../build").simplify_path()
	if "--all" in OS.get_cmdline_user_args():
		for f: String in DirAccess.get_files_at(build):
			if f.ends_with(".glb") and FileAccess.file_exists(build.path_join(f.get_basename() + ".json")):
				pairs.append(PackedStringArray([build.path_join(f), build.path_join(f.get_basename() + ".json")]))
	else:
		for n: String in ["tbm", "launch", "ring"]:
			if FileAccess.file_exists("res://assets/%s.glb" % n):
				pairs.append(PackedStringArray(["res://assets/%s.glb" % n, "res://assets/%s.json" % n]))
		if FileAccess.file_exists(build.path_join("stub.glb")):
			pairs.append(PackedStringArray([build.path_join("stub.glb"), build.path_join("stub.json")]))
	_check(not pairs.is_empty(), "no GLB to test: run sync_assets.sh")
	for p: PackedStringArray in pairs:
		await _test_model(p[0], p[1])
	if not "--all" in OS.get_cmdline_user_args():
		await _test_demo()
	print("\n%s: %d checks, %d failures, %.1f s" % ["PASS" if _failures == 0 else "FAIL", _checks, _failures, (Time.get_ticks_msec() - t0) / 1000.0])
	quit(0 if _failures == 0 else 1)


func _check(ok: bool, what: String) -> bool:
	_checks += 1
	if not ok:
		_failures += 1
		_shown += 1
		if _shown <= 60:
			printerr("  FAIL ", what)
	return ok


# ---- a model against its JSON -------------------------------------------------------------------------------

func _test_model(glb: String, json: String) -> void:
	var before: int = _failures
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(json))
	var rig: TBMRig = RigScript.new() as TBMRig
	rig.set_process(false)
	root.add_child(rig)
	if not _check(rig.load_model(glb), "%s loads" % glb):
		return
	var how: String = "imported" if glb.begins_with("res://") and TBMRig._is_imported(glb) else "runtime"
	print("\n%s (%s)" % [glb.get_file(), how])
	for p: String in rig.problems:
		_check(false, "metadata: " + p)
	var joints: Dictionary = meta["joints"]
	var aims: Dictionary[String, Dictionary] = {}
	for a: Dictionary in rig.aim_infos():
		aims[String(a["name"])] = a
	_test_metadata(rig, joints, aims)
	for m: String in meta.get("markers", []):
		_check(rig.marker(m) != null, "marker %s missing" % m)
	_test_finish(rig, glb.begins_with("res://"))  # the stub and old per-part builds are plain
	_test_motion(rig)
	_test_mimic(rig)
	var worst_ram: float = _test_rams(rig, aims)
	print("  joints %d (%d follow another), rams/bellows ends %d, markers %d; worst aim error %.4f deg" % [
			rig.joint_names().size(), _count_mimics(rig), aims.size(), rig.marker_names().size(), worst_ram])
	rig.reset_pose()
	if rig.has_joint(&"Gantry_01_yaw"):
		_test_train(rig)
		_test_belt(rig)
		await _test_ring(rig)
	_test_pose_tracks(rig)
	rig.queue_free()
	await process_frame
	print("  ", "ok" if _failures == before else "%d failures" % (_failures - before))


func _count_mimics(rig: TBMRig) -> int:
	var n: int = 0
	for j: StringName in rig.joint_names():
		n += int(rig.joint_info(j)["mimic"] != &"")
	return n


func _test_metadata(rig: TBMRig, joints: Dictionary, aims: Dictionary[String, Dictionary]) -> void:
	_check(rig.joint_names().size() + aims.size() == joints.size(),
			"joint count %d, JSON has %d" % [rig.joint_names().size() + aims.size(), joints.size()])
	for n: String in joints:
		var want: Dictionary = joints[n]
		var node: Node3D = rig.find_part(n)
		if not _check(node != null, "%s: node missing" % n):
			continue
		_check(_same(TBMRig.extras_of(node), want), "%s: extras differ from JSON" % n)
		if want["joint"] == "aim":
			_check(aims.has(n), "%s: aim not solved" % n)
			continue
		var i: Dictionary = rig.joint_info(n)
		if not _check(not i.is_empty(), "%s: not a joint in the rig" % n):
			continue
		_check(i["kind"] == want["joint"] and i["role"] == want["role"], "%s: kind or role" % n)
		_check((i["axis"] as Vector3).distance_to(TBMRig._vec(want["axis"])) < 1e-4, "%s: axis" % n)
		if want.has("min"):
			_check(is_equal_approx(i["min"], want["min"]) and is_equal_approx(i["max"], want["max"]), "%s: limits" % n)


func _same(a: Variant, b: Variant) -> bool:
	if a is Dictionary and b is Dictionary:
		if a.size() != b.size():
			return false
		for k: Variant in a:
			if not b.has(k) or not _same(a[k], b[k]):
				return false
		return true
	if a is Array and b is Array:
		if a.size() != b.size():
			return false
		for i: int in a.size():
			if not _same(a[i], b[i]):
				return false
		return true
	if (a is float or a is int) and (b is float or b is int):
		return absf(float(a) - float(b)) < 1e-4 * maxf(1.0, absf(float(b)))
	return a == b


## Each joint alone, at both limits: world displacement must equal the metadata's axis times the value.
## Textures, baked shading and tangents must survive the import, and the clay coat must come off again.
func _test_finish(rig: TBMRig, shipped: bool) -> void:
	var meshes: Array[Node] = rig.model_root.find_children("*", "MeshInstance3D", true, false)
	var textured: int = 0
	for n: Node in meshes:
		var mesh: Mesh = (n as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			var m: BaseMaterial3D = mesh.surface_get_material(s) as BaseMaterial3D
			if m == null or m.albedo_texture == null:
				continue
			textured += 1
			var fmt: int = (mesh as ArrayMesh).surface_get_format(s)
			_check(fmt & Mesh.ARRAY_FORMAT_TEX_UV != 0 and fmt & Mesh.ARRAY_FORMAT_COLOR != 0, "finish: %s lost its UVs or baked shading" % n.get_parent().name)
			_check(m.vertex_color_use_as_albedo, "finish: %s ignores the baked shading" % m.resource_name)
			_check(not m.normal_enabled or fmt & Mesh.ARRAY_FORMAT_TANGENT != 0, "finish: %s has a normal map but no tangents" % n.get_parent().name)
	_check(textured > 0 or not shipped, "finish: no textured surface")
	rig.set_dirt(0.7)
	_check((meshes[0] as MeshInstance3D).material_overlay != null, "finish: clay does not go on")
	rig.set_dirt(0.0)
	for n: Node in meshes:
		_check((n as MeshInstance3D).material_overlay == null, "finish: clay does not come off")
	print("  %d textured surfaces" % textured)


func _test_motion(rig: TBMRig) -> void:
	for n: StringName in rig.joint_names():
		var i: Dictionary = rig.joint_info(n)
		if i["mimic"] != &"":
			continue
		rig.reset_pose()
		var node: Node3D = i["node"]
		var at: Transform3D = node.global_transform
		var axis: Vector3 = at.basis * (i["axis"] as Vector3)
		var continuous: bool = i["kind"] == "continuous"
		for v: float in [-75.0 if continuous else i["min"], 75.0 if continuous else i["max"]]:
			_check(is_equal_approx(rig.set_joint(n, v), v), "%s: did not reach %s" % [n, v])
			if i["kind"] == "prismatic":
				_check((node.global_position - at.origin).distance_to(axis * v) < POS_TOL, "%s: moved %s, expected %s" % [n, node.global_position - at.origin, axis * v])
				continue
			var arm: Vector3 = axis.cross(Vector3.UP if absf(axis.y) < 0.9 else Vector3.RIGHT).normalized()
			var moved: Vector3 = node.global_transform * (at.affine_inverse() * (at.origin + arm)) - (at.origin + arm)
			var expect: Vector3 = arm * (cos(deg_to_rad(v)) - 1.0) + axis.cross(arm) * sin(deg_to_rad(v))
			_check(moved.distance_to(expect) < POS_TOL, "%s: at %s a point 1 m off axis moved %s, expected %s" % [n, v, moved, expect])
			_check(node.global_position.distance_to(at.origin) < 1e-4, "%s: pivot moved" % n)
		if not continuous:
			_check(rig.set_joint(n, float(i["max"]) + 999.0) == i["max"], "%s: not clamped" % n)
	rig.reset_pose()


func _test_mimic(rig: TBMRig) -> void:
	for n: StringName in rig.joint_names():
		var i: Dictionary = rig.joint_info(n)
		if i["mimic"] == &"":
			continue
		var ratio: float = 1.0
		var offset: float = 0.0
		var at: Dictionary = i
		while at["mimic"] != &"":  # compose the chain down to the driving joint
			offset += ratio * float(at["offset"])
			ratio *= float(at["ratio"])
			at = rig.joint_info(at["mimic"])
		for v: float in [-90.0, 37.0] if at["kind"] == "continuous" else [at["min"], at["max"]]:
			rig.set_joint(at["name"], v)
			var got: float = rig.get_joint(n)
			_check(absf(got - (ratio * v + offset)) < 1e-4 * maxf(1.0, absf(ratio * v)), "%s: %.4f when %s = %.3f, expected %.4f" % [n, got, at["name"], v, ratio * v + offset])
			var node: Node3D = i["node"]
			var axis: Vector3 = i["axis"]
			if i["kind"] != "prismatic":
				var arm: Vector3 = axis.cross(Vector3.UP if absf(axis.y) < 0.9 else Vector3.RIGHT).normalized()
				_check((node.basis * arm).distance_to(arm.rotated(axis, deg_to_rad(got))) < 1e-3, "%s: node does not match value" % n)
		rig.set_joint(at["name"], 0.0)


func _random_pose(rig: TBMRig) -> void:
	for n: StringName in rig.joint_names():
		var i: Dictionary = rig.joint_info(n)
		if i["mimic"] == &"":
			rig.set_joint(n, randf_range(-180.0, 180.0) if i["kind"] == "continuous" else randf_range(i["min"], i["max"]))


func _test_rams(rig: TBMRig, aims: Dictionary[String, Dictionary]) -> float:
	var worst: float = 0.0
	for _k: int in 40 if not aims.is_empty() else 0:
		rig.global_transform = Transform3D(Basis.from_euler(Vector3(randf(), randf() * TAU, randf())), Vector3(randf(), randf(), randf()) * 20.0)
		_random_pose(rig)
		rig.step(0.0)
		for n: String in aims:
			var a: Dictionary = aims[n]
			var node: Node3D = a["node"]
			var to: Vector3 = (a["target"] as Node3D).global_position - node.global_position
			var err: float = rad_to_deg((node.global_basis * (a["rest_dir"] as Vector3)).angle_to(to))
			worst = maxf(worst, err)
			_check(err < RAM_TOL, "%s: points %.2f deg off its target" % [n, err])
	rig.global_transform = Transform3D.IDENTITY
	return worst


# ---- train, belt, ring --------------------------------------------------------------------------------------

func _test_train(rig: TBMRig) -> void:
	var control: TBMController = ControllerScript.new() as TBMController
	control.rig = rig
	control.set_process(false)
	control.path = Path3D.new()
	root.add_child(control.path)
	root.add_child(control)
	var worst: float = 0.0
	# A left curve, a tighter right curve that also dives, and an S-bend, each on a moved and turned path.
	for shape: Vector3 in [Vector3(200, 0, 0), Vector3(-130, -0.04, 0), Vector3(180, 0.03, 1)]:
		control.path.curve = _arc_curve(shape.x, shape.y, shape.z > 0.0)
		control.path.global_transform = Transform3D(Basis(Vector3.UP, 0.7), Vector3(12, -5, 30))
		for s: float in [100.0, 131.7, 177.3, 219.9]:
			control.place_on_curve(s)
			_check(control.over_limit.is_empty(), "train: %s past their limits at %s, s=%s" % [control.over_limit, shape, s])
			_check(control.hinge_error < HINGE_TOL, "train: solver reports %.3f m at %s, s=%s" % [control.hinge_error, shape, s])
			var on: Array[Node3D] = [rig.find_part(&"FrontShield")]
			for pair: Array in control.train_joints():
				on.append(rig.find_part(pair[0]))
			for n: Node3D in on:
				var p: Vector3 = control.path.global_transform.affine_inverse() * n.global_position
				var miss: float = p.distance_to(control.path.curve.get_closest_point(p))
				worst = maxf(worst, miss)
				_check(miss < HINGE_TOL, "train: %s is %.3f m off the curve (%s, s=%s)" % [n.name, miss, shape, s])
	print("  train: worst hinge distance from the curve %.2f mm" % (worst * 1000.0))
	control.path.queue_free()
	control.queue_free()
	rig.global_transform = Transform3D.IDENTITY
	rig.reset_pose()


func _arc_curve(radius: float, grade: float, s_bend: bool) -> Curve3D:
	var c: Curve3D = Curve3D.new()
	c.bake_interval = 0.1
	var heading: float = 0.0
	var p: Vector3 = Vector3.ZERO
	for i: int in 25:
		var d: Vector3 = Vector3(sin(heading), grade, cos(heading))
		c.add_point(p, -d * 10.0 / 3.0, d * 10.0 / 3.0)
		var r: float = radius * (signf(12.0 - i) if s_bend else 1.0)
		if s_bend and absi(i - 12) < 3:
			r = INF
		heading += 5.0 / r
		p += Vector3(sin(heading), grade, cos(heading)) * 10.0
		heading += 5.0 / r
	return c


func _test_belt(rig: TBMRig) -> void:
	if not rig.has_joint(rig.belt_joint):
		return
	var i: Dictionary = rig.joint_info(rig.belt_joint)
	# Top of the drum must move rearward (-Z) for positive drive, matching the scroll direction.
	_check((i["axis"] as Vector3).cross(Vector3.UP).z < 0.0, "belt: positive drive runs the drum forward")
	rig.set_joint(rig.belt_joint, 1000.0)
	_check(rig.belt_travel() > 0.5, "belt: 1000 deg gives %.3f m" % rig.belt_travel())
	_check(not rig._belts.is_empty(), "belt: no surface uses the belt material")
	rig.set_joint(rig.belt_joint, 0.0)
	for b: TBMRig.Belt in rig._belts:
		_check(b.sense == 1.0, "belt: a section's UV v rises toward the rear, against the others")


func _test_ring(rig: TBMRig) -> void:
	if not rig.has_joint(&"ThrustJack_01_extend"):
		return
	var control: TBMController = ControllerScript.new() as TBMController
	control.rig = rig
	root.add_child(control)
	rig.speed_scale = 400.0
	rig.set_process(true)
	var placed: Array[int] = []
	control.segment_placed.connect(func(_ring: int, slot: int) -> void: placed.append(slot))
	var t0: int = Time.get_ticks_msec()
	control.build_ring()
	while control.building and Time.get_ticks_msec() - t0 < 15000:
		await process_frame
	_check(not control.building and control.rings == 1, "ring: build did not finish (%s)" % control.status)
	placed.sort()
	_check(placed == [0, 1, 2, 3, 4, 5], "ring: placed slots %s" % [placed])
	_check(control.reach_error < 0.05, "ring: erector misses its point by %.3f m" % control.reach_error)
	if rig.has_joint(&"Hoist_travel"):
		t0 = Time.get_ticks_msec()
		control.supply_gap = INF
		control.supply_cycle()
		while control.supplying and Time.get_ticks_msec() - t0 < 10000:
			await process_frame
		_check(not control.supplying, "supply: cycle did not finish")
		_check(control.supply_gap < 0.05, "supply: hoists fall %.3f m short of each other" % control.supply_gap)
		_check(control.shuffler_offset < 0.01, "supply: cart and shuffler %.3f m apart when straight" % control.shuffler_offset)
		_check(control.supply_error < 0.05, "supply: a handover misses by %.3f m" % control.supply_error)
		var seg: Node3D = control._loaded
		if _check(seg != null and seg.get_parent() == rig.marker(&"Shuffler_seat"), "supply: segment is not on the shuffler"):
			control.build_ring()
			while control.building and Time.get_ticks_msec() - t0 < 20000:
				await process_frame
			_check(is_instance_valid(seg) and seg.get_parent() == rig.find_part(&"MidShield"), "supply: the delivered segment is not in the ring")
			_check(is_instance_valid(seg) and seg.transform.is_equal_approx(Transform3D(control.slot_transform(0, -1).basis, control.slot_transform(0).origin)), "supply: the delivered segment is out of place")
		print("  supply: stack to ring in one piece, handover error %.1f mm, gap between hoists %.1f mm" % [control.supply_error * 1000.0, control.supply_gap * 1000.0])
	print("  ring: 6 segments placed, erector %s" % ("reach error %.1f mm" % (control.reach_error * 1000.0) if rig.has_joint(&"Erector_rotate") else "not in this model"))
	# The same in a tunnel: mine a full stroke, build, and find the jacks resting on the new ring.
	control.path = Path3D.new()
	control.path.curve = _arc_curve(200.0, -0.02, false)
	root.add_child(control.path)
	control.start_on_path(130.0)
	control.advance_rate = 50.0
	control.auto_cycle = true
	control.set_mining(true)
	control._rate[&"Cutterhead_spin"] = 1.0
	control._rate[&"Screw_auger_spin"] = 1.0
	control._rate[&"Belt_G01_drive"] = 1.0
	var first: int = control.rings
	t0 = Time.get_ticks_msec()
	while control.rings < first + 2 and Time.get_ticks_msec() - t0 < 15000:
		await process_frame
	control.set_mining(false)
	control.cancel_supply()
	await process_frame
	_check(control.rings == first + 2, "auto cycle: %d rings built, %s" % [control.rings - first, control.status])
	_check(control.jack_extension() >= 0.0999 and control.jack_extension() <= 1.6241, "auto cycle: jacks at %.3f m" % control.jack_extension())
	_check(control.hinge_error < HINGE_TOL, "auto cycle: hinges %.3f m off the curve" % control.hinge_error)
	print("  auto cycle: %d rings mined and built, chainage %.2f m" % [control.rings - first, control.distance])
	if rig.has_joint(&"Hoist_travel"):  # the supply chain again, with the cars standing on the 200 m curve
		while control.building:
			await process_frame
		control.supply_error = 0.0
		control.supply_cycle()
		t0 = Time.get_ticks_msec()
		while control.supplying and Time.get_ticks_msec() - t0 < 10000:
			await process_frame
		_check(not control.supplying and control._loaded != null, "supply on a curve: did not finish")
		_check(control.supply_gap < 0.05 and control.supply_error < 0.05, "supply on a curve: gap %.3f m, handover error %.3f m" % [control.supply_gap, control.supply_error])
		_check(control.shuffler_offset < 0.12, "supply on a curve: cart and shuffler %.3f m apart" % control.shuffler_offset)
		print("  supply on a 200 m curve: handover error %.1f mm, gap between hoists %.1f mm, cart to shuffler %.0f mm sideways" % [control.supply_error * 1000.0, control.supply_gap * 1000.0, control.shuffler_offset * 1000.0])
		control.cancel_supply()
	control.follow = false
	control.path.queue_free()
	rig.set_process(false)
	control.clear_ring()
	control.queue_free()


## Launch rig: root pose_* extras name real joints inside their limits, and the soles stay put along each track.
func _test_pose_tracks(rig: TBMRig) -> void:
	var top: Dictionary = {}
	for n: Node in rig.find_children("*", "Node3D", true, false):
		if TBMRig.extras_of(n).has("pose_planted"):
			top = TBMRig.extras_of(n)
	var worst: float = 0.0
	for key: String in top:
		if not key.begins_with("pose_"):
			continue
		var data: Variant = JSON.parse_string(str(top[key]))
		var poses: Array = data if data is Array else [data]
		var planted: Dictionary[StringName, Vector3] = {}
		for pose: Dictionary in poses:
			rig.reset_pose()
			for j: String in pose:
				_check(rig.has_joint(j) and absf(rig.set_joint(j, pose[j]) - float(pose[j])) < 1e-3, "%s: %s = %s cannot be set" % [key, j, pose[j]])
			for m: StringName in rig.marker_names():
				if String(m).ends_with("_sole"):
					var p: Vector3 = rig.marker(m).global_position
					if planted.has(m):
						worst = maxf(worst, p.distance_to(planted[m]))
						_check(p.distance_to(planted[m]) < 0.02, "%s: %s slides %.3f m" % [key, m, p.distance_to(planted[m])])
					else:
						planted[m] = p
	if not top.is_empty():
		print("  poses: soles move at most %.1f mm over the lift and launch tracks" % (worst * 1000.0))
	rig.reset_pose()


## Run the demo scene itself through its modes, cameras and launch-rig buttons, on a fast clock.
func _test_demo() -> void:
	print("\nDemo.tscn")
	var demo: Node = (load("res://Demo.tscn") as PackedScene).instantiate()
	root.add_child(demo)
	await process_frame
	if not _check("VIEWS" in demo, "demo: script does not load"):
		return
	Engine.time_scale = 20.0
	for i: int in demo.VIEWS.size():
		demo.set_view(i)
		await process_frame
	var launch: TBMRig = demo.launch
	if launch != null:
		var shield: Vector3 = demo.rig.global_position
		await demo.play_launch("pose_launch_track", 6.0)
		_check(absf(launch.get_joint(&"Cradle_tilt") + 16.0) < 0.01, "demo: launch tilt ends at %.2f deg" % launch.get_joint(&"Cradle_tilt"))
		await demo.play_launch("pose_launch_track", 6.0)
		_check(absf(launch.get_joint(&"Cradle_tilt")) < 0.01, "demo: launch tilt does not play back")
		demo._launch_push()
		var t0: int = Time.get_ticks_msec()
		while launch.is_moving(&"Cradle_push") and Time.get_ticks_msec() - t0 < 8000:
			await process_frame
		await process_frame
		_check(absf(demo.rig.global_position.z - shield.z - 6.0) < 0.05, "demo: carriage moved the shield %.2f m, expected 6" % (demo.rig.global_position.z - shield.z))
		demo._launch_push()
		demo._launch_trailer()
		await process_frame
		_check(launch.is_moving(&"Trailer_drive"), "demo: trailer does not start")
	demo.set_view(0)
	demo._flip("tunnel")
	demo._flip("cutaway")
	demo._flip("mine")
	for _i: int in 20:
		await process_frame
	_check(demo.control.follow and demo.control.hinge_error < HINGE_TOL and demo.control.over_limit.is_empty(), "demo: train does not fit its tunnel: %.3f m, %s" % [demo.control.hinge_error, demo.control.over_limit])
	_check(not (demo.rig.find_part(&"TailSkin") as Node3D).visible, "demo: cutaway leaves the skin on")
	_check(not (demo.rig.find_part(&"LiftLugs") as Node3D).visible, "demo: crane lugs still on in the tunnel")
	demo._flip("tunnel")
	_check((demo.rig.find_part(&"LiftLugs") as Node3D).visible, "demo: crane lugs missing in the hangar")
	Engine.time_scale = 1.0
	demo.queue_free()
	await process_frame
	print("  views, launch tilt and back, carriage push, trailer, tunnel, mining, cutaway")


# ---- small hand-built rig -----------------------------------------------------------------------------------

func _test_synthetic() -> void:
	print("synthetic rig")
	var top: Node3D = Node3D.new()
	top.name = "Top"
	_part(top, "A", Vector3.ZERO, {"joint": "revolute", "axis": [0, 1, 0], "min": -10, "max": 20, "role": "t", "speed": 5})
	_part(top, "B", Vector3.ZERO, {"joint": "continuous", "axis": [1, 0, 0], "mimic": "A", "ratio": -2.0, "offset": 1.0})
	_part(top, "C", Vector3.ZERO, {"joint": "continuous", "axis": [1, 0, 0], "mimic": "B", "ratio": 3.0, "offset": 0.0})
	_part(top, "L1", Vector3.ZERO, {"joint": "continuous", "axis": [1, 0, 0], "mimic": "L2"})
	_part(top, "L2", Vector3.ZERO, {"joint": "continuous", "axis": [1, 0, 0], "mimic": "L1"})
	_part(top, "S", Vector3.ZERO, {"joint": "prismatic", "axis": [0, 0, 1], "min": 0, "max": 2, "role": "t"})
	var rig: TBMRig = RigScript.new() as TBMRig
	rig.set_process(false)
	root.add_child(rig)
	rig.adopt(top)
	rig.set_joint(&"A", 4.0)
	_check(is_equal_approx(rig.get_joint(&"C"), (4.0 * -2.0 + 1.0) * 3.0), "mimic chain of two")
	_check(rig.problems.size() == 1, "mimic loop is reported once: %s" % [rig.problems])
	var hits: Array = []
	rig.limit_reached.connect(func(n: StringName, at_max: bool) -> void: hits.append([n, at_max]))
	rig.set_joint(&"A", 0.0)
	rig.move_to(&"A", 50.0)
	rig.step(1.0)
	_check(is_equal_approx(rig.get_joint(&"A"), 5.0), "speed limit: %f after 1 s" % rig.get_joint(&"A"))
	for _i: int in 5:
		rig.step(1.0)
	_check(rig.get_joint(&"A") == 20.0 and hits == [[&"A", true]], "limit signal once: %s" % [hits])
	rig.drive(&"A", -100.0)
	rig.step(2.0)
	_check(is_equal_approx(rig.get_joint(&"A"), 10.0), "drive is held to the joint speed")
	_check(rig.joint_names("t").size() == 2, "joint_names by role")
	rig.free()


func _part(parent: Node3D, part_name: String, pos: Vector3, extras: Dictionary) -> void:
	var n: Node3D = Node3D.new()
	n.name = part_name
	n.position = pos
	n.set_meta("extras", extras)
	parent.add_child(n)
