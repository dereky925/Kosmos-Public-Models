# AGM-84 Harpoon

[AGM-84 GLB](../godot/models/agm84.glb) · [Blender](../blender/agm84.blend) · [Hinges](../godot/models/agm84.json)

![AGM-84 in the Godot inspector](../previews/agm84.png)

![Blender camera study of the 1.36 second frame](../previews/harpoon-angle.png)

The Blender model combines the paint scheme of a photographed S-3 example with closer views of the case lettering and the glossy red-orange nose. It depicts the shorter air-carried silhouette. The four broad central wings are fixed. Each smaller tail has its own animation pivot, named `Tail_1` through `Tail_4`. Its local axis and illustrative sweep are in `agm84.json`.

## Visual checks

- [SeaForces, S-3 Viking underside photograph](https://www.seaforces.org/wpnsys/SURFACE/RGM-84-Harpoon_DAT/RGM-84-Harpoon-036.jpg) guided the straight center body, swept trapezoidal wings, narrower tail vanes, dark tail opening, yellow and brown bands and orange nose. I compared a rear three-quarter Blender render with this view.
- [U.S. Navy, VP-16 photograph 030721-N-0174W-002](https://upload.wikimedia.org/wikipedia/commons/e/e3/US_Navy_030721-N-0174W-002_Personnel_assigned_to_Patrol_Squadron_Sixteen_%28VP-16%29_use_an_electric_bomb_hoist_to_load_an_AGM-84D_Harpoon_missile_onto_a_P-3_Orion.jpg) guided the stacked dark lettering, gray finish, panel covers, fastener rows and narrow metal collar.
- [Video at 1.36 seconds](https://www.youtube.com/watch?v=6KHrWV8rV-Q&t=1s) shows the overall silhouette at an oblique angle. I matched an orthographic camera by eye at Blender coordinates (4, −4.8, 2), looking at the model center. The projected red nose, near wing and rear fins line up approximately in the same pose. The video's broad dark forward band differs from the S-3 paint scheme used here.
- [Video at 16.5 seconds](https://www.youtube.com/watch?v=6KHrWV8rV-Q&t=16s) guided the curved profile, glossy highlight and small silver spot at the nose tip.

This is a visual composite for animation. The smaller stencils, scoop contours, panel details, pivot placements and angles are artistic approximations. No source imagery is mapped onto the model.

## Scale and finish

The air-launched length follows [Boeing’s 151.5 in figure](https://www.boeing.com/content/dam/boeing/v2/company/history/pdf/Boeing_Products.pdf#page=66). [NAVAIR](https://www.navair.navy.mil/product/Harpoon) gives 151 in and a 13.5 in diameter. The 36 in nominal span agrees with the [Harpoon family table](https://www.designation-systems.net/dusrm/m-84.html). The model has no ship-launch booster.

![Paint and fastener detail in Godot](../previews/agm84-detail.jpg)
