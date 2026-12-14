# Floorplan to 3D — an agent skill

A repeatable workflow for editable Blender architectural miniatures and polished floor cutaways, distilled from a successful private home-visualization project.

The important trick is separation of authority: deterministic plan geometry → detailed native Blender scene → image-generated exterior finish → exact restoration of native interior pixels. It is not “send a floorplan to an image model and hope the rooms survive.”

## Install in Hermes

    hermes skills install https://raw.githubusercontent.com/lommaj/floorplan-to-3d-skill/main/SKILL.md --yes

Review third-party skill code before installation. The skill links its supporting reference files and scripts for URL installation. Start a new session to load the installed skill. Other agents that support SKILL.md can use the same directory, adapting tool names to their host.

Example request after installation:

> Use floorplan-to-3d to build an editable architectural miniature from my authorized plan and exterior photos. Preserve my plan geometry, use plain empty interiors, model a detailed exterior and landscaped site, and optionally finish the outdoors with image editing. Inspect native renders before finishing. Keep my project private and do not deploy a dashboard or control devices.

## Included

- [SKILL.md](SKILL.md): source contract, modeling/rendering, camera, finishing and acceptance procedure.
- [Modeling recipe](references/modeling.md): source extraction discipline, scene structure, camera fitting and native lighting.
- [Worker brief](references/worker-brief.md): reusable modeling delegation contract.
- [Finishing prompts](references/finishing.md): reference roles, day/night/wet/cutaway edits, registration and exact protected interiors.
- [Privacy and acceptance](references/privacy-and-acceptance.md): safe publication boundary and verification.
- [Synthetic native scene](scripts/demo_scene.py): executable invented four-space cutaway with grass, cladding, locked day/night camera and source projections.
- [Mask helper](scripts/mask_from_projection.py) and [compositor](scripts/composite.py): binary source masks, SIFT/RANSAC registration, outward feathering and lossless protected-pixel readback receipts.

## Synthetic smoke test

Install Blender separately. Set BLENDER_BIN to its discovered executable (or use the full executable path directly). From this repository, invoke:

    "$BLENDER_BIN" -b --factory-startup --python-exit-code 1 --python scripts/demo_scene.py -- --output output/demo --device CPU
    uv run --with pillow python scripts/mask_from_projection.py output/demo/registration.json output/demo/interior-mask.png

The model outputs a packed synthetic.blend, day/night PNGs, camera manifest and projection JSON. CPU is the portable default; available GPU backends can be explicitly selected. Never point the demo at a loaded user scene. This intentionally simple native example is a smoke test, NOT the original house or an example of the optional generated polish.

For a real, authorized image-editing candidate with matching dimensions:

    uv run --with pillow --with numpy --with opencv-python-headless python scripts/composite.py --native output/demo/day.png --generated path/to/candidate.png --mask output/demo/interior-mask.png --output output/demo/final.png

Use an architecture-only --feature-mask for real scenes. The compositor rejects weak registration and wrong dimensions; it does not fix local generative architectural changes. --already-aligned is only for independently aligned inputs and is labeled as a caller assertion in its receipt. Finishing requires an actual image-editing tool/provider; no provider credentials are needed for the native demo or tests.

![Invented native Blender cutaway, not a real property or AI-finished image](examples/synthetic-day.png)

## Tests

    uv run --with pillow --with numpy --with opencv-python-headless python -m unittest discover -s tests -v

Set BLENDER_BIN to enable the real Cycles render and fresh-process .blend reopen test. Without it, that test is explicitly skipped. Tests use only invented images/geometry and no live API. Python helpers need Python 3.10+; Blender uses its own bundled Python. The native example was exercised on Blender 5.2.2 LTS; other versions/backends require their own check. Dependencies are supplied by the shown uv invocations rather than installed globally.

## What this does not promise

It is a procedural skill plus small tested helpers, not a universal PDF-to-house converter. A new property still needs source inspection, custom modeling and visual iteration. Image generation is stochastic, global registration does not remove local drift, and generated finishing is 2D artwork—not automatically new editable 3D detail. This is not survey-grade BIM. Weather/UI/Home Assistant integration is optional downstream work, never implicit authorization to control a home.

## Privacy

No real floorplan, home photographs, source-derived geometry, house renders, address, family/room names, private endpoints or source project history are included. The public preview and generator are newly invented. Keep real inputs/outputs outside this checkout; deleting an address label is not enough to anonymize a real home's geometry or appearance.

MIT licensed. Author: lommaj, with Hermes Agent.
