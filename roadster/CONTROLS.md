# Roadster articulation in Godot 4

The GLB uses metres. In Godot, +Y points up, +Z points toward the nose, and +X points to the driver's left. Blender uses +Z up and −Y toward the nose. Left and right refer to a person sitting in the car.

## Set up

1. Copy `roadster.glb` and `roadster.gd` into your Godot project.
2. Add a Node3D named `Roadster` and attach `roadster.gd` to it. Instantiate the GLB as its child. Keep the imported nodes and their initial transforms intact.
3. After the controller enters the scene tree, use its methods from a parent script. Rotate or move the wrapper to align the car with your game.

```gdscript
extends Node3D

var distance_m := 0.0
var fan_angle := 0.0

func _ready() -> void:
    $Roadster.set_wing(1.0, 12.0)
    $Roadster.set_door("L", 0.65)

func _physics_process(delta: float) -> void:
    distance_m += 2.0 * delta
    fan_angle = fposmod(fan_angle + 8.0 * delta, TAU)
    $Roadster.drive(distance_m, 8.0)
    $Roadster.set_fans(fan_angle)
```

The example poses the model in place. For a driving game, use signed travel from your vehicle physics and update the wrapper's world transform independently. This rig supplies visual motion only. Joint travel is illustrative and the controller does no collision checks.

## Controls

Every value is absolute relative to the imported pose. Use corners `FL`, `FR`, `RL`, `RR` and sides `L`, `R`. Nozzle and fan numbers run from 1 through 4. Blend the inputs over time for smooth deployment.

| Call | Local motion in Godot |
|---|---|
| `drive(distance_m, steer_deg)` | All wheels roll about +X using a 0.342 m front radius and 0.36 m rear radius. Positive distance means forward. Front wheels steer about +Y, positive to the left. Rear steer and compression reset to zero. The yoke turns four degrees per degree of steering. |
| `set_wheel(corner, roll_rad, steer_deg, compression_m)` | Per-wheel override. Suspension moves along +Y, then steering turns about +Y, then the hub spins about +X. The brake caliper stays with the steering knuckle. For individual suspension, call this after `drive` or instead of it. |
| `set_yoke(angle_deg)` | Turns about local −Z on the pitched column. |
| `set_door(side, amount)` | 0 closed to 1 open. Pivots 65° about X, then 27° outward about the longitudinal axis. |
| `set_seat(side, aft_m)` | Slides along −Z, limited to ±0.06 m. |
| `set_wing(amount, pitch_deg)` | 0 to 1 raises the carrier 0.165 m and moves it 0.12 m aft. The foil pivots 0° to 15° about X. |
| `set_nozzle(index, pitch_deg, yaw_deg)` | Pitch about X followed by yaw about Y, each limited to ±9°. |
| `set_fans(angle_rad)` | Fans rotate alternately around the longitudinal axis. |
| `set_side_jet(side, amount)` | Left or right nose outlet, 0 seated to 1 extended 0.05 m outward. |
| `set_lift_jet(corner, amount)` | 0 retracted to 1 extended by 0.09 m downward. |
| `reset_pose()` | Restores all 33 joint transforms. |

## Verify the export

From the folder containing `project.godot`, `roadster.glb`, `roadster.gd`, and `test.gd`, run

```sh
godot --headless --path . --script test.gd
```

The test loads the GLB directly through GLTFDocument, checks the wheel hierarchy and hub positions, exercises every joint, then verifies that the neutral pose is restored. A passing run prints `Roadster GLB | 33 pivots | 0 failed checks` and exits with status 0.
