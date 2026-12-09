"""Comprehensive spatial test-set evaluation & inference-mode ablation for GeoStevia UNet++.

Combines the best practices from `esri_kalbar` (full-tile confusion matrix, center-crop core window,
Macro-F1 / Weighted-F1 / Precision / Recall ranking) with `ml_unetpp` (6-band spectral input,
Hann-window softmax blending, Test-Time Flip Augmentation, and 0.25 Ha MMU sieve filtering).
"""
from __future__ import annotations

import csv
import json
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import sieve
import torch

from config import CLASSES, IGNORE_INDEX, NUM_CLASSES
from dataset import extract_6band_features
from train_unetpp import build_model, select_device


def hann_2d(size: int) -> np.ndarray:
    w1 = np.hanning(size + 2)[1:-1].astype(np.float32)
    return np.clip(np.outer(w1, w1), 0.05, 1.0)


def accumulate_cm(cm: np.ndarray, pred_kode: np.ndarray, gt_kode: np.ndarray, valid_s2: np.ndarray):
    labeled = valid_s2 & (gt_kode >= 1) & (gt_kode <= NUM_CLASSES) & (pred_kode >= 1) & (pred_kode <= NUM_CLASSES)
    if not np.any(labeled):
        return
    t = (gt_kode[labeled].astype(np.int64) - 1).ravel()
    p = (pred_kode[labeled].astype(np.int64) - 1).ravel()
    cm += np.bincount(t * NUM_CLASSES + p, minlength=NUM_CLASSES ** 2).reshape(NUM_CLASSES, NUM_CLASSES)


def compute_detailed_metrics(cm: np.ndarray) -> dict:
    cm_f = cm.astype(np.float64)
    tp = np.diag(cm_f)
    fp = cm_f.sum(axis=0) - tp
    fn = cm_f.sum(axis=1) - tp
    support = cm_f.sum(axis=1)
    pred_tot = cm_f.sum(axis=0)
    total = max(float(cm_f.sum()), 1.0)

    present = support > 0
    precision = np.where(present, tp / np.maximum(tp + fp, 1.0), np.nan)
    recall = np.where(present, tp / np.maximum(tp + fn, 1.0), np.nan)
    f1 = np.where(present, 2.0 * tp / np.maximum(2.0 * tp + fp + fn, 1.0), np.nan)
    iou = np.where(present, tp / np.maximum(tp + fp + fn, 1.0), np.nan)

    oa = float(tp.sum() / total)
    pe = float(np.sum(support * pred_tot) / (total * total))
    kappa = float((oa - pe) / max(1.0 - pe, 1e-9))

    weights = support[present] / total
    weighted_f1 = float(np.nansum(weights * f1[present])) if np.any(present) else 0.0
    fwiou = float(np.nansum(weights * iou[present])) if np.any(present) else 0.0

    # Macro metrics across all present classes vs substantive classes (>= 10 Ha = 1,000 px in test)
    substantive = support >= 1000
    macro_f1_all = float(np.nanmean(f1[present])) if np.any(present) else 0.0
    miou_all = float(np.nanmean(iou[present])) if np.any(present) else 0.0
    macro_f1_major = float(np.nanmean(f1[substantive])) if np.any(substantive) else macro_f1_all
    miou_major = float(np.nanmean(iou[substantive])) if np.any(substantive) else miou_all
    macro_prec_major = float(np.nanmean(precision[substantive])) if np.any(substantive) else 0.0
    macro_rec_major = float(np.nanmean(recall[substantive])) if np.any(substantive) else 0.0

    per_class = []
    for i, cls in enumerate(CLASSES):
        per_class.append({
            "kode_pl": cls["kode_pl"],
            "name": cls["name"],
            "support_px": int(support[i]),
            "support_ha": round(float(support[i]) * 0.01, 2),
            "precision": round(float(precision[i]) * 100, 2) if not np.isnan(precision[i]) else None,
            "recall": round(float(recall[i]) * 100, 2) if not np.isnan(recall[i]) else None,
            "f1": round(float(f1[i]) * 100, 2) if not np.isnan(f1[i]) else None,
            "iou": round(float(iou[i]) * 100, 2) if not np.isnan(iou[i]) else None,
        })

    # Row-normalized confusion matrix (% of actual class)
    row_norm = np.zeros_like(cm_f)
    for i in range(NUM_CLASSES):
        if support[i] > 0:
            row_norm[i] = (cm_f[i] / support[i]) * 100.0

    return {
        "oa": round(oa * 100, 2),
        "kappa": round(kappa * 100, 2),
        "weighted_f1": round(weighted_f1 * 100, 2),
        "fwiou": round(fwiou * 100, 2),
        "macro_f1_all": round(macro_f1_all * 100, 2),
        "miou_all": round(miou_all * 100, 2),
        "macro_f1_major": round(macro_f1_major * 100, 2),
        "miou_major": round(miou_major * 100, 2),
        "macro_precision_major": round(macro_prec_major * 100, 2),
        "macro_recall_major": round(macro_rec_major * 100, 2),
        "total_eval_px": int(total),
        "total_eval_ha": round(total * 0.01, 2),
        "per_class": per_class,
        "cm_counts": cm.tolist(),
        "cm_row_pct": np.round(row_norm, 2).tolist(),
    }


@torch.no_grad()
def infer_variants_on_tile(model, feat_full: np.ndarray, valid_s2: np.ndarray, device: torch.device):
    """Computes multiple inference variants on one 4096x4096 tile for fair ablation."""
    _, h, w = feat_full.shape
    out = {}

    # 1) Non-overlapping 256x256 grid (baseline patch inference)
    ps = 256
    coords_256_no = [(r, c) for r in range(0, h, ps) for c in range(0, w, ps)]
    pred_256_no = np.zeros((h, w), dtype=np.uint8)
    for i in range(0, len(coords_256_no), 32):
        chunk = coords_256_no[i : i + 32]
        batch = np.stack([feat_full[:, r : r + ps, c : c + ps] for r, c in chunk], axis=0)
        p = model(torch.from_numpy(batch).to(device)).argmax(dim=1).cpu().numpy().astype(np.uint8) + 1
        for b_i, (r, c) in enumerate(chunk):
            pred_256_no[r : r + ps, c : c + ps] = p[b_i]
    pred_256_no[~valid_s2] = 0
    out["1_patch256_non_overlap"] = pred_256_no

    # 2) 256x256 Hann-Window 50% Overlap + Flip TTA + MMU 0.25 Ha
    stride256 = 128
    win256 = hann_2d(256)
    prob256_single = np.zeros((NUM_CLASSES, h, w), dtype=np.float32)
    prob256_tta = np.zeros((NUM_CLASSES, h, w), dtype=np.float32)
    wacc256 = np.zeros((h, w), dtype=np.float32)
    coords_256_ov = [(r, c) for r in range(0, h - 256 + 1, stride256) for c in range(0, w - 256 + 1, stride256)]
    for i in range(0, len(coords_256_ov), 32):
        chunk = coords_256_ov[i : i + 32]
        batch = np.stack([feat_full[:, r : r + 256, c : c + 256] for r, c in chunk], axis=0)
        xb = torch.from_numpy(batch).to(device)
        p1 = torch.softmax(model(xb), dim=1)
        p2 = torch.flip(torch.softmax(model(torch.flip(xb, dims=[3])), dim=1), dims=[3])
        p1_np = p1.cpu().numpy()
        ptta_np = ((p1 + p2) * 0.5).cpu().numpy()
        for b_i, (r, c) in enumerate(chunk):
            prob256_single[:, r : r + 256, c : c + 256] += p1_np[b_i] * win256[None, :, :]
            prob256_tta[:, r : r + 256, c : c + 256] += ptta_np[b_i] * win256[None, :, :]
            wacc256[r : r + 256, c : c + 256] += win256

    k256_hann = np.where(valid_s2, prob256_single.argmax(axis=0).astype(np.uint8) + 1, 0)
    out["2_patch256_hann_overlap"] = k256_hann

    k256_tta = np.where(valid_s2, prob256_tta.argmax(axis=0).astype(np.uint8) + 1, 0)
    k256_tta_mmu = sieve(k256_tta.copy(), size=25)
    k256_tta_mmu[~valid_s2] = 0
    out["3_patch256_hann_tta_mmu"] = k256_tta_mmu

    # 3) esri_kalbar Center-Crop 512x512 (overlap=32 -> core=448)
    ps512, ov = 512, 32
    core = ps512 - 2 * ov
    feat_pad = np.pad(feat_full, ((0, 0), (ov, ov + core), (ov, ov + core)), mode="reflect")
    pred_512_core = np.zeros((h, w), dtype=np.uint8)
    coords_core = [(r, c) for r in range(0, h, core) for c in range(0, w, core)]
    for i in range(0, len(coords_core), 8):
        chunk = coords_core[i : i + 8]
        batch = np.stack([feat_pad[:, r : r + ps512, c : c + ps512] for r, c in chunk], axis=0)
        p = model(torch.from_numpy(batch).to(device)).argmax(dim=1).cpu().numpy().astype(np.uint8) + 1
        for b_i, (r, c) in enumerate(chunk):
            ch = min(core, h - r)
            cw = min(core, w - c)
            pred_512_core[r : r + ch, c : c + cw] = p[b_i, ov : ov + ch, ov : ov + cw]
    pred_512_core[~valid_s2] = 0
    out["4_patch512_center_crop_esri"] = pred_512_core

    # 4) Hybrid 512x512 Hann-Blend (stride=256) + Flip TTA + MMU 0.25 Ha
    stride512 = 256
    win512 = hann_2d(512)
    prob512_tta = np.zeros((NUM_CLASSES, h, w), dtype=np.float32)
    coords_512 = [(r, c) for r in range(0, h - 512 + 1, stride512) for c in range(0, w - 512 + 1, stride512)]
    for i in range(0, len(coords_512), 8):
        chunk = coords_512[i : i + 8]
        batch = np.stack([feat_full[:, r : r + 512, c : c + 512] for r, c in chunk], axis=0)
        xb = torch.from_numpy(batch).to(device)
        p1 = torch.softmax(model(xb), dim=1)
        p2 = torch.flip(torch.softmax(model(torch.flip(xb, dims=[3])), dim=1), dims=[3])
        ptta_np = ((p1 + p2) * 0.5).cpu().numpy()
        for b_i, (r, c) in enumerate(chunk):
            prob512_tta[:, r : r + 512, c : c + 512] += ptta_np[b_i] * win512[None, :, :]

    k512_tta = np.where(valid_s2, prob512_tta.argmax(axis=0).astype(np.uint8) + 1, 0)
    k512_tta_mmu = sieve(k512_tta.copy(), size=25)
    k512_tta_mmu[~valid_s2] = 0
    out["5_patch512_hann_tta_mmu"] = k512_tta_mmu

    # 5) Multi-Scale Ensemble (256x256 + 512x512 Hann + TTA + MMU 0.25 Ha)
    prob_ms = 0.5 * (prob256_tta / np.maximum(wacc256[None, :, :], 1e-6)) + 0.5 * (
        prob512_tta / np.maximum(prob512_tta.sum(axis=0, keepdims=True), 1e-6)
    )
    kms = np.where(valid_s2, prob_ms.argmax(axis=0).astype(np.uint8) + 1, 0)
    kms_mmu = sieve(kms.copy(), size=25)
    kms_mmu[~valid_s2] = 0
    out["6_multiscale_256_512_tta_mmu"] = kms_mmu

    return out


def main():
    t0 = time.time()
    manifest = json.loads(Path("ml_unetpp/data/patch_manifest.json").read_text())
    out_dir = Path("ml_unetpp/outputs")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Collect unique held-out Test grids (12 full 4096x4096 tiles)
    test_tiles = {}
    for it in manifest["patches"]["test"]:
        test_tiles[it["grid_code"]] = (it["cog"], it["mask"])
    print(f"Evaluating 6 inference configurations across {len(test_tiles)} held-out Test grids (4096x4096 px)...")

    device = select_device("auto")
    ckpt = torch.load("ml_unetpp/checkpoints/best_unetpp.pt", map_location=device, weights_only=False)
    model = build_model(ckpt.get("encoder", "resnet34"), pretrained=False).to(device).eval()
    model.load_state_dict(ckpt["state_dict"])

    variant_labels = {
        "1_patch256_non_overlap": "UNet++ ResNet34+scSE · Grid 256 (Tanpa Overlap)",
        "2_patch256_hann_overlap": "UNet++ ResNet34+scSE · Hann Overlap 256 (Stride 128)",
        "3_patch256_hann_tta_mmu": "UNet++ ResNet34+scSE · Hann 256 + Flip-TTA + MMU 0,25 Ha",
        "4_patch512_center_crop_esri": "UNet++ ResNet34+scSE · Center-Crop 512 (Metode esri_kalbar)",
        "5_patch512_hann_tta_mmu": "UNet++ ResNet34+scSE · Hann 512 + Flip-TTA + MMU 0,25 Ha",
        "6_multiscale_256_512_tta_mmu": "UNet++ ResNet34+scSE · Multi-Scale (256+512) + TTA + MMU",
    }
    cms = {k: np.zeros((NUM_CLASSES, NUM_CLASSES), dtype=np.int64) for k in variant_labels}

    for idx, (gcode, (cog_p, msk_p)) in enumerate(sorted(test_tiles.items()), 1):
        ts = time.time()
        with rasterio.open(cog_p) as c_src, rasterio.open(msk_p) as m_src:
            raw = c_src.read((1, 2, 3, 4)).astype(np.float32)
            gt = m_src.read(1)
        feat, valid_s2 = extract_6band_features(raw)
        preds = infer_variants_on_tile(model, feat, valid_s2, device)
        for k, pred_m in preds.items():
            accumulate_cm(cms[k], pred_m, gt, valid_s2)
        print(f"  [{idx:2d}/{len(test_tiles)}] {gcode:<18} evaluated in {time.time() - ts:.1f}s")

    results = {}
    ranking = []
    for k, label in variant_labels.items():
        res = compute_detailed_metrics(cms[k])
        res["label"] = label
        results[k] = res
        ranking.append((k, label, res["macro_f1_major"], res["macro_f1_all"], res["weighted_f1"], res["oa"], res["fwiou"], res["kappa"]))

    ranking.sort(key=lambda r: (r[2], r[4], r[5]), reverse=True)
    best_key = ranking[0][0]
    best_res = results[best_key]

    print("\n=== PERBANDINGAN EKSPERIMEN INFERENSI (12 FULL TEST GRIDS) ===")
    for rank_i, (k, lbl, mf1_m, mf1_a, wf1, oa, fwiou, kap) in enumerate(ranking, 1):
        print(f"#{rank_i} {lbl:<58} | OA={oa:5.2f}% | Weighted-F1={wf1:5.2f}% | Macro-F1(9Kls)={mf1_m:5.2f}% | Kappa={kap:5.2f}%")

    print(f"\n=== METRIK PER KELAS MODEL TERBAIK ({best_res['label']}) ===")
    for pc in best_res["per_class"]:
        if pc["support_px"] > 0:
            print(
                f"  [{pc['kode_pl']:2d}] {pc['name']:<26} "
                f"Prec={pc['precision']:5.2f}% | Rec={pc['recall']:5.2f}% | "
                f"F1={pc['f1']:5.2f}% | IoU={pc['iou']:5.2f}% | Luas={pc['support_ha']:9,.1f} Ha"
            )

    summary_payload = {
        "best_variant": best_key,
        "best_metrics": best_res,
        "all_variants": results,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    (out_dir / "full_test_evaluation.json").write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    with open(out_dir / "experiment_ablation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rank", "key", "label", "oa_pct", "weighted_f1_pct", "macro_f1_major_pct", "macro_f1_all_pct", "fwiou_pct", "kappa_pct"])
        for rank_i, row in enumerate(ranking, 1):
            w.writerow([rank_i, row[0], row[1], row[5], row[4], row[2], row[3], row[6], row[7]])

    with open(out_dir / "per_class_accuracy.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kode_pl", "name", "support_px", "support_ha", "precision", "recall", "f1", "iou"])
        w.writeheader()
        w.writerows(best_res["per_class"])

    print(f"\nSaved evaluation artifacts in {out_dir} ({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
