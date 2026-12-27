# OOBB 90-degree beam build guide

Each entry in [config/part_details](config/part_details/) defines one straight beam. The two perpendicular through-hole patterns let plates mount at right angles. A beam is one print with no stock cutting or joining. Use the [length picker](README.md#choose-a-design) or [size chart](sizes.csv) to select a design.

## Reading the dimensions

The height field counts the M6 positions along the whole beam. A beam with N positions is 15N - 1 mm long. Width is one OOBB unit, giving a nominal 14 mm square cross-section with the 14 mm depth. The production plan view has 2 mm corner radii. CAD faceting can shorten the measured width by about 0.008 mm.

Identify the end where an M6 and its adjacent M3 pass through the same face. Orient that face upwards with the pair at the left. Measure from this same end for both faces. The top M6 and M3 rows start at 7 and 14.5 mm. The side rows start at 22 and 29.5 mm. Each row repeats every 30 mm until the last M6 position. There is no M3 beyond that position. The clearance diameters are 6.5 and 3.6 mm respectively.

Each part folder includes holes.svg and holes.csv. The drawing shows the top and side as separate views. Use the numbers for measurement. The diagram scales to fit the screen. Test actual fastener clearance, particularly through the horizontal holes.

## Regenerate from the repository root

Use Python 3.12 with the OOBB, OOMP and Roboclick libraries importable. Install OpenSCAD, Blender and Bambu Studio. Set OPENSCAD_EXE, BLENDER_EXE and BAMBU_STUDIO_EXE if they are outside PATH.

~~~powershell
python -m pip install -r requirements-catalogue.txt
python action_make_all.py --filter oobb_part_plate_90_degree_1_width_15_height_14_mm_depth --slice
python action_make_all.py --workers 3 --slice
python catalogue.py verify
python working_verify.py --require-slice --scad
python -m unittest discover -s tests
~~~

To add a length, copy a configuration and change the height, taxonomy and folder ID together. Update the coverage test when extending the family. working_populate checks the declarations and working_oomp_populate writes parts_source. working_oomp materialises the full ID and label. working_scad and OpenSCAD generate production geometry. The shared [OOBB studio style](https://github.com/oomlout/oomlout_oobb_version_5/blob/main/RENDER_STYLE.md) supplies the angled and top views.

Make-all builds the P1S projects, the indexed part_1 downloads, the README pairs, diagrams, CSV files and navigation. The individual working.3mf and plates.yaml are beside each STL. The [combined projects](output/main/) contain up to nine plates per file. A filtered build leaves the combined projects intact. Use a full build before release. Without --slice, reports are retained only for matching project hashes.

For existing meshes run `python working_3mf.py --slice` to rebuild printer files, or `python action_generate_readmes.py` to refresh documentation and navigation. The verifier compares the hole coordinates and SVG circles with the expected grid, measures both mouths of every bore in the STL, probes the clear passage, checks both print scopes and can recompile each standalone SCAD in isolation. These checks cover CAD geometry and slicing. Printed fit remains untested.

## Storage and Git history

The initial refresh was explicitly authorised to replace history after verification.
Verified worktree archives, hash manifests and original Git bundles are retained
outside this checkout under `C:/gh/_repository_recovery/catalogue_refresh_2026-11-14/`.
They preserve old navigation-only material and uncommitted work. Ignored build and
dependency caches are local and excluded from the published tree.

Normal future updates use ordinary commits. Do not reset history on each build.
Any future reset must preserve current files, all relevant refs, dirty/index changes
and remote-only work, then validate the final tree. Create a parentless commit from
that reviewed tree and publish only with an explicit old-remote-SHA lease. Verify an
independent full clone before expiring old local reflogs or collecting objects.
Do not claim GitHub server storage is reclaimed simply because its branch changed.

[Refresh record](MAINTENANCE.md)
