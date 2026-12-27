# 90-degree beam regeneration

<!-- workshop:start -->
## Recreate the featured design

[Design](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/README.md) · [Part notes](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/README_AI.md) · [Edit inputs](config/part_details/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/working.yaml) · [Resolved record](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/working.yaml) · [Populated record](parts_source/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/working.yaml)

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

[Layout SCAD](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/3dpr.scad) · [Layout STL](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/3dpr.stl) · [Printer project](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/working.3mf) · [Plate assignments](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/plates.yaml) · [First of 1 indexed pieces](parts/oobb_part_plate_90_degree_1_width_5_height_14_mm_depth/part_1/)

## Rebuild the documentation

Edit the full-ID YAML in `config/part_details/` and preserve its taxonomy.

Edit [working_ai.yaml](working_ai.yaml) for descriptions, links and individual design notes. The [templates](showcase/templates/) control the layout. Install the documentation dependencies with `python -m pip install -r showcase/requirements.txt`.

Each design has its own `parts/<full-id>/README_AI.md`. Run `python working_showcase.py` to refresh the workshop sections and `python working_showcase.py --check` to detect drift. Run `python working_showcase.py --render` to rebuild the [Blender scene](showcase/workshop.blend).
<!-- workshop:end -->

Each [configuration](config/part_details/) defines one printable beam. Width is one OOBB unit. Height counts M6 positions along the beam. Thickness and corner radius are in mm. See the [build guide](CATALOGUE_BUILD.md) for dependencies and checks.

~~~powershell
python action_make_all.py --slice
python working_verify.py --require-slice --scad
python -m unittest discover -s tests
~~~

Make-all populates parts_source, builds the full OOMP folders and labels, exports the meshes, then regenerates the shared studio previews, individual parts, P1S projects, navigation, face diagrams and CSV files. Use the layout SCAD or the identical standalone piece SCAD for a single beam.
