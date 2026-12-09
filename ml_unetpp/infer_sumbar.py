"""Whole-Province Sumatera Barat 10m LULC Batch Predictor & Seamless Mosaic Builder.

Combines best practices from `esri_kalbar/infer_folder.py` (crash-safe atomic `.part.tif` writes,
resumable tile runs, free-space guard, JSON summary) with `ml_unetpp` (6-band spectral features,
Hann-window overlap blending, optional Flip-TTA, 0.25 Ha MMU sieve, seamless EPSG:32747 10m
whole-province GeoTIFF mosaic + QGIS pyramid overviews + deduplicated Hectare statistics).
"""
from __future__ import annotations

import argparse
import csv
import gc
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import sieve
from rasterio.transform import from_origin
from rasterio.windows import Window
import torch

from config import CLASSES, GDAL_COLORMAP, NUM_CLASSES
from dataset import extract_6band_features
from train_unetpp import build_model, select_device


def hann_2d(size: int) -> np.ndarray:
    w1 = np.hanning(size + 2)[1:-1].astype(np.float32)
    return np.clip(np.outer(w1, w1), 0.05, 1.0)


def percentile_rgb_u8(raw4_ds: np.ndarray) -> np.ndarray:
    """Converts (4, h, w) [B,G,R,NIR] reflectance into crisp (3, h, w) uint8 RGB."""
    valid = (raw4_ds[0] > 0) & (raw4_ds[0] != -32768) & np.isfinite(raw4_ds[0])
    out = np.zeros((3, raw4_ds.shape[1], raw4_ds.shape[2]), dtype=np.uint8)
    if not np.any(valid):
        return out
    # Display stretch consistent across Sumatera Barat Sentinel-2 L2A
    for out_ch, src_ch in enumerate((2, 1, 0)):
        v = np.clip((np.nan_to_num(raw4_ds[src_ch]) - 140.0) / 2150.0, 0.0, 1.0)
        out[out_ch] = (np.power(v, 0.72) * 255.0).astype(np.uint8)
    out[:, ~valid] = 0
    return out


@torch.no_grad()
def predict_tile(
    model,
    raw_full: np.ndarray,
    device: torch.device,
    patch_size: int = 512,
    stride: int = 256,
    batch_size: int = 8,
    tta_hflip: bool = True,
    mmu_pixels: int = 25,
) -> tuple[np.ndarray, float]:
    _, h, w = raw_full.shape
    feat_full, valid_s2 = extract_6band_features(raw_full)
    if not np.any(valid_s2):
        return np.zeros((h, w), dtype=np.uint8), 0.0

    pad_h = max(0, patch_size - h) if h < patch_size else (stride - (h - patch_size) % stride) % stride
    pad_w = max(0, patch_size - w) if w < patch_size else (stride - (w - patch_size) % stride) % stride
    feat_pad = np.pad(feat_full, ((0, 0), (0, pad_h), (0, pad_w)), mode="reflect")
    hp, wp = feat_pad.shape[1], feat_pad.shape[2]

    prob_acc = np.zeros((NUM_CLASSES, hp, wp), dtype=np.float32)
    weight_acc = np.zeros((hp, wp), dtype=np.float32)
    win_w = hann_2d(patch_size)

    coords = [(r, c) for r in range(0, hp - patch_size + 1, stride) for c in range(0, wp - patch_size + 1, stride)]
    for i in range(0, len(coords), batch_size):
        chunk = coords[i : i + batch_size]
        batch = np.stack([feat_pad[:, r : r + patch_size, c : c + patch_size] for r, c in chunk], axis=0)
        xb = torch.from_numpy(batch).to(device)
        p = torch.softmax(model(xb), dim=1)
        if tta_hflip:
            p_flip = torch.flip(torch.softmax(model(torch.flip(xb, dims=[3])), dim=1), dims=[3])
            p = (p + p_flip) * 0.5
        probs = p.cpu().numpy()
        for b_idx, (r, c) in enumerate(chunk):
            prob_acc[:, r : r + patch_size, c : c + patch_size] += probs[b_idx] * win_w[None, :, :]
            weight_acc[r : r + patch_size, c : c + patch_size] += win_w

    prob_norm = prob_acc[:, :h, :w] / np.maximum(weight_acc[:h, :w][None, :, :], 1e-6)
    best_idx = prob_norm.argmax(axis=0).astype(np.uint8)
    mean_conf = float(prob_norm.max(axis=0)[valid_s2].mean() * 100.0)

    kode_mask = np.where(valid_s2, best_idx + 1, 0).astype(np.uint8)
    if mmu_pixels > 1:
        kode_mask = sieve(kode_mask, size=mmu_pixels)
        kode_mask[~valid_s2] = 0

    return kode_mask, round(mean_conf, 2)


def main():
    ap = argparse.ArgumentParser(description="Infer 12-class 10m LULC across all Sumatera Barat 2022 tiles + build seamless mosaic")
    ap.add_argument("--raster-dir", default="backend/data/raster/Sumatera_Barat_2022")
    ap.add_argument("--ckpt", default="ml_unetpp/checkpoints/best_unetpp.pt")
    ap.add_argument("--out-dir", default="ml_unetpp/outputs/sumbar_2022")
    ap.add_argument("--patch-size", type=int, default=512)
    ap.add_argument("--stride", type=int, default=256)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--no-tta", action="store_true")
    ap.add_argument("--mmu-pixels", type=int, default=25)
    ap.add_argument("--min-free-gb", type=float, default=5.0)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    t_start = time.time()
    raster_dir = Path(args.raster_dir)
    out_dir = Path(args.out_dir)
    tiles_out = out_dir / "tiles_lulc"
    tiles_out.mkdir(parents=True, exist_ok=True)

    tifs = sorted(raster_dir.glob("*.tif"))
    if not tifs:
        raise FileNotFoundError(f"No .tif files found in {raster_dir}")

    free_gb = shutil.disk_usage(out_dir).free / (1024 ** 3)
    if free_gb < args.min_free_gb:
        raise RuntimeError(f"Insufficient disk space: {free_gb:.1f} GB < {args.min_free_gb:.1f} GB")

    device = select_device("auto")
    ckpt = torch.load(args.ckpt, map_location=device, weights_only=False)
    model = build_model(ckpt.get("encoder", "resnet34"), pretrained=False).to(device).eval()
    model.load_state_dict(ckpt["state_dict"])

    print(
        f"=== Inferensi Penuh Sumatera Barat 2022 ({len(tifs)} Tile COG 10m) ===\n"
        f"Device={device} | Window={args.patch_size} (stride={args.stride}) | TTA={not args.no_tta} | MMU={args.mmu_pixels * 0.01:.2f} Ha"
    )

    # Determine full province bounding box in EPSG:32747
    bounds_list = []
    crs = None
    for p in tifs:
        with rasterio.open(p) as src:
            crs = src.crs
            bounds_list.append(src.bounds)

    min_x = min(b.left for b in bounds_list)
    max_x = max(b.right for b in bounds_list)
    min_y = min(b.bottom for b in bounds_list)
    max_y = max(b.top for b in bounds_list)
    mos_w = round((max_x - min_x) / 10.0)
    mos_h = round((max_y - min_y) / 10.0)
    mos_transform = from_origin(min_x, max_y, 10.0, 10.0)

    # Downsampled 40m province RGB overview buffers (only ~330 MB RAM total) for fast cartographic map rendering
    ov_scale = 4
    ov_h = (mos_h + ov_scale - 1) // ov_scale
    ov_w = (mos_w + ov_scale - 1) // ov_scale
    s2_rgb_40m = np.zeros((3, ov_h, ov_w), dtype=np.uint8)

    tile_records = []
    for idx, cog_path in enumerate(tifs, 1):
        t0 = time.time()
        out_tif = tiles_out / f"{cog_path.stem}_lulc_12class.tif"
        part_tif = tiles_out / f"{cog_path.stem}_lulc_12class.part.tif"

        with rasterio.open(cog_path) as src:
            raw_full = src.read((1, 2, 3, 4)).astype(np.float32)
            t_bounds = src.bounds
            t_transform = src.transform
            t_crs = src.crs

        # Populate 40m Sentinel-2 RGB province overview
        r_off_ov = round((max_y - t_bounds.top) / 10.0) // ov_scale
        c_off_ov = round((t_bounds.left - min_x) / 10.0) // ov_scale
        rgb_tile_ov = percentile_rgb_u8(raw_full[:, ::ov_scale, ::ov_scale])
        th_ov, tw_ov = rgb_tile_ov.shape[1], rgb_tile_ov.shape[2]
        valid_ov = np.any(rgb_tile_ov > 0, axis=0)
        cur_slice = s2_rgb_40m[:, r_off_ov : r_off_ov + th_ov, c_off_ov : c_off_ov + tw_ov]
        s2_rgb_40m[:, r_off_ov : r_off_ov + th_ov, c_off_ov : c_off_ov + tw_ov] = np.where(valid_ov[None, :, :], rgb_tile_ov, cur_slice)

        if out_tif.exists() and not args.overwrite:
            with rasterio.open(out_tif) as p_src:
                kode_mask = p_src.read(1)
            conf_pct = -1.0
            status = "cached"
        else:
            kode_mask, conf_pct = predict_tile(
                model,
                raw_full,
                device,
                patch_size=args.patch_size,
                stride=args.stride,
                batch_size=args.batch_size,
                tta_hflip=not args.no_tta,
                mmu_pixels=args.mmu_pixels,
            )
            try:
                with rasterio.open(
                    part_tif,
                    "w",
                    driver="GTiff",
                    height=kode_mask.shape[0],
                    width=kode_mask.shape[1],
                    count=1,
                    dtype="uint8",
                    nodata=0,
                    crs=t_crs,
                    transform=t_transform,
                    tiled=True,
                    blockxsize=512,
                    blockysize=512,
                    compress="deflate",
                ) as dst:
                    dst.write(kode_mask, 1)
                    dst.write_colormap(1, GDAL_COLORMAP)
                part_tif.replace(out_tif)
            finally:
                if part_tif.exists():
                    part_tif.unlink()
            status = "predicted"

        valid_px = int((kode_mask > 0).sum())
        dt = time.time() - t0
        tile_records.append({
            "tile": cog_path.name,
            "lulc_tif": str(out_tif),
            "valid_ha": round(valid_px * 0.01, 2),
            "mean_conf_pct": conf_pct,
            "seconds": round(dt, 2),
            "status": status,
        })
        print(f"  [{idx:02d}/{len(tifs)}] {cog_path.name} -> {valid_px * 0.01:8,.1f} Ha | conf={conf_pct:5.1f}% | {dt:4.1f}s ({status})")

        if device.type == "mps" and idx % 8 == 0:
            gc.collect()
            torch.mps.empty_cache()

    # Build Seamless 10m Whole-Province GeoTIFF Mosaic + Deduplicated Area Stats
    mosaic_path = out_dir / "Sumatera_Barat_2022_UNetPP_10m_LULC.tif"
    mosaic_part = out_dir / "Sumatera_Barat_2022_UNetPP_10m_LULC.part.tif"
    print(f"\nBuilding seamless 10m whole-province mosaic ({mos_w} x {mos_h} px) -> {mosaic_path} ...")

    with rasterio.open(
        mosaic_part,
        "w",
        driver="GTiff",
        height=mos_h,
        width=mos_w,
        count=1,
        dtype="uint8",
        nodata=0,
        crs=crs,
        transform=mos_transform,
        tiled=True,
        blockxsize=512,
        blockysize=512,
        compress="deflate",
        BIGTIFF="IF_SAFER",
    ) as mos_dst:
        mos_dst.write_colormap(1, GDAL_COLORMAP)
        for cog_path in tifs:
            tile_lulc = tiles_out / f"{cog_path.stem}_lulc_12class.tif"
            with rasterio.open(tile_lulc) as t_src:
                arr = t_src.read(1)
                tb = t_src.bounds
                col_off = round((tb.left - min_x) / 10.0)
                row_off = round((max_y - tb.top) / 10.0)
                win = Window(col_off, row_off, arr.shape[1], arr.shape[0])
                # Tiles sit on a non-overlapping 4096 px grid, so each window is written once
                mos_dst.write(arr, 1, window=win)

        print("Building internal QGIS pyramid overviews [4, 8, 16, 32]...")
        mos_dst.build_overviews([4, 8, 16, 32], Resampling.mode)
        mos_dst.update_tags(ns="rio_overview", resampling="mode")

    mosaic_part.replace(mosaic_path)

    # Save 40m Sentinel-2 True-Color Overview GeoTIFF + 40m LULC RGB Overview GeoTIFF
    ov_transform = from_origin(min_x, max_y, 10.0 * ov_scale, 10.0 * ov_scale)
    s2_ov_path = out_dir / "Sumatera_Barat_2022_S2_40m_RGB_Overview.tif"
    with rasterio.open(
        s2_ov_path,
        "w",
        driver="GTiff",
        height=ov_h,
        width=ov_w,
        count=3,
        dtype="uint8",
        photometric="RGB",
        crs=crs,
        transform=ov_transform,
        tiled=True,
        blockxsize=512,
        blockysize=512,
        compress="deflate",
    ) as s2_dst:
        s2_dst.write(s2_rgb_40m)

    # Compute exact deduplicated 10m pixel counts across the entire province block-by-block
    px_counts = np.zeros(NUM_CLASSES + 1, dtype=np.int64)
    lulc_rgb_40m = np.zeros((3, ov_h, ov_w), dtype=np.uint8)
    with rasterio.open(mosaic_path) as mos_src:
        for _, win in mos_src.block_windows(1):
            blk = mos_src.read(1, window=win)
            px_counts += np.bincount(blk.ravel(), minlength=NUM_CLASSES + 1)[: NUM_CLASSES + 1]
        mos_40m = mos_src.read(1, out_shape=(ov_h, ov_w), resampling=Resampling.mode)

    for cls in CLASSES:
        sel = mos_40m == cls["kode_pl"]
        for c_i, val in enumerate(cls["rgb"]):
            lulc_rgb_40m[c_i, sel] = val

    lulc_ov_path = out_dir / "Sumatera_Barat_2022_UNetPP_40m_RGB_Overview.tif"
    with rasterio.open(
        lulc_ov_path,
        "w",
        driver="GTiff",
        height=ov_h,
        width=ov_w,
        count=3,
        dtype="uint8",
        photometric="RGB",
        crs=crs,
        transform=ov_transform,
        tiled=True,
        blockxsize=512,
        blockysize=512,
        compress="deflate",
    ) as rgb_dst:
        rgb_dst.write(lulc_rgb_40m)

    total_mapped_px = max(int(px_counts[1:].sum()), 1)
    class_stats = []
    for cls in CLASSES:
        k = cls["kode_pl"]
        px = int(px_counts[k])
        ha = round(px * 0.01, 2)
        km2 = round(ha / 100.0, 2)
        pct = round((px / total_mapped_px) * 100.0, 2)
        class_stats.append({
            "kode_pl": k,
            "name": cls["name"],
            "pixels_10m": px,
            "area_ha": ha,
            "area_km2": km2,
            "share_pct": pct,
        })

    csv_path = out_dir / "sumbar_2022_luas_12kelas.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kode_pl", "name", "pixels_10m", "area_ha", "area_km2", "share_pct"])
        w.writeheader()
        w.writerows(class_stats)

    summary = {
        "province": "Sumatera Barat",
        "year": 2022,
        "crs": str(crs),
        "mosaic_10m_tif": str(mosaic_path),
        "mosaic_size_mb": round(mosaic_path.stat().st_size / 1e6, 2),
        "s2_40m_rgb_tif": str(s2_ov_path),
        "lulc_40m_rgb_tif": str(lulc_ov_path),
        "num_tiles": len(tifs),
        "patch_size": args.patch_size,
        "stride": args.stride,
        "tta_hflip": not args.no_tta,
        "mmu_ha": round(args.mmu_pixels * 0.01, 2),
        "total_mapped_ha": round(total_mapped_px * 0.01, 2),
        "total_mapped_km2": round(total_mapped_px * 0.0001, 2),
        "mean_confidence_pct": round(float(np.mean([r["mean_conf_pct"] for r in tile_records if r["mean_conf_pct"] > 0])), 2),
        "class_stats": class_stats,
        "tiles": tile_records,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_sec": round(time.time() - t_start, 1),
    }
    (out_dir / "inference_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== SELESAI PEMETAAN SELURUH PROVINSI SUMATERA BARAT 2022 ({summary['elapsed_sec']}s) ===")
    print(f"Total Luas Terpetakan: {summary['total_mapped_ha']:,.2f} Ha ({summary['total_mapped_km2']:,.2f} km²)")
    for cs in sorted(class_stats, key=lambda x: x["area_ha"], reverse=True):
        print(f"  [{cs['kode_pl']:2d}] {cs['name']:<26} {cs['area_ha']:12,.2f} Ha ({cs['share_pct']:5.2f}%)")
    print(f"Mosaic 10m: {mosaic_path} ({summary['mosaic_size_mb']} MB)")


if __name__ == "__main__":
    main()
