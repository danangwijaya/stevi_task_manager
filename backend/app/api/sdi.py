import io
import json
import math
import os
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import geopandas as gpd
import numpy as np
import rasterio
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from PIL import Image
from pydantic import BaseModel
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds
from shapely.geometry import mapping, shape
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_admin
from app.db.models import SpatialDataset, SpatialFeature, User
from app.db.session import get_db

router = APIRouter()

SDI_STORAGE_DIR = Path(__file__).resolve().parents[2] / "data" / "sdi_datasets"
SDI_STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "dataset").lower()).strip("-")
    return slug[:80] or "dataset"


def _unique_slug(db: Session, base_name: str) -> str:
    base = _slugify(base_name)
    candidate = base
    idx = 2
    while db.query(SpatialDataset).filter(SpatialDataset.slug == candidate).first():
        candidate = f"{base}-{idx}"
        idx += 1
    return candidate


def _json_safe(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        f = float(val)
        return None if (math.isnan(f) or math.isinf(f)) else f
    if isinstance(val, (np.bool_,)):
        return bool(val)
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="ignore")
    try:
        import pandas as pd
        if pd.isna(val):
            return None
    except Exception:
        pass
    return val


def _safe_extract_zip(zip_path: Path, dest_dir: Path) -> None:
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = (dest_dir / member.filename).resolve()
            if not str(target).startswith(str(dest_dir.resolve())):
                raise HTTPException(status_code=400, detail="Invalid zip archive path")
        zf.extractall(dest_dir)


def _find_vector_source(extract_dir: Path) -> tuple[Path, str]:
    gdbs = list(extract_dir.rglob("*.gdb"))
    if gdbs:
        return gdbs[0], "gdb"
    gpkgs = list(extract_dir.rglob("*.gpkg"))
    if gpkgs:
        return gpkgs[0], "gpkg"
    shps = list(extract_dir.rglob("*.shp"))
    if shps:
        return shps[0], "shp"
    geojsons = list(extract_dir.rglob("*.geojson")) + list(extract_dir.rglob("*.json"))
    if geojsons:
        return geojsons[0], "geojson"
    raise HTTPException(
        status_code=400,
        detail="Arsip ZIP tidak berisi file .shp, .gdb, .gpkg, atau .geojson yang valid.",
    )


def _serialize_dataset(ds: SpatialDataset) -> Dict[str, Any]:
    return {
        "id": ds.id,
        "name": ds.name,
        "slug": ds.slug,
        "description": ds.description or "",
        "data_type": ds.data_type,
        "source_format": ds.source_format,
        "geometry_type": ds.geometry_type,
        "srid": ds.srid,
        "feature_count": ds.feature_count,
        "bbox": json.loads(ds.bbox_json) if ds.bbox_json else None,
        "fields_schema": json.loads(ds.fields_schema_json) if ds.fields_schema_json else [],
        "raster_meta": json.loads(ds.raster_meta_json) if ds.raster_meta_json else None,
        "symbology": json.loads(ds.symbology_json) if ds.symbology_json else None,
        "publish_wms": bool(ds.publish_wms),
        "publish_tms": bool(ds.publish_tms),
        "publish_wfs": bool(ds.publish_wfs),
        "is_public": bool(ds.is_public),
        "created_at": ds.created_at.isoformat() if ds.created_at else None,
        "updated_at": ds.updated_at.isoformat() if ds.updated_at else None,
    }


class DatasetUpdatePayload(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    publish_wms: Optional[bool] = None
    publish_tms: Optional[bool] = None
    publish_wfs: Optional[bool] = None
    is_public: Optional[bool] = None
    symbology: Optional[Dict[str, Any]] = None


@router.get("/datasets")
def list_datasets(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    rows = db.query(SpatialDataset).order_by(SpatialDataset.created_at.desc()).all()
    return [_serialize_dataset(r) for r in rows]


@router.get("/datasets/public")
def list_public_datasets(db: Session = Depends(get_db)):
    rows = (
        db.query(SpatialDataset)
        .filter(SpatialDataset.is_public == True)  # noqa: E712
        .filter(
            (SpatialDataset.publish_wms == True)  # noqa: E712
            | (SpatialDataset.publish_tms == True)  # noqa: E712
            | (SpatialDataset.publish_wfs == True)  # noqa: E712
        )
        .order_by(SpatialDataset.created_at.desc())
        .all()
    )
    return [_serialize_dataset(r) for r in rows]


@router.post("/datasets/upload", status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str = Form(""),
    description: str = Form(""),
    layer_name: str = Form(""),
    publish_wms: bool = Form(True),
    publish_tms: bool = Form(True),
    publish_wfs: bool = Form(True),
    is_public: bool = Form(True),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    filename = file.filename or "upload"
    ext = Path(filename).suffix.lower()
    display_name = name.strip() or Path(filename).stem.replace("_", " ").replace("-", " ").title()
    slug = _unique_slug(db, display_name)

    ds_dir = SDI_STORAGE_DIR / slug
    raw_dir = ds_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    raw_file = raw_dir / Path(filename).name
    try:
        with open(raw_file, "wb") as out_f:
            while chunk := await file.read(1024 * 1024):
                out_f.write(chunk)

        if ext in (".tif", ".tiff"):
            return _ingest_raster(
                db=db,
                ds_dir=ds_dir,
                src_path=raw_file,
                name=display_name,
                slug=slug,
                description=description,
                publish_wms=publish_wms,
                publish_tms=publish_tms,
                is_public=is_public,
                user_id=current_admin.id,
            )

        if ext == ".zip":
            extract_dir = raw_dir / "extracted"
            extract_dir.mkdir(exist_ok=True)
            _safe_extract_zip(raw_file, extract_dir)
            vec_path, fmt = _find_vector_source(extract_dir)
        elif ext in (".geojson", ".json"):
            vec_path, fmt = raw_file, "geojson"
        elif ext == ".gpkg":
            vec_path, fmt = raw_file, "gpkg"
        else:
            raise HTTPException(
                status_code=400,
                detail="Format tidak didukung. Gunakan .zip (SHP/GDB), .gpkg, .geojson, atau .tif/.tiff (GeoTIFF).",
            )

        return _ingest_vector(
            db=db,
            ds_dir=ds_dir,
            src_path=vec_path,
            source_format=fmt,
            layer_name=layer_name.strip() or None,
            name=display_name,
            slug=slug,
            description=description,
            publish_wms=publish_wms,
            publish_tms=publish_tms,
            publish_wfs=publish_wfs,
            is_public=is_public,
            user_id=current_admin.id,
        )
    except HTTPException:
        shutil.rmtree(ds_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(ds_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=f"Gagal memproses dataset: {str(exc)}")


def _ingest_vector(
    db: Session,
    ds_dir: Path,
    src_path: Path,
    source_format: str,
    layer_name: Optional[str],
    name: str,
    slug: str,
    description: str,
    publish_wms: bool,
    publish_tms: bool,
    publish_wfs: bool,
    is_public: bool,
    user_id: int,
) -> Dict[str, Any]:
    read_kwargs: Dict[str, Any] = {}
    if layer_name:
        read_kwargs["layer"] = layer_name
    gdf = gpd.read_file(src_path, **read_kwargs)
    if gdf.empty:
        raise HTTPException(status_code=400, detail="Dataset vektor kosong (0 fitur).")

    gdf = gdf[gdf.geometry.notnull() & ~gdf.geometry.is_empty].copy()
    if gdf.empty:
        raise HTTPException(status_code=400, detail="Semua geometri pada dataset kosong/tidak valid.")

    orig_srid = gdf.crs.to_epsg() if gdf.crs else 4326
    if gdf.crs is not None and orig_srid != 4326:
        gdf = gdf.to_crs(epsg=4326)

    gpkg_out = ds_dir / "dataset.gpkg"
    gdf.to_file(gpkg_out, driver="GPKG")

    bounds = [float(x) for x in gdf.total_bounds]  # [minx, miny, maxx, maxy]
    geom_types = sorted(set(str(gt) for gt in gdf.geometry.geom_type.dropna().unique()))
    geom_type = geom_types[0] if len(geom_types) == 1 else "GeometryCollection"

    prop_cols = [c for c in gdf.columns if c != gdf.geometry.name]
    fields_schema = [{"name": str(c), "type": str(gdf[c].dtype)} for c in prop_cols]

    default_symbology = {
        "mode": "single",
        "fillColor": "#0B63CE",
        "fillOpacity": 0.45,
        "strokeColor": "#0B63CE",
        "strokeWidth": 1.8,
        "pointRadius": 6,
    }

    ds = SpatialDataset(
        name=name,
        slug=slug,
        description=description,
        data_type="vector",
        source_format=source_format,
        geometry_type=geom_type,
        srid=orig_srid or 4326,
        feature_count=len(gdf),
        bbox_json=json.dumps(bounds),
        fields_schema_json=json.dumps(fields_schema),
        file_path=str(gpkg_out),
        symbology_json=json.dumps(default_symbology),
        publish_wms=publish_wms,
        publish_tms=publish_tms,
        publish_wfs=publish_wfs,
        is_public=is_public,
        created_by=user_id,
    )
    db.add(ds)
    db.flush()

    batch: List[SpatialFeature] = []
    for idx, row in enumerate(gdf.itertuples(index=False), start=1):
        geom = getattr(row, gdf.geometry.name)
        minx, miny, maxx, maxy = geom.bounds
        props = {str(col): _json_safe(getattr(row, col)) for col in prop_cols}
        batch.append(
            SpatialFeature(
                dataset_id=ds.id,
                fid=idx,
                properties_json=json.dumps(props, ensure_ascii=False),
                geometry_geojson=json.dumps(mapping(geom)),
                minx=float(minx),
                miny=float(miny),
                maxx=float(maxx),
                maxy=float(maxy),
            )
        )
        if len(batch) >= 500:
            db.bulk_save_objects(batch)
            batch.clear()

    if batch:
        db.bulk_save_objects(batch)

    db.commit()
    db.refresh(ds)
    return _serialize_dataset(ds)


def _ingest_raster(
    db: Session,
    ds_dir: Path,
    src_path: Path,
    name: str,
    slug: str,
    description: str,
    publish_wms: bool,
    publish_tms: bool,
    is_public: bool,
    user_id: int,
) -> Dict[str, Any]:
    cog_path = ds_dir / "raster.tif"
    with rasterio.open(src_path) as src:
        if src.crs is None:
            raise HTTPException(status_code=400, detail="GeoTIFF tidak memiliki informasi CRS/proyeksi.")
        bounds_4326 = list(transform_bounds(src.crs, "EPSG:4326", *src.bounds, densify_pts=21))
        orig_srid = src.crs.to_epsg() or 4326

        profile = src.profile.copy()
        profile.update(tiled=True, blockxsize=256, blockysize=256, compress="deflate")

        band_stats = []
        with rasterio.open(cog_path, "w", **profile) as dst:
            for b in range(1, src.count + 1):
                arr = src.read(b)
                dst.write(arr, b)
                valid = arr[arr != src.nodata] if src.nodata is not None else arr
                valid = valid[~np.isnan(valid)] if np.issubdtype(valid.dtype, np.floating) else valid
                if valid.size > 0:
                    band_stats.append({
                        "band": b,
                        "min": float(np.min(valid)),
                        "max": float(np.max(valid)),
                        "mean": float(np.mean(valid)),
                    })
                else:
                    band_stats.append({"band": b, "min": 0.0, "max": 255.0, "mean": 0.0})
            dst.build_overviews([2, 4, 8, 16], Resampling.nearest)

        raster_meta = {
            "width": src.width,
            "height": src.height,
            "bands": src.count,
            "dtype": str(src.dtypes[0]),
            "nodata": _json_safe(src.nodata),
            "band_stats": band_stats,
        }

    default_symbology = (
        {"mode": "raster_rgb", "bands": [1, 2, 3], "opacity": 0.85, "stretch": "minmax"}
        if raster_meta["bands"] >= 3
        else {
            "mode": "raster_pseudocolor",
            "band": 1,
            "ramp": "viridis",
            "min": raster_meta["band_stats"][0]["min"],
            "max": raster_meta["band_stats"][0]["max"],
            "opacity": 0.85,
        }
    )

    ds = SpatialDataset(
        name=name,
        slug=slug,
        description=description,
        data_type="raster",
        source_format="geotiff",
        geometry_type="Raster",
        srid=orig_srid,
        feature_count=0,
        bbox_json=json.dumps([float(x) for x in bounds_4326]),
        raster_meta_json=json.dumps(raster_meta),
        file_path=str(cog_path),
        symbology_json=json.dumps(default_symbology),
        publish_wms=publish_wms,
        publish_tms=publish_tms,
        publish_wfs=False,
        is_public=is_public,
        created_by=user_id,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return _serialize_dataset(ds)


@router.get("/datasets/{dataset_id}")
def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan")
    return _serialize_dataset(ds)


@router.patch("/datasets/{dataset_id}")
def update_dataset(
    dataset_id: int,
    payload: DatasetUpdatePayload,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan")
    if payload.name is not None:
        ds.name = payload.name.strip() or ds.name
    if payload.description is not None:
        ds.description = payload.description
    if payload.publish_wms is not None:
        ds.publish_wms = payload.publish_wms
    if payload.publish_tms is not None:
        ds.publish_tms = payload.publish_tms
    if payload.publish_wfs is not None:
        ds.publish_wfs = payload.publish_wfs if ds.data_type == "vector" else False
    if payload.is_public is not None:
        ds.is_public = payload.is_public
    if payload.symbology is not None:
        ds.symbology_json = json.dumps(payload.symbology)

    db.commit()
    db.refresh(ds)
    return _serialize_dataset(ds)


@router.delete("/datasets/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan")
    ds_dir = SDI_STORAGE_DIR / ds.slug
    db.delete(ds)
    db.commit()
    shutil.rmtree(ds_dir, ignore_errors=True)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/datasets/{dataset_id}/preview")
def preview_dataset_vector(
    dataset_id: int,
    limit: int = Query(500, ge=1, le=2000),
    bbox: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan")
    if ds.data_type != "vector":
        return {"type": "Raster", "bbox": json.loads(ds.bbox_json) if ds.bbox_json else None}

    q = db.query(SpatialFeature).filter(SpatialFeature.dataset_id == dataset_id)
    if bbox:
        try:
            minx, miny, maxx, maxy = [float(x) for x in bbox.split(",")]
            q = q.filter(
                SpatialFeature.maxx >= minx,
                SpatialFeature.minx <= maxx,
                SpatialFeature.maxy >= miny,
                SpatialFeature.miny <= maxy,
            )
        except Exception:
            pass

    feats = q.order_by(SpatialFeature.fid.asc()).limit(limit).all()
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": f.id,
                "properties": {"_fid": f.fid, **json.loads(f.properties_json)},
                "geometry": json.loads(f.geometry_geojson),
            }
            for f in feats
        ],
    }


def _tile_bounds_3857(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    origin = 20037508.342789244
    tile_span = (2.0 * origin) / (2 ** z)
    minx = -origin + x * tile_span
    maxx = -origin + (x + 1) * tile_span
    maxy = origin - y * tile_span
    miny = origin - (y + 1) * tile_span
    return minx, miny, maxx, maxy


@router.get("/datasets/{dataset_id}/tiles/{z}/{x}/{y}.png")
def render_raster_tile(
    dataset_id: int,
    z: int,
    x: int,
    y: int,
    db: Session = Depends(get_db),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds or ds.data_type != "raster" or not ds.file_path or not os.path.exists(ds.file_path):
        raise HTTPException(status_code=404, detail="Raster tile tidak ditemukan")

    minx, miny, maxx, maxy = _tile_bounds_3857(z, x, y)
    sym = json.loads(ds.symbology_json) if ds.symbology_json else {}
    meta = json.loads(ds.raster_meta_json) if ds.raster_meta_json else {}
    stats = meta.get("band_stats", [])

    with rasterio.open(ds.file_path) as src:
        tile_transform = transform_from_bounds(minx, miny, maxx, maxy, 256, 256)
        with WarpedVRT(
            src,
            crs="EPSG:3857",
            transform=tile_transform,
            width=256,
            height=256,
            resampling=Resampling.bilinear,
        ) as vrt:
            bands_to_read = [1, 2, 3] if src.count >= 3 and sym.get("mode") == "raster_rgb" else [int(sym.get("band", 1))]
            bands_to_read = [b for b in bands_to_read if 1 <= b <= src.count] or [1]
            data = vrt.read(bands_to_read)

    alpha = np.full((256, 256), 255, dtype=np.uint8)
    nodata = meta.get("nodata")
    if nodata is not None:
        alpha = np.where(data[0] == nodata, 0, 255).astype(np.uint8)
    elif np.issubdtype(data.dtype, np.floating):
        alpha = np.where(np.isnan(data[0]), 0, 255).astype(np.uint8)
    else:
        alpha = np.where(np.all(data == 0, axis=0), 0, 255).astype(np.uint8)

    if len(bands_to_read) == 3:
        rgb = np.zeros((256, 256, 3), dtype=np.uint8)
        for i, b_idx in enumerate(bands_to_read):
            b_stat = stats[b_idx - 1] if b_idx - 1 < len(stats) else {"min": 0, "max": 255}
            lo, hi = b_stat.get("min", 0), b_stat.get("max", 255)
            span = (hi - lo) if hi > lo else 1.0
            norm = np.clip((data[i].astype(np.float32) - lo) / span * 255.0, 0, 255).astype(np.uint8)
            rgb[:, :, i] = norm
        rgba = np.dstack([rgb, alpha])
    else:
        lo = float(sym.get("min", stats[0]["min"] if stats else 0))
        hi = float(sym.get("max", stats[0]["max"] if stats else 255))
        span = (hi - lo) if hi > lo else 1.0
        t = np.clip((data[0].astype(np.float32) - lo) / span, 0.0, 1.0)
        ramp = sym.get("ramp", "viridis")
        if ramp == "grayscale":
            v = np.clip(255.0 * t, 0, 255).astype(np.uint8)
            r, g, b = v, v, v
        elif ramp == "blues":
            r = np.clip(255.0 * (0.92 - 0.85 * t), 0, 255).astype(np.uint8)
            g = np.clip(255.0 * (0.96 - 0.65 * t), 0, 255).astype(np.uint8)
            b = np.clip(255.0 * (1.0 - 0.35 * t), 0, 255).astype(np.uint8)
        elif ramp == "ndvi":
            r = np.clip(255.0 * np.where(t < 0.5, 0.75 - 0.4 * t, 0.55 - 0.9 * (t - 0.5)), 0, 255).astype(np.uint8)
            g = np.clip(255.0 * (0.20 + 0.72 * t), 0, 255).astype(np.uint8)
            b = np.clip(255.0 * (0.12 + 0.15 * (1.0 - t)), 0, 255).astype(np.uint8)
        elif ramp == "terrain":
            r = np.clip(255.0 * np.where(t < 0.5, 0.15 + 1.1 * t, 0.70 + 0.25 * (t - 0.5)), 0, 255).astype(np.uint8)
            g = np.clip(255.0 * np.where(t < 0.5, 0.45 + 0.7 * t, 0.80 - 0.55 * (t - 0.5)), 0, 255).astype(np.uint8)
            b = np.clip(255.0 * np.where(t < 0.3, 0.65 - t, 0.25 + 0.5 * (t - 0.3)), 0, 255).astype(np.uint8)
        elif ramp == "inferno":
            r = np.clip(255.0 * (0.05 + 0.95 * (t ** 0.7)), 0, 255).astype(np.uint8)
            g = np.clip(255.0 * (t ** 1.7), 0, 255).astype(np.uint8)
            b = np.clip(255.0 * (0.45 * np.sin(t * np.pi)), 0, 255).astype(np.uint8)
        else:
            # Viridis-inspired ramp (deep purple -> teal -> green -> yellow)
            r = np.clip(255.0 * (0.27 + 0.70 * (t ** 1.6)), 0, 255).astype(np.uint8)
            g = np.clip(255.0 * (0.05 + 0.85 * t), 0, 255).astype(np.uint8)
            b = np.clip(255.0 * (0.33 + 0.35 * np.sin(t * np.pi) - 0.25 * t), 0, 255).astype(np.uint8)
        rgba = np.stack([r, g, b, alpha], axis=-1)

    opacity = float(sym.get("opacity", 1.0))
    if 0.0 <= opacity < 1.0:
        rgba[:, :, 3] = np.clip(rgba[:, :, 3].astype(np.float32) * opacity, 0, 255).astype(np.uint8)

    img = Image.fromarray(rgba, mode="RGBA")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


# ---------------- TAHAP 2: FEATURE CRUD, COLUMNS & EXPORT ----------------

class FeatureCreatePayload(BaseModel):
    properties: Dict[str, Any] = {}
    geometry: Dict[str, Any]


class FeatureUpdatePayload(BaseModel):
    properties: Optional[Dict[str, Any]] = None
    geometry: Optional[Dict[str, Any]] = None


class ColumnAddPayload(BaseModel):
    name: str
    default_value: Any = ""


def _recompute_dataset_bounds(db: Session, ds: SpatialDataset) -> None:
    agg = (
        db.query(
            func.count(SpatialFeature.id),
            func.min(SpatialFeature.minx),
            func.min(SpatialFeature.miny),
            func.max(SpatialFeature.maxx),
            func.max(SpatialFeature.maxy),
        )
        .filter(SpatialFeature.dataset_id == ds.id)
        .first()
    )
    cnt, minx, miny, maxx, maxy = agg
    ds.feature_count = int(cnt or 0)
    if cnt and minx is not None:
        ds.bbox_json = json.dumps([float(minx), float(miny), float(maxx), float(maxy)])


@router.get("/datasets/{dataset_id}/features")
def list_features(
    dataset_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds or ds.data_type != "vector":
        raise HTTPException(status_code=404, detail="Dataset vektor tidak ditemukan")

    q = db.query(SpatialFeature).filter(SpatialFeature.dataset_id == dataset_id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(SpatialFeature.properties_json.ilike(term))

    total = q.count()
    items = (
        q.order_by(SpatialFeature.fid.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": f.id,
                "fid": f.fid,
                "properties": json.loads(f.properties_json or "{}"),
                "geometry": json.loads(f.geometry_geojson),
                "bbox": [f.minx, f.miny, f.maxx, f.maxy],
            }
            for f in items
        ],
    }


@router.post("/datasets/{dataset_id}/features", status_code=status.HTTP_201_CREATED)
def create_feature(
    dataset_id: int,
    payload: FeatureCreatePayload,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds or ds.data_type != "vector":
        raise HTTPException(status_code=404, detail="Dataset vektor tidak ditemukan")

    try:
        geom = shape(payload.geometry)
        if geom.is_empty or not geom.is_valid:
            geom = geom.buffer(0)
        if geom.is_empty:
            raise ValueError("Geometri kosong")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Geometri tidak valid: {exc}")

    max_fid = (
        db.query(func.max(SpatialFeature.fid))
        .filter(SpatialFeature.dataset_id == dataset_id)
        .scalar()
        or 0
    )
    schema = json.loads(ds.fields_schema_json) if ds.fields_schema_json else []
    props = {col["name"]: payload.properties.get(col["name"], None) for col in schema}
    for k, v in payload.properties.items():
        if k not in props:
            props[k] = v
            schema.append({"name": k, "type": "object"})

    minx, miny, maxx, maxy = geom.bounds
    feat = SpatialFeature(
        dataset_id=dataset_id,
        fid=int(max_fid) + 1,
        properties_json=json.dumps(props, ensure_ascii=False),
        geometry_geojson=json.dumps(mapping(geom)),
        minx=float(minx),
        miny=float(miny),
        maxx=float(maxx),
        maxy=float(maxy),
    )
    db.add(feat)
    ds.fields_schema_json = json.dumps(schema)
    db.flush()
    _recompute_dataset_bounds(db, ds)
    db.commit()
    db.refresh(feat)

    return {
        "id": feat.id,
        "fid": feat.fid,
        "properties": json.loads(feat.properties_json),
        "geometry": json.loads(feat.geometry_geojson),
        "bbox": [feat.minx, feat.miny, feat.maxx, feat.maxy],
        "dataset_feature_count": ds.feature_count,
    }


@router.patch("/datasets/{dataset_id}/features/{feature_id}")
def update_feature(
    dataset_id: int,
    feature_id: int,
    payload: FeatureUpdatePayload,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    feat = (
        db.query(SpatialFeature)
        .filter(SpatialFeature.id == feature_id, SpatialFeature.dataset_id == dataset_id)
        .first()
    )
    if not ds or not feat:
        raise HTTPException(status_code=404, detail="Fitur tidak ditemukan")

    if payload.properties is not None:
        current_props = json.loads(feat.properties_json or "{}")
        current_props.update(payload.properties)
        feat.properties_json = json.dumps(current_props, ensure_ascii=False)

    if payload.geometry is not None:
        try:
            geom = shape(payload.geometry)
            if geom.is_empty or not geom.is_valid:
                geom = geom.buffer(0)
            if geom.is_empty:
                raise ValueError("Geometri kosong")
            minx, miny, maxx, maxy = geom.bounds
            feat.geometry_geojson = json.dumps(mapping(geom))
            feat.minx = float(minx)
            feat.miny = float(miny)
            feat.maxx = float(maxx)
            feat.maxy = float(maxy)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Geometri tidak valid: {exc}")

    db.flush()
    _recompute_dataset_bounds(db, ds)
    db.commit()
    db.refresh(feat)

    return {
        "id": feat.id,
        "fid": feat.fid,
        "properties": json.loads(feat.properties_json),
        "geometry": json.loads(feat.geometry_geojson),
        "bbox": [feat.minx, feat.miny, feat.maxx, feat.maxy],
    }


@router.delete("/datasets/{dataset_id}/features/{feature_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feature(
    dataset_id: int,
    feature_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    feat = (
        db.query(SpatialFeature)
        .filter(SpatialFeature.id == feature_id, SpatialFeature.dataset_id == dataset_id)
        .first()
    )
    if not ds or not feat:
        raise HTTPException(status_code=404, detail="Fitur tidak ditemukan")
    db.delete(feat)
    db.flush()
    _recompute_dataset_bounds(db, ds)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/datasets/{dataset_id}/columns")
def add_column(
    dataset_id: int,
    payload: ColumnAddPayload,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds or ds.data_type != "vector":
        raise HTTPException(status_code=404, detail="Dataset vektor tidak ditemukan")
    col_name = re.sub(r"[^a-zA-Z0-9_]+", "_", payload.name.strip()).strip("_")
    if not col_name:
        raise HTTPException(status_code=400, detail="Nama kolom tidak valid")

    schema = json.loads(ds.fields_schema_json) if ds.fields_schema_json else []
    if any(c["name"].lower() == col_name.lower() for c in schema):
        raise HTTPException(status_code=400, detail=f"Kolom '{col_name}' sudah ada")

    schema.append({"name": col_name, "type": "object"})
    ds.fields_schema_json = json.dumps(schema)

    feats = db.query(SpatialFeature).filter(SpatialFeature.dataset_id == dataset_id).all()
    for f in feats:
        props = json.loads(f.properties_json or "{}")
        props[col_name] = payload.default_value
        f.properties_json = json.dumps(props, ensure_ascii=False)

    db.commit()
    return {"fields_schema": schema}


@router.delete("/datasets/{dataset_id}/columns/{col_name}")
def delete_column(
    dataset_id: int,
    col_name: str,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds or ds.data_type != "vector":
        raise HTTPException(status_code=404, detail="Dataset vektor tidak ditemukan")

    schema = [c for c in (json.loads(ds.fields_schema_json) if ds.fields_schema_json else []) if c["name"] != col_name]
    ds.fields_schema_json = json.dumps(schema)

    feats = db.query(SpatialFeature).filter(SpatialFeature.dataset_id == dataset_id).all()
    for f in feats:
        props = json.loads(f.properties_json or "{}")
        if col_name in props:
            props.pop(col_name, None)
            f.properties_json = json.dumps(props, ensure_ascii=False)

    db.commit()
    return {"fields_schema": schema}


@router.get("/datasets/{dataset_id}/export")
def export_dataset(
    dataset_id: int,
    fmt: str = Query("geojson", pattern="^(geojson|gpkg|shp)$"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds or ds.data_type != "vector":
        raise HTTPException(status_code=404, detail="Dataset vektor tidak ditemukan")

    feats = (
        db.query(SpatialFeature)
        .filter(SpatialFeature.dataset_id == dataset_id)
        .order_by(SpatialFeature.fid.asc())
        .all()
    )
    if not feats:
        raise HTTPException(status_code=400, detail="Dataset tidak memiliki fitur untuk diekspor")

    records = []
    for f in feats:
        props = json.loads(f.properties_json or "{}")
        props["_fid"] = f.fid
        props["geometry"] = shape(json.loads(f.geometry_geojson))
        records.append(props)

    gdf = gpd.GeoDataFrame(records, geometry="geometry", crs="EPSG:4326")

    if fmt == "geojson":
        content = gdf.to_json().encode("utf-8")
        return Response(
            content=content,
            media_type="application/geo+json",
            headers={"Content-Disposition": f'attachment; filename="{ds.slug}.geojson"'},
        )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        if fmt == "gpkg":
            out_file = tmp_path / f"{ds.slug}.gpkg"
            gdf.to_file(out_file, driver="GPKG")
            return Response(
                content=out_file.read_bytes(),
                media_type="application/geopackage+sqlite3",
                headers={"Content-Disposition": f'attachment; filename="{ds.slug}.gpkg"'},
            )
        else:
            shp_dir = tmp_path / "shp"
            shp_dir.mkdir()
            shp_file = shp_dir / f"{ds.slug}.shp"
            gdf.to_file(shp_file, driver="ESRI Shapefile")
            zip_file = tmp_path / f"{ds.slug}_shp.zip"
            with zipfile.ZipFile(zip_file, "w", zipfile.ZIP_DEFLATED) as zf:
                for p in shp_dir.iterdir():
                    zf.write(p, arcname=p.name)
            return Response(
                content=zip_file.read_bytes(),
                media_type="application/zip",
                headers={"Content-Disposition": f'attachment; filename="{ds.slug}_shp.zip"'},
            )


# ---------------- TAHAP 3: SYMBOLOGY STUDIO, CLASSIFY, SLD & LYRX ----------------

PALETTES = {
    "ekoregion": ["#16A34A", "#0EA5E9", "#F59E0B", "#8B5CF6", "#EC4899", "#14B8A6", "#EF4444", "#84CC16", "#6366F1", "#F97316"],
    "viridis": ["#440154", "#414487", "#2A788E", "#22A884", "#7AD151", "#FDE725"],
    "spectral": ["#9E0142", "#D53E4F", "#F46D43", "#FDAE61", "#FEE08B", "#E6F598", "#ABDDA4", "#66C2A5", "#3288BD", "#5E4FA2"],
    "greens": ["#EDF8E9", "#BAE4B3", "#74C476", "#31A354", "#006D2C"],
    "blues": ["#EFF3FF", "#BDD7E7", "#6BAED6", "#3182BD", "#08519C"],
    "reds": ["#FEE5D9", "#FCAE91", "#FB6A4A", "#DE2D26", "#A50F15"],
}


def _sample_palette(palette_name: str, count: int) -> List[str]:
    cols = PALETTES.get(palette_name, PALETTES["ekoregion"])
    if count <= len(cols):
        if palette_name == "ekoregion" or count == len(cols):
            return cols[:count]
        idxs = np.linspace(0, len(cols) - 1, count).round().astype(int)
        return [cols[i] for i in idxs]
    return [cols[i % len(cols)] for i in range(count)]


@router.get("/datasets/{dataset_id}/classify")
def classify_field(
    dataset_id: int,
    field: str = Query(...),
    method: str = Query("unique", pattern="^(unique|equal_interval|quantile)$"),
    classes: int = Query(5, ge=2, le=12),
    palette: str = Query("ekoregion"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds or ds.data_type != "vector":
        raise HTTPException(status_code=404, detail="Dataset vektor tidak ditemukan")

    feats = db.query(SpatialFeature.properties_json).filter(SpatialFeature.dataset_id == dataset_id).all()
    values = []
    for (pjson,) in feats:
        props = json.loads(pjson or "{}")
        if field in props and props[field] is not None and props[field] != "":
            values.append(props[field])

    if not values:
        raise HTTPException(status_code=400, detail=f"Kolom '{field}' tidak memiliki nilai untuk diklasifikasi.")

    if method == "unique":
        counts: Dict[str, int] = {}
        for v in values:
            k = str(v)
            counts[k] = counts.get(k, 0) + 1
        top_keys = sorted(counts.keys(), key=lambda k: (-counts[k], k))[:30]
        colors = _sample_palette(palette, len(top_keys))
        rules = [
            {
                "value": k,
                "label": f"{k} ({counts[k]})",
                "fillColor": colors[i],
                "fillOpacity": 0.65,
                "strokeColor": "#1E293B",
                "strokeWidth": 1.2,
            }
            for i, k in enumerate(top_keys)
        ]
        return {"mode": "categorized", "field": field, "palette": palette, "rules": rules}

    nums = []
    for v in values:
        try:
            nums.append(float(v))
        except Exception:
            pass
    if len(nums) < 2:
        raise HTTPException(status_code=400, detail=f"Kolom '{field}' tidak berisi cukup nilai numerik untuk klasifikasi {method}.")

    arr = np.array(nums, dtype=float)
    n_cls = min(classes, len(np.unique(arr)))
    if n_cls < 2:
        n_cls = 2

    if method == "quantile":
        edges = np.quantile(arr, np.linspace(0, 1, n_cls + 1)).tolist()
    else:
        edges = np.linspace(float(arr.min()), float(arr.max()), n_cls + 1).tolist()

    colors = _sample_palette(palette if palette != "ekoregion" else "viridis", n_cls)
    rules = []
    for i in range(n_cls):
        lo = float(edges[i])
        hi = float(edges[i + 1])
        rules.append({
            "min": round(lo, 4),
            "max": round(hi, 4),
            "label": f"{lo:.2f} – {hi:.2f}",
            "fillColor": colors[i],
            "fillOpacity": 0.7,
            "strokeColor": "#1E293B",
            "strokeWidth": 1.2,
        })
    return {"mode": "graduated", "field": field, "method": method, "palette": palette, "rules": rules}


def _rgba_arr_to_hex(rgba: Any) -> tuple[str, float]:
    if isinstance(rgba, (list, tuple)) and len(rgba) >= 3:
        r, g, b = int(rgba[0]), int(rgba[1]), int(rgba[2])
        a = float(rgba[3]) / 255.0 if len(rgba) >= 4 else 1.0
        return f"#{r:02x}{g:02x}{b:02x}", round(a, 2)
    return "#0B63CE", 0.55


def _extract_cim_symbol_style(symbol_obj: Dict[str, Any]) -> Dict[str, Any]:
    fill_color = "#0B63CE"
    fill_opacity = 0.55
    stroke_color = "#1E293B"
    stroke_width = 1.5
    layers = symbol_obj.get("symbol", {}).get("symbolLayers", []) or symbol_obj.get("symbolLayers", [])
    for lyr in layers:
        ltype = lyr.get("type", "")
        if "SolidFill" in ltype:
            fill_color, fill_opacity = _rgba_arr_to_hex(lyr.get("color", {}).get("values"))
        elif "SolidStroke" in ltype:
            stroke_color, _ = _rgba_arr_to_hex(lyr.get("color", {}).get("values"))
            stroke_width = float(lyr.get("width", 1.5))
    return {
        "fillColor": fill_color,
        "fillOpacity": fill_opacity,
        "strokeColor": stroke_color,
        "strokeWidth": stroke_width,
    }


def _parse_lyrx_json(raw_bytes: bytes) -> Dict[str, Any]:
    doc = json.loads(raw_bytes.decode("utf-8"))
    layer_defs = doc.get("layerDefinitions", [])
    if not layer_defs:
        raise ValueError("File .lyrx tidak memiliki layerDefinitions.")
    renderer = layer_defs[0].get("renderer", {})
    rtype = renderer.get("type", "")

    if "UniqueValueRenderer" in rtype:
        fields = renderer.get("fields", [])
        field = fields[0] if fields else ""
        rules = []
        for grp in renderer.get("groups", []):
            for cls in grp.get("classes", []):
                vals = cls.get("values", [])
                val = vals[0].get("fieldValues", [""])[0] if vals else ""
                st = _extract_cim_symbol_style(cls.get("symbol", {}))
                rules.append({"value": str(val), "label": cls.get("label", str(val)), **st})
        return {"mode": "categorized", "field": field, "rules": rules, "source": "lyrx"}

    if "ClassBreaksRenderer" in rtype:
        field = renderer.get("field", "")
        rules = []
        prev_min = float(renderer.get("minimumBreak", 0))
        for brk in renderer.get("breaks", []):
            upper = float(brk.get("upperBound", prev_min))
            st = _extract_cim_symbol_style(brk.get("symbol", {}))
            rules.append({
                "min": prev_min,
                "max": upper,
                "label": brk.get("label", f"{prev_min:.2f} - {upper:.2f}"),
                **st,
            })
            prev_min = upper
        return {"mode": "graduated", "field": field, "rules": rules, "source": "lyrx"}

    st = _extract_cim_symbol_style(renderer.get("symbol", {}))
    return {"mode": "single", **st, "source": "lyrx"}


def _parse_sld_xml(raw_bytes: bytes) -> Dict[str, Any]:
    root = ET.fromstring(raw_bytes)

    def find_all_local(node: ET.Element, local_name: str) -> List[ET.Element]:
        return [el for el in node.iter() if el.tag.split("}")[-1] == local_name]

    def find_first_local(node: ET.Element, local_name: str) -> Optional[ET.Element]:
        for el in node.iter():
            if el.tag.split("}")[-1] == local_name:
                return el
        return None

    def extract_rule_style(rule_el: ET.Element) -> Dict[str, Any]:
        fill_color = "#0B63CE"
        fill_opacity = 0.55
        stroke_color = "#1E293B"
        stroke_width = 1.5
        for sym_tag in ("PolygonSymbolizer", "PointSymbolizer", "LineSymbolizer"):
            sym_el = find_first_local(rule_el, sym_tag)
            if sym_el is None:
                continue
            for param in find_all_local(sym_el, "CssParameter") + find_all_local(sym_el, "SvgParameter"):
                pname = param.attrib.get("name", "")
                val = (param.text or "").strip()
                if not val:
                    continue
                if pname == "fill":
                    fill_color = val
                elif pname == "fill-opacity":
                    try:
                        fill_opacity = float(val)
                    except Exception:
                        pass
                elif pname == "stroke":
                    stroke_color = val
                elif pname == "stroke-width":
                    try:
                        stroke_width = float(val)
                    except Exception:
                        pass
        return {
            "fillColor": fill_color,
            "fillOpacity": fill_opacity,
            "strokeColor": stroke_color,
            "strokeWidth": stroke_width,
        }

    sld_rules = find_all_local(root, "Rule")
    if not sld_rules:
        raise ValueError("File .sld tidak mengandung elemen <Rule>.")

    cat_rules = []
    grad_rules = []
    field_name = ""

    for r_el in sld_rules:
        title_el = find_first_local(r_el, "Title") or find_first_local(r_el, "Name")
        label = (title_el.text or "").strip() if title_el is not None else "Rule"
        st = extract_rule_style(r_el)

        eq_el = find_first_local(r_el, "PropertyIsEqualTo")
        if eq_el is not None:
            prop_el = find_first_local(eq_el, "PropertyName")
            lit_el = find_first_local(eq_el, "Literal")
            if prop_el is not None and prop_el.text:
                field_name = prop_el.text.strip()
            val = (lit_el.text or "").strip() if lit_el is not None else label
            cat_rules.append({"value": val, "label": label or val, **st})
            continue

        lits = [((el.text or "").strip()) for el in find_all_local(r_el, "Literal") if el.text]
        prop_el = find_first_local(r_el, "PropertyName")
        if prop_el is not None and prop_el.text and len(lits) >= 2:
            field_name = prop_el.text.strip()
            try:
                lo, hi = float(lits[0]), float(lits[1])
                grad_rules.append({"min": lo, "max": hi, "label": label or f"{lo} - {hi}", **st})
                continue
            except Exception:
                pass

    if cat_rules:
        return {"mode": "categorized", "field": field_name, "rules": cat_rules, "source": "sld"}
    if grad_rules:
        return {"mode": "graduated", "field": field_name, "rules": grad_rules, "source": "sld"}

    st = extract_rule_style(sld_rules[0])
    return {"mode": "single", **st, "source": "sld"}


@router.post("/datasets/{dataset_id}/symbology/import")
async def import_symbology(
    dataset_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan")

    ext = Path(file.filename or "").suffix.lower()
    raw = await file.read()
    if ext == ".lyr":
        raise HTTPException(
            status_code=400,
            detail="Format .lyr klasik adalah biner proprietary ArcMap. Silakan ekspor dari ArcGIS Pro ke .lyrx atau dari QGIS/ArcGIS ke .sld.",
        )

    try:
        if ext == ".sld":
            sym = _parse_sld_xml(raw)
        elif ext == ".lyrx":
            sym = _parse_lyrx_json(raw)
        else:
            raise HTTPException(status_code=400, detail="Gunakan file simbologi .sld atau .lyrx.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Gagal membaca file simbologi: {exc}")

    ds.symbology_json = json.dumps(sym)
    db.commit()
    db.refresh(ds)
    return _serialize_dataset(ds)


@router.get("/datasets/{dataset_id}/symbology/export.sld")
def export_symbology_sld(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_active_admin),
):
    ds = db.query(SpatialDataset).filter(SpatialDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan")

    sym = json.loads(ds.symbology_json) if ds.symbology_json else {"mode": "single", "fillColor": "#0B63CE", "fillOpacity": 0.45, "strokeColor": "#0B63CE", "strokeWidth": 1.5}
    mode = sym.get("mode", "single")
    field = sym.get("field", "")

    def rule_xml(title: str, fill_c: str, fill_op: float, stroke_c: str, stroke_w: float, filter_xml: str = "") -> str:
        return f"""      <Rule>
        <Name>{title}</Name>
        <Title>{title}</Title>
        {filter_xml}
        <PolygonSymbolizer>
          <Fill>
            <CssParameter name="fill">{fill_c}</CssParameter>
            <CssParameter name="fill-opacity">{fill_op}</CssParameter>
          </Fill>
          <Stroke>
            <CssParameter name="stroke">{stroke_c}</CssParameter>
            <CssParameter name="stroke-width">{stroke_w}</CssParameter>
          </Stroke>
        </PolygonSymbolizer>
      </Rule>"""

    rules_blocks = []
    if mode == "categorized" and sym.get("rules"):
        for r in sym["rules"]:
            val = str(r.get("value", "")).replace("&", "&amp;").replace("<", "&lt;")
            lbl = str(r.get("label", val)).replace("&", "&amp;").replace("<", "&lt;")
            flt = f"""<ogc:Filter><ogc:PropertyIsEqualTo><ogc:PropertyName>{field}</ogc:PropertyName><ogc:Literal>{val}</ogc:Literal></ogc:PropertyIsEqualTo></ogc:Filter>"""
            rules_blocks.append(rule_xml(lbl, r.get("fillColor", "#0B63CE"), r.get("fillOpacity", 0.6), r.get("strokeColor", "#1E293B"), r.get("strokeWidth", 1.2), flt))
    elif mode == "graduated" and sym.get("rules"):
        for r in sym["rules"]:
            lo, hi = r.get("min", 0), r.get("max", 0)
            lbl = str(r.get("label", f"{lo}-{hi}")).replace("&", "&amp;").replace("<", "&lt;")
            flt = f"""<ogc:Filter><ogc:PropertyIsBetween><ogc:PropertyName>{field}</ogc:PropertyName><ogc:LowerBoundary><ogc:Literal>{lo}</ogc:Literal></ogc:LowerBoundary><ogc:UpperBoundary><ogc:Literal>{hi}</ogc:Literal></ogc:UpperBoundary></ogc:PropertyIsBetween></ogc:Filter>"""
            rules_blocks.append(rule_xml(lbl, r.get("fillColor", "#0B63CE"), r.get("fillOpacity", 0.7), r.get("strokeColor", "#1E293B"), r.get("strokeWidth", 1.2), flt))
    else:
        rules_blocks.append(rule_xml(ds.name, sym.get("fillColor", "#0B63CE"), sym.get("fillOpacity", 0.45), sym.get("strokeColor", "#0B63CE"), sym.get("strokeWidth", 1.8)))

    sld_doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0"
  xmlns="http://www.opengis.net/sld"
  xmlns:ogc="http://www.opengis.net/ogc"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <NamedLayer>
    <Name>{ds.slug}</Name>
    <UserStyle>
      <Title>{ds.name}</Title>
      <FeatureTypeStyle>
{chr(10).join(rules_blocks)}
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
"""
    return Response(
        content=sld_doc.encode("utf-8"),
        media_type="application/vnd.ogc.sld+xml",
        headers={"Content-Disposition": f'attachment; filename="{ds.slug}.sld"'},
    )


# ---------------- WEBGIS STATELESS VECTOR CONVERTERS (UPLOAD & DIGITIZE EXPORT) ----------------

class GeoJsonToShpPayload(BaseModel):
    name: str = "digitasi_webgis"
    geojson: Dict[str, Any]


@router.post("/tools/vector-to-geojson")
async def convert_vector_to_geojson(file: UploadFile = File(...)):
    filename = file.filename or "upload"
    ext = Path(filename).suffix.lower()
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        raw_file = tmp_path / Path(filename).name
        with open(raw_file, "wb") as out_f:
            while chunk := await file.read(1024 * 1024):
                out_f.write(chunk)

        try:
            if ext == ".zip":
                ext_dir = tmp_path / "extracted"
                ext_dir.mkdir()
                _safe_extract_zip(raw_file, ext_dir)
                vec_path, _ = _find_vector_source(ext_dir)
                gdf = gpd.read_file(vec_path)
            elif ext in (".geojson", ".json", ".gpkg", ".kml"):
                gdf = gpd.read_file(raw_file)
            else:
                raise HTTPException(status_code=400, detail="Format tidak didukung. Gunakan .geojson, .zip (SHP), .gpkg, atau .kml.")

            if gdf.empty:
                raise HTTPException(status_code=400, detail="File vektor kosong (0 fitur).")
            gdf = gdf[gdf.geometry.notnull() & ~gdf.geometry.is_empty].copy()
            if gdf.crs is not None and (gdf.crs.to_epsg() != 4326):
                gdf = gdf.to_crs(epsg=4326)
            return json.loads(gdf.to_json())
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Gagal membaca file vektor: {exc}")


@router.post("/tools/geojson-to-shp")
def convert_geojson_to_shp(payload: GeoJsonToShpPayload):
    feats = payload.geojson.get("features") or []
    if not feats:
        raise HTTPException(status_code=400, detail="Tidak ada fitur untuk diekspor ke Shapefile.")

    base_slug = _slugify(payload.name)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        shp_dir = tmp_path / "shp"
        shp_dir.mkdir()

        groups: Dict[str, List[Dict[str, Any]]] = {"point": [], "line": [], "polygon": []}
        for idx, f in enumerate(feats, start=1):
            geom = shape(f["geometry"])
            if geom.is_empty:
                continue
            gtype = geom.geom_type.lower()
            props = dict(f.get("properties") or {})
            props["id"] = props.get("id", idx)
            rec = {**props, "geometry": geom}
            if "point" in gtype:
                groups["point"].append(rec)
            elif "line" in gtype:
                groups["line"].append(rec)
            else:
                groups["polygon"].append(rec)

        written = 0
        for kind, recs in groups.items():
            if not recs:
                continue
            gdf = gpd.GeoDataFrame(recs, geometry="geometry", crs="EPSG:4326")
            gdf.to_file(shp_dir / f"{base_slug}_{kind}.shp", driver="ESRI Shapefile")
            written += 1

        if written == 0:
            raise HTTPException(status_code=400, detail="Geometri tidak valid untuk Shapefile.")

        zip_file = tmp_path / f"{base_slug}_shp.zip"
        with zipfile.ZipFile(zip_file, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in shp_dir.iterdir():
                zf.write(p, arcname=p.name)

        return Response(
            content=zip_file.read_bytes(),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{base_slug}_shp.zip"'},
        )



