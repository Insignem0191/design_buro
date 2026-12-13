"""All image fixtures here are invented; no residential source assets."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.environ.get("BLENDER_BIN"), "Set BLENDER_BIN for real render integration")
class BlenderIntegrationTests(unittest.TestCase):
    def test_synthetic_scene_renders_and_reopens_in_a_fresh_process(self):
        script = ROOT / "scripts/demo_scene.py"
        self.assertTrue(script.is_file(), "runnable synthetic Blender example is missing")
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            result = subprocess.run([
                os.environ["BLENDER_BIN"], "-b", "--factory-startup", "--python-exit-code", "1",
                "--python", str(script), "--", "--output", str(out),
                "--width", "480", "--height", "300", "--samples", "8", "--device", "CPU",
            ], capture_output=True, text=True, timeout=180)
            self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr)
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual(manifest["basis"], "invented synthetic example")
            self.assertEqual(manifest["states"]["day"]["camera"], manifest["states"]["night"]["camera"])
            for phase in ("day", "night"):
                with Image.open(out / (phase + ".png")) as image:
                    self.assertEqual(image.size, (480, 300))
                    image.load()
            audit = """
import bpy, math, json
from pathlib import Path
from mathutils import Vector
assert all(math.isfinite(v) for o in bpy.data.objects for v in o.location)
assert not [i for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
assert sum(bool(o.get('protected_interior')) for o in bpy.data.objects) >= 5
scene = bpy.context.scene
cam = scene.camera
frame = cam.data.view_frame(scene=scene)
x0, x1 = min(p.x for p in frame), max(p.x for p in frame)
y0, y1 = min(p.y for p in frame), max(p.y for p in frame)
width, height = scene.render.resolution_x, scene.render.resolution_y
direction = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
depsgraph = bpy.context.evaluated_depsgraph_get()
samples = []
for y in range(0, height, 2):
    for x in range(0, width, 2):
        origin = cam.matrix_world @ Vector((x0+(x+.5)*(x1-x0)/width,
                                            y1-(y+.5)*(y1-y0)/height, -cam.data.clip_start))
        hit, point, normal, face, obj, matrix = scene.ray_cast(depsgraph, origin, direction)
        if hit and obj.get('protected_interior') and obj.name.startswith('Neutral cut wall'):
            samples.append([x, y])
Path(bpy.data.filepath).with_name('wall-samples.json').write_text(json.dumps(samples))
print('FRESH_SCENE_OK')
"""
            reopened = subprocess.run([
                os.environ["BLENDER_BIN"], "-b", str(out / "synthetic.blend"),
                "--python-exit-code", "1", "--python-expr", audit,
            ], capture_output=True, text=True, timeout=60)
            self.assertEqual(reopened.returncode, 0, reopened.stdout + reopened.stderr)
            self.assertIn("FRESH_SCENE_OK", reopened.stdout)
            masked = subprocess.run([
                sys.executable, str(ROOT / "scripts/mask_from_projection.py"),
                str(out / "registration.json"), str(out / "mask.png"),
            ], capture_output=True, text=True)
            self.assertEqual(masked.returncode, 0, masked.stderr)
            # Deliberately hostile synthetic edit exposes missed vertical wall faces.
            Image.new("RGB", (480, 300), "magenta").save(out / "candidate.png")
            import runpy
            runpy.run_path(str(ROOT / "scripts/composite.py"))["composite"](
                out / "day.png", out / "candidate.png", out / "mask.png", out / "restored.png", True)
            samples = json.loads((out / "wall-samples.json").read_text())
            self.assertGreater(len(samples), 100, "ray-cast oracle must reach visible wall geometry")
            native = np.asarray(Image.open(out / "day.png"))
            restored = np.asarray(Image.open(out / "restored.png"))
            changed = sum(not np.array_equal(native[y, x], restored[y, x]) for x, y in samples)
            self.assertEqual(changed, 0, "visible protected wall faces changed after restoration")


class CompositeTests(unittest.TestCase):
    def test_source_projection_rasterizes_binary_protection_mask(self):
        script = ROOT / "scripts/mask_from_projection.py"
        self.assertTrue(script.is_file(), "source-projected protection mask CLI is missing")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "projection.json"
            source.write_text(json.dumps({"size": [80, 60], "interior_polygons_px": [
                [[10, 10], [60, 10], [60, 40], [10, 40]]]}))
            result = subprocess.run([sys.executable, str(script), str(source), str(root / "mask.png")],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            mask = np.asarray(Image.open(root / "mask.png"))
            self.assertEqual(set(np.unique(mask)), {0, 255})
            self.assertEqual(mask[20, 20], 255)
            self.assertEqual(mask[0, 0], 0)

    def test_invalid_inputs_fail_before_writing_output(self):
        import runpy
        composite = runpy.run_path(str(ROOT / "scripts/composite.py"))["composite"]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a, b, m, out = [root / n for n in ("a.png", "b.png", "m.png", "out.png")]
            Image.new("RGB", (32, 32), "white").save(a)
            Image.new("RGB", (32, 32), "green").save(b)
            Image.new("L", (32, 32), 0).save(m)
            with self.assertRaisesRegex(ValueError, "nonempty"):
                composite(a, b, m, out, True)
            Image.new("L", (32, 32), 128).save(m)
            with self.assertRaisesRegex(ValueError, "binary"):
                composite(a, b, m, out, True)
            Image.new("L", (32, 32), 255).save(m)
            with self.assertRaisesRegex(ValueError, "features"):
                composite(a, b, m, out)
            with self.assertRaisesRegex(ValueError, "PNG"):
                composite(a, b, m, out.with_suffix(".webp"), True)
            with self.assertRaisesRegex(ValueError, "overwrite"):
                composite(a, b, m, a, True)
            Image.new("RGB", (31, 32)).save(b)
            with self.assertRaisesRegex(ValueError, "pixel frame"):
                composite(a, b, m, out, True)
            self.assertFalse(out.exists())

    def test_default_registration_corrects_a_synthetic_camera_shift(self):
        import cv2
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rng = np.random.default_rng(42)
            native = rng.integers(0, 256, (240, 320, 3), dtype=np.uint8)
            native = cv2.GaussianBlur(native, (3, 3), 0)
            generated = cv2.warpAffine(native, np.float32([[1, 0, 4], [0, 1, -3]]), (320, 240))
            mask = np.zeros((240, 320), dtype=np.uint8)
            mask[80:160, 100:220] = 255
            for name, pixels in [("native", native), ("generated", generated), ("mask", mask)]:
                Image.fromarray(pixels).save(root / (name + ".png"))
            result = subprocess.run([
                sys.executable, str(ROOT / "scripts/composite.py"),
                "--native", str(root / "native.png"), "--generated", str(root / "generated.png"),
                "--mask", str(root / "mask.png"), "--output", str(root / "final.png"),
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            receipt = json.loads((root / "final.json").read_text())
            self.assertGreaterEqual(receipt["registration"]["inliers"], 15)
            self.assertLess(receipt["registration"]["median_error_px"], 2.5)
            np.testing.assert_allclose(receipt["registration"]["matrix"], [[1, 0, -4], [0, 1, 3]], atol=0.15)

    def test_cli_preserves_native_interior_after_png_roundtrip(self):
        script = ROOT / "scripts/composite.py"
        self.assertTrue(script.is_file(), "protected-interior compositing CLI is missing")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            native = np.full((80, 120, 3), [230, 225, 220], dtype=np.uint8)
            generated = np.full_like(native, [30, 90, 70])
            mask = np.zeros((80, 120), dtype=np.uint8)
            mask[25:55, 35:85] = 255
            for name, pixels in [("native", native), ("generated", generated), ("mask", mask)]:
                Image.fromarray(pixels).save(root / (name + ".png"))
            result = subprocess.run([
                sys.executable, str(script), "--native", str(root / "native.png"),
                "--generated", str(root / "generated.png"), "--mask", str(root / "mask.png"),
                "--output", str(root / "final.png"), "--already-aligned",
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            pixels = np.asarray(Image.open(root / "final.png"))
            np.testing.assert_array_equal(pixels[mask == 255], native[mask == 255])
            np.testing.assert_array_equal(pixels[0, 0], generated[0, 0])
            receipt = json.loads((root / "final.json").read_text())
            self.assertEqual(receipt["protected_pixels"], int((mask == 255).sum()))
            self.assertTrue(receipt["protected_pixels_identical"])
            self.assertEqual(receipt["registration"]["basis"], "caller-declared aligned")
            self.assertNotIn(str(root), json.dumps(receipt))


if __name__ == "__main__":
    unittest.main()
