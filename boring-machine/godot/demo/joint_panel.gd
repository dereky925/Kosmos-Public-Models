class_name JointPanel
extends PanelContainer
## Side panel: action buttons on top, then one slider per user joint of every rig, grouped by role.

const WIDTH: float = 400.0

var actions: GridContainer = GridContainer.new()
var _list: VBoxContainer = VBoxContainer.new()
var _rows: Array[Dictionary] = []   ## {rig, joint, slider, label, drive, unit}
var _busy: bool = false


func _init() -> void:
	custom_minimum_size.x = WIDTH
	set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	offset_left = -WIDTH - 16
	offset_right = -16
	offset_top = 16
	offset_bottom = -16
	add_theme_stylebox_override("panel", box(Color(0.07, 0.08, 0.09, 0.88), 14))
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	add_child(col)
	actions.columns = 2
	actions.add_theme_constant_override("h_separation", 6)
	actions.add_theme_constant_override("v_separation", 6)
	col.add_child(actions)
	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	col.add_child(scroll)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_list.add_theme_constant_override("separation", 2)
	var pad: MarginContainer = MarginContainer.new()  # keeps the values clear of the scroll bar
	pad.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pad.add_theme_constant_override("margin_right", 12)
	pad.add_child(_list)
	scroll.add_child(pad)


static func box(c: Color, margin: float) -> StyleBoxFlat:
	var s: StyleBoxFlat = StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(6)
	s.set_content_margin_all(margin)
	return s


func add_action(text: String, toggle: bool, pressed: Callable) -> Button:
	var b: Button = Button.new()
	b.text = text
	b.toggle_mode = toggle
	b.focus_mode = Control.FOCUS_NONE
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_theme_font_size_override("font_size", 14)
	b.add_theme_stylebox_override("normal", box(Color(0.18, 0.20, 0.22), 6))
	b.add_theme_stylebox_override("hover", box(Color(0.25, 0.28, 0.31), 6))
	b.add_theme_stylebox_override("pressed", box(Color(0.72, 0.16, 0.12), 6))
	if toggle:
		b.toggled.connect(pressed)
	else:
		b.pressed.connect(pressed)
	actions.add_child(b)
	return b


func add_rig(rig: TBMRig, title: String) -> void:
	var by_role: Dictionary[String, Array] = {}
	var following: int = 0
	for n: StringName in rig.joint_names():
		var i: Dictionary = rig.joint_info(n)
		if i["mimic"] != &"":
			following += 1
			continue
		var role: String = i["role"] if i["role"] != "" else "other"
		if not by_role.has(role):
			by_role[role] = []
		by_role[role].append(i)
	_list.add_child(text_label("%s: %d joints, %d more follow them" % [title, rig.joint_names().size() - following, following], 13, Color(0.62, 0.67, 0.72)))
	for role: String in by_role:
		var body: VBoxContainer = VBoxContainer.new()
		body.visible = role == "steer"
		var head: Button = Button.new()
		head.text = "%s  (%d)" % [role.replace("_", " ").capitalize(), by_role[role].size()]
		head.alignment = HORIZONTAL_ALIGNMENT_LEFT
		head.focus_mode = Control.FOCUS_NONE
		head.add_theme_font_size_override("font_size", 15)
		head.add_theme_stylebox_override("normal", box(Color(0.14, 0.155, 0.17), 6))
		head.add_theme_stylebox_override("hover", box(Color(0.20, 0.22, 0.24), 6))
		head.pressed.connect(func() -> void: body.visible = not body.visible)
		_list.add_child(head)
		_list.add_child(body)
		var infos: Array = by_role[role]
		var alike: Array = infos.filter(func(i: Dictionary) -> bool: return i["kind"] == infos[0]["kind"] and i["min"] == infos[0]["min"] and i["max"] == infos[0]["max"])
		if alike.size() > 3:
			body.add_child(_row(rig, "Move %d together" % alike.size(), alike))
		for i: Dictionary in infos:
			body.add_child(_row(rig, String(i["name"]).replace("_", " "), [i]))


func _row(rig: TBMRig, title: String, infos: Array) -> Control:
	var first: Dictionary = infos[0]
	var drive: bool = first["kind"] == "continuous"
	var row: HBoxContainer = HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	var name_label: Label = text_label("  " + title, 13, Color(0.85, 0.88, 0.90))
	name_label.custom_minimum_size.x = 172
	name_label.clip_text = true
	row.add_child(name_label)
	var s: HSlider = HSlider.new()
	s.focus_mode = Control.FOCUS_NONE
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var top: float = maxf(float(first["speed"]), 30.0)
	s.step = 0.0
	s.min_value = -top if drive else first["min"]
	s.max_value = top if drive else first["max"]
	s.value = 0.0
	s.value_changed.connect(func(v: float) -> void:
		if _busy:
			return
		for i: Dictionary in infos:
			if drive:
				rig.drive(i["name"], v if absf(v) > top * 0.03 else 0.0)
			else:
				rig.set_joint(i["name"], v))
	row.add_child(s)
	var value: Label = text_label("", 13, Color(0.62, 0.67, 0.72))
	value.custom_minimum_size.x = 66
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row.add_child(value)
	_rows.append({"rig": rig, "joint": first["name"], "slider": s, "label": value, "drive": drive, "unit": "m" if first["kind"] == "prismatic" else "°"})
	return row


## Keep visible sliders in step with joints moved by the demo behaviours.
func refresh() -> void:
	if not visible:
		return
	_busy = true
	for r: Dictionary in _rows:
		var s: HSlider = r["slider"]
		if not s.is_visible_in_tree():
			continue
		var v: float = (r["rig"] as TBMRig).get_joint(r["joint"])
		if r["drive"]:
			(r["label"] as Label).text = "%.0f°" % fposmod(v, 360.0)
		else:
			s.value = v
			(r["label"] as Label).text = ("%.3f m" if r["unit"] == "m" else "%.1f°") % v
	_busy = false


static func text_label(t: String, size: int, c: Color) -> Label:
	var l: Label = Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	return l
