from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import auth, tasks, annotations, gee, export_dataset, arcgis, raster, reports, grid_transfer, grid_changes, sdi, ogc, analysis
from app.db.seed import seed_database
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_enable_docs = os.getenv("ENABLE_API_DOCS", "false").lower() == "true"

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="A geospatial analytical platform for ecosystem services assessment, visualization, and spatial decision support.",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json" if _enable_docs else None,
    docs_url="/docs" if _enable_docs else None,
    redoc_url="/redoc" if _enable_docs else None,
)

# Restrict CORS origins (override via CORS_ORIGINS comma-separated env var if needed)
_cors_env = os.getenv("CORS_ORIGINS", "")
_allowed_origins = (
    [o.strip() for o in _cors_env.split(",") if o.strip()]
    if _cors_env
    else [
        "https://geostevia.id",
        "https://www.geostevia.id",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.on_event("startup")
def on_startup():
    logger.info("Initializing GeoAI Training Sample Platform...")
    seed_database()

# Include Routers
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Authentication & Users"])
app.include_router(tasks.router, prefix=f"{settings.API_V1_STR}/tasks", tags=["Task Grids & Management"])
app.include_router(reports.router, prefix=f"{settings.API_V1_STR}/reports", tags=["Progress Reports & Monitoring Table"])
app.include_router(annotations.router, prefix=f"{settings.API_V1_STR}/annotations", tags=["Spatial Annotations & Classes"])
app.include_router(grid_changes.router, prefix=f"{settings.API_V1_STR}/annotations", tags=["Delta save"])
app.include_router(grid_transfer.router, prefix=f"{settings.API_V1_STR}/annotations", tags=["Grid SHP/COG Transfer"])
app.include_router(raster.router, prefix=f"{settings.API_V1_STR}/raster", tags=["Sentinel-2 Dynamic COG Tile Server"])
app.include_router(gee.router, prefix=f"{settings.API_V1_STR}/gee", tags=["Google Earth Engine & Satellite Layers"])
app.include_router(arcgis.router, prefix=f"{settings.API_V1_STR}/arcgis", tags=["ArcGIS Sentinel-2 L2A ImageServer"])
app.include_router(export_dataset.router, prefix=f"{settings.API_V1_STR}/export", tags=["Dataset Export"])
app.include_router(sdi.router, prefix=f"{settings.API_V1_STR}/sdi", tags=["Spatial Data Infrastructure (SDI)"])
app.include_router(ogc.router, prefix=f"{settings.API_V1_STR}/ogc", tags=["OGC Services (WMS, TMS, WFS)"])
app.include_router(analysis.router, prefix=f"{settings.API_V1_STR}/analysis", tags=["Spatial Environmental Analysis"])

@app.get("/")
def root():
    return {
        "app": settings.PROJECT_NAME,
        "status": "online",
        "docs_url": "/docs",
        "api_v1": settings.API_V1_STR
    }

@app.get("/health")
@app.get(f"{settings.API_V1_STR}/health")
def health_check():
    return {
        "status": "healthy",
        "service": "geoai_backend",
        "version": "1.0.0"
    }
