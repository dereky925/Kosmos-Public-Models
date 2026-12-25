extends SceneTree
const Hinges = preload("res://hinges.gd")
var failures := 0

func check(condition: bool, message: String) -> void:
    if not condition:
        push_error(message)
        failures += 1

func _initialize() -> void:
    call_deferred("verify")

func measure(model: Node3D, spec: Dictionary) -> void:
    var start := INF
    var end := -INF
    var span := 0.0
    var diameter := 0.0
    var wing := 0.0
    var textured := 0
    for skin in model.find_children("*", "MeshInstance3D", true, false):
        for part in skin.mesh.get_surface_count():
            var mat = skin.mesh.surface_get_material(part)
            var painted := mat is BaseMaterial3D and mat.albedo_texture != null
            if painted:
                textured += 1
                check(mat.normal_enabled and mat.normal_texture != null, "Missing normal map")
                check(mat.roughness_texture != null and mat.metallic_texture != null, "Missing finish maps")
            var shell: bool = painted and mat.albedo_texture.get_width() == 4096
            for vertex in skin.mesh.surface_get_arrays(part)[Mesh.ARRAY_VERTEX]:
                var p: Vector3 = skin.global_transform * vertex
                start = minf(start,p.z)
                end = maxf(end,p.z)
                # Orthogonal projection onto the two diagonals through the tips.
                var extent := sqrt(2.0)*(absf(p.x)+absf(p.y))
                span = maxf(span,extent)
                if shell:
                    diameter = maxf(diameter,Vector2(p.x,p.y).length()*2)
                if p.z > -.8:
                    wing = maxf(wing,extent)
    check(textured >= 5, "Expected a painted body and separate painted moving surfaces")
    check(absf(end-start-spec.length_m)<.0001,"Length mismatch")
    check(absf(diameter-spec.diameter_m)<.0001,"Body diameter mismatch")
    check(absf(span-spec.span_m)<.0001,"Span mismatch")
    if spec.has("wing_span_m"):
        check(absf(wing-spec.wing_span_m)<.0001,"Centre wing span mismatch")
    print("Visible mesh in mm    %.2f x %.2f    span %.2f" % [(end-start)*1000,diameter*1000,span*1000])

func verify() -> void:
    var count := 0
    for id in ["aim9", "aim7", "aim120", "agm84", "agm65"]:
        var present := ResourceLoader.exists("res://models/"+id+".glb")
        var manifest := FileAccess.file_exists("res://models/"+id+".json")
        check(present == manifest, id+" GLB and manifest must ship together")
        if not present or not manifest:
            continue
        count += 1
        var model: Node3D = load("res://models/"+id+".glb").instantiate()
        root.add_child(model)
        var rig = Hinges.new(model)
        var data = JSON.parse_string(FileAccess.get_file_as_string("res://models/"+id+".json"))
        measure(model,data.nominal)
        check(rig.nodes.size() == data.joints.size(), id+" count")
        check(rig.nodes.size() == (12 if id == "aim9" else 4), id+" expected hinges")
        var totals := 0
        for skin in model.find_children("*","MeshInstance3D",true,false):
            totals += skin.mesh.get_faces().size()/3
            check(skin.get_aabb().size.length() > .005, skin.name+" empty")
        for def in data.joints:
            var key = def.node
            var n: Node3D = rig.nodes[key]
            var a = def.axis
            var p = def.pivot_in_parent
            check(n.position.is_equal_approx(Vector3(p[0],p[1],p[2])), key+" pivot")
            check(n.get_parent().name == def.parent, key+" parent")
            check(n.basis.is_equal_approx(Basis.IDENTITY), key+" rest")
            check(rig.axes[key].is_equal_approx(Vector3(a[0],a[1],a[2])),key+" axis")
            var skin: MeshInstance3D = n.get_node(key+"_Skin")
            var before = skin.global_transform
            var pivot = n.global_position
            var fixed = model.get_node(data.root+"/"+data.root+"_Skin").global_transform
            var bound = skin.get_aabb()
            check(bound.grow(.01).has_point(Vector3.ZERO), key+" detached")
            for sign_value in [-1,1]:
                rig.pose(key, sign_value*rig.preview[key])
                check(n.global_position.is_equal_approx(pivot),key+" pivot shifted")
                check(not before.is_equal_approx(skin.global_transform),key+" no motion")
                check((n.basis*rig.axes[key]).is_equal_approx(rig.axes[key]),key+" axis drift")
                check(fixed.is_equal_approx(model.get_node(data.root+"/"+data.root+"_Skin").global_transform),key+" body moved")
                if key.begins_with("Rolleron"):
                    var wheel: Node3D = rig.nodes["Wheel_"+key.right(1)]
                    var wheel_pivot = wheel.global_position
                    rig.pose(String(wheel.name), 35.0)
                    check(wheel_pivot.is_equal_approx(wheel.global_position),key+" child pivot shifted")
                rig.reset()
                check(before.is_equal_approx(skin.global_transform),key+" reset")
        print("%s    %s joints    %s triangles" % [id,rig.nodes.size(),totals])
        model.free()
    check(count > 0, "No models found")
    print("Verification failures = ",failures)
    quit(int(failures>0))
