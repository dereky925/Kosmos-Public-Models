---
name: kosmos-overland-vehicles
description: Edit or review the ULTRA and IBEX vehicle models, their pivots and the Godot 4.8 rig in overland/. Use for reference matching, articulation changes and rebuilding the GLBs.
---

Read [the field notes](../../../docs/overland-vehicles.md) and [the README](../../../overland/README.md). Work from `overland/`.

Blender frame: +Z up, -Y forward, +X left. Godot: +Y up, +Z forward. Articulated nodes keep identity rotation and scale; declare them with `kit.joint` so the axis lands in glTF extras. Keep names free of Godot import suffixes.

After geometry changes: rebuild with `tools/assemble.py`, run `tools/check_running_gear.py --vehicle <v> --body`, import in Godot and run `test_rig.gd`. Report real output.

Match references with `tools/fit_camera.py`. Keep photos, video frames and overlays out of the repository. No logos. Label the models unofficial.
