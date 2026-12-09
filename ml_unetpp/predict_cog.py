"""Sliding-window 10m COG predictor for GeoStevia UNet++ (outputs GeoTIFF + Confidence + optional Shapefile/GPKG).

Uses Hann-window weighted overlap-tile blending so tile boundaries are completely seamless across 4096x4096 COGs.
"""
import argparse
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.features import shapes as rio_shapes, sieve
from shapely.geometry import shape
import torch

from config import CLASSES, GDAL_COLORMAP, IDX_TO_RGB, NUM_CLASSES
from dataset import extract_6band_features
from train_unetpp import build_model, select_device


def hann_2d(size: int) -> np.ndarray:
    w1 = np.hanning(size + 2)[1:-1].astype(np.float32)
    w2 = np.outer(w1, w1)
    return np.clip(w2, 0.05, 1.0)


def predict_full_cog(model, cog_path: Path, device: torch.device, patch_size: int = 256, stride: int = 128, batch_size: int = 16):
    with rasterio.open(cog_path) as src:
        raw_full = src.read((1, 2, 3, 4)).astype(np.float32)
        profile = src.profile.copy()
        transform = src.transform
        crs = src.crs

    _, h, w = raw_full.shape
    feat_full, valid_s2 = extract_6band_features(raw_full)

    # Pad bottom/right if needed so every pixel is covered
    pad_h = max(0, patch_size - h) if h < patch_size else (stride - (h - patch_size) % stride) % stride
    pad_w = max(0, patch_size - w) if w < patch_size else (stride - (w - patch_size) % stride) % stride
    feat_pad = np.pad(feat_full, ((0, 0), (0, pad_h), (0, pad_w)), mode="reflect")
    hp, wp = feat_pad.shape[1], feat_pad.shape[2]

    prob_acc = np.zeros((NUM_CLASSES, hp, wp), dtype=np.float32)
    weight_acc = np.zeros((hp, wp), dtype=np.float32)
    win_w = hann_2d(patch_size)

    coords = [(r, c) for r in range(0, hp - patch_size + 1, stride) for c in range(0, wp - patch_size + 1, stride)]
    model.eval()
    with torch.no_grad():
        for i in range(0, len(coords), batch_size):
            chunk = coords[i:i + batch_size]
            batch = np.stack([feat_pad[:, r:r + patch_size, c:c + patch_size] for r, c in chunk], axis=0)
            probs = torch.softmax(model(torch.from_numpy(batch).to(device)), dim=1).cpu().numpy()
            for b_idx, (r, c) in enumerate(chunk):
                prob_acc[:, r:r + patch_size, c:c + patch_size] += probs[b_idx] * win_w[None, :, :]
                weight_acc[r:r + patch_size, c:c + patch_size] += win_w

    prob_acc = prob_acc[:, :h, :w] / np.maximum(weight_acc[:h, :w][None, :, :], 1e-6)
    best_idx = prob_acc.argmax(axis=0).astype(np.uint8)
    best_conf = (prob_acc.max(axis=0) * 100.0).round().astype(np.uint8)

    # Convert 0..11 -> GeoStevia KODE_PL 1..12; invalid S2 pixels -> 0
    kode_mask = np.where(valid_s2, best_idx + 1, 0).astype(np.uint8)
    best_conf[~valid_s2] = 0
    return raw_full, kode_mask, best_conf, crs, transform


def main():
    ap = argparse.ArgumentParser(description="Predict 10m Land Cover GeoTIFF & Vector polygons from a Sentinel-2 COG")
    ap.add_argument("cog", help="Path to 4-band Sentinel-2 10m COG (.tif)")
    ap.add_argument("--ckpt", default="ml_unetpp/checkpoints/best_unetpp.pt")
    ap.add_argument("--out-dir", default="ml_unetpp/outputs/predictions")
    ap.add_argument("--stride", type=int, default=128)
    ap.add_argument("--mmu-pixels", type=int, default=25, help="Minimum Mapping Unit in 10m pixels (25 px = 0.25 ha)")
    ap.add_argument("--vectorize", action="store_true", help="Also export vectorized GeoPackage (.gpkg)")
    ap.add_argument("--gt-mask", default="", help="Optional groundtruth 10m mask (.tif) for side-by-side visual QA")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cog_path = Path(args.cog)
    device = select_device("auto")

    ckpt = torch.load(args.ckpt, map_location=device, weights_only=False)
    model = build_model(encoder=ckpt.get("encoder", "resnet34"), pretrained=False).to(device)
    model.load_state_dict(ckpt["state_dict"])

    raw_full, kode_mask, conf_mask, crs, transform = predict_full_cog(
        model, cog_path, device, patch_size=ckpt.get("patch_size", 256), stride=args.stride
    )

    if args.mmu_pixels > 1:
        valid = kode_mask > 0
        kode_mask = sieve(kode_mask, size=args.mmu_pixels)
        kode_mask[~valid] = 0

    stem = cog_path.stem
    pred_tif = out_dir / f"{stem}_unetpp_12class.tif"
    conf_tif = out_dir / f"{stem}_unetpp_confidence.tif"

    with rasterio.open(
        pred_tif, "w", driver="GTiff", height=kode_mask.shape[0], width=kode_mask.shape[1],
        count=1, dtype="uint8", crs=crs, transform=transform, compress="lzw", tiled=True, blockxsize=256, blockysize=256,
    ) as dst:
        dst.write(kode_mask, 1)
        dst.write_colormap(1, GDAL_COLORMAP)

    with rasterio.open(
        conf_tif, "w", driver="GTiff", height=conf_mask.shape[0], width=conf_mask.shape[1],
        count=1, dtype="uint8", crs=crs, transform=transform, compress="lzw", tiled=True, blockxsize=256, blockysize=256,
    ) as dst:
        dst.write(conf_mask, 1)

    # Save visual preview PNG
    def to_rgb(arr4):
        def s(ch):
            v = np.clip((np.nan_to_num(ch) - 150.0) / 2200.0, 0, 1)
            return (np.power(v, 0.70) * 255.0).astype(np.uint8)
        return np.dstack([s(arr4[2]), s(arr4[1]), s(arr4[0])])

    def mask_to_rgb(m):
        vis = np.zeros((*m.shape, 3), dtype=np.uint8)
        for c in CLASSES:
            vis[m == c["kode_pl"]] = c["rgb"]
        return vis

    ncols = 3 if (args.gt_mask and Path(args.gt_mask).exists()) else 2
    fig, axes = plt.subplots(1, ncols, figsize=(4.5 * ncols, 4.8), dpi=220)
    axes[0].imshow(to_rgb(raw_full[::4, ::4] if raw_full.ndim == 2 else raw_full[:, ::4, ::4]))
    axes[0].set_title(f"Sentinel-2 RGB · {stem[:28]}", fontsize=9.8, fontweight="bold", pad=8)
    if ncols == 3:
        with rasterio.open(args.gt_mask) as gsrc:
            gt_m = gsrc.read(1)[::4, ::4]
        axes[1].imshow(mask_to_rgb(gt_m), interpolation="nearest")
        axes[1].set_title("Groundtruth GeoStevia (10m)", fontsize=9.8, fontweight="bold", pad=8)
        axes[2].imshow(mask_to_rgb(kode_mask[::4, ::4]), interpolation="nearest")
        axes[2].set_title(f"Prediksi UNet++ (Conf {conf_mask[kode_mask>0].mean():.1f}%)", fontsize=9.8, fontweight="bold", pad=8)
    else:
        axes[1].imshow(mask_to_rgb(kode_mask[::4, ::4]), interpolation="nearest")
        axes[1].set_title(f"Prediksi UNet++ (Conf {conf_mask[kode_mask>0].mean():.1f}%)", fontsize=9.8, fontweight="bold", pad=8)
    for ax in axes:
        ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    preview_png = out_dir / f"{stem}_preview.png"
    fig.savefig(preview_png, dpi=220, bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)

    print("Saved 10m GeoTIFF prediction:", pred_tif)
    print("Saved confidence raster:     ", conf_tif)
    print("Saved visual QA preview:     ", preview_png)

    if args.vectorize:
        kode_names = {c["kode_pl"]: c["name"] for c in CLASSES}
        recs, geoms = [], []
        for geom_dict, val in rio_shapes(kode_mask, mask=(kode_mask > 0), transform=transform):
            k = int(val)
            g = shape(geom_dict)
            recs.append({"KODE_PL": k, "NAMA_PL": kode_names.get(k, f"Kelas {k}"), "LUAS_HA": round(g.area / 10000.0, 4)})
            geoms.append(g)
        gdf = gpd.GeoDataFrame(recs, geometry=geoms, crs=crs).to_crs("EPSG:4326")
        gpkg_path = out_dir / f"{stem}_unetpp_polygons.gpkg"
        gdf.to_file(gpkg_path, driver="GPKG")
        print(f"Saved vectorized GPKG ({len(gdf)} polygons >= {args.mmu_pixels * 0.01:.2f} ha): {gpkg_path}")


if __name__ == "__main__":
    main()
