extends SceneTree
# Rebuild the periodic density field with Godot --script res://clouds/bake.gd
func _initialize():
    var n = FastNoiseLite.new()
    n.seed = 3391
    n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
    n.frequency = 0.032
    n.fractal_type = FastNoiseLite.FRACTAL_FBM
    n.fractal_octaves = 5
    n.fractal_gain = 0.53
    var layers = n.get_seamless_image_3d(128,128,128,false,0.20)
    var field = ImageTexture3D.new()
    var error = field.create(Image.FORMAT_L8,128,128,128,false,layers)
    if error == OK:
        error = ResourceSaver.save(field,"res://clouds/field.res",ResourceSaver.FLAG_COMPRESS)
    print("Density bake: ",error_string(error))
    quit(error)
