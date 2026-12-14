"""Запуск из Blender в фоновом режиме. Номера кадров задаются после --."""
from pathlib import Path
import sys
import bpy
import json
from mathutils import Vector

assert bpy.app.background
folder = Path(__file__).resolve().parent
if folder.name == 'scripts':
    folder = folder.parent / 'Local'
bpy.ops.wm.open_mainfile(filepath=str(folder / "BB-Walnut.blend"), load_ui=False, use_scripts=False)
scene = bpy.context.scene
cameras = {marker.frame: marker.camera for marker in scene.timeline_markers if marker.camera}
assert len(cameras) == 15
for lib in bpy.data.libraries:
    # Bonsai can register its workspace even though this scene is self-contained.
    assert not any(v.users for v in lib.users_id), lib.name
images = [image for image in bpy.data.images if image.source == "FILE" and image.users]
assert all(image.packed_file for image in images)
backdrop = scene.objects['Detail.085'].active_material.node_tree.nodes['Image Texture'].image
assert backdrop.name == 'Crowns.png' and backdrop.packed_file
assert not any('urban_courtyard' in image.name for image in images)
print("Упакованных изображений", len(images), flush=True)

def bounds(obj):
    points = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
    return [round(f(pts)*1000) for f in (min,max) for pts in zip(*points)]


qa = folder / 'qa'
qa.mkdir(exist_ok=True)
dims = {}
shade = bpy.data.materials['С7 • опаловое стекло'].node_tree.nodes.get('Principled BSDF')
assert len([o for o in scene.objects if o.name.startswith('С7 • плафон')]) == 5
assert all(o.hide_render and o.hide_viewport for o in scene.objects if o.name.startswith('ПЛ-1 '))
for frame, camera in sorted(cameras.items()):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    assert camera == scene.camera
    assert bpy.data.objects["Module sofa"].hide_render == (frame in (5, 15))
    assert bpy.data.objects["Bed 4 · Linen & Merlot"].hide_render == (frame not in (5, 15))

    emission = shade.inputs['Emission Strength'].default_value
    assert (emission > 0) == (frame in (5,15)), (frame, emission)
    if frame in (1,5):
        dims[str(frame)] = {o.name: bounds(o) for o in scene.objects
                            if o.type == 'MESH' and not o.hide_render}
        if frame == 1:
            mesh_data = [[o.users_collection[0].name, o.name, bounds(o), len(o.data.vertices)]
                         for o in scene.objects if o.type == 'MESH']
            (folder/'geometry.json').write_text(json.dumps(mesh_data, ensure_ascii=False, indent=2))
(qa/'bounds06.json').write_text(json.dumps(dims, ensure_ascii=False, indent=2))

preferences = bpy.context.preferences.addons["cycles"].preferences
try:
    preferences.compute_device_type = "METAL"
    preferences.refresh_devices()
    for device in preferences.devices:
        device.use = device.type == "METAL"
    scene.cycles.device = "GPU" if any(device.use for device in preferences.devices) else "CPU"
except (RuntimeError, TypeError):
    scene.cycles.device = "CPU"

numbers = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [1, 2, 3, 9, 5, 10, 13, 14, 15, 'plinth', 'shelf-evening']
output = folder / "PNG"
if numbers and numbers[0] == 'preview':
    numbers = numbers[1:]
    scene.cycles.samples = 6
    scene.render.resolution_percentage = 35
    output = qa / 'preview'
output.mkdir(exist_ok=True)
print('Device', scene.cycles.device, 'Samples', scene.cycles.samples, flush=True)
night_marker = next(marker for marker in scene.timeline_markers if marker.frame == 5)
for shot in numbers:
    detail = str(shot) == "shelf-evening"
    plinth = str(shot) == 'plinth'
    frame = 5 if detail else 1 if plinth else int(shot)
    if plinth:
        next(m for m in scene.timeline_markers if m.frame == 1).camera = bpy.data.objects['16   Плинтус у двери']
    restored_points = []
    if detail:
        night_marker.camera = cameras[9]
        for obj in scene.objects:
            animation = obj.animation_data
            if animation is None or animation.action is None:
                continue
            for layer in animation.action.layers:
                for strip in layer.strips:
                    channel = strip.channelbag(animation.action_slot)
                    if channel is None:
                        continue
                    for curve in channel.fcurves:
                        if curve.data_path not in ("location", "hide_render", "hide_viewport"):
                            continue
                        for point in curve.keyframe_points:
                            if abs(point.co.x - 5) < .001:
                                restored_points.append((curve, point, point.co.y))
                                point.co.y = curve.evaluate(1)
                                curve.update()
                                break
    try:
        scene.frame_set(frame)
        scene.camera = bpy.data.objects['16   Плинтус у двери'] if plinth else cameras[9 if detail else frame]
        bpy.context.view_layer.update()
        assert bpy.data.objects['Module sofa'].hide_render == (frame in (5,15) and not detail)
        assert bpy.data.objects['Bed 4 · Linen & Merlot'].hide_render != (frame in (5,15) and not detail)
        scene.render.resolution_x, scene.render.resolution_y = (1536, 1920) if frame >= 10 else (1920, 1536)
        name = "Shelf-evening.png" if detail else "Plinth.png" if plinth else f"{frame:02}.png"
        scene.render.filepath = str(output / name)
        print('Render', name, scene.camera.name, scene.view_settings.exposure, flush=True)
        bpy.ops.render.render(write_still=True)
    finally:
        next(m for m in scene.timeline_markers if m.frame == 1).camera = cameras[1]
        night_marker.camera = cameras[5]
        for curve, point, value in restored_points:
            point.co.y = value
            curve.update()
