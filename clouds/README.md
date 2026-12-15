# Kosmos Cloud Study · Storms and rainbows

Open CloudStudy.tscn in Godot 4.8 Forward+ and press F6. The standalone project opens it with F5. There are no external dependencies.

| Both scenes | Action |
| --- | --- |
| Left / right arrow | Previous / next formation |
| R | Change the cloud layout |
| [ / ] | Decrease / increase coverage |
| Backspace | Reset coverage and layout |
| Space | Pause time |
| Escape | Quit |

The study starts on a mature cumulonimbus. **Press 7 for the double rainbow, or F to fly through the storm.** Lightning starts off. Enabling it produces isolated bright pulses.

| Storm controls | Action |
| --- | --- |
| F | Start or stop the 45-second accelerated flight in CloudStudy |
| 5 / 6 | Approach the rain curtain / enter the downpour in CloudStudy |
| 7 | Position the sun behind you for a rainbow, enabling rain and bows |
| B | Toggle rainbow scattering |
| L | Toggle occasional lightning and internal illumination |
| P | Toggle the rain curtain and local streaks |
| T | Toggle a 54-second cycle of storm growth and decay |
| Shift | Increase manual flight speed |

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
| 9 | Cumulonimbus | 1300 / 9500 | Updraft, spreading anvil and localized precipitation |
| 10 | Shelf cloud | 1150 / 9600 | Curved low leading edge and a dark rain core |
| 11 | Mammatus | 2400 / 8400 | Hanging pockets below a spreading cloud bank |

Storm heights are approximate. The three storm profiles share a bounded world-space volume. In CloudStudy keys 1–6 track the drifting storm when selected. Afterward the camera can move independently. Manual flight or mouse look cancels the guided path. An optically dense interior can obscure the horizon.

## Kosmos Public Models

Copy the clouds folder to the project root, keeping the existing project.godot. Run clouds/CloudRidge.tscn with F6. Keys **1**, **2**, **3** select the original sky, new daylight and new sunset respectively. Key **7** lines up the double rainbow over the ridge. The adapter uses the Ridge.tscn API from revision 4ee7d42. It falls back to CloudStudy if the ridge is absent. No tree viewer files are replaced.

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

The sky does not obscure foreground geometry or appear in reflections. The aerial terrain is a procedural backdrop with an approximate cell shadow. CloudRidge uses a moving noise decal over the terrain to approximate changing shade, plus weather-specific illumination and fog. The decal is independent of the exact cloud shape. Local raindrops use a screen overlay driven by the camera position in the rain volume. The primary and reversed secondary arcs use the viewing angle opposite the sun and the accumulated sunlit rain. This is an approximation of light scattering. The lightning stroke is designed for approaching the storm from the demo side.

CloudStudy and CloudRidge include storm_driver.gd for animation. When using the material alone, advance seconds and supply maturity, precipitation and discharge as needed. Keep the storm centre in cell_km in world XZ kilometres. Setting precipitation to zero also removes both bows. Integrations that use their own lighting can set those independently.

Set steps after applying the weather to control cost. Values from 24 to 56 are typical for surface views. Aerial views automatically increase sample count up to 96. To regenerate field.res with a graphics device, run `godot --path . --script res://clouds/bake.gd`.
