"""Generate the beam selector, dimensioned face maps and paired READMEs."""
import csv
import json

from working_populate import dimensions, hole_map, title
from working_hole_map import diagram


def mounting(part):
    d = dimensions(part)
    return (f"This straight beam is {d['length_mm']} mm long with a 14 mm square section. "
            f"The top has {d['top_m6']} M6 and {d['top_m3']} M3 holes. The side has "
            f"{d['side_m6']} M6 and {d['side_m3']} M3 holes. Each hole runs through the beam.")


def fitting(part):
    last = "top" if part["height"] % 2 else "side"
    return ("Print one beam in the supplied orientation. Identify the end where the first M6 and M3 holes "
            "share one face. Put that pair on top at the left. The first side M6 hole is 22 mm from this end. "
            f"The last M6 hole passes through the {last}. Align one plate on each face and check that the fasteners "
            "clear one another before tightening. Check horizontal holes for sag. Physical fit remains untested.")


def piece_links(folder, part, page, relative):
    piece, = json.loads((folder/"pieces.json").read_bytes())
    leaf = folder / piece["folder"]
    config = folder.parents[1]/"config/part_details"/folder.name/"working.yaml"
    label = piece["links"]["a"]
    def link(path):
        return relative(path, page)
    lines = [f'[<img src="{link(leaf/"3dpr.png")}" alt="{title(part)}" width="180">]({link(leaf)}/)', "",
             f'[{title(part)}]({link(leaf)}/) / Plate 1 / Slot 1 / [Code {label.split("/")[-1]}]({label})', "",
             f'[Print STL]({link(leaf/"3dpr.stl")}) / [OpenSCAD]({link(leaf/"3dpr.scad")}) / '
             f'[Editable dimensions]({link(config)}) / [Build notes]({link(folder/"README_AI.md")}) / '
             f'[Label]({link(folder/"label_oomp.svg")})', "", "### Mounting holes", "",
             "Measure both faces from the same end. Start with the M6 and M3 pair at the top left. "
             "Every centre lies 7 mm from the long edges. All distances are nominal.", "",
             f'[![Hole centres on both faces]({link(folder/"holes.svg")})]({link(folder/"holes.svg")})', "",
             f'[Enlarge diagram]({link(folder/"holes.svg")}) / [Hole coordinates (CSV)]({link(folder/"holes.csv")})', "",
             "| Holes | Centres from left end (mm) |", "| --- | --- |"]
    holes = hole_map(part)
    for face in ("Top", "Side"):
        for size in ("M6", "M3"):
            coords = ", ".join(f"{h['from_end_mm']:g}" for h in holes if h["face"] == face and h["size"] == size)
            lines.append(f"| {face} {size} | {coords or '-'} |")
    return lines + [""]


def picker(entries, root):
    lines = ["### Choose a design", "",
             "Select a length to see both mounting faces and download the print files. "
             "The top and side columns give the number of **M6 / M3** holes. "
             "M6 holes on the same face are 30 mm apart. The other face starts 15 mm further along.", "",
             "| Length (mm) | Grid | Top | Side |", "| --- | --- | --- | --- |"]
    ordered = sorted(entries, key=lambda e: e[1]["height"])
    with (root/"sizes.csv").open("w", encoding="utf-8", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(("height_grid","length_mm","width_mm","depth_mm","top_m6","top_m3","side_m6","side_m3",
                      "id","stl","scad","project","diagram","coordinates"))
        for folder, part in ordered:
            d = dimensions(part)
            path = folder.relative_to(root).as_posix()
            lines.append(f"| [{d['length_mm']}]({path}/) | {part['height']} | {d['top_m6']} / {d['top_m3']} | "
                         f"{d['side_m6']} / {d['side_m3']} |")
            prefix = f"https://raw.githubusercontent.com/oomlout/oomlout_oobb_part_plate_90_degree_version_5/main/{path}/"
            out.writerow([part["height"], d["length_mm"], d["width_mm"], d["depth_mm"], d["top_m6"], d["top_m3"],
                          d["side_m6"], d["side_m3"], folder.name, prefix+"3dpr.stl", prefix+"3dpr.scad",
                          prefix+"working.3mf", prefix+"holes.svg", prefix+"holes.csv"])
    folder, part = min(ordered, key=lambda e: abs(e[1]["height"]-5))
    path = folder.relative_to(root).as_posix()
    lines += ["", "### Reading the pattern", "",
              f"On this [example beam]({path}/), start from the end where the first M6 and M3 holes are on the same face. "
              "The two views share that end on the left. M6 holes have 6.5 mm clearance bores and M3 holes have 3.6 mm bores.", "",
              f"[![Top and side pattern]({path}/holes.svg)]({path}/holes.svg)", "",
              "The [size chart](sizes.csv) links to every layout, printer project, hole diagram and coordinate file.", ""]
    return lines


def notes(entries, root):
    lines = ["# 90-degree beam regeneration", "",
             "Each [configuration](config/part_details/) defines one printable beam. Width is one OOBB unit. "
             "Height counts M6 positions along the beam. Thickness and corner radius are in mm. "
             "See the [build guide](CATALOGUE_BUILD.md) for dependencies and checks.", "",
             "~~~powershell", "python action_make_all.py --slice", "python working_verify.py --require-slice --scad",
             "python -m unittest discover -s tests", "~~~", "",
             "Make-all populates parts_source, builds the full OOMP folders and labels, exports the meshes, "
             "then regenerates the shared studio previews, individual parts, P1S projects, navigation, face diagrams and CSV files. "
             "Use the layout SCAD or the identical standalone piece SCAD for a single beam.", ""]
    (root/"README_AI.md").write_text("\n".join(lines), encoding="utf-8")
    for folder, part in entries:
        (folder/"holes.svg").write_text(diagram(part), encoding="utf-8", newline="\n")
        with (folder/"holes.csv").open("w", encoding="utf-8", newline="") as stream:
            out = csv.DictWriter(stream, fieldnames=("face","size","diameter_mm","from_end_mm"), lineterminator="\n")
            out.writeheader()
            out.writerows(hole_map(part))
        detail = ["# " + title(part), "", mounting(part), "", fitting(part), "",
                  f"[Source](../../config/part_details/{folder.name}/working.yaml) / [Build guide](../../CATALOGUE_BUILD.md) / "
                  "[Printable piece](part_1/) / [Diagram](holes.svg) / [Coordinates](holes.csv)", "",
                  "~~~powershell", f"python action_make_all.py --filter {folder.name} --slice", "~~~", "",
                  "The hole map uses the same alternating pairs as working_scad. Validate both sets of openings on the exported mesh.", ""]
        (folder/"README_AI.md").write_text("\n".join(detail),encoding="utf-8")


def main(**kwargs):
    from catalogue import navigation
    navigation(part_filter=kwargs.get("filter", ""))


if __name__ == "__main__":
    main()
