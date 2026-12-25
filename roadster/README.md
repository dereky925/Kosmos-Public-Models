# Tesla Roadster with SpaceX hardware

![Silver Roadster from the front](front.jpg)

[Blender scene](source/roadster.blend) · [GLB](roadster.glb) · [Godot controls and axes](CONTROLS.md) · [Generator](source/build.py)

Open this folder's [project.godot](project.godot) in Godot 4 and press F5 to inspect the model. The main Kosmos viewer runs separately. Drag to orbit and scroll to zoom.

| Input | Action |
| --- | --- |
| A / D | Steer the front wheels and yoke |
| Space | Toggle wheel rotation |
| O | Open or close both doors |
| W | Raise or stow the wing |
| J | Lift the chassis and extend the jets |
| R | Return to the starting view and pose |

![Doors and active spoiler deployed](open.jpg)

## Color and motion

The [front three-quarter reference](https://digitalassets.tesla.com/tesla-contents/image/upload/f_auto,q_auto/Roadster-08-End-Desktop.jpg) shows warm silver panels, dark bronze glass and charcoal reflections. The Blender scene and GLB use metallic and roughness materials. The showroom overrides those materials with a custom studio shader that approximates the photo lighting, opaque tinted glass and contact shadows. Importing the GLB by itself will give different reflections under your own lights.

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

In a 920-pixel-wide frame at 09:22 the hub centers are about 241 pixels apart and the car spans about 367 pixels. The model uses a 2.82 m wheelbase and approximately 4.45 m overall length including projections. The GLB contains 240,680 triangles in 356 meshes. The 0.36 m tire radius and 1.73 m track are estimates. The underside, cockpit details and mechanisms are interpretations. Panel clearances and extreme poses may show intersections. The front lift jets need at least 4 cm of chassis lift at full extension. The showroom provides visual motion only.

![Active wing, fans and nozzle bank](aft.jpg)

## Rebuild and test

Run from this directory with Blender 4.3.2 and Godot 4.7.2, the versions used to test the export.

```sh
blender --background --factory-startup --python-exit-code 1 --python source/build.py
godot --headless --path . --script test.gd
```

The build overwrites the GLB and Blender scene, so save manual edits under a different name first. To render additional PNG views in the source directory, set `VIEWS=front,side,open,aft`, `WIDTH=1320` and `SAMPLES=30` in the build environment. Lights, camera and studio floor are added after export.
