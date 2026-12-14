"""Render an invented four-space cutaway, NOT an automatic home reconstruction.

Use background Blender with --factory-startup --python-exit-code 1.
No source photos, private floor geometry, network, or external textures.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def material(name, rgb, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def box(name, center, size, mat, protected=False):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Small physical edge highlights", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 2
    obj["protected_interior"] = protected
    return obj


def mesh(name, vertices, faces, mats):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    for mat in mats:
        data.materials.append(mat)
    for face in data.polygons:
        face.material_index = face.index % len(mats)
    return obj


def camera_record(cam):
    return {"location": list(cam.location), "rotation": list(cam.rotation_euler), "ortho_scale": cam.data.ortho_scale}


def configure_device(scene, requested):
    scene.cycles.device = "CPU"
    if requested == "CPU":
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = requested
        prefs.get_devices()
    except (TypeError, RuntimeError) as error:
        raise RuntimeError("Requested Cycles backend unavailable") from error
    for device in prefs.devices:
        device.use = device.type == requested
    if not any(d.use for d in prefs.devices):
        raise RuntimeError("No matching GPU; explicitly choose --device CPU rather than assuming")
    scene.cycles.device = "GPU"
    return requested


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=800)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--device", choices=["CPU", "METAL", "CUDA", "OPTIX", "HIP", "ONEAPI"], default="CPU")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if bpy.data.filepath:
        raise RuntimeError("Refusing to replace a loaded scene; use --factory-startup without an input .blend")
    if min(args.width, args.height, args.samples) <= 0:
        raise ValueError("Render dimensions and samples must be positive")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    device = configure_device(scene, args.device)
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 42
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.render.use_stamp = False
    white = material("Interior solid neutral", (0.82, 0.80, 0.75))
    cladding = material("Exterior sage paint", (0.20, 0.30, 0.25))
    earth = material("Earth edge", (0.09, 0.065, 0.035))
    paving = material("Stone", (0.36, 0.34, 0.29))
    greens = [material("Grass tone " + str(i), rgb) for i, rgb in enumerate([
        (0.10, 0.19, 0.04), (0.18, 0.26, 0.055), (0.25, 0.34, 0.08)])]
    box("Small synthetic ground island", (0, 0, -0.24), (12, 9, 0.35), earth)
    box("Neutral floor slab", (0, 0, 0.04), (8, 5, 0.18), white, True)
    # All dimensions are newly invented, deliberately unlike any source property.
    walls = [(-4, 0, .16, 5), (4, 0, .16, 5), (0, 2.5, 8, .16),
             (-2.35, -2.5, 3.3, .16), (2.35, -2.5, 3.3, .16),
             (0, 1.45, .14, 2.1), (0, -1.45, .14, 2.1),
             (-2.5, .15, 3, .14), (2.5, -.35, 3, .14)]
    for i, (x, y, width, depth) in enumerate(walls):
        box("Neutral cut wall " + str(i), (x, y, .53), (width, depth, .80), white, True)
    # Genuine narrow exterior courses, not a photograph stretched over walls.
    for i in range(6):
        for x, y, width, depth in [(-4.10, 0, .07, 5), (4.10, 0, .07, 5), (0, 2.60, 8, .07),
                                   (-2.35, -2.60, 3.3, .07), (2.35, -2.60, 3.3, .07)]:
            box("Exterior siding course", (x, y, .20 + i * .125), (width, depth, .115), cladding)
    for i in range(4):
        box("Entry paving", (0, -2.95 - i * .45, -.025), (1.15, .40, .09), paving)
    # Curved individual grass ribbons in one batched mesh, bounded in size.
    rng = random.Random(42)
    vertices, faces = [], []
    for _ in range(12000):
        x, y = rng.uniform(-5.9, 5.9), rng.uniform(-4.4, 4.4)
        if abs(x) < 4.35 and abs(y) < 2.8 or abs(x) < .72 and y < -2.5:
            continue
        angle = rng.uniform(0, math.tau)
        h = rng.uniform(.045, .16)
        dx, dy = math.cos(angle) * .017, math.sin(angle) * .017
        bendx, bendy = math.sin(angle) * h * .3, math.cos(angle) * h * .3
        start = len(vertices)
        vertices.extend([(x-dx,y-dy,-.055),(x+dx,y+dy,-.055),
                         (x+dx*.5+bendx*.4,y+dy*.5+bendy*.4,h*.55-.055),
                         (x-dx*.5+bendx*.4,y-dy*.5+bendy*.4,h*.55-.055),
                         (x+bendx,y+bendy,h-.055)])
        faces.extend([(start,start+1,start+2,start+3),(start+3,start+2,start+4)])
    mesh("Batched grass blades", vertices, faces, greens)
    backdrop = material("Matte studio", (.035, .065, .085))
    box("Studio ground", (0, 0, -.48), (200, 200, .10), backdrop)
    bpy.ops.object.camera_add(location=(11, -16, 18))
    cam = bpy.context.object
    cam.name = "Locked cutaway camera"
    target = Vector((0, 0, .1))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 17.5
    scene.camera = cam
    bpy.ops.object.light_add(type="AREA", location=(-5, -6, 10))
    key = bpy.context.object
    key.rotation_euler = (target-key.location).to_track_quat("-Z", "Y").to_euler()
    key.data.shape = "DISK"
    key.data.size = 7
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    bpy.context.view_layer.update()
    states = {}
    for phase in ("day", "night"):
        key.data.energy = 1800 if phase == "day" else 650
        key.data.color = (1, .82, .60) if phase == "day" else (.45, .65, 1)
        background.inputs["Color"].default_value = (.5, .6, .7, 1) if phase == "day" else (.18, .28, .5, 1)
        background.inputs["Strength"].default_value = .45 if phase == "day" else .25
        scene.render.filepath = str(out / (phase + ".png"))
        bpy.ops.render.render(write_still=True)
        states[phase] = {"file": phase + ".png", "camera": camera_record(cam),
                         "sha256": hashlib.sha256((out/(phase+".png")).read_bytes()).hexdigest()}
    def project(point):
        v = world_to_camera_view(scene, cam, Vector(point))
        return [v.x * args.width, (1-v.y) * args.height]
    polygons = [[project((x, y, .14)) for x, y in [(-4,-2.5),(4,-2.5),(4,2.5),(-4,2.5)]]]
    for obj in bpy.data.objects:
        if obj.get("protected_interior") and obj.name.startswith("Neutral cut wall"):
            # Project complete wall silhouettes, including vertical faces.
            # Top-face-only masks let generated pixels repaint inward walls.
            for face in obj.data.polygons:
                polygons.append([project(obj.matrix_world @ obj.data.vertices[i].co) for i in face.vertices])
    registration = {"size": [args.width, args.height], "interior_polygons_px": polygons,
                    "basis": "source-projected synthetic floor and complete wall faces"}
    (out/"registration.json").write_text(json.dumps(registration, indent=2) + "\n")
    scene["basis"] = "invented synthetic example"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"synthetic.blend"))
    manifest = {"basis": "invented synthetic example", "blender": bpy.app.version_string,
                "engine": "CYCLES", "device": device, "samples": args.samples, "states": states,
                "limit": "Native smoke-test scene only; not the polished image-generated production finish"}
    (out/"manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("SYNTHETIC_DEMO_COMPLETE", json.dumps(manifest), flush=True)


if __name__ == "__main__":
    main()
