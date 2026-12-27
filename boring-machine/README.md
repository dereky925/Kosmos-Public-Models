# Tunnel boring machine (unofficial, Prufrock-4 style)

![The shield and cutterhead in the Godot demo](previews/hero.jpg)

An unofficial, approximate reconstruction of The Boring Company's Prufrock-4 tunnel boring machine, made from
public photos and video. Not affiliated with or endorsed by The Boring Company. The "PRUFROCK 4" lettering is
redrawn as geometry; no company logo is modelled.

| Model | Triangles | Joints | Size W x H x L (m) |
| --- | ---: | ---: | --- |
| [Machine: cutterhead, shields, erector, screw, belt and eight trailing cars](godot/assets/tbm.glb) | 595,152 | 448 | 4.23 x 4.32 x 93.9 |
| [Launch cradle and red trailer](godot/assets/launch.glb) | 129,860 | 140 | 5.78 x 2.69 x 18.5 |
| [Lining ring, six segments](godot/assets/ring.glb) | 17,807 | – | 4.06 x 4.06 x 1.62 |

Metres, +Y up, +Z forward (digging), +X left. Origin on the tunnel axis at the cutterhead face; the machine trails to -Z.
Joint counts include the rams and hoses that aim themselves at a target.

![Segment erector and thrust jacks with the skin hidden](previews/erector.jpg)
![The trailing cars behind the shield](previews/gantry.jpg)
![Front section on the launch trailer, with dried clay turned on](previews/launch_clay.jpg)

## Godot

Needs Godot 4.5 or later, Forward+. Import [godot/project.godot](godot/project.godot) and press F5. The first import
takes a while. Keys are listed on screen: steer, mine, build a ring, cutaway, tunnel and joint inspector.

    godot --headless --path godot --import
    godot --headless --path godot -s tests/run.gd

`tbm_rig.gd` reads every joint's axis, limits, speed and links from the glTF node extras, so the GLBs work in other
projects too. See the [rig and controller guide](godot/README.md).

## Rebuild (Blender 5.2)

From this folder:

    blender -b --factory-startup --python-exit-code 1 --python tools/assemble.py -- --asset tbm --out build/tbm.glb
    blender -b --factory-startup --python-exit-code 1 --python tools/assemble.py -- --asset launch --out build/launch.glb
    blender -b --factory-startup --python-exit-code 1 --python tools/assemble.py -- --asset ring --out build/ring.glb
    godot/sync_assets.sh

Each file in `parts/` builds one area of the machine. `tools/make_textures.py` (NumPy and Pillow) repaints `textures/`.
`tools/clash_check.py` poses the hinges and looks for new contacts between parts.

## Accuracy

- Dimensions are estimates scaled from one photo by assuming a 14 ft bore. They are not published figures.
- The outside of the front section was compared with a photo by overlay. The cutterhead slots and rim are the weakest
  match, and the lifting lugs sit about 7 cm off.
- The interior, trailing cars and launch trailer were matched by eye. Hidden parts are plausible shapes.
- Joint speeds and limits are estimates, and the demo runs faster than a real machine.
- Reference photos and video frames are not included.
