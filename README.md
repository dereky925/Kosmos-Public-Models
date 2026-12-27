# Kosmos Public Models

| Collection | Files |
| --- | --- |
| City | [91 models and previews](city/) · [Full city ZIP](https://github.com/dereky925/Kosmos-Public-Models/releases/download/city-v1.0.0/city-v1.0.0.zip) |
| Weather | [12 Godot 4.8 presets including storms and rainbows](clouds/) · [Forest preview scene](clouds/CloudRidge.tscn) |
| Vegetation | [Tree models](trees/) and the Godot viewer below |
| Articulated aviation | [Missile models, Blender files and Godot joint inspector](missiles/) |
| Aviation | [AGM-84L Harpoon display model](harpoon/) · [GLB](harpoon/harpoon.glb) · [Blender generator](harpoon/build.py) |
| Vehicles | [Tesla Roadster with SpaceX hardware](roadster/) · [GLB](roadster/roadster.glb) · [Blender scene](roadster/source/roadster.blend) · [Godot controls](roadster/CONTROLS.md) |
| Ground vehicles | [Unofficial Overland ULTRA and IBEX](overland/) · articulated GLBs and Godot 4.8 demo |
| Tunnelling | [Unofficial Prufrock-4 style tunnel boring machine](boring-machine/) · articulated GLBs, Blender generator and Godot demo |

## License and credit

You can use the original Kosmos models, textures, artwork and previews in commercial projects under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). When sharing them or publishing an adaptation, credit the creator, link to the source and license, and note any changes. You can put the credit in your game's credits, documentation or asset page.

> [Kosmos Public Models](https://github.com/dereky925/Kosmos-Public-Models) by Derek Yu (@dereky925) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Original code, scripts and shaders use the MIT License. Keep the copyright and permission notices with copies or substantial portions of the software. See [LICENSE](LICENSE) for the full terms and [city credits](city/CREDITS.md) for third-party materials.

## Kosmos Trees

A standalone Godot 4.8 stable Forward+ viewer and 363 tree and plant GLBs in `trees/`. Explore 37 plants across 12 illustrative landscapes, or inspect 121 growth forms. The scenes include cultivated species and are intended for visual comparison.

Download the repository ZIP or clone it, then import **project.godot** in Godot. Let the initial mesh import finish and press F5. No external plugins or account are required.

| Control | Action |
| --- | --- |
| A | Fly over the alpine stand. R returns to Ridge. |
| D | Follow rolling tumbleweeds in the Sonoran Desert. R returns to the atlas. |
| R | Switch between the atlas and forest ridge |
| Tab | Switch between a landscape and the first specimen in that scene |
| Left and right | Browse landscapes or step through the 121 specimens |
| Scroll | Zoom in specimen view |
| Space | Pause the camera. Wind keeps moving. |
| H | Toggle labels |
| Escape | Quit |

## Models

Files in `trees/` are Y-up in metres. For example, `elm_v2_0.glb` is the third American elm at the highest detail level. Saguaros have ten forms (v0–v9), chollas have six (v0–v5), and the other plants each have three (v0–v2). The last digit denotes near (0), middle (1) or distant (2) geometry. Bark and Leaves use double-sided geometry and linear vertex colors. The Godot shader adds lighting and motion.

### Foliage

The tree meshes contain their own textures. For 294 models, the Leaves material uses the glTF MASK alpha mode with a cutoff of 0.36. Preserve the embedded texture, UVs, alpha test and vertex color if you assign a custom material. Replacing the material with opaque vertex color exposes large polygons. The other 69 models use directly modeled plant parts, including cactus joints, spines, small shrub leaves and individual palm fan segments.

In the viewer, the tree line uses transparent silhouettes rendered from complete high-detail crowns at startup. Nearby trees use 3D geometry. Initial loading and silhouette rendering add startup cost. These silhouettes are for the fixed flybys and are unsuitable for arbitrary camera angles.

The viewer chooses detail per placement along a fixed path. MultiMesh batches repeat forms with varied orientation, scale and color. The far versions simplify the outline and should remain small on screen. Free-roaming scenes will need their own distance thresholds and transitions.

## Reproduce the flyby and benchmark

Run from the project folder with Godot on PATH. The first movie frame initializes the tree line. Allow one extra frame when recording and trim the first frame. The benchmark prints elapsed milliseconds between process callbacks for each 240-frame pass after 60 warm-up frames per landscape. It excludes import, scene switches and video encoding.

```sh
godot --headless --import
godot --resolution 1920x1080 --disable-vsync -- --bench
godot --resolution 1920x1080 --fixed-fps 60 --write-movie atlas.avi --quit-after 2881 -- --film
```

## Species index

| Scene | Plant | Form 1 | Form 2 | Form 3 |
| --- | --- | --- | --- | --- |
| Sonoran Desert | Saguaro | [8.753 m](trees/saguaro_v0_0.glb) | [10.517 m](trees/saguaro_v1_0.glb) | [4.869 m](trees/saguaro_v2_0.glb) |
| Sonoran Desert | Cholla | [1.533 m](trees/cholla_v0_0.glb) | [1.359 m](trees/cholla_v1_0.glb) | [1.808 m](trees/cholla_v2_0.glb) |
| Sonoran Desert | Creosote bush | [1.528 m](trees/creosote_v0_0.glb) | [1.354 m](trees/creosote_v1_0.glb) | [1.485 m](trees/creosote_v2_0.glb) |
| Mojave Basin | Joshua tree | [6.285 m](trees/joshua_v0_0.glb) | [5.2 m](trees/joshua_v1_0.glb) | [7.016 m](trees/joshua_v2_0.glb) |
| Mojave Basin | Saltbush | [1.278 m](trees/saltbush_v0_0.glb) | [1.023 m](trees/saltbush_v1_0.glb) | [1.387 m](trees/saltbush_v2_0.glb) |
| Mojave Basin | Greasewood | [1.974 m](trees/greasewood_v0_0.glb) | [1.487 m](trees/greasewood_v1_0.glb) | [1.786 m](trees/greasewood_v2_0.glb) |
| Lower Colorado | Fremont cottonwood | [21.0 m](trees/cottonwood_v0_0.glb) | [17.64 m](trees/cottonwood_v1_0.glb) | [20.16 m](trees/cottonwood_v2_0.glb) |
| Lower Colorado | Mexican fan palm | [18.402 m](trees/fanpalm_v0_0.glb) | [14.251 m](trees/fanpalm_v1_0.glb) | [16.973 m](trees/fanpalm_v2_0.glb) |
| Lower Colorado | Salt cedar | [5.4 m](trees/tamarisk_v0_0.glb) | [4.374 m](trees/tamarisk_v1_0.glb) | [4.698 m](trees/tamarisk_v2_0.glb) |
| Lower Colorado | Weeping willow | [14.24 m](trees/willow_v0_0.glb) | [13.335 m](trees/willow_v1_0.glb) | [12.452 m](trees/willow_v2_0.glb) |
| California foothills | Coast live oak | [11.5 m](trees/liveoak_v0_0.glb) | [10.005 m](trees/liveoak_v1_0.glb) | [10.465 m](trees/liveoak_v2_0.glb) |
| California foothills | Eucalyptus | [24.0 m](trees/eucalyptus_v0_0.glb) | [21.12 m](trees/eucalyptus_v1_0.glb) | [22.32 m](trees/eucalyptus_v2_0.glb) |
| Southern Rockies | Ponderosa pine | [24.001 m](trees/ponderosa_v0_0.glb) | [18.961 m](trees/ponderosa_v1_0.glb) | [22.468 m](trees/ponderosa_v2_0.glb) |
| Southern Rockies | Quaking aspen | [16.714 m](trees/aspen_v0_0.glb) | [15.607 m](trees/aspen_v1_0.glb) | [14.507 m](trees/aspen_v2_0.glb) |
| Pacific Northwest | Douglas-fir | [32.0 m](trees/douglas_v0_0.glb) | [24.64 m](trees/douglas_v1_0.glb) | [30.722 m](trees/douglas_v2_0.glb) |
| Pacific Northwest | Western redcedar | [29.0 m](trees/redcedar_v0_0.glb) | [22.62 m](trees/redcedar_v1_0.glb) | [26.392 m](trees/redcedar_v2_0.glb) |
| Florida flatwoods | Loblolly pine | [25.161 m](trees/loblolly_v0_0.glb) | [19.001 m](trees/loblolly_v1_0.glb) | [25.391 m](trees/loblolly_v2_0.glb) |
| Florida flatwoods | Cabbage palm | [10.193 m](trees/cabbage_v0_0.glb) | [7.867 m](trees/cabbage_v1_0.glb) | [9.405 m](trees/cabbage_v2_0.glb) |
| Florida flatwoods | Saw palmetto | [1.621 m](trees/palmetto_v0_0.glb) | [1.425 m](trees/palmetto_v1_0.glb) | [1.834 m](trees/palmetto_v2_0.glb) |
| Appalachian woodland | Sweetgum | [19.793 m](trees/sweetgum_v0_0.glb) | [18.55 m](trees/sweetgum_v1_0.glb) | [17.267 m](trees/sweetgum_v2_0.glb) |
| Appalachian woodland | Tulip poplar | [27.043 m](trees/tulip_v0_0.glb) | [25.387 m](trees/tulip_v1_0.glb) | [23.372 m](trees/tulip_v2_0.glb) |
| Appalachian woodland | Red maple | [16.769 m](trees/redmaple_v0_0.glb) | [15.543 m](trees/redmaple_v1_0.glb) | [14.496 m](trees/redmaple_v2_0.glb) |
| Appalachian woodland | White oak | [19.973 m](trees/whiteoak_v0_0.glb) | [18.841 m](trees/whiteoak_v1_0.glb) | [17.439 m](trees/whiteoak_v2_0.glb) |
| Great Lakes | Sugar maple | [22.095 m](trees/sugarmaple_v0_0.glb) | [20.378 m](trees/sugarmaple_v1_0.glb) | [18.978 m](trees/sugarmaple_v2_0.glb) |
| Great Lakes | Eastern white pine | [27.087 m](trees/whitepine_v0_0.glb) | [20.521 m](trees/whitepine_v1_0.glb) | [25.453 m](trees/whitepine_v2_0.glb) |
| Great Lakes | Paper birch | [14.699 m](trees/birch_v0_0.glb) | [13.723 m](trees/birch_v1_0.glb) | [12.722 m](trees/birch_v2_0.glb) |
| Great Lakes | Red spruce | [21.0 m](trees/spruce_v0_0.glb) | [14.91 m](trees/spruce_v1_0.glb) | [18.482 m](trees/spruce_v2_0.glb) |
| Eastern parkland | American elm | [21.983 m](trees/elm_v0_0.glb) | [20.66 m](trees/elm_v1_0.glb) | [19.116 m](trees/elm_v2_0.glb) |
| Eastern parkland | American sycamore | [24.012 m](trees/sycamore_v0_0.glb) | [22.424 m](trees/sycamore_v1_0.glb) | [20.84 m](trees/sycamore_v2_0.glb) |
| Eastern parkland | Honey locust | [15.674 m](trees/honeylocust_v0_0.glb) | [14.735 m](trees/honeylocust_v1_0.glb) | [13.668 m](trees/honeylocust_v2_0.glb) |
| Eastern parkland | Northern red oak | [22.003 m](trees/redoak_v0_0.glb) | [20.578 m](trees/redoak_v1_0.glb) | [19.124 m](trees/redoak_v2_0.glb) |
| Japanese garden | Japanese black pine | [11.395 m](trees/blackpine_v0_0.glb) | [9.134 m](trees/blackpine_v1_0.glb) | [9.895 m](trees/blackpine_v2_0.glb) |
| Japanese garden | Japanese cedar | [26.0 m](trees/sugi_v0_0.glb) | [19.76 m](trees/sugi_v1_0.glb) | [24.701 m](trees/sugi_v2_0.glb) |
| Japanese garden | Flowering cherry | [8.505 m](trees/cherry_v0_0.glb) | [8.003 m](trees/cherry_v1_0.glb) | [7.363 m](trees/cherry_v2_0.glb) |
| Alpine forest | Subalpine fir | [20.5 m](trees/alpinefir_v0_0.glb) | [15.58 m](trees/alpinefir_v1_0.glb) | [18.656 m](trees/alpinefir_v2_0.glb) |
| Alpine forest | Engelmann spruce | [22.2 m](trees/engelmann_v0_0.glb) | [16.248 m](trees/engelmann_v1_0.glb) | [18.69 m](trees/engelmann_v2_0.glb) |
| Alpine forest | European larch | [22.0 m](trees/larch_v0_0.glb) | [16.5 m](trees/larch_v1_0.glb) | [20.731 m](trees/larch_v2_0.glb) |

**Saguaro additional forms**

v3 [7.051 m](trees/saguaro_v3_0.glb) · v4 [9.494 m](trees/saguaro_v4_0.glb) · v5 [8.004 m](trees/saguaro_v5_0.glb) · v6 [6.214 m](trees/saguaro_v6_0.glb) · v7 [11.266 m](trees/saguaro_v7_0.glb) · v8 [3.580 m](trees/saguaro_v8_0.glb) · v9 [8.955 m](trees/saguaro_v9_0.glb)

**Cholla additional forms**

v3 [1.708 m](trees/cholla_v3_0.glb) · v4 [1.459 m](trees/cholla_v4_0.glb) · v5 [1.685 m](trees/cholla_v5_0.glb)

## Tumbleweeds

Press D in the atlas or open `Desert.tscn` for a six-second rolling pass among saguaro, cholla and creosote. [Three separate GLBs and the Python generator](tumbleweed/) use center pivots. The scripted roll and hops in `desert.gd` follow the branch outlines on flat ground. Space pauses and R returns to the atlas.

## Alpine forest

Open `Alpine.tscn` to fly over 4,703 trees. Bright larch contrasts with darker subalpine fir and Engelmann spruce. The fixed route uses three forms of each species and standing deadwood. See the [field notes and benchmarks](docs/vegetation.md) and [vegetation skill](.agents/skills/kosmos-vegetation/SKILL.md) for the comparison workflow.

## Ridge scene

Press R to switch between the atlas and the forest hillside. The hillside uses 1,793 placements. Trees close to the camera use 3D branch and foliage geometry. On the slope, the viewer generates 15 transparent silhouettes from the highest-detail GLBs at startup. This replaces large, solid leaf clusters with the actual tree outlines at lower rendering cost. The distant silhouettes and their lighting are designed for the narrow camera arc. They will look flat from other angles.

Run `godot --resolution 1920x1080 --disable-vsync res://Ridge.tscn -- --bench` for a 120-frame warm-up and 480 timed intervals on the low route. Use `--wide` after the argument separator for the original panorama. The camera path is fixed, and grass detail is concentrated near that route.

The ridge uses a seeded ground layer with bent grass blades, flowers, clover, ferns, leaf litter, moss, fallen logs and stones. Godot 4.8 directional contact shadows supplement a static ground shading texture. Press C to toggle the native shadows. For comparisons, pass `--baseline` to restore the earlier ground cover or `--no-contact` to disable only the native contact shadows. These options follow the Godot argument separator `--`.

For placement in another scene, see `ground_cover.gd`. The surface callback takes local X and Z coordinates in metres and returns a local Vector3. The optional mask returns 0 for excluded areas and 1 for plantable areas. Trunk positions guide the forest floor plant clusters. Forest, park, desert and wetland placement rules are included. Only the ridge is linked to this viewer.


## Check all three detail levels

Create a proof folder and run the following from the project directory. The command writes 121 images, each showing one form at near, middle and distant detail, left to right. They are normalized to the same display size to expose silhouette differences. A distant model will look simpler when enlarged.

```sh
mkdir -p proof
godot --resolution 1920x1080 res://Inspect.tscn --write-movie proof/row.png --fixed-fps 1 --quit-after 121 -- --gallery
```
