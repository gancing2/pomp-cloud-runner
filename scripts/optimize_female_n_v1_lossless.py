#!/usr/bin/env python3
"""Copy the approved Female N source layers and build pixel-exact lossless WebP derivatives."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

from PIL import Image, ImageChops

SOURCE = Path(os.environ["FEMALE_N_SOURCE"])
TARGET = Path(os.environ["FEMALE_N_TARGET"])
OPTIMIZED = TARGET / "optimized"
PADDING = 10
ALPHA_THRESHOLD = 12


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    files = sorted(SOURCE.glob("*.png"))
    if not files:
        raise SystemExit(f"No PNG source layers found: {SOURCE}")

    TARGET.mkdir(parents=True, exist_ok=True)
    OPTIMIZED.mkdir(parents=True, exist_ok=True)
    canvas = None
    records = []
    total_source = total_output = 0

    for source_path in files:
        with Image.open(source_path) as opened:
            original = opened.convert("RGBA")
        if canvas is None:
            canvas = original.size
        if original.size != canvas:
            raise SystemExit(f"Canvas mismatch: {source_path.name} is {original.size}, expected {canvas}")

        # Keep a byte-for-byte source copy in the target branch; never alter the upload.
        target_source = TARGET / "source" / source_path.name
        target_source.parent.mkdir(parents=True, exist_ok=True)
        if not target_source.exists() or sha256(target_source) != sha256(source_path):
            shutil.copy2(source_path, target_source)

        alpha = original.getchannel("A")
        thresholded = alpha.point(lambda value: 255 if value >= ALPHA_THRESHOLD else 0)
        bbox = thresholded.getbbox()
        if bbox is None:
            records.append({
                "name": source_path.stem,
                "source_file": source_path.name,
                "empty": True,
                "source_sha256": sha256(source_path),
            })
            continue

        left, top, right, bottom = bbox
        left = max(0, left - PADDING)
        top = max(0, top - PADDING)
        right = min(original.width, right + PADDING)
        bottom = min(original.height, bottom + PADDING)
        cropped = original.crop((left, top, right, bottom))

        output_path = OPTIMIZED / f"{source_path.stem}.webp"
        cropped.save(output_path, format="WEBP", lossless=True, method=6, exact=True)

        # Decode the derivative and prove every retained RGBA pixel is identical.
        with Image.open(output_path) as encoded:
            decoded = encoded.convert("RGBA")
        difference = ImageChops.difference(cropped, decoded)
        if difference.getbbox() is not None:
            raise SystemExit(f"Lossless pixel verification failed: {output_path.name}")

        source_bytes = source_path.stat().st_size
        output_bytes = output_path.stat().st_size
        total_source += source_bytes
        total_output += output_bytes
        records.append({
            "name": source_path.stem,
            "source_file": source_path.name,
            "file": output_path.name,
            "source_sha256": sha256(source_path),
            "optimized_sha256": sha256(output_path),
            "source_canvas": {"width": original.width, "height": original.height},
            "offset": {"x": left, "y": top},
            "size": {"width": cropped.width, "height": cropped.height},
            "alpha_bbox_thresholded": [left, top, right, bottom],
            "source_size_bytes": source_bytes,
            "optimized_size_bytes": output_bytes,
            "pixel_exact_after_decode": True,
        })

    manifest = {
        "format": "female-n-v1-lossless-optimized",
        "version": 2,
        "status": "pixel_exact_verified",
        "source_branch": "asset-inbox",
        "source_directory": "uploads/Gemini_Female_V1",
        "source_canvas": {"width": canvas[0], "height": canvas[1]},
        "encoding": "WebP lossless, exact RGBA; no rescale or recolor",
        "crop_policy": {
            "alpha_threshold": ALPHA_THRESHOLD,
            "padding_px": PADDING,
            "coordinate_policy": "Each crop offset maps directly to the shared source canvas.",
        },
        "summary": {
            "layer_count": len(records),
            "nonempty_layer_count": sum(not item.get("empty", False) for item in records),
            "source_bytes": total_source,
            "optimized_bytes": total_output,
            "reduction_percent": round((1 - total_output / total_source) * 100, 2) if total_source else 0,
            "all_nonempty_layers_pixel_exact": all(item.get("pixel_exact_after_decode", False) for item in records if not item.get("empty", False)),
        },
        "layers": records,
    }
    (OPTIMIZED / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    readme = [
        "# Female N V1 — Lossless optimized layers",
        "",
        "- Original PNG layers are retained unchanged in the sibling source directory.",
        "- Derivatives use lossless WebP; no rescale, recolor, or lossy compression.",
        "- Every non-empty layer is decoded and compared pixel-for-pixel against its cropped RGBA source before publishing.",
        "- offset.x and offset.y restore each cropped image to the original shared canvas coordinates.",
        "",
        "See manifest.json for dimensions, offsets, hashes, and verification results.",
        "",
    ]
    (OPTIMIZED / "README.md").write_text("\n".join(readme), encoding="utf-8")
    print(json.dumps(manifest["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
