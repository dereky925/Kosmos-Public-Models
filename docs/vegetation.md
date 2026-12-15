# Vegetation field notes

Use the [vegetation skill](../.agents/skills/kosmos-vegetation/SKILL.md) when adding models. Append observations here with the scene, settings and limits of the test.

## Alpine forest

The visual target was a dense hillside of narrow dark spires broken by sunlit yellow-green crowns. Subalpine fir, Engelmann spruce and European larch approximate those shapes. This is an illustrative mix of species from different regions. The 4,703 live placements include three forms per species. Procedural snags break up the canopy. The baseline uses Douglas-fir, red spruce and western redcedar on the same route, without snags. Both the species change and the baseline shadow setting affect the comparison.

Overlapping larch sprays merged into solid blades in the first close pass. Thinning the needle clusters restored holes between sprays. Check against bright sky and dark neighboring trees. Losing the texture alpha during import causes a similar artifact.

The fixed route uses ten high-detail trees, middle geometry nearby and a startup bake of nine silhouettes farther away. Neighboring crowns shade one another through per-instance color. Limiting the highest detail to ten and tightening the middle-distance region reduced p95 from 16.54 ms to 12.48 ms in separate runs. The distant crowns face this route. For unrestricted flight, retest from above and behind and use distance-based transitions or multi-angle impostors.

## Reproduce a comparison

From the repository root with Godot 4.8 stable on PATH, substitute Ridge for Alpine to measure the forest floor. Add --baseline after the argument separator for the earlier pass or --no-contact for the native shadow comparison.

```sh
godot --headless --import
godot --resolution 1920x1080 --disable-vsync --single-threaded-scene res://Alpine.tscn -- --bench
godot --resolution 1920x1080 --write-movie alpine.avi --fixed-fps 60 --quit-after 493 res://Alpine.tscn -- --film
ffmpeg -i alpine.avi -vf 'trim=start_frame=13:end_frame=493,setpts=PTS-STARTPTS' -an -c:v libx264 -crf 15 -pix_fmt yuv420p alpine.mp4
```

Compare identical camera frames. Keep the last 480 frames for the eight-second movie. Measure live runs separately after 120 warmup frames. The TIMES line gives 480 callback intervals in milliseconds. Compute FPS as 480000 divided by their sum and p95 as the 456th sorted interval. Count intervals above 1000/60 ms. Startup import and atlas bake are excluded.

## Measured on Apple M1 Pro

Godot 4.8 stable, Metal Forward+, 1920 × 1080, VSync off. Each entry is a single pass.

| Scene | Baseline FPS | Updated FPS | Updated p95 ms | Late frames | Updated FPS without native contacts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ridge | 103.40 | 77.46 | 14.707 | 4/480 | 84.54 |
| Alpine | 111.19 | 97.14 | 12.482 | 0/480 | 108.34 |

C toggles native directional contact shadows. Ridge also uses a baked ground shading field which stays active during the toggle. Check the grass at the camera edge and around roots where screen-space shadows can disappear.

## Sonoran tumbleweed

Rebuild with `python3 tumbleweed/build.py` and reimport. The close pass exposed coarse grass and a shrub across the camera. Desert now uses the desert ground-cover mask and a clear lane. Branch tips curl inward so the open crown stays legible from multiple angles. The projected convex hull supplies the lowest supporting point for each rotation. Scripted hops add clearance. This assumes flat ground and rotation around Z.

Use the Alpine commands with Desert.tscn, 373 movie frames and a trim end of 373. The desert benchmark measures 360 intervals after 120 warmup frames. The final pass averaged 107.23 FPS with 9.979 ms p95 and zero late intervals on the same M1 Pro. Only three tumbleweeds were moving. This test does not cover a large field of them.
