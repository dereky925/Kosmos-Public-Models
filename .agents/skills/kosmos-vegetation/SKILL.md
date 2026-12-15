---
name: kosmos-vegetation
description: Add or review tree GLBs, forest placement, ground cover and Godot 4.8 flybys in Kosmos-Public-Models. Use for foliage artifacts, species variations and frame-time comparisons.
---

Read [the field notes](../../../docs/vegetation.md) for targets and prior results. Work from the project root.

## Match the stand
Separate crown shape from lighting. Check leader shape, lowest live branches, gaps, and trunk exposure before changing color. Place groups on the slope with shared soil and light variation. Keep the camera and seed fixed when swapping species.

For a standard tree, supply three growth forms and three detail levels per form in trees/id_v{form}_{lod}.glb. Check metre scale, Y-up roots and a stable crown size through LOD changes. Register forms in catalog.gd and update the README counts and links. Check the atlas grid capacity in grove.gd when adding forms. The alpine shader and its bake use a separate three-by-three layout.

For oversized leaf shapes, inspect the embedded alpha mask, UVs, vertex color, and the imported material on every LOD. Compare the baked canopy against near geometry. Thin overlapping sprays if their silhouettes merge. Keep the corresponding .glb.import files and check for accidental extracted textures.

## Verify in Godot
Import with godot --headless --import and run the viewer with -- --test. Check the output for errors. Inspect the moving view for flicker and visible cards. Use the field notes for matched captures and separate real-time tests. Record engine, hardware, output, render scale, p95 and late frames. Update the notes with the change, result and limitations. Stage only intended assets and code. Keep private simulator data outside the public tree collection.

## Desert rolling plants

For tumbleweeds, use tumbleweed/build.py and Desert.tscn. Preserve a center pivot separate from the root convention used by trees. Check the rolling outline at several angles with the sun behind the twigs. Keep the camera and roll corridor clear of planted shrubs. Recheck contact if changing the slope or rotation axis. The desert benchmark collects 360 intervals, so derive FPS from the actual sample count.
