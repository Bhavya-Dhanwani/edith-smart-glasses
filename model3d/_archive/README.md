# EDITH smart glasses — 3D models (v2)

Two Blender models of the two-screen EDITH build, dimensioned to the **real parts** and
verified by an automatic fit-check. Units: **millimetres**. Frame width **165 mm**.

## What changed in v2 (your feedback)
- **Nothing sticks out in front.** The HUD is projected the real way (Google-Glass style):
  the screen hides in a side **pod**, light runs along a channel in the top of the frame, and a
  **45° combiner glass sits *behind* the front lens** over the pupil. The image *looks* like it
  floats in front, but no part protrudes forward of the lens.
- **Every component is proven to fit.** A fit-check asserts each bay ≥ part size before export.
  All parts pass (camera, both boards, battery, both screens, speakers). See table below.

## Files
| File | What it is |
|---|---|
| `edith_final_look.blend` | Final-look glasses (black frame, amber lenses, 2 internal HUD screens). |
| `edith_printable.blend` | Printable model — 7 screwless snap-together parts. |
| `edith_printable_parts/*.stl` | One STL per printed part (lay each flat to print). |
| `edith_final_look_parts/*.stl` | One STL per look-model part. |
| `src/*.py` | Parametric Blender scripts — change any dimension and re-run. |
| `*_front/persp/side.png`, `explode_*.png`, `bay_right.png` | Reference renders. |

## Printed parts (printable model) — all snap/press, **no screws**
1. `EDITH_front` — frame + bridge + **camera pocket** + 2 **screen pods** + **45° combiner seats** (behind lens) + 2 **mic pockets** + hinge sockets + top light channels.
2. `temple_L`, `temple_R` — arm enclosures: compartments, cable holes, speaker grille, ear hooks, hinge pins.
3. `cover_L`, `cover_R` — clip onto temples (cantilever snap tabs into top/bottom windows).
4. `hudlid_L`, `hudlid_R` — clip over the back of each pod.

## Component fit — real size vs. bay (all PASS)
| Part | Real size (mm) | Location |
|---|---|---|
| SC3336 camera | 14 × 14 × 6 | bridge front, 4 mm lens aperture |
| INMP441 mic ×2 | 14 × 14 × 3 | front, ~56 mm apart, port to front |
| 0.85" IPS screen ×2 | 19 × 22.5 × 2.5 | corner pods |
| Luckfox + MT3608 | 37 × 21 (stacked, 8.5 deep) | right temple, front bay |
| XIAO ESP32-S3 | 21 × 17.5 × 4.5 | left temple, front bay |
| LiPo 602040 ×2 | 40 × 20 × 6 | each temple, middle bay |
| Speaker + MAX98357A | 24 × 15 (+ amp behind) | each temple, rear bay (grille → ear) |
| 22 mm combiner glass ×2 | 22 × 22 × 0.15 | 45° seat behind each lens |

Bays = part + 0.5 mm clearance per side. **Walls 2.0 mm (meat).** Temple cross-section:
**13 mm wide × 27 mm tall** (it has to clear the 21 mm-tall boards) × 122 mm + ear hook. Corner
pods **~16 × 25 × 29 mm** hold the screens. Cable holes link the bays front→ear.
**Full numbers for every part are in [DIMENSIONS.md](DIMENSIONS.md).**

> The temples are tall, not wide — that is the slim orientation. A 21 mm board can only be made
> thinner by laying it flat, which would make the temple stick *out* sideways instead. Tall-and-thin
> hugs the head and keeps the front profile slim.

## Assembly (screwless)
1. Press each **lens** into the groove on the back of its rim.
2. Drop the **0.85" screen + macro lens** into a pod; slide the **22 mm glass** into the 45° seat; clip on the **hudlid**.
3. Load boards / battery / speaker+amp into the **temple** bays; route wires through the cable holes.
4. Clip the **temple cover** on (snap tabs → windows).
5. Snap each **temple pin** into the **front hinge socket** — the arms fold.

## Print settings
- PETG (flexier snap tabs) or PLA. Walls 1.6 mm built in. Layer 0.16–0.2 mm.
- Print temples open-face-down, front rim-face-down, covers flat. Minimal supports.

> **Tune the fit with one test print.** Snap-tab tightness and the 0.4 mm clearance depend on your
> printer/material. Print one temple + cover first and adjust before committing the whole set.

## Sources (real dimensions)
- Frame width / parts / optics: the project site (edith.bhavyadhanwani.dev).
- XIAO ESP32-S3 21 × 17.5 mm (Seeed wiki). Luckfox Pico Mini A 28 × 21 (site).
- 0.85" 128×128 IPS module 19 × 22.5 mm (Waveshare). INMP441 ~14 × 14 (TDK/retailer).
- LiPo 602040 = 6 × 20 × 40 mm (standard cell code). Speaker 24 × 15 (site).
