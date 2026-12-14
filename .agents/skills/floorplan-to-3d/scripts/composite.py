"""Lossless interior restoration; no network, provider keys, or private defaults."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def register(native, generated, feature_mask=None):
    import cv2
    sift = cv2.SIFT_create(nfeatures=6000)
    a = np.asarray(native)
    b = np.asarray(generated)
    ka, da = sift.detectAndCompute(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), feature_mask)
    kb, db = sift.detectAndCompute(cv2.cvtColor(b, cv2.COLOR_RGB2GRAY), None)
    if da is None or db is None or min(len(da), len(db)) < 2:
        raise ValueError("Insufficient architectural features; do not invent alignment")
    pairs = cv2.BFMatcher().knnMatch(db, da, k=2)
    matches = [pair[0] for pair in pairs if len(pair) == 2 and pair[0].distance < 0.73 * pair[1].distance]
    if len(matches) < 15:
        raise ValueError("Insufficient reliable feature matches")
    before = np.float32([kb[m.queryIdx].pt for m in matches])
    after = np.float32([ka[m.trainIdx].pt for m in matches])
    cv2.setRNGSeed(42)
    matrix, inliers = cv2.estimateAffinePartial2D(before, after, method=cv2.RANSAC, ransacReprojThreshold=4)
    if matrix is None or inliers is None or not np.isfinite(matrix).all():
        raise ValueError("No finite registration transform")
    good = inliers.ravel().astype(bool)
    errors = np.linalg.norm(cv2.transform(before.reshape(-1, 1, 2), matrix).reshape(-1, 2) - after, axis=1)
    median = float(np.median(errors[good])) if good.any() else float("inf")
    scale = float(np.linalg.norm(matrix[0, :2]))
    angle = float(np.degrees(np.arctan2(matrix[1, 0], matrix[0, 0])))
    if int(good.sum()) < 15 or median >= 2.5 or not 0.8 < scale < 1.25 or abs(angle) >= 3:
        raise ValueError("Unreliable registration or material camera drift; regenerate/review")
    aligned = cv2.warpAffine(b, matrix, native.size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    return Image.fromarray(aligned), {
        "basis": "SIFT and partial-affine RANSAC", "matrix": matrix.tolist(),
        "inliers": int(good.sum()), "median_error_px": median,
        "scale": scale, "rotation_degrees": angle,
    }


def composite(native_path, generated_path, mask_path, output_path, already_aligned=False, feature_mask_path=None):
    output = Path(output_path)
    if output.suffix.lower() != ".png":
        raise ValueError("Output must be lossless PNG")
    sources = [Path(p).resolve() for p in (native_path, generated_path, mask_path)]
    if feature_mask_path:
        sources.append(Path(feature_mask_path).resolve())
    if output.resolve() in sources or output.with_suffix(".json").resolve() in sources:
        raise ValueError("Output must not overwrite a source")
    native = Image.open(native_path).convert("RGB")
    generated = Image.open(generated_path).convert("RGB")
    mask = Image.open(mask_path).convert("L")
    if not (native.size == generated.size == mask.size):
        raise ValueError("All inputs must share the final pixel frame; resize/pad first")
    core = np.asarray(mask)
    if not np.isin(core, [0, 255]).all() or not (core == 255).any():
        raise ValueError("Protection mask must be nonempty and binary (0 or 255)")
    if already_aligned:
        registration = {"basis": "caller-declared aligned", "matrix": [[1, 0, 0], [0, 1, 0]]}
    else:
        feature_mask = None
        if feature_mask_path:
            features = Image.open(feature_mask_path).convert("L")
            if features.size != native.size or not np.asarray(features).any():
                raise ValueError("Feature mask must be nonempty and share the final pixel frame")
            feature_mask = np.asarray(features)
        generated, registration = register(native, generated, feature_mask)
    # Feather outward, never weaken the authoritative protected core.
    feather = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2))
    alpha = Image.fromarray(np.maximum(np.asarray(feather), core))
    final = Image.composite(native, generated, alpha)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Fresh image object intentionally drops source EXIF/text metadata.
    Image.fromarray(np.asarray(final)).save(output)
    protected = core == 255
    actual = np.asarray(Image.open(output).convert("RGB"))
    expected = np.asarray(native)
    if not np.array_equal(actual[protected], expected[protected]):
        raise RuntimeError("Protected pixel verification failed")
    report = {
        "native_sha256": digest(native_path), "generated_sha256": digest(generated_path),
        "mask_sha256": digest(mask_path), "output_sha256": digest(output),
        "size": list(native.size), "protected_pixels": int(protected.sum()),
        "protected_pixels_identical": True,
        "protected_rgb_sha256": hashlib.sha256(actual[protected].tobytes()).hexdigest(),
        "registration": registration,
        "limit": "Only protected pixels are exact; generated exterior geometry is not guaranteed",
    }
    output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("native", "generated", "mask", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--already-aligned", action="store_true")
    parser.add_argument("--feature-mask", type=Path, help="White architectural features; exclude foliage")
    args = parser.parse_args()
    try:
        report = composite(args.native, args.generated, args.mask, args.output, args.already_aligned, args.feature_mask)
    except (ValueError, RuntimeError) as error:
        parser.exit(1, str(error) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
