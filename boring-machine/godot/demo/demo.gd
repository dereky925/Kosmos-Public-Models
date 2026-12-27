extends Node3D
## The demo: machine, launch rig, tunnel, hangar, cameras and panel, all built from whatever GLBs are in res://assets.
##
## Screenshots: godot --path godot -- --shot=hero --shot=erector+ring --shot=train+tunnel [--out=DIR] [--pose=Joint=v,...]
## [--cam=x,y,z>x,y,z>fov]
## Flags after a view name: tunnel, launch, cutaway, bare (no payload), mine, ring, supply, handover, tilt, ui.

enum Mode { HANGAR, TUNNEL, LAUNCH }

## eye and target in metres in the machine's rest frame (+X left, +Y up, +Z forward, face at z = 0); they ride on `on`.
const VIEWS: Array[Dictionary] = [
	{"id": "hero", "name": "Prufrock-4 photo angle", "on": &"FrontShield", "eye": Vector3(10.58, 2.30, 6.82), "at": Vector3(1.40, 0.08, -2.82), "fov": 24.7},
	{"id": "cutterhead", "name": "Cutterhead", "on": &"FrontShield", "eye": Vector3(2.6, 1.0, 7.0), "at": Vector3(0, -0.05, -0.3), "fov": 40.0},
	{"id": "drive", "name": "Main drive and articulation", "on": &"FrontShield", "eye": Vector3(5.2, 2.6, -6.6), "at": Vector3(0, 0.0, -2.9), "fov": 42.0, "cutaway": true},
	{"id": "erector", "name": "Segment erector", "on": &"MidShield", "eye": Vector3(5.6, 1.5, -10.9), "at": Vector3(0, -0.15, -8.3), "fov": 42.0, "cutaway": true},
	{"id": "gantry", "name": "Gantries and hoist", "on": &"Gantry_02_pitch", "eye": Vector3(7.5, 2.6, -17.5), "at": Vector3(0, -0.2, -25.0), "fov": 42.0},
	{"id": "train", "name": "Whole train", "on": &"Gantry_03_pitch", "eye": Vector3(48.0, 21.0, 22.0), "at": Vector3(0, -3.0, -41.0), "fov": 42.0},
	{"id": "rear", "name": "Up the train from behind", "on": &"Gantry_08_pitch", "eye": Vector3(0.0, 0.75, -99.5), "at": Vector3(0, -0.1, -84.0), "fov": 60.0},
	{"id": "launch", "name": "Launch cradle", "on": &"", "eye": Vector3(15.5, 4.6, 14.0), "at": Vector3(0, -0.4, -2.5), "fov": 38.0, "mode": Mode.LAUNCH},
]
const SPEEDS: Array[float] = [1.0, 2.0, 5.0, 10.0, 20.0]
const HELP: String = """1-8   camera views
Drag   orbit      Right-drag   pan      Wheel   zoom
W A S D   steer the shield (hangar)
M   mine        R   build a ring        O   auto cycle
T   tunnel      C   cutaway      P   muck and segments
[  ]   slower, faster hydraulics      Backspace   rest pose
I   inspect one joint      Tab   panel      H   hide keys      F12   screenshot"""

var rig: TBMRig = TBMRig.new()
var launch: TBMRig
var control: TBMController = TBMController.new()
var tunnel: LinedTunnel = LinedTunnel.new()
var stage: Stage = Stage.new()
var camera: OrbitCamera = OrbitCamera.new()
var panel: JointPanel = JointPanel.new()
var segments: LiningSegments = LiningSegments.new()
var mode: Mode = Mode.HANGAR
var cutaway: bool = false
var payload: bool = true

var _ui: CanvasLayer = CanvasLayer.new()
var _status: Label
var _help: PanelContainer
var _toggles: Dictionary[String, Button] = {}
var _rest: Dictionary[StringName, Vector3] = {}
var _lamps: Array[OmniLight3D] = []
var _speed: int = 2
var _view: String = "Prufrock-4 photo angle"
var _launch_busy: bool = false


func _ready() -> void:
	add_child(stage)
	add_child(rig)
	if not rig.load_model("res://assets/tbm.glb"):
		push_error("Run sync_assets.sh to put a model in godot/assets.")
	rig.speed_scale = SPEEDS[_speed]
	for v: Dictionary in VIEWS:
		var n: Node3D = rig.find_part(v["on"])
		_rest[v["on"]] = n.global_position if n != null else Vector3.ZERO
	stage.build_stands(segments)
	add_child(tunnel)
	tunnel.build(segments)
	tunnel.visible = false
	if FileAccess.file_exists("res://assets/launch.glb") or ResourceLoader.exists("res://assets/launch.glb"):
		launch = TBMRig.new()
		add_child(launch)
		launch.load_model("res://assets/launch.glb")
		launch.position.y = Stage.FLOOR_Y
		launch.visible = false
	control.rig = rig
	control.path = tunnel
	control.make_segment = segments.make
	add_child(control)
	_add_lamps()
	add_child(camera)
	_build_ui()
	set_view(0, true)
	var shots: PackedStringArray = []
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			shots.append(a.trim_prefix("--shot="))
	if not shots.is_empty():
		_take_shots(shots)


func _process(_delta: float) -> void:
	if mode == Mode.HANGAR and get_viewport().gui_get_focus_owner() == null:
		var x: float = Input.get_axis(&"steer_right", &"steer_left")
		var y: float = Input.get_axis(&"steer_down", &"steer_up")
		if x != 0.0 or y != 0.0 or _was_steering:
			control.steer(x, y)
		_was_steering = x != 0.0 or y != 0.0
	if mode == Mode.LAUNCH and launch != null:
		var seat: Node3D = launch.marker(&"Shield_seat")
		if seat != null:
			rig.global_transform = seat.global_transform
	panel.refresh()
	if mode == Mode.TUNNEL:
		tunnel.show_progress(control.rings, control.distance, camera.global_position)
	var where: String = ["Hangar", "Tunnel, face at %.1f m, ring %d" % [control.distance, control.rings], "Launch cradle"][mode]
	_status.text = "%s\n%s\n%s, hydraulics x%d" % [_view, where, control.status, int(rig.speed_scale)]


var _was_steering: bool = false


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and (not event.is_pressed() or event.is_echo()):
		return
	for i: int in VIEWS.size():
		if event.is_action_pressed(&"view_%d" % (i + 1)):
			set_view(i)
	if event.is_action_pressed(&"mine"):
		_flip("mine")
	elif event.is_action_pressed(&"build_ring"):
		build_ring()
	elif event.is_action_pressed(&"auto_cycle"):
		_flip("auto")
	elif event.is_action_pressed(&"toggle_cutaway"):
		_flip("cutaway")
	elif event.is_action_pressed(&"toggle_payload"):
		_flip("payload")
	elif event.is_action_pressed(&"toggle_tunnel"):
		_flip("tunnel")
	elif event.is_action_pressed(&"toggle_ui"):
		panel.visible = not panel.visible
	elif event.is_action_pressed(&"toggle_help"):
		_help.visible = not _help.visible
	elif event.is_action_pressed(&"reset_pose"):
		reset()
	elif event.is_action_pressed(&"faster"):
		set_speed(_speed + 1)
	elif event.is_action_pressed(&"slower"):
		set_speed(_speed - 1)
	elif event.is_action_pressed(&"inspect"):
		get_tree().change_scene_to_file("res://Inspect.tscn")
	elif event.is_action_pressed(&"shot"):
		_save_shot("user://tbm_%d.png" % Time.get_ticks_msec())


func set_view(index: int, instant: bool = false) -> void:
	var v: Dictionary = VIEWS[index]
	_view = v["name"]
	if v.has("mode") and launch != null:
		set_mode(v["mode"])
	elif mode == Mode.LAUNCH:
		set_mode(Mode.HANGAR)
	if v.get("cutaway", false) and not cutaway:
		_flip("cutaway")
	elif not v.get("cutaway", false) and cutaway and index < 2:
		_flip("cutaway")
	var on: Node3D = rig.find_part(v["on"])
	var base: Vector3 = _rest[v["on"]]
	camera.frame(on if on != null else self as Node3D, v["eye"] - base, v["at"] - base, v["fov"], instant)


func set_mode(next: Mode) -> void:
	if next == mode:
		return
	mode = next
	control.cancel_build()
	control.cancel_supply()
	control.follow = false
	rig.reset_pose()
	rig.global_transform = Transform3D.IDENTITY
	tunnel.visible = mode == Mode.TUNNEL
	stage.set_tunnel(mode == Mode.TUNNEL)
	rig.set_role_visible("transport", mode != Mode.TUNNEL)  # crane lugs come off before launch
	stage.stands.visible = mode == Mode.HANGAR
	if launch != null:
		launch.visible = mode == Mode.LAUNCH
	var gantries: Node3D = rig.find_part(&"Gantry_01_yaw")
	if gantries != null:
		gantries.visible = mode != Mode.LAUNCH  # only the shield goes on the cradle
	for l: OmniLight3D in _lamps:
		l.visible = mode == Mode.TUNNEL or cutaway
	if mode == Mode.TUNNEL:
		control.start_on_path(150.0)
	else:
		control.clear_ring()
	_toggles["tunnel"].set_pressed_no_signal(mode == Mode.TUNNEL)


func set_speed(index: int) -> void:
	_speed = clampi(index, 0, SPEEDS.size() - 1)
	rig.speed_scale = SPEEDS[_speed]
	control.advance_rate = 0.024 * SPEEDS[_speed]


func build_ring() -> void:
	if mode == Mode.LAUNCH:
		return
	control.build_ring()
	control.supply_cycle()


func reset() -> void:
	control.cancel_build()
	control.cancel_supply()
	control.clear_ring()
	if mode != Mode.TUNNEL:
		rig.reset_pose()
	if launch != null:
		launch.reset_pose()


func _set_cutaway(on: bool) -> void:
	cutaway = on
	rig.set_role_visible("skin", not on)
	for l: OmniLight3D in _lamps:
		l.visible = mode == Mode.TUNNEL or on


func _flip(key: String) -> void:
	_toggles[key].button_pressed = not _toggles[key].button_pressed


## Work lights: the model's own light markers, plus a few inside the shield.
func _add_lamps() -> void:
	for m: StringName in rig.marker_names():
		var e: Dictionary = TBMRig.extras_of(rig.marker(m))
		if e["marker"] == "light" and String(m).right(2).to_int() % 2 == 1:
			_lamps.append(_lamp(rig.marker(m), Vector3(0, -0.15, 0), 1.1, 6.0))
	for spot: Array in [[&"FrontShield", Vector3(0.9, 0.9, -2.6)], [&"MidShield", Vector3(-0.9, 1.1, -2.6)], [&"MidShield", Vector3(0.9, 1.1, -7.0)]]:
		var n: Node3D = rig.find_part(spot[0])
		if n != null:
			_lamps.append(_lamp(n, spot[1], 1.3, 5.0))
	for l: OmniLight3D in _lamps:
		l.visible = false


func _lamp(parent: Node3D, at: Vector3, energy: float, span: float) -> OmniLight3D:
	var l: OmniLight3D = OmniLight3D.new()
	l.position = at
	l.light_energy = energy
	l.omni_range = span
	l.light_color = Color(1.0, 0.96, 0.90)
	l.light_specular = 0.3
	parent.add_child(l)
	return l


# ---- launch rig ---------------------------------------------------------------------------------------------

## Play a root "pose_*" extra of the launch rig. Tracks are lists of keys, walked one by one so the feet stay planted.
func play_launch(pose_key: String, seconds: float = 6.0) -> void:
	if launch == null or _launch_busy:
		return
	set_view(7)
	var keys: Array = _launch_keys(pose_key)
	if keys.is_empty():
		return
	_launch_busy = true
	var joints: Array[StringName] = []
	for k: Dictionary in keys:
		for j: String in k:
			if launch.has_joint(j) and not joints.has(StringName(j)):
				joints.append(StringName(j))
	# Start from where the rig stands: the nearest key, so a track can be entered part-way.
	var best: int = 0
	var best_gap: float = INF
	for i: int in keys.size():
		var gap: float = 0.0
		for j: StringName in joints:
			gap += absf(float(keys[i].get(String(j), 0.0)) - launch.get_joint(j))
		if gap < best_gap:
			best_gap = gap
			best = i
	var route: Array = keys.slice(best)
	if best == keys.size() - 1 and keys.size() > 1:
		route = keys.duplicate()
		route.reverse()  # already at the far end: play it back
	for k: Dictionary in route:
		var from: Dictionary = {}
		for j: StringName in joints:
			from[j] = launch.get_joint(j)
		var t: float = 0.0
		while t < 1.0:
			await get_tree().process_frame
			t = minf(1.0, t + get_process_delta_time() * route.size() / seconds)
			for j: StringName in joints:
				launch.set_joint(j, lerpf(from[j], float(k.get(String(j), from[j])), t))
	_launch_busy = false


func _launch_keys(pose_key: String) -> Array:
	for n: Node in launch.find_children("*", "Node3D", true, false):
		var e: Dictionary = TBMRig.extras_of(n)
		if e.has(pose_key):
			var data: Variant = JSON.parse_string(str(e[pose_key]))
			return data if data is Array else [data]
	return []


func _launch_push() -> void:
	if launch == null or not launch.has_joint(&"Cradle_push"):
		return
	set_view(7)
	launch.speed_scale = 10.0
	launch.move_to(&"Cradle_push", 0.0 if launch.get_joint(&"Cradle_push") > 0.1 else 6.0)


func _launch_trailer() -> void:
	if launch == null or not launch.has_joint(&"Trailer_drive"):
		return
	set_view(7)
	launch.speed_scale = 2.0
	if launch.has_joint(&"Trailer_deck_lift"):
		launch.set_joint(&"Trailer_deck_lift", launch.joint_info(&"Trailer_deck_lift")["min"])  # clear of the bed
	launch.move_to(&"Trailer_drive", 0.0 if absf(launch.get_joint(&"Trailer_drive")) > 0.1 else -16.0)


# ---- UI -----------------------------------------------------------------------------------------------------

func _build_ui() -> void:
	add_child(_ui)
	var top: PanelContainer = PanelContainer.new()
	top.add_theme_stylebox_override("panel", JointPanel.box(Color(0.07, 0.08, 0.09, 0.80), 12))
	top.position = Vector2(16, 16)
	_status = JointPanel.text_label("", 16, Color(0.93, 0.94, 0.95))
	top.add_child(_status)
	_ui.add_child(top)
	_help = PanelContainer.new()
	_help.add_theme_stylebox_override("panel", JointPanel.box(Color(0.07, 0.08, 0.09, 0.80), 12))
	_help.add_child(JointPanel.text_label(HELP, 14, Color(0.85, 0.88, 0.90)))
	_help.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_help.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_help.offset_left = 16
	_help.offset_bottom = -16
	_ui.add_child(_help)
	_ui.add_child(panel)
	_toggles["mine"] = panel.add_action("Mine", true, control.set_mining)
	panel.add_action("Build ring", false, build_ring)
	_toggles["auto"] = panel.add_action("Auto cycle", true, func(on: bool) -> void:
		control.auto_cycle = on
		if on and mode != Mode.TUNNEL:
			set_mode(Mode.TUNNEL)
		if on != control.mining:
			_flip("mine"))
	_toggles["tunnel"] = panel.add_action("Tunnel", true, func(on: bool) -> void:
		if mode == Mode.LAUNCH:
			set_view(0)
		set_mode(Mode.TUNNEL if on else Mode.HANGAR))
	_toggles["cutaway"] = panel.add_action("Cutaway", true, _set_cutaway)
	_toggles["payload"] = panel.add_action("Muck and segments", true, func(on: bool) -> void:
		payload = on
		rig.set_role_visible("payload", on))
	_toggles["payload"].set_pressed_no_signal(true)
	_toggles["clay"] = panel.add_action("Clay", true, func(on: bool) -> void: rig.set_dirt(0.75 if on else 0.0))
	panel.add_action("Rest pose", false, reset)
	panel.add_action("Inspect a joint", false, func() -> void: get_tree().change_scene_to_file("res://Inspect.tscn"))
	panel.add_rig(rig, "Machine")
	if launch != null:
		panel.add_action("Cradle: raise", false, play_launch.bind("pose_lift_track"))
		panel.add_action("Cradle: launch tilt", false, play_launch.bind("pose_launch_track"))
		panel.add_action("Cradle: plant legs", false, play_launch.bind("pose_planted", 3.0))
		panel.add_action("Cradle: stow legs", false, play_launch.bind("pose_stowed", 3.0))
		panel.add_action("Cradle: push shield", false, _launch_push)
		panel.add_action("Trailer: drive out", false, _launch_trailer)
		panel.add_rig(launch, "Launch rig")


# ---- screenshots --------------------------------------------------------------------------------------------

func _take_shots(shots: PackedStringArray) -> void:
	var dir: String = ProjectSettings.globalize_path("res://").path_join("../renders/godot").simplify_path()
	var pose: Dictionary = {}
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			dir = a.trim_prefix("--out=")
		elif a.begins_with("--pose="):
			for kv: String in a.trim_prefix("--pose=").split(","):
				pose[kv.get_slice("=", 0)] = kv.get_slice("=", 1).to_float()
	DirAccess.make_dir_recursive_absolute(dir)
	for spec: String in shots:
		var flags: PackedStringArray = spec.split("+")
		var index: int = 0
		for i: int in VIEWS.size():
			if VIEWS[i]["id"] == flags[0]:
				index = i
		if VIEWS[index].get("mode", Mode.HANGAR) != Mode.LAUNCH:
			set_mode(Mode.TUNNEL if "tunnel" in flags else Mode.HANGAR)
		set_view(index, true)
		if _toggles["cutaway"].button_pressed != ("cutaway" in flags or VIEWS[index].get("cutaway", false)):
			_flip("cutaway")
		if _toggles["payload"].button_pressed == ("bare" in flags):
			_flip("payload")
		if _toggles["clay"].button_pressed != ("clay" in flags):
			_flip("clay")
		_ui.visible = "ui" in flags
		for cam: String in OS.get_cmdline_user_args():
			if cam.begins_with("--cam="):  # eye>target>fov in machine rest coordinates
				var c: PackedStringArray = cam.trim_prefix("--cam=").split(">")
				var on: StringName = VIEWS[index]["on"]
				camera.frame(rig.find_part(on), _vec(c[0]) - _rest[on], _vec(c[1]) - _rest[on], c[2].to_float(), true)
		if "tilt" in flags and launch != null:
			launch.set_pose(_launch_keys("pose_launch_track")[-1])
		elif launch != null:
			launch.reset_pose()
		rig.set_pose(pose)
		if "mine" in flags:
			control.set_mining(true)
		if "ring" in flags:  # run the cycle fast to the middle of the third segment
			rig.speed_scale = 60.0
			control.build_ring()
			while not control.status.begins_with("Segment 3 of 6: place"):
				await get_tree().process_frame
			rig.speed_scale = 0.0001
		if "supply" in flags or "handover" in flags:  # stop with a segment on the cart, or between the hoists
			var supply_stop: float = 2.5 if "supply" in flags else INF
			control.supply_cycle()
			rig.speed_scale = 20.0
			while rig.get_joint(&"Transfer_travel") < supply_stop and control.supplying and not (supply_stop == INF and rig.get_joint(&"Hoist_G01_reach") > 0.9):
				await get_tree().process_frame
			rig.speed_scale = 0.0001
		var wait: float = 4.0 if "mine" in flags else 0.35
		await get_tree().create_timer(wait).timeout
		await _save_shot(dir.path_join("%s.png" % spec.replace("+", "_")))
		if "mine" in flags:
			control.set_mining(false)
		if "supply" in flags or "handover" in flags:
			rig.speed_scale = 200.0
			while control.supplying:
				await get_tree().process_frame
			control.cancel_supply()
			set_speed(_speed)
		if "ring" in flags:
			control.cancel_build()
			set_speed(_speed)
			while control.building:
				await get_tree().process_frame
			control.clear_ring()
			rig.reset_pose()
	get_tree().quit()


static func _vec(t: String) -> Vector3:
	var f: PackedFloat64Array = t.split_floats(",")
	return Vector3(f[0], f[1], f[2])


func _save_shot(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)
	print("saved ", path, "  ", Engine.get_frames_per_second(), " fps, ",
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " primitives, ",
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " draws")
