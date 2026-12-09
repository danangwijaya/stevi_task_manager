"""PyTorch Dataset for 6-channel 10m Sentinel-2 [B2, B3, B4, B8, NDVI, NDWI] + GeoStevia 12-class masks."""
import os
import numpy as np
import rasterio
from rasterio.windows import Window
import torch
from torch.utils.data import Dataset

from config import CHANNEL_MEAN, CHANNEL_STD, IGNORE_INDEX

_READER_CACHE: dict[tuple[int, str], rasterio.DatasetReader] = {}


def _get_reader(path: str) -> rasterio.DatasetReader:
    """Caches open GDAL/Rasterio file handles per worker PID to avoid re-reading GeoTIFF headers every patch."""
    key = (os.getpid(), path)
    src = _READER_CACHE.get(key)
    if src is None or src.closed:
        if len(_READER_CACHE) >= 48:
            old_k = next(iter(_READER_CACHE))
            try:
                _READER_CACHE.pop(old_k).close()
            except Exception:
                pass
        src = rasterio.open(path)
        _READER_CACHE[key] = src
    return src


def extract_6band_features(raw_4band: np.ndarray, mean=CHANNEL_MEAN, std=CHANNEL_STD) -> tuple[np.ndarray, np.ndarray]:
    """Converts raw (4, H, W) int16/float32 [Blue, Green, Red, NIR] Sentinel-2 L2A values into:
      - normalized (6, H, W) float32 tensor [B2, B3, B4, B8, NDVI, NDWI]
      - valid_s2 boolean mask (H, W)
    """
    arr = raw_4band.astype(np.float32)
    valid = np.isfinite(arr[0]) & (arr[0] > 0) & (arr[0] != -32768)
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    refl = np.clip(arr / 10000.0, 0.0, 1.0)

    blue, green, red, nir = refl[0], refl[1], refl[2], refl[3]
    ndvi = ((nir - red) / (nir + red + 1e-6) + 1.0) * 0.5
    ndwi = ((green - nir) / (green + nir + 1e-6) + 1.0) * 0.5

    six = np.stack([blue, green, red, nir, np.clip(ndvi, 0.0, 1.0), np.clip(ndwi, 0.0, 1.0)], axis=0)
    m = np.asarray(mean, dtype=np.float32)[:, None, None]
    s = np.asarray(std, dtype=np.float32)[:, None, None]
    norm = (six - m) / s
    norm[:, ~valid] = 0.0
    return norm.astype(np.float32), valid


class GeoSteviaUNetPPDataset(Dataset):
    def __init__(self, patch_items: list[dict], patch_size: int = 256, augment: bool = False, preload: bool = False):
        self.items = patch_items
        self.patch_size = patch_size
        self.augment = augment
        self._raw_cache: list[np.ndarray] | None = None
        self._msk_cache: list[np.ndarray] | None = None
        if preload and self.items:
            self._preload_into_ram()

    def _preload_into_ram(self):
        """Sequentially reads each unique COG & mask once and caches compact int16/uint8 patches in RAM."""
        from collections import defaultdict
        ps = self.patch_size
        groups: dict[tuple[str, str], list[int]] = defaultdict(list)
        for idx, it in enumerate(self.items):
            groups[(it["cog"], it["mask"])].append(idx)

        raw_cache: list[np.ndarray | None] = [None] * len(self.items)
        msk_cache: list[np.ndarray | None] = [None] * len(self.items)

        for (cog_path, msk_path), idxs in groups.items():
            with rasterio.open(cog_path) as c_src, rasterio.open(msk_path) as m_src:
                full_raw = c_src.read((1, 2, 3, 4)).astype(np.int16)
                full_msk = m_src.read(1).astype(np.uint8)
                h, w = full_msk.shape
                for idx in idxs:
                    it = self.items[idx]
                    r, c = it["row"], it["col"]
                    if r + ps <= h and c + ps <= w:
                        raw_cache[idx] = full_raw[:, r : r + ps, c : c + ps].copy()
                        msk_cache[idx] = full_msk[r : r + ps, c : c + ps].copy()
                    else:
                        win = Window(c, r, ps, ps)
                        raw_cache[idx] = c_src.read((1, 2, 3, 4), window=win, boundless=True, fill_value=0).astype(np.int16)
                        msk_cache[idx] = m_src.read(1, window=win, boundless=True, fill_value=0).astype(np.uint8)

        self._raw_cache = raw_cache  # type: ignore[assignment]
        self._msk_cache = msk_cache  # type: ignore[assignment]

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, idx: int):
        if self._raw_cache is not None and self._msk_cache is not None:
            raw = self._raw_cache[idx].astype(np.float32)
            msk_kode = self._msk_cache[idx]
        else:
            it = self.items[idx]
            win = Window(it["col"], it["row"], self.patch_size, self.patch_size)
            raw = _get_reader(it["cog"]).read((1, 2, 3, 4), window=win).astype(np.float32)
            msk_kode = _get_reader(it["mask"]).read(1, window=win)

        if self.augment:
            # Mild radiometric gain jitter on valid reflectance before computing NDVI/NDWI
            if np.random.rand() < 0.5:
                gain = np.random.uniform(0.93, 1.07, size=(4, 1, 1)).astype(np.float32)
                raw = np.where(raw[0:1] > 0, raw * gain, raw)

            # Lossless Dihedral-8 geometric augmentation (rotations + flips)
            k = np.random.randint(0, 4)
            if k:
                raw = np.rot90(raw, k=k, axes=(1, 2))
                msk_kode = np.rot90(msk_kode, k=k, axes=(0, 1))
            if np.random.rand() < 0.5:
                raw = raw[:, :, ::-1]
                msk_kode = msk_kode[:, ::-1]
            if np.random.rand() < 0.5:
                raw = raw[:, ::-1, :]
                msk_kode = msk_kode[::-1, :]
            raw = np.ascontiguousarray(raw)
            msk_kode = np.ascontiguousarray(msk_kode)

        x, s2_valid = extract_6band_features(raw)

        # Map KODE_PL 1..12 -> 0..11; everything else (0, 13, or invalid S2) -> IGNORE_INDEX (255)
        target = np.full(msk_kode.shape, IGNORE_INDEX, dtype=np.int64)
        labeled = s2_valid & (msk_kode >= 1) & (msk_kode <= 12)
        target[labeled] = msk_kode[labeled].astype(np.int64) - 1

        return torch.from_numpy(x), torch.from_numpy(target)
