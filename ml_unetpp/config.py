"""Shared constants, 12-class GeoStevia taxonomy, and 6-band Sentinel-2 normalization config for UNet++."""

IGNORE_INDEX = 255
NUM_CLASSES = 12
IN_CHANNELS = 6  # [B2_Blue, B3_Green, B4_Red, B8_NIR, NDVI, NDWI]

# Model index (0..11) <-> GeoStevia KODE_PL (1..12)
CLASSES = [
    {"idx": 0,  "kode_pl": 1,  "name": "Hutan Lahan Kering",        "rgb": (0, 100, 0)},
    {"idx": 1,  "kode_pl": 2,  "name": "Hutan Mangrove / Rawa",     "rgb": (46, 139, 87)},
    {"idx": 2,  "kode_pl": 3,  "name": "Semak & Belukar",           "rgb": (154, 205, 50)},
    {"idx": 3,  "kode_pl": 4,  "name": "Pertanian Lahan Kering",    "rgb": (255, 215, 0)},
    {"idx": 4,  "kode_pl": 5,  "name": "Tanaman Perkebunan",        "rgb": (128, 128, 0)},
    {"idx": 5,  "kode_pl": 6,  "name": "Bangunan & Permukiman",     "rgb": (255, 0, 0)},
    {"idx": 6,  "kode_pl": 7,  "name": "Lahan Terbuka",             "rgb": (210, 180, 140)},
    {"idx": 7,  "kode_pl": 8,  "name": "Pertambangan",              "rgb": (139, 69, 19)},
    {"idx": 8,  "kode_pl": 9,  "name": "Tubuh Air",                 "rgb": (0, 0, 255)},
    {"idx": 9,  "kode_pl": 10, "name": "Sawah Lahan Basah",         "rgb": (0, 255, 255)},
    {"idx": 10, "kode_pl": 11, "name": "Savanna",                   "rgb": (240, 230, 140)},
    {"idx": 11, "kode_pl": 12, "name": "Tambak Pesisir",            "rgb": (0, 139, 139)},
]

KODE_TO_IDX = {c["kode_pl"]: c["idx"] for c in CLASSES}
IDX_TO_KODE = {c["idx"]: c["kode_pl"] for c in CLASSES}
IDX_TO_NAME = {c["idx"]: c["name"] for c in CLASSES}
IDX_TO_RGB  = {c["idx"]: c["rgb"] for c in CLASSES}

# GDAL uint8 color table keyed by GeoStevia KODE_PL (0..13)
GDAL_COLORMAP = {0: (0, 0, 0, 0)}
for _c in CLASSES:
    GDAL_COLORMAP[_c["kode_pl"]] = (*_c["rgb"], 255)

# Approximate mean & std for [B2, B3, B4, B8 (scaled /10000), NDVI_01, NDWI_01] across tropical Indonesia
CHANNEL_MEAN = (0.045, 0.068, 0.052, 0.285, 0.780, 0.240)
CHANNEL_STD  = (0.035, 0.042, 0.050, 0.115, 0.160, 0.150)
