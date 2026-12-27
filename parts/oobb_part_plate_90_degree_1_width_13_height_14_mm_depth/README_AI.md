# OOBB 90-degree beam, 13 positions (194 mm)

This straight beam is 194 mm long with a 14 mm square section. The top has 7 M6 and 6 M3 holes. The side has 6 M6 and 6 M3 holes. Each hole runs through the beam.

Print one beam in the supplied orientation. Identify the end where the first M6 and M3 holes share one face. Put that pair on top at the left. The first side M6 hole is 22 mm from this end. The last M6 hole passes through the top. Align one plate on each face and check that the fasteners clear one another before tightening. Check horizontal holes for sag. Physical fit remains untested.

[Source](../../config/part_details/oobb_part_plate_90_degree_1_width_13_height_14_mm_depth/working.yaml) / [Build guide](../../CATALOGUE_BUILD.md) / [Printable piece](part_1/) / [Diagram](holes.svg) / [Coordinates](holes.csv)

~~~powershell
python action_make_all.py --filter oobb_part_plate_90_degree_1_width_13_height_14_mm_depth --slice
~~~

The hole map uses the same alternating pairs as working_scad. Validate both sets of openings on the exported mesh.
