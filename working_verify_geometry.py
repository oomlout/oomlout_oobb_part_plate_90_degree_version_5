"""Recompile each standalone print from an isolated directory."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from catalogue import openscad, records, sha
from working_export import export


def check(folder):
    leaf = folder/"part_1"
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"3dpr.scad"
        output = path.with_suffix(".stl")
        shutil.copyfile(leaf/path.name, path)
        export(openscad(), path, output, path.with_suffix(".log"))
        if sha(output) != sha(leaf/"3dpr.stl"):
            raise ValueError(f"Standalone geometry differs from the production STL for {folder.name}")
    return folder.name


def main(**kwargs):
    selected = kwargs.get("filter", "")
    workers = kwargs.get("workers", 2)
    folders = [folder for folder, _ in records() if selected in folder.name]
    if not folders:
        raise ValueError("No matching parts")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, name in enumerate(pool.map(check, folders), 1):
            if i % 20 == 0:
                print("Compiled", i, "standalone copies", flush=True)
    print(len(folders), "standalone STL hashes match")


if __name__ == "__main__":
    main()
