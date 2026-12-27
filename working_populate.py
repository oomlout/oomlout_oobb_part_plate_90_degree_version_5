"""Load 90-degree beam source records and validate the directional grid."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent


def title(part):
    n = part["height"]
    return f"OOBB 90-degree beam, {n} positions ({15*n-1} mm)"


def hole_map(part):
    """Positions along the beam, measured from the first paired end."""
    from working_scad import _get_plate_90_degree_holes
    length = part["height"]
    half = (length*15 - 1) / 2
    holes = []
    for spec in _get_plate_90_degree_holes(length, 14, part["thickness"]):
        face = "Top" if spec["orientation"] == "vertical" else "Side"
        size = spec["radius_name"].upper()
        holes.append(dict(face=face, size=size, diameter_mm=6.5 if size == "M6" else 3.6,
                          from_end_mm=half + spec["pos"][0]))
    return holes


def dimensions(part):
    holes = hole_map(part)
    return dict(length_mm=part["height"]*15 - 1, width_mm=part["width"]*15 - 1,
                depth_mm=part["thickness"], **{
                    f"{face.lower()}_{size.lower()}": sum(h["face"] == face and h["size"] == size for h in holes)
                    for face in ("Top", "Side") for size in ("M6", "M3")})


def definition(path):
    from working_oomp_populate import apply_plate_details
    source = yaml.safe_load(path.read_bytes())
    fields = {"width", "height", "thickness", "corner_radius", "units", "fabrication", "printed_pieces"}
    fields.update(f"taxonomy_{i}" for i in range(1, 7))
    if not isinstance(source, dict) or set(source) != fields:
        raise ValueError(f"Check the source fields for {path}")
    w, h, t = (source[k] for k in ("width", "height", "thickness"))
    if not all(type(n) is int and n > 0 for n in (w, h, t)) or w != 1 or h < 3 or t != 14:
        raise ValueError(f"Check 90-degree beam grid counts and thickness for {path}")
    radius = source["corner_radius"]
    if type(radius) not in (int, float) or not 0 < radius <= 7:
        raise ValueError(f"Check the radius of the 14 mm square profile for {path}")
    if source["units"] != dict(width="OOBB", height="OOBB", thickness="mm", corner_radius="mm"):
        raise ValueError(f"Check units for {path}")
    facts = source["fabrication"]
    if facts["cut_stock"] is not False or facts["assembly"] is not False:
        raise ValueError(f"Expected a standalone 90-degree beam for {path}")
    specs = source.pop("printed_pieces")
    if len(specs) != 1 or specs[0] != dict(index=1, role="beam", quantity=1, slot=1, plate=1, source="3dpr"):
        raise ValueError(f"Expected a single indexed print for {path}")
    taxonomy = [source[f"taxonomy_{i}"] for i in range(1, 7)]
    source["part_name"] = "plate_90_degree"
    apply_plate_details(source)
    if taxonomy != [source[f"taxonomy_{i}"] for i in range(1, 7)] or "_".join(taxonomy) != path.parent.name:
        raise ValueError(f"Directional taxonomy mismatch for {path}")
    if any(type(specs[0][key]) is not int for key in ("index", "quantity", "slot", "plate")):
        raise ValueError(f"Invalid beam print quantity or placement for {path}")
    specs[0]["name"] = title(source)
    source["oobb_details"].update(corner_radius=radius, printed_pieces=specs)
    return source


def definitions(**kwargs):
    root = Path(kwargs.get("root", ROOT))
    selected = kwargs.get("filter", "")
    parts = []
    for path in sorted((root/"config/part_details").glob("*/working.yaml")):
        if selected in path.parent.name:
            parts.append(definition(path))
    if not parts:
        raise ValueError(f"No 90-degree beam matches {selected!r}")
    return parts


if __name__ == "__main__":
    from working_oomp_populate import main
    main()
