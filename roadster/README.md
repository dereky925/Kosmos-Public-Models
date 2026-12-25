# Tesla Roadster with SpaceX hardware

![Silver Roadster from the front](front.jpg)

[Blender scene](source/roadster.blend) · [GLB](roadster.glb) · [Godot controls and axes](CONTROLS.md) · [Generator](source/build.py)

Open this folder's [project.godot](project.godot) in Godot 4 and press F5 to inspect the model. The main Kosmos viewer runs separately. Drag to orbit and scroll to zoom.

| Input | Action |
| --- | --- |
| 1 / 2 / 3 / 4 | Side, front three-quarter, front and rear camera and lighting presets |
| A / D | Steer the front wheels and yoke |
| Space | Toggle wheel rotation |
| O | Open or close both doors |
| W | Raise or stow the wing |
| J | Lift the chassis and extend the jets |
| R | Return to the starting view and pose |

![Doors and active spoiler deployed](open.jpg)

## Color and motion

The [front three-quarter reference](https://digitalassets.tesla.com/tesla-contents/image/upload/f_auto,q_auto/Roadster-08-End-Desktop.jpg) shows warm silver panels, dark bronze glass and charcoal reflections. The Blender scene and GLB use metallic and roughness materials. The showroom overrides those materials with a custom studio shader that approximates the photo lighting, opaque tinted glass and contact shadows. Importing the GLB by itself will give different reflections under your own lights.

The four presets use camera angles fitted to the reference photos with extra framing for the controls. Drag or scroll to return to the orbit lighting. The full orbit uses one consistent lighting setup.

Run [Orbit.tscn](Orbit.tscn) for the automatic 14-second demonstration. In an environment with a display, record one pass with the following command.

```sh
godot --path . --fixed-fps 24 --write-movie orbit.avi --quit-after 336 Orbit.tscn
```

## Shape and scale

This independent visual model follows the angular silver car on [Tesla's Roadster page](https://www.tesla.com/roadster). The [side photo](https://digitalassets.tesla.com/tesla-contents/image/upload/f_auto,q_auto/Roadster-02-Pilot-Desktop.jpg) informed the wheel arches, six-panel wheels, glazing and shoulder line. The [front view](https://digitalassets.tesla.com/tesla-contents/image/upload/f_auto,q_auto/Roadster-03-Carousel-Slide-1-Desktop.jpg) informed the lighting and intake.

Frames from [Tesla's event recording](https://digitalassets.tesla.com/tesla-contents/video/upload/f_auto,q_auto/Roadster-Event-Livestream.mp4) guided the proportions and moving parts. No Tesla images or video are included in this project.

| Time | Detail checked |
| --- | --- |
| 09:22 | Side silhouette and axle spacing |
| 12:17 | Headlamps and nose |
| 13:07 | Open doors, rear light strip and four nozzles |
| 13:57 | Door opening, seats, display and steering yoke |
| 15:12 | Deployed wing and diffuser |

In a 920-pixel-wide frame at 09:22 the hub centers are about 241 pixels apart and the car spans about 367 pixels. The model uses a 2.82 m wheelbase and approximately 4.45 m overall length including projections. The GLB contains 297,790 triangles in 379 meshes. The 0.342 m front tire radius, 0.36 m rear tire radius and 1.73 m track are estimates. The underside, cockpit details and mechanisms are interpretations. Panel clearances and extreme poses may show intersections. Raise the chassis before deploying the lift jets for clearance. The showroom provides visual motion only.

## Photo comparison

The side photo shows 550 pixels between visible hubs across a body length of 852 pixels. The projected model measures 550.7 pixels across 853 pixels. The roof-to-ground span is 231 pixels in the model and 227 in the photo.

| Fitted view | Silhouette intersection over union | Mean feature offset | Traced width |
| --- | ---: | ---: | ---: |
| Side | 97.0% | 1.3 px | 852 px |
| Front three-quarter | 94.5% | 3.9 px | 872 px |
| Front | 95.8% | 2.7 px | 863 px |
| Rear | 93.0% | 3.6 px | 537 px |

These estimates compare Godot masks with hand-traced contours on the fitting photos. Feature offsets average the nearest distances in both directions between traced and projected curves, with equal weight per curve. The largest visible differences include the rear roof outline, diffuser, hood edges and three-quarter door seams. The camera fit and dark boundaries limit precision.

![Active wing, fans and nozzle bank](aft.jpg)

## Rebuild and test

Run from this directory with Blender 4.3.2 and Godot 4.7.2, the versions used to test the export.

```sh
blender --background --factory-startup --python-exit-code 1 --python source/build.py
godot --headless --path . --script test.gd
```

The build overwrites the GLB and Blender scene, so save manual edits under a different name first. To render additional PNG views in the source directory, set `VIEWS=front,side,open,aft`, `WIDTH=1320` and `SAMPLES=30` in the build environment. Lights, camera and studio floor are added after export.
