# Kosmos Cloud Study · Weather collection

Open CloudStudy.tscn in Godot 4.8 Forward+ and press F6. The standalone project opens it with F5. There are no external dependencies.

| Both scenes | Action |
| --- | --- |
| Left / right arrow | Previous / next formation |
| R | Change the cloud layout |
| [ / ] | Decrease / increase coverage |
| Backspace | Reset coverage and layout |
| Space | Pause time |
| Escape | Quit |

The window title shows the active formation. In CloudStudy, **1** and **2** select daylight and warm evening. **3** places the camera 430 m above the selected layer. **4** places it within the layer's altitude range. Drag with the left mouse button to look around. WASD flies, Q descends and E climbs.

## Formations

| Index | Weather | Base / depth in metres | Appearance |
| --- | --- | --- | --- |
| 0 | Fair cumulus | 1100 / 1250 | Scattered billows with an uneven upper surface |
| 1 | Cirrus | 8400 / 600 | Wind-stretched, translucent high filaments |
| 2 | Altocumulus | 4200 / 530 | Small midlevel cells separated by wave troughs |
| 3 | Stratocumulus | 1200 / 620 | Broken low banks with grey undersides |
| 4 | Low stratus | 480 / 320 | Diffuse overcast with ridge fog |
| 5 | Towering cumulus | 1050 / 4800 | Local rising core with a spreading top |
| 6 | Lenticular | 3100 / 1600 | Stationary stack of smooth lenses |
| 7 | Rain front | 700 / 1800 | Dark bank with a clearing edge, no precipitation particles |
| 8 | Broken cumulus | 1250 / 1450 | Separated tufts underneath high streaks |

## Kosmos Public Models

Copy the clouds folder to the project root, keeping the existing project.godot. Run clouds/CloudRidge.tscn with F6. Keys **1**, **2**, **3** select the original sky, new daylight and new sunset respectively. The adapter uses the Ridge.tscn API from revision 4ee7d42. It falls back to CloudStudy if the ridge is absent. No tree viewer files are replaced.

## Using the sky elsewhere

Copy the folder to res://clouds. Install once after the light is in the tree. Call Weather.apply when the weather changes. The final two arguments set a repeatable layout number and coverage offset.

```gdscript
extends Node3D
const Weather = preload("res://clouds/weather.gd")
var clouds: ShaderMaterial
var clock := 0.0

func _ready():
    clouds = preload("res://clouds/layer.gd").install(
        $WorldEnvironment.environment, $DirectionalLight3D)
    Weather.apply(clouds, 2, 0, 0.0)

func _process(delta):
    clock += delta
    clouds.set_shader_parameter("seconds", clock)
    clouds.set_shader_parameter("to_sun", $DirectionalLight3D.global_basis.z.normalized())
```

## Rendering and limits

The half-resolution sky pass marches through a periodic 128³ field and estimates sunlight attenuation toward the sun. Aerial views use denser, steadier sampling with distance-dependent detail. The thin cirrus layer uses an analytic sheet at 8700 m. It has no volumetric interior. Near-horizontal views inside dense layers can show residual banding. The standalone study uses a procedural distant ground backdrop for camera altitude cues. This is disabled by default on the reusable material.

This sky does not obscure scene geometry, cast shadows on real terrain or include clouds in the reflection cubemap. CloudRidge adjusts direct light and fog per preset. Integrations that use their own lighting can set those independently.

Set steps after applying the weather to control cost. Values from 24 to 56 are typical for surface views. Aerial views automatically increase sample count up to 96. To regenerate field.res with a graphics device, run `godot --path . --script res://clouds/bake.gd`.
