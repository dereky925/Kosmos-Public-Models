extends Node3D
## Self-contained inspection scene. Import the same hierarchy used in test.gd.
var rig := preload("res://roadster.gd").new()
var camera := Camera3D.new()
var azimuth := 0.556
var elevation := 0.036
var radius := 7.90
var travel := 0.0
var deployed := 0.0
var opened := 0.0
var wing := 0.0
var steer := 0.0
var roll := false
var jets := false
var doors := false
var foil := false
var ready_to_pose := false

var ground: ShaderMaterial
# Azimuth, elevation, radius, focal length in reference pixels, frame height, roll.
# The extra margin keeps the showroom controls clear of the body.
const VIEWS = [
    [1.508002, 0.017398, 18.02708, 3333.123, 580.0, -0.001763],
    [0.543531, 0.050549, 10.08468, 2368.485, 625.0, 0.001671],
    [0.002, 0.032, 14.5, 5505.0, 740.0, 0.0],
    [PI, 0.293, 8.4, 1689.0, 590.0, 0.0],
    [1.5071054, 0.0310434, 20.9003942, 2341.3895379, 390.0, 0.0020623],
    [0.0454161, -0.035, 15.1354905, 5032.2382021, 640.0, 0.0106435],
    [3.0944607, 0.0789403, 23.9129982, 4192.3032053, 380.0, 0.0228056],
]
var preset := 0

func set_view(id: int) -> void:
    get_meta("studio_floor").visible = true
    if elevation < 0: elevation = 0.035
    if preset >= 5: elevation = maxf(elevation, 0.035)
    preset = id
    preload("res://lighting.gd").set_view(self, id)
    if id == 0:
        radius = 7.9
        camera.fov = 23
        return
    var view: Array = VIEWS[id - 1]
    azimuth = view[0]
    elevation = view[1]
    radius = view[2]
    camera.fov = rad_to_deg(2.0 * atan(view[4] / (2.0 * view[3])))


func _ready() -> void:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    if doc.append_from_file("res://roadster.glb", state) != OK:
        push_error("Cannot load roadster.glb")
        return
    rig.add_child(doc.generate_scene(state))
    add_child(rig)
    if not rig.missing.is_empty():
        return
    add_child(camera)
    camera.fov = 23
    camera.far = 160
    get_viewport().msaa_3d = Viewport.MSAA_4X
    ground = preload("res://lighting.gd").setup(rig,camera,self)
    var ui := CanvasLayer.new()
    add_child(ui)
    for row in [["KOSMOS   /   ROADSTER     +     SPACEX", 26, 20],
            ["Drag to orbit    ·    Scroll to zoom    ·    1–4 studio   ·   5–7 event    ·    A / D steer    ·    Space rolls wheels    ·    O doors    ·    W wing    ·    J jets   ·   U underside   ·   R reset", 664, 16]]:
        var label := Label.new()
        label.text = row[0]
        label.position = Vector2(34, row[1])
        label.add_theme_font_size_override("font_size", row[2])
        label.add_theme_color_override("font_shadow_color", Color.BLACK)
        label.mouse_filter = Control.MOUSE_FILTER_IGNORE
        ui.add_child(label)
    ready_to_pose = true

func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
        if preset: set_view(0)
        azimuth -= event.relative.x * 0.008
        elevation = clampf(elevation + event.relative.y * 0.006, -1.55, 1.51)
        get_meta("studio_floor").visible = elevation >= 0
    if event is InputEventMouseButton and event.pressed:
        if preset and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
            set_view(0)
        if event.button_index == MOUSE_BUTTON_WHEEL_UP:
            radius = maxf(2.65, radius - 0.28)
        if event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
            radius = minf(13.0, radius + 0.28)
    if event is InputEventKey and event.pressed and not event.echo:
        match event.keycode:
            KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7: set_view(event.keycode - KEY_1 + 1)
            KEY_SPACE: roll = not roll
            KEY_O: doors = not doors
            KEY_W: foil = not foil
            KEY_U:
                set_view(0)
                elevation = -1.48
                azimuth = PI / 2
                radius = 7.95
                get_meta("studio_floor").visible = false
            KEY_J: jets = not jets
            KEY_R:
                set_view(0)
                roll = false
                doors = false
                jets = false
                foil = false
                travel = 0
                azimuth = 0.556
                elevation = 0.036
                radius = 7.90

func _process(delta: float) -> void:
    if not ready_to_pose:
        return
    var turn := float(Input.is_key_pressed(KEY_A)) - float(Input.is_key_pressed(KEY_D))
    steer = move_toward(steer, 16 * turn, delta * 53)
    travel += delta * 1.4 if roll else 0.0
    opened = move_toward(opened, float(doors), delta * 0.78)
    deployed = move_toward(deployed, float(jets), delta)
    wing = move_toward(wing, float(foil), delta)
    rig.drive(travel, steer)
    ground.set_shader_parameter("lift",deployed * 0.37)
    rig.position.y = deployed * 0.37
    for side in ["L", "R"]:
        rig.set_side_jet(side, deployed)
        rig.set_door(side, smoothstep(0, 1, opened))
    rig.set_wing(wing, 13 * smoothstep(0.3, 1, wing))
    for corner in rig.CORNERS:
        rig.set_lift_jet(corner, deployed)
    rig.set_fans(travel * 2 + deployed * PI)
    for i in range(1, 5):
        rig.set_nozzle(i, 7 * deployed, steer * 0.35)
    var focus := Vector3.UP * ((0.58 if preset else 0.57) + opened * 0.37 + deployed * 0.37)
    camera.position = focus + (radius * (1.0 + opened * 0.6) if preset else radius + opened * 1.48) * Vector3(
        sin(azimuth) * cos(elevation), sin(elevation), cos(azimuth) * cos(elevation))
    camera.look_at(focus)
    if preset: camera.rotate_object_local(Vector3.BACK, VIEWS[preset - 1][5])
