"""Rasterize authoritative projected interior polygons; never infer them from AI art."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projection", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png" or args.output.resolve() == args.projection.resolve():
        parser.error("Use a distinct PNG output")
    data = json.loads(args.projection.read_text())
    width, height = data["size"]
    if not all(isinstance(v, int) and 0 < v <= 16384 for v in (width, height)):
        parser.error("Invalid image dimensions")
    mask = Image.new("L", (width, height))
    draw = ImageDraw.Draw(mask)
    for polygon in data["interior_polygons_px"]:
        if len(polygon) < 3 or not all(len(p) == 2 and all(math.isfinite(v) for v in p) for p in polygon):
            parser.error("Each projected polygon needs at least three finite XY points")
        draw.polygon([tuple(point) for point in polygon], fill=255)
    if mask.getbbox() is None:
        parser.error("Projection did not cover any output pixels")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    mask.save(args.output)
    print(json.dumps({"size": [width, height], "basis": "source-projected binary protection mask"}))


if __name__ == "__main__":
    main()
