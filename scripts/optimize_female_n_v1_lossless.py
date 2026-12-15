#!/usr/bin/env python3
"""Build lossless, coordinate-preserving Female N derivatives.

arm_upper_l_v2.png is the approved replacement for the previous arm_upper_l.png.
It is published under the logical layer name arm_upper_l while the original
source filename is retained verbatim in target/source.
"""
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
REPLACEMENT_SOURCE = "arm_upper_l_v2.png"
REPLACED_OLD_SOURCE = "arm_upper_l.png"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    files = sorted(SOURCE.glob("*.png"))
    replacement = SOURCE / REPLACEMENT_SOURCE
    if not replacement.is_file():
        raise SystemExit(f"Required replacement source missing: {replacement}")
    files = [path for path in files if path.name != REPLACED_OLD_SOURCE]
    if not files:
        raise SystemExit(f"No PNG source layers found: {SOURCE}")

    TARGET.mkdir(parents=True, exist_ok=True)
    OPTIMIZED.mkdir(parents=True, exist_ok=True)
    canvas = None
    records = []
    total_source = total_output = 0

    for source_path in files:
        logical_name = "arm_upper_l" if source_path.name == REPLACEMENT_SOURCE else source_path.stem
        with Image.open(source_path) as opened:
            original = opened.convert("RGBA")
        if canvas is None:
            canvas = original.size
        if original.size != canvas:
            raise SystemExit(f"Canvas mismatch: {source_path.name} is {original.size}, expected {canvas}")

        target_source = TARGET / "source" / source_path.name
        target_source.parent.mkdir(parents=True, exist_ok=True)
        if not target_source.exists() or sha256(target_source) != sha256(source_path):
            shutil.copy2(source_path, target_source)

        alpha = original.getchannel("A")
        thresholded = alpha.point(lambda value: 255 if value >= ALPHA_THRESHOLD else 0)
        bbox = thresholded.getbbox()
        if bbox is None:
            records.append({
                "name": logical_name,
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

        output_path = OPTIMIZED / f"{logical_name}.webp"
        cropped.save(output_path, format="WEBP", lossless=True, method=6, exact=True)

        with Image.open(output_path) as encoded:
            decoded = encoded.convert("RGBA")
        difference = ImageChops.difference(cropped, decoded)
        if difference.getbbox() is not None:
            raise SystemExit(f"Lossless pixel verification failed: {output_path.name}")

        source_bytes = source_path.stat().st_size
        output_bytes = output_path.stat().st_size
        total_source += source_bytes
        total_output += output_bytes
        record = {
            "name": logical_name,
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
        }
        if logical_name == "arm_upper_l":
            record["replacement_source"] = True
            record["replaces_source_file"] = REPLACED_OLD_SOURCE
        records.append(record)

    manifest = {
        "format": "female-n-v1-lossless-optimized",
        "version": 3,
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
            "replacement_layer": "arm_upper_l",
            "replacement_source_file": REPLACEMENT_SOURCE,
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
        "- arm_upper_l.webp is rebuilt from source/arm_upper_l_v2.png; the prior source remains as historical material.",
        "- Derivatives use lossless WebP; no rescale, recolor, or lossy compression.",
        "- Every non-empty layer is decoded and compared against its cropped RGBA source before publishing.",
        "- offset.x and offset.y restore each cropped image to the original shared canvas coordinates.",
        "",
        "See manifest.json for dimensions, offsets, hashes, and verification results.",
        "",
    ]
    (OPTIMIZED / "README.md").write_text("\n".join(readme), encoding="utf-8")
    print(json.dumps(manifest["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
