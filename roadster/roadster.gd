extends Node3D
## Attach to the parent of an instantiated roadster.glb.
## Absolute local articulation controls. No automatic motion or physics.

const CORNERS = ["FL", "FR", "RL", "RR"]
const FRONT_RADIUS_M = 0.342
const REAR_RADIUS_M = 0.36
var joints := {}
var rest := {}
var missing := PackedStringArray()


func _ready() -> void:
    var names := ["Door_L", "Door_R", "Seat_L", "Seat_R", "Yoke", "WingLift", "WingTilt", "SideJet_L", "SideJet_R"]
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


func set_side_jet(side: String, amount: float) -> void:
    var direction := Vector3.RIGHT if side == "L" else Vector3.LEFT
    _pose("SideJet_" + side, Basis.IDENTITY, direction * 0.05 * clampf(amount, 0.0, 1.0))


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
