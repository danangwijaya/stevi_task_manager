"""Tests for SQL-aggregated vector summary and bbox/limit filtering on all-features."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import annotations, export_dataset
from app.api.deps import get_current_user
from app.db.models import Annotation, StudyArea, TaskGrid, User
from app.db.session import Base, get_db


def _setup_app_and_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    user = User(username="mhs1", email="mhs1@x.id", full_name="Mapper Satu", role="annotator", hashed_password="x", is_active=True)
    sa = StudyArea(name="Sumbar", center_lat=0, center_lon=100)
    db.add_all([user, sa])
    db.flush()

    g1 = TaskGrid(grid_code="G1", study_area_id=sa.id, year=2025, min_lon=100.0, min_lat=-1.0, max_lon=100.1, max_lat=-0.9, geom_geojson="{}", status="APPROVED", assigned_user_id=user.id)
    g2 = TaskGrid(grid_code="G2", study_area_id=sa.id, year=2025, min_lon=101.0, min_lat=-1.0, max_lon=101.1, max_lat=-0.9, geom_geojson="{}", status="IN_PROGRESS", assigned_user_id=user.id)
    db.add_all([g1, g2])
    db.flush()

    poly = '{"type":"Polygon","coordinates":[[[100.0, -1.0],[100.05, -1.0],[100.05, -0.95],[100.0, -0.95],[100.0, -1.0]]]}'
    db.add_all([
        Annotation(task_grid_id=g1.id, user_id=user.id, class_id=1, class_name="Hutan Lahan Kering", geom_geojson=poly, area_sqm=25000.0),
        Annotation(task_grid_id=g1.id, user_id=user.id, class_id=1, class_name="Hutan Lahan Kering", geom_geojson=poly, area_sqm=15000.0),
        Annotation(task_grid_id=g2.id, user_id=user.id, class_id=6, class_name="Bangunan & Permukiman", geom_geojson=poly, area_sqm=10000.0),
    ])
    db.commit()

    app = FastAPI()
    app.include_router(export_dataset.router, prefix="/api/v1/export")
    app.include_router(annotations.router, prefix="/api/v1/annotations")

    def _get_db():
        s = SessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app), db


def test_vector_summary_sql_aggregation():
    client, db = _setup_app_and_db()
    try:
        res = client.get("/api/v1/export/vector/summary")
        assert res.status_code == 200
        body = res.json()
        assert body["total_samples"] == 3
        assert body["total_grids"] == 2
        assert body["total_area_ha"] == 5.0
        by_cid = {c["class_id"]: c for c in body["classes"]}
        assert by_cid[1]["count"] == 2
        assert by_cid[1]["total_area_ha"] == 4.0
        assert by_cid[6]["count"] == 1

        res_approved = client.get("/api/v1/export/vector/summary?only_approved=true")
        assert res_approved.status_code == 200
        assert res_approved.json()["total_samples"] == 2
        assert res_approved.json()["total_grids"] == 1
    finally:
        db.close()


def test_all_features_supports_bbox_and_limit():
    client, db = _setup_app_and_db()
    try:
        res_bbox = client.get("/api/v1/annotations/all-features?bbox=99.9,-1.1,100.2,-0.8")
        assert res_bbox.status_code == 200
        assert res_bbox.json()["total_features"] == 2

        res_limit = client.get("/api/v1/annotations/all-features?limit=1")
        assert res_limit.status_code == 200
        assert res_limit.json()["total_features"] == 1

        res_bad = client.get("/api/v1/annotations/all-features?bbox=bad")
        assert res_bad.status_code == 400
    finally:
        db.close()
