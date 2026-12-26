extends SceneTree
## godot --headless --path . --script test.gd

var failures := PackedStringArray()


func check(ok: bool, msg: String) -> void:
    if not ok:
        failures.append(msg)
        push_error(msg)


func _initialize() -> void:
    run.call_deferred()


func run() -> void:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_file("res://roadster.glb", state)
    if err != OK:
        push_error("Could not load roadster.glb: " + error_string(err))
        quit(1)
        return
    var model := doc.generate_scene(state)
    if model == null:
        push_error("Could not instantiate roadster.glb")
        quit(1)
        return
    var rig := preload("res://roadster.gd").new()
    rig.add_child(model)
    root.add_child(rig)
    if not rig.missing.is_empty():
        quit(1)
        return
    var painted := 0
    for item in model.find_children("*", "MeshInstance3D", true, false):
        for i in item.mesh.get_surface_count():
            var mat := item.mesh.surface_get_material(i) as StandardMaterial3D
            if not mat or mat.resource_name != "Pearl White": continue
            painted += 1
            check(mat.albedo_color.b > 0.92 and mat.metallic < 0.15, "white base paint")
            var coat := item.get_surface_override_material(i) as ShaderMaterial
            check(coat != null and coat.shader == preload("res://pearl.gdshader"), "pearl coat")
    check(painted > 0, "painted surfaces")
    print("Pearl White surfaces: ", painted)
    var j := rig.joints
    for c in rig.CORNERS:
        var suspension: Node3D = j["Suspension_" + c]
        var steering: Node3D = j["Steer_" + c]
        var spin: Node3D = j["Spin_" + c]
        check(steering.get_parent() == suspension and spin.get_parent() == steering, c + " hierarchy")
        check(steering.find_child("Caliper_" + c, false, false) != null, c + " caliper")
        check(spin.find_child("Tire_" + c, true, false) != null, c + " tire")
        var origin := spin.global_position
        var nose := 1.428 if c.begins_with("F") else -1.428
        var lateral := 0.865 if c.ends_with("L") else -0.865
        check(origin.is_equal_approx(Vector3(lateral, 0.342 if c.begins_with("F") else 0.36, nose)), c + " hub position")
        rig.set_wheel(c, PI * 0.5, 12.0, 0.01)
        check(spin.global_position.is_equal_approx(origin + Vector3.UP * 0.01), c + " hub centering")
        check(spin.basis.y.is_equal_approx(Vector3.BACK), c + " roll")
        check(steering.basis.z.x > 0, c + " steer")
        rig.set_lift_jet(c, 1.0)
        var jet: String = "LiftJet_" + c
        check(j[jet].global_position.x * lateral > 0, jet + " side")
        check(is_equal_approx(j[jet].position.y, rig.rest[jet].origin.y - 0.09), jet + " travel")
    rig.drive(0.342 * PI, 12.0)
    check(j.Spin_FL.basis.y.is_equal_approx(Vector3.DOWN), "front rolling radius")
    rig.drive(0.36 * PI, 12.0)
    check(j.Spin_RR.basis.y.is_equal_approx(Vector3.DOWN), "distance")
    check(j.Steer_RR.basis.is_equal_approx(Basis.IDENTITY), "rear steering")
    check(j.Yoke.basis.y.x > 0, "yoke")
    for side in ["L", "R"]:
        var key: String = "Door_" + side
        rig.set_door(side, 1.0)
        var door: Node3D = j[key]
        var side_sign := 1.0 if side == "L" else -1.0
        check(door.global_position.x * side_sign > 0, key + " side")
        check(door.basis.z.y < -0.75 and door.basis.z.x * door.position.x < 0, key + " opens up and out")
        rig.set_seat(side, 0.03)
        key = "Seat_" + side
        check(j[key].global_position.x * side_sign > 0, key + " side")
        check(is_equal_approx(j[key].position.z, rig.rest[key].origin.z - 0.03), key + " slide")
    rig.set_wing(1.0, 15.0)
    check(j.WingTilt.get_parent() == j.WingLift, "wing hierarchy")
    check(j.WingLift.position.is_equal_approx(rig.rest.WingLift.origin + Vector3(0, 0.165, -0.12)), "wing lift")
    check(j.WingTilt.basis.z.y < -0.25, "wing tilt")
    rig.set_fans(0.5)
    for i in range(1, 5):
        rig.set_nozzle(i, 6.0, 8.0)
        var bell: Node3D = j["Nozzle_%d" % i]
        check(bell.basis.z.y < -0.1 and bell.basis.z.x > 0.1, "nozzle %d" % i)
        var fan: Node3D = j["Fan_%d" % i]
        check((fan.basis.x.y > 0) == (i % 2 == 1), "fan %d" % i)
    rig.reset_pose()
    for key in j:
        check(j[key].transform.is_equal_approx(rig.rest[key]), key + " reset")
    print("Roadster GLB | %d pivots | %d failed checks" % [j.size(), failures.size()])
    quit(0 if failures.is_empty() else 1)
