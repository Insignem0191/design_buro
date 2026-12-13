# Modeling and camera recipe

## Why the successful result was not “a better floorplan prompt”

The accepted workflow separated four problems:

1. Source-derived 2D geometry remained deterministic.
2. A dedicated modeling worker made a detailed, editable Blender miniature from the plan AND exterior photo evidence.
3. Image editing improved outdoor material, light and botanical detail using the native render as the camera/geometry authority.
4. A deterministic composite restored the original empty interior, and labels/weather were separate overlays.

Earlier texture-swatch/flat-extrusion approaches did not satisfy the exterior quality bar. A direct photo-led image-generation exploration also preceded the final native-render-led master; do not treat that early exploration as the final geometry pipeline. A photograph or mood image can pull the camera to a different viewpoint, so the FIRST reference must be the native render and each other image's role must be explicit.

The modeling handoff recorded a capable Astra worker. Better reasoning helped produce the bespoke scene, but model identity alone does not replace the source contract, camera work, iterations or deterministic protection. Its runtime assignment was recorded; provider-side model attestation was not exposed.

## Source contract

Keep this contract in the PRIVATE project, not in this skill repo:

- Files and hashes, source authority, rights to process/share with a provider.
- Measured/source-derived: wall footprints, room labels, floor placement, labeled dimensions.
- Photo-observed: massing, openings, roof form, materials, porch/rail details, grade cues and permanent site features.
- Inferred: obscured openings, heights, roof pitch/intersections, grade, vegetation, light intensity.
- Intentional omissions: people, vehicles, transient clutter and furniture if not requested.
- Required views and intended display size. A large inspection render can hide illegible rooms in a small dashboard.

Inspect the original PDF image and vector paths. Black-filled polygons worked for the source project; that is not a generic PDF-wall classifier. Title blocks, arrows and text can also be filled black. Preserve the original source; all filtered/rotated geometry is a derived artifact with provenance. For raster-only sources, trace/calibrate and label the result traced rather than source-exact.

Define an explicit source-to-world transform with metres-per-plan-unit, origin, axes, rotation and Z for each floor. Preserve holes and non-convex boundaries. If a path is zero-area, report it and omit it as a face; never claim every source path became a valid mesh. Door/fixture symbols are not automatically walls. Keep source wall index/room ID metadata on generated objects so independent audits can compare XY vertices.

## Modeling order and useful primitives

1. Slabs/footprints and structural levels. Resolve stairwells and lowered rooms explicitly; do not flatten ambiguous split levels without a caveat.
2. Interior wall polygons extruded from validated source geometry. Neutral solid materials for furniture-free plans.
3. A separate hole-aware exterior shell from footprint + elevation evidence. Window openings must be actual geometry, not bright rectangles over a solid wall.
4. Correct roof silhouette and intersections before decorative shingles. Check underside normals and roof obstruction in cutaways.
5. Reusable facade builders: local facade coordinates, opening intervals, casing/muntin/window, column, rail, stair, downpipe and gabled roof functions. Supply dimensions from this project's evidence, never another home's hardcoded constants.
6. Dimensional siding courses, fascia/trim/capitals, roof edges and brick/stone details. Small bevels catch light; avoid excessive bevel radius and uniformly perfect plastic materials.
7. Ground grade, entry/path/driveway, planted borders and real grass geometry. Use deterministic pseudo-randomness (e.g. seed 42), bounded instances/batched meshes and exclusion zones. No blades inside architecture or on paving.
8. Organic plants/trees only where useful and photo-supported. Vary orientation/size/material subtly; foliage must frame, not cover architecture.

Keep sensible collections: interior by floor, exterior shell by story, roofs, site/hardscape, grass, vegetation, labels, lights, cameras and optional atmosphere. Store and restore visibility explicitly for every render state; hidden leftovers from a previous state can corrupt later output.

Mesh triangulation APIs differ by Blender release. Inspect whether `tessellate_polygon` returns vector triples or flattened vertex indices rather than assuming one representation. Validate normals/finite coordinates and inspect previews. Cycles preferences are per-process: reopening a .blend under factory-startup may require selecting the GPU again.

## Cameras: fit, do not eyeball forever

Use separate hero, floor cutaway and evidence cameras. Exterior day/night/wet states share one unchanged camera. Floor cutaways can share another camera if useful, but never claim they use the hero's registration.

For a standard landscape orthographic camera with square pixels and horizontal sensor fit:

- Point at the relevant architecture/site bounds, not world origin by habit.
- Use camera-local right/up dot products to find horizontal/vertical extents.
- Recenter camera and target by the bounds' camera-plane midpoint.
- Set orthographic scale to max(horizontal_extent, vertical_extent × width/height) / (1 − 2 × margin).
- Validate projected bounds numerically; account for render percentage, sensor fit and pixel aspect. The simple formula is not a universal Blender camera model.

For a more horizontal cutaway, change actual camera yaw/elevation and re-fit. Rotating the bitmap tips wall verticals and changes the pixel-coordinate transform. Choose a camera that exposes door openings and small rooms; use low cut walls around 0.6–0.9 m as an illustrative starting range, independent of the full-height source model. Do not change source XY just to make labels fit.

Export `world_to_camera_view` projections, with image Y = (1 − normalized_y) × height. Export at least three non-collinear points per floor plane, preferably every footprint corner and room polygon. Fit the source-plan-to-pixel affine transform and measure residuals. A lowered room needs its own plane/transform. If using perspective rather than orthographic projection, use an appropriate planar homography/projective mapping instead of claiming affine exactness.

Keep room labels out of baked art when a dashboard will render semantic SVG labels. Bake no controls or UI into the image. Position text in screen space and check legibility/collisions at the actual target resolution.

## Light and rendering

Native baseline from the successful project: Cycles, 1600×1000, 96 samples, adaptive sampling, denoising, AgX / Medium High Contrast. Start at 800×500 and 24 samples and inspect before committing to finals. These settings are evidence of that run, not a minimum needed by every machine. Query available AgX looks/devices in the installed Blender build.

- Day: warm grazing key, broad cool fill, soft botanical/contact shadows, readable trim and subtle material variation.
- Night: retain cool ambient detail, existing warm fixtures/window emission and motivated light pools. Not a blue filter or crushed black image.
- Wet: change roughness/coating and overcast illumination; restrained wet paving/roof reflections. Do not bake falling rain or dramatic lightning into the still.
- Save source and dashboard-camera scenes separately. Pack dependencies; embed generator/geometry only in PRIVATE .blend files.

Get front/side/rear evidence renders with foliage hidden where necessary. A beautiful hero can conceal wrong roof or opening geometry. Review native architectural correctness before optional generation.
