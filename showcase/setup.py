"""Arrange this project in millimetres. The studio supplies the Blender primitives."""
PART = ROOT / "parts" / "oobb_part_plate_90_degree_1_width_5_height_14_mm_depth"


def arrange(**kwargs):
    bench(177,-12)
    box("Fixture block","white",(0,0,-6),(103,55,12),.6)
    mesh(PART/"3dpr.stl")
    box("Upright reference","oak",(0,14,16),(94,14,32),1.2)
    for x in (-30,0,30):hardware("bolt25",(x,0,14))
    camera(175,(0,0,11),(.66,-1.3,.8))
