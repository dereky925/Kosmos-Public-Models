extends Node3D
## Attach to the parent of an instantiated roadster.glb.
## Absolute local articulation controls. No automatic motion or physics.

const CORNERS = ["FL", "FR", "RL", "RR"]
const FRONT_RADIUS_M = 0.342
const REAR_RADIUS_M = 0.36
var joints := {}
var rest := {}
var missing := PackedStringArray()


# Godot GLTFDocument can omit KHR_materials_clearcoat. Restore it on
# painted surfaces only, leaving user material overrides untouched.
func _apply_paint() -> void:
    var paint: ShaderMaterial
    for item in find_children("*", "MeshInstance3D", true, false):
        if not item.mesh: continue
        for i in item.mesh.get_surface_count():
            var mat := item.mesh.surface_get_material(i) as StandardMaterial3D
            if not mat or mat.resource_name != "Pearl White" or item.get_surface_override_material(i):
                continue
            if not paint:
                paint = ShaderMaterial.new()
                paint.shader = preload("pearl.gdshader")
                var base := mat.albedo_color.srgb_to_linear()
                paint.set_shader_parameter("base_color", Vector3(base.r, base.g, base.b))
                paint.set_shader_parameter("metalness", mat.metallic)
                paint.set_shader_parameter("base_roughness", mat.roughness)
            item.set_surface_override_material(i, paint)


func _ready() -> void:
    _apply_paint()
    var names := ["Door_L", "Door_R", "Seat_L", "Seat_R", "Yoke", "WingLift", "WingTilt"]
    for c in CORNERS:
        for prefix in ["Suspension_", "Steer_", "Spin_", "LiftJet_"]:
            names.append(prefix + c)
    for i in range(1, 5):
        names.append("Nozzle_%d" % i)
        names.append("Fan_%d" % i)
    for key in names:
        var pivot := find_child(key, true, false) as Node3D
        if pivot == null:
            missing.append(key)
        else:
            joints[key] = pivot
            rest[key] = pivot.transform
    if not missing.is_empty():
        push_error("Missing Roadster pivots: " + ", ".join(missing))


func reset_pose() -> void:
    for key in joints:
        joints[key].transform = rest[key]


func _pose(key: String, rotation_basis := Basis.IDENTITY, shift := Vector3.ZERO) -> void:
    var pivot: Node3D = joints[key]
    var neutral: Transform3D = rest[key]
    pivot.transform = neutral * Transform3D(rotation_basis, shift)


func set_wheel(corner: String, roll_rad: float, steer_deg: float, compression_m := 0.0) -> void:
    _pose("Suspension_" + corner, Basis.IDENTITY, Vector3.UP * compression_m)
    _pose("Steer_" + corner, Basis(Vector3.UP, deg_to_rad(steer_deg)))
    _pose("Spin_" + corner, Basis(Vector3.RIGHT, roll_rad))


func set_yoke(angle_deg: float) -> void:
    _pose("Yoke", Basis(Vector3.FORWARD, deg_to_rad(angle_deg)))


func drive(distance_m: float, steer_deg: float) -> void:
    for c in CORNERS:
        var radius := FRONT_RADIUS_M if c.begins_with("F") else REAR_RADIUS_M
        set_wheel(c, fposmod(distance_m / radius, TAU), steer_deg if c.begins_with("F") else 0.0)
    set_yoke(steer_deg * 4.0)


func set_door(side: String, amount: float) -> void:
    var t := clampf(amount, 0.0, 1.0)
    var key := "Door_" + side
    var outward := signf((rest[key] as Transform3D).origin.x)
    var rise := Basis(Vector3.RIGHT, deg_to_rad(65.0 * t))
    var spread := Basis(Vector3.FORWARD, deg_to_rad(outward * 27.0 * t))
    _pose(key, spread * rise)


func set_seat(side: String, aft_m: float) -> void:
    _pose("Seat_" + side, Basis.IDENTITY, Vector3.FORWARD * clampf(aft_m, -0.06, 0.06))


func set_wing(amount: float, pitch_deg: float) -> void:
    _pose("WingLift", Basis.IDENTITY, Vector3(0, 0.165, -0.12) * clampf(amount, 0.0, 1.0))
    _pose("WingTilt", Basis(Vector3.RIGHT, deg_to_rad(clampf(pitch_deg, 0.0, 15.0))))


func set_lift_jet(corner: String, amount: float) -> void:
    _pose("LiftJet_" + corner, Basis.IDENTITY, Vector3.DOWN * 0.09 * clampf(amount, 0.0, 1.0))


func set_nozzle(index: int, pitch_deg: float, yaw_deg: float) -> void:
    var pitch := Basis(Vector3.RIGHT, deg_to_rad(clampf(pitch_deg, -9.0, 9.0)))
    var yaw := Basis(Vector3.UP, deg_to_rad(clampf(yaw_deg, -9.0, 9.0)))
    _pose("Nozzle_%d" % index, yaw * pitch)


func set_fans(angle_rad: float) -> void:
    for i in range(1, 5):
        var sense := -1 if i % 2 else 1
        _pose("Fan_%d" % i, Basis(Vector3.FORWARD, sense * angle_rad))
