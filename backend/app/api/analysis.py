import csv
import io
import json
import math
import os
import re
import shutil
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import geopandas as gpd
import numpy as np
import pyogrio
import rasterio
from affine import Affine
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.mask import mask as rasterio_mask
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds as window_from_bounds
from shapely import wkt as shapely_wkt
from shapely.geometry import Point, Polygon, mapping, shape
from shapely.ops import unary_union
from sqlalchemy.orm import Session

from app.api.sdi import SDI_STORAGE_DIR
from app.core.config import settings
from app.db.models import AnalysisJob, AnalysisSourceConfig, AnalysisThreadMessage, SpatialDataset
from app.db.session import SessionLocal, get_db

router = APIRouter()

ANALYSIS_SOURCES_DIR = Path(__file__).resolve().parents[2] / "data" / "analysis_sources"
ANALYSIS_RESULTS_DIR = Path(__file__).resolve().parents[2] / "data" / "analysis_results"
ANALYSIS_SOURCES_DIR.mkdir(parents=True, exist_ok=True)
ANALYSIS_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Default KLH-inspired Penutupan Lahan class score preset (1-5)
DEFAULT_PL_PRESET: Dict[str, Dict[str, Any]] = {
    "1": {"label": "Tubuh Air", "pga": 4.2, "pya": 5.0, "pku": 3.5, "ppk": 2.0, "phk": 4.2, "pgn": 3.5},
    "2": {"label": "Hutan Alami", "pga": 4.8, "pya": 4.8, "pku": 4.9, "ppk": 4.9, "phk": 4.9, "pgn": 2.5},
    "4": {"label": "Vegetasi Tergenang / Rawa", "pga": 4.2, "pya": 4.1, "pku": 4.0, "ppk": 4.4, "phk": 4.3, "pgn": 2.6},
    "5": {"label": "Pertanian / Tanaman Pangan", "pga": 2.4, "pya": 2.3, "pku": 2.5, "ppk": 2.1, "phk": 2.1, "pgn": 4.8},
    "7": {"label": "Area Terbangun / Pengembangan", "pga": 1.2, "pya": 1.2, "pku": 1.2, "ppk": 1.1, "phk": 1.2, "pgn": 1.2},
    "8": {"label": "Lahan Terbuka", "pga": 1.3, "pya": 1.3, "pku": 1.4, "ppk": 1.2, "phk": 1.3, "pgn": 1.2},
    "11": {"label": "Padang Rumput / Semak", "pga": 2.6, "pya": 2.5, "pku": 2.8, "ppk": 2.5, "phk": 2.7, "pgn": 2.6},
    "12": {"label": "Perkebunan", "pga": 2.5, "pya": 2.4, "pku": 2.8, "ppk": 2.7, "phk": 2.0, "pgn": 3.8},
    "13": {"label": "Pepohonan Lainnya", "pga": 3.4, "pya": 3.2, "pku": 3.6, "ppk": 3.5, "phk": 3.1, "pgn": 2.4},
    "14": {"label": "Jalan", "pga": 1.0, "pya": 1.0, "pku": 1.1, "ppk": 1.0, "phk": 1.0, "pgn": 1.0},
    "15": {"label": "Bangunan", "pga": 1.0, "pya": 1.0, "pku": 1.0, "ppk": 1.0, "phk": 1.0, "pgn": 1.0},
    "2001": {"label": "Hutan Lahan Kering Primer", "pga": 5.0, "pya": 5.0, "pku": 5.0, "ppk": 5.0, "phk": 5.0, "pgn": 2.5},
    "2002": {"label": "Hutan Lahan Kering Sekunder", "pga": 4.3, "pya": 4.3, "pku": 4.5, "ppk": 4.4, "phk": 4.4, "pgn": 2.5},
    "2004": {"label": "Hutan Mangrove Primer", "pga": 5.0, "pya": 4.0, "pku": 4.8, "ppk": 5.0, "phk": 5.0, "pgn": 3.0},
    "20041": {"label": "Hutan Mangrove Sekunder", "pga": 4.2, "pya": 3.5, "pku": 4.2, "ppk": 4.4, "phk": 4.3, "pgn": 2.8},
    "2005": {"label": "Hutan Rawa Primer", "pga": 5.0, "pya": 4.8, "pku": 4.8, "ppk": 5.0, "phk": 5.0, "pgn": 2.5},
    "20051": {"label": "Hutan Rawa Sekunder", "pga": 4.2, "pya": 4.1, "pku": 4.2, "ppk": 4.5, "phk": 4.3, "pgn": 2.4},
    "2006": {"label": "Hutan Tanaman", "pga": 3.5, "pya": 3.2, "pku": 3.8, "ppk": 3.6, "phk": 3.0, "pgn": 2.2},
    "2007": {"label": "Semak Belukar", "pga": 2.8, "pya": 2.7, "pku": 3.0, "ppk": 2.8, "phk": 2.8, "pgn": 2.2},
    "20071": {"label": "Semak Belukar Rawa", "pga": 3.0, "pya": 2.9, "pku": 3.0, "ppk": 3.1, "phk": 3.0, "pgn": 2.2},
    "2010": {"label": "Perkebunan", "pga": 2.5, "pya": 2.4, "pku": 2.8, "ppk": 2.7, "phk": 2.0, "pgn": 3.8},
    "20091": {"label": "Pertanian Lahan Kering", "pga": 2.3, "pya": 2.3, "pku": 2.5, "ppk": 2.2, "phk": 2.0, "pgn": 4.5},
    "20092": {"label": "Pertanian Lahan Kering Campur", "pga": 2.6, "pya": 2.5, "pku": 2.7, "ppk": 2.5, "phk": 2.3, "pgn": 4.3},
    "20093": {"label": "Sawah", "pga": 2.4, "pya": 2.2, "pku": 2.3, "ppk": 2.0, "phk": 2.1, "pgn": 5.0},
    "20094": {"label": "Tambak", "pga": 1.8, "pya": 1.5, "pku": 1.8, "ppk": 1.6, "phk": 2.0, "pgn": 4.0},
    "2012": {"label": "Permukiman", "pga": 1.2, "pya": 1.2, "pku": 1.2, "ppk": 1.1, "phk": 1.2, "pgn": 1.2},
    "2014": {"label": "Lahan Terbuka", "pga": 1.3, "pya": 1.3, "pku": 1.4, "ppk": 1.2, "phk": 1.3, "pgn": 1.2},
    "20141": {"label": "Pertambangan", "pga": 1.0, "pya": 1.0, "pku": 1.1, "ppk": 1.0, "phk": 1.0, "pgn": 1.0},
    "5001": {"label": "Tubuh Air", "pga": 4.2, "pya": 5.0, "pku": 3.5, "ppk": 2.0, "phk": 4.2, "pgn": 3.5},
    "50011": {"label": "Rawa", "pga": 4.0, "pya": 4.0, "pku": 3.5, "ppk": 3.8, "phk": 4.2, "pgn": 3.0},
    "3000": {"label": "Savana / Padang Rumput", "pga": 2.4, "pya": 2.4, "pku": 2.6, "ppk": 2.2, "phk": 2.6, "pgn": 2.8},
}

DEFAULT_CONFIG: Dict[str, Any] = {
    "sources": {
        "ue": None,
        "batas_admin": None,
        "batas_we": None,
        "batas_das": None,
        "pl_cog": None,
        "penduduk": None,
        "wiup": None,
        "inarisk": None,
    },
    "field_mappings": {
        "ue": {
            "we_field": "",
            "ue_field": "",
            "kba_field": "",
            "kva_field": "",
            "ekosis_field": "",
            "kba_score_field": "",
            "kva_score_field": "",
        },
        "batas_admin": {
            "prov_field": "",
            "kab_field": "",
            "desa_field": "",
        },
        "batas_we": {
            "we_field": "",
            "we_name_field": "",
        },
        "batas_das": {
            "das_field": "",
            "das_name_field": "",
        },
    },
    "pl_class_scores": DEFAULT_PL_PRESET,
    "default_pl_score": 3.0,
}

ZONASI_META = {
    "Z1": {"name": "Zona Perlindungan", "color": "#15803d"},
    "Z2": {"name": "Zona Pemeliharaan Fungsi", "color": "#22c55e"},
    "Z3": {"name": "Zona Peningkatan Fungsi", "color": "#eab308"},
    "Z4": {"name": "Zona Pemanfaatan Berkelanjutan", "color": "#38bdf8"},
    "Z5": {"name": "Zona Pengendalian Pemanfaatan", "color": "#ef4444"},
}


# ---------------------------------------------------------------------------
# Helpers: Config, Path Resolution & DMS/DD Parsing
# ---------------------------------------------------------------------------

def _auto_detect_defaults(merged: Dict[str, Any]) -> None:
    """Populate unset source slots from standard files in ANALYSIS_SOURCES_DIR."""
    sources = merged["sources"]
    fmap = merged["field_mappings"]

    if not sources.get("ue"):
        gdbs = sorted((ANALYSIS_SOURCES_DIR / "ue").glob("*.gdb"))
        if gdbs:
            sources["ue"] = {"type": "local", "path": str(gdbs[0]), "layer": "UE_250K"}
            if not fmap["ue"].get("ue_field"):
                fmap["ue"].update({
                    "we_field": "KODE_WE_ID",
                    "ue_field": "UE_250",
                    "kba_field": "UE_250",
                    "kva_field": "UE_250",
                })

    if not sources.get("batas_admin"):
        gdbs = sorted((ANALYSIS_SOURCES_DIR / "batas_admin").glob("*.gdb"))
        if gdbs:
            sources["batas_admin"] = {"type": "local", "path": str(gdbs[0]), "layer": "ADMINISTRASI_DESA_AR_062026"}
            if not fmap["batas_admin"].get("prov_field"):
                fmap["batas_admin"].update({
                    "prov_field": "WADMPR",
                    "kab_field": "WADMKK",
                    "desa_field": "WADMKD",
                })

    if not sources.get("batas_we"):
        shps = sorted((ANALYSIS_SOURCES_DIR / "batas_we").glob("*.shp"))
        if shps:
            sources["batas_we"] = {"type": "local", "path": str(shps[0]), "layer": None}
            if not fmap["batas_we"].get("we_field"):
                fmap["batas_we"].update({
                    "we_field": "KODE_WE_ID",
                    "we_name_field": "NAMA_WE",
                    "pulau_field": "PULAU",
                })

    if not sources.get("batas_das"):
        shps = sorted((ANALYSIS_SOURCES_DIR / "batas_das").glob("*.shp"))
        if shps:
            sources["batas_das"] = {"type": "local", "path": str(shps[0]), "layer": None}
            if not fmap["batas_das"].get("das_field"):
                fmap["batas_das"].update({
                    "das_field": "kode_das",
                    "das_name_field": "nama_das",
                })

    if not sources.get("pl_cog"):
        tifs = sorted((ANALYSIS_SOURCES_DIR / "pl_cog").glob("*.tif"))
        if tifs:
            sources["pl_cog"] = {"type": "local", "path": str(tifs[-1]), "layer": None}

    if not sources.get("penduduk"):
        pop_tifs = sorted((ANALYSIS_SOURCES_DIR / "penduduk").glob("*2026*.tif")) or sorted((ANALYSIS_SOURCES_DIR / "penduduk").glob("*.tif"))
        if pop_tifs:
            sources["penduduk"] = {"type": "local", "path": str(pop_tifs[-1]), "layer": None}

    if not sources.get("wiup"):
        wiup_shps = sorted((ANALYSIS_SOURCES_DIR / "wiup").rglob("*.shp"))
        if wiup_shps:
            sources["wiup"] = {"type": "local", "path": str(wiup_shps[0]), "layer": None}


def _get_or_create_config(db: Session) -> Dict[str, Any]:
    row = db.query(AnalysisSourceConfig).filter(AnalysisSourceConfig.key == "default").first()
    if not row:
        row = AnalysisSourceConfig(key="default", config_json=json.dumps(DEFAULT_CONFIG))
        db.add(row)
        db.commit()
        db.refresh(row)
    try:
        cfg = json.loads(row.config_json or "{}")
    except Exception:
        cfg = {}
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    for k in ("sources", "field_mappings"):
        if isinstance(cfg.get(k), dict):
            for sk, sv in cfg[k].items():
                if isinstance(sv, dict) and isinstance(merged[k].get(sk), dict):
                    merged[k][sk].update(sv)
                else:
                    merged[k][sk] = sv
    if isinstance(cfg.get("pl_class_scores"), dict) and cfg["pl_class_scores"]:
        merged["pl_class_scores"] = cfg["pl_class_scores"]
    if "default_pl_score" in cfg:
        merged["default_pl_score"] = float(cfg["default_pl_score"])
    _auto_detect_defaults(merged)
    return merged


def _resolve_source_path(spec: Optional[Dict[str, Any]], db: Session) -> Tuple[Optional[str], Optional[str]]:
    """Returns (filesystem_path, layer_name) for either a local path or SDI dataset."""
    if not spec or not isinstance(spec, dict):
        return None, None
    stype = spec.get("type", "local")
    layer = spec.get("layer") or None
    if stype == "sdi" and spec.get("sdi_id"):
        ds = db.query(SpatialDataset).filter(SpatialDataset.id == int(spec["sdi_id"])).first()
        if not ds:
            return None, None
        ds_dir = SDI_STORAGE_DIR / ds.slug
        if ds.raster_path and Path(ds.raster_path).exists():
            return ds.raster_path, None
        for ext in ("*.gpkg", "*.geojson", "*.shp"):
            matches = list(ds_dir.rglob(ext))
            if matches:
                return str(matches[0]), layer
        gdbs = [p for p in ds_dir.rglob("*.gdb") if p.is_dir()]
        if gdbs:
            return str(gdbs[0]), layer
        return None, None
    path = spec.get("path")
    if path and Path(path).exists():
        return str(path), layer
    return None, None


def _parse_dms_or_dd(val: Any, is_lat: bool = True) -> float:
    """Parse either decimal degrees (-0.523) or DMS (0° 31' 22.8\" S / 0 31 22.8 S)."""
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().upper()
    if not s:
        raise ValueError("Koordinat kosong")
    try:
        return float(s.replace(",", "."))
    except ValueError:
        pass

    sign = 1.0
    if any(hemi in s for hemi in ("S", "W", "B")):
        sign = -1.0
    if s.startswith("-"):
        sign = -1.0
    nums = [float(x.replace(",", ".")) for x in re.findall(r"[-+]?\d+(?:[.,]\d+)?", s)]
    if not nums:
        raise ValueError(f"Format koordinat tidak dikenali: {val}")
    deg = abs(nums[0])
    mins = abs(nums[1]) if len(nums) > 1 else 0.0
    secs = abs(nums[2]) if len(nums) > 2 else 0.0
    dd = sign * (deg + mins / 60.0 + secs / 3600.0)
    limit = 90.0 if is_lat else 180.0
    if abs(dd) > limit:
        raise ValueError(f"Nilai koordinat di luar batas ({dd})")
    return dd


def _score_text_biophysical(text: str, is_kba: bool = True) -> float:
    """Heuristic KLH 1-5 score fallback from KBA/KVA descriptive text when numeric field is absent."""
    if text is None:
        return 3.0
    s = str(text).strip()
    try:
        v = float(s.replace(",", "."))
        if 1.0 <= v <= 5.0:
            return v
    except ValueError:
        pass
    low = s.lower()
    if is_kba:
        if any(k in low for k in ("pegunungan", "vulkanik", "karst", "gambut")):
            return 4.3
        if any(k in low for k in ("perbukitan", "kipas", "kerucut")):
            return 3.6
        if any(k in low for k in ("dataran fluvial", "dataran aluvial", "lembah")):
            return 2.6
        if any(k in low for k in ("marin", "pantai", "pesisir", "antropogenik")):
            return 2.2
        return 3.0
    else:
        if any(k in low for k in ("hutan pegunungan", "hutan gambut", "mangrove", "alpine")):
            return 4.6
        if any(k in low for k in ("hutan pamah", "dipterokarpa", "hutan rawa", "hutan batu kapur")):
            return 4.1
        if any(k in low for k in ("savana", "belukar", "vegetasi pantai")):
            return 2.8
        return 3.2


def _classify_jlh(score: float) -> str:
    if score < 1.8:
        return "Sangat Rendah"
    if score < 2.6:
        return "Rendah"
    if score < 3.4:
        return "Sedang"
    if score < 4.2:
        return "Tinggi"
    return "Sangat Tinggi"


def _classify_zonasi(bio_r: float, pl_r: float) -> str:
    if bio_r >= 3.4 and pl_r >= 2.6:
        return "Z1"
    if bio_r >= 2.6 and pl_r >= 3.4:
        return "Z2"
    if bio_r >= 2.6 and pl_r >= 2.6:
        return "Z2"
    if bio_r >= 2.6 and pl_r < 2.6:
        return "Z3"
    if bio_r < 2.6 and pl_r >= 2.6:
        return "Z4"
    return "Z5"


def _spearman_matrix(cols: Dict[str, List[float]]) -> Dict[str, Any]:
    keys = list(cols.keys())
    n = len(cols[keys[0]]) if keys else 0
    if n < 3:
        return {"keys": keys, "matrix": [[1.0 if i == j else 0.0 for j in range(len(keys))] for i in range(len(keys))]}

    ranks = {}
    for k in keys:
        arr = np.asarray(cols[k], dtype=float)
        order = np.argsort(arr, kind="mergesort")
        r = np.empty_like(arr, dtype=float)
        r[order] = np.arange(1, n + 1, dtype=float)
        # Average ties
        vals, inv, counts = np.unique(arr, return_inverse=True, return_counts=True)
        if np.any(counts > 1):
            for idx_u, c in enumerate(counts):
                if c > 1:
                    mask_u = inv == idx_u
                    r[mask_u] = np.mean(r[mask_u])
        ranks[k] = r

    mat = []
    for k1 in keys:
        row = []
        r1 = ranks[k1]
        for k2 in keys:
            r2 = ranks[k2]
            if k1 == k2:
                row.append(1.0)
            else:
                std1, std2 = np.std(r1), np.std(r2)
                if std1 == 0 or std2 == 0:
                    row.append(0.0)
                else:
                    corr = float(np.corrcoef(r1, r2)[0, 1])
                    row.append(round(0.0 if math.isnan(corr) else corr, 3))
        mat.append(row)
    return {"keys": keys, "matrix": mat}


# ---------------------------------------------------------------------------
# Endpoints: Source Discovery, Inspection & Config
# ---------------------------------------------------------------------------

@router.get("/sources/scan")
def scan_sources(db: Session = Depends(get_db)):
    local_files: List[Dict[str, Any]] = []
    if ANALYSIS_SOURCES_DIR.exists():
        # Find .gdb directories
        for p in sorted(ANALYSIS_SOURCES_DIR.rglob("*.gdb")):
            if p.is_dir():
                rel = str(p.relative_to(ANALYSIS_SOURCES_DIR))
                local_files.append({
                    "name": p.name,
                    "category": rel.split(os.sep)[0] if os.sep in rel else "root",
                    "path": str(p),
                    "kind": "gdb",
                    "size_mb": round(sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / (1024 * 1024), 2),
                })
        # Find vector & raster files (skipping inside .gdb)
        for ext, kind in (("*.shp", "shp"), ("*.gpkg", "gpkg"), ("*.geojson", "geojson"), ("*.tif", "raster"), ("*.tiff", "raster")):
            for p in sorted(ANALYSIS_SOURCES_DIR.rglob(ext)):
                if any(part.endswith(".gdb") for part in p.parts):
                    continue
                rel = str(p.relative_to(ANALYSIS_SOURCES_DIR))
                local_files.append({
                    "name": p.name,
                    "category": rel.split(os.sep)[0] if os.sep in rel else "root",
                    "path": str(p),
                    "kind": kind,
                    "size_mb": round(p.stat().st_size / (1024 * 1024), 2),
                })

    sdi_datasets = [
        {
            "id": ds.id,
            "name": ds.name,
            "slug": ds.slug,
            "data_type": ds.data_type,
            "feature_count": ds.feature_count,
        }
        for ds in db.query(SpatialDataset).order_by(SpatialDataset.id.desc()).all()
    ]
    config = _get_or_create_config(db)
    return {
        "sources_dir": str(ANALYSIS_SOURCES_DIR),
        "local_files": local_files,
        "sdi_datasets": sdi_datasets,
        "config": config,
    }


class InspectSourcePayload(BaseModel):
    type: str = "local"
    path: Optional[str] = None
    sdi_id: Optional[int] = None
    layer: Optional[str] = None


@router.post("/sources/inspect")
def inspect_source(payload: InspectSourcePayload, db: Session = Depends(get_db)):
    path, layer = _resolve_source_path(payload.model_dump(), db)
    if not path:
        raise HTTPException(status_code=404, detail="File sumber data tidak ditemukan")

    p = Path(path)
    if p.suffix.lower() in (".tif", ".tiff"):
        with rasterio.open(path) as src:
            # Sample overview/downsampled array for unique pixel codes
            h, w = src.height, src.width
            scale = max(1, max(h, w) // 512)
            out_h, out_w = max(1, h // scale), max(1, w // scale)
            arr = src.read(1, out_shape=(out_h, out_w))
            nodata = src.nodata
            if nodata is not None:
                arr = arr[arr != nodata]
            vals, counts = np.unique(arr, return_counts=True)
            top_idx = np.argsort(-counts)[:40]
            unique_vals = [
                {"code": str(int(vals[i])) if float(vals[i]).is_integer() else str(round(float(vals[i]), 3)), "sample_count": int(counts[i])}
                for i in top_idx
            ]
            return {
                "kind": "raster",
                "crs": str(src.crs),
                "width": w,
                "height": h,
                "bounds": list(src.bounds),
                "nodata": nodata,
                "unique_values": unique_vals,
            }

    # Vector (.gdb, .shp, .gpkg, .geojson)
    layers_raw = pyogrio.list_layers(path)
    layers = [str(row[0]) for row in layers_raw]
    target_layer = layer if (layer and layer in layers) else (layers[0] if layers else None)
    info = pyogrio.read_info(path, layer=target_layer)
    sample_df = pyogrio.read_dataframe(path, layer=target_layer, max_features=5, read_geometry=False)
    return {
        "kind": "vector",
        "layers": layers,
        "selected_layer": target_layer,
        "crs": str(info.get("crs") or ""),
        "feature_count": int(info.get("features") or 0),
        "fields": list(sample_df.columns),
        "sample_rows": json.loads(sample_df.fillna("").to_json(orient="records")),
    }


@router.get("/sources/config")
def get_analysis_config(db: Session = Depends(get_db)):
    return _get_or_create_config(db)


@router.put("/sources/config")
def save_analysis_config(payload: Dict[str, Any], db: Session = Depends(get_db)):
    row = db.query(AnalysisSourceConfig).filter(AnalysisSourceConfig.key == "default").first()
    if not row:
        row = AnalysisSourceConfig(key="default", config_json=json.dumps(payload))
        db.add(row)
    else:
        row.config_json = json.dumps(payload)
    db.commit()
    return {"status": "ok", "config": _get_or_create_config(db)}


# ---------------------------------------------------------------------------
# Endpoints: AOI Dropdown Options & Parsers (6 Modes)
# ---------------------------------------------------------------------------

def _get_pulau_bbox_4326(sources: Dict[str, Any], fmap: Dict[str, Any], db: Session, pulau: str) -> Optional[Tuple[float, float, float, float]]:
    path, layer = _resolve_source_path(sources.get("batas_we"), db)
    if not path or not pulau:
        return None
    df = pyogrio.read_dataframe(path, layer=layer)
    pulau_f = fmap["batas_we"].get("pulau_field") or ("PULAU" if "PULAU" in df.columns else None)
    if not pulau_f or pulau_f not in df.columns:
        return None
    sub = df[df[pulau_f].astype(str) == str(pulau)]
    if sub.empty:
        return None
    if sub.crs is None:
        sub = sub.set_crs("EPSG:4326")
    else:
        sub = sub.to_crs("EPSG:4326")
    return tuple(float(x) for x in sub.total_bounds)


@router.get("/aoi/options")
def get_aoi_options(
    mode: str = Query(..., description="pulau|we|das|admin_prov|admin_kab"),
    pulau: Optional[str] = Query(None),
    prov: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    cfg = _get_or_create_config(db)
    sources = cfg["sources"]
    fmap = cfg["field_mappings"]

    if mode == "pulau":
        path, layer = _resolve_source_path(sources.get("batas_we"), db)
        if not path:
            return {"options": [], "configured": False}
        df = pyogrio.read_dataframe(path, layer=layer, read_geometry=False)
        pulau_f = fmap["batas_we"].get("pulau_field") or ("PULAU" if "PULAU" in df.columns else None)
        if not pulau_f or pulau_f not in df.columns:
            return {"options": [], "configured": True}
        vals = sorted({str(v).strip() for v in df[pulau_f].dropna().unique() if str(v).strip()})
        return {"options": [{"value": v, "label": v} for v in vals], "configured": True}

    if mode == "we":
        path, layer = _resolve_source_path(sources.get("batas_we"), db)
        if not path:
            return {"options": [], "configured": False}
        df = pyogrio.read_dataframe(path, layer=layer, read_geometry=False)
        pulau_f = fmap["batas_we"].get("pulau_field") or ("PULAU" if "PULAU" in df.columns else None)
        if pulau and pulau_f and pulau_f in df.columns:
            df = df[df[pulau_f].astype(str).str.strip() == str(pulau).strip()]
        code_f = fmap["batas_we"].get("we_field") or df.columns[0]
        name_f = fmap["batas_we"].get("we_name_field") or code_f
        cols = list(dict.fromkeys([code_f, name_f]))
        sub = df[cols].dropna().drop_duplicates()
        opts = [
            {"value": str(r[code_f]), "label": f"{r[code_f]} — {r[name_f]}" if name_f != code_f else str(r[code_f])}
            for _, r in sub.iterrows()
        ]
        opts.sort(key=lambda x: x["label"])
        return {"options": opts, "configured": True}

    if mode == "das":
        path, layer = _resolve_source_path(sources.get("batas_das"), db)
        if not path:
            return {"options": [], "configured": False}
        bbox_filter = None
        if pulau:
            pb = _get_pulau_bbox_4326(sources, fmap, db, pulau)
            if pb:
                info = pyogrio.read_info(path, layer=layer)
                dcrs = info.get("crs") or "EPSG:4326"
                bbox_filter = transform_bounds("EPSG:4326", dcrs, *pb)
        name_f = fmap["batas_das"].get("das_name_field") or fmap["batas_das"].get("das_field")
        cols = [name_f] if name_f else None
        df = pyogrio.read_dataframe(path, layer=layer, columns=cols, bbox=bbox_filter, read_geometry=False)
        target_col = name_f or df.columns[0]
        vals = sorted({str(v).strip() for v in df[target_col].dropna().unique() if str(v).strip()})
        return {"options": [{"value": v, "label": v} for v in vals], "configured": True}

    if mode in ("admin_prov", "admin_kab"):
        path, layer = _resolve_source_path(sources.get("batas_admin"), db)
        if not path:
            return {"options": [], "configured": False}
        # Prefer lightweight Kab/Kota layer (540 features) when inside GDB
        try:
            avail_layers = [str(r[0]) for r in pyogrio.list_layers(path)]
            if "ADMINISTRASI_KAB_KOT_AR_062026" in avail_layers:
                layer = "ADMINISTRASI_KAB_KOT_AR_062026"
        except Exception:
            pass
        prov_f = fmap["batas_admin"].get("prov_field")
        kab_f = fmap["batas_admin"].get("kab_field")
        cols = [c for c in (prov_f, kab_f) if c]
        if not cols:
            return {"options": [], "configured": False}
        df = pyogrio.read_dataframe(path, layer=layer, columns=list(dict.fromkeys(cols)), read_geometry=False)
        if mode == "admin_prov" and prov_f:
            vals = sorted({str(v) for v in df[prov_f].dropna().unique() if str(v).strip()})
            return {"options": [{"value": v, "label": v} for v in vals], "configured": True}
        if mode == "admin_kab" and kab_f:
            if prov and prov_f:
                df = df[df[prov_f].astype(str) == str(prov)]
            vals = sorted({str(v) for v in df[kab_f].dropna().unique() if str(v).strip()})
            return {"options": [{"value": v, "label": v} for v in vals], "configured": True}

    return {"options": [], "configured": False}


@router.post("/aoi/parse-upload")
async def parse_aoi_upload(
    file: Optional[UploadFile] = File(None),
    wkt_text: Optional[str] = Form(None),
):
    if wkt_text and wkt_text.strip():
        try:
            geom = shapely_wkt.loads(wkt_text.strip())
            gdf = gpd.GeoDataFrame({"name": ["AOI WKT"]}, geometry=[geom], crs="EPSG:4326")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"WKT tidak valid: {e}")
    elif file is not None:
        raw = await file.read()
        fname = (file.filename or "aoi").lower()
        with tempfile.TemporaryDirectory() as tmp:
            fpath = Path(tmp) / (file.filename or "aoi")
            fpath.write_bytes(raw)
            try:
                if fname.endswith(".zip"):
                    ex_dir = Path(tmp) / "extracted"
                    with zipfile.ZipFile(fpath, "r") as zf:
                        zf.extractall(ex_dir)
                    targets = list(ex_dir.rglob("*.shp")) + list(ex_dir.rglob("*.gpkg")) + list(ex_dir.rglob("*.geojson"))
                    if not targets:
                        raise HTTPException(status_code=400, detail="ZIP tidak berisi file .shp/.gpkg/.geojson")
                    gdf = gpd.read_file(targets[0])
                else:
                    gdf = gpd.read_file(fpath)
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Gagal membaca file AOI: {e}")
    else:
        raise HTTPException(status_code=400, detail="Harap unggah file AOI atau masukkan WKT")

    if gdf.empty:
        raise HTTPException(status_code=400, detail="File AOI tidak memiliki geometri")
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    else:
        gdf = gdf.to_crs("EPSG:4326")

    dissolved = unary_union([g for g in gdf.geometry if g is not None and not g.is_empty])
    area_ha = float(gpd.GeoSeries([dissolved], crs="EPSG:4326").to_crs("EPSG:6933").area.iloc[0] / 10000.0)
    return {
        "geojson": {"type": "Feature", "properties": {"label": file.filename if file else "AOI WKT"}, "geometry": mapping(dissolved)},
        "area_ha": round(area_ha, 2),
        "bounds": list(dissolved.bounds),
    }


class CoordPoint(BaseModel):
    lat: Any
    lon: Any


class ParseCoordsPayload(BaseModel):
    mode: str = "point_buffer"  # point_buffer | polygon
    buffer_km: float = 5.0
    points: List[CoordPoint]


@router.post("/aoi/parse-coords")
def parse_aoi_coords(payload: ParseCoordsPayload):
    if not payload.points:
        raise HTTPException(status_code=400, detail="Minimal 1 titik koordinat diperlukan")
    pts_dd: List[Tuple[float, float]] = []
    for pt in payload.points:
        lat = _parse_dms_or_dd(pt.lat, is_lat=True)
        lon = _parse_dms_or_dd(pt.lon, is_lat=False)
        pts_dd.append((lon, lat))

    if payload.mode == "point_buffer":
        lon, lat = pts_dd[0]
        pt_gs = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs("EPSG:6933")
        buf = pt_gs.buffer(max(0.1, float(payload.buffer_km)) * 1000.0).to_crs("EPSG:4326").iloc[0]
        label = f"Buffer {payload.buffer_km} km ({lat:.4f}, {lon:.4f})"
        geom = buf
    else:
        if len(pts_dd) < 3:
            raise HTTPException(status_code=400, detail="Poligon membutuhkan minimal 3 titik koordinat")
        if pts_dd[0] != pts_dd[-1]:
            pts_dd.append(pts_dd[0])
        geom = Polygon(pts_dd)
        if not geom.is_valid:
            geom = geom.buffer(0)
        label = f"Poligon Koordinat ({len(pts_dd)-1} titik)"

    area_ha = float(gpd.GeoSeries([geom], crs="EPSG:4326").to_crs("EPSG:6933").area.iloc[0] / 10000.0)
    return {
        "geojson": {"type": "Feature", "properties": {"label": label}, "geometry": mapping(geom)},
        "area_ha": round(area_ha, 2),
        "bounds": list(geom.bounds),
    }


# ---------------------------------------------------------------------------
# Core Analysis Execution Engine
# ---------------------------------------------------------------------------

class RunAnalysisPayload(BaseModel):
    title: Optional[str] = None
    aoi_mode: str  # we | das | admin | draw | upload | coords
    aoi_label: Optional[str] = None
    aoi_value: Optional[str] = None
    admin_level: Optional[str] = None  # provinsi | kabupaten
    admin_prov: Optional[str] = None
    aoi_geojson: Optional[Dict[str, Any]] = None


def _extract_aoi_from_source(path: str, layer: Optional[str], field: str, value: str) -> gpd.GeoDataFrame:
    df = pyogrio.read_dataframe(path, layer=layer)
    if df.crs is None:
        df = df.set_crs("EPSG:4326")
    sub = df[df[field].astype(str) == str(value)]
    if sub.empty:
        raise HTTPException(status_code=404, detail=f"AOI '{value}' tidak ditemukan pada kolom '{field}'")
    return sub.to_crs("EPSG:4326")


def _sample_pl_scores(
    src: rasterio.DatasetReader,
    geom_4326: Any,
    pl_map: Dict[str, Dict[str, Any]],
    default_score: float,
) -> Dict[str, float]:
    """Compute area-weighted PL scores for 6 JLH inside geom_4326 from COG raster."""
    geom_src = gpd.GeoSeries([geom_4326], crs="EPSG:4326").to_crs(src.crs).iloc[0]
    try:
        out_img, _ = rasterio_mask(src, [mapping(geom_src)], crop=True, filled=True, nodata=src.nodata if src.nodata is not None else -9999)
    except Exception:
        return {k: default_score for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")}

    band = out_img[0]
    nd = src.nodata if src.nodata is not None else -9999
    valid = band[band != nd]
    if valid.size == 0:
        return {k: default_score for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")}

    vals, counts = np.unique(valid, return_counts=True)
    total = float(counts.sum())
    sums = {k: 0.0 for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")}
    for v, c in zip(vals, counts):
        code = str(int(v)) if float(v).is_integer() else str(round(float(v), 3))
        entry = pl_map.get(code)
        for k in sums:
            sc = float(entry[k]) if (entry and k in entry) else default_score
            sums[k] += sc * float(c)
    return {k: sums[k] / total for k in sums}


def _open_jlh_year(year: int) -> Dict[str, rasterio.DatasetReader]:
    """Open JLH_{PGA,PYA,PKU,PPK,PHK,PGN}_{year}_*.tif rasters if present."""
    ydir = ANALYSIS_SOURCES_DIR / "jlh" / str(year)
    out: Dict[str, rasterio.DatasetReader] = {}
    if not ydir.exists():
        return out
    for code in ("pga", "pya", "pku", "ppk", "phk", "pgn"):
        matches = sorted(ydir.glob(f"JLH_{code.upper()}_{year}_*.tif"))
        if matches:
            try:
                out[code] = rasterio.open(matches[0])
            except Exception:
                pass
    return out


def _sample_raster_stat(src: rasterio.DatasetReader, geom_4326: Any, stat: str = "mean") -> Optional[float]:
    """Compute mean or sum of valid raster pixels inside geom_4326."""
    try:
        geom_src = gpd.GeoSeries([geom_4326], crs="EPSG:4326").to_crs(src.crs).iloc[0]
        nd = src.nodata if src.nodata is not None else -9999.0
        out_img, _ = rasterio_mask(src, [mapping(geom_src)], crop=True, filled=True, nodata=nd)
        band = out_img[0]
        valid = band[(band != nd) & np.isfinite(band)]
        if valid.size == 0:
            return None
        return float(np.sum(valid)) if stat == "sum" else float(np.mean(valid))
    except Exception:
        return None


K_SUITABILITY_META = {
    "Z1": {"code": "K1", "label": "Sangat Tidak Sesuai (Perlindungan)"},
    "Z2": {"code": "K2", "label": "Tidak Sesuai (Pemeliharaan)"},
    "Z3": {"code": "K3", "label": "Sesuai Terbatas (Pemulihan)"},
    "Z4": {"code": "K4", "label": "Sesuai Bersyarat"},
    "Z5": {"code": "K5", "label": "Sesuai (Pengendalian)"},
}

DPSI_META = {
    0: {"label": "Sangat Rendah (0)", "color": "#16a34a"},
    1: {"label": "Rendah (1)", "color": "#84cc16"},
    2: {"label": "Sedang (2)", "color": "#eab308"},
    3: {"label": "Tinggi (3)", "color": "#f97316"},
    4: {"label": "Kritis (4)", "color": "#dc2626"},
}


def _build_zone_grid(
    ref_src: rasterio.DatasetReader,
    units_gdf_4326: gpd.GeoDataFrame,
    max_dim: int = 1200,
) -> Optional[Dict[str, Any]]:
    """Rasterize all unit polygons once onto a downsampled window matching ref_src."""
    units_src = units_gdf_4326.to_crs(ref_src.crs)
    minx, miny, maxx, maxy = units_src.total_bounds
    rb = ref_src.bounds
    ix0, iy0 = max(minx, rb.left), max(miny, rb.bottom)
    ix1, iy1 = min(maxx, rb.right), min(maxy, rb.top)
    if ix0 >= ix1 or iy0 >= iy1:
        return None
    win = window_from_bounds(ix0, iy0, ix1, iy1, transform=ref_src.transform).round_offsets().round_lengths()
    win_w, win_h = int(win.width), int(win.height)
    if win_w <= 0 or win_h <= 0:
        return None
    scale = max(1.0, max(win_w, win_h) / float(max_dim))
    out_w = max(1, int(round(win_w / scale)))
    out_h = max(1, int(round(win_h / scale)))
    out_transform = ref_src.window_transform(win) * Affine.scale(win_w / float(out_w), win_h / float(out_h))
    shapes_list = [(geom, idx + 1) for idx, geom in enumerate(units_src.geometry) if geom is not None and not geom.is_empty]
    if not shapes_list:
        return None
    zone_ids = rasterize(
        shapes_list,
        out_shape=(out_h, out_w),
        transform=out_transform,
        fill=0,
        dtype="int32",
        all_touched=True,
    )
    return {
        "n": len(units_gdf_4326),
        "zone_ids": zone_ids,
        "bounds_src": (ix0, iy0, ix1, iy1),
        "crs": ref_src.crs,
        "out_shape": (out_h, out_w),
        "area_scale": (win_w * win_h) / float(out_w * out_h),
    }


def _zonal_stat_from_grid(src: rasterio.DatasetReader, grid: Optional[Dict[str, Any]], stat: str = "mean") -> List[Optional[float]]:
    n = grid["n"] if grid else 0
    if not grid:
        return [None] * n
    try:
        win = window_from_bounds(*grid["bounds_src"], transform=src.transform).round_offsets().round_lengths()
        if win.width <= 0 or win.height <= 0:
            return [None] * n
        band = src.read(1, window=win, out_shape=grid["out_shape"], resampling=Resampling.nearest)
    except Exception:
        return [None] * n
    nd = src.nodata if src.nodata is not None else -9999.0
    z = grid["zone_ids"]
    mask_v = (z > 0) & (band != nd) & np.isfinite(band)
    if not np.any(mask_v):
        return [None] * n
    zv = z[mask_v]
    vv = band[mask_v].astype(np.float64)
    sums = np.bincount(zv, weights=vv, minlength=n + 1)
    cnts = np.bincount(zv, minlength=n + 1)
    out: List[Optional[float]] = []
    for i in range(1, n + 1):
        if cnts[i] == 0:
            out.append(None)
        elif stat == "sum":
            out.append(float(sums[i] * grid["area_scale"]))
        else:
            out.append(float(sums[i] / cnts[i]))
    return out


def _zonal_pl_from_grid(
    src: rasterio.DatasetReader,
    grid: Optional[Dict[str, Any]],
    pl_map: Dict[str, Dict[str, Any]],
    default_score: float,
) -> List[Dict[str, float]]:
    n = grid["n"] if grid else 0
    default_dict = {k: default_score for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")}
    if not grid:
        return [dict(default_dict) for _ in range(n)]
    try:
        win = window_from_bounds(*grid["bounds_src"], transform=src.transform).round_offsets().round_lengths()
        band = src.read(1, window=win, out_shape=grid["out_shape"], resampling=Resampling.nearest)
    except Exception:
        return [dict(default_dict) for _ in range(n)]
    nd = src.nodata if src.nodata is not None else -9999.0
    z = grid["zone_ids"]
    mask_v = (z > 0) & (band != nd) & np.isfinite(band)
    if not np.any(mask_v):
        return [dict(default_dict) for _ in range(n)]
    zv = z[mask_v]
    bv = band[mask_v]
    cnts = np.bincount(zv, minlength=n + 1)
    res_per_key: Dict[str, np.ndarray] = {}
    unique_codes = np.unique(bv)
    for k in ("pga", "pya", "pku", "ppk", "phk", "pgn"):
        mapped = np.full(bv.shape, default_score, dtype=np.float64)
        for uc in unique_codes:
            code_str = str(int(uc)) if float(uc).is_integer() else str(round(float(uc), 3))
            entry = pl_map.get(code_str)
            if entry and k in entry:
                mapped[bv == uc] = float(entry[k])
        res_per_key[k] = np.bincount(zv, weights=mapped, minlength=n + 1)

    out: List[Dict[str, float]] = []
    for i in range(1, n + 1):
        if cnts[i] == 0:
            out.append(dict(default_dict))
        else:
            out.append({k: float(res_per_key[k][i] / cnts[i]) for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")})
    return out


def _load_custom_sensitivity_table() -> Dict[str, str]:
    """Load optional custom ekosistem_rentan CSV/JSON mapping UE keyword/name -> sensitivity."""
    edir = ANALYSIS_SOURCES_DIR / "ekosistem_rentan"
    out: Dict[str, str] = {}
    if not edir.exists():
        return out
    for p in sorted(edir.glob("*.csv")):
        try:
            with p.open("r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    vals = [str(v).strip() for v in row.values() if v]
                    if len(vals) >= 2:
                        out[vals[0].lower()] = vals[1]
        except Exception:
            pass
    for p in sorted(edir.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for k, v in data.items():
                    out[str(k).lower()] = str(v)
        except Exception:
            pass
    return out


def _classify_ue_sensitivity(ue_label: str, custom_map: Dict[str, str]) -> Tuple[str, str]:
    low = (ue_label or "").lower()
    for k, v in custom_map.items():
        if k and k in low:
            return v, f"Cocok dengan tabel ekosistem rentan ({k})"
    if any(k in low for k in ("gambut", "mangrove", "karst", "batugamping", "koral", "danau")):
        return "Tinggi (Rentan)", "Ekosistem esensial/rapuh (gambut, karst, mangrove, atau perairan)"
    if any(k in low for k in ("pegunungan", "vulkanik", "kaldera", "rawa")):
        return "Tinggi (Rentan)", "Topografi curam/rawan longsor atau lahan basah sensitif hidrologis"
    if any(k in low for k in ("perbukitan", "fluvial", "aluvial", "kipas")):
        return "Sedang", "Sensitif terhadap erosi, sedimentasi, dan perubahan tata air"
    return "Rendah", "Relatif stabil untuk pemanfaatan terkendali"


def _compute_pl_cross_tab(
    pl_src: Optional[rasterio.DatasetReader],
    grid: Optional[Dict[str, Any]],
    we_names_per_unit: List[str],
    unit_areas_ha: List[float],
    pl_map: Dict[str, Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, List[Dict[str, Any]]]]:
    """Compute overall PL breakdown and per-WE PL cross-tab using vectorized bincount."""
    if not pl_src or not grid:
        return [], {}
    try:
        win = window_from_bounds(*grid["bounds_src"], transform=pl_src.transform).round_offsets().round_lengths()
        band = pl_src.read(1, window=win, out_shape=grid["out_shape"], resampling=Resampling.nearest)
    except Exception:
        return [], {}

    nd = pl_src.nodata if pl_src.nodata is not None else -9999.0
    z = grid["zone_ids"]
    mask_v = (z > 0) & (band != nd) & np.isfinite(band)
    if not np.any(mask_v):
        return [], {}

    zv = z[mask_v]
    bv = band[mask_v]
    unique_codes = [uc for uc in np.unique(bv) if int(uc) != 0]

    # Map each unit index (1..N) -> WE index
    unique_wes = list(dict.fromkeys(we_names_per_unit))
    we_to_id = {w: i + 1 for i, w in enumerate(unique_wes)}
    unit_to_we = np.zeros(len(we_names_per_unit) + 1, dtype=np.int32)
    for idx, w in enumerate(we_names_per_unit):
        unit_to_we[idx + 1] = we_to_id[w]
    we_z = unit_to_we[zv]

    total_ha = sum(unit_areas_ha) or 1.0
    we_area_totals: Dict[str, float] = {}
    for w, a in zip(we_names_per_unit, unit_areas_ha):
        we_area_totals[w] = we_area_totals.get(w, 0.0) + a

    overall_counts: List[Tuple[str, str, int]] = []
    per_we_counts: Dict[str, List[Tuple[str, str, int]]] = {w: [] for w in unique_wes}
    total_px = int(bv.size) or 1
    we_px_totals = np.bincount(we_z, minlength=len(unique_wes) + 1)

    for uc in unique_codes:
        code_str = str(int(uc)) if float(uc).is_integer() else str(round(float(uc), 3))
        label = (pl_map.get(code_str) or {}).get("label") or f"Kelas {code_str}"
        m_uc = bv == uc
        cnt_all = int(np.sum(m_uc))
        if cnt_all > 0:
            overall_counts.append((code_str, label, cnt_all))
        we_cnts = np.bincount(we_z[m_uc], minlength=len(unique_wes) + 1)
        for wid, wname in enumerate(unique_wes, start=1):
            c = int(we_cnts[wid])
            if c > 0:
                per_we_counts[wname].append((code_str, label, c))

    overall_out = [
        {
            "code": c,
            "label": lbl,
            "area_ha": round(cnt / total_px * total_ha, 2),
            "pct": round(cnt / total_px * 100.0, 2),
        }
        for c, lbl, cnt in sorted(overall_counts, key=lambda x: -x[2])[:12]
    ]

    per_we_out: Dict[str, List[Dict[str, Any]]] = {}
    for wid, wname in enumerate(unique_wes, start=1):
        wpx = int(we_px_totals[wid]) or 1
        wha = we_area_totals.get(wname, 0.0)
        per_we_out[wname] = [
            {
                "code": c,
                "label": lbl,
                "area_ha": round(cnt / wpx * wha, 2),
                "pct": round(cnt / wpx * 100.0, 2),
            }
            for c, lbl, cnt in sorted(per_we_counts[wname], key=lambda x: -x[2])[:8]
        ]
    return overall_out, per_we_out


def _compute_admin_coverage(
    admin_path: Optional[str],
    admin_layer: Optional[str],
    fmap: Dict[str, Any],
    aoi_bounds: Tuple[float, float, float, float],
    clip_geom: Any,
) -> Dict[str, Any]:
    if not admin_path:
        return {"prov_count": 0, "kab_count": 0, "kec_count": 0, "desa_count": 0, "provinces": [], "kabupaten": []}
    try:
        avail_layers = [str(r[0]) for r in pyogrio.list_layers(admin_path)]
        target_lyr = "ADMINISTRASI_DESA_AR_062026" if "ADMINISTRASI_DESA_AR_062026" in avail_layers else admin_layer
        info = pyogrio.read_info(admin_path, layer=target_lyr)
        acrs = info.get("crs") or "EPSG:4326"
        bbox_src = transform_bounds("EPSG:4326", acrs, *aoi_bounds)
        adm_f = fmap.get("batas_admin", {})
        pf = adm_f.get("prov_field") or "WADMPR"
        kf = adm_f.get("kab_field") or "WADMKK"
        cf = "WADMKC"
        df = adm_f.get("desa_field") or "WADMKD"
        cols = [c for c in (pf, kf, cf, df) if c]
        gdf = pyogrio.read_dataframe(admin_path, layer=target_lyr, columns=cols, bbox=bbox_src)
        if gdf.empty:
            return {"prov_count": 0, "kab_count": 0, "kec_count": 0, "desa_count": 0, "provinces": [], "kabupaten": []}
        if gdf.crs is None:
            gdf = gdf.set_crs(acrs)
        gdf = gdf.to_crs("EPSG:4326")
        gdf = gdf[gdf.intersects(clip_geom)]
        provs = sorted({str(v).strip() for v in gdf[pf].dropna().unique() if str(v).strip()}) if pf in gdf.columns else []
        kabs = sorted({str(v).strip() for v in gdf[kf].dropna().unique() if str(v).strip()}) if kf in gdf.columns else []
        kecs = len({str(v).strip() for v in gdf[cf].dropna().unique() if str(v).strip()}) if cf in gdf.columns else 0
        desas = len({str(v).strip() for v in gdf[df].dropna().unique() if str(v).strip()}) if df in gdf.columns else len(gdf)
        return {
            "prov_count": len(provs),
            "kab_count": len(kabs),
            "kec_count": kecs,
            "desa_count": desas,
            "provinces": provs[:20],
            "kabupaten": kabs[:40],
        }
    except Exception:
        return {"prov_count": 0, "kab_count": 0, "kec_count": 0, "desa_count": 0, "provinces": [], "kabupaten": []}


def _load_we_metadata_map(
    sources: Dict[str, Any],
    db: Session,
    aoi_bounds: Tuple[float, float, float, float],
    clip_geom: Any,
) -> Dict[str, Dict[str, str]]:
    path, layer = _resolve_source_path(sources.get("batas_we"), db)
    if not path:
        return {}
    try:
        info = pyogrio.read_info(path, layer=layer)
        wcrs = info.get("crs") or "EPSG:4326"
        bbox_src = transform_bounds("EPSG:4326", wcrs, *aoi_bounds)
        df = pyogrio.read_dataframe(path, layer=layer, bbox=bbox_src)
        if df.empty:
            return {}
        if df.crs is None:
            df = df.set_crs(wcrs)
        df = df.to_crs("EPSG:4326")
        df = df[df.intersects(clip_geom)]
        out: Dict[str, Dict[str, str]] = {}
        for _, r in df.iterrows():
            kode = str(r.get("KODE_WE_ID") or r.get("NAMA_WE") or "").strip()
            nama = str(r.get("NAMA_WE") or kode).strip()
            meta = {
                "kode_we": kode,
                "nama_we": nama,
                "pulau": str(r.get("PULAU") or "").strip(),
                "fungsi": str(r.get("FUNGSI") or "").strip(),
                "suku": str(r.get("SUKU") or "").strip(),
                "bahasa": str(r.get("BAHASA") or "").strip(),
                "endemik": str(r.get("ENDEMIK") or "").strip(),
                "unit_desc": str(r.get("UNIT") or "").strip(),
                "admin": str(r.get("ADMIN") or "").strip(),
            }
            if kode:
                out[kode] = meta
            if nama:
                out[nama] = meta
        return out
    except Exception:
        return {}


def _keep_polygons(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Filter/extract only Polygon/MultiPolygon geometries so overlay never sees mixed types."""
    if gdf is None or gdf.empty:
        return gdf
    from shapely.geometry import MultiPolygon as _MP
    from shapely.geometry import Polygon as _P

    def _only_poly(g):
        if g is None or g.is_empty:
            return None
        if isinstance(g, (_P, _MP)):
            return g if g.is_valid else g.buffer(0)
        if g.geom_type == "GeometryCollection":
            polys = [p for p in g.geoms if isinstance(p, (_P, _MP)) and not p.is_empty]
            if not polys:
                return None
            return unary_union(polys)
        return None

    out = gdf.copy()
    out["geometry"] = out.geometry.apply(_only_poly)
    out = out[out.geometry.notna() & (~out.geometry.is_empty)].copy()
    return out


def _update_job_progress(db: Session, job_id: int, progress: int, stage: str) -> None:
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if job:
        job.summary_json = json.dumps({"progress": progress, "stage": stage})
        db.commit()


@router.post("/run")
def run_analysis(payload: RunAnalysisPayload, db: Session = Depends(get_db)):
    aoi_label = payload.aoi_label or payload.aoi_value or "AOI Kustom"
    job = AnalysisJob(
        title=payload.title or f"Analisis {aoi_label}",
        aoi_mode=payload.aoi_mode,
        aoi_label=aoi_label,
        aoi_geojson="{}",
        aggregation_level="ue",
        status="running",
        summary_json=json.dumps({"progress": 5, "stage": "Memulai pekerjaan analisis..."}),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    t = threading.Thread(target=_run_analysis_worker, args=(job.id, payload.model_dump()), daemon=True)
    t.start()

    return {
        "job_id": job.id,
        "title": job.title,
        "status": "running",
        "progress": 5,
        "stage": "Memulai pekerjaan analisis...",
    }


def _run_analysis_worker(job_id: int, payload_dict: Dict[str, Any]) -> None:
    db = SessionLocal()
    try:
        payload = RunAnalysisPayload(**payload_dict)
        _execute_analysis_sync(job_id, payload, db)
    except Exception as exc:
        db.rollback()
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(getattr(exc, "detail", None) or exc)
            db.commit()
    finally:
        db.close()


def _execute_analysis_sync(job_id: int, payload: RunAnalysisPayload, db: Session) -> None:
    cfg = _get_or_create_config(db)
    sources = cfg["sources"]
    fmap = cfg["field_mappings"]
    pl_map = cfg.get("pl_class_scores", DEFAULT_PL_PRESET)
    default_pl = float(cfg.get("default_pl_score", 3.0))

    # 1. Resolve AOI geometry (EPSG:4326) & aggregation mode
    aoi_geom = None
    aoi_label = payload.aoi_label or payload.aoi_value or "AOI Kustom"
    agg_level = "ue"

    _update_job_progress(db, job_id, 15, "Memuat batas AOI...")
    if payload.aoi_mode == "we":
        path, layer = _resolve_source_path(sources.get("batas_we"), db)
        if not path:
            raise HTTPException(status_code=400, detail="Sumber Batas Wilayah Ekoregion belum dikonfigurasi")
        field = fmap["batas_we"].get("we_field") or fmap["batas_we"].get("we_name_field")
        gdf_aoi = _extract_aoi_from_source(path, layer, field, payload.aoi_value or "")
        aoi_geom = unary_union(gdf_aoi.geometry)
        agg_level = "ue"

    elif payload.aoi_mode == "das":
        path, layer = _resolve_source_path(sources.get("batas_das"), db)
        if not path:
            raise HTTPException(status_code=400, detail="Sumber Batas DAS belum dikonfigurasi")
        field = fmap["batas_das"].get("das_name_field") or fmap["batas_das"].get("das_field")
        gdf_aoi = _extract_aoi_from_source(path, layer, field, payload.aoi_value or "")
        aoi_geom = unary_union(gdf_aoi.geometry)
        agg_level = "ue"

    elif payload.aoi_mode == "admin":
        path, layer = _resolve_source_path(sources.get("batas_admin"), db)
        if not path:
            raise HTTPException(status_code=400, detail="Sumber Batas Administrasi belum dikonfigurasi")
        try:
            avail_layers = [str(r[0]) for r in pyogrio.list_layers(path)]
        except Exception:
            avail_layers = []
        if payload.admin_level == "provinsi":
            field = fmap["batas_admin"].get("prov_field")
            agg_level = "kabupaten"
            if "ADMINISTRASI_KAB_KOT_AR_062026" in avail_layers:
                layer = "ADMINISTRASI_KAB_KOT_AR_062026"
        else:
            field = fmap["batas_admin"].get("kab_field")
            agg_level = "desa"
            if "ADMINISTRASI_DESA_AR_062026" in avail_layers:
                layer = "ADMINISTRASI_DESA_AR_062026"
        gdf_aoi = _extract_aoi_from_source(path, layer, field, payload.aoi_value or "")
        aoi_geom = unary_union(gdf_aoi.geometry)

    else:
        if not payload.aoi_geojson:
            raise HTTPException(status_code=400, detail="Geometri AOI tidak ditemukan")
        gj = payload.aoi_geojson
        if gj.get("type") == "FeatureCollection":
            geoms = [shape(f["geometry"]) for f in gj.get("features", []) if f.get("geometry")]
            aoi_geom = unary_union(geoms)
        elif gj.get("type") == "Feature":
            aoi_geom = shape(gj["geometry"])
        else:
            aoi_geom = shape(gj)
        agg_level = "ue"

    if aoi_geom is None or aoi_geom.is_empty:
        raise HTTPException(status_code=400, detail="Geometri AOI kosong")

    aoi_gs_4326 = gpd.GeoSeries([aoi_geom], crs="EPSG:4326")
    aoi_area_ha = float(aoi_gs_4326.to_crs("EPSG:6933").area.iloc[0] / 10000.0)
    aoi_bounds = aoi_geom.bounds
    clip_geom = aoi_geom.simplify(0.0005, preserve_topology=True) if aoi_area_ha > 100000 else aoi_geom

    notes: List[str] = []

    _update_job_progress(db, job_id, 30, "Memotong Unit Ekoregion (UE)...")
    # 2. Load intersecting Unit Ekoregion (UE) polygons
    ue_path, ue_layer = _resolve_source_path(sources.get("ue"), db)
    units_gdf: Optional[gpd.GeoDataFrame] = None
    if ue_path:
        ue_info = pyogrio.read_info(ue_path, layer=ue_layer)
        ue_crs = ue_info.get("crs") or "EPSG:4326"
        bbox_src = transform_bounds("EPSG:4326", ue_crs, *aoi_bounds)
        ue_df = pyogrio.read_dataframe(ue_path, layer=ue_layer, bbox=bbox_src)
        if not ue_df.empty:
            if ue_df.crs is None:
                ue_df = ue_df.set_crs(ue_crs)
            ue_df = ue_df.to_crs("EPSG:4326")
            ue_df = ue_df[ue_df.intersects(clip_geom)].copy()
            ue_df = _keep_polygons(gpd.clip(ue_df, clip_geom))
            units_gdf = ue_df
    if units_gdf is None or units_gdf.empty:
        notes.append("Layer Unit Ekoregion (UE) belum dikonfigurasi atau tidak beririsan; menggunakan poligon AOI tunggal dengan skor biofisik default (3.0).")
        units_gdf = gpd.GeoDataFrame({"_unit_label": [aoi_label]}, geometry=[aoi_geom], crs="EPSG:4326")

    # 3. Optional Aggregation Overlay (Kabupaten or Desa when admin mode)
    _update_job_progress(db, job_id, 40, "Menggabungkan batas agregasi...")
    admin_path, admin_layer = _resolve_source_path(sources.get("batas_admin"), db)
    agg_target_field = None
    if payload.aoi_mode == "admin" and admin_path:
        adm_f = fmap["batas_admin"]
        agg_target_field = adm_f.get("kab_field") if agg_level == "kabupaten" else adm_f.get("desa_field")
        try:
            avail_layers = [str(r[0]) for r in pyogrio.list_layers(admin_path)]
            if agg_level == "kabupaten" and "ADMINISTRASI_KAB_KOT_AR_062026" in avail_layers:
                admin_layer = "ADMINISTRASI_KAB_KOT_AR_062026"
            elif agg_level == "desa" and "ADMINISTRASI_DESA_AR_062026" in avail_layers:
                admin_layer = "ADMINISTRASI_DESA_AR_062026"
        except Exception:
            pass
        if agg_target_field:
            adm_info = pyogrio.read_info(admin_path, layer=admin_layer)
            adm_crs = adm_info.get("crs") or "EPSG:4326"
            adm_bbox = transform_bounds("EPSG:4326", adm_crs, *aoi_bounds)
            adm_df = pyogrio.read_dataframe(admin_path, layer=admin_layer, bbox=adm_bbox)
            if not adm_df.empty:
                prov_f = adm_f.get("prov_field")
                kab_f = adm_f.get("kab_field")
                if agg_level == "kabupaten" and prov_f and prov_f in adm_df.columns and payload.aoi_value:
                    adm_df = adm_df[adm_df[prov_f].astype(str) == str(payload.aoi_value)]
                elif agg_level == "desa" and kab_f and kab_f in adm_df.columns and payload.aoi_value:
                    adm_df = adm_df[adm_df[kab_f].astype(str) == str(payload.aoi_value)]
                if not adm_df.empty:
                    if adm_df.crs is None:
                        adm_df = adm_df.set_crs(adm_crs)
                    adm_df = _keep_polygons(adm_df.to_crs("EPSG:4326"))
                    adm_df = adm_df[[agg_target_field, "geometry"]].rename(columns={agg_target_field: "_agg_name"})
                    units_gdf = _keep_polygons(gpd.overlay(units_gdf, adm_df, how="intersection", keep_geom_type=False))

    _update_job_progress(db, job_id, 50, "Sampling raster JLH, WorldPop & WIUP...")
    # 4. Open Penutupan Lahan COG, JLH Direct Rasters, WorldPop & WIUP
    pl_path, _ = _resolve_source_path(sources.get("pl_cog"), db)
    pl_src = rasterio.open(pl_path) if pl_path else None

    jlh_2026 = _open_jlh_year(2026)
    jlh_2020 = _open_jlh_year(2020)
    jlh_2030 = _open_jlh_year(2030)

    pop_2026_path, _ = _resolve_source_path(sources.get("penduduk"), db)
    pop_2026_src = rasterio.open(pop_2026_path) if pop_2026_path else None
    pop_2020_cands = sorted((ANALYSIS_SOURCES_DIR / "penduduk").glob("*2020*.tif"))
    pop_2020_src = rasterio.open(pop_2020_cands[0]) if pop_2020_cands else None

    wiup_path, wiup_layer = _resolve_source_path(sources.get("wiup"), db)
    wiup_gdf: Optional[gpd.GeoDataFrame] = None
    if wiup_path:
        try:
            w_info = pyogrio.read_info(wiup_path, layer=wiup_layer)
            w_crs = w_info.get("crs") or "EPSG:4326"
            w_bbox = transform_bounds("EPSG:4326", w_crs, *aoi_bounds)
            w_df = pyogrio.read_dataframe(wiup_path, layer=wiup_layer, bbox=w_bbox)
            if not w_df.empty:
                if w_df.crs is None:
                    w_df = w_df.set_crs(w_crs)
                w_df = _keep_polygons(gpd.clip(w_df.to_crs("EPSG:4326"), clip_geom))
                if not w_df.empty:
                    wiup_gdf = w_df
        except Exception:
            wiup_gdf = None

    if not pl_src and not jlh_2026:
        notes.append("Raster COG Penutupan Lahan & JLH langsung belum tersedia untuk AOI ini; menggunakan skor penutupan lahan default (3.0).")

    # 5. Score every unit
    ue_map = fmap["ue"]
    kba_f = ue_map.get("kba_field")
    kva_f = ue_map.get("kva_field")
    kba_sc_f = ue_map.get("kba_score_field")
    kva_sc_f = ue_map.get("kva_score_field")
    ue_name_f = ue_map.get("ue_field")
    we_name_f = ue_map.get("we_field")
    eko_f = ue_map.get("ekosis_field")

    units_eq = units_gdf.to_crs("EPSG:6933")
    units_gdf["_area_ha"] = units_eq.geometry.area / 10000.0
    units_gdf = units_gdf[units_gdf["_area_ha"] > 0.01].copy()

    records: List[Dict[str, Any]] = []
    features_out: List[Dict[str, Any]] = []
    used_direct_jlh = False

    try:
        n_units = len(units_gdf)
        # Vectorized zonal stats: rasterize units ONCE per CRS!
        ref_jlh_src = next(iter(jlh_2026.values()), None) or pl_src
        grid_3857 = _build_zone_grid(ref_jlh_src, units_gdf, max_dim=1000) if ref_jlh_src else None
        grid_pop = _build_zone_grid(pop_2026_src, units_gdf, max_dim=1000) if pop_2026_src else None

        _update_job_progress(db, job_id, 58, "Membaca raster Penutupan Lahan & JLH 2026...")
        pl_scores_list = _zonal_pl_from_grid(pl_src, grid_3857, pl_map, default_pl) if pl_src else [{k: default_pl for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")} for _ in range(n_units)]

        jlh26_vecs = {k: _zonal_stat_from_grid(jlh_2026[k], grid_3857, "mean") for k in jlh_2026} if jlh_2026 else {}
        _update_job_progress(db, job_id, 66, "Membaca seri JLH 2020, 2030 & WorldPop...")
        jlh20_vecs = {k: _zonal_stat_from_grid(jlh_2020[k], grid_3857, "mean") for k in ("pga", "pya", "pku", "ppk") if k in jlh_2020}
        jlh30_vecs = {k: _zonal_stat_from_grid(jlh_2030[k], grid_3857, "mean") for k in ("pga", "pya", "pku", "ppk") if k in jlh_2030}
        pop26_vec = _zonal_stat_from_grid(pop_2026_src, grid_pop, "sum") if pop_2026_src else [0.0] * n_units
        pop20_vec = _zonal_stat_from_grid(pop_2020_src, grid_pop, "sum") if pop_2020_src else [0.0] * n_units

        # Ecological Profile: WE metadata, PL cross-tab, Sensitivity & Admin coverage
        we_meta_map = _load_we_metadata_map(sources, db, aoi_bounds, clip_geom)
        custom_sens_map = _load_custom_sensitivity_table()
        we_keys_per_unit = [
            (we_meta_map.get(str(row.get(we_name_f) or "").strip(), {}).get("nama_we") or str(row.get(we_name_f) or "Lainnya").strip() or "Lainnya")
            for _, row in units_gdf.iterrows()
        ]
        unit_areas_list = [float(x) for x in units_gdf["_area_ha"].tolist()]
        pl_overall, pl_by_we = _compute_pl_cross_tab(pl_src, grid_3857, we_keys_per_unit, unit_areas_list, pl_map)
        admin_coverage = _compute_admin_coverage(admin_path, admin_layer, fmap, aoi_bounds, clip_geom)

        _update_job_progress(db, job_id, 75, "Menghitung 6 JLH, WIUP, Zonasi Z1–Z5 & DPSI...")

        # Precompute WIUP intersection area per unit using spatial index in equal-area CRS
        wiup_areas = [0.0] * n_units
        if wiup_gdf is not None and not wiup_gdf.empty:
            units_eq_w = units_gdf.to_crs("EPSG:6933").reset_index(drop=True)
            wiup_eq_w = wiup_gdf.to_crs("EPSG:6933")
            sidx = units_eq_w.sindex
            for wgeom in wiup_eq_w.geometry:
                if wgeom is None or wgeom.is_empty:
                    continue
                for ci in sidx.intersection(wgeom.bounds):
                    ugeom = units_eq_w.geometry.iloc[ci]
                    inter_g = ugeom.intersection(wgeom)
                    if not inter_g.is_empty:
                        wiup_areas[ci] += float(inter_g.area / 10000.0)

        for pos, (idx, row) in enumerate(units_gdf.iterrows()):
            geom = row.geometry
            area_ha = float(row["_area_ha"])
            area_km2 = max(0.0001, area_ha / 100.0)
            kba_raw = row.get(kba_sc_f) if kba_sc_f else row.get(kba_f)
            kva_raw = row.get(kva_sc_f) if kva_sc_f else row.get(kva_f)
            kba_sc = _score_text_biophysical(kba_raw, is_kba=True)
            kva_sc = _score_text_biophysical(kva_raw, is_kba=False)
            pl_sc = pl_scores_list[pos]

            if len(jlh26_vecs) == 6 and all(jlh26_vecs[k][pos] is not None for k in jlh26_vecs):
                used_direct_jlh = True
                pga = round(float(jlh26_vecs["pga"][pos]), 3)
                pya = round(float(jlh26_vecs["pya"][pos]), 3)
                pku = round(float(jlh26_vecs["pku"][pos]), 3)
                ppk = round(float(jlh26_vecs["ppk"][pos]), 3)
                phk = round(float(jlh26_vecs["phk"][pos]), 3)
                pgn = round(float(jlh26_vecs["pgn"][pos]), 3)
            else:
                pga = round(0.28 * kba_sc + 0.12 * kva_sc + 0.60 * pl_sc["pga"], 3)
                pya = round(0.32 * kba_sc + 0.08 * kva_sc + 0.60 * pl_sc["pya"], 3)
                pku = round(0.15 * kba_sc + 0.25 * kva_sc + 0.60 * pl_sc["pku"], 3)
                ppk = round(0.20 * kba_sc + 0.20 * kva_sc + 0.60 * pl_sc["ppk"], 3)
                phk = round(0.24 * kba_sc + 0.16 * kva_sc + 0.60 * pl_sc["phk"], 3)
                pgn = round(0.28 * kba_sc + 0.12 * kva_sc + 0.60 * pl_sc["pgn"], 3)

            ijr = round((pga + pya + pku + ppk) / 4.0, 3)
            ijp = pgn
            bio_r = round((kba_sc + kva_sc) / 2.0, 3)
            pl_r = round(sum(pl_sc.values()) / 6.0, 3)
            gapr = round(bio_r - pl_r, 3)
            zona = _classify_zonasi(bio_r, pl_r)

            ijr_2020 = None
            if len(jlh20_vecs) == 4 and all(jlh20_vecs[k][pos] is not None for k in jlh20_vecs):
                ijr_2020 = round(sum(float(jlh20_vecs[k][pos]) for k in jlh20_vecs) / 4.0, 3)

            ijr_2030 = None
            if len(jlh30_vecs) == 4 and all(jlh30_vecs[k][pos] is not None for k in jlh30_vecs):
                ijr_2030 = round(sum(float(jlh30_vecs[k][pos]) for k in jlh30_vecs) / 4.0, 3)

            delta_ijr = round(ijr - ijr_2020, 3) if ijr_2020 is not None else None

            pop_2026 = round(float(pop26_vec[pos] or 0.0), 1)
            pop_2020 = round(float(pop20_vec[pos] or 0.0), 1)
            pop_density = round(pop_2026 / area_km2, 2)
            wiup_ha = round(wiup_areas[pos], 2)

            d_flag = 1 if pop_density >= 100.0 else 0
            p_flag = 1 if (pl_r < 2.6 or wiup_ha > 0.0) else 0
            s_flag = 1 if ijr < 2.6 else 0
            i_flag = 1 if (delta_ijr is not None and delta_ijr < -0.05) else 0
            dpsi_score = d_flag + p_flag + s_flag + i_flag

            ue_label = str(row.get(ue_name_f) or row.get("_unit_label") or f"Unit {idx}")
            agg_key = str(row.get("_agg_name") or ue_label)
            raw_we = str(row.get(we_name_f) or "").strip()
            we_info = we_meta_map.get(raw_we, {})
            we_display = we_info.get("nama_we") or raw_we or "Lainnya"
            sens_level, sens_reason = _classify_ue_sensitivity(ue_label, custom_sens_map)

            props = {
                "unit_label": ue_label,
                "agg_group": agg_key,
                "we": we_display,
                "we_code": raw_we,
                "ekosistem": str(row.get(eko_f) or ""),
                "sensitivity_level": sens_level,
                "sensitivity_reason": sens_reason,
                "area_ha": round(area_ha, 2),
                "kba_score": round(kba_sc, 2),
                "kva_score": round(kva_sc, 2),
                "pga": pga,
                "pya": pya,
                "pku": pku,
                "ppk": ppk,
                "phk": phk,
                "pgn": pgn,
                "ijr": ijr,
                "ijp": ijp,
                "ijr_2020": ijr_2020,
                "ijr_2030": ijr_2030,
                "delta_ijr": delta_ijr,
                "bio_r": bio_r,
                "pl_r": pl_r,
                "gapr": gapr,
                "zonasi": zona,
                "zonasi_label": ZONASI_META[zona]["name"],
                "zonasi_color": ZONASI_META[zona]["color"],
                "mining_suitability": K_SUITABILITY_META[zona]["code"],
                "pop_2026": pop_2026,
                "pop_2020": pop_2020,
                "pop_density": pop_density,
                "wiup_ha": wiup_ha,
                "dpsi_score": dpsi_score,
                "dpsi_label": DPSI_META[dpsi_score]["label"],
                "dpsi_color": DPSI_META[dpsi_score]["color"],
            }
            records.append(props)
            out_geom = geom.simplify(0.0005, preserve_topology=True) if n_units > 300 else geom
            features_out.append({"type": "Feature", "properties": props, "geometry": mapping(out_geom)})
    finally:
        if pl_src is not None:
            pl_src.close()
        for d in (jlh_2026, jlh_2020, jlh_2030):
            for s in d.values():
                s.close()
        if pop_2026_src is not None:
            pop_2026_src.close()
        if pop_2020_src is not None:
            pop_2020_src.close()

    if used_direct_jlh:
        notes.insert(0, "Menggunakan raster JLH 2026 langsung (dan seri 2020 / proyeksi 2030 bila tersedia) dari folder jlh/.")

    if not records:
        raise HTTPException(status_code=400, detail="Tidak ada poligon hasil yang valid dalam AOI")

    total_ha = sum(r["area_ha"] for r in records) or 1.0
    total_pop_2026 = sum(r["pop_2026"] for r in records)
    total_pop_2020 = sum(r["pop_2020"] for r in records)
    for r in records:
        if total_pop_2026 > 0:
            pop_share = r["pop_2026"] / total_pop_2026
            area_share = r["area_ha"] / total_ha
            r["ik_index"] = round(pop_share / max(1e-6, area_share), 2)
        else:
            r["ik_index"] = 0.0

    mean_jlh = {
        k: round(sum(r[k] * r["area_ha"] for r in records) / total_ha, 3)
        for k in ("pga", "pya", "pku", "ppk", "phk", "pgn", "ijr", "ijp", "bio_r", "pl_r", "gapr")
    }

    # Fase 2 summaries
    r20 = [r for r in records if r["ijr_2020"] is not None]
    r30 = [r for r in records if r["ijr_2030"] is not None]
    ijr_2020_mean = round(sum(r["ijr_2020"] * r["area_ha"] for r in r20) / (sum(r["area_ha"] for r in r20) or 1.0), 3) if r20 else None
    ijr_2030_mean = round(sum(r["ijr_2030"] * r["area_ha"] for r in r30) / (sum(r["area_ha"] for r in r30) or 1.0), 3) if r30 else None

    jlh_dynamics = {
        "has_series": bool(r20 or r30),
        "ijr_2020": ijr_2020_mean,
        "ijr_2026": mean_jlh["ijr"],
        "ijr_2030": ijr_2030_mean,
        "delta_2020_2026": round(mean_jlh["ijr"] - ijr_2020_mean, 3) if ijr_2020_mean is not None else None,
        "delta_2026_2030": round(ijr_2030_mean - mean_jlh["ijr"], 3) if ijr_2030_mean is not None else None,
    }

    population_summary = {
        "total_2026": round(total_pop_2026),
        "total_2020": round(total_pop_2020),
        "density_km2": round(total_pop_2026 / max(0.01, total_ha / 100.0), 2),
        "growth_pct": round(((total_pop_2026 - total_pop_2020) / total_pop_2020 * 100.0), 2) if total_pop_2020 > 0 else None,
        "high_ik_area_pct": round(sum(r["area_ha"] for r in records if r["ik_index"] >= 1.5) / total_ha * 100.0, 2),
    }

    total_wiup_ha = round(sum(r["wiup_ha"] for r in records), 2)
    top_permits = []
    if wiup_gdf is not None and not wiup_gdf.empty:
        w_eq = wiup_gdf.to_crs("EPSG:6933")
        wiup_gdf = wiup_gdf.copy()
        wiup_gdf["_ha"] = w_eq.geometry.area / 10000.0
        for _, wr in wiup_gdf.sort_values("_ha", ascending=False).head(10).iterrows():
            top_permits.append({
                "operator": str(wr.get("nmoprt") or wr.get("skblok") or "-"),
                "commodity": str(wr.get("tiptmb") or wr.get("tipopr") or "-"),
                "kab": str(wr.get("kab") or "-"),
                "area_ha": round(float(wr["_ha"]), 2),
            })

    wiup_summary = {
        "total_wiup_ha": total_wiup_ha,
        "overlap_pct": round(total_wiup_ha / total_ha * 100.0, 2),
        "permit_count": int(len(wiup_gdf)) if wiup_gdf is not None else 0,
        "by_zonasi": [
            {
                "zona": zc,
                "k_code": K_SUITABILITY_META[zc]["code"],
                "k_label": K_SUITABILITY_META[zc]["label"],
                "wiup_ha": round(sum(r["wiup_ha"] for r in records if r["zonasi"] == zc), 2),
            }
            for zc in ZONASI_META
        ],
        "top_permits": top_permits,
    }

    dpsi_summary = [
        {
            "score": sc,
            "label": meta["label"],
            "color": meta["color"],
            "area_ha": round(sum(r["area_ha"] for r in records if r["dpsi_score"] == sc), 2),
            "pct": round(sum(r["area_ha"] for r in records if r["dpsi_score"] == sc) / total_ha * 100.0, 2),
        }
        for sc, meta in DPSI_META.items()
    ]

    zonasi_summary = []
    for zcode, meta in ZONASI_META.items():
        ha = round(sum(r["area_ha"] for r in records if r["zonasi"] == zcode), 2)
        zonasi_summary.append({
            "code": zcode,
            "name": meta["name"],
            "color": meta["color"],
            "area_ha": ha,
            "pct": round(ha / total_ha * 100.0, 2),
        })

    spearman = _spearman_matrix({
        k.upper(): [r[k] for r in records]
        for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")
    })

    # Aggregation table
    agg_buckets: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        agg_buckets.setdefault(r["agg_group"], []).append(r)

    aggregations = []
    for gname, rows in agg_buckets.items():
        gha = sum(x["area_ha"] for x in rows) or 1.0
        z_areas = {zc: sum(x["area_ha"] for x in rows if x["zonasi"] == zc) for zc in ZONASI_META}
        dom_z = max(z_areas.items(), key=lambda kv: kv[1])[0]
        aggregations.append({
            "name": gname,
            "area_ha": round(gha, 2),
            "pct": round(gha / total_ha * 100.0, 2),
            "pga": round(sum(x["pga"] * x["area_ha"] for x in rows) / gha, 2),
            "pya": round(sum(x["pya"] * x["area_ha"] for x in rows) / gha, 2),
            "pku": round(sum(x["pku"] * x["area_ha"] for x in rows) / gha, 2),
            "ppk": round(sum(x["ppk"] * x["area_ha"] for x in rows) / gha, 2),
            "phk": round(sum(x["phk"] * x["area_ha"] for x in rows) / gha, 2),
            "pgn": round(sum(x["pgn"] * x["area_ha"] for x in rows) / gha, 2),
            "ijr": round(sum(x["ijr"] * x["area_ha"] for x in rows) / gha, 2),
            "gapr": round(sum(x["gapr"] * x["area_ha"] for x in rows) / gha, 2),
            "dominant_zonasi": dom_z,
        })
    aggregations.sort(key=lambda x: -x["area_ha"])

    # Build Ecological Profile (WE breakdown, UE breakdown, Sensitivity, Admin coverage, PL cross-tab)
    we_buckets: Dict[str, List[Dict[str, Any]]] = {}
    ue_buckets: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        we_buckets.setdefault(r["we"] or "Lainnya", []).append(r)
        ue_buckets.setdefault(r["unit_label"], []).append(r)

    we_breakdown = []
    for wname, rows in we_buckets.items():
        wha = sum(x["area_ha"] for x in rows) or 1.0
        # Dominant UE inside this WE
        ue_in_we: Dict[str, float] = {}
        for x in rows:
            ue_in_we[x["unit_label"]] = ue_in_we.get(x["unit_label"], 0.0) + x["area_ha"]
        dom_ue, dom_ue_ha = max(ue_in_we.items(), key=lambda kv: kv[1])
        meta = we_meta_map.get(rows[0].get("we_code") or wname, we_meta_map.get(wname, {}))
        we_breakdown.append({
            "kode_we": meta.get("kode_we") or rows[0].get("we_code") or "",
            "nama_we": wname,
            "pulau": meta.get("pulau") or "",
            "area_ha": round(wha, 2),
            "area_km2": round(wha / 100.0, 2),
            "pct": round(wha / total_ha * 100.0, 2),
            "dominant_ue": dom_ue,
            "dominant_ue_pct": round(dom_ue_ha / wha * 100.0, 2),
            "fungsi": meta.get("fungsi") or "",
            "suku": meta.get("suku") or "",
            "bahasa": meta.get("bahasa") or "",
            "endemik": meta.get("endemik") or "",
            "pl_breakdown": pl_by_we.get(wname, []),
        })
    we_breakdown.sort(key=lambda x: -x["area_ha"])

    ue_breakdown = []
    for uname, rows in ue_buckets.items():
        uha = sum(x["area_ha"] for x in rows)
        ue_breakdown.append({
            "unit_label": uname,
            "area_ha": round(uha, 2),
            "pct": round(uha / total_ha * 100.0, 2),
            "sensitivity_level": rows[0]["sensitivity_level"],
            "sensitivity_reason": rows[0]["sensitivity_reason"],
            "we_list": sorted({x["we"] for x in rows if x["we"]}),
        })
    ue_breakdown.sort(key=lambda x: -x["area_ha"])

    rentan_ha = round(sum(r["area_ha"] for r in records if "Tinggi" in r["sensitivity_level"]), 2)
    ecological_profile = {
        "area_ha": round(aoi_area_ha, 2),
        "area_km2": round(aoi_area_ha / 100.0, 2),
        "we_count": len(we_breakdown),
        "ue_class_count": len(ue_breakdown),
        "rentan_area_ha": rentan_ha,
        "rentan_pct": round(rentan_ha / total_ha * 100.0, 2),
        "admin_coverage": admin_coverage,
        "we_breakdown": we_breakdown,
        "ue_breakdown": ue_breakdown[:25],
        "pl_overall": pl_overall,
    }

    summary = {
        "aoi_area_ha": round(aoi_area_ha, 2),
        "analyzed_area_ha": round(total_ha, 2),
        "unit_count": len(records),
        "aggregation_level": agg_level,
        "bounds": list(aoi_bounds),
        "mean_jlh": mean_jlh,
        "jlh_classes": {k: _classify_jlh(mean_jlh[k]) for k in ("pga", "pya", "pku", "ppk", "phk", "pgn")},
        "zonasi_summary": zonasi_summary,
        "spearman": spearman,
        "aggregations": aggregations,
        "jlh_dynamics": jlh_dynamics,
        "population_summary": population_summary,
        "wiup_summary": wiup_summary,
        "dpsi_summary": dpsi_summary,
        "ecological_profile": ecological_profile,
        "notes": notes,
    }

    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if not job:
        return
    out_path = ANALYSIS_RESULTS_DIR / f"job_{job.id}.geojson"
    out_path.write_text(json.dumps({"type": "FeatureCollection", "features": features_out}), encoding="utf-8")

    job.aoi_geojson = json.dumps({"type": "Feature", "properties": {"label": aoi_label}, "geometry": mapping(aoi_geom)})
    job.aggregation_level = agg_level
    job.status = "completed"
    job.summary_json = json.dumps(summary)
    job.result_geojson_path = str(out_path)
    db.commit()


# ---------------------------------------------------------------------------
# Endpoints: Jobs & Exports
# ---------------------------------------------------------------------------

@router.get("/jobs")
def list_analysis_jobs(db: Session = Depends(get_db)):
    jobs = db.query(AnalysisJob).order_by(AnalysisJob.id.desc()).limit(30).all()
    return [
        {
            "id": j.id,
            "title": j.title,
            "aoi_mode": j.aoi_mode,
            "aoi_label": j.aoi_label,
            "aggregation_level": j.aggregation_level,
            "status": j.status,
            "created_at": j.created_at.isoformat() if j.created_at else None,
        }
        for j in jobs
    ]


@router.get("/jobs/{job_id}")
def get_analysis_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Hasil analisis tidak ditemukan")
    summ = json.loads(job.summary_json or "{}")
    return {
        "id": job.id,
        "job_id": job.id,
        "title": job.title,
        "aoi_mode": job.aoi_mode,
        "aoi_label": job.aoi_label,
        "aggregation_level": job.aggregation_level,
        "status": job.status,
        "error_message": job.error_message,
        "progress": summ.get("progress", 100 if job.status == "completed" else 0),
        "stage": summ.get("stage", ""),
        "aoi_geojson": json.loads(job.aoi_geojson or "{}"),
        "summary": summ,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }


@router.get("/jobs/{job_id}/geojson")
def get_analysis_geojson(job_id: int, db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if not job or not job.result_geojson_path or not Path(job.result_geojson_path).exists():
        raise HTTPException(status_code=404, detail="GeoJSON hasil tidak ditemukan")
    return JSONResponse(content=json.loads(Path(job.result_geojson_path).read_text(encoding="utf-8")))


@router.get("/jobs/{job_id}/export")
def export_analysis_job(job_id: int, format: str = Query("csv"), db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if not job or not job.result_geojson_path or not Path(job.result_geojson_path).exists():
        raise HTTPException(status_code=404, detail="Data hasil tidak ditemukan")

    fmt = format.lower()
    if fmt == "geojson":
        return FileResponse(job.result_geojson_path, media_type="application/geo+json", filename=f"analisis_{job.id}.geojson")

    if fmt == "csv":
        summary = json.loads(job.summary_json or "{}")
        rows = summary.get("aggregations", [])
        buf = io.StringIO()
        if rows:
            writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="analisis_{job.id}.csv"'},
        )

    if fmt == "shp":
        gdf = gpd.read_file(job.result_geojson_path)
        with tempfile.TemporaryDirectory() as tmp:
            shp_dir = Path(tmp) / "shp"
            shp_dir.mkdir()
            gdf.to_file(shp_dir / f"analisis_{job.id}.shp")
            zip_bytes = io.BytesIO()
            with zipfile.ZipFile(zip_bytes, "w", zipfile.ZIP_DEFLATED) as zf:
                for f in shp_dir.iterdir():
                    zf.write(f, arcname=f.name)
            zip_bytes.seek(0)
            return StreamingResponse(
                zip_bytes,
                media_type="application/zip",
                headers={"Content-Disposition": f'attachment; filename="analisis_{job.id}_shp.zip"'},
            )

    raise HTTPException(status_code=400, detail="Format ekspor harus csv, geojson, atau shp")


# ---------------------------------------------------------------------------
# Endpoints: Grounded Spatial AI Thread (Gemini + Map Action Sync)
# ---------------------------------------------------------------------------

class ThreadChatPayload(BaseModel):
    question: str


def _compute_group_bounds(geojson_path: Optional[str], group_name: Optional[str]) -> Optional[List[float]]:
    if not geojson_path or not group_name or not Path(geojson_path).exists():
        return None
    try:
        gj = json.loads(Path(geojson_path).read_text(encoding="utf-8"))
        q = group_name.strip().lower()
        geoms = []
        for feat in gj.get("features", []):
            props = feat.get("properties") or {}
            ag = str(props.get("agg_group") or "").strip().lower()
            ul = str(props.get("unit_label") or "").strip().lower()
            if ag == q or ul == q or q in ag:
                geoms.append(shape(feat["geometry"]))
        if not geoms:
            return None
        b = unary_union(geoms).bounds
        return [round(float(x), 5) for x in b]
    except Exception:
        return None


def _call_gemini_grounded(question: str, context_data: Dict[str, Any], history: List[Dict[str, str]]) -> Dict[str, Any]:
    api_key = (settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()
    model = (settings.GEMINI_MODEL or "gemini-3.5-flash-lite").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY belum dikonfigurasi")

    system_prompt = (
        "Anda adalah asisten analis spasial lingkungan hidup (KLH/BPLH) untuk platform GEOSTEVIA.\n"
        "ATURAN KETAT:\n"
        "1. Jawab pertanyaan pengguna dalam Bahasa Indonesia yang ringkas, jelas, dan berbasis bukti.\n"
        "2. DILARANG KERAS mengarang angka. Gunakan HANYA angka dari DATA_ANALISIS di bawah ini.\n"
        "3. Sinkronkan jawaban dengan peta dengan mengisi map_action:\n"
        "   - theme: salah satu dari ['zonasi','dpsi_score','ijr','ijr_2030','delta_ijr','pop_density','gapr','pga','pya','pku','ppk','phk','pgn'] atau null jika tidak perlu ganti layer.\n"
        "   - highlight_group: nama PERSIS dari daftar aggregations[].name bila jawaban menyoroti suatu wilayah/unit tertentu, atau null.\n"
        "   - label: keterangan singkat aksi peta (misal 'Menampilkan layer DPSI & fokus ke Kabupaten Sintang').\n"
        "4. Kembalikan HANYA JSON valid dengan format:\n"
        '{"answer": "...", "map_action": {"theme": ..., "highlight_group": ..., "label": ...}}'
    )

    hist_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history[-6:])
    user_prompt = (
        f"DATA_ANALISIS:\n{json.dumps(context_data, ensure_ascii=False)}\n\n"
        f"RIWAYAT_SINGKAT:\n{hist_text}\n\n"
        f"PERTANYAAN_PENGGUNA:\n{question}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    text = raw["candidates"][0]["content"]["parts"][0]["text"]
    parsed = json.loads(text)
    if not isinstance(parsed, dict) or "answer" not in parsed:
        raise ValueError("Respons Gemini tidak sesuai format JSON")
    return parsed


@router.get("/jobs/{job_id}/thread")
def get_analysis_thread(job_id: int, db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Hasil analisis tidak ditemukan")
    msgs = (
        db.query(AnalysisThreadMessage)
        .filter(AnalysisThreadMessage.job_id == job_id)
        .order_by(AnalysisThreadMessage.id.asc())
        .all()
    )
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "map_action": json.loads(m.map_action_json) if m.map_action_json else None,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in msgs
    ]


@router.delete("/jobs/{job_id}/thread")
def clear_analysis_thread(job_id: int, db: Session = Depends(get_db)):
    db.query(AnalysisThreadMessage).filter(AnalysisThreadMessage.job_id == job_id).delete()
    db.commit()
    return {"status": "ok"}


@router.post("/jobs/{job_id}/chat")
def chat_analysis_thread(job_id: int, payload: ThreadChatPayload, db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Hasil analisis tidak ditemukan")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Analisis belum selesai diproses")

    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Pertanyaan tidak boleh kosong")

    summ = json.loads(job.summary_json or "{}")
    context_data = {
        "title": job.title,
        "aoi_mode": job.aoi_mode,
        "aoi_label": job.aoi_label,
        "aggregation_level": job.aggregation_level,
        "aoi_area_ha": summ.get("aoi_area_ha"),
        "unit_count": summ.get("unit_count"),
        "mean_jlh": summ.get("mean_jlh"),
        "jlh_classes": summ.get("jlh_classes"),
        "zonasi_summary": summ.get("zonasi_summary"),
        "jlh_dynamics": summ.get("jlh_dynamics"),
        "population_summary": summ.get("population_summary"),
        "wiup_summary": summ.get("wiup_summary"),
        "dpsi_summary": summ.get("dpsi_summary"),
        "spearman": summ.get("spearman"),
        "aggregations": (summ.get("aggregations") or [])[:25],
    }

    prev_msgs = (
        db.query(AnalysisThreadMessage)
        .filter(AnalysisThreadMessage.job_id == job_id)
        .order_by(AnalysisThreadMessage.id.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in prev_msgs]

    user_msg = AnalysisThreadMessage(job_id=job_id, role="user", content=question)
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    try:
        ai_res = _call_gemini_grounded(question, context_data, history)
        answer_text = str(ai_res.get("answer") or "")
        map_action = ai_res.get("map_action") or {}
    except Exception as exc:
        # Deterministic fallback if Gemini fails
        aggs = summ.get("aggregations") or []
        top_agg = aggs[0] if aggs else None
        answer_text = (
            f"Ringkasan untuk **{job.title}** ({summ.get('aoi_area_ha')} ha): "
            f"IJR rata-rata **{summ.get('mean_jlh', {}).get('ijr')}**, "
            f"Penduduk 2026 **{summ.get('population_summary', {}).get('total_2026')} jiwa**, "
            f"WIUP **{summ.get('wiup_summary', {}).get('total_wiup_ha')} ha**."
            + (f" Wilayah terluas adalah **{top_agg['name']}** ({top_agg['area_ha']} ha, zona {top_agg['dominant_zonasi']})." if top_agg else "")
            + f"\n\n*(Catatan fallback: {exc})*"
        )
        map_action = {"theme": "zonasi", "highlight_group": top_agg["name"] if top_agg else None, "label": "Tampilkan Zonasi"}

    if isinstance(map_action, dict):
        hg = map_action.get("highlight_group")
        if hg:
            zb = _compute_group_bounds(job.result_geojson_path, str(hg))
            if zb:
                map_action["zoom_bounds"] = zb
    else:
        map_action = None

    asst_msg = AnalysisThreadMessage(
        job_id=job_id,
        role="assistant",
        content=answer_text,
        map_action_json=json.dumps(map_action) if map_action else None,
    )
    db.add(asst_msg)
    db.commit()
    db.refresh(asst_msg)

    return {
        "user_message": {
            "id": user_msg.id,
            "role": user_msg.role,
            "content": user_msg.content,
            "map_action": None,
            "created_at": user_msg.created_at.isoformat() if user_msg.created_at else None,
        },
        "assistant_message": {
            "id": asst_msg.id,
            "role": asst_msg.role,
            "content": asst_msg.content,
            "map_action": map_action,
            "created_at": asst_msg.created_at.isoformat() if asst_msg.created_at else None,
        },
    }


@router.post("/jobs/{job_id}/ecological-narrative")
def generate_ecological_narrative(job_id: int, force: bool = Query(False), db: Session = Depends(get_db)):
    """Generate & cache structured AI ecological analysis (UE potensi/limitasi, PL cross-analysis, Sosbud & Kehati)."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Hasil analisis tidak ditemukan")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Analisis belum selesai")

    summ = json.loads(job.summary_json or "{}")
    if summ.get("ecological_narrative") and not force:
        return summ["ecological_narrative"]

    eco = summ.get("ecological_profile") or {}
    if not eco:
        raise HTTPException(status_code=400, detail="Profil ekologis belum tersedia pada job ini; jalankan analisis ulang.")

    api_key = (settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()
    model = (settings.GEMINI_MODEL or "gemini-3.5-flash-lite").strip()

    prompt_ctx = {
        "title": job.title,
        "area_ha": eco.get("area_ha"),
        "area_km2": eco.get("area_km2"),
        "admin_coverage": eco.get("admin_coverage"),
        "we_breakdown": eco.get("we_breakdown", [])[:10],
        "ue_top": eco.get("ue_breakdown", [])[:10],
        "pl_overall": eco.get("pl_overall", [])[:10],
        "rentan_pct": eco.get("rentan_pct"),
    }

    system_prompt = (
        "Anda adalah pakar ekologi lanskap, geomorfologi, dan perencanaan lingkungan hidup (KLH/BPLH).\n"
        "Susun analisis Karakteristik Ekologis Wilayah yang KOMPREHENSIF dalam Bahasa Indonesia berbasis DATA_EKOLOGIS.\n"
        "ATURAN:\n"
        "1. Gunakan angka luasan & persentase PERSIS dari DATA_EKOLOGIS.\n"
        "2. Untuk tiap UE dominan (keseluruhan & per WE), jelaskan fungsi ekologis, potensi, limitasi fisik/kerawanan, pengelolaan yang baik, dan sebutkan referensi ilmiah relevan yang konsisten.\n"
        "3. Untuk cross-analisis Tutupan Lahan per WE, bandingkan potensi & limitasi ekologis dengan kondisi tutupan lahan eksisting lalu beri arahan fokus pengelolaan spesifik.\n"
        "4. Analisis Sosial Budaya (dari atribut suku & bahasa: pola kehidupan & penghidupan), Keanekaragaman Hayati (dari atribut endemik + flora/fauna khas), dan Keterkaitan Batas Ekologis vs Administratif.\n"
        "5. Kembalikan HANYA JSON valid dengan skema:\n"
        '{"ue_dominant_analysis":[{"ue_name":"...","we_name":"...","deskripsi_fungsi":"...","potensi":"...","limitasi":"...","pengelolaan_baik":"...","referensi_ilmiah":"..."}],'
        '"cross_pl_ekoregion_analysis":[{"we_name":"...","dominant_pl_summary":"...","kesesuaian_potensi_eksisting":"...","arahan_fokus_pengelolaan":"..."}],'
        '"sosbud_kehati_keterkaitan":{"sosial_budaya":"...","keanekaragaman_hayati":"...","keterkaitan_ekologis_administratif":"..."}}'
    )

    narrative: Dict[str, Any]
    try:
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY tidak tersedia")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": f"DATA_EKOLOGIS:\n{json.dumps(prompt_ctx, ensure_ascii=False)}"}]}],
            "generationConfig": {"temperature": 0.25, "responseMimeType": "application/json"},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=35) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        narrative = json.loads(raw["candidates"][0]["content"]["parts"][0]["text"])
    except Exception as exc:
        we_list = eco.get("we_breakdown") or []
        ue_top = (eco.get("ue_breakdown") or [{}])[0]
        narrative = {
            "ue_dominant_analysis": [
                {
                    "ue_name": ue_top.get("unit_label", "Unit Ekoregion Dominan"),
                    "we_name": ", ".join(ue_top.get("we_list", [])) or "-",
                    "deskripsi_fungsi": "Unit ekologis utama penyangga hidrologi, siklus nutrien, dan habitat alami wilayah.",
                    "potensi": "Mendukung jasa pengaturan air, penyimpanan karbon, dan produktivitas biomassa.",
                    "limitasi": f"Sensitivitas ekologis {ue_top.get('sensitivity_level', 'Sedang')}: {ue_top.get('sensitivity_reason', '')}",
                    "pengelolaan_baik": "Pertahankan tutupan vegetasi alami pada zona hulu dan terapkan pemanfaatan berkelanjutan.",
                    "referensi_ilmiah": "KLH/BPLH (2025) Pedoman Deskripsi Wilayah Ekoregion Indonesia; Bailey (2004).",
                }
            ],
            "cross_pl_ekoregion_analysis": [
                {
                    "we_name": w["nama_we"],
                    "dominant_pl_summary": ", ".join(f"{p['label']} ({p['pct']}%)" for p in w.get("pl_breakdown", [])[:3]) or "-",
                    "kesesuaian_potensi_eksisting": "Evaluasi keselarasan antara fungsi alami WE dengan tutupan lahan eksisting.",
                    "arahan_fokus_pengelolaan": "Fokus pada perlindungan tutupan bervegetasi dan rehabilitasi lahan terbuka.",
                }
                for w in we_list[:5]
            ],
            "sosbud_kehati_keterkaitan": {
                "sosial_budaya": f"Suku tercatat: {', '.join(w.get('suku','') for w in we_list if w.get('suku')) or '-'}.",
                "keanekaragaman_hayati": f"Spesies endemik tercatat: {', '.join(w.get('endemik','') for w in we_list if w.get('endemik')) or '-'}.",
                "keterkaitan_ekologis_administratif": f"Mencakup {eco.get('admin_coverage',{}).get('kab_count',0)} kab/kota dan {eco.get('admin_coverage',{}).get('desa_count',0)} desa lintas batas ekologis.",
            },
            "_fallback_note": str(exc),
        }

    summ["ecological_narrative"] = narrative
    job.summary_json = json.dumps(summ)
    db.commit()
    return narrative
