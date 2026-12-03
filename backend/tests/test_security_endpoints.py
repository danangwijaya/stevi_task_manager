"""Regression tests for authentication & authorization on security-hardened endpoints."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import arcgis, auth, export_dataset, raster
from app.api.deps import get_current_user
from app.db.models import User
from app.db.session import get_db


def _build_test_app() -> FastAPI:
    test_app = FastAPI()
    test_app.include_router(auth.router, prefix="/api/v1/auth")
    test_app.include_router(arcgis.router, prefix="/api/v1/arcgis")
    test_app.include_router(export_dataset.router, prefix="/api/v1/export")
    test_app.include_router(raster.router, prefix="/api/v1/raster")

    def _fake_db():
        yield None

    test_app.dependency_overrides[get_db] = _fake_db
    return test_app


def test_oauth_bypass_is_disabled():
    client = TestClient(_build_test_app())
    res = client.post("/api/v1/auth/oauth", json={"provider": "google", "username": "admin"})
    assert res.status_code == 501
    assert "access_token" not in res.json()


def test_public_signup_is_disabled():
    client = TestClient(_build_test_app())
    res = client.post(
        "/api/v1/auth/signup",
        json={"username": "baru", "full_name": "Baru", "email": "baru@x.id", "password": "secret"},
    )
    assert res.status_code == 403
    assert "access_token" not in res.json()


def test_arcgis_endpoints_require_auth():
    client = TestClient(_build_test_app())
    assert client.get("/api/v1/arcgis/token").status_code == 401
    assert client.post("/api/v1/arcgis/credentials", json={"username": "u", "password": "p"}).status_code == 401


def test_arcgis_credentials_rejects_non_admin():
    test_app = _build_test_app()
    test_app.dependency_overrides[get_current_user] = lambda: User(username="mhs1", role="annotator", is_active=True)
    client = TestClient(test_app)
    res = client.post("/api/v1/arcgis/credentials", json={"username": "u", "password": "p"})
    assert res.status_code == 403


def test_export_endpoints_require_auth():
    client = TestClient(_build_test_app())
    for path in (
        "/api/v1/export/download/1",
        "/api/v1/export/vector/summary",
        "/api/v1/export/vector/geojson",
        "/api/v1/export/vector/shapefile",
    ):
        assert client.get(path).status_code == 401, path


def test_clear_tile_cache_requires_admin():
    test_app = _build_test_app()
    client = TestClient(test_app)
    assert client.post("/api/v1/raster/clear-tile-cache").status_code == 401

    test_app.dependency_overrides[get_current_user] = lambda: User(username="mhs1", role="annotator", is_active=True)
    assert client.post("/api/v1/raster/clear-tile-cache").status_code == 403
