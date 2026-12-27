"""Publish independently addressable physical pieces within an OOMP design."""
from pathlib import Path
import hashlib
import json
import re
import shutil

import yaml
from oomp_labels import printed_codes

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def links(parent, index):
    """Suffix the existing identifiers. A piece has no independent OOMP hash."""
    if type(index) is not int or index < 1:
        raise ValueError("A piece needs a positive integer index")
    alpha, phrase = printed_codes(parent)
    codes = dict(a=alpha, bip=phrase, md5=parent["md5_6"],
                 oomp=parent.get("short_code") or parent.get("oomp_id") or parent["id"])
    result = {}
    for key, value in codes.items():
        if not value or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", str(value)):
            raise ValueError(f"Invalid {key} identifier for {parent['id']}")
        result[key] = f"https://oom.lt/{key}/{value}_{index}"
    if any(len(url.rsplit("/", 1)[1]) > 255 for url in result.values()):
        raise ValueError("Indexed code exceeds the redirect router limit")
    return result


def describe(folder, pieces):
    parent = yaml.safe_load((folder / "working.yaml").read_bytes())
    if parent["id"] != folder.name:
        raise ValueError(f"Parent ID mismatch in {folder}")
    rows = []
    seen = set()
    # Preserve the identity even if an individual leaf was accidentally removed.
    manifest = folder / "pieces.json"
    previous_roles = ({row["index"]: row["role"] for row in json.loads(manifest.read_bytes())}
                      if manifest.exists() else {})
    for spec in pieces:
        index = spec["index"]
        urls = links(parent, index)
        if index in seen:
            raise ValueError(f"Duplicate piece index {index}")
        seen.add(index)
        role = spec["role"]
        if not re.fullmatch(r"[a-zA-Z0-9_]+", role):
            raise ValueError(role)
        if previous_roles.get(index, role) != role:
            raise ValueError(f"Refusing to reassign part_{index}")
        label = spec.get("name") or role.replace("_", " ").capitalize()
        leaf = folder / f"part_{index}"
        if leaf.is_symlink() or (hasattr(leaf, "is_junction") and leaf.is_junction()):
            raise ValueError(leaf)
        if leaf.exists() and any(leaf.iterdir()):
            previous = yaml.safe_load((leaf/"piece.yaml").read_bytes())
            if (previous["parent"], previous["role"], previous["index"]) != (folder.name, role, index):
                raise ValueError(f"Refusing to reassign {leaf}")
        rows.append(dict(parent=folder.name, index=index, role=role, name=label,
                         folder=leaf.name, plate=spec.get("plate", 1), links=urls))
    if previous_roles.keys() - seen:
        raise ValueError(f"Review retired piece before rebuilding: {folder}")
    for old in folder.glob("part_*/piece.yaml"):
        if old.parent.name not in {r["folder"] for r in rows}:
            raise ValueError(f"Review retired piece before rebuilding: {old}")
    return rows


def publish(folder, pieces, **kwargs):
    """Use the production pair for this single printed piece."""
    from PIL import Image
    folder = Path(folder)
    spec, = pieces
    row, = describe(folder, pieces)
    leaf = folder / row["folder"]
    leaf.mkdir(exist_ok=True)
    for ext, filename in (("stl", "3dpr.stl"), ("scad", "3dpr.scad")):
        source = folder / filename
        if not source.stat().st_size:
            raise ValueError(source)
        target = leaf / ("3dpr." + ext)
        row[ext+"_sha256"] = digest(source)
        if not target.exists() or digest(target) != row[ext+"_sha256"]:
            shutil.copyfile(source, target)
    with Image.open(folder / "3dpr_presentation.png") as sheet:
        # The left panel of the OOBB studio sheet is the angled view.
        if sheet.size != (1600, 1000):
            raise ValueError(f"Unexpected studio sheet size for {folder}")
        preview = sheet.crop((40, 105, 760, 825))
        preview.resize((512, 512), Image.Resampling.LANCZOS).save(folder/"3dpr.png")
        preview.thumbnail((320, 320), Image.Resampling.LANCZOS)
        preview.save(leaf/"3dpr.png")
    row.update(filament=spec["slot"], quantity=spec["quantity"], png_sha256=digest(leaf/"3dpr.png"))
    (leaf / "piece.yaml").write_text(yaml.safe_dump(row, sort_keys=False), encoding="utf-8")
    lines = ["# " + row["name"], "", "[Full design](../) · Piece 1 · Plate 1 · PLA in slot 1", "",
             "![Angled CAD view](3dpr.png)", "",
             "[Production STL](3dpr.stl) · [OpenSCAD](3dpr.scad) · [P1S project](../working.3mf) · [Record](piece.yaml)", "",
             "Print once in the supplied orientation. The printer project may turn the part on the bed to fit.", "",
             "Short links depend on the separate OOMP index. The links above open the published files directly.", ""]
    for key, title in (("a", "Alpha"), ("bip", "BIP39"), ("md5", "MD5"), ("oomp", "OOMP")):
        url = row["links"][key]
        lines.append(f"- {title} [{url.removeprefix('https://')}]({url})")
    (leaf/"README.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    rows = []
    rows.append(row)
    (folder/"pieces.json").write_text(json.dumps(rows, indent=2)+"\n", encoding="utf-8")
    return rows


def check_assets(folder, part, renders):
    record = renders[folder.name, "3dpr"]
    if (digest(folder/"3dpr.stl") != record["source_sha256"] or
            digest(folder/"3dpr_presentation.png") != record["image_sha256"]):
        raise ValueError(f"Stale studio image for {folder}")
    plate_index = yaml.safe_load((folder/"plates.yaml").read_bytes())
    project, = plate_index["files"]
    plate, = project["plates"]
    if (plate["part_id"] != folder.name or plate["printed_pieces"] != 1 or
            plate["source_sha256"] != [digest(folder/"3dpr.stl")] or
            digest(folder/"working.3mf") != project["sha256"]):
        raise ValueError(f"Stale printer project for {folder}")


def main(**kwargs):
    from catalogue import records
    root = Path(kwargs.get("root", ROOT))
    selected = kwargs.get("filter", "")
    catalogue = json.loads((root/"presentation/catalogue.json").read_bytes())
    renders = {(r["id"], r["variant"]): r for r in catalogue["renders"]}
    for folder, part in records(root):
        if selected not in folder.name:
            continue
        check_assets(folder, part, renders)
        publish(folder, part["oobb_details"]["printed_pieces"])


if __name__ == "__main__":
    main()
