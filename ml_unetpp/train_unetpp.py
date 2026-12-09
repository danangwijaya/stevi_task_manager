"""Trains 6-band Sentinel-2 UNet++ (UnetPlusPlus + scSE attention) on Apple Silicon MPS / CUDA / CPU."""
import argparse
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import segmentation_models_pytorch as smp
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler
from tqdm import tqdm

from config import CLASSES, IN_CHANNELS, NUM_CLASSES
from dataset import GeoSteviaUNetPPDataset
from losses import HybridDiceFocalLoss, SegmentationMeter


def select_device(requested: str = "auto") -> torch.device:
    if requested != "auto":
        return torch.device(requested)
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def build_model(encoder: str = "resnet34", pretrained: bool = True) -> torch.nn.Module:
    return smp.UnetPlusPlus(
        encoder_name=encoder,
        encoder_weights="imagenet" if pretrained else None,
        in_channels=IN_CHANNELS,
        classes=NUM_CLASSES,
        decoder_attention_type="scse",
    )


def save_curves(history: list[dict], out_path: Path):
    epochs = [h["epoch"] for h in history]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=200)
    ax1.plot(epochs, [h["train_loss"] for h in history], marker="o", label="Train Loss", color="#237769")
    ax1.plot(epochs, [h["val_loss"] for h in history], marker="s", label="Val Loss", color="#E97132")
    ax1.set_title("UNet++ Hybrid Dice+Focal Loss")
    ax1.set_xlabel("Epoch")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend()

    ax2.plot(epochs, [h["val_miou"] for h in history], marker="o", label="Val mIoU (%)", color="#237769")
    ax2.plot(epochs, [h["val_macro_f1"] for h in history], marker="s", label="Val Macro F1 (%)", color="#156082")
    ax2.plot(epochs, [h["val_oa"] for h in history], marker="^", label="Val Pixel Acc (%)", color="#196B24")
    ax2.set_title("Validation Accuracy & IoU (12 Classes)")
    ax2.set_xlabel("Epoch")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend()
    plt.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def run_eval(model, loader, criterion, device):
    model.eval()
    meter = SegmentationMeter()
    total_loss, steps = 0.0, 0
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            logits = model(x)
            loss = criterion(logits, y)
            total_loss += float(loss.item())
            steps += 1
            preds = logits.argmax(dim=1)
            meter.update(preds, y)
    res = meter.compute()
    res["loss"] = round(total_loss / max(steps, 1), 4)
    return res, meter.cm


def main():
    ap = argparse.ArgumentParser(description="Train 6-band Sentinel-2 UNet++ on GeoStevia 10m Groundtruth")
    ap.add_argument("--manifest", default="ml_unetpp/data/patch_manifest.json")
    ap.add_argument("--ckpt-dir", default="ml_unetpp/checkpoints")
    ap.add_argument("--out-dir", default="ml_unetpp/outputs")
    ap.add_argument("--encoder", default="resnet34", help="e.g. resnet34, resnet50, tu-convnext_tiny, efficientnet-b3")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--preload", action="store_true", help="Preload all patches sequentially into RAM (~3.4 GB) for maximum GPU speed")
    ap.add_argument("--max-train-patches", type=int, default=0, help="0 = full epoch; >0 = cap patches/epoch for quick experiments")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--export-onnx", action="store_true", default=True)
    args = ap.parse_args()

    ckpt_dir = Path(args.ckpt_dir)
    out_dir = Path(args.out_dir)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(Path(args.manifest).read_text())
    ps = manifest["patch_size"]
    device = select_device(args.device)
    print(f"=== GeoStevia UNet++ Training | Device: {device} | Encoder: {args.encoder} | Patch: {ps}x{ps}x6 ===")

    train_items = manifest["patches"]["train"]
    val_items = manifest["patches"]["val"]
    test_items = manifest["patches"]["test"]
    if args.max_train_patches > 0:
        val_cap = max(32, args.max_train_patches // 4)
        val_items = val_items[:val_cap]
        test_items = test_items[:val_cap]

    if args.preload:
        t_pre = time.time()
        print(f"Preloading {len(train_items) + len(val_items) + len(test_items):,} patches sequentially into RAM...")
    train_ds = GeoSteviaUNetPPDataset(train_items, patch_size=ps, augment=True, preload=args.preload)
    val_ds = GeoSteviaUNetPPDataset(val_items, patch_size=ps, augment=False, preload=args.preload)
    test_ds = GeoSteviaUNetPPDataset(test_items, patch_size=ps, augment=False, preload=args.preload)
    if args.preload:
        print(f"Preload complete in {time.time() - t_pre:.1f}s.")

    num_workers = 0 if args.preload else args.workers
    num_samples = args.max_train_patches if args.max_train_patches > 0 else len(train_items)
    sample_weights = [p.get("sample_weight", 1.0) for p in train_items]
    sampler = WeightedRandomSampler(sample_weights, num_samples=num_samples, replacement=True)

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, sampler=sampler, num_workers=num_workers, drop_last=True)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=num_workers)
    test_loader = DataLoader(test_ds, batch_size=args.batch_size, shuffle=False, num_workers=num_workers)

    model = build_model(encoder=args.encoder, pretrained=True).to(device)
    cls_weights = torch.tensor(manifest["class_weights"], dtype=torch.float32, device=device)
    criterion = HybridDiceFocalLoss(class_weights=cls_weights).to(device)

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(args.epochs, 1), eta_min=1e-5)

    best_miou = -1.0
    history = []

    for epoch in range(1, args.epochs + 1):
        t0 = time.time()
        model.train()
        running_loss, steps = 0.0, 0

        pbar = tqdm(train_loader, desc=f"Epoch {epoch:02d}/{args.epochs:02d}", leave=False, disable=not sys.stdout.isatty())
        for x, y in pbar:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            running_loss += float(loss.item())
            steps += 1
            pbar.set_postfix(loss=f"{running_loss / steps:.4f}")

        scheduler.step()
        train_loss = round(running_loss / max(steps, 1), 4)
        val_res, _ = run_eval(model, val_loader, criterion, device)
        dt = time.time() - t0

        rec = {
            "epoch": epoch,
            "lr": round(optimizer.param_groups[0]["lr"], 6),
            "train_loss": train_loss,
            "val_loss": val_res["loss"],
            "val_oa": val_res["oa"],
            "val_miou": val_res["miou"],
            "val_fwiou": val_res["fwiou"],
            "val_macro_f1": val_res["macro_f1"],
            "seconds": round(dt, 1),
        }
        history.append(rec)
        print(
            f"Epoch {epoch:02d}/{args.epochs:02d} ({dt:4.1f}s) | "
            f"Train Loss {train_loss:.4f} | Val Loss {val_res['loss']:.4f} | "
            f"Val OA {val_res['oa']:5.2f}% | Val fWIoU {val_res['fwiou']:5.2f}% | "
            f"Val mIoU {val_res['miou']:5.2f}% | Macro F1 {val_res['macro_f1']:5.2f}%"
        )

        payload = {
            "epoch": epoch,
            "encoder": args.encoder,
            "patch_size": ps,
            "state_dict": model.state_dict(),
            "val_metrics": val_res,
        }
        torch.save(payload, ckpt_dir / "last_unetpp.pt")
        if val_res["miou"] >= best_miou:
            best_miou = val_res["miou"]
            torch.save(payload, ckpt_dir / "best_unetpp.pt")

        (out_dir / "training_history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
        save_curves(history, out_dir / "training_curves.png")

    # Evaluate best checkpoint on spatial Test Split
    best_ckpt = torch.load(ckpt_dir / "best_unetpp.pt", map_location=device, weights_only=False)
    model.load_state_dict(best_ckpt["state_dict"])
    test_res, _ = run_eval(model, test_loader, criterion, device)
    (out_dir / "test_metrics.json").write_text(json.dumps(test_res, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== HELD-OUT SPATIAL TEST SPLIT EVALUATION ===")
    print(f"Overall Accuracy: {test_res['oa']}% | Freq-Weighted IoU: {test_res['fwiou']}% | Mean IoU: {test_res['miou']}% | Macro F1: {test_res['macro_f1']}%")
    for i, c in enumerate(CLASSES):
        iou_s = f"{test_res['per_class_iou'][i]:5.2f}%" if test_res["per_class_iou"][i] is not None else "  N/A "
        f1_s = f"{test_res['per_class_f1'][i]:5.2f}%" if test_res["per_class_f1"][i] is not None else "  N/A "
        print(f"  [{c['kode_pl']:2d}] {c['name']:<26} IoU={iou_s} | F1={f1_s} | px={test_res['support_px'][i]:,}")

    if args.export_onnx:
        onnx_path = ckpt_dir / "best_unetpp.onnx"
        cpu_model = build_model(encoder=args.encoder, pretrained=False).eval()
        cpu_model.load_state_dict(best_ckpt["state_dict"])
        dummy = torch.randn(1, IN_CHANNELS, ps, ps)
        torch.onnx.export(
            cpu_model, dummy, str(onnx_path),
            input_names=["input_6band"], output_names=["logits_12class"],
            dynamic_axes={"input_6band": {0: "batch"}, "logits_12class": {0: "batch"}},
            opset_version=17, dynamo=False,
        )
        print(f"\nExported CPU/VPS-ready ONNX model: {onnx_path} ({onnx_path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
