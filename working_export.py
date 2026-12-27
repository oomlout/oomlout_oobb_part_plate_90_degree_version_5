"""Export binary STL and remove only verifiably zero-area triangles."""
from pathlib import Path
import os
import subprocess

import numpy as np
import trimesh


def clean(path):
    mesh = trimesh.load_mesh(path)
    if mesh.is_volume and mesh.body_count == 1:
        return 0
    binary = path.read_bytes()
    keep = mesh.area_faces > 0
    if keep.all() or len(keep) != int.from_bytes(binary[80:84], "little"):
        raise ValueError(f"Review non-manifold geometry in {path}")
    remaining = np.frombuffer(binary, dtype="V50", offset=84)[keep]
    path.write_bytes(binary[:80] + len(remaining).to_bytes(4, "little") + remaining.tobytes())
    solid = trimesh.load_mesh(path)
    if (not solid.is_volume or solid.body_count != 1 or
            not np.array_equal(mesh.bounds, solid.bounds) or
            not np.array_equal(mesh.triangles[keep], solid.triangles) or
            not np.isclose(mesh.volume, solid.volume, rtol=1e-10)):
        raise ValueError(f"Cleanup changed geometry in {path}")
    return int((~keep).sum())


def export(exe, scad, target, log):
    # Launch the application directly so a stuck Windows console wrapper cannot block the batch.
    binary = Path(exe)
    if os.name == "nt" and binary.suffix.lower() == ".com" and binary.with_suffix(".exe").is_file():
        binary = binary.with_suffix(".exe")
    command = [str(binary), "--hardwarnings", "--export-format", "binstl", "-o", str(target), str(scad)]
    for attempt in range(2):
        with log.open("w", encoding="utf-8") as stream:
            try:
                result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, timeout=30,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except subprocess.TimeoutExpired:
                if attempt:
                    raise
                continue
        break
    text = log.read_text(encoding="utf-8", errors="replace")
    if result.returncode or "ERROR:" in text or "WARNING:" in text or not target.is_file() or target.stat().st_size < 84:
        raise RuntimeError(f"OpenSCAD export failed for {scad}. See {log}")
    count = clean(target)
    if count:
        print(f"Removed {count} zero-area faces from {scad.parent.name}", flush=True)
