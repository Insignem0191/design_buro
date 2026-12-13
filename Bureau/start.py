"""Blender startup for the bureau, executed before an optional input file is opened."""
import os
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[1]
prefs = bpy.context.preferences
prefs.use_preferences_save = False
prefs.view.show_splash = False
prefs.filepaths.use_scripts_auto_execute = False
prefs.filepaths.save_version = 2
prefs.filepaths.temporary_directory = os.environ["TMPDIR"]
prefs.filepaths.use_relative_paths = True
prefs.filepaths.use_load_ui = False
if hasattr(prefs.view, "language"):
    prefs.view.language = "en_US"
if hasattr(prefs.view, "use_translate_new_dataname"):
    prefs.view.use_translate_new_dataname = False
assets = root / "Assets"
for library in list(prefs.filepaths.asset_libraries):
    if library.name == "User Library":
        prefs.filepaths.asset_libraries.remove(library)
if not any(Path(item.path) == assets for item in prefs.filepaths.asset_libraries):
    prefs.filepaths.asset_libraries.new(name="Design-buro", directory=str(assets))
if not bpy.data.filepath:
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    try:
        cycles = prefs.addons["cycles"].preferences
        cycles.compute_device_type = "METAL"
        cycles.refresh_devices()
        metal = [d for d in cycles.devices if d.type == "METAL"]
        if metal:
            for d in cycles.devices:
                d.use = d.type == "METAL"
            scene.cycles.device = "GPU"
    except (TypeError, AttributeError, RuntimeError) as error:
        print("Cycles CPU fallback", error)
if bpy.ops.preferences.addon_enable(module="bl_ext.user_default.bonsai") != {"FINISHED"}:
    raise RuntimeError("Cannot enable Bonsai")
import bonsai.tool
import ifcopenshell

if os.getenv("BURO_AI") == "1":
    if bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mcp") != {"FINISHED"}:
        raise RuntimeError("Cannot enable Blender Lab")
print("Design-buro", bpy.app.version_string, "IFC", ifcopenshell.version,
      "AI" if os.getenv("BURO_AI") == "1" else "batch", flush=True)
