# OOBB 90-degree beam, 5 positions (74 mm)

<!-- workshop:start -->
## Recreate this design

[Design](README.md) · [Edit inputs](../../config/part_details/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/working.yaml) · [Resolved record](working.yaml) · [Populated record](../../parts_source/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/working.yaml) · [Project workflow](../../README_AI.md)

Full ID `oobb_part_plate_90_degree_1_width_5_height_14_mm_depth`

Input | Value
---|---
`width` | `1` OOBB
`height` | `5` OOBB
`thickness` | `14` mm
`corner_radius` | `2.0` mm
`fabrication.assembly` | `False`
`fabrication.cut_stock` | `False`

Run from the repository root with Python 3.12 and OpenSCAD on PATH. The output goes to `build/recreate/` under this ID. This exports the committed geometry. Use the source workflow below after changing parameters.

```python
from pathlib import Path
import subprocess
import shutil

part = Path("parts") / "oobb_part_plate_90_degree_1_width_5_height_14_mm_depth"
output = Path("build") / "recreate" / part.name
output.mkdir(parents=True, exist_ok=True)
cad = shutil.which("openscad")
if not cad:
    raise FileNotFoundError("OpenSCAD")
files = ['3dpr.scad', 'part_1/3dpr.scad']
for name in files:
    dst = output / Path(name).with_suffix(".stl")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([cad, "-o", str(dst), str(part / name)], check=True)
    assert dst.stat().st_size > 84, dst
```

To rebuild from the editable definition, run `python action_make_all.py --filter oobb_part_plate_90_degree_1_width_5_height_14_mm_depth` from the repository root. This updates published files and can also refresh shared indexes.

**Check the result** — Inspect the top and side hole maps. A bolt through one face can obstruct a crossing bolt. Allow room behind the beam for the mating part and check the path of each cross fixing. Check both mounting faces and the printed horizontal holes with the intended fasteners.

[Layout SCAD](3dpr.scad) · [Layout STL](3dpr.stl) · [Printer project](working.3mf) · [Plate assignments](plates.yaml) · [First of 1 indexed pieces](part_1/)
<!-- workshop:end -->

This straight beam is 74 mm long with a 14 mm square section. The top has 3 M6 and 2 M3 holes. The side has 2 M6 and 2 M3 holes. Each hole runs through the beam.

Print one beam in the supplied orientation. Identify the end where the first M6 and M3 holes share one face. Put that pair on top at the left. The first side M6 hole is 22 mm from this end. The last M6 hole passes through the top. Align one plate on each face and check that the fasteners clear one another before tightening. Check horizontal holes for sag. Physical fit remains untested.

[Source](../../config/part_details/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/working.yaml) / [Build guide](../../CATALOGUE_BUILD.md) / [Printable piece](part_1/) / [Diagram](holes.svg) / [Coordinates](holes.csv)

~~~powershell
python action_make_all.py --filter oobb_part_plate_90_degree_1_width_5_height_14_mm_depth --slice
~~~

The hole map uses the same alternating pairs as working_scad. Validate both sets of openings on the exported mesh.
