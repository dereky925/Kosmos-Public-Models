extends RefCounted

static func install(environment: Environment, sun: DirectionalLight3D) -> ShaderMaterial:
    var material := ShaderMaterial.new()
    material.shader = preload("res://clouds/cumulus.gdshader")
    material.set_shader_parameter("cell_km",Vector2(0.,-16.))
    material.set_shader_parameter("field",preload("res://clouds/field.res"))
    material.set_shader_parameter("to_sun",sun.global_basis.z.normalized())
    var sky := Sky.new()
    sky.process_mode = Sky.PROCESS_MODE_REALTIME
    sky.radiance_size = Sky.RADIANCE_SIZE_256
    sky.sky_material = material
    environment.background_mode = Environment.BG_SKY
    environment.sky = sky
    return material
