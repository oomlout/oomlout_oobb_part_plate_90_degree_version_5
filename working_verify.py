"""Audit every active plate, indexed export, navigation copy, print archive and local link."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import unquote
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np
import yaml
from PIL import Image

from oomp_labels import printed_codes, digest_for
from catalogue import ROOT, records
from working_populate import definition
import trimesh
import shapely
from working_printed_pieces import check_assets, digest, links


def metadata(node):
    return {m.get("key"): m.get("value") for m in node.findall("metadata") if m.get("key")}


def bed_check(source, body, low):
    mesh = trimesh.load_mesh(source)
    assert mesh.is_volume and mesh.body_count == 1, source
    assert abs(mesh.bounds[0, 2]) < 1e-5, source
    points = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), dtype=float)
    faces = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), dtype=int)
    assert np.array_equal(faces, mesh.faces), source
    turned = False
    if not np.allclose(points, mesh.vertices-mesh.bounds[0], atol=1e-6, rtol=0):
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/4, [0, 0, 1]))
        turned = True
    assert np.allclose(points, mesh.vertices-mesh.bounds[0], atol=1e-6, rtol=0), source
    assert np.all(low >= 2.999) and np.all(low + points.max(axis=0)[:2] <= 253.001)
    assert points[:,2].max() <= 256
    if low[0] < 18 and low[1] < 28:
        projection = shapely.polygons(points[faces, :2] + low)
        assert not shapely.intersects(projection, shapely.box(0, 0, 18, 28)).any(), source
    return turned


def projects(folder, designs, require_slice, geometry):
    index = yaml.safe_load((folder/"plates.yaml").read_bytes())
    reports = {report["file"]: report for report in index.get("slice_validation", [])}
    assert digest(ROOT/index["template"]) == index["template_sha256"]
    assert index["total_plates"] == len(designs)
    assert len(index["files"]) == math.ceil(len(designs)/9)
    checked = []
    for number, volume in enumerate(index["files"], 1):
        expected_file = "working.3mf" if number == 1 else f"working_{number}.3mf"
        archive = folder / expected_file
        assert volume["file"] == expected_file and digest(archive) == volume["sha256"], archive
        with ZipFile(archive) as z:
            xml = ET.fromstring(z.read("Metadata/model_settings.config"))
            settings = json.loads(z.read("Metadata/project_settings.config"))
            model = z.read("3D/3dmodel.model")
        assert settings["filament_type"][0] == "PLA" and float(settings["layer_height"]) == .2
        assert settings["bed_exclude_area"] == ["0x0", "18x0", "18x28", "0x28"]
        meshes = re.findall(rb"<mesh>(.*?)</mesh>", model, re.S)
        build = ET.fromstring(model[model.index(b"<build>"):model.index(b"</build>")+8])
        objects = {o.get("id"):metadata(o) for o in xml.findall("object")}
        count = len(volume["plates"])
        assert len(objects) == len(meshes) == count == min(9, len(designs)-len(checked))
        columns = math.ceil(math.sqrt(count))
        if reports or require_slice:
            report = reports[expected_file]
            assert report["sha256"] == volume["sha256"] and len(report["plates"]) == count
        for i, (row, plate, item) in enumerate(zip(volume["plates"], xml.findall("plate"), build, strict=True)):
            key = row["part_id"]
            assert row["plate"] == i+1 == int(metadata(plate)["plater_id"])
            assert metadata(plate)["plater_name"] == row["name"]
            instance, = plate.findall("model_instance")
            oid = metadata(instance)["object_id"]
            obj = objects[oid]
            assert item.get("objectid") == oid and item.get("printable") == "1"
            assert obj["name"] == row["name"] and obj["extruder"] == "1"
            assert row["objects"] == [dict(name=obj["name"], filament=1)] and row["printed_pieces"] == 1
            source = ROOT / "parts" / key / "3dpr.stl"
            assert row["source_stls"] == [source.relative_to(ROOT).as_posix()]
            assert row["source_sha256"] == [digest(source)]
            body = hashlib.sha256(meshes[i]).hexdigest()
            assert geometry.setdefault(key, body) == body, f"Different individual and combined models for {key}"
            transform = list(map(float, item.get("transform").split()))
            assert transform[:9] == [1,0,0,0,1,0,0,0,1] and transform[11] == 0
            low = np.array(transform[9:11]) - 256*1.2*np.array([i%columns, -(i//columns)])
            turned = bed_check(source, meshes[i], low)
            assert turned == ('45 degree bed rotation' in row['notes'])
            if designs[key] is not None:
                assert designs[key] == turned
            designs[key] = turned
            if reports or require_slice:
                result = report["plates"][i]
                assert result["plate"] == i+1 and result["objects"] == 1 and result["filament_slots"] == [1]
                assert not result["warnings"] and result["gcode_bytes"] > 0
            checked.append(key)
    assert list(designs) == checked, folder
    return len(index["files"])


def check_size(folder, part, row):
    """Measure both openings and probe through every documented bore."""
    n = part["height"]
    length = 15*n-1
    assert [int(row[k]) for k in ("height_grid","length_mm","width_mm","depth_mm")] == [n,length,14,14]
    expected = []
    for i in range(2*n-1):
        face = "Top" if i % 4 < 2 else "Side"
        size, diameter = ("M6", 6.5) if i % 2 == 0 else ("M3", 3.6)
        expected.append((face, size, diameter, 7 + 7.5*i))
    with (folder/"holes.csv").open(encoding="utf-8", newline="") as stream:
        holes = [(h["face"], h["size"], float(h["diameter_mm"]), float(h["from_end_mm"])) for h in csv.DictReader(stream)]
    assert holes == expected, folder
    for face in ("Top", "Side"):
        for size in ("M6","M3"):
            count = sum(f == face and s == size for f,s,d,x in holes)
            assert count == int(row[f"{face.lower()}_{size.lower()}"])
    drawing = ET.parse(folder/"holes.svg").getroot()
    beams = drawing.findall("{*}g/{*}rect")
    assert len(beams) == 2
    drawn = []
    for circle in drawing.findall("{*}g/{*}circle"):
        face = circle.get("data-face")
        beam = beams[0 if face == "Top" else 1]
        scale = float(beam.get("width")) / length
        x = (float(circle.get("cx")) - float(beam.get("x"))) / scale
        diameter = 2*float(circle.get("r"))/scale
        mid = float(beam.get("y")) + float(beam.get("height"))/2
        assert np.isclose(mid, float(circle.get("cy")), atol=.001)
        drawn.append((face, circle.get("data-size"), round(diameter, 3), round(x, 3)))
    assert sorted(drawn) == sorted(holes), folder
    mesh = trimesh.load_mesh(folder/"3dpr.stl")
    assert mesh.is_volume and mesh.euler_number == 2-2*len(holes), folder
    # The 50-facet corner arcs slightly shorten the nominal Y span.
    assert np.allclose(mesh.extents, [length,14,14], atol=.028, rtol=0)
    assert np.allclose(mesh.bounds.mean(axis=0), [0,0,7], atol=.001)
    for face, axis, offsets in (("Top", 2, (.5,13.5)), ("Side", 1, (-6.5,6.5))):
        wanted = sorted((x,d) for f,s,d,x in holes if f == face)
        normal = np.eye(3)[axis]
        for offset in offsets:
            section = mesh.section(plane_origin=normal*offset, plane_normal=normal)
            loops = sorted(section.discrete, key=lambda a: np.ptp(a[:,0]), reverse=True)
            assert len(loops) == len(wanted)+1, folder
            found = []
            for loop in loops[1:]:
                assert np.allclose(loop[0], loop[-1])
                centre = (loop.max(axis=0) + loop.min(axis=0)) / 2
                assert abs(centre[3-axis] - (0 if face == "Top" else 7)) < .001
                found.append((centre[0]+length/2, np.ptp(loop[:,0])))
            assert np.allclose(sorted(found), wanted, atol=.001, rtol=0), (folder,face,offset)
        probes = []
        for x, diameter in wanted:
            radius = diameter/2-.05
            origin = np.array([x-length/2,0,7]) - 10*normal
            for dx,dy in ((0,0),(radius,0),(-radius,0),(0,radius),(0,-radius)):
                probes.append(origin + dx*np.eye(3)[0] + dy*np.eye(3)[3-axis])
        rays = np.tile(normal, (len(probes),1))
        assert not mesh.ray.intersects_any(np.array(probes), rays).any(), (folder, face)
    for column, name in (("stl","3dpr.stl"), ("scad","3dpr.scad"), ("project","working.3mf"),
                         ("diagram","holes.svg"), ("coordinates","holes.csv")):
        assert row[column] == f"https://raw.githubusercontent.com/oomlout/oomlout_oobb_part_plate_90_degree_version_5/main/parts/{folder.name}/{name}"


def validate_links():
    docs = [ROOT/"README.md", ROOT/"README_AI.md", ROOT/"output/main/README.md"]
    for name in ("parts", "navigation_oobb"):
        docs.extend((ROOT/name).rglob("README*.md"))
    count = 0
    for path in docs:
        for url in re.findall(r'(?:\]\(|(?:src|href)=")([^)"]+)', path.read_text(encoding="utf-8")):
            if not url.startswith(("http:", "https:", "#")):
                target = path.parent / unquote(url.split("#")[0].split("?")[0])
                assert target.exists(), (path, url)
                count += 1
    return count


def main(**kwargs):
    require_slice = kwargs.get("require_slice", False)
    compile_scad = kwargs.get("scad", False)
    catalogue = json.loads((ROOT/"presentation/catalogue.json").read_bytes())
    renders = {(r["id"], r["variant"]): r for r in catalogue["renders"]}
    designs = {}
    geometry = {}
    codes = set()
    home = (ROOT/"README.md").read_text(encoding="utf-8")
    with (ROOT/"sizes.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    sizes = {row["id"]:row for row in rows}
    assert len(sizes) == len(rows)
    for folder, part in records():
        key = folder.name
        assert f"](parts/{key}/)" in home
        check_size(folder, part, sizes[key])
        spec = yaml.safe_load((ROOT/"parts_source"/key/"working.yaml").read_bytes())
        assert spec["oobb_details"] == part["oobb_details"]
        assert part["md5"] == digest_for(key)
        alpha, words = printed_codes(part)
        assert alpha == part["md5_6_alpha"] and len(alpha) == 6 and alpha not in codes
        codes.add(alpha)
        assert words == part["bip_39_4_word_underscore"] and len(words.split("_")) == 4
        assert alpha.upper() in (folder/"label_oomp.svg").read_text(encoding="utf-8")
        check_assets(folder, part, renders)
        config = definition(ROOT/"config/part_details"/key/"working.yaml")
        assert config["oobb_details"] == spec["oobb_details"]
        assert part["fabrication"] == config["fabrication"]
        leaf = folder/"part_1"
        row, = json.loads((folder/"pieces.json").read_bytes())
        assert row == yaml.safe_load((leaf/"piece.yaml").read_bytes())
        assert row["parent"] == key and row["index"] == row["plate"] == row["filament"] == row["quantity"] == 1
        assert row["links"] == links(part, 1)
        assert all(url in (leaf/"README.md").read_text(encoding="utf-8") for url in row["links"].values())
        assert row["links"]["a"] in (folder/"README.md").read_text(encoding="utf-8")
        for ext, original in (("scad", "3dpr.scad"), ("stl", "3dpr.stl")):
            assert digest(leaf/f"3dpr.{ext}") == digest(folder/original) == row[ext+"_sha256"]
        assert digest(leaf/"3dpr.png") == row["png_sha256"]
        with Image.open(leaf/"3dpr.png") as image:
            assert image.size == (320, 320)
            image.verify()
        single = {key:None}
        projects(folder, single, require_slice, geometry)
        designs[key] = single[key]
    assert len(renders) == len(designs) and set(sizes) == set(designs)
    ids = list((ROOT/"navigation_oobb").rglob("oomp_id.txt"))
    assert sorted(p.read_text().strip() for p in ids) == sorted(designs)
    for p in ids:
        assert digest(p.parent/"3dpr.stl") == digest(ROOT/"parts"/p.read_text().strip()/"3dpr.stl")
    assert "### Choose a design" in home
    picker = home.split("### Choose a design", 1)[1].split("## 3D Print", 1)[0]
    assert sorted(re.findall(r"\[\d+\]\(parts/([^/]+)/\)", picker)) == sorted(designs)
    for pattern in ("config/part_details/*/working.yaml", "parts_source/*/working.yaml", "parts/*/working.yaml", "parts/*/plates.yaml"):
        assert set(designs) == {p.parent.name for p in ROOT.glob(pattern)}
    volumes = projects(ROOT/"output/main", designs, require_slice, geometry)
    assert not any(designs.values())
    print(sum(2*int(row["height_grid"])-1 for row in sizes.values()), "through holes verified")
    print(len(designs), "designs and individual archives,", volumes, "combined files,", validate_links(), "links")
    if compile_scad:
        import working_verify_geometry
        working_verify_geometry.main()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-slice", action="store_true")
    parser.add_argument("--scad", action="store_true")
    main(**vars(parser.parse_args()))
