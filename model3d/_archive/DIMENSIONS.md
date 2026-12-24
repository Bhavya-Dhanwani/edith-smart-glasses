# EDITH glasses — dimensions & fit (site model, two-screen)

Geometry copied verbatim from the `window.GLB.two` build on
edith.bhavyadhanwani.dev/model, scaled to real size, split into parts and
hollowed. Units = mm.

> **Usable build:** files `site_two_usable.blend` + `site_two_usable_parts/`.
> All the internal `int_` placeholder parts are deleted — the cavities are
> empty, ready for your real components. Temples **fold** on a snap hinge;
> every cover **presses on and clicks** (no screws).

## Folding snap hinge (per side)
- Axis: vertical, in the gap behind the frame end (X ≈ ±79, Y ≈ 50).
- **Temple** carries a Ø3.2 mm pin (with a retaining lip at the bottom) + an upper knuckle.
- **Frame** carries two C-sockets: bore Ø3.5 (pin Ø3.2 → 0.15 mm each side, rotates free); back-facing slot 2.8 mm wide (< pin Ø → press the pin in and it **clicks**).
- Temples swing ~100° and cross in the middle like normal glasses; the frame end acts as the open-stop.
- **Tune on a test print:** slot width sets the click tension — widen 0.1–0.2 mm if too stiff, narrow if loose.

## Overall
- Front width: **165**, lens area ~119 × 37, frame depth ~48
- Temple: **17 wide × ~35 tall** at the hinge block, tapering to a thin blade over the ear, ~125 long
- Walls left by the pocket carve: ~1.5–2 mm around each part

## Printable parts (STLs in `site_two_parts/`)
| Part | Notes |
|------|-------|
| `frame_front` | frame + camera boss + nose bridge |
| `temple_L` / `temple_R` | hollow arms, pockets carved for the placed parts |
| `temple_L_cover` / `temple_R_cover` | flush bottom covers, 2 snap hooks each, no screws |
| `lenses` (in .blend) | print clear or leave out |

## Component pockets (carved from the site's own `int_` placeholders, +0.4 mm clearance)
Each pocket sits exactly where the site author placed the part.

**Left temple block:** XIAO ESP32-S3 (15×18×21), + mics (14×14) and speaker toward ear
**Right temple block:** Luckfox (5×28×21) + MT3608 boost + LiPo 602040 (12×42×20) + speaker
**Front / bridge:** SC3336 camera (14×14), 0.85″ screens (19×22.5) at the hinge corners, HUD optics behind each lens

## Honest limits
- The **hinge block** (first ~55 mm of each arm) is thick enough for the main boards — real pockets with walls.
- The **slim ear section** is the site's look shape (thin blade); the ear-end parts (speaker/amp) sit in shallow pockets, not fully enclosed. Thicken that section if you want them boxed in.
- **Snap-fit tightness** can't be verified in software — print one temple + cover in PETG first and tune the 0.4 mm clearance.

## Reference
`components_reference` collection in `site_two_printable.blend` keeps every `int_` placeholder so you can see exact placement; those are not printed.
