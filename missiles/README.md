# Articulated air-launched missiles

![AIM-9M with the selected canard axis marked in green](previews/axis.png)

Open [godot/project.godot](godot/project.godot) as a separate Godot project and press F5. The inspector lists the installed aircraft stores. Drag to orbit, right-drag to pan, scroll to zoom and press F to fit the view. The numbered keys follow the visible tabs. Choose a joint to see its local axis and use the slider to pose it. **Sweep** animates the selection. **Reset** returns the model to its rest pose.

The [model files](godot/models/) include a GLB, a Godot import preset and a JSON joint list per asset. The [editable Blender scenes](blender/) retain separate meshes and editable lettering. See the [reference notes and renders](references/) for the photos and video frames used to compare the silhouettes, paint and fittings. The [static Harpoon exhibit](../harpoon/) remains a separate asset with a different orientation.

## Use a joint in a Godot scene

Copy a GLB and [hinges.gd](godot/hinges.gd) into your project. For the fine trim, turn off **Meshes → Generate LODs** and enable **Meshes → Force Disable Compression** in the import options. The supplied project sets these options for each model. The inspector uses only the node metadata in the GLB at runtime.

```gdscript
extends Node3D

const Hinges = preload("res://hinges.gd")
var rig: Hinges

func _ready() -> void:
    var model = preload("res://models/aim9.glb").instantiate()
    add_child(model)
    rig = Hinges.new(model)
    rig.pose("Canard_1", 8.0)
    rig.pose("Rolleron_1", -5.0)
    rig.pose("Wheel_1", 30.0)
```

Each joint has identity rotation at rest and a fixed origin in its parent. The axis is the local unit vector in the node's `extras.axis_godot`. The JSON mirrors the parent, position, axis and sample sweep in degrees. Angles passed to `pose` are absolute. Use `rig.reset()` to restore the bind pose. A wheel inherits its rolleron's transform. Rotating it leaves the rolleron in place.

Blender uses metres, Z up and the nose along −Y. Godot uses Y up and the nose along +Z. The conversion is (x, z, −y). The surfaces and angles are visual approximations for animation. No control logic or flight dynamics are included.

## Rebuild and verify

Run from this directory. The Blender command replaces the selected scenes, manifests and meshes. Save any hand edits separately first. Use one or more module names from [src](src/), omitting the .py suffix. The generator needs no downloaded imagery.

```sh
blender --background --factory-startup --python-exit-code 1 --python src/build.py -- aim9
godot --headless --path godot --import
godot --headless --path godot --script verify.gd
```

The check reads every installed model and compares imported Godot transforms with the exported joint lists. It tests each rotation in both directions, checks the stationary body and pivot, and restores the rest pose. Tested with Blender 5.2.1 and Godot 4.8 stable. The outer .gdignore keeps this viewer and the authoring files out of the main collection's import scan.
