extends Node3D
## Self-contained inspection scene. Import the same hierarchy used in test.gd.
var rig := preload("res://roadster.gd").new()
var camera := Camera3D.new()
var azimuth := 0.76
var elevation := 0.24
var radius := 6.3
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
    camera.fov = 33
    get_viewport().msaa_3d = Viewport.MSAA_4X
    camera.environment = Environment.new()
    var env := camera.environment
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("192337")
    env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
    env.sky = Sky.new()
    var sky := ProceduralSkyMaterial.new()
    sky.sky_top_color = Color("5d7194")
    sky.sky_horizon_color = Color("e2e8f1")
    sky.ground_horizon_color = Color("8d98aa")
    sky.ground_bottom_color = Color("343c48")
    sky.sun_angle_max = 0.0
    sky.sky_energy_multiplier = 0.63
    sky.ground_energy_multiplier = 0.55
    env.sky.sky_material = sky
    env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
    env.tonemap_mode = Environment.TONE_MAPPER_ACES
    for angle in [Vector3(-49, 32, 0), Vector3(-28, -142, 0)]:
        var key := DirectionalLight3D.new()
        add_child(key)
        key.rotation_degrees = angle
        key.shadow_enabled = angle.y > 0
        key.light_energy = 0.83 if key.shadow_enabled else 0.38
    var floor_mesh := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(2200, 2200)
    floor_mesh.mesh = plane
    var mat := StandardMaterial3D.new()
    mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
    mat.albedo_color = Color("252830")
    floor_mesh.material_override = mat
    add_child(floor_mesh)
    var ui := CanvasLayer.new()
    add_child(ui)
    for row in [["KOSMOS   /   ROADSTER     +     SPACEX", 26, 20],
            ["Drag to orbit    ·    Scroll to zoom    ·    A / D steer    ·    Space rolls wheels    ·    O doors    ·    W wing    ·    J jets    ·    R reset", 664, 16]]:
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
        azimuth -= event.relative.x * 0.008
        elevation = clampf(elevation + event.relative.y * 0.006, 0.035, 1.51)
    if event is InputEventMouseButton and event.pressed:
        if event.button_index == MOUSE_BUTTON_WHEEL_UP:
            radius = maxf(2.65, radius - 0.28)
        if event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
            radius = minf(10.0, radius + 0.28)
    if event is InputEventKey and event.pressed and not event.echo:
        match event.keycode:
            KEY_SPACE: roll = not roll
            KEY_O: doors = not doors
            KEY_W: foil = not foil
            KEY_J: jets = not jets
            KEY_R:
                roll = false
                doors = false
                jets = false
                foil = false
                travel = 0
                azimuth = 0.76
                elevation = 0.24
                radius = 6.3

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
    rig.position.y = deployed * 0.31
    for side in ["L", "R"]:
        rig.set_door(side, smoothstep(0, 1, opened))
    rig.set_wing(wing, 13 * smoothstep(0.3, 1, wing))
    for corner in rig.CORNERS:
        rig.set_lift_jet(corner, deployed)
    rig.set_fans(travel * 2 + deployed * PI)
    for i in range(1, 5):
        rig.set_nozzle(i, 7 * deployed, steer * 0.35)
    var focus := Vector3.UP * (0.57 + opened * 0.31 + deployed * 0.31)
    camera.position = focus + (radius + opened * 0.84) * Vector3(
        sin(azimuth) * cos(elevation), sin(elevation), cos(azimuth) * cos(elevation))
    camera.look_at(focus)
