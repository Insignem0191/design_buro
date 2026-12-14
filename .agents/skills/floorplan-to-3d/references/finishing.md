# Image finishing, protected interiors and optional weather

These are generalized from the successful native-render-led edits, not verbatim private house prompts. Replace bracketed observations only in a PRIVATE project. Generation is stochastic; retain approved output files and actual receipts instead of promising regeneration from a seed. Do not spend on image generation merely to validate this public example.

## Reference roles and sequence

1. Native exterior day render = geometry/camera authority. Exterior photos = materials/detail evidence. A separate style image = mood/quality only.
2. Finish and approve one day master.
3. Edit that master to night and wet day. Edit wet day with night master as lighting reference for wet night. Lock camera, composition, silhouette and landscape positions, but still measure/inspect results.
4. For each cutaway, the matching native floor/phase render is FIRST reference. Approved exterior artwork is materials/landscape/light mood only. Never let that reference import a roof or viewpoint over a roofless cutaway.
5. Align candidates to native output, restore protected interiors and inspect seams. Register exterior state images against the approved master using architecture-only features; the included compositor is specifically for cutaway native-interior restoration, not a stand-alone exterior-state packager.

Record returned request ID/provider/model/reported quality, inputs and hashes privately. The original run returned mixed low/medium quality; requesting a quality level is not proof it was delivered. If a tool is unavailable, deliver actual native renders and label image finishing unperformed rather than inventing output.

## Exterior day master prompt

> Polish the FIRST supplied image, an ACTUAL Blender render, into a cinematic architectural miniature. The first image is the geometry and composition authority. Real photographs are MATERIAL/DETAIL references only; any style image is MOOD only, never camera authority. Preserve this exact camera side, framing, house position, proportions, roof silhouette/intersections, openings, porch/rail/step geometry and pathways. Do not rotate, mirror, zoom or redesign. Preserve [LOCALLY VERIFIED DISTINCTIVE FEATURES]. Finish materials, small bevel highlights, realistic roughness, tactile paving and believable botanical detail. Use fine varied grass blades with translucent warm edges, natural restrained planting and organic foliage that does not hide architecture. Soften any toy-like rigid plinth edge into a credible turf/soil perimeter without enlarging the site. Warm afternoon grazing light, cool sky fill, soft contact shadows and an unobtrusive deep blue-charcoal studio atmosphere. Keep the whole architecture crisp and legible at dashboard scale. Restrained stylized photorealism, not cartoon, low-poly or a flat facade image. No text, labels, UI, people, vehicles, loose furniture or invented architectural features. Maintain source aspect ratio and camera-safe margins.

## Night edit prompt

> Edit the supplied approved master into its NIGHT state, not a new house. Lock framing, camera, scale, roof silhouette, every opening/column/rail/step, paths, trees, lawn edge and object positions. Change only illumination and motivated material response: restrained blue-hour sky/moon fill that keeps siding, roofing, foliage and trim readable; warm existing entry/porch lights and subtle glow through existing glazing; believable soft light pools and falloff. No invented fixtures, neon, bright floods or crushed blacks. No furniture, text, UI, people, vehicles, falling rain or lightning. Preserve the same composition for a measured day/night transition.

## Wet day and wet night prompts

> Edit the approved DAY master to rainy-overcast material and lighting response. Lock the complete architecture, camera, scale, framing and landscape positions. Diffuse silver-slate daylight; damp darkened roofs/paving, subtle broken specular glints and tiny physically plausible reflections only on existing appropriate hardscape. Saturated damp grass/leaves with restrained highlights. Barely perceptible humid air; no mist concealing architecture, no flood. NO baked falling drops, diagonal strokes, lightning or screen-wide rain filter. Weather animation will be a separate overlay. No new architecture, furniture, labels or objects.

> Edit the approved WET DAY master into wet night. Use the NIGHT master only as illumination reference. Preserve the wet source camera, silhouette, scale, paths and all geometry. Deep cool ambient with retained detail, existing warm entry/window lighting, restrained broken amber reflections on wet paving and small damp foliage/roof glints. No new fixtures, opaque fog, falling particles, lightning or geometry changes.

## Cutaway exterior-only prompt

> Finish ONLY the outdoors of the FIRST supplied image, an actual Blender [FLOOR / PHASE] CUTAWAY. It is camera/geometry authority. Preserve exact framing, mostly horizontal orientation, house scale, every plain interior wall, room, door/opening, stair, slab and any lowered-room relationship. No camera move, zoom, new roof or redesign. Keep the entire interior EMPTY and plain neutral, with no textures, furniture, text or labels. Improve only exterior shell materials, existing stone/brick/paving, grass and modest source-supported planting. Natural turf/soil edge, believable contact shadows and [DAY: warm grazing sun/cool fill; NIGHT: readable cool ambient and restrained existing warm entry light]. The additional finished-house reference is garden/material/light mood only, NOT roof or viewpoint authority. Do not add trees over rooms or change the floorplan. No people, vehicles, toys, ornaments, UI or baked weather particles.

This prompt is NOT an interior-integrity guarantee. Perform the following deterministic restoration even when the candidate looks unchanged.

## Coordinate frames and mask construction

Use native floor/room-plane projections plus COMPLETE visible wall-face/silhouette coverage, including vertical inward-facing surfaces. Floor footprints and wall tops alone miss raised wall faces even when the protected-pixel receipt passes. Project all wall mesh faces or export an authoritative render-space object mask; test coverage against independent visible-surface ray casts. Include stairs, porches and lowered rooms if they must remain protected. Review the actual binary mask overlay at pixel resolution. Do not derive the mask from generated furniture/walls or a fuzzy visual guess.

The helper's JSON schema is `{"size": [width, height], "interior_polygons_px": [[[x,y], ...], ...]}`. It accepts projected XY pixel coordinates and unions the polygons into a binary 0/255 mask. It does not trace a PDF or infer walls. Holes/exterior courtyards need an appropriately constructed mask; the basic union helper does not subtract holes.

Pad/resize BEFORE supplying inputs to the compositor; all three images must have identical dimensions. Never silently resize a candidate. For affine native projection A, resize R and pad/crop P, the final projection is P × R × A using homogeneous coordinates. Store that composed transform and apply it to protection masks, room hit targets and calibration points alike. Different Z planes require different projections. A perspective camera generally needs projective rather than affine source mapping.

Prefer an architecture-only feature mask for registration: white includes stable roof/window/wall features, black excludes foliage/background. It is a DIFFERENT concept from the protection mask. The compositor uses SIFT matches (ratio 0.73), partial-affine RANSAC (4 px threshold), at least 15 inliers, median residual below 2.5 px, scale between 0.8 and 1.25 and absolute rotation below 3 degrees. These are initial rejection gates inherited from the cutaway workflow, not proof of architectural fidelity. Translation/border fill and local warping still need inspection; tighten acceptance for crossfades. Global fit does not repair a changed roof, shifted window or wrong perspective.

The compositor feathers OUTWARD from the binary protected core and explicitly preserves alpha=255 inside it. It writes lossless PNG, reopens it, compares protected RGB bytes and writes a JSON receipt. Lossy WebP/JPEG can invalidate exact-pixel claims. A receipt verifies ONLY the supplied mask's pixels, not whether the mask completely covers the intended interior. Inspect the mask and seam visually.

## Optional weather and UI, not prerequisites for 3D

Export actual Cycles Z and architecture object masks at the SAME camera. Inspect compositor socket names for the installed Blender version; do not assume Object Index output names. Keep raw depth as non-color EXR/16-bit data with defined near/far normalization; do not treat a display/gamma-transformed image as depth. Generated foliage/silhouette can differ locally even after global alignment; disclose that approximation.

Use separate depth layers, architecture occlusion, wind-varied droplets, damp-air response and ground-only splashes. Exclude interiors/porches; do not paint ripples on arbitrary lawns. Pause/reduced-motion/hidden-document controls should stop animation and Clear should actually empty it. Day/night comes from an independent sun phase, not a weather label. Generated window glow is art, not actual light telemetry.

Labels and hit regions should use projected source geometry, remain readable/upright and be tested at actual dashboard/tablet/phone sizes. Weather, labels, UI and Home Assistant integration are downstream concerns; no deployment or device access is needed to reproduce the modeling pipeline.
