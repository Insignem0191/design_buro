# Privacy and acceptance

## Safe sharing boundary

This repository shares a METHOD, not a real home. Even with an address removed, photographs, unique architecture and an exact room layout can identify a property. Do not publish the original or altered real floorplan, photos, renders, geometry, .blend/.blend1, annotated screenshots, contact sheets, model text blocks, source manifests or generation receipts. Renaming rooms/removing a title block is not sufficient anonymization.

Use invented geometry and fresh synthetic images for public examples. Keep private project inputs/outputs outside this checkout; ignore rules are defense in depth, not a guarantee. Never put private material in a commit “just temporarily,” because deleting it from the current tree does not remove Git history.

Before any public push:

- Stage an explicit allowlist of reviewed skill/docs/scripts/tests and synthetic preview images, not an entire private project directory.
- Review staged filenames AND every staged text file. Check for address/parcel/listing fragments, family/occupant names, private paths/hostnames/IPs, tracking IDs and credentials. Use a private denylist derived from authorized original sources; never commit that denylist.
- Inspect image pixels for embedded labels/house numbers and metadata for GPS, EXIF, comments, PNG text chunks or source filenames. Re-encoding strips metadata, NOT identifying visual content.
- Reject symlinks, PDFs, real .blend files, photo archives, hidden credential/config files and unexpected binaries. .blend files can embed source code, geometry, paths and photo data even if no external textures are listed.
- Review commit author/committer email. Use a verified GitHub noreply identity if private email should remain private.
- Audit all Git objects/history intended for publication, not just the working directory. Starting a fresh repo from a reviewed text-only method plus synthetic assets avoids importing private history.
- After publishing, read back the exact remote tree, file contents and commit metadata. Confirm public visibility, intended owner and exact commit/tree. A successful push alone is not a contents audit.

No automated scanner proves perfect anonymity. Human inspection and excluding all real-property assets are the primary control.

## Native scene acceptance

- Record source hashes privately and prove originals unchanged.
- Every source wall path is accounted for: valid mesh or explained degenerate/unsupported path. Validate shape/holes/XY against source, not counts alone. Numerical tolerance is not survey accuracy.
- Preserve intended room IDs/names and level placement in the private model; document inferred heights/grade/roof details.
- Interior material/no-furniture requirements verified in scene AND pixels.
- Reopen packed deliverable in a fresh process; inspect finite vertices/transforms, material nodes and external dependencies. Independently review worker output before promotion.
- Decode every final image; verify dimensions/hashes and visually review all views/crops.
- Verify all exterior states share the exact camera/geometry placement; record deliberately different cutaway/evidence cameras honestly.

## Finishing acceptance

- Inputs and actual generated output exist; retain returned request/quality metadata privately.
- Architecture-feature alignment passes numeric gates AND visual architectural/seam review.
- Binary protection mask covers all intended interior regions at the final size, including COMPLETE visible wall faces, wall tops and level changes. A footprint/top-only mask is insufficient; use an independent visible-surface check, not only an exact-pixel assertion inside the supplied mask.
- Reopened PNG protected RGB matches native exactly. Report the actual mask/receipt hashes.
- Global alignment does not establish local exterior identity; compare crossfades for roof/window/foliage changes.
- Distinguish native editable 3D detail from generated 2D finish. A finished still does not imply that every camera orbit can be generated identically.

## Report honestly

Deliver actual paths, executed checks, visual-review status and unresolved assumptions. Separate native rendering, generated finishing, weather/UI interaction and production deployment. The last two are not required to accept the modeling skill. Missing image-generation capability is a blocker to that optional finish, not permission to synthesize a fake result.
