extends Node3D
## Drive any GLB in models/. "-- --shots[=dir]" renders a short scripted run to PNGs and quits.

const MODELS := "res://models"
const HELP := "W/S or up/down  drive     A/D or left/right  steer     Space  brake
Tab  next vehicle     C  camera     Mouse drag / wheel  orbit, zoom     R  reset     H  hide help"

var files: PackedStringArray = []
var current := 0
var vehicle: OverlandVehicle
var camera := Camera3D.new()
var label := Label.new()
var help := Label.new()
var shots := false
var chase := true
var orbit := Vector2(0.6, 0.28)   # yaw from straight behind, pitch
var distance := 6.5
var _cam_yaw := 0.0


static func list_models(dir: String) -> PackedStringArray:
	var out: PackedStringArray = []
	# list_directory resolves imported files, so this also works in an exported build.
	var names := ResourceLoader.list_directory(dir) if dir.begins_with("res://") else PackedStringArray()
	if names.is_empty():
		names = DirAccess.get_files_at(dir)
	for f in names:
		if f.get_extension().to_lower() == "glb":
			out.append(dir.path_join(f))
	out.sort()
	return out


func _ready() -> void:
	_environment()
	add_child(DemoTerrain.new())
	camera.fov = 50
	add_child(camera)
	var ui := CanvasLayer.new()
	add_child(ui)
	for l: Label in [label, help]:
		l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
		l.add_theme_constant_override("outline_size", 6)
		ui.add_child(l)
	label.position = Vector2(20, 16)
	label.add_theme_font_size_override("font_size", 20)
	help.text = HELP
	help.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 20)
	files = list_models(MODELS)
	if files.is_empty():
		label.text = "No .glb files in models/"
		return
	_spawn(0)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shots"):
			shots = true
			_take_shots(arg.get_slice("=", 1) if "=" in arg else "user://shots")


func _environment() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -50, 0)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60
	add_child(sun)
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.30, 0.45, 0.66)
	sm.sky_horizon_color = Color(0.72, 0.76, 0.78)
	sm.ground_horizon_color = Color(0.60, 0.57, 0.50)
	sm.ground_bottom_color = Color(0.30, 0.27, 0.22)
	sky.sky_material = sm
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = true
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)


func _spawn(index: int) -> void:
	current = wrapi(index, 0, files.size())
	if vehicle:
		vehicle.queue_free()
		remove_child(vehicle)
	vehicle = OverlandVehicle.from_file(files[current])
	if vehicle == null:
		label.text = "Cannot rig %s" % files[current].get_file()
		return
	add_child(vehicle)
	vehicle.place(Vector3(0, 0.05, 0))
	vehicle.rig.set_rate("Lidar_Spin", 10 * TAU)   # typical 10 Hz spinning lidar; no-op if absent
	_cam_yaw = 0.0
	for p in vehicle.rig.problems:
		push_warning(p)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		orbit.x -= event.relative.x * 0.006
		orbit.y = clampf(orbit.y + event.relative.y * 0.005, -0.05, 1.45)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			distance = maxf(distance * 0.92, 2.0)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			distance = minf(distance * 1.08, 30.0)
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_TAB:
				if not files.is_empty():
					_spawn(current + 1)
			KEY_R:
				if vehicle:
					vehicle.place(Vector3(0, 0.05, 0))
			KEY_C:
				chase = not chase
			KEY_H:
				help.visible = not help.visible


func _key(a: Key, b: Key) -> float:
	return 1.0 if Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b) else 0.0


func _process(delta: float) -> void:
	if vehicle == null:
		return
	if not shots:
		vehicle.throttle = _key(KEY_W, KEY_UP) - _key(KEY_S, KEY_DOWN)
		vehicle.steer_input = _key(KEY_A, KEY_LEFT) - _key(KEY_D, KEY_RIGHT)
		vehicle.brake_input = _key(KEY_SPACE, KEY_SPACE)
	var yaw := orbit.x
	if chase:   # swing round behind the vehicle; otherwise the camera keeps a world heading
		_cam_yaw = lerp_angle(_cam_yaw, vehicle.global_rotation.y, 1.0 - exp(-3.0 * delta))
		yaw += _cam_yaw
	var target := vehicle.global_position + Vector3.UP * 0.75
	var back := Vector3(sin(yaw + PI) * cos(orbit.y), sin(orbit.y), cos(yaw + PI) * cos(orbit.y))
	camera.position = target + back * distance
	camera.position.y = maxf(camera.position.y, DemoTerrain.height(camera.position.x, camera.position.z) + 0.25)
	camera.look_at(target)
	var travel := ""
	for c in vehicle.rig.corners:
		travel += "  %s %+4.0f" % [c, vehicle.rig.joints["Susp_" + c].value * 1000]
	label.text = "%s   %d/%d\n%.0f mph   steer %+.0f deg\nsuspension mm%s" % [vehicle.name, current + 1,
		files.size(), absf(vehicle.forward_speed()) * 2.23694, rad_to_deg(vehicle.rig.steer), travel]


func _take_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	help.hide()
	for n in files.size():
		_spawn(n)
		vehicle.steer_input = 0.0
		vehicle.throttle = 0.0
		distance = 5.5
		orbit = Vector2(2.5, 0.25)
		await _wait(1.5)
		await _save(dir, "front")
		vehicle.throttle = 0.45
		orbit = Vector2(PI / 2, 0.08)
		while vehicle.position.z < 17.7:
			await get_tree().physics_frame
		await _save(dir, "bumps")
		orbit = Vector2(0.6, 0.28)
		await _wait(0.8)
		await _save(dir, "chase")
		vehicle.place(Vector3(0, 0.05, -5))
		orbit = Vector2(2.3, 0.3)
		vehicle.steer_input = 1.0
		vehicle.throttle = 0.25
		await _wait(2.0)
		await _save(dir, "steer_left")
	get_tree().quit()


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, true).timeout


func _save(dir: String, tag: String) -> void:
	await RenderingServer.frame_post_draw
	var path := dir.path_join("%s_%s.png" % [vehicle.name, tag])
	print("SHOT ", ProjectSettings.globalize_path(path).get_file(), " ", error_string(get_viewport().get_texture().get_image().save_png(path)))
