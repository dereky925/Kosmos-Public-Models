# Overland vehicle field notes

Unofficial reconstructions in [overland/](../overland/). Paths below are relative to `overland/`.
Reference media, fitted camera files and compare renders stayed out of the repository.

## Method
1. Write a pivot contract first (frame, node names, parents, axes), then stub every part so the
   export and Godot test run before modelling starts.
2. Give each part its own script so parallel authors never edit one file.
3. Match by camera fit: `tools/fit_camera.py` solves a pinhole camera from 2D/3D points (NumPy only).
   Wheel hubs, tops and ground contacts make good points. Fit several views together when one is weak.
4. Render [reference | model | overlay] and correct proportions; repeat.
5. Check articulation at full travel and lock, against the body as well as the gear.

## Lessons
- Published dimensions can disagree with each other. Check tire-to-wheelbase ratio in a side photo.
- Godot VehicleWheel3D sat about 5 cm low; see the gotchas below.
- Partly downloaded videos report their full length but decode only the start.





## Running gear field notes (ULTRA and IBEX)

Source: `parts/running_gear.py`. Check: `tools/check_running_gear.py` (poses the gear with the rig formulas,
tests ball joints, damper overlap and mesh intersections, renders sheets). Blender 5.2.

    blender -b --factory-startup --python-exit-code 1 --python tools/check_running_gear.py -- \
      --vehicle ultra|ibex --render renders/gear_x [--shots detail] [--paint paint_green] [--body] [--quiet]

`--body` also builds that vehicle's body, so any body mesh inside a swept tire is reported under `Chassis`.

### What the references show
| feature | ULTRA | IBEX | seen in |
|---|---|---|---|
| tire | 44 lugs per shoulder, long ribs down the sidewall, pentagon centre blocks in a zigzag | about 36, claw-shaped shoulder lugs, chevron centre blocks | show-floor side photo; IBEX show photo and field stills |
| rim | black, 16 pale beadlock bolts, 4 chrome lug nuts, 8 spokes (4 plain through the lugs, 4 forked) | green, 20 bolts on a scalloped ring, 10 forked spokes, 5 dark lug nuts | same, plus a hangar close-up (video ZKA94l-Yzew near 21 s) and IBEX video yGMcxwbRxjw at 52.4 s |
| ring / tire radius | about 0.45 | about 0.51 | measured |
| springs | orange on green units, silver-grey on black units | dark, not clearly visible | ZKA94l-Yzew 25.6 s and 37.4 s; black fleet stills |
| front | tubular double wishbones, half shaft and tie rod between | tubular double wishbones, cranked lower tube | front 3/4 stills |
| rear | two boxed radius rods behind the axle, the lower one arched for clearance, trailing arm carrying the shock | tubular links each side | ULTRA rear still; yGMcxwbRxjw at 37 s |

Lug and bolt counts are counts from photos (ULTRA bolts are certain, tread pitch is +-3).
Spring colour follows `ctx.paint`: `paint_black` gives silver, any other paint gives orange (ULTRA).
ULTRA shock lines were placed by back-projecting the visible spring ends through
`tools/views/ultra_ausa_side.json`: front top about (0.36, wheel y + 0.15, 1.02), rear shock ahead of the axle,
leaning forward and inboard. IBEX shock positions are estimates.

### Dimensions (m)
| | ULTRA | IBEX |
|---|---|---|
| arm hinge x | 0.30 | 0.30 |
| arm `length` | 0.475 | 0.333 |
| ball joints | +-0.070 from hub height, on the kingpin axis | same |
| arm angle at 0.15 travel | 17.5 deg | 24.2 deg |
| ShockTop front / rear (x, y from hub, z from ground) | 0.36, +0.15, 1.02 / 0.38, -0.435, 0.93 | 0.335, +0.08, 0.94 / 0.335, -0.08, 0.94 |
| ULTRA rear trailing leg | reaches y = hub - 0.555 at x = 0.30, z = 0.375 | |

### Kinematics the rig must use
t = suspension travel (+ up, from ground contact or raycast), d = steer angle (+ left), roll = wheel angle.

    Susp_c.position      = rest + (0, t, 0)
    Steer_c.rotation     = d about +Y                    (front only)
    Wheel_c.rotation     = roll about +X                 roll rate = speed / extras.radius
    Arm_c_*.rotation     = sign * atan(t / length) about +Z     (both arms, same angle)
    r0 = rest(ShockBot) - rest(ShockTop)                 both in root space
    r  = now(ShockBot) - now(ShockTop)                   after the arm has been posed
    q  = shortest rotation from r0 to r
    ShockTop.rotation    = q
    ShockBot.rotation    = inverse(global rotation of Arm_c_Lower relative to root) * q

Order: Susp, Steer, Wheel, Arms, then shocks. Nodes have identity rest rotation, so r0 must be captured at rest.
Do not aim the shocks with `look_at`: that would discard the rest direction baked into the mesh.

The half shaft and its boots ride on `Arm_c_Upper`. That arm has the same hinge x and length as the lower one, so
the shaft stays parallel to both and plunges in the fixed diff cup. The outer CV cup, brake disc and bell are on
`Wheel_c`. The caliper and knuckle are on `Steer_c` (front) or `Susp_c` (rear). Diffs, cups and brackets are on `Chassis`.

### Check results
Travel -0.15/0/+0.15 with steer -32/0/+32: PASS on both. No tire, tread or rim intersects an arm, shock, knuckle
or the diff; no shock part intersects the upper arm or half shaft.
- Ball joint error against the hub: ULTRA up to 13 mm in x, 4 mm in z; IBEX up to 23 mm in x, 10 mm in z.
  An arm swings on an arc while Susp moves in a straight line. The arms are 2 % long to split the error, and the
  joint is buried in the knuckle inside the rim.
- Damper rod always stays at least 147 mm inside the body. Spring upper perch clears the collar at full bump by 4 mm (ULTRA rear), 16 mm (ULTRA front) and 34 mm (IBEX).

### Limitations
- The coil is a rigid mesh on ShockBot. It does not compress; its upper perch slides along the damper body instead.
- The tie rod rides on the lower arm: it follows travel, not steer. Its outer end is hidden inside the rim.
- The half shaft does not spin (it is round, so this is not visible).
- The contract puts ShockBot on the lower arm. The photos appear to show the ULTRA front shock landing near the upper arm.
- ULTRA's real trailing arm is a separate link. Here it is a leg of the lower arm, sharing one hinge line.
- Hidden parts (diff, knuckle, caliper) are plausible generic shapes, not measured.

### Lessons
- Put ball joints on the kingpin axis at the wheel-centre plane. With the usual inboard ball joint, the
  atan(t/length) formula leaves the hub behind by several centimetres.
- Tire inner face when steered: x = xc - (w/2)/cos(d) - |y| tan(d). Narrow A-arms and a shock fork straddling the
  half shaft were the only way to fit 32 deg on the IBEX track.
- `kit.tube` adds six points per bend, so `kit.spring` costs about six times the triangles needed. Use `sweep` here.
- Partial videos report full duration but decode only the first part (about 53 s for ZKA94l-Yzew, 54 s for
  yGMcxwbRxjw). Contact-sheet times are cell * decoded length / 30.

## ULTRA body field notes

Source: `parts/ultra_body.py`. Cameras: `tools/views/ultra_bundle.py` + `ultra_bundle.points.json`, which write
`tools/views/ultra_ub_*.json`. Blender 5.2. Body alone is 52,248 triangles, palette materials only, no textures.

    python3 tools/views/ultra_bundle.py                      # re-solve cameras, print landmarks
    blender -b --factory-startup --python-exit-code 1 --python tools/assemble.py -- --vehicle ultra --only body,gear \
      --render renders/ultra_body --views tools/views/ultra_ub_front3q.json,tools/views/ultra_ub_jrtc_rear.json
    blender -b --factory-startup --python-exit-code 1 --python tools/check_running_gear.py -- --vehicle ultra --body

### References and what they drove
Images stay local in `refs/`; none are copied into the model.

| view file | reference | RMS px / image width | drove |
|---|---|---|---|
| `ultra_ub_ausa_side` | show-floor side still | 6.7 / 1920 | side silhouette, rails, sill, deck, shackles, rear terminal panel |
| `ultra_ub_front3q` | desert front three-quarter video frame | 3.9 / 1280 | bumper plates, hoop, sensor housing |
| `ultra_ub_xtech_front` | field front photo | 7.7 / 2560 | headlamp LED frame, slots, perforation, tow eyes |
| `ultra_ub_ccv_front` | dusk front photo, lamps lit | 6.7 / 2048 | lamp eyes, stereo cameras, lidar and guard |
| `ultra_ub_fleet_top` | high side view of parked fleet, video frame | 8.8 / 1920 | deck slats, rail plates, GPS puck, bay behind the hood |
| `ultra_ub_rear` | launch vehicle from behind | 4.1 / 958 | tail lamps, light bar, tailgate, hitch |
| `ultra_ub_jrtc_rear` | rear three-quarter photo | 4.9 / 948 | rear hoop, exhaust, flares |
| `ultra_ub_desert_rear` | rear pair, video frame | 4.5 / 1280 | rear sensor box, swept tail |

RMS is the residual of hand-picked landmarks, not of the whole outline.

### Solved dimensions (m; |x|, y, z; -Y forward, ground z = 0)
| landmark | value | landmark | value |
|---|---|---|---|
| top rail front / rear | .640, -1.271, 1.358 / .732, .798, 1.356 | lower rail front / rear | .689, -.647, 1.218 / .701, .745, 1.217 |
| bumper corner | .304, -1.798, .900 | bumper wing tip | .695, -1.505, 1.030 |
| chin | .158, -1.854, .478 | bumper plate, lower corner | .251, -1.778, .583 |
| sensor plate front / outer | .244, -1.709, 1.346 / .598, -1.289, 1.319 | lidar top | 0, -1.653, 1.497 |
| front fender peak | .723, -1.064, 1.242 | rear pillar top | .882, .932, 1.198 |
| tail corner | .821, 1.736, 1.185 | tail lamp outer / elbow | .626, 1.837, 1.264 / .358, 1.921, 1.127 |
| shackles | y -.520 and .376, z .74 | deck / sill height | about .825 / .446 |

`Lidar_Spin` pivot: (0, -1.655, 1.420), glTF +Y axis, continuous.

### Clearance to the running gear
`check_running_gear.py --body` passes. That script tests steer 0 and +-32 deg only and does not test shocks or arms
against the body, so a separate sweep was run: 5 travel positions, steer every 4 deg, plus every arm and shock mesh
against every Chassis mesh.
- Tires never touch the body. Smallest gap is 14 mm, at the outermost bumper slot, +0.15 m travel and full lock.
  The bumper wing is the only part under the 40 mm target (next: rear arch at 47 mm).
- The remaining arm and shock overlaps are bolts, bushes and shaft ends inside their own brackets and diff cups.

### Deliberate departures from the photos
- Bumper wing: in the photos it runs straight to (.695, 1.030). A straight wing hits the tire at full bump and lock,
  because the spec track (1.55) is narrower than the photos imply. The last 10 cm kinks up to a thin ear ending at
  (.672, 1.09), and the two outer slots moved inboard.
- Launch and production vehicles are mixed. Front bumper and rear hoop are production style. The red bar between the
  tail lamps comes from the launch vehicle and is not visible on the production photos.
- Bumper, rails, side boxes and sensor housings take `ctx.paint`. Hood, fenders and tail stay black plastic, as on
  the green vehicles.
- The unit number is a generic "01". Maker marks seen in the photos are left out.
- The rear lidar is static: the contract has one `Lidar_Spin`.

### Approximate or unverified
- Track and stance. Hub caps solve to |x| about 1.00-1.02 and rear tread centres to about .906, against .775 in the spec.
  Photo wheels therefore sit outboard of the model's in every front and rear overlay. Track was not changed.
- Ride height: the photographed vehicles sit at different heights and pitch, by 3 to 9 cm.
- Frame rails, wishbone bulkheads, shock towers, engine, CVT, steering boxes, belly: plausible, mostly hidden, not measured.
  The bulkhead frame shows below the chin from low front views; the photos are too dark there to confirm its shape.
- Slots and perforations are dark raised discs, not holes. On black paint they are hard to see in flat lighting.
- Whip antenna positions and lengths vary between photos. The tallest makes the bounding box 2.155 m high;
  the lidar top is at about 1.50 m.

### Lessons
- One photo cannot give depth. Solving several uncalibrated photos together, with left/right symmetry, gave rail tips
  that agree to 2-4 mm between views. Do this before modelling.
- Add "level" constraints (deck, rails). Without them the solve pitches the whole body to explain nose-high vehicles.
- Do not use tires to fit the body camera: their width and stance differ from the spec.
- Check which vehicle generation a photo shows before mixing features. The first rear hoop was built from the launch photo and redone.
- Keep plates with more than four corners on one plane, and compute y from (x, z). A bent polygon buried its own slots.
- Review black vehicles with a second green render. Hidden slots and a half-covered LED frame were only obvious there.
- `check_running_gear.pose()` takes steer in radians. Passing degrees gives scattered false hits.

## IBEX body field notes

Source: `parts/ibex_body.py`. Cameras: `tools/views/ibexbody_*.json`. Blender 5.2.
Body alone: 81,016 triangles, 14 palette materials, no image textures, one pivot (`Lidar_Spin`).

    blender -b --factory-startup --python-exit-code 1 --python tools/assemble.py -- --vehicle ibex \
      --only body,gear --render renders/ibex_body --views tools/views/ibexbody_s0.json,tools/views/ibexbody_f1.json
    blender -b --factory-startup --python-exit-code 1 --python tools/check_running_gear.py -- --vehicle ibex --body

`*_compare.png` renders contain the reference photo. Keep them, and `refs/`, out of the public repo.

### Which reference drove what
| view | source | used for | fit rms |
|---|---|---|---|
| s0, s2 | video 5nEEwDiH70M, 0.05 s and 3.2 s | side skins, rocker steps, vents, rear quarter, hoop, arms | 3.3, 3.6 px |
| side2 | video QS4B9Thb3jg, 8.5 s | side profile, front cage, sensor bar height | 3.6 px |
| top | same video, 2.4 s | deck outline, track inserts, slots, covers, dash, panel | 12.1 px |
| f0, f1 | video W8sqwfu6Hkk, 0.1 s and 2.2 s | cage, lamps, winch, hook, sensor bar, grille | 6.0, 3.3 px |
| ar | show-floor front three-quarter still | cage depth, hood, side taper | 5.8 px |
| rear2 | video yGMcxwbRxjw, 37.7 s | tail plate, lamps, rear sensor pod, bumper, hitch | 1.1 px (few points, 1280 px frame) |

Rms is the error of the hand-picked points in the camera fit (1920 px frames unless noted). It is not a measure of how
well the finished mesh matches. No per-pixel mesh score was computed; mesh agreement was judged by eye on overlays.

### Measured (m; +Z up, -Y forward, +X vehicle left)
| item | value |
|---|---|
| overall body | 1.538 wide, 4.423 long, top 1.528 |
| published | 59.72 in (1.517) wide, 175.59 in (4.46) long, 60 in (1.524) high |
| deck top | 1.060 front, 1.077 rear |
| deck extents | front plate y -0.82 to 0.84, rear plate to 2.185; half-width 0.64 front, 0.72 at the hoop |
| lift eyes | front (+-0.558, -1.359, top 1.351), rear (+-0.71, 1.279, top 1.285) |
| cage | lower node (+-0.39, -2.07, 0.76), crossbar centre (0, -2.03, 1.018), front of guard y about -2.17 |
| sensor bar | shelves z 1.336 / 1.228 / 1.150; corners (+-0.225, -2.035), (+-0.512, -1.742) |
| lidar | axis y -1.990, pivot z 1.402, top 1.461 |
| tail plate | y 2.20, z 0.897 to 1.062, x +-0.755 |
| underside | rocker bottom about 0.405, keel 0.36 to 0.39 |

Scale comes from the published wheelbase and track. The hoop height was not used in the fit and landed 4 mm
from the published height, which is the best independent check available.

### Pivot
`Lidar_Spin`: continuous, glTF axis (0, 1, 0), role `spinner`. It carries the window, collar, cap and an index mark.
On the vehicle the housing does not visibly turn; the pivot is for simulation.

### Tire clearance
`check_running_gear.py --body` passes: no tire contact at -0.15, 0 and +0.15 travel with -32, 0 and +32 deg steer.
Margin is thin in one pose. At +0.15 with the front wheel at full lock, tires scaled up 9 % (about 36 mm at the
tread) touch the fascia edge, the vertical running light and one bay tube. That is less than the 40 mm asked for
in SPEC. Moving the lamp to gain it would break the photo match.

### Approximate or unverified
- Everything between the wheels under the deck (engine, boxes, hoses) is suggestive massing. Photos show it dark.
- Belly pan and keel shape: no reference shows them.
- Most parts are mirrored left to right. The hoop, instrument pod, deck slots and covers are one-sided, as in the photos.
- Overhead view fits worst. Rear-deck slots and some track inserts sit about 2 to 4 cm off there.
- Deck plate joints are straight; the real ones jog around the inserts. The front deck edge is straight; the real one slants.
- Black guard covers are two separate legs; photos suggest a wider formed plate. Rear bumper tube is slightly wide.
- Hitch plate is simpler than the real one, which has open cut-outs.
- Winch cable, hose and hook pose differ by photo. The hook follows the field video, not the show vehicle.
- Sensor windows are palette red. In photos they reflect the sky and look pink to amber.
- Colours are the shared palette, lighter in renders than in most photos. Lettering and emblems are left out on purpose.

### Lessons
1. Fit all cameras together with shared 3D points and left/right symmetry. Single-view fits looked good and disagreed
   with each other by several centimetres.
2. Side views do not constrain width. Hull half-width drifted to 0.69 until the overhead frame supplied x values.
3. Give each view its own suspension offset; the vehicle is moving, so the hubs are not at rest height.
4. Build long concave plates from convex pieces, without bevels. Bevelled n-gons left wedge-shaped holes.
5. A wedge that survives that fix is probably z-fighting: check for a hidden slab at exactly the same height.
6. Check colour from two views before changing it. The track inserts vanish from the side and are bright from above.
7. Run the tire sweep before detailing the nose, since lamp fascia and bay parts sit right beside the steered tire.

## Godot rig, demo and tests

`godot/` is a complete Godot 4.8 project with no addons. Put vehicle GLBs in `models/`, open
`project.godot`, let the import finish and press F5.

| File | Purpose |
|---|---|
| `vehicle_rig.gd` (`OverlandRig`) | Finds the pivots in a GLB and moves them. No physics, no dimensions. |
| `vehicle.gd` (`OverlandVehicle`) | VehicleBody3D built around a rig; physics results drive the pivots. |
| `demo.gd`, `demo.tscn`, `terrain.gd` | Drivable demo: bumps, washboard, table-top ramp, hills. |
| `test_rig.gd` | Contract, motion and driving test for every GLB in `models/`. |

Demo keys: W/S drive, A/D steer (arrows also work), Space brake, Tab next vehicle, C camera,
drag/wheel orbit and zoom, R reset, H hide help.

### Commands (from `godot/`)

    godot --headless --path . --import
    godot --headless --path . --fixed-fps 120 -s test_rig.gd          # exit 0 pass, 1 fail
    godot --headless --path . -s test_rig.gd -- --models=../build --no-drive
    godot --path . -- --shots=shots                                   # 4 PNGs per vehicle, needs a window

Import before the first run and after replacing a GLB. A folder outside the project is read directly,
with no import. Files with `stub` in the name may lack arms, shocks and `Lidar_Spin` (warnings);
any other name must have them all. Do not publish stubs.

### Using the rig alone

    var rig := OverlandRig.from_file("res://models/ultra.glb")
    add_child(rig)
    rig.speed = 5.0                       # m/s, rolls the wheels
    rig.steer = 0.3                       # rad, + left; Ackermann split
    rig.set_suspension("FL", 0.08)        # m, + compression; arms and shocks follow
    rig.set_joint("Lidar_Spin", 0.5)      # any one joint, clamped to its limits
    rig.set_rate("Lidar_Spin", 10 * TAU)  # keep one moving, rad/s

`rig.joints` lists every joint with axis, limits, value and raw extras. `rig.problems` lists
contract errors found while loading.

### Mass and tuning

Mass is the published GVW: ULTRA 3,500 lb = 1,588 kg, IBEX 5,075 lb = 2,302 kg. GVW includes the
rated load; empty is about 1,134 kg and 1,395 kg. Top speed is the published 35 mph. ULTRA power is
the published 114 HP; IBEX power is not published and reuses that value. Four-wheel drive,
centre-of-mass height, inertia, springs, damping and grip are chosen to drive sensibly, not measured.

### Gotchas (Godot 4.8)

- glTF node extras arrive as one Dictionary, `node.get_meta("extras")`, both for imported scenes and
  for GLTFDocument at run time. JSON numbers are floats and arrays are untyped.
- The import adds a node named after the file above ULTRA/IBEX. Find the vehicle by its `vehicle` extra.
- The Godot importer gives meaning to some name suffixes (`-col`, `-rigid`, `-wheel`, `-vehicle`,
  `-loop`, `-noimp`, also with `_`). Do not end a pivot name with one.
- VehicleWheel3D: +Z is forward and positive steering is left, matching the contract. `engine_force`
  is a force per wheel; `brake` acts as an impulse per physics step, so it is scaled by delta here.
- VehicleWheel3D sinks its wheels. Static sag measured 1 + r/(rest+r) times g/4k, and the reported
  wheel node sat about 5 cm low. `vehicle.gd` corrects the mount height and takes visual travel from
  the contact point instead of the wheel node. If ride height fails after an engine update, look there.
- Wheels update during the physics step, so pivots are synced in `_process`, not `_physics_process`.
- Wheels are single rays: use slopes, not steps. Hub speed is capped so edges do not teleport the wheel.
- Moving a body from an input callback is overwritten by that frame's step unless the transform is
  also sent to PhysicsServer3D (see `place()`).
- The coil spring is rigid. Upper and lower shock halves telescope through each other; the coil does
  not shorten.

## Matching the ULTRA frame and body (second pass)
- A side view alone hid a 25 cm width error: wheelbase, rails and sill all lined up while the track
  was far too narrow. Overlay front and rear views as well, and act on what the joint solve reports.
- Trace an outline in one sharp photo and back-project it on to a known plane. The front armour wing
  landed within a few centimetres of the multi-view points.
- On black paint, slots and perforations must be real geometry (through holes, raised lattice). Flat
  dark decals disappear.
- A trim made for tire clearance can become unnecessary after a dimension is fixed: recheck it.
- Units differ. The rear tube guard over the lamps appears in the hangar photos but not on every
  fielded vehicle, and one hangar rear photo shows tires larger than other views do.

## Weathered finish
- `tools/weather.py` runs after the per-pivot join: unwrap, rasterise position, normal, material and
  sharp edges into an atlas, then compute dust, mud and wear per texel. Lamps keep their own materials.
- A first pass that looked right in numbers read as tan camouflage. Compare with dusty photos: black
  paint stays black, the dirt is a thin film heaviest low down and in corners.
- Dirt that looks right in a Blender render reads weaker in Godot at driving distance. Check in engine.
