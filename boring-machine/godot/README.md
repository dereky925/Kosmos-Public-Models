# TBM in Godot

A Prufrock-4-style tunnel boring machine whose joints are driven from metadata inside the GLB. Needs Godot 4.5 or later, Forward+.

## Open it

```sh
./sync_assets.sh                      # only after a rebuild: copy ../build/*.glb and .json into assets/
Godot --path godot                    # demo; or open project.godot in the editor
Godot --path godot res://Inspect.tscn # one joint at a time
Godot --headless --path godot -s tests/run.gd            # tests, exit code 1 on failure (-- --all: every build/*.glb)
Godot --path godot -- --shot=hero --shot=erector+ring    # PNGs into ../renders/godot, then quits (options: demo/demo.gd)
```

The built models are already in `assets/`. The machine keys are listed on screen.

## Use the model in another project

1. Copy `tbm_rig.gd`, `shaders/belt.gdshader`, `shaders/muck.gdshader` (keep the `res://shaders/` path) and `assets/tbm.glb` **with its `.import` file**.
   Add `tbm_controller.gd` if you want steering, mining, tunnel following and ring building.
2. If you import the GLB yourself, turn off *Nodes > Use Node Type Suffixes* and *Use Name Suffixes*. Otherwise Godot may rename or convert nodes ending in `_wheel`, `_col`, `_loop` and so on.
3. Add a `TBMRig` node and set `model` to the GLB, or make the GLB its child, or set `model_path` (any path on disk also works).

```gdscript
var rig := TBMRig.new()
rig.model = preload("res://assets/tbm.glb")
add_child(rig)
rig.set_joint(&"Artic_yaw", 2.0)              # degrees, now
rig.move_to(&"ThrustJack_01_extend", 1.62)    # metres, at the joint's own speed
rig.drive(&"Cutterhead_spin", 30.0)           # deg/s until drive(..., 0)
```

## Axes and values

- +X vehicle-left, +Y up, +Z forward (digging). Origin: tunnel axis at the cutterhead face. The machine trails to -Z. From Blender: `godot = (x, z, -y)`.
- A joint's `axis` is in its own rest space. Rotation follows the right-hand rule. 0 is the rest pose.
- `revolute` and `continuous` are in degrees, `prismatic` in metres.

## TBMRig

| call | does |
|---|---|
| `set_joint(name, value) -> float` | pose now, clamped to the limits; returns the value reached |
| `move_to(name, value)` | travel there at the joint's `speed` x `speed_scale` |
| `drive(name, velocity)` | constant rate, held to the same speed, until a limit |
| `get_joint(name)`, `has_joint`, `is_moving` | state |
| `joint_names(role = "")`, `joint_info(name)` | discovery: kind, axis, min, max, role, speed, mimic, ratio, node, extras |
| `set_pose({name: value}, instant)`, `reset_pose(instant)` | many at once |
| `set_role_visible("skin" / "payload" / "transport" / any role, bool)` | cutaway, muck and segments, crane lugs |
| `set_dirt(0..1)` | dried clay over the paint, heaviest at the head; 0 removes it (one extra draw per mesh while on) |
| `marker(name)`, `find_part(name)` | attach points and any node |
| `solve_reach(joints, tip, world_point)`, `plan_reach(...)` | inverse kinematics on any set of joints; `plan_reach` only returns the pose |
| `solve_aims()` | point the rams now (done every frame anyway) |
| signals | `limit_reached(name, at_max)`, `target_reached(name)`, `model_loaded` |

Joints with `mimic` follow their source (`ratio * value + offset`, any depth) and cannot be driven. Loops are reported in `problems`.
Every node with `joint = "aim"` (rams, hoses, bellows) points at its `target` after all other joints have moved, whatever its role.
New joints in the GLB need no code: they appear in the rig, the panel, the inspector and the tests.

## TBMController

Set `rig` and, for tunnels, `path` (a Path3D running in the digging direction).

- `steer(yaw, pitch)`: -1 to 1, only while not following a path.
- `set_mining(on)`: belt, screw, then cutterhead spin up; on a path the machine advances until the jacks reach 1.62 m.
- `start_on_path(chainage)`, `place_on_curve(chainage)`: puts the face, the articulation and every gantry hinge on the curve. Check `hinge_error` and `over_limit`. Keep curve radii at 120 m or more.
- `build_ring()`, `supply_cycle()` (stack to shuffler; the next ring starts with that segment), `cancel_build()`, `cancel_supply()`, `auto_cycle`; signals `segment_placed`, `ring_built`, `status_changed`.
- `make_segment`: a `func(slot) -> Node3D` that supplies segments (`demo/segments.gd` takes them from `ring.glb`).

Advance rate and `speed_scale` are sped up for the demo; joint speeds and dimensions come from the model and are estimates.
