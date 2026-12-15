# Kosmos City · 1.0.0

[Download all 91 GLBs](https://github.com/dereky925/Kosmos-Public-Models/releases/download/city-v1.0.0/city-v1.0.0.zip) · [Machine-readable catalog](catalog.json) · [Credits and terms](CREDITS.md)

The repository contains 90 GLBs. The ZIP adds the 221 MB Vessel structure. Dimensions are local X × Y × Z bounds in metres, Y up. Every file has one mesh detail level. Counts refer to triangles before engine import. Previews use independent scales and approximate lighting.

## Godot 4.8

Copy the desired GLBs and [finish.gdshader](finish.gdshader) into your project. Leave the city folder’s .gdignore behind. It keeps these assets out of the tree viewer.

Keep the embedded materials for PBR entries. For UV0 entries, assign a ShaderMaterial using finish.gdshader as the MeshInstance3D material override. Preserve UV0, including values outside 0–1. In other engines, let `tag = floor(uv / 2)` and read linear RGB as `(u - 2*tag.x, v - 2*tag.y, tag.x / 32)`. The shader approximates paint and alloy. Procedural windows, lighting and projected paving textures from the simulator are separate effects.

## Street Furniture · 15

Street furniture and three street trees. These older trees are independent of the vegetation viewer.

![street-furniture previews of repository files](street-furniture.jpg)

| Model | Triangles | Bounds (m) | Material |
| --- | ---: | --- | --- |
| [Bags](street-furniture/Bags.glb) | 440 | 0.769 × 0.762 × 0.891 | UV0 |
| [Bench](street-furniture/Bench.glb) | 168 | 1.92 × 1.047 × 0.552 | UV0 |
| [BikeRack](street-furniture/BikeRack.glb) | 5,544 | 1.8 × 0.989 × 4.325 | UV0 |
| [Bin](street-furniture/Bin.glb) | 468 | 0.684 × 0.919 × 0.684 | UV0 |
| [Cafe](street-furniture/Cafe.glb) | 328 | 2.84 × 2.69 × 2.84 | UV0 |
| [Cart](street-furniture/Cart.glb) | 1,448 | 3.18 × 3.174 × 1.96 | UV0 |
| [Hydrant](street-furniture/Hydrant.glb) | 284 | 0.474 × 1.055 × 0.547 | UV0 |
| [LightPole](street-furniture/LightPole.glb) | 268 | 3.387 × 7.497 × 0.382 | UV0 |
| [Planter](street-furniture/Planter.glb) | 1,944 | 1.366 × 1.279 × 1.338 | UV0 |
| [Shelter](street-furniture/Shelter.glb) | 264 | 4.78 × 2.912 × 1.82 | UV0 |
| [Signal0](street-furniture/Signal0.glb) | 576 | 0.495 × 5.38 × 3.414 | UV0 |
| [Signal1](street-furniture/Signal1.glb) | 576 | 0.495 × 5.38 × 3.414 | UV0 |
| [Tree0](street-furniture/Tree0.glb) | 18,992 | 6.184 × 8.147 × 5.84 | UV0 |
| [Tree1](street-furniture/Tree1.glb) | 18,992 | 5.705 × 8.079 × 6.064 | UV0 |
| [Tree2](street-furniture/Tree2.glb) | 18,992 | 6.554 × 7.383 × 6.613 | UV0 |

## Vehicles · 15

The Auto series and lighter street cars are separate meshes. One copy of each Auto model serves both city and Times Square placements.

![vehicles previews of repository files](vehicles.jpg)

| Model | Triangles | Bounds (m) | Material |
| --- | ---: | --- | --- |
| [AutoBlack](vehicles/AutoBlack.glb) | 11,696 | 5.388 × 1.898 × 2.446 | UV0 |
| [AutoBlue](vehicles/AutoBlue.glb) | 11,568 | 5.022 × 1.481 × 2.34 | UV0 |
| [AutoCherry](vehicles/AutoCherry.glb) | 11,248 | 4.796 × 1.425 × 2.31 | UV0 |
| [AutoPearl](vehicles/AutoPearl.glb) | 11,376 | 4.942 × 1.76 × 2.358 | UV0 |
| [AutoSilver](vehicles/AutoSilver.glb) | 11,248 | 4.922 × 1.511 × 2.258 | UV0 |
| [AutoTaxi](vehicles/AutoTaxi.glb) | 11,960 | 5.062 × 1.722 × 2.304 | UV0 |
| [AutoVan](vehicles/AutoVan.glb) | 10,656 | 5.544 × 2.177 × 2.515 | UV0 |
| [Black](vehicles/Black.glb) | 1,896 | 4.733 × 1.66 × 2.174 | UV0 |
| [Blue](vehicles/Blue.glb) | 1,896 | 4.733 × 1.43 × 2.174 | UV0 |
| [Cherry](vehicles/Cherry.glb) | 1,896 | 4.733 × 1.478 × 2.174 | UV0 |
| [CityBus](vehicles/CityBus.glb) | 2,284 | 11.767 × 3.35 × 2.726 | UV0 |
| [Pearl](vehicles/Pearl.glb) | 1,896 | 4.733 × 1.54 × 2.174 | UV0 |
| [Silver](vehicles/Silver.glb) | 1,896 | 4.733 × 1.449 × 2.174 | UV0 |
| [Taxi](vehicles/Taxi.glb) | 2,088 | 4.733 × 1.862 × 2.174 | UV0 |
| [Van](vehicles/Van.glb) | 1,944 | 4.733 × 1.94 × 2.174 | UV0 |

## Pedestrians · 48

Street figures include the cyclist. Mint originals and their adapted instance meshes are listed separately. Use the instance versions for Kosmos placements.

![pedestrians previews of repository files](pedestrians.jpg)

| Model | Triangles | Bounds (m) | Material |
| --- | ---: | --- | --- |
| [instances/TSPerson00](pedestrians/instances/TSPerson00.glb) | 19,262 | 0.714 × 1.785 × 0.756 | PBR |
| [instances/TSPerson01](pedestrians/instances/TSPerson01.glb) | 19,574 | 0.587 × 1.68 × 0.373 | PBR |
| [instances/TSPerson02](pedestrians/instances/TSPerson02.glb) | 19,382 | 0.582 × 1.785 × 0.335 | PBR |
| [instances/TSPerson03](pedestrians/instances/TSPerson03.glb) | 19,330 | 0.681 × 1.785 × 0.352 | PBR |
| [instances/TSPerson04](pedestrians/instances/TSPerson04.glb) | 19,960 | 0.679 × 1.785 × 0.373 | PBR |
| [instances/TSPerson05](pedestrians/instances/TSPerson05.glb) | 18,888 | 0.709 × 1.785 × 0.402 | PBR |
| [instances/TSPerson06](pedestrians/instances/TSPerson06.glb) | 19,994 | 0.677 × 1.785 × 0.357 | PBR |
| [instances/TSPerson07](pedestrians/instances/TSPerson07.glb) | 19,228 | 0.827 × 1.34 × 1.044 | PBR |
| [instances/TSPerson08](pedestrians/instances/TSPerson08.glb) | 18,808 | 0.545 × 1.68 × 0.301 | PBR |
| [instances/TSPerson09](pedestrians/instances/TSPerson09.glb) | 19,284 | 0.621 × 1.785 × 0.377 | PBR |
| [instances/TSPerson10](pedestrians/instances/TSPerson10.glb) | 19,894 | 0.537 × 1.68 × 0.377 | PBR |
| [instances/TSPerson11](pedestrians/instances/TSPerson11.glb) | 19,592 | 0.629 × 1.785 × 0.575 | PBR |
| [instances/TSPerson12](pedestrians/instances/TSPerson12.glb) | 19,204 | 0.672 × 1.785 × 0.803 | PBR |
| [instances/TSPerson13](pedestrians/instances/TSPerson13.glb) | 18,878 | 0.728 × 1.68 × 0.521 | PBR |
| [instances/TSPerson14](pedestrians/instances/TSPerson14.glb) | 18,646 | 0.642 × 1.68 × 0.331 | PBR |
| [instances/TSPerson15](pedestrians/instances/TSPerson15.glb) | 19,430 | 0.572 × 1.68 × 0.359 | PBR |
| [instances/TSPerson16](pedestrians/instances/TSPerson16.glb) | 19,658 | 0.608 × 1.68 × 0.353 | PBR |
| [instances/TSPerson17](pedestrians/instances/TSPerson17.glb) | 19,588 | 0.59 × 1.68 × 0.39 | PBR |
| [instances/TSPerson18](pedestrians/instances/TSPerson18.glb) | 18,822 | 0.798 × 1.68 × 0.307 | PBR |
| [instances/TSPerson19](pedestrians/instances/TSPerson19.glb) | 19,330 | 0.639 × 1.785 × 0.366 | PBR |
| [mint/hiker-with-backpack](pedestrians/mint/hiker-with-backpack.glb) | 19,262 | 0.762 × 1.905 × 0.807 | PBR |
| [mint/japanese-woman-in-casual-clothes](pedestrians/mint/japanese-woman-in-casual-clothes.glb) | 19,574 | 0.663 × 1.898 × 0.422 | PBR |
| [mint/korean-man-in-casual-clothes](pedestrians/mint/korean-man-in-casual-clothes.glb) | 19,382 | 0.623 × 1.91 × 0.358 | PBR |
| [mint/man-in-casual-clothes](pedestrians/mint/man-in-casual-clothes.glb) | 19,330 | 0.728 × 1.907 × 0.376 | PBR |
| [mint/man-in-raincoat](pedestrians/mint/man-in-raincoat.glb) | 19,960 | 0.726 × 1.907 × 0.399 | PBR |
| [mint/man-in-winter-coat](pedestrians/mint/man-in-winter-coat.glb) | 18,888 | 0.756 × 1.902 × 0.429 | PBR |
| [mint/middle-aged-man](pedestrians/mint/middle-aged-man.glb) | 19,994 | 0.724 × 1.907 × 0.382 | PBR |
| [mint/person-in-wheelchair](pedestrians/mint/person-in-wheelchair.glb) | 19,228 | 1.168 × 1.893 × 1.474 | PBR |
| [mint/realistic-middle-aged-woman](pedestrians/mint/realistic-middle-aged-woman.glb) | 18,808 | 0.616 × 1.898 × 0.34 | PBR |
| [mint/realistic-young-man-in-hoodie](pedestrians/mint/realistic-young-man-in-hoodie.glb) | 19,284 | 0.663 × 1.905 × 0.402 | PBR |
| [mint/realistic-young-woman-in-hoodie](pedestrians/mint/realistic-young-woman-in-hoodie.glb) | 19,894 | 0.605 × 1.894 × 0.425 | PBR |
| [mint/tourist-with-camera](pedestrians/mint/tourist-with-camera.glb) | 19,592 | 0.673 × 1.911 × 0.616 | PBR |
| [mint/walking-pedestrian-man](pedestrians/mint/walking-pedestrian-man.glb) | 19,204 | 0.716 × 1.902 × 0.856 | PBR |
| [mint/walking-pedestrian-woman](pedestrians/mint/walking-pedestrian-woman.glb) | 18,878 | 0.823 × 1.898 × 0.589 | PBR |
| [mint/woman-in-casual-clothes](pedestrians/mint/woman-in-casual-clothes.glb) | 18,646 | 0.73 × 1.911 × 0.376 | PBR |
| [mint/woman-in-hijab](pedestrians/mint/woman-in-hijab.glb) | 19,430 | 0.645 × 1.896 × 0.405 | PBR |
| [mint/woman-in-raincoat](pedestrians/mint/woman-in-raincoat.glb) | 19,658 | 0.688 × 1.902 × 0.399 | PBR |
| [mint/woman-in-winter-coat](pedestrians/mint/woman-in-winter-coat.glb) | 19,588 | 0.669 × 1.903 × 0.441 | PBR |
| [mint/woman-with-shopping-bags](pedestrians/mint/woman-with-shopping-bags.glb) | 18,822 | 0.908 × 1.912 × 0.35 | PBR |
| [mint/young-man-in-leather-jacket](pedestrians/mint/young-man-in-leather-jacket.glb) | 19,330 | 0.684 × 1.911 × 0.392 | PBR |
| [street/Cyclist](pedestrians/street/Cyclist.glb) | 2,156 | 1.8 × 1.748 × 0.571 | UV0 |
| [street/Person0](pedestrians/street/Person0.glb) | 1,264 | 0.475 × 1.654 × 0.599 | UV0 |
| [street/Person1](pedestrians/street/Person1.glb) | 1,276 | 0.563 × 1.761 × 0.624 | UV0 |
| [street/Person2](pedestrians/street/Person2.glb) | 1,456 | 0.705 × 1.805 × 0.647 | UV0 |
| [street/Person3](pedestrians/street/Person3.glb) | 1,264 | 0.468 × 1.703 × 0.614 | UV0 |
| [street/Person4](pedestrians/street/Person4.glb) | 1,412 | 0.582 × 1.876 × 0.661 | UV0 |
| [street/Person5](pedestrians/street/Person5.glb) | 1,264 | 0.444 × 1.768 × 0.635 | UV0 |
| [street/Person6](pedestrians/street/Person6.glb) | 1,264 | 0.45 × 1.831 × 0.655 | UV0 |

## Architecture · 10

Manhattan architectural layers. Several are partial meshes, including the Chrysler crown. Empty space between details is intentional. Combine these with a building shell where needed.

![architecture previews of repository files](architecture.jpg)

| Model | Triangles | Bounds (m) | Material |
| --- | ---: | --- | --- |
| [LM10HudsonYards](architecture/LM10HudsonYards.glb) | 37,652 | 89.445 × 273.158 × 54.7 | UV0 |
| [LM15HudsonYards](architecture/LM15HudsonYards.glb) | 77,592 | 28.94 × 138.807 × 44.34 | UV0 |
| [LM30HudsonYards](architecture/LM30HudsonYards.glb) | 85,620 | 62.729 × 286.01 × 49.403 | UV0 |
| [LM35HudsonYards](architecture/LM35HudsonYards.glb) | 70,652 | 45.371 × 309.3 × 49.074 | UV0 |
| [LM50HudsonYards](architecture/LM50HudsonYards.glb) | 37,356 | 96.501 × 282.285 × 51.258 | UV0 |
| [LM55HudsonYards](architecture/LM55HudsonYards.glb) | 38,840 | 45.281 × 197.675 × 49.18 | UV0 |
| [LMCentralParkTower](architecture/LMCentralParkTower.glb) | 47,492 | 31.951 × 429.89 × 31.38 | UV0 |
| [LMChryslerBuilding](architecture/LMChryslerBuilding.glb) | 175,632 | 34.197 × 71.873 × 41.197 | UV0 |
| [LMOneWorldTradeCenter](architecture/LMOneWorldTradeCenter.glb) | 67,856 | 61.74 × 478.911 × 61.74 | UV0 |
| [LMTheShed](architecture/LMTheShed.glb) | 73,476 | 56.0 × 47.46 × 48.2 | UV0 |

## Landmarks · 3

Empire State Building details and the Hudson Yards Vessel plaza. ESBDetails is an overlay. The full Vessel structure is a large release-only model. Its paving is separate.

![landmarks previews of repository files](landmarks.jpg)

| Model | Triangles | Bounds (m) | Material |
| --- | ---: | --- | --- |
| [ESBDetails](landmarks/ESBDetails.glb) | 173,600 | 50.0 × 118.064 × 36.75 | UV0 |
| [LMVessel (ZIP only)](https://github.com/dereky925/Kosmos-Public-Models/releases/download/city-v1.0.0/city-v1.0.0.zip) | 2,046,939 | 96.0 × 47.08 × 118.908 | UV0 |
| [LMVesselPaving](landmarks/LMVesselPaving.glb) | 9,306 | 85.0 × 0.033 × 106.454 | UV0 |
