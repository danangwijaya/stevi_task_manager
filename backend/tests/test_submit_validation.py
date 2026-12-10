"""Tests for mandatory pre-submit validation on task grids."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import tasks
from app.api.deps import get_current_user
from app.db.models import Annotation, StudyArea, TaskGrid, User
from app.db.session import Base, get_db


def _setup(with_class0: bool = False, empty: bool = False):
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

    grid = TaskGrid(
        grid_code="SB_GRID_TEST",
        study_area_id=sa.id,
        year=2025,
        min_lon=100.0,
        min_lat=-1.0,
        max_lon=100.1,
        max_lat=-0.9,
        geom_geojson="{}",
        status="IN_PROGRESS",
        assigned_user_id=user.id,
    )
    db.add(grid)
    db.flush()

    poly = '{"type":"Polygon","coordinates":[[[100.0,-1.0],[100.05,-1.0],[100.05,-0.95],[100.0,-0.95],[100.0,-1.0]]]}'
    if not empty:
        db.add(Annotation(task_grid_id=grid.id, user_id=user.id, class_id=1, class_name="Hutan Lahan Kering", geom_geojson=poly, area_sqm=1000.0))
        if with_class0:
            db.add(Annotation(task_grid_id=grid.id, user_id=user.id, class_id=0, class_name="Belum Teridentifikasi", geom_geojson=poly, area_sqm=500.0))
    db.commit()
    grid_id = grid.id
    user_id = user.id
    db.close()

    app = FastAPI()
    app.include_router(tasks.router, prefix="/api/v1/tasks")

    def _get_db():
        s = SessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_current_user] = lambda: User(id=user_id, username="mhs1", role="annotator", is_active=True)
    return TestClient(app), grid_id


def test_submit_blocked_when_class0_exists():
    client, grid_id = _setup(with_class0=True)
    res = client.post(f"/api/v1/tasks/{grid_id}/status", json={"status": "SUBMITTED"})
    assert res.status_code == 400
    assert "kelas 0" in res.json()["detail"].lower()


def test_submit_blocked_when_grid_has_no_polygons():
    client, grid_id = _setup(empty=True)
    res = client.post(f"/api/v1/tasks/{grid_id}/status", json={"status": "SUBMITTED"})
    assert res.status_code == 400


def test_submit_succeeds_when_all_polygons_classified():
    client, grid_id = _setup(with_class0=False)
    res = client.post(f"/api/v1/tasks/{grid_id}/status", json={"status": "SUBMITTED"})
    assert res.status_code == 200
    assert res.json()["status"] == "SUBMITTED"
