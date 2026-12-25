extends RefCounted
const STUDIO = preload("res://studio.gdshader")

static func finish(kind: int, tint := Color.WHITE) -> ShaderMaterial:
    var result := ShaderMaterial.new()
    result.shader = STUDIO
    result.set_shader_parameter("finish",kind)
    result.set_shader_parameter("pigment",Vector3(tint.r,tint.g,tint.b))
    return result

static func setup(rig: Node3D, camera: Camera3D, stage: Node3D) -> ShaderMaterial:
    camera.environment = Environment.new()
    camera.environment.background_mode = Environment.BG_COLOR
    camera.environment.background_color = Color("141416")
    var coatings := {}
    for item in rig.find_children("*","MeshInstance3D",true,false):
        for i in item.mesh.get_surface_count():
            var mat: StandardMaterial3D = item.mesh.surface_get_material(i)
            if not mat:
                continue
            var key := mat.resource_name
            if not coatings.has(key):
                var kind := 0
                var tint := mat.albedo_color
                match key:
                    "Alloy": kind = 1
                    "Solar glass": kind = 2
                    "Tail | running light": kind = 3
                    "DRL","Lamp phosphor": kind = 4
                    "Wheels | Satin": tint = Color("565459")
                    "Wheels | Tire": tint = Color("19191d")
                    "Wheels | Diamond cut": tint = Color("a6a5ab")
                    "Wheels | Black chrome": tint = Color("212029")
                    "Basalt": tint = Color("16161c")
                    "Gasket": tint = Color("08080b")
                    "Tail | garnet": tint = Color("750016")
                    "Tail | smoked glass": tint = Color("13121a")
                    "Carbon": tint = Color("30333f")
                coatings[key] = finish(kind,tint)
                if mat.albedo_texture:
                    coatings[key].set_shader_parameter("surface_map",mat.albedo_texture)
                    coatings[key].set_shader_parameter("has_map",true)
                    if kind == 0:
                        coatings[key].set_shader_parameter("pigment",Vector3.ONE)
            item.set_surface_override_material(i,coatings[key])
    var floor_mesh := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(1000,1000)
    floor_mesh.mesh = plane
    var ground := finish(5)
    floor_mesh.material_override = ground
    stage.add_child(floor_mesh)
    stage.set_meta("studio_floor", floor_mesh)
    # A finite cyclorama continues the floor radiance above the horizon.
    var backdrop := MeshInstance3D.new()
    var shell := SphereMesh.new()
    shell.radius = 64
    shell.height = 128
    backdrop.mesh = shell
    backdrop.material_override = finish(6)
    backdrop.visible = false
    stage.add_child(backdrop)
    stage.set_meta("studio_backdrop", backdrop)
    stage.set_meta("studio_coatings", coatings.values() + [ground,backdrop.material_override])
    return ground

static func set_view(stage: Node3D, view_id: int) -> void:
    var backdrop: MeshInstance3D = stage.get_meta("studio_backdrop")
    backdrop.visible = view_id > 0 and view_id <= 4
    for coating in stage.get_meta("studio_coatings"):
        coating.set_shader_parameter("reference_view",view_id)
