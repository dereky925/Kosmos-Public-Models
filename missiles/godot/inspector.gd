extends Node3D

const Hinges = preload("res://hinges.gd")
const CATALOG = [
    ["aim9", "AIM-9M", "Sidewinder", 2.88],
    ["aim7", "AIM-7M", "Sparrow", 3.66],
    ["aim120", "AIM-120C", "AMRAAM", 3.66],
    ["agm84", "AGM-84", "Harpoon", 3.84],
    ["agm65", "AGM-65", "Maverick", 2.5]
]
const MINT = Color("7ee2ce")
const PAPER = Color("edf2f4")
const FAINT = Color("9baec0")
var items := []
var hud := CanvasLayer.new()
var camera := Camera3D.new()
var model: Node3D
var rig: Hinges
var tabs := []
var heading: Label
var subtitle: Label
var info: Label
var angle: Label
var select := OptionButton.new()
var slider := HSlider.new()
var animate := CheckButton.new()
var marker := MeshInstance3D.new()
var index := 0
var t := 0.0
var yaw := 0.0
var pitch := 0.0
var center := Vector3.ZERO
var zoom := 1.0
var active := ""

func _ready():
    for item in CATALOG:
        if ResourceLoader.exists("res://models/"+item[0]+".glb"):
            items.append(item)
    if items.is_empty():
        push_error("The inspector needs an imported model in res://models/")
        set_process(false)
        set_process_unhandled_input(false)
        return
    var world := WorldEnvironment.new()
    world.environment = Environment.new()
    var env := world.environment
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("111b28")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("cddbef")
    env.ambient_light_energy = .47
    add_child(world)
    add_child(camera)
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.keep_aspect = Camera3D.KEEP_WIDTH
    camera.near = .05
    camera.far = 20
    for light in [[Vector3(4,6,2),Color("fff4e5"),.96],
                  [Vector3(-3,3,-2),Color("b5dcff"),1.3],
                  [Vector3(2,-3,-2),Color("deeaff"),.38]]:
        var sun := DirectionalLight3D.new()
        add_child(sun)
        sun.light_color = light[1]
        sun.light_energy = light[2]
        sun.look_at(-light[0])
    add_child(hud)
    var line := BoxMesh.new()
    line.size = Vector3(.008,.008,1)
    var neon := StandardMaterial3D.new()
    neon.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    neon.albedo_color = MINT
    neon.no_depth_test = true
    neon.render_priority = 2
    line.material = neon
    marker.mesh = line
    add_child(marker)
    caption("K O S M O S     /     A I R   C O L L E C T I O N", 52, 32, 16, MINT)
    heading = caption("", 50, 64, 45, PAPER)
    subtitle = caption("", 53, 133, 18, FAINT)
    for i in items.size():
        var b := Button.new()
        b.text = items[i][1]
        b.toggle_mode = true
        b.pressed.connect(load_item.bind(i))
        place(b, 1397 - (items.size()-i)*139, 61, 129, 52)
        tabs.append(b)
    caption("Drag to orbit     /     Right-drag to pan     /     Scroll to zoom",52,670,18,FAINT)
    var home := Button.new()
    home.text = "Fit view"
    home.pressed.connect(fit)
    place(home,1258,657,130,44)
    var rule := ColorRect.new()
    rule.color = Color("36475a")
    place(rule,52,723,1336,2)
    caption("CONTROL SURFACE",52,747,15,MINT)
    caption("DEFLECTION",399,747,15,MINT)
    select.item_selected.connect(choose)
    place(select,52,780,308,48)
    slider.step = .1
    slider.value_changed.connect(pose)
    place(slider,399,780,497,48)
    angle = caption("",927,789,21,PAPER)
    animate.text = "Sweep"
    animate.button_pressed = true
    animate.toggled.connect(func(_on): t = 0.0)
    place(animate,1072,779,156,49)
    var reset := Button.new()
    reset.text = "Reset"
    reset.pressed.connect(neutral)
    place(reset,1258,779,130,49)
    info = caption("",52,846,16,FAINT)
    load_item(0)

func place(c: Control, x, y, w, h):
    hud.add_child(c)
    c.position = Vector2(x,y)
    c.size = Vector2(w,h)
    c.add_theme_font_size_override("font_size",18)
    if c is BaseButton:
        for state in ["normal","hover","pressed","hover_pressed","focus"]:
            var style := StyleBoxFlat.new()
            style.bg_color = Color("213144") if state == "normal" else Color("2c4d59")
            style.set_corner_radius_all(6)
            style.content_margin_left = 13
            style.content_margin_right = 13
            if state == "focus":
                style.bg_color = Color.TRANSPARENT
                style.set_border_width_all(1)
                style.border_color = MINT
            c.add_theme_stylebox_override(state,style)
        c.add_theme_color_override("font_pressed_color",MINT)
        c.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

func caption(value, x, y, s, color) -> Label:
    var label := Label.new()
    place(label,x,y,0,0)
    label.add_theme_font_size_override("font_size",s)
    label.add_theme_color_override("font_color",color)
    label.text = value
    label.mouse_filter = Control.MOUSE_FILTER_IGNORE
    return label

func load_item(i: int):
    if model: model.free()
    index = i
    for j in tabs.size():
        tabs[j].set_pressed_no_signal(i==j)
    model = load("res://models/"+items[i][0]+".glb").instantiate()
    add_child(model)
    rig = Hinges.new(model)
    heading.text = items[i][2]
    subtitle.text = "%s    /    %02d independent pivots" % [items[i][1],rig.nodes.size()]
    var art = model.get_child(0)
    var mm = art.get_meta("extras", {}).get("envelope_mm", [])
    if mm.size() == 3:
        subtitle.text += "    /    L %s    Ø %s    Span %s mm" % mm
    select.clear()
    select.add_item("All joints")
    var keys := rig.nodes.keys()
    keys.sort()
    for id in keys:
        select.add_item(id)
    fit()
    choose(0)

func fit():
    yaw = .29
    pitch = .26
    center = Vector3.ZERO
    zoom = 1.0
    update_camera()

func update_camera():
    camera.size = items[index][3] * 1.15 / zoom
    camera.position = center + Vector3(cos(yaw)*cos(pitch),sin(pitch),sin(yaw)*cos(pitch))*6.0
    camera.look_at(center)
    camera.v_offset = -.028 * camera.size

func choose(i: int):
    rig.reset()
    t = 0.0
    active = "" if i==0 else select.get_item_text(i)
    var amplitude: float = 100 if active.is_empty() else rig.preview[active]
    slider.min_value = -amplitude
    slider.max_value = amplitude
    marker.visible = i!=0
    if i==0:
        info.text = "Each joint sweeps through its own preview range. Select one joint to display its axis."
    else:
        var ax: Vector3 = rig.axes[active] + Vector3.ZERO
        var node: Node3D = rig.nodes[active]
        info.text = "Local axis   ( %.3f,  %.3f,  %.3f )      /      Parent   %s" % [ax.x,ax.y,ax.z,node.get_parent().name]
        var world_axis := (node.global_basis*ax).normalized()
        marker.position = node.global_position
        marker.look_at(marker.position+world_axis,Vector3.UP if abs(world_axis.y)<.95 else Vector3.RIGHT)
        marker.scale = Vector3(1,1,.36 if active.begins_with("Wheel") else .72)
    show_value(0)

func pose(value: float):
    animate.button_pressed = false
    show_value(value)

func neutral():
    animate.button_pressed = false
    rig.reset()
    show_value(0)

func show_value(value: float):
    slider.set_value_no_signal(value)
    if active.is_empty():
        for id in rig.nodes:
            rig.pose(id, value*.01*rig.preview[id])
        angle.text = "%+.0f%%" % value
    else:
        rig.pose(active,value)
        angle.text = "%+.1f°" % value

func _process(delta):
    if animate.button_pressed:
        t += delta
        show_value(slider.max_value*sin(t*1.65))

func _unhandled_input(e):
    if e is InputEventMouseMotion:
        if e.button_mask & MOUSE_BUTTON_MASK_LEFT:
            yaw += e.relative.x*.009
            pitch = clampf(pitch+e.relative.y*.007,-1.54,1.54)
        elif e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            center += (camera.basis.y*e.relative.y-camera.basis.x*e.relative.x)*camera.size/1440.0
        update_camera()
    if e is InputEventMouseButton and e.pressed:
        if e.button_index == MOUSE_BUTTON_WHEEL_UP: zoom = minf(zoom*1.15,10)
        if e.button_index == MOUSE_BUTTON_WHEEL_DOWN: zoom = maxf(zoom/1.15,.6)
        update_camera()
    if e is InputEventKey and e.pressed and not e.echo:
        if e.keycode >= KEY_1 and e.keycode < KEY_1 + items.size(): load_item(e.keycode-KEY_1)
        if e.keycode == KEY_F: fit()
