"""Builds 10m GeoTIFF masks from the 73 APPROVED GeoStevia grids and indexes leak-free Train/Val/Test patches.

Key GeoAI guarantees:
1. Splits by *spatial cell* (`SB_GRID_001`..`SB_GRID_056`), NOT by row — so 2022 and 2025 of the same location
   always stay in the same split (zero spatial leakage between Train, Val, and Test).
2. Rasterizes polygons in descending `area_sqm` order so fine features (rivers, roads, settlements, ponds)
   burn cleanly on top of large surrounding forest/plantation polygons.
3. Pre-computes per-patch class pixel counts and minority-class sampling weights for `WeightedRandomSampler`.
"""
import argparse
import collections
import gzip
import json
import math
import os
from pathlib import Path

import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.features import rasterize
from rasterio.windows import Window
from shapely.geometry import shape
from shapely.ops import transform as shp_transform
from shapely.validation import make_valid

from config import CLASSES, GDAL_COLORMAP, NUM_CLASSES


def base_cell_code(grid_code: str) -> str:
    parts = grid_code.rsplit("_", 1)
    return parts[0] if len(parts) == 2 and parts[1].isdigit() else grid_code


def assign_spatial_splits(grids, seed=42):
    """Deterministic 70% train / 15% val / 15% test split grouped by physical base cell."""
    cells = sorted({base_cell_code(g["grid_code"]) for g in grids})
    rng = np.random.RandomState(seed)
    perm = rng.permutation(len(cells))
    n = len(cells)
    n_train = int(round(n * 0.70))
    n_val = max(1, int(round(n * 0.15)))
    cell_split = {}
    for rank, idx in enumerate(perm):
        c = cells[idx]
        if rank < n_train:
            cell_split[c] = "train"
        elif rank < n_train + n_val:
            cell_split[c] = "val"
        else:
            cell_split[c] = "test"
    return cell_split


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", default="ml_unetpp/data/approved_73_20261201.jsonl.gz")
    ap.add_argument("--raster-base", default="backend/data/raster")
    ap.add_argument("--out-dir", default="ml_unetpp/data")
    ap.add_argument("--patch-size", type=int, default=256)
    ap.add_argument("--train-stride", type=int, default=256)
    ap.add_argument("--eval-stride", type=int, default=256)
    ap.add_argument("--min-valid-frac", type=float, default=0.35)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    masks_dir = out_dir / "masks_10m"
    masks_dir.mkdir(parents=True, exist_ok=True)

    anns_by_grid = collections.defaultdict(list)
    with gzip.open(args.dump, "rt", encoding="utf-8") as f:
        head = json.loads(f.readline())
        grids = head["grids"]
        for line in f:
            if line.strip():
                r = json.loads(line)
                anns_by_grid[r["gid"]].append(r)

    cell_split = assign_spatial_splits(grids, seed=42)
    ps = args.patch_size
    class_pixel_totals = np.zeros(NUM_CLASSES, dtype=np.int64)
    patches = {"train": [], "val": [], "test": []}
    grid_records = []

    print(f"Preparing 10m GeoTIFF masks & patch index for {len(grids)} APPROVED grids ({len(cell_split)} unique spatial cells)...")

    for g in grids:
        yr = g["year"]
        code = g["grid_code"]
        split = cell_split[base_cell_code(code)]
        cog_path = Path(args.raster_base) / f"Sumatera_Barat_{yr}" / f"sentinel2_sumbar_{yr}_10m-{g['tile_key']}.tif"
        if not cog_path.exists():
            print(f"  [SKIP] Missing COG: {cog_path}")
            continue

        anns = sorted(anns_by_grid.get(g["id"], []), key=lambda x: float(x.get("area_sqm") or 0.0), reverse=True)
        wgs_shapes = []
        for r in anns:
            cid = int(r["cid"])
            if not (1 <= cid <= 12):
                continue
            try:
                geom = shape(json.loads(r["geom"]))
                if not geom.is_valid:
                    geom = make_valid(geom)
                if not geom.is_empty:
                    wgs_shapes.append((geom, cid))
            except Exception:
                continue

        mask_path = masks_dir / f"mask_{code}_10m.tif"
        with rasterio.open(cog_path) as src:
            to_utm = Transformer.from_crs("EPSG:4326", str(src.crs), always_xy=True)
            utm_shapes = [(shp_transform(to_utm.transform, gm), cid) for gm, cid in wgs_shapes]
            if utm_shapes:
                mask_10m = rasterize(
                    shapes=utm_shapes,
                    out_shape=(src.height, src.width),
                    transform=src.transform,
                    fill=0,
                    dtype=np.uint8,
                )
            else:
                mask_10m = np.zeros((src.height, src.width), dtype=np.uint8)

            # Read Band 1 once to mask out Sentinel-2 nodata / ocean border
            b1 = src.read(1)
            nodata = src.nodata if src.nodata is not None else -32768
            s2_valid = np.isfinite(b1) & (b1 != nodata) & (b1 > 0)
            mask_10m[~s2_valid] = 0

            with rasterio.open(
                mask_path, "w", driver="GTiff",
                height=src.height, width=src.width, count=1, dtype="uint8",
                crs=src.crs, transform=src.transform,
                compress="lzw", tiled=True, blockxsize=256, blockysize=256,
            ) as dst:
                dst.write(mask_10m, 1)
                dst.write_colormap(1, GDAL_COLORMAP)

            stride = args.train_stride if split == "train" else args.eval_stride
            grid_patch_cnt = 0
            for row in range(0, src.height - ps + 1, stride):
                for col in range(0, src.width - ps + 1, stride):
                    sub = mask_10m[row:row + ps, col:col + ps]
                    labeled = (sub >= 1) & (sub <= 12)
                    frac = float(np.mean(labeled))
                    if frac < args.min_valid_frac:
                        continue
                    uniq, cnts = np.unique(sub[labeled] - 1, return_counts=True)
                    cls_hist = {int(u): int(c) for u, c in zip(uniq, cnts)}
                    if split == "train":
                        for u, c in cls_hist.items():
                            class_pixel_totals[u] += c
                    patches[split].append({
                        "cog": str(cog_path),
                        "mask": str(mask_path),
                        "grid_code": code,
                        "year": yr,
                        "row": row,
                        "col": col,
                        "valid_frac": round(frac, 3),
                        "classes": list(cls_hist.keys()),
                    })
                    grid_patch_cnt += 1

        grid_records.append({
            "grid_code": code, "year": yr, "split": split,
            "polygons": len(wgs_shapes), "patches": grid_patch_cnt,
            "cog": str(cog_path), "mask": str(mask_path),
        })

    # Compute inverse-log class weights & per-patch sampling weights for minority classes
    total_train_px = max(int(class_pixel_totals.sum()), 1)
    freqs = class_pixel_totals / total_train_px
    raw_weights = 1.0 / np.log(1.03 + np.clip(freqs, 1e-7, 1.0))
    # Normalize so median weight ~ 1.0 and clip extremes for stable MPS gradients
    norm_weights = np.clip(raw_weights / np.median(raw_weights), 0.5, 4.5)
    # Zero weight only if a class has literally 0 pixels in train
    norm_weights = np.where(class_pixel_totals > 0, norm_weights, 0.0)

    for p in patches["train"]:
        # Boost patches containing rarer classes (sqrt of max class weight present)
        max_w = max((float(norm_weights[c]) for c in p["classes"]), default=1.0)
        p["sample_weight"] = round(float(math.sqrt(max_w)), 4)

    manifest = {
        "patch_size": ps,
        "splits_grid_counts": {sp: sum(1 for g in grid_records if g["split"] == sp) for sp in ("train", "val", "test")},
        "splits_patch_counts": {sp: len(patches[sp]) for sp in ("train", "val", "test")},
        "train_class_pixels": {CLASSES[i]["name"]: int(class_pixel_totals[i]) for i in range(NUM_CLASSES)},
        "class_weights": [round(float(w), 4) for w in norm_weights],
        "grids": grid_records,
        "patches": patches,
    }
    manifest_path = out_dir / "patch_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== DATASET MANIFEST READY ===")
    print("Grids per split:  ", manifest["splits_grid_counts"])
    print("Patches per split:", manifest["splits_patch_counts"])
    print("Class pixel counts & loss weights (Train):")
    for i, c in enumerate(CLASSES):
        print(f"  [{c['kode_pl']:2d} -> idx {i:2d}] {c['name']:<26} {class_pixel_totals[i]:>11,d} px | weight={norm_weights[i]:.2f}")
    print("Saved:", manifest_path)


if __name__ == "__main__":
    main()
