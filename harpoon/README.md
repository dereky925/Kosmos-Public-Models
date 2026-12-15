# AGM-84L Harpoon · display model

![Three-quarter view of the white and blue display model](preview.png)

[Download the GLB](harpoon.glb) and import it directly into a 3D scene. The file contains one static mesh with five material slots. The nose faces local −X and the pivot sits near the center. The tree viewer remains a separate scene.

The white enamel, lettering and blue bands follow the [exhibit photograph](https://commons.wikimedia.org/wiki/File:AGM-84L_Harpoon_exhibited_(mod).jpg). A [second photograph](https://commons.wikimedia.org/wiki/File:AGM-84_Harpoon_carried_by_an_F-16.jpg) informed the distant silhouette. The proportions are approximate and the small Kosmos labels are fictional. All artwork is generated locally. No photographs are embedded.

## Regenerate

From the repository root, run Blender in a fresh background process. Tested with Blender 5.2.1.

```sh
blender --background --factory-startup --python-exit-code 1 --python harpoon/build.py
```

The script replaces harpoon.glb using the included 4096 × 1024 base color and 1024 × 256 roughness maps. To repaint them first, run `python3 harpoon/paint.py` with NumPy and Pillow 10.1 or newer. The lettering uses Arial Bold when available and falls back to the Pillow font. Rebuild the GLB after changing the PNGs.
