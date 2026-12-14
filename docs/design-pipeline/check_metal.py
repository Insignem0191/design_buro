"""Read the current scene and render a low-resolution Metal preview to a new folder."""
import bpy
import json
import sys
import time
from pathlib import Path

if not bpy.app.background or not bpy.data.filepath:
    raise RuntimeError("Run in a separate Blender background process with a .blend file.")
out = Path(sys.argv[sys.argv.index("--") + 1]).resolve() / bpy.app.version_string.replace(" ", "-")
out.mkdir(parents=True, exist_ok=False)
scene = bpy.context.scene
scene.frame_set(1)
if not scene.camera:
    raise ValueError("Frame 1 needs an active camera.")
render = scene.render
render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.refresh_devices()
for device in prefs.devices:
    device.use = device.type == "METAL"
devices = [d.name for d in prefs.devices if d.use]
if not devices:
    raise RuntimeError("Metal device unavailable. Check this Mac before benchmarking.")
scene.cycles.device = "GPU"
scene.cycles.samples = 8
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
render.use_compositing = False
render.use_sequencer = False
render.use_border = False
render.use_persistent_data = False
render.resolution_percentage = 100
scale = 480 / max(render.resolution_x, render.resolution_y)
x = max(4, round(render.resolution_x * scale))
y = max(4, round(render.resolution_y * scale))
render.resolution_x, render.resolution_y = x, y
if hasattr(render.image_settings, "media_type"):
    render.image_settings.media_type = "IMAGE"
render.image_settings.file_format = "PNG"
render.use_file_extension = True
render.use_multiview = False
render.use_stamp = False
times = []
info = {
    "scene": Path(bpy.data.filepath).name, "version": bpy.app.version_string,
    "python": sys.version.split()[0], "gpu": devices,
    "camera": scene.camera.name, "size": [x, y], "samples": scene.cycles.samples,
    "meshes": sum(o.type == "MESH" for o in scene.objects),
    "cameras": sum(o.type == "CAMERA" for o in scene.objects),
    "materials": len(bpy.data.materials),
    "packed_images": sum(bool(i.packed_file) for i in bpy.data.images),
    "view_transform": scene.view_settings.view_transform,
    "seconds_per_render": times,
}
for num in range(1, 4):
    path = out / f"preview-{num}.png"
    render.filepath = str(path)
    started = time.monotonic()
    result = bpy.ops.render.render(write_still=True)
    times.append(round(time.monotonic() - started, 2))
    if "FINISHED" not in result or not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"No usable preview at {path}")
(out / "check.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("METAL_TEST", info)
