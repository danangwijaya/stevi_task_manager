"""Hybrid Weighted Focal/CE + Multi-Class Soft Dice Loss and 12-class Confusion Matrix Metrics."""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from config import IGNORE_INDEX, NUM_CLASSES


class HybridDiceFocalLoss(nn.Module):
    """Combines class-weighted Focal Cross-Entropy with Multi-Class Soft Dice Loss (respecting ignore_index=255)."""

    def __init__(self, class_weights: torch.Tensor | None = None, gamma: float = 1.5, dice_weight: float = 0.5, ignore_index: int = IGNORE_INDEX):
        super().__init__()
        self.register_buffer("class_weights", class_weights if class_weights is not None else torch.ones(NUM_CLASSES))
        self.gamma = gamma
        self.dice_weight = dice_weight
        self.ignore_index = ignore_index

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        valid_mask = targets != self.ignore_index
        if not torch.any(valid_mask):
            return logits.sum() * 0.0

        # 1. Weighted Focal Cross-Entropy over valid pixels
        ce_per_px = F.cross_entropy(logits, targets, weight=self.class_weights, ignore_index=self.ignore_index, reduction="none")
        with torch.no_grad():
            probs_all = F.softmax(logits, dim=1)
            safe_targets = torch.where(valid_mask, targets, torch.zeros_like(targets))
            pt = probs_all.gather(1, safe_targets.unsqueeze(1)).squeeze(1)
            focal_mod = torch.pow(1.0 - pt, self.gamma)
        focal_loss = (focal_mod[valid_mask] * ce_per_px[valid_mask]).mean()

        # 2. Multi-Class Soft Dice Loss over present classes
        probs = F.softmax(logits, dim=1)
        safe_t = torch.where(valid_mask, targets, torch.zeros_like(targets))
        one_hot = F.one_hot(safe_t, num_classes=logits.shape[1]).permute(0, 3, 1, 2).float()
        vm = valid_mask.unsqueeze(1).float()
        probs = probs * vm
        one_hot = one_hot * vm

        dims = (0, 2, 3)
        inter = (probs * one_hot).sum(dim=dims)
        denom = probs.sum(dim=dims) + one_hot.sum(dim=dims)
        present = one_hot.sum(dim=dims) > 0
        if torch.any(present):
            dice_per_cls = (2.0 * inter[present] + 1.0) / (denom[present] + 1.0)
            dice_loss = 1.0 - dice_per_cls.mean()
        else:
            dice_loss = logits.sum() * 0.0

        return (1.0 - self.dice_weight) * focal_loss + self.dice_weight * dice_loss


class SegmentationMeter:
    def __init__(self, num_classes: int = NUM_CLASSES, ignore_index: int = IGNORE_INDEX):
        self.num_classes = num_classes
        self.ignore_index = ignore_index
        self.cm = np.zeros((num_classes, num_classes), dtype=np.int64)

    def update(self, preds: torch.Tensor, targets: torch.Tensor):
        p = preds.detach().cpu().numpy().ravel()
        t = targets.detach().cpu().numpy().ravel()
        valid = (t != self.ignore_index) & (t >= 0) & (t < self.num_classes)
        if np.any(valid):
            idx = t[valid] * self.num_classes + p[valid]
            self.cm += np.bincount(idx, minlength=self.num_classes ** 2).reshape(self.num_classes, self.num_classes)

    def compute(self) -> dict:
        tp = np.diag(self.cm).astype(np.float64)
        fp = self.cm.sum(axis=0) - tp
        fn = self.cm.sum(axis=1) - tp
        support = self.cm.sum(axis=1)
        total = max(int(self.cm.sum()), 1)

        present = support > 0
        iou = np.where(present, tp / np.maximum(tp + fp + fn, 1.0), np.nan)
        f1 = np.where(present, 2 * tp / np.maximum(2 * tp + fp + fn, 1.0), np.nan)

        miou = float(np.nanmean(iou[present])) if np.any(present) else 0.0
        macro_f1 = float(np.nanmean(f1[present])) if np.any(present) else 0.0
        fwiou = float(np.nansum((support[present] / total) * iou[present])) if np.any(present) else 0.0
        oa = float(tp.sum() / total)

        return {
            "oa": round(oa * 100, 2),
            "miou": round(miou * 100, 2),
            "fwiou": round(fwiou * 100, 2),
            "macro_f1": round(macro_f1 * 100, 2),
            "per_class_iou": [round(float(x) * 100, 2) if not np.isnan(x) else None for x in iou],
            "per_class_f1": [round(float(x) * 100, 2) if not np.isnan(x) else None for x in f1],
            "support_px": [int(s) for s in support],
        }
