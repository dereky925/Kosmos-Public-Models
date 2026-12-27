extends SceneTree
## Entry point: Godot --headless --path godot -s tests/run.gd [-- --all]
## Imports the project first when that has not been done, then runs tests/suite.gd in a fresh process so that
## class names and imported scenes are up to date. Exit code 0 = pass, 1 = fail.


func _initialize() -> void:
	var here: String = ProjectSettings.globalize_path("res://")
	if _needs_import():
		print("importing assets ...")
		var log: Array = []
		OS.execute(OS.get_executable_path(), ["--headless", "--path", here, "--import"], log, true)
	var args: PackedStringArray = ["--headless", "--path", here, "-s", "tests/suite.gd", "--"]
	args.append_array(OS.get_cmdline_user_args())
	var out: Array = []
	var code: int = OS.execute(OS.get_executable_path(), args, out, true)
	print(str(out[0]) if not out.is_empty() else "suite did not start")
	quit(0 if code == 0 else 1)


func _needs_import() -> bool:
	if not FileAccess.file_exists("res://.godot/global_script_class_cache.cfg"):
		return true
	for n: String in ["tbm", "launch", "ring"]:
		var src: String = "res://assets/%s.glb" % n
		if not FileAccess.file_exists(src):
			continue
		var cfg: ConfigFile = ConfigFile.new()
		var made: String = str(cfg.get_value("remap", "path", "")) if cfg.load(src + ".import") == OK else ""
		if made == "" or not FileAccess.file_exists(made) or FileAccess.get_modified_time(made) < FileAccess.get_modified_time(src):
			return true
	return false
