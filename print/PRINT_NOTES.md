# Print notes

1. Print `fit_gauge.stl`, `test_hinge.stl` and `test_hook.stl` first. Together they are about 23 g.
2. Push each real part through its window in the gauge. It should drop through with a little play. Then slide its thickest point into its slot on the lower edge.
3. If a part does not fit, or is very loose, measure it with calipers. Correct the number in `blender/parts_dimensions.yaml` and rebuild.
4. Try the hinge and the hooks. Too tight: raise `CLR` (hinge) or `FIT` (hooks) by 0.05 and rebuild.
5. Then print the 9 parts.

The gauge cannot check the macro lens focal length. Do the test in the report first, because it changes the width of the front.

## Settings
- PETG, matte black. Not PLA: the hooks would crack.
- 0.4 mm nozzle, 0.12 to 0.16 mm layers, 4 walls, 30% gyroid.
- The STL files already lie the right way. Do not rotate them. Units are millimetres.
- Largest part: 168.6 × 45.6 × 50.7 mm, so a 180 × 180 mm bed is enough.
- Remove all support from the lens groove, the wire channel and the hinge sockets.

## The 9 parts: 105 g, about 7 hours before supports
| Part | File | Lies on | Supports | Grams | Time |
|---|---|---|---|---|---|
| Front body | `front_body.stl` | Split side down | Yes: under the raised side and the hinge posts | 38.2 | 2 h 23 min |
| Front face | `front_face.stl` | Front down | No | 20.9 | 1 h 18 min |
| Left arm | `temple_L.stl` | Top down | Yes: inside the arm and under the far hinge arm | 15.9 | 59 min |
| Left inner plate | `plate_L.stl` | Flat | No | 9.4 | 35 min |
| Left battery cover | `pod_cover_L.stl` | Flat | No | 1.9 | 7 min |
| Camera cover | `camera_cover.stl` | Flat | No | 1.0 | 4 min |
| Right arm | `temple_R.stl` | Outer side down | Yes: a little, under the hinge arms | 7.3 | 27 min |
| Right inner plate | `plate_R.stl` | Flat | No | 8.9 | 33 min |
| Right battery cover | `pod_cover_R.stl` | Flat | No | 1.9 | 7 min |

Times are rough. They use the volume and 3.5 mm³ per second, without supports or travel. Trust your slicer or print service instead.

## Test pieces
| File | Grams | Time | Lies on | Supports |
|---|---|---|---|---|
| fit_gauge | 17.9 | 1 h 7 min | Labels up | No |
| test_hinge | 2.9 | 11 min | As it lies in the file | Yes: a little, under the hinge arms |
| test_hook | 2.0 | 7 min | As it lies in the file | No |
