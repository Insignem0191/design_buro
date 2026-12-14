---
name: floorplan-to-3d
description: Use when turning floorplans into 3D house cutaways.
version: 0.1.0
author: lommaj, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [blender, floorplan, architecture, cutaway, image-generation]
    related_skills: []
---

# Floorplan to 3D

Build a source-backed architectural miniature, then optionally finish its outdoors with image generation while keeping native interior pixels exact. This is a modeling/art-direction workflow, not a one-click reconstruction model or a promise of identical generative output.

## When to use

- A floorplan should become an editable Blender house and a polished dollhouse/cutaway image.
- A good interior plan needs a believable photo-informed exterior, fine grass and coherent day/night/weather states.
- Other attempts produced generic houses, texture-covered boxes, changed rooms or inconsistent cameras.
- Do not use for survey/BIM certification, automatic photogrammetry, or live device control.

## Prerequisites

- An authorized floorplan and exterior photographs, kept in a PRIVATE working directory outside this public skill checkout. If the earlier editable scene/generator exists, inspect and reuse it before reconstructing anything.
- Inspect sources with `read_file`, `search_files` and `vision_analyze`. Use PyMuPDF for PDF paths; OCR alone is insufficient for geometry.
- A locally installed background Blender CLI with Cycles. Discover its executable/version using `terminal`; do not assume it is on PATH. No MCP installation is required. Do not replace a user's open GUI scene.
- Python 3.10+ and Pillow/NumPy/OpenCV for the finishing helpers. Run through `uv run --with pillow --with numpy --with opencv-python-headless python ...`, or an isolated environment with those packages installed. Blender uses its own Python.
- An image-editing tool that accepts source/reference images for the OPTIONAL finishing stage. Confirm availability, private-image sharing authorization and cost before sending files. Do not invent an API or fabricate an unavailable generation result.
- For modeling delegation, use the user's approved capable reasoning/modeling worker in an isolated directory. If a specific model was requested, pin and verify the assignment; no silent substitution. The original success used an Astra modeling worker, but its provider-side identity was not independently attested and that model is not a software dependency.

## How to run

All relative paths below are relative to this skill directory. Use absolute paths when the private project is elsewhere. The repository example is invented and contains no real home's geometry.

1. Smoke-test Blender through `terminal(command='"<BLENDER>" -b --factory-startup --python-exit-code 1 --python scripts/demo_scene.py -- --output output/demo --device CPU', timeout=300)`. Replace `<BLENDER>` with the discovered executable. GPU options are explicit; unsupported devices fail rather than silently switching.
2. Rasterize a source-derived mask through `terminal(command='uv run --with pillow python scripts/mask_from_projection.py output/demo/registration.json output/demo/interior-mask.png', timeout=60)`.
3. For an ACTUAL generated finishing candidate in that same pixel frame, run through `terminal(command='uv run --with pillow --with numpy --with opencv-python-headless python scripts/composite.py --native output/demo/day.png --generated <CANDIDATE.png> --mask output/demo/interior-mask.png --output output/demo/final.png', timeout=120)`. A matching architecture-only `--feature-mask` is strongly preferred for real scenes.
4. `--already-aligned` skips feature registration only when alignment was independently established. It is not a workaround for failed registration. The receipt labels this caller assertion explicitly.

The synthetic scene demonstrates the native renderer, mask coordinates and locked cameras; it deliberately does NOT stand in for the bespoke detailed model or polished generated artwork.

## Procedure

1. **Write a source contract before art.** Read [modeling and camera guidance](references/modeling.md). Visually inspect the upright plan and every exterior elevation/detail, using numbered contact sheets and full-resolution crops. Agree on room semantics, empty/furnished interiors, textured/plain interiors and output views. Record measured, source-derived and inferred features separately. Completion: an evidence-backed architecture checklist, not a mood prompt.
2. **Extract geometry deterministically.** Inspect `page.get_drawings()` types/colors/bounds. Identify actual wall fills separately from dimension/fixture/door-swing strokes; filters are source-specific, not universally “all black shapes.” Derive transforms from actual page dimensions, rotation and crop. Calibrate plan units against labeled dimensions. Preserve polygon ordering, holes, floor origins and room IDs. Log counts and degenerate paths. Do not generatively redraw the plan. Completion: a private geometry snapshot with source hashes, transforms, units and caveats.
3. **Build a real editable exterior.** Use the [worker brief](references/worker-brief.md), filling it with LOCAL source observations. Source-exact interior walls/slabs and photo-informed exterior shell are separate collections. Model silhouette, openings, porches, trim, roofing, stairs, rails and exterior cladding in that order. Add small bevels, plausible roughness, restrained variation, graded ground, hardscape, actual grass blades/instances and non-obstructing plants. No pasted facade photo, flat green rectangle or sphere-tree shortcut. Completion: readable native front/side/rear evidence renders before image generation.
4. **Make a useful cutaway camera.** Use an orthographic/long-lens miniature view; an exterior hero and a floor-readable cutaway may need different cameras. Hide roofs, upper stories and tall facade details that conceal the chosen floor. Shorten display walls without moving their XY geometry. For a wide dashboard, yaw/move the real camera and fit architecture/site bounds with margins; never rotate the finished bitmap to make the plan horizontal. Keep labels out of the beauty render. Completion: unobstructed empty rooms, upright verticals and a recorded camera for each view.
5. **Render native masters.** Query Cycles devices; select Metal/CUDA/etc only if present, or explicitly choose CPU. Start around 800×500/24 samples for visual iteration; the original final baseline was 1600×1000/96 samples, adaptive sampling, denoising, AgX and Medium High Contrast. Treat these as a starting point, not a universal performance/quality guarantee. Save a packed editable scene, generator and manifest. Reopen in a fresh Blender process. Completion: actual decoded renders plus verified editable geometry, not just a successful worker report.
6. **Finish outdoors using the real native render.** Use [finishing prompts and registration rules](references/finishing.md). First image = camera/geometry authority. Exterior photos = materials/details only. Style image = mood only, never viewpoint authority. Generate one approved day master; derive night/wet states from that master, not separate text-to-image houses. For cutaways use EACH corresponding native floor/phase render. Record actual generation IDs, reported quality, source hashes and output dimensions privately. Completion: actual returned images, visually checked for geometry drift.
7. **Restore protected native interiors.** Project floor/room polygons and visible wall silhouettes from Blender, not from generated art. Include separate height planes for split-level rooms. Transform masks AND hit polygons through every resize/pad/crop. Rasterize a binary mask with [mask_from_projection.py](scripts/mask_from_projection.py); register/composite with [composite.py](scripts/composite.py). Architectural SIFT + partial-affine RANSAC must pass inlier/error/scale/rotation gates. Reject wrong perspective or local architectural changes; a good global fit is not proof of identical architecture. Feather OUTSIDE the protected core. Save lossless PNG and assert exact protected RGB after reopening. Completion: hash-bound receipt and byte-identical protected pixels.
8. **Keep optional animation/UI separate.** Falling rain, depth occlusion, room labels and semantic hit targets belong to a later overlay, not baked artwork. If weather is requested, export actual Cycles depth and architecture masks; label generated-vegetation alignment as approximate. Prevent rain inside protected rooms/porches. Keep Pause/reduced-motion, day/night and weather independent. Do not install a dashboard or connect real devices without separate authorization. Completion: rendered art stays useful without a UI or a live service.
9. **Audit and deliver.** Use [privacy and acceptance checklist](references/privacy-and-acceptance.md). Verify source geometry, final images, fresh scene readback, camera/state consistency and mask receipts. Report what is inferred and what was visually reviewed. Completion: paths to actual private deliverables, verification results and honest remaining limits.

## Pitfalls

- “Make it amazing” is not a source contract. Distinctive architecture must be checked against photos before finishing.
- A convex hull can destroy concave wall shapes and openings. Triangulate valid source polygons; handle holes explicitly instead of copying a brittle shortcut.
- A material swatch improves a schematic box; it does not create credible architecture or landscaping.
- Image-edit prompts cannot guarantee unchanged interiors. Restore native pixels after generation.
- Camera lock in a prompt is an intention, not a measurement. RANSAC corrects global drift only; inspect local roof/window/wall errors and crossfade flicker.
- Exterior, cutaway, resized and padded images have different coordinate frames. Reusing hit coordinates silently breaks registration.
- Generated 2D finishing is not added back into editable 3D geometry. Disclose which image is native and which is enhanced; no arbitrary-camera promise.
- A numeric geometry tolerance is reproduction precision, not real-world survey accuracy. Stochastic generation is not seed-reproducible.

## Verification

- Use `--python-exit-code 1`; otherwise Blender may exit zero after script errors.
- Inspect every final render and the fresh-reopened scene. Geometry/object counts and file existence alone do not establish visual quality.
- Run `terminal(command='uv run --with pillow --with numpy --with opencv-python-headless python -m unittest discover -s tests -v', timeout=120)` from a full repository checkout. Without `BLENDER_BIN`, the real-render test is explicitly skipped; set it to the discovered Blender executable to exercise it.
- The [synthetic Blender example](scripts/demo_scene.py) is executable and private-input-free. Use it for pipeline smoke tests, not evidence that a new house's architecture is correct.
- Keep all real plans, photos, source-derived geometry, model text blocks, manifests and identifying filenames OUT of a public skill repository, including Git history.
