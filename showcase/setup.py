"""Arrange this project in millimetres. The studio supplies the Blender primitives."""
PART = ROOT / "parts" / "oobb_part_plate_90_degree_1_width_5_height_14_mm_depth"


ASSETS = ROOT / "showcase/models"


def arrange(**kwargs):
    bench(178,-16)
    mesh(ASSETS/"base.stl","dark",(0,0,-6),(0,0,90))
    mesh(PART/"3dpr.stl")
    mesh(ASSETS/"upright.stl","yellow",(0,7,22),(0,90,90))
    for x in (-30,0,30):
        hardware("bolt30",(x,0,14))
        hardware("nut6",(x,0,-11.2))
    for x in (-15,15):
        hardware("bolt30",(x,-7,7),(90,0,0))
        hardware("nut6",(x,13,7),(-90,0,0))
    camera(168,(0,1,14),(.86,-1.4,.94))
