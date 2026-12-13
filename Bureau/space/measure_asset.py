"""Inspect a single FBX or GLB in a new, empty background Blender process. No saved scenes."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("asset", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-mm", nargs=3, type=float, metavar=("X", "Y", "Z"))
    parser.add_argument("--qa", action="store_true", help="local mesh diagnostic and contact sheets")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty and len(bpy.context.scene.objects) > 3:
        raise RuntimeError("Only use in a fresh background session")
    path = args.asset.resolve(strict=True)
    if path.suffix.lower() not in {".fbx", ".glb"}:
        parser.error("Use a trusted .fbx or .glb model")
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if (out / "measurements.json").exists():
        raise FileExistsError("Use a new report directory")
    if args.expected_mm and not all(np.isfinite(d) and d > 0 for d in args.expected_mm):
        parser.error("Expected dimensions must be finite and positive")
    # Keep factory objects intact, exclude them by identity, measure all imported mesh instances.
    existing = {o.as_pointer() for o in bpy.data.objects}
    if path.suffix.lower() == ".fbx":
        state = bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    else:
        state = bpy.ops.import_scene.gltf(filepath=str(path))
    if state != {"FINISHED"}:
        raise RuntimeError(str(state))
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    pieces, points, names, ignored = [], [], set(), set()
    for inst in deps.object_instances:
        obj = inst.object
        if obj.original.as_pointer() in existing:
            continue
        if obj.type != "MESH":
            ignored.add((obj.name, obj.type))
            continue
        mesh = obj.to_mesh()
        try:
            if len(mesh.vertices) == 0:
                raise ValueError(f"Empty mesh {obj.name}")
            coord = np.empty(3 * len(mesh.vertices), dtype=np.float32)
            mesh.vertices.foreach_get("co", coord)
            matrix = np.array(inst.matrix_world, dtype=float)
            xyz = (coord.reshape(-1, 3) @ matrix[:3,:3].T + matrix[:3,3]) * 1000.0
            if not np.isfinite(xyz).all():
                raise ValueError(f"Invalid coordinate in {obj.name}")
            points.append(xyz)
            names.add(obj.original.name)
            pieces.append(dict(name=obj.name, triangles=len(mesh.loop_triangles),
                               size_mm=np.ptp(xyz,axis=0).round(3).tolist(),
                               min_mm=xyz.min(0).round(3).tolist(), max_mm=xyz.max(0).round(3).tolist()))
        finally:
            obj.to_mesh_clear()
    if not points or bpy.context.scene.unit_settings.scale_length != 1.0:
        raise ValueError("No mesh vertices or unexpected Blender scene scale")
    vertices = np.concatenate(points)
    extent = np.ptp(vertices,axis=0)
    report = dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  blender=bpy.app.version_string, size_mm=extent.round(3).tolist(),
                  origin_min_mm=vertices.min(0).round(3).tolist(), parts=pieces, ignored=sorted(ignored),
                  basis="Imported mesh vertices in world XYZ, mm. Confirm axes, variant and moving parts.",
                  status="review", expected_mm=args.expected_mm)
    if args.expected_mm:
        report["delta_mm"] = (extent - np.array(args.expected_mm)).round(3).tolist()
    if args.qa:
        folder = Path(__file__).resolve().parents[2] / ".agents/skills/blender-asset-qa/scripts"
        sys.path.insert(0,str(folder))
        import qa_check, review_shots
        report["qa"] = qa_check.run(objects=sorted(names))
        for mode in ("random", "wire"):
            review_shots.run(objects=sorted(names), out=str(out / (mode + ".png")), mode=mode, res=320)
    (out / "measurements.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("MEASURE", report["size_mm"], "mm", "delta", report.get("delta_mm"), len(pieces), "meshes")
    if args.qa:
        print("Mesh review", report["qa"]["pass"], str(report["qa"]["errors"])[:350])


if __name__ == "__main__":
    main()
