# Tesla Roadster with SpaceX hardware · Pearl white

![Pearl white Roadster from the front](front.jpg)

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
| J | Raise the chassis, extend the nose and lift jets and angle the rear bank |
| U | Look up at the underbody with the floor hidden. Drag to orbit. |
| R | Return to the starting view and pose |

![Doors and active spoiler deployed](open.jpg)

## Color and motion

The [front three-quarter reference](https://digitalassets.tesla.com/tesla-contents/image/upload/f_auto,q_auto/Roadster-08-End-Desktop.jpg) shows warm silver panels, dark bronze glass and charcoal reflections. This edition uses pearl white paint with a separate clear coat and bronze glass. The Blender scene and GLB embed ten generated color and normal maps covering the paint, twill, tire rubber, wheel faces and seats. Blender Cycles uses an additional bronze film shader. The running gear includes tread blocks, recessed channels, tyre legends and valve caps. The showroom overrides those materials with a custom studio shader that approximates the photo lighting, opaque tinted glass and contact shadows. Importing the GLB by itself will give different reflections under your own lights.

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

In a 920-pixel-wide frame at 09:22 the hub centers are about 241 pixels apart and the car spans about 367 pixels. The model uses a 2.856 m wheelbase and approximately 4.45 m overall length including projections. The GLB contains 469,164 triangles in 913 meshes. The 0.342 m front tire radius, 0.36 m rear tire radius and 1.73 m track are estimates. The underside, cockpit details and mechanisms are interpretations. Panel clearances and extreme poses may show intersections. Raise the chassis before deploying the lift jets for clearance. The showroom provides visual motion only.

## Thruster study

![Underbody in the deployed pose](underbody.jpg)

The [Tesla flip at 11m07s](https://digitalassets.tesla.com/tesla-contents/video/upload/f_auto,q_auto/Roadster-Event-Livestream.mp4#t=667) and the [MotorTrend flip photo](https://hips.hearstapps.com/hmg-prod/images/e83f0aac-8e48-4afa-b04b-0a66b06273a7.jpg) show the frame layout and plumes. [MotorTrend’s description](https://www.motortrend.com/news/tesla-roadster-thrust-system-spacex-technology-explained) identifies two sideways jets at the nose and four downward jets behind the wheels. The [display hardware](https://hips.hearstapps.com/hmg-prod/images/31f06b59-9315-4367-af08-b185fa577b15.jpg) and [installed assembly](https://hips.hearstapps.com/hmg-prod/images/9d0db0b7-fc25-4856-ad2d-dcb833092ad8.jpg) informed the taper, thin edges, dark surrounds and four exposed rear bells.

The side plume locates the outlet region. Its precise trim, the internal slides, the extension distances and fine undertray features are visual interpretations. The demonstration vehicle and the studio car may have different equipment. The nose pair moves outward 50 mm and the four lift jets extend 90 mm. The rear outlets stay exposed and pitch down 7 degrees in the demonstration pose. This model simulates articulation only.

Run from this folder to render both poses. The prefix specifies where to write the images.

```sh
OUTPUT="$PWD/inspection-" POSES=0,1 SHOTS=tray,nose,lift,back,tail,bell,side,car WIDTH=1080 SAMPLES=8 blender -b source/roadster.blend -P source/inspection.py
```

## Previous pearl body study

The following contour scores predate the hardware pass. They do not grade the underside or jets.


The three original Tesla photos linked above guided the model. The body and glass were checked against 31 hand-traced features using the same calibrated view for each model revision. The table gives mean curve error in native crop pixels. Coverage counts reference points within 0.5% of each crop width. The overall coverage changed from 90.4% to 96.3% with equal weighting by view and then by feature. These numbers measure geometry on the fitting photos. They exclude color, surface detail and the rear mechanisms.

| View | Crop | Pearl white 5accda2 | Revised | Final coverage |
| --- | --- | ---: | ---: | ---: |
| Three-quarter | 2020 × 864 | 6.86 | 5.10 | 94.2% |
| Profile | 2080 × 700 | 3.37 | 3.81 | 99.0% |
| Front | 1000 × 650 | 1.96 | 1.86 | 95.7% |

The three-quarter front arch error fell from 11.32 to 4.42 pixels and the near hood seam error fell from 18.57 to 7.66 pixels. Both triangular inserts at the windshield base have been removed. The crown of the roof still sits slightly low in the three-quarter view. Reflections were reviewed visually. The event cameras on keys 5–7 remain available. Earlier event-frame scores have not been remeasured for this version.

![Active wing, fans and nozzle bank](aft.jpg)

## Rebuild and test

Run from this directory with Blender 5.2.1 and Godot 4.5.1, the versions used to test the export.

```sh
blender --background --factory-startup --python-exit-code 1 --python source/build.py
godot --headless --path . --script test.gd
```

The build overwrites the GLB and Blender scene, so save manual edits under a different name first. To render additional PNG views in the source directory, set `VIEWS=front,side,open,aft`, `WIDTH=1320` and `SAMPLES=30` in the build environment. Lights, camera and studio floor are added after export.


Render the saved scene without rebuilding, from this directory.

```sh
VIEWS=pearl,front,side,head,roof,canopy,wheel,tread,open,aft,hardware,deck WIDTH=1660 SAMPLES=12 blender -b source/roadster.blend -P source/studio.py
MATCH=1 VIEWS=front,side,head SAMPLES=12 blender -b source/roadster.blend -P source/studio.py
```

The second command uses the photo crop cameras and replaces the three corresponding output PNGs. Use the OUTPUT environment variable for a separate absolute path prefix. The steering angle in the tread view is 16 degrees. Studio lights and poses are temporary.
