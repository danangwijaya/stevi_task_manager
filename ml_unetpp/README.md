# GeoStevia UNet++ (UnetPlusPlus 6-Band 10m Pipeline)

Pipeline *Semantic Segmentation* tutupan lahan **12 Kelas Standar Nasional** resolusi **10 meter** menggunakan arsitektur **UNet++ + scSE Attention** di atas Apple Silicon (`mps`) / NVIDIA (`cuda`).

## Fitur Teknis Utama
- **6 Kanal Spektral (`in_channels=6`):** `B2 (Blue)`, `B3 (Green)`, `B4 (Red)`, `B8 (NIR)`, `NDVI`, dan `NDWI` langsung dari COG Sentinel-2 lokal (`backend/data/raster/`).
- **Bebas Kebocoran Spasial (*Spatial Cell Split*):** Pembagian `Train (70%) / Val (15%) / Test (15%)` dikelompokkan berdasarkan kode lokasi petak (`SB_GRID_XXX`), sehingga tahun `2022` dan `2025` di lokasi yang sama tidak pernah tercampur antar-*split*.
- **Penanganan Kelas Minoritas:** *Hybrid Weighted Focal + Multi-Class Soft Dice Loss* (`ignore_index=255` untuk piksel kelas `0` & `13`) dipadukan dengan `WeightedRandomSampler`.
- **Inferensi COG Tanpa Garis Sambungan:** `predict_cog.py` memakai *Hann-window 50% overlap blending*, *sieve filtering* MMU `0,25 Ha` (`25 piksel`), ekspor GeoTIFF berpalet warna QGIS, serta vektorisasi `.gpkg` + ekspor model `.onnx` siap server VPS.

## Cara Menjalankan di MacBook Pro M4

```bash
# 1. Bangun mask 10m & indeks patch dari 73 grid APPROVED
ml_unetpp/.venv/bin/python ml_unetpp/prepare_dataset.py

# 2. Latih penuh UNet++ di GPU Apple M4 (MPS) dengan preload RAM + ekspor otomatis best_unetpp.onnx
PYTHONPATH=ml_unetpp ml_unetpp/.venv/bin/python ml_unetpp/train_unetpp.py --encoder resnet34 --epochs 25 --batch-size 16 --preload

# 3. Prediksi 1 petak COG penuh (4096x4096 px, mis. tahun 2017/2018/2025) menjadi GeoTIFF + GPKG
PYTHONPATH=ml_unetpp ml_unetpp/.venv/bin/python ml_unetpp/predict_cog.py \
  backend/data/raster/Sumatera_Barat_2018/sentinel2_sumbar_2018_10m-0000016384-0000020480.tif \
  --vectorize
```

## Ringkasan Evaluasi Full 25 Epoch (73 Grid `APPROVED`)
- **Validation Split (`785` patch / `9` grid):** Overall Accuracy **`94,19%`** · Freq-Weighted IoU **`90,54%`** · Mean IoU **`44,35%`** · Macro F1 **`54,55%`**.
- **Held-Out Spatial Test Split (`1.124` patch / `12` grid lokasi berbeda):** Overall Accuracy **`88,53%`** · Freq-Weighted IoU **`81,78%`** · Mean F1 (9 kelas utama >10 Ha) **`67,34%`** (`Hutan 95,81%`, `Perkebunan 78,44%`, `Tubuh Air 77,70%`, `Permukiman 63,16%`, `Semak 62,42%`, `Mangrove 58,69%`, `Lahan Terbuka 58,49%`, `Sawah 55,88%`, `Pertanian Kering 55,47%`).
