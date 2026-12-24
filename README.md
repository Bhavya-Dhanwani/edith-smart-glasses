# EDITH smart glasses

3D-printed glasses with a camera, two small displays, two speakers, two mics and Wi-Fi. The 9 printed parts click together without screws.

| Folder | What is in it |
|---|---|
| `print/` | STL files, the fit gauge, two test pieces and the print notes. Start here |
| `report/` | PDF report, and the same numbers as text |
| `docs/` | List of printed parts. `src/` has the scripts that make the documents and diagrams |
| `assembly/` | Build guide with every wire, a picture per step, and the videos |
| `images/diagrams/` | 11 wiring, power, optics, camera and balance diagrams |
| `blender/` | The model with animations, all sizes, the build script and `renders/` |
| `cad/` | STEP file of the whole model |
| `site/` | The website: live 3D glasses and scroll-driven films |
| `edits_preview/` | The scripts that cut the four films. The films themselves are in `site/src/assets/` |
| `archive_v1/` | The first version, with thicker arms |

## Order of work
1. Read page 2 of [the report](report/EDITH_Design_Report.pdf). It lists what to fix or decide first.
2. Print `print/fit_gauge.stl`, `test_hinge.stl` and `test_hook.stl`. Try every real part in the gauge.
3. Measure the macro lens focal length.
4. Put the right numbers in `blender/parts_dimensions.yaml` and rebuild.
5. Print the 9 parts and follow [the build guide](assembly/ASSEMBLY.md).

## Run the website
```
cd site
npm install
npm run dev
```

## Rebuild
Run these from this folder. The first one needs Blender 5.3.

```
blender -b -P blender/build_edith.py -- stl render dump=_dump      # checks, STL files, pictures, .blend
```

The other files need Python 3.12 and `pip install cadquery matplotlib trimesh scipy networkx pillow`:

```
python cad/make_step.py _dump               # STEP file
python docs/src/diagrams.py _dump           # diagrams
python docs/src/documents.py _dump          # PDF, analysis, parts list, print notes (needs Microsoft Edge)
```

Then delete `_dump/`. The videos, the step pictures and the `part_` pictures are not rebuilt by these commands.

## Known limits
- Nothing has been printed yet. All results are calculated.
- Turn the camera switch off to charge, or the batteries drain. It is the rear lever on the left arm.
- It weighs about 187 g and leans to the left.

## Credits
The film edits are fan-made for a college project. Footage belongs to Marvel and Sony, and the songs to their artists. No rights are claimed. The source clips and songs are not included.
