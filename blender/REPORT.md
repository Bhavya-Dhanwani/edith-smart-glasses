# EDITH glasses: build report

Rebuild everything: `blender -b -P blender/build_edith.py -- stl render`. All sizes are in `blender/parts_dimensions.yaml`. The full report with pictures and diagrams is [EDITH_Design_Report.pdf](../report/EDITH_Design_Report.pdf).

## What changed in version 2

| | Version 1 | Version 2 |
|---|---|---|
| **Arm thickness** | 19.3 mm | **12.0 mm** (38% thinner) |
| Optician lens | 47 × 36 mm | 44 × 32 mm, bridge 21 (same distance between the pupils) |
| HUD cover glass | 22 × 22 mm | 18 × 18 mm, a [standard size](https://www.fishersci.com/shop/products/glass-microscope-slides-coverslips/S13604) |
| Overall width | 197.7 mm | 192.7 mm |
| Printed parts | 7 | 9 (two battery covers added) |
| Total weight | 183 g | 187 g |

The battery was the reason for the thick arms: it lay on top of the boards. Each battery now sits in its own pod behind the ear. This breaks your rule "keep the part behind the ear thin and light", but nothing else makes the arm this much thinner with the same parts. Version 1 is saved in `archive_v1/`.

## Read this first

The model prints and fits on the computer. These points need your decision, or a measurement, before you order the print.

1. **It does not look like normal glasses.** The SC3336 Camera (B) is a 25 × 24 mm board, 23.95 mm deep, so it needs a bump that sticks out about 23 mm past the front on the left. The front is also thick because the screen, macro lens and 45° glass sit side by side. A much smaller camera module is the only real fix.
2. **It is heavy: about 187 g.** Left arm 65 g, right arm 35 g, so it will lean to the left. See "Weight".
3. **The arms fold to 90°, not 95°.** Past 90° they would hit the HUD housings. **Fold the left arm first, then the right on top. Open the right first, then the left.**
4. **Many part sizes, and the macro lens focal length, are not confirmed.** See "Measure with calipers". A wrong size means a wrong pocket, so measure before printing.
5. **The cover glass is a safety risk.** It is 0.15 mm glass, 15 mm from your eye, and breaks easily. Never wear it without the optician lens fitted and clear film over the glass, or replace it with a thin clear plastic sheet of the same size.
6. **Check one resistor.** See "Wiring point to check".
7. **Turn the camera switch off to charge.** The Luckfox uses about 270 to 330 mA from the batteries, and the charger gives about 100 mA. So I added a third SS-12D00 in the wire to MT3608 IN+. It is on top of the left arm, 16 mm behind the mute switch. Main switch on and camera switch off: it charges. The MT3608 clip moved about 6 mm forward to make room.
8. **The main switch is near its limit.** All current goes through it, an estimated 450 to 580 mA before any sound. The SS-12D00 is rated for 500 mA. Use one rated for 1 A or more. Numbers and sources are in [analysis.md](../report/analysis.md) and the PDF.

## Fit checks

| Check | Result |
|---|---|
| Electronic part against printed part, open and at every fold step | 0 intersections |
| Electronic part against electronic part | 0 intersections |
| Printed part against printed part, 0° to 90° in 5° steps, both arms | 0 intersections, except the detent bump (0.18 mm³, on purpose: it holds the arm open) |
| Camera 98.3° view cone against printed parts, open | Clear |
| Eye → cover glass → macro lens → screen, both sides | Clear |
| Hinge wires, every 5° from 0° to 90° | Never pinched. Smallest gap 0.75 mm |
| Wires inside front and arms | Clear of the plastic |
| Mesh: manifold, flipped faces, self-intersections, loose pieces | 0 problems on all 9 parts |
| Walls under 1.2 mm | None, except the snap hooks (1.0 mm, as you asked) |

**3D-Print Toolbox:** the add-on is not installed in this Blender, so I did not run it. The script runs the same kinds of test (manifold, intersections, thickness). The STL files were also opened in a second program, trimesh, and are all watertight.

All of this is geometry on the computer. Nothing has been printed, so snap force and hinge feel are untested.

## Printed parts

Sizes are in print position. Weights are for solid PETG at 1.27 g/cm³. Walls are mostly 1.4 mm, so 4 print walls make them nearly solid anyway.

| File | Size, mm | Weight | Job |
|---|---|---|---|
| `front_body.stl` | 168.6 × 45.6 × 50.7 | 38.2 g | Lens rims, HUD pockets, wire channel, hinge posts |
| `front_face.stl` | 168.6 × 45.6 × 6.8 | 20.9 g | Snap-on front |
| `temple_L.stl` | 38.4 × 122.2 × 29.6 | 15.9 g | Left arm with the camera bump |
| `plate_L.stl` | 54.8 × 148.8 × 9.8 | 9.4 g | Left inner plate with battery pod |
| `pod_cover_L.stl` | 43.9 × 48.5 × 2.4 | 1.9 g | Left battery cover |
| `camera_cover.stl` | 26.8 × 28.2 × 2.4 | 1.0 g | Cover under the camera |
| `temple_R.stl` | 24.8 × 87.5 × 12.0 | 7.3 g | Right arm |
| `plate_R.stl` | 54.8 × 136.2 × 9.8 | 8.9 g | Right inner plate with battery pod |
| `pod_cover_R.stl` | 43.9 × 48.5 × 2.4 | 1.9 g | Right battery cover |
| **Total** | | **105.2 g** | Supports are extra |
| `test_hinge.stl` | 42.8 × 24.8 × 12.4 | 2.9 g | Test piece |
| `test_hook.stl` | 54.0 × 18.0 × 12.0 | 2.0 g | Test piece |

The total is 5.2 g over your 100 g budget, before supports.

**Whole glasses, open:** 192.7 mm wide, 189.3 mm deep, 65.0 mm high.
**Straight part of each arm:** 12.0 mm thick, 24.8 mm high. The left arm is 38.4 × 29.6 mm at the camera.
**Battery pod behind each ear:** 9.8 mm thick, 23.4 mm high, 49.8 mm long, sloping down at 38°.

### Walls and clearances

| | mm |
|---|---|
| General walls | 1.4 |
| Hinge knuckles | 1.6 |
| Pockets, each side | 0.3 |
| Hinge moving faces | 0.3 |
| Snap fits | 0.2 |
| Space for the wire bundle along the top of the arm | about 3 |
| Hooks: length, thickness, overhang | 6.0, 1.0, 0.6 |

Hooks: 6 on the front, 6 on each arm plate, 4 on the camera cover, 4 on each battery cover. Each one has a small window where a thin tool can press it. The calculated bending strain is about 2.5% (1.5 × thickness × overhang ÷ length²).

## Weight

| | Electronics and lenses | Print | Total |
|---|---|---|---|
| Front | 24.4 g | 59.1 g | 83.4 g |
| Left arm | 36.7 g | 28.2 g | 64.9 g |
| Right arm | 17.3 g | 18.1 g | 35.4 g |
| Wires (estimate) | | | 3.0 g |
| **Whole glasses** | | | **186.6 g** |

Published weights: XIAO 2.17 g, or 2.64 g with antenna. Camera 12 g (Waveshare's listed weight). Battery about 9 g. MT3608 about 4.4 g. The other part weights are my estimates.

To make it lighter and better balanced, in order of effect:

1. Use a smaller camera module. This removes the bump and most of the left-side weight.
2. Use one HUD eye instead of two. This removes a screen, a macro lens and one thick front corner.
3. Use a smaller macro lens. The 24 mm ring sets the thickness of the front.
4. Add a neck strap for the first version.

## What did not fit, and what I changed

| Your request | What I did | Why |
|---|---|---|
| Small camera bump | Large bump | Real camera size, see above |
| Fold to 95° | 90° | The arms reach the HUD housings |
| Batteries in the straight part | In pods behind the ears | The only way to get 12 mm arms |
| USB-C facing the back end | USB-C faces **down**, under the right arm | The battery pod is at the back end now. The port is hidden when worn |
| Mic holes on the top edge | Mic 1 on top. Mic 2 on the outer side of the right arm | The mic is 14 mm wide, so it cannot lie flat in a 12 mm arm |
| Both hinges in the same place | Right hinge is about 13 mm further back | Two arms cannot fold into the same space, so one lies on top of the other |
| Battery in first | Boards first, battery last | It is safer to connect the battery last |
| Each arm split into two equal shells | A deep arm shell and a flat inner plate | The hooks can then lie flat on the print bed, which makes them strong |
| microSD reachable | Take off the inner plate | The board sits inside the arm |
| MT3608 trim pot reachable | Set it **before** closing. It can be reached again with the inner plate off | It faces the inside of the arm |
| Closed HUD channel | Closed around the screen and macro lens, open after the lens | A closed tube would block your normal view |

**Small things you can see:** thin slits at the hook windows, and the wires in the hinge gap from some angles. Black tape inside, and black heat-shrink on the hinge wires, hides both.

## Measure with calipers

I could not confirm these. The value in the model is an assumption. Measure yours, change the number in `parts_dimensions.yaml` and rebuild.

| Item | Parameter | In the model, mm |
|---|---|---|
| Macro lens **focal length** (sets the lens-to-screen distance) | `LENS_SCREEN` | 15 |
| Macro lens ring: outside diameter, thickness | `RING_D`, `RING_T` | 24, 5 |
| Screen module thickness | `SCR_T` | 3.6 |
| Luckfox thickness, including parts | `LUCK` | 6.0 |
| Camera: lens centre below the board's top edge | `CAM_CTOP` | 8.9 |
| Camera: lens holder, front glass radius | `CAM_BASE`, `CAM_FRONT_R` | 22.5 × 16 × 4, 5 |
| MAX98357A amp | `AMP` | 18 × 18 × 3 |
| Speaker | `SPK` | 24 × 15 × 4.5 (sold from 3.5 to 5.7 thick) |
| INMP441 mic: diameter, thickness | `MIC_D`, `MIC_T` | 14, 3 |
| MT3608 (some versions are 14 mm tall and will **not** fit) | `BOOST` | 36 × 17 × 6.5 |
| SS-12D00 switch | `SW`, `SW_LEVER` | 8.6 × 3.6 × 3.5, 4 |
| Antenna | `ANT` | 30 × 6 × 0.3 |
| USB-C overhang on the XIAO | `XIAO_USB` | 1.3 |
| Battery with its protection board | `BAT` | 44 × 20 × 6 |
| Your own glasses, and where your ear starts (`Y_BEND`, 132.6 mm behind the front) | `LENS_W`, `LENS_H`, `BRIDGE` | 44, 32, 21 |

The camera ribbon length and bend are also not confirmed. Try the bend by hand before closing.

**Focal length test:** hold the macro lens over a lit screen and move it until distant-looking text is sharp. The distance from lens to screen is your `LENS_SCREEN`. If it is much more than 15 mm, the front becomes wider.

## Confirmed sizes

| Part | Size, mm | Source |
|---|---|---|
| XIAO ESP32-S3 | 21 × 17.8 × 5.0 (your list said about 4) | [Seeed datasheet](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_ESP32-S3_Series_Datasheet-26.11.3.pdf) |
| SC3336 Camera (B) | 25 × 24, 23.95 deep, lens Ø14, 98.3° | [Waveshare](https://www.waveshare.com/sc3336-3mp-camera-b.htm) |
| Luckfox Pico Mini A | 28.14 × 21.00 | [Waveshare](https://www.waveshare.com/luckfox-pico-min.htm) |
| 0.85" screen module | 19.0 × 22.5, active area 15.21 | [Waveshare](https://www.waveshare.com/0.85inch-lcd-module.htm). Yours is generic, so check it |

Seller pages used only as a guide: [INMP441](https://oe2.open-electronics.org/?p=46708), [speaker](https://www.digikey.com.au/en/products/detail/soberton-inc/WSPH-2415/9924444), [LiPo 602040](https://www.ufinebattery.com/products/3-7-v-400mah-lithium-ion-battery-602040/), [MT3608](https://protosupplies.com/product/mt3608-mini-adjustable-dc-dc-boost-module/). Hook formula: [Fictiv](https://www.fictiv.com/articles/how-to-design-snap-fit-components).

## Wiring point to check

Your wiring has the right amp's SD pin going through 330 kΩ to **GND**, to make it the right channel. That probably does not work. The amp picks its channel from the voltage on SD: about 0.77 to 1.4 V means right, and lower than that means a mix of both or off ([Adafruit pinouts](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts)). A resistor to GND can only lower that voltage.

330 kΩ from SD to **VIN** should land in the right range. I calculate about 0.8 to 1.2 V, depending on the battery and on whether your board already has a 1 MΩ resistor. Test it on the bench and measure SD before soldering. I did not change the wiring plan.

## Hinge wires

The right hinge carries 16 wires and the left hinge 11, all 30 AWG (0.6 mm). Sixteen wires with 50% spare room need 8.6 mm². The opening is 5.2 × 9.8 mm, about 51 mm². The wires pass straight through the hinge axis, so they bend but do not stretch.

## Print settings

PETG, 0.4 mm nozzle, 0.12 to 0.16 mm layers, 4 walls, 30% gyroid. Do not use PLA, because the hooks would crack. The STL files are already turned the right way.

| Part | Lies on | Supports |
|---|---|---|
| `front_face` | Its front | None |
| `front_body` | Its split side | **Yes.** The lens ledge sticks out 1.8 mm, so the rest of that side is lifted off the bed |
| `temple_L` | Its top | **Yes.** Inside the arm and under the far hinge arm |
| `temple_R` | Its outer side | **Yes.** A little, under the hinge arms |
| `plate_L`, `plate_R`, `camera_cover`, `pod_cover_L`, `pod_cover_R` | Flat | None. The hooks lie along the layers |

Ask the print service to remove all support from the V-groove, the wire channel and the hinge sockets.

**Order `fit_gauge.stl`, `test_hinge.stl` and `test_hook.stl` first, about 23 g together.** You order prints from a service, so this means two orders. It is still cheaper than a wrong 105 g print. If you can only order once, know that the snap fits are untested.

**After the test:** If they are too tight, raise `CLR` (hinge) or `FIT` (hooks) by 0.05 and rebuild.

**Heat:** Seeed's datasheet says the XIAO's thermal pad can reach about 78 °C under constant load. PETG softens at around that temperature, so do not run it flat out for long inside the closed arm.
