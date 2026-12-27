"""Build editable P1S projects for a materialized OOBB catalogue."""
import argparse
from pathlib import Path
import sys

import trimesh

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "components/print_profiles"))
from print_projects import publish_print_projects, slice_print_projects
from project_summary import SummaryPlate

from catalogue import config, records


def main(**kwargs):
    kwargs.setdefault("filter", "")
    kwargs.setdefault("slice_profiles", False)
    settings = config(ROOT)
    filename = "3dpr_solidcraft.stl" if settings.get("native_primary") else "3dpr.stl"
    plates = []
    for folder, record in records(ROOT):
        identity = record["id"]
        if not record.get("oobb_details") or kwargs["filter"] not in identity:
            continue
        source = folder / filename
        mesh = trimesh.load_mesh(source)
        spec, = record["oobb_details"]["printed_pieces"]
        if spec["plate"] != 1 or spec["quantity"] != 1 or mesh.body_count != 1 or not mesh.is_volume:
            raise ValueError(f"Define the physical piece inventory for {identity} in working_3mf.py")
        label = record.get("name_proper") or identity.replace("_", " ")
        plates.append(SummaryPlate(
            part_id=identity, name=label, pieces=[(label, mesh)],
            source_stls=[source.relative_to(ROOT).as_posix()], filaments=[spec["slot"]],
            notes="Print one copy in the supplied production orientation.",
        ))
    indexes = publish_print_projects(
        plates=plates, template=ROOT / "source_file/print_profiles/default.3mf",
        repo_root=ROOT, title=settings["title"], description=settings["summary"],
        full_catalogue=not kwargs["filter"],
    )
    if kwargs["slice_profiles"]:
        slice_print_projects(indexes)



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filter", default="")
    parser.add_argument("--slice", action="store_true", dest="slice_profiles")
    args = parser.parse_args()
    main(**vars(args))
    from catalogue import navigation
    navigation(part_filter=args.filter)
