# Visual references for the two radar missile models

[AIM-7 GLB](../godot/models/aim7.glb) · [Blender](../blender/aim7.blend) · [Hinges](../godot/models/aim7.json)

![AIM-7 in the Godot inspector](../previews/aim7.png)

[AIM-120 GLB](../godot/models/aim120.glb) · [Blender](../blender/aim120.blend) · [Hinges](../godot/models/aim120.json)

![AIM-120 in the Godot inspector](../previews/aim120.png)

These are exterior game props. The blue bands depict training examples. Serial numbers, finer paint marks, pivot positions and preview angles are artistic choices. Subtle mottling, fine scuffs and printed inventory marks use original UV maps.

## AIM-120C AMRAAM

![AMRAAM finish in Godot](../previews/aim120-detail.jpg)

The [C-specific Raytheon sheet, page 2](https://www.midkiff.cz/obj/firma_produkt_priloha_5_soubor.pdf#page=2) and [Navy environmental appendix](https://media.defense.gov/2020/Jul/14/2002456822/-1/-1/0/JAX-FEIS-OEIS-VOL2-APPENDICES.PDF#page=183) distinguish the clipped wings from the rear fins. The selected nominal dimensions are 12 ft long and 7 in across the body, with 17.5 in between wing tips and 17.6 in between fin tips. The [USAF family sheet](https://www.af.mil/About-Us/Fact-Sheets/Display/Article/104576/aim-120-amraam/) gives a slightly different length of 143.9 in and a larger family span.

* [33rd Aircraft Maintenance Squadron footage at 0:03](https://www.youtube.com/watch?v=1FymqOhp4UU&t=3s) shows a CATM-120C on a cart. The render follows its stacked black lettering, blue bands, quartered disk and pale grey finish. The frame looks along the opposite side from the nose-left review render. The modeled fins are installed, whereas the frame exposes the attachment points.
* [NewDaily wingtip photograph](https://image.newdaily.co.kr/site/data/img/2013/07/20/2013072000024_0.jpg) supplied the side profile, spacing and clipped outlines of both sets of fins. The four aft fins have individual Tail_1 through Tail_4 nodes. The mid-body wings stay fixed.
* [Raytheon oblique photograph](https://prd-sc102-cdn.rtx.com/raytheon/-/media/ray/rmd/lang/ja/capabilities/products/amraam-missile/2021-06/images/amraam-gal8.jpg) guided the tiny nose cap, pale radome and raised longitudinal fairing. [AMRAAM detail photograph](https://img.gazeta.ru/files3/808/20959808/20190618_gaf_u40_6991-pic4_zoom-1500x1500-28122.jpg) guided the metallic surface facets, small stencil marks and panel fasteners. Its longer triangular wing belongs to a different configuration.

## AIM-7M Sparrow

![Sparrow fittings and wing finish in Godot](../previews/aim7-detail.jpg)

The [USAF Sparrow sheet](https://www.af.mil/About-Us/Fact-Sheets/Display/Article/104575/aim-7-sparrow/) gives 12 ft overall, an 8 in body and 40 in across the wings. These imperial figures are the scale reference. The published metric equivalents are rounded differently.

* [US Navy photograph 051108-N-6652A-162](https://commons.wikimedia.org/wiki/File:US_Navy_051108-N-6652A-162_An_Aviation_Ordnanceman_positions_himself_next_to_an_AIM-7_Sparrow_missile,_loaded_on_an_F-A-18C_Hornet,_as_he_gets_a_better_view_of_an_aircraft_as_it_launches.jpg) and [US Navy photograph 051113-N-3488C-060](https://commons.wikimedia.org/wiki/File:US_Navy_051113-N-3488C-060_Aviation_Ordnancemen_inspect_an_inert_AIM-7_Sparrow_air-to-air_missile,_loaded_on_an_F-A-18E_Super_Hornet.jpg) supplied the short ivory nose, paired dark stripes with a serial between them, training band and contrasting metal wings.
* [F-14 display close-up](https://live.staticflickr.com/65535/47076128344_f533aebcd0_b.jpg) guided the rear strips and spacing of the blue bands. [F-14 and Sparrow profile](https://commons.wikimedia.org/wiki/File:F-14A_Tomcat_of_VF-201_launches_AIM-7M_c1987.jpg) helped distinguish the larger central wings from the smaller tail set. The four central wings move on Wing_1 through Wing_4. The tail stays fixed. This model uses still photographs for comparison.
