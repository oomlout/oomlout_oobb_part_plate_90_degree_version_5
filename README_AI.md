# 90-degree beam regeneration

Each [configuration](config/part_details/) defines one printable beam. Width is one OOBB unit. Height counts M6 positions along the beam. Thickness and corner radius are in mm. See the [build guide](CATALOGUE_BUILD.md) for dependencies and checks.

~~~powershell
python action_make_all.py --slice
python working_verify.py --require-slice --scad
python -m unittest discover -s tests
~~~

Make-all populates parts_source, builds the full OOMP folders and labels, exports the meshes, then regenerates the shared studio previews, individual parts, P1S projects, navigation, face diagrams and CSV files. Use the layout SCAD or the identical standalone piece SCAD for a single beam.
