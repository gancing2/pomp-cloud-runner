#!/usr/bin/env python3
"""Build a PINKCEL-importable layered PSD from the approved female_n parts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    source_dir = args.source_dir
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = source_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    canvas = tuple(manifest["canvas"])
    if canvas != (300, 573):
        raise SystemExit(f"Unexpected source canvas: {canvas}")

    parts = {part["id"]: part for part in manifest["formal_parts"]}
    layer_order = manifest["assembly"]["layer_order"]
    if set(parts) != set(layer_order) or len(layer_order) != 7:
        raise SystemExit("Formal part list and approved layer order do not match")

    # PSDImage.new creates a transparent-capable RGB document. Keep the merged
    # preview transparent too; each part remains an independently editable layer.
    psd = PSDImage.new(mode="RGB", size=canvas, color=0, depth=8)
    psd.background_color = None

    layer_map = []
    for index, part_id in enumerate(layer_order):
        part = parts[part_id]
        image_path = source_dir / part["file"]
        if not image_path.is_file():
            raise SystemExit(f"Missing part image: {image_path}")

        image = Image.open(image_path).convert("RGBA")
        expected_size = tuple(part["size"])
        if image.size != expected_size:
            raise SystemExit(
                f"{part_id}: expected {expected_size}, found {image.size}"
            )

        x, y = part["canvas_position"]
        psd.create_pixel_layer(
            image,
            name=part_id,
            top=y,
            left=x,
            opacity=255,
        )
        layer_map.append(
            {
                "index_back_to_front": index,
                "name": part_id,
                "file": part["file"],
                "canvas_position": [x, y],
                "size": list(image.size),
            }
        )

    psd_path = output_dir / "female_n_pinkcel_layers.psd"
    psd.save(psd_path)

    # Re-open the PSD and verify its document size, layer count, order,
    # per-layer dimensions and offsets before publishing the artifact.
    check = PSDImage.open(psd_path)
    if (check.width, check.height) != canvas:
        raise SystemExit("PSD canvas dimensions changed during save")
    if len(check) != len(layer_order):
        raise SystemExit(f"PSD has {len(check)} layers, expected {len(layer_order)}")

    for index, (layer, part_id) in enumerate(zip(check, layer_order, strict=True)):
        part = parts[part_id]
        x, y = part["canvas_position"]
        expected_w, expected_h = part["size"]
        if layer.name != part_id:
            raise SystemExit(
                f"Layer {index} order/name mismatch: {layer.name!r} != {part_id!r}"
            )
        if (layer.left, layer.top) != (x, y):
            raise SystemExit(
                f"{part_id}: PSD offset {(layer.left, layer.top)} != {(x, y)}"
            )
        if (layer.width, layer.height) != (expected_w, expected_h):
            raise SystemExit(
                f"{part_id}: PSD size {(layer.width, layer.height)} "
                f"!= {(expected_w, expected_h)}"
            )

    preview = check.composite()
    if preview is None or preview.size != canvas:
        raise SystemExit("PSD composite preview could not be generated")
    preview.save(output_dir / "female_n_pinkcel_composite_preview.png")

    (output_dir / "layer-map.json").write_text(
        json.dumps(
            {
                "character": "female_n",
                "canvas": list(canvas),
                "layer_order_back_to_front": layer_order,
                "layers": layer_map,
                "source_manifest": "manifest.json",
                "note": "Positions and layer order are copied from the approved manifest.",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    (output_dir / "README.txt").write_text(
        "female_n PINKCEL import package\n"
        "================================\n"
        "Open female_n_pinkcel_layers.psd in PINKCEL.\n"
        "The PSD contains seven separate pixel layers positioned on the original "
        "300 x 573 canvas.\n"
        "The layer order is the approved back-to-front order from manifest.json.\n"
        "The PSD is an import-ready layered source, not a PINKCEL-native .anim.json "
        "project and does not contain a completed PINKCEL rig.\n"
        "Use layer-map.json to inspect each part's original position and size.\n",
        encoding="utf-8",
    )

    print(f"PSD created and reopened successfully: {psd_path}")
    print(f"Validated {len(layer_order)} layers on {canvas[0]}x{canvas[1]} canvas")


if __name__ == "__main__":
    main()
