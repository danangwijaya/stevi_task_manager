import io
import json
import math
import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import rasterio
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from PIL import Image, ImageDraw
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform as warp_coords
from shapely.geometry import Point, shape
from sqlalchemy.orm import Session

from app.db.models import SpatialDataset, SpatialFeature
from app.db.session import get_db

router = APIRouter()

WEB_MERCATOR_ORIGIN = 20037508.342789244


def _hex_to_rgba(hex_color: str, opacity: float = 1.0) -> Tuple[int, int, int, int]:
    h = (hex_color or "#0B63CE").lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except Exception:
        r, g, b = 11, 99, 206
    a = max(0, min(255, int(round(opacity * 255))))
    return (r, g, b, a)


def _lonlat_to_3857(lon: float, lat: float) -> Tuple[float, float]:
    lat = max(-85.05112878, min(85.05112878, lat))
    x = lon * WEB_MERCATOR_ORIGIN / 180.0
    y = math.log(math.tan((90.0 + lat) * math.pi / 360.0)) / (math.pi / 180.0)
    y = y * WEB_MERCATOR_ORIGIN / 180.0
    return x, y


def _3857_to_lonlat(x: float, y: float) -> Tuple[float, float]:
    lon = (x / WEB_MERCATOR_ORIGIN) * 180.0
    lat = (y / WEB_MERCATOR_ORIGIN) * 180.0
    lat = 180.0 / math.pi * (2.0 * math.atan(math.exp(lat * math.pi / 180.0)) - math.pi / 2.0)
    return lon, lat


def _tile_bounds_3857(z: int, x: int, y: int) -> Tuple[float, float, float, float]:
    tile_span = (2.0 * WEB_MERCATOR_ORIGIN) / (2 ** z)
    minx = -WEB_MERCATOR_ORIGIN + x * tile_span
    maxx = -WEB_MERCATOR_ORIGIN + (x + 1) * tile_span
    maxy = WEB_MERCATOR_ORIGIN - y * tile_span
    miny = WEB_MERCATOR_ORIGIN - (y + 1) * tile_span
    return minx, miny, maxx, maxy


def _resolve_vector_style(sym: Dict[str, Any], props: Dict[str, Any]) -> Dict[str, Any]:
    mode = sym.get("mode", "single")
    if mode == "categorized" and sym.get("field") and isinstance(sym.get("rules"), list):
        val = str(props.get(sym["field"], ""))
        for r in sym["rules"]:
            if str(r.get("value", "")) == val:
                return r
    elif mode == "graduated" and sym.get("field") and isinstance(sym.get("rules"), list):
        try:
            num = float(props.get(sym["field"]))
            for r in sym["rules"]:
                if float(r.get("min", 0)) <= num <= float(r.get("max", 0)):
                    return r
        except Exception:
            pass
    return sym


def _render_vector_png(
    db: Session,
    ds: SpatialDataset,
    minx: float,
    miny: float,
    maxx: float,
    maxy: float,
    width: int,
    height: int,
    is_3857: bool = True,
) -> bytes:
    if is_3857:
        lon_min, lat_min = _3857_to_lonlat(minx, miny)
        lon_max, lat_max = _3857_to_lonlat(maxx, maxy)
    else:
        lon_min, lat_min, lon_max, lat_max = minx, miny, maxx, maxy

    feats = (
        db.query(SpatialFeature)
        .filter(
            SpatialFeature.dataset_id == ds.id,
            SpatialFeature.maxx >= lon_min,
            SpatialFeature.minx <= lon_max,
            SpatialFeature.maxy >= lat_min,
            SpatialFeature.miny <= lat_max,
        )
        .limit(4000)
        .all()
    )

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    if not feats:
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    draw = ImageDraw.Draw(img, "RGBA")
    sym = json.loads(ds.symbology_json) if ds.symbology_json else {}

    span_x = (maxx - minx) if maxx > minx else 1.0
    span_y = (maxy - miny) if maxy > miny else 1.0

    def to_px(lon: float, lat: float) -> Tuple[float, float]:
        if is_3857:
            mx, my = _lonlat_to_3857(lon, lat)
        else:
            mx, my = lon, lat
        px = (mx - minx) / span_x * width
        py = (maxy - my) / span_y * height
        return px, py

    for f in feats:
        props = json.loads(f.properties_json or "{}")
        st = _resolve_vector_style(sym, props)
        fill_rgba = _hex_to_rgba(st.get("fillColor", "#0B63CE"), float(st.get("fillOpacity", 0.45)))
        stroke_rgba = _hex_to_rgba(st.get("strokeColor", "#0B63CE"), 0.95)
        stroke_w = max(1, int(round(float(st.get("strokeWidth", 1.5)))))
        pt_rad = max(2, int(round(float(sym.get("pointRadius", 6)))))

        geom = json.loads(f.geometry_geojson)
        gtype = geom.get("type")
        coords = geom.get("coordinates", [])

        def draw_polygon(rings: List[Any]) -> None:
            if not rings:
                return
            ext = [to_px(c[0], c[1]) for c in rings[0]]
            if len(ext) >= 3:
                draw.polygon(ext, fill=fill_rgba, outline=stroke_rgba)
                if stroke_w > 1:
                    draw.line(ext + [ext[0]], fill=stroke_rgba, width=stroke_w)

        def draw_line(line_coords: List[Any]) -> None:
            pts = [to_px(c[0], c[1]) for c in line_coords]
            if len(pts) >= 2:
                draw.line(pts, fill=stroke_rgba, width=stroke_w)

        def draw_point(pt: List[float]) -> None:
            px, py = to_px(pt[0], pt[1])
            draw.ellipse([px - pt_rad, py - pt_rad, px + pt_rad, py + pt_rad], fill=fill_rgba, outline=stroke_rgba, width=stroke_w)

        if gtype == "Polygon":
            draw_polygon(coords)
        elif gtype == "MultiPolygon":
            for poly in coords:
                draw_polygon(poly)
        elif gtype == "LineString":
            draw_line(coords)
        elif gtype == "MultiLineString":
            for line in coords:
                draw_line(line)
        elif gtype == "Point":
            draw_point(coords)
        elif gtype == "MultiPoint":
            for pt in coords:
                draw_point(pt)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _render_raster_png(
    ds: SpatialDataset,
    minx: float,
    miny: float,
    maxx: float,
    maxy: float,
    width: int,
    height: int,
    crs_str: str = "EPSG:3857",
) -> bytes:
    if not ds.file_path or not os.path.exists(ds.file_path):
        raise HTTPException(status_code=404, detail="File raster tidak ditemukan")

    sym = json.loads(ds.symbology_json) if ds.symbology_json else {}
    meta = json.loads(ds.raster_meta_json) if ds.raster_meta_json else {}
    stats = meta.get("band_stats", [])

    with rasterio.open(ds.file_path) as src:
        tile_transform = transform_from_bounds(minx, miny, maxx, maxy, width, height)
        with WarpedVRT(
            src,
            crs=crs_str,
            transform=tile_transform,
            width=width,
            height=height,
            resampling=Resampling.bilinear,
        ) as vrt:
            bands_to_read = (
                [int(b) for b in sym.get("bands", [1, 2, 3])]
                if src.count >= 3 and sym.get("mode") == "raster_rgb"
                else [int(sym.get("band", 1))]
            )
            bands_to_read = [b for b in bands_to_read if 1 <= b <= src.count] or [1]
            data = vrt.read(bands_to_read)

    nodata = meta.get("nodata")
    if nodata is not None:
        alpha = np.where(data[0] == nodata, 0, 255).astype(np.uint8)
    elif np.issubdtype(data.dtype, np.floating):
        alpha = np.where(np.isnan(data[0]), 0, 255).astype(np.uint8)
    else:
        alpha = np.where(np.all(data == 0, axis=0), 0, 255).astype(np.uint8)

    if len(bands_to_read) == 3:
        rgb = np.zeros((height, width, 3), dtype=np.uint8)
        for i, b_idx in enumerate(bands_to_read):
            b_stat = stats[b_idx - 1] if b_idx - 1 < len(stats) else {"min": 0, "max": 255}
            lo, hi = b_stat.get("min", 0), b_stat.get("max", 255)
            span = (hi - lo) if hi > lo else 1.0
            rgb[:, :, i] = np.clip((data[i].astype(np.float32) - lo) / span * 255.0, 0, 255).astype(np.uint8)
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
    return buf.getvalue()


# ---------------- OGC TMS ENDPOINT ----------------

@router.get("/tms/{slug}/{z}/{x}/{y}.png")
def ogc_tms_tile(slug: str, z: int, x: int, y: int, db: Session = Depends(get_db)):
    ds = db.query(SpatialDataset).filter(SpatialDataset.slug == slug, SpatialDataset.is_public == True).first()  # noqa: E712
    if not ds or not ds.publish_tms:
        raise HTTPException(status_code=404, detail="TMS service tidak tersedia untuk dataset ini")

    minx, miny, maxx, maxy = _tile_bounds_3857(z, x, y)
    if ds.data_type == "raster":
        png = _render_raster_png(ds, minx, miny, maxx, maxy, 256, 256, "EPSG:3857")
    else:
        png = _render_vector_png(db, ds, minx, miny, maxx, maxy, 256, 256, is_3857=True)
    return Response(content=png, media_type="image/png")


# ---------------- OGC WMS ENDPOINT (1.1.1 / 1.3.0) ----------------

@router.get("/wms")
@router.get("/wms/{slug}")
def ogc_wms(
    request: Request,
    slug: Optional[str] = None,
    db: Session = Depends(get_db),
):
    qp = {k.lower(): v for k, v in request.query_params.items()}
    req_type = qp.get("request", "GetCapabilities").lower()

    if req_type == "getcapabilities":
        rows = (
            db.query(SpatialDataset)
            .filter(SpatialDataset.is_public == True, SpatialDataset.publish_wms == True)  # noqa: E712
            .all()
        )
        if slug:
            rows = [r for r in rows if r.slug == slug]
        layer_xml = []
        for r in rows:
            bbox = json.loads(r.bbox_json) if r.bbox_json else [-180, -90, 180, 90]
            layer_xml.append(f"""    <Layer queryable="1">
      <Name>{r.slug}</Name>
      <Title>{r.name}</Title>
      <SRS>EPSG:4326</SRS>
      <SRS>EPSG:3857</SRS>
      <LatLonBoundingBox minx="{bbox[0]}" miny="{bbox[1]}" maxx="{bbox[2]}" maxy="{bbox[3]}"/>
    </Layer>""")
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<WMT_MS_Capabilities version="1.1.1">
  <Service>
    <Name>OGC:WMS</Name>
    <Title>GEOSTEVIA SDI WMS Service</Title>
  </Service>
  <Capability>
    <Request>
      <GetCapabilities><Format>application/vnd.ogc.wms_xml</Format></GetCapabilities>
      <GetMap><Format>image/png</Format></GetMap>
      <GetFeatureInfo><Format>application/json</Format></GetFeatureInfo>
    </Request>
    <Layer>
      <Title>GEOSTEVIA Published Layers</Title>
{chr(10).join(layer_xml)}
    </Layer>
  </Capability>
</WMT_MS_Capabilities>"""
        return Response(content=xml, media_type="application/xml")

    layer_slug = slug or qp.get("layers", "").split(",")[0].strip()
    ds = db.query(SpatialDataset).filter(SpatialDataset.slug == layer_slug, SpatialDataset.is_public == True).first()  # noqa: E712
    if not ds or not ds.publish_wms:
        raise HTTPException(status_code=404, detail="WMS layer tidak ditemukan atau belum dipublikasikan")

    bbox_parts = [float(v) for v in qp.get("bbox", "95,-11,141,6").split(",")]
    if len(bbox_parts) != 4:
        raise HTTPException(status_code=400, detail="BBOX WMS tidak valid")
    minx, miny, maxx, maxy = bbox_parts
    srs = (qp.get("srs") or qp.get("crs") or "EPSG:4326").upper()
    width = max(64, min(2048, int(qp.get("width", 256))))
    height = max(64, min(2048, int(qp.get("height", 256))))

    if req_type == "getmap":
        is_3857 = "3857" in srs or "900913" in srs
        if ds.data_type == "raster":
            png = _render_raster_png(ds, minx, miny, maxx, maxy, width, height, "EPSG:3857" if is_3857 else "EPSG:4326")
        else:
            png = _render_vector_png(db, ds, minx, miny, maxx, maxy, width, height, is_3857=is_3857)
        return Response(content=png, media_type="image/png")

    if req_type == "getfeatureinfo":
        px = float(qp.get("x") or qp.get("i") or width / 2)
        py = float(qp.get("y") or qp.get("j") or height / 2)
        mx = minx + (px / width) * (maxx - minx)
        my = maxy - (py / height) * (maxy - miny)
        lon, lat = _3857_to_lonlat(mx, my) if ("3857" in srs or "900913" in srs) else (mx, my)
        pt = Point(lon, lat)
        candidates = (
            db.query(SpatialFeature)
            .filter(
                SpatialFeature.dataset_id == ds.id,
                SpatialFeature.maxx >= lon,
                SpatialFeature.minx <= lon,
                SpatialFeature.maxy >= lat,
                SpatialFeature.miny <= lat,
            )
            .limit(20)
            .all()
        )
        matched = []
        for f in candidates:
            if shape(json.loads(f.geometry_geojson)).intersects(pt):
                matched.append({
                    "type": "Feature",
                    "id": f.id,
                    "properties": json.loads(f.properties_json or "{}"),
                    "geometry": json.loads(f.geometry_geojson),
                })
        return {"type": "FeatureCollection", "features": matched}

    raise HTTPException(status_code=400, detail=f"WMS REQUEST '{req_type}' tidak didukung")


# ---------------- OGC WFS ENDPOINT (1.1.0 / 2.0.0) ----------------

@router.get("/wfs")
@router.get("/wfs/{slug}")
def ogc_wfs(
    request: Request,
    slug: Optional[str] = None,
    db: Session = Depends(get_db),
):
    qp = {k.lower(): v for k, v in request.query_params.items()}
    # Allow direct REST-style bbox query (like EGIS WFS) when REQUEST is omitted on /wfs/{slug}
    req_type = qp.get("request", "GetFeature" if slug else "GetCapabilities").lower()

    if req_type == "getcapabilities":
        rows = (
            db.query(SpatialDataset)
            .filter(
                SpatialDataset.is_public == True,  # noqa: E712
                SpatialDataset.publish_wfs == True,  # noqa: E712
                SpatialDataset.data_type == "vector",
            )
            .all()
        )
        if slug:
            rows = [r for r in rows if r.slug == slug]
        ft_xml = []
        for r in rows:
            bbox = json.loads(r.bbox_json) if r.bbox_json else [-180, -90, 180, 90]
            ft_xml.append(f"""    <FeatureType>
      <Name>{r.slug}</Name>
      <Title>{r.name}</Title>
      <DefaultCRS>urn:ogc:def:crs:EPSG::4326</DefaultCRS>
      <ows:WGS84BoundingBox>
        <ows:LowerCorner>{bbox[0]} {bbox[1]}</ows:LowerCorner>
        <ows:UpperCorner>{bbox[2]} {bbox[3]}</ows:UpperCorner>
      </ows:WGS84BoundingBox>
    </FeatureType>""")
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<wfs:WFS_Capabilities version="2.0.0" xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:ows="http://www.opengis.net/ows/1.1">
  <ows:ServiceIdentification>
    <ows:Title>GEOSTEVIA SDI WFS Service</ows:Title>
    <ows:ServiceType>WFS</ows:ServiceType>
    <ows:ServiceTypeVersion>2.0.0</ows:ServiceTypeVersion>
  </ows:ServiceIdentification>
  <FeatureTypeList>
{chr(10).join(ft_xml)}
  </FeatureTypeList>
</wfs:WFS_Capabilities>"""
        return Response(content=xml, media_type="application/xml")

    layer_slug = slug or (qp.get("typenames") or qp.get("typename") or "").split(",")[0].strip()
    ds = db.query(SpatialDataset).filter(SpatialDataset.slug == layer_slug, SpatialDataset.is_public == True).first()  # noqa: E712
    if not ds or not ds.publish_wfs or ds.data_type != "vector":
        raise HTTPException(status_code=404, detail="WFS layer tidak ditemukan atau belum dipublikasikan")

    if req_type == "describefeaturetype":
        return {
            "typeName": ds.slug,
            "title": ds.name,
            "geometryType": ds.geometry_type,
            "crs": "EPSG:4326",
            "properties": json.loads(ds.fields_schema_json) if ds.fields_schema_json else [],
        }

    if req_type == "getfeature":
        q = db.query(SpatialFeature).filter(SpatialFeature.dataset_id == ds.id)
        bbox_str = qp.get("bbox")
        if bbox_str:
            try:
                parts = [float(v) for v in bbox_str.split(",")[:4]]
                if len(parts) == 4:
                    minx, miny, maxx, maxy = parts
                    q = q.filter(
                        SpatialFeature.maxx >= minx,
                        SpatialFeature.minx <= maxx,
                        SpatialFeature.maxy >= miny,
                        SpatialFeature.miny <= maxy,
                    )
            except Exception:
                pass

        limit = max(1, min(5000, int(qp.get("count") or qp.get("maxfeatures") or qp.get("_rown") or 500)))
        start_idx = max(0, int(qp.get("startindex") or 0))
        feats = q.order_by(SpatialFeature.fid.asc()).offset(start_idx).limit(limit).all()

        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": f.id,
                    "properties": {"_fid": f.fid, **json.loads(f.properties_json or "{}")},
                    "geometry": json.loads(f.geometry_geojson),
                }
                for f in feats
            ],
        }

    raise HTTPException(status_code=400, detail=f"WFS REQUEST '{req_type}' tidak didukung")
