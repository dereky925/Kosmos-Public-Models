# Tesla Roadster with SpaceX hardware

![Pearl White Roadster from the front](front.jpg)

[Blender scene](source/roadster.blend) · [GLB](roadster.glb) · [Godot controls and axes](CONTROLS.md) · [Generator](source/build.py)

Open this folder's [project.godot](project.godot) in Godot 4 and press F5 to inspect the model. The main Kosmos viewer runs separately. Drag to orbit and scroll to zoom.

| Input | Action |
| --- | --- |
| 1 / 2 / 3 / 4 | Side, front three-quarter, front and rear camera and lighting presets |
| 5 / 6 / 7 | Stage side, front and rear angles with neutral lighting |
| A / D | Steer the front wheels and yoke |
| Space | Toggle wheel rotation |
| O | Open or close both doors |
| W | Raise or stow the wing |
| J | Lift the chassis and extend the jets |
| R | Return to the starting view and pose |

![Doors and active spoiler deployed](open.jpg)

## Color and motion

The body uses **Pearl White** paint. The Blender Principled BSDF combines a warm white base, a cooler grazing reflection and a smooth clearcoat. The GLB stores the white pigment, metallic factor of 0.105, roughness of 0.32 and a [clearcoat extension](https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_materials_clearcoat) with weight 0.84 and roughness 0.145.

For ordinary Godot scenes, keep [pearl.gdshader](pearl.gdshader) beside [roadster.gd](roadster.gd). The controller applies the lit paint to the exported Pearl White surfaces, including the doors and spoiler. The shader restores the clearcoat on importers that omit it and adds a subtle angle-dependent tint. A standalone GLB retains the white base, but the angular tint requires the shader. The showroom and orbit use the same pigment with simulated studio reflections and contact shadows. The finish is a visual approximation of the [Roadster](https://www.tesla.com/roadster).

The first four presets use camera angles fitted to the studio references with extra framing for the controls. Drag or scroll to return to the orbit lighting. The full orbit uses one consistent lighting setup.

Run [Orbit.tscn](Orbit.tscn) for the automatic 14-second demonstration. In an environment with a display, record one pass with the following command.

```sh
godot --path . --fixed-fps 24 --write-movie orbit.avi --quit-after 336 Orbit.tscn
```

## Shape and scale

This independent visual model follows the angular silver car on [Tesla's Roadster page](https://www.tesla.com/roadster). The [side image](https://digitalassets.tesla.com/tesla-contents/image/upload/f_auto,q_auto/Roadster-02-Pilot-Desktop.jpg) informed the wheel arches, six-panel wheels, glazing and shoulder line. The [front view](https://digitalassets.tesla.com/tesla-contents/image/upload/f_auto,q_auto/Roadster-03-Carousel-Slide-1-Desktop.jpg) informed the lighting and intake.

Frames from [Tesla's event recording](https://digitalassets.tesla.com/tesla-contents/video/upload/f_auto,q_auto/Roadster-Event-Livestream.mp4) guided the proportions and moving parts. No Tesla images or video are included in this project.

| Time | Detail checked |
| --- | --- |
| 09:22 | Side silhouette and axle spacing |
| 12:17 | Headlamps and nose |
| 13:07 | Open doors, rear light strip and four nozzles |
| 13:57 | Door opening, seats, display and steering yoke |
| 15:12 | Deployed wing and diffuser |

In a 920-pixel-wide frame at 09:22 the hub centers are about 241 pixels apart and the car spans about 367 pixels. The model uses a 2.856 m wheelbase and approximately 4.45 m overall length including projections. The GLB contains 298,094 triangles in 383 meshes. The 0.342 m front tire radius, 0.36 m rear tire radius and 1.73 m track are estimates. The underside, cockpit details and mechanisms are interpretations. Panel clearances and extreme poses may show intersections. Raise the chassis before deploying the lift jets for clearance. The showroom provides visual motion only.

## Stage comparison

The camera poses for keys 5–7 come from the event recording linked above. The showroom allows extra space for controls. Rendered comparisons use neutral lighting to reveal geometry. The stage cars have different wheel treatments. This model retains the exposed six-panel wheels.

| Event frame | Previous mean offset (a265767) | Revised mean offset |
| --- | ---: | ---: |
| 09:22 side | 1.54 px | 1.11 px |
| 14:58 front | 2.76 px | 1.02 px |
| 12:55 rear | 3.03 px | 1.36 px |

The visible hub centres span approximately 336 pixels in the side crop and 335.2 pixels in the fitted camera. Each view uses the same camera for both model versions. The side and rear use crops from 1280 × 720 footage. The front frame is scaled to 960 × 540. Each score averages the two-way nearest distances between projected Blender curves and hand-traced features, with equal weight per curve. These in-sample measurements cover 19 features across three views. Stage glare, perspective and manual tracing limit accuracy. The wheelbase is an estimate. The roof corners and diffuser remain approximate.

![Active wing, fans and nozzle bank](aft.jpg)

## Rebuild and test

Run from this directory with Blender 4.3.2 and Godot 4.7.2, the versions used to test the export.

```sh
blender --background --factory-startup --python-exit-code 1 --python source/build.py
godot --headless --path . --script test.gd
```

The build overwrites the GLB and Blender scene, so save manual edits under a different name first. To render additional PNG views in the source directory, set `VIEWS=front,side,open,aft`, `WIDTH=1320` and `SAMPLES=30` in the build environment. Lights, camera and studio floor are added after export.
