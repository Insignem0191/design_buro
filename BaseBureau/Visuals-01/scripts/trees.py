"""Rebind the existing exterior plate, preserving its keyframed day/evening controls.
Run in Blender on the chandelier revision with -- <new.blend>.
"""
from pathlib import Path
import sys
import bpy

target = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
assert bpy.app.background and target.suffix == '.blend'
assert target != Path(bpy.data.filepath).resolve()
source = Path(__file__).resolve().parents[1] / 'Backdrop' / 'Crowns.png'
scene = bpy.context.scene
scene.frame_set(1)
plate = scene.objects['Detail.085']
assert plate.active_material.name == 'Sky' and not plate.visible_diffuse and not plate.visible_shadow
nodes = plate.active_material.node_tree.nodes
image = bpy.data.images.load(str(source), check_existing=True)
image.colorspace_settings.name = 'sRGB'
image.pack()
image.filepath = '//Backdrop/Crowns.png'
tex = nodes['Image Texture']
tex.image = image
tex.extension = 'EXTEND'
tex.interpolation = 'Linear'
# Generated X/Z on the original camera backdrop. Keep the aspect of the photograph.
height = 8.72
width = height * image.size[0] / image.size[1]
cx, bottom = 0.02, -2.12
mapping = nodes['Mapping']
mapping.inputs['Scale'].default_value = (plate.dimensions.x/width, plate.dimensions.z/height, 1)
mapping.inputs['Location'].default_value = (
    .5+(plate.location.x-plate.dimensions.x/2-cx)/width,
    (plate.location.z-plate.dimensions.z/2-bottom)/height, 0)
adjust = nodes['Hue/Saturation/Value']
adjust.inputs['Saturation'].default_value = .38
adjust.inputs['Value'].default_value = 1.2
print('Plate',image.name,list(image.size),'extents',width,height)
assert image.packed_file and bpy.data.objects['С7 • ось подвеса']
bpy.ops.wm.save_as_mainfile(filepath=str(target), relative_remap=True)
