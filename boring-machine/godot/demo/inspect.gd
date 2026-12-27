extends Node3D
## Inspect one joint: everything it does not move turns ghostly, its pivot, axis and range are drawn, and it swings
## between its limits. Up/Down pick a joint, X toggles isolation, Escape or I returns to the demo.
## godot --path godot res://Inspect.tscn -- --joint=Erector_rotate [--asset=launch] [--shot]

var rig: TBMRig = TBMRig.new()
var stage: Stage = Stage.new()
var camera: OrbitCamera = OrbitCamera.new()
var isolate: bool = true
var current: StringName = &""

var _gizmo: Node3D = Node3D.new()
var _tree: Tree = Tree.new()
var _title: Label
var _filter: LineEdit = LineEdit.new()
var _items: Dictionary[StringName, TreeItem] = {}
var _phase: float = 0.0
var _span: Vector2 = Vector2(-30, 30)
var _asset: String = "tbm"
var _shot: bool = false


func _ready() -> void:
	var want: StringName = &"Artic_yaw"
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--joint="):
			want = StringName(a.trim_prefix("--joint="))
		elif a.begins_with("--asset="):
			_asset = a.trim_prefix("--asset=")
		_shot = _shot or a.begins_with("--shot")
	add_child(stage)
	add_child(rig)
	add_child(camera)
	_build_ui()
	_load(_asset, want)
	if _shot:
		_phase = 0.21
		await get_tree().create_timer(0.8).timeout
		await RenderingServer.frame_post_draw
		var dir: String = ProjectSettings.globalize_path("res://").path_join("../renders/godot").simplify_path()
		DirAccess.make_dir_recursive_absolute(dir)
		get_viewport().get_texture().get_image().save_png(dir.path_join("inspect_%s.png" % current))
		get_tree().quit()


func _load(asset: String, want: StringName) -> void:
	_asset = asset
	if _gizmo.get_parent() != null:
		_gizmo.get_parent().remove_child(_gizmo)
	rig.load_model("res://assets/%s.glb" % asset)
	rig.position.y = Stage.FLOOR_Y if asset == "launch" else 0.0
	_fill_list()
	var names: Array[StringName] = rig.joint_names()
	if not names.is_empty():
		select(want if rig.has_joint(want) else names[0])


func select(joint_name: StringName) -> void:
	rig.reset_pose()
	current = joint_name
	_phase = 0.0
	var i: Dictionary = rig.joint_info(joint_name)
	var node: Node3D = i["node"]
	_span = Vector2(-60, 60) if i["kind"] == "continuous" else Vector2(i["min"], i["max"])
	# A follower is swung by moving the joint at the head of its chain.
	var lead: Dictionary = _lead(i)
	if lead["name"] != i["name"]:
		_span = Vector2(-60, 60) if lead["kind"] == "continuous" else Vector2(lead["min"], lead["max"])
	var box: AABB = _bounds(node)
	_ghost(node)
	_draw_gizmo(i, node, box)
	var centre: Vector3 = box.get_center() if box.size != Vector3.ZERO else node.global_position
	var size: float = clampf(box.size.length(), 0.35, 14.0)
	var local: Vector3 = centre if box.size.length() < 14.0 else node.global_position
	camera.frame(rig, rig.to_local(local + Vector3(0.85, 0.45, 0.65).normalized() * size * 1.55), rig.to_local(local), 40.0, _shot)
	if _items.has(joint_name):
		_items[joint_name].select(0)
		_tree.scroll_to_item(_items[joint_name])


func _lead(i: Dictionary) -> Dictionary:
	while i["mimic"] != &"":
		i = rig.joint_info(i["mimic"])
	return i


func _process(delta: float) -> void:
	if current == &"":
		return
	if not _shot:
		_phase = fposmod(_phase + delta / 5.0, 1.0)
	# 0 -> max -> 0 -> min -> 0, easing at the ends
	var w: float = sin(_phase * TAU)
	var i: Dictionary = rig.joint_info(current)
	rig.set_joint(_lead(i)["name"], w * _span.y if w > 0.0 else -w * _span.x)
	var unit: String = "m" if i["kind"] == "prismatic" else "deg"
	var limits: String = "no limits" if i["kind"] == "continuous" else "%s to %s %s" % [String.num(i["min"], 3), String.num(i["max"], 3), unit]
	var follows: String = "\nfollows %s x %s" % [i["mimic"], String.num(i["ratio"], 4)] if i["mimic"] != &"" else ""
	_title.text = "%s\n%s, %s\naxis %s   role %s%s\nnow %.3f %s" % [current, i["kind"], limits, _short(i["axis"]), i["role"], follows, rig.get_joint(current), unit]


static func _short(v: Vector3) -> String:
	return "(%s, %s, %s)" % [String.num(v.x, 2), String.num(v.y, 2), String.num(v.z, 2)]


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"next_joint", true) or event.is_action_pressed(&"prev_joint", true):
		var names: Array = _items.keys()
		if not names.is_empty():
			var step: int = 1 if event.is_action(&"next_joint") else -1
			select(names[posmod(names.find(current) + step, names.size())])
	elif event.is_action_pressed(&"isolate"):
		isolate = not isolate
		_ghost(rig.joint_info(current)["node"])
	elif event.is_action_pressed(&"inspect") or event.is_action_pressed(&"ui_cancel"):
		get_tree().change_scene_to_file("res://Demo.tscn")


func _ghost(node: Node3D) -> void:
	for m: Node in rig.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = m as MeshInstance3D
		var moves: bool = node.is_ancestor_of(mi)
		mi.transparency = 0.0 if moves or not isolate else 0.90
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if moves or not isolate else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _bounds(node: Node3D) -> AABB:
	var out: AABB = AABB()
	for m: Node in node.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
		out = b if out.size == Vector3.ZERO else out.merge(b)
	return out


## Pivot ball, axis arrow (red, positive direction) and the swept range (yellow), fixed in the joint's parent frame.
func _draw_gizmo(i: Dictionary, node: Node3D, box: AABB) -> void:
	for c: Node in _gizmo.get_children():
		c.queue_free()
	if _gizmo.get_parent() != null:
		_gizmo.get_parent().remove_child(_gizmo)
	node.get_parent().add_child(_gizmo)
	_gizmo.transform = node.transform
	var r: float = clampf(box.size.length() * 0.28, 0.12, 3.0)
	var axis: Vector3 = i["axis"]
	var prismatic: bool = i["kind"] == "prismatic"
	var tip: Vector3 = axis * r * 1.2
	_line([-axis * r * 0.8, tip], r * 0.018, Color(1.0, 0.12, 0.08))
	_cone(tip, axis, r * 0.06, r * 0.20, Color(1.0, 0.12, 0.08))
	var ball: SphereMesh = SphereMesh.new()
	ball.radius = r * 0.055
	ball.height = r * 0.11
	_mesh(ball, Color(1, 1, 1), Transform3D.IDENTITY)
	var pts: Array[Vector3] = []
	var side: Vector3 = axis.cross(Vector3.UP if absf(axis.y) < 0.9 else Vector3.BACK).normalized()
	if prismatic:
		pts = [side * r * 0.25 + axis * float(i["min"]), side * r * 0.25 + axis * float(i["max"])]
	else:
		var lo: float = 0.0 if i["kind"] == "continuous" else i["min"]
		var hi: float = 330.0 if i["kind"] == "continuous" else i["max"]
		for k: int in 49:
			pts.append(side.rotated(axis, deg_to_rad(lerpf(lo, hi, k / 48.0))) * r)
		if i["kind"] != "continuous":
			_line([Vector3.ZERO, pts[0]], r * 0.007, Color(1.0, 0.75, 0.05))
			_line([Vector3.ZERO, pts[-1]], r * 0.007, Color(1.0, 0.75, 0.05))
	_line(pts, r * 0.013, Color(1.0, 0.75, 0.05))
	if pts.size() > 2:
		_cone(pts[-1], (pts[-1] - pts[-2]).normalized(), r * 0.04, r * 0.12, Color(1.0, 0.75, 0.05))


func _line(pts: Array[Vector3], radius: float, c: Color) -> void:
	for k: int in pts.size() - 1:
		var d: Vector3 = pts[k + 1] - pts[k]
		if d.length() < 1e-5:
			continue
		var cyl: CylinderMesh = CylinderMesh.new()
		cyl.top_radius = radius
		cyl.bottom_radius = radius
		cyl.height = d.length()
		cyl.radial_segments = 8
		cyl.rings = 1
		_mesh(cyl, c, Transform3D(Basis(TBMRig._arc(Vector3.UP, d.normalized())), (pts[k] + pts[k + 1]) / 2.0))


func _cone(at: Vector3, dir: Vector3, radius: float, height: float, c: Color) -> void:
	var cone: CylinderMesh = CylinderMesh.new()
	cone.top_radius = 0.0
	cone.bottom_radius = radius
	cone.height = height
	_mesh(cone, c, Transform3D(Basis(TBMRig._arc(Vector3.UP, dir)), at + dir * height / 2.0))


func _mesh(mesh: Mesh, c: Color, at: Transform3D) -> void:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.no_depth_test = true  # always readable through the part
	m.render_priority = 10
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.transform = at
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_gizmo.add_child(mi)


func _build_ui() -> void:
	var ui: CanvasLayer = CanvasLayer.new()
	add_child(ui)
	var left: PanelContainer = PanelContainer.new()
	left.add_theme_stylebox_override("panel", JointPanel.box(Color(0.07, 0.08, 0.09, 0.88), 12))
	left.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	left.offset_left = 16
	left.offset_right = 376
	left.offset_top = 16
	left.offset_bottom = -16
	ui.add_child(left)
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 8)
	left.add_child(col)
	var pick: OptionButton = OptionButton.new()
	for n: String in ["tbm", "launch"]:
		if ResourceLoader.exists("res://assets/%s.glb" % n):
			pick.add_item(n)
			if n == _asset:
				pick.select(pick.item_count - 1)
	pick.focus_mode = Control.FOCUS_NONE
	pick.item_selected.connect(func(k: int) -> void: _load(pick.get_item_text(k), &""))
	col.add_child(pick)
	_filter.placeholder_text = "Filter joints"
	_filter.text_changed.connect(func(_t: String) -> void: _fill_list())
	_filter.text_submitted.connect(func(_t: String) -> void: _filter.release_focus())
	col.add_child(_filter)
	_tree.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_tree.hide_root = true
	_tree.focus_mode = Control.FOCUS_NONE
	_tree.item_selected.connect(func() -> void:
		var n: StringName = _tree.get_selected().get_metadata(0)
		if n != current:
			select(n))
	col.add_child(_tree)
	col.add_child(JointPanel.text_label("Up, Down   next joint      X   isolate\nDrag   orbit      I or Esc   back to the demo", 13, Color(0.62, 0.67, 0.72)))
	var info: PanelContainer = PanelContainer.new()
	info.add_theme_stylebox_override("panel", JointPanel.box(Color(0.07, 0.08, 0.09, 0.80), 12))
	info.position = Vector2(392, 16)
	_title = JointPanel.text_label("", 16, Color(0.93, 0.94, 0.95))
	info.add_child(_title)
	ui.add_child(info)


func _fill_list() -> void:
	_tree.clear()
	_items.clear()
	var root: TreeItem = _tree.create_item()
	for n: StringName in rig.joint_names():
		if _filter.text != "" and not String(n).containsn(_filter.text):
			continue
		var item: TreeItem = _tree.create_item(root)
		item.set_text(0, String(n))
		item.set_metadata(0, n)
		_items[n] = item
