"""ОВ-01. Temporary cameras for the two Instagram series. No changes to the saved scene."""
import bpy
import sys
from pathlib import Path
from mathutils import Vector

assert bpy.app.background
local = Path(__file__).resolve().parents[1] / 'Local'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
test = 'preview' in args
out = local / 'Rev06' / ('editorial-proofs' if test else 'editorial')
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(local / 'BB-Walnut.blend'), load_ui=False, use_scripts=False)
s = bpy.context.scene
assert s.objects['Detail.085'].active_material.node_tree.nodes['Image Texture'].image.name == 'Crowns.png'
markers = {m.frame:m for m in s.timeline_markers if m.camera}
cameras = {i:m.camera for i,m in markers.items()}
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == 'METAL'
    s.cycles.device = 'GPU' if any(d.use for d in prefs.devices) else 'CPU'
except (RuntimeError, TypeError):
    s.cycles.device = 'CPU'
s.cycles.samples = 6 if test else 56
s.cycles.use_denoising = True
s.render.resolution_percentage = 40 if test else 100
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'

# The optical axis stays level. Use vertical lens shift instead of tilting the camera.
# Eye and target XY, focal length, shift, frame, focus XY and f-stop, near clipping.
views = {
    'H01': ((1.72,-.72,1.14), (1.72,5.5), 35, .033, 1, None, 8, 1.50),
    'H03': ((2.084,6.65,1.103), (2.084,0), 39, -.039, 1, None, 8, 1.95),
    'H04': ((-1.116,2.98,.90), (3.40,2.98), 33, .025, 1, None, 8, 2.522),
    'H05': ((4.86,3.72,.79), (1.76,3.72), 76, -.306, 1, (1.80,3.80), 1.25, 2.12),
    'H06': ((.863,.766,1.065), (.395,2.31), 61, -.068, 1, (.335,2.47), 1.45, .05),
    'H07': ((-.53,4.02,.858), (3.3,4.02), 46, -.012, 1, (3.26,4.14), 2.4, 2.64),
    'H08': ((1.48,4.43,1.45), (3.29,4.94), 75, -.186, 5, (3.315,4.884), 1.6, .05),
    'H10': ((1.72,-.72,1.14), (1.72,5.5), 35, .033, 5, None, 8, 1.50),
    'H12': ((2.723,.834,1.01), (.48,2.055), 42, .017, 1, (.42,2.21), 1.8, .03),
    'H14': ((3.10,1.0,1.055), (.50,4.23), 35, -.115, 1, None, 8, .03),
    'H15': ((5.88,3.201,1.02), (0,3.201), 41.8, -.015, 1, None, 8, 2.79),
    'V01': ((1.72,-.72,1.125), (1.72,5.5), 33, .009, 1, None, 8, 1.5),
    'V02': ((3.151,1.499,.986), (.81,4.14), 38, -.061, 1, (1.55,3.87), 2.8, .05),
    'V03': ((1.865,6.548,1.077), (1.865,0), 46, -.101, 1, None, 8, 1.915),
    'V04': ((3.075,2.385,.884), (1.757,3.76), 52, -.321, 1, (1.77,3.724), 1.4, .05),
    'V05': ((3.10,2.08,.93), (.10,2.08), 41.3, -.144, 1, (.53,2.08), 1.55,.05),
    'V06': ((.536,3.97,.94), (3.31,3.97), 31.5, .033, 1, (3.27,3.9), 2.4, .95),
    'V07': ((.81,.747,1.128), (.414,2.494), 72, -.119, 1, (.316,2.482), 1.35,.04),
    'V08': ((2.575,.61,1.215), (1.772,3.8), 69, .534, 5, (1.75,3.60), 1.8,.04),
    'V09': ((2.835,2.204,1.006), (1.348,4.95), 61, .016, 5, (1.31,4.91), 1.6,.035),
    'V10': ((1.72,-.72,1.125), (1.72,5.5), 33, .009, 5, None, 8, 1.50),
    'V12': ((5.5,3.85,1.0), (0,3.85), 54, -.068, 1, (1.69,3.75), 2.4, 2.41),
    'V13': ((.904,3.65,1.685), (.13,4.466), 67, -.02, 1, (.171,4.452), 2.0, .03),
    'V14': ((1.188,1.412,.988), (3.23,3.177), 71, -.22, 1, (3.24,3.061), 1.4,.04),
}
selected = [a for a in args if a != 'preview']
unknown = set(selected) - set(views)
if unknown:
    raise ValueError(f'Камера не найдена: {sorted(unknown)}')
for key in selected or views:
    eye, target, lens, shift, frame, focus, aperture, near = views[key]
    s.frame_set(frame)
    c = bpy.data.objects.new(key,bpy.data.cameras.new(key))
    c.location = eye
    axis = Vector((target[0]-eye[0],target[1]-eye[1],0)).normalized()
    c.rotation_euler = axis.to_track_quat('-Z','Y').to_euler()
    c.data.clip_start = near
    s.collection.objects.link(c)
    c.name = 'IG '+key
    c.data.lens = lens
    c.data.shift_y = shift
    c.data.dof.use_dof = bool(focus)
    if focus:
        c.data.dof.focus_distance = Vector((focus[0]-eye[0],focus[1]-eye[1],0)).dot(axis)
        c.data.dof.aperture_fstop = aperture
        c.data.dof.aperture_blades = 9
    markers[frame].camera = c
    try:
        s.frame_set(frame)
        s.camera = c
        s.render.resolution_x, s.render.resolution_y = (1080,1350) if key.startswith('V') else (1080,720)
        s.render.filepath = str(out/(key+'.png'))
        bpy.context.view_layer.update()
        assert s.objects['Module sofa'].hide_render == (frame in (5,15))
        print(key,frame,c.name,s.cycles.samples,flush=True)
        bpy.ops.render.render(write_still=True)
    finally:
        markers[frame].camera = cameras[frame]
