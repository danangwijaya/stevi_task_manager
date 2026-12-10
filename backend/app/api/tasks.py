import json
from typing import Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.db.session import get_db
from app.db.models import TaskGrid, User, StudyArea, Annotation, TaskStatus, TaskReviewPin
from app.api.deps import get_current_user, get_current_active_admin, get_current_active_reviewer
from app.services.grid_generator import generate_spatial_grids

router = APIRouter()

# ─────────────────────────────────────────────
# PYDANTIC SCHEMAS — StudyArea / Project
# ─────────────────────────────────────────────

class StudyAreaResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    center_lat: float
    center_lon: float
    default_zoom: int
    total_tasks: int = 0
    approved_tasks: int = 0
    in_progress_tasks: int = 0
    submitted_tasks: int = 0
    contributors_count: int = 0
    priority: Optional[str] = "HIGH"
    difficulty: Optional[str] = "Moderate"
    campaign: Optional[str] = "GEOSTEVIA"
    available_years: List[int] = []
    created_at: datetime

    class Config:
        from_attributes = True

class CreateProjectRequest(BaseModel):
    name: str
    description: Optional[str] = None
    center_lat: float
    center_lon: float
    default_zoom: Optional[int] = 8
    priority: Optional[str] = "MEDIUM"
    difficulty: Optional[str] = "Moderate"
    # Bounding box for auto grid generation
    min_lon: Optional[float] = None
    min_lat: Optional[float] = None
    max_lon: Optional[float] = None
    max_lat: Optional[float] = None
    patch_size_px: Optional[int] = 1024
    pixel_res_m: Optional[float] = 10.0
    grid_prefix: Optional[str] = "P"

class UpdateProjectRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    center_lat: Optional[float] = None
    center_lon: Optional[float] = None
    default_zoom: Optional[int] = None
    priority: Optional[str] = None
    difficulty: Optional[str] = None

# ─────────────────────────────────────────────
# PROJECT / STUDY AREA ENDPOINTS
# ─────────────────────────────────────────────

@router.get("/projects", response_model=List[StudyAreaResponse])
def get_all_projects(
    db: Session = Depends(get_db)
) -> Any:
    """List all study area projects with grid statistics"""
    areas = db.query(StudyArea).order_by(StudyArea.id.asc()).all()
    result = []
    for a in areas:
        total = db.query(func.count(TaskGrid.id)).filter(TaskGrid.study_area_id == a.id).scalar() or 0
        approved = db.query(func.count(TaskGrid.id)).filter(
            TaskGrid.study_area_id == a.id, TaskGrid.status == "APPROVED"
        ).scalar() or 0
        submitted = db.query(func.count(TaskGrid.id)).filter(
            TaskGrid.study_area_id == a.id, TaskGrid.status == "SUBMITTED"
        ).scalar() or 0
        in_prog = db.query(func.count(TaskGrid.id)).filter(
            TaskGrid.study_area_id == a.id, TaskGrid.status.in_(["IN_PROGRESS", "ASSIGNED"])
        ).scalar() or 0
        contributors = db.query(func.count(func.distinct(TaskGrid.assigned_user_id))).filter(
            TaskGrid.study_area_id == a.id, TaskGrid.assigned_user_id.isnot(None)
        ).scalar() or 0
        years = [r[0] for r in db.query(TaskGrid.year).filter(TaskGrid.study_area_id == a.id).distinct().order_by(TaskGrid.year.desc()).all()]

        priority = a.priority or "MEDIUM"
        difficulty = a.difficulty or "Moderate"

        result.append(StudyAreaResponse(
            id=a.id,
            name=a.name,
            description=a.description,
            center_lat=a.center_lat,
            center_lon=a.center_lon,
            default_zoom=a.default_zoom,
            total_tasks=total,
            approved_tasks=approved,
            in_progress_tasks=in_prog,
            submitted_tasks=submitted,
            contributors_count=contributors,
            priority=priority,
            difficulty=difficulty,
            campaign="GEOSTEVIA",
            available_years=years,
            created_at=a.created_at
        ))
    return result

@router.post("/projects", response_model=StudyAreaResponse)
def create_project(
    project_in: CreateProjectRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_active_admin)
) -> Any:
    """Admin creates a new study area project, optionally auto-generating grid tiles"""
    existing = db.query(StudyArea).filter(StudyArea.name == project_in.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Nama proyek sudah terdaftar")

    new_area = StudyArea(
        name=project_in.name,
        description=project_in.description,
        center_lat=project_in.center_lat,
        center_lon=project_in.center_lon,
        default_zoom=project_in.default_zoom or 8,
        priority=project_in.priority or "MEDIUM",
        difficulty=project_in.difficulty or "Moderate"
    )
    db.add(new_area)
    db.commit()
    db.refresh(new_area)

    grid_count = 0
    # Auto-generate grids if bounding box is provided
    if all([
        project_in.min_lon is not None,
        project_in.min_lat is not None,
        project_in.max_lon is not None,
        project_in.max_lat is not None
    ]):
        prefix = (project_in.grid_prefix or "P")[:3].upper()
        grids = generate_spatial_grids(
            min_lon=project_in.min_lon,
            min_lat=project_in.min_lat,
            max_lon=project_in.max_lon,
            max_lat=project_in.max_lat,
            prefix=prefix,
            patch_size_px=project_in.patch_size_px or 1024,
            pixel_res_m=project_in.pixel_res_m or 10.0
        )
        for g in grids:
            grid_code = f"{g['grid_code']}_2026"
            # Skip if code already exists globally
            if db.query(TaskGrid).filter(TaskGrid.grid_code == grid_code).first():
                continue
            db.add(TaskGrid(
                grid_code=grid_code,
                study_area_id=new_area.id,
                year=2026,
                min_lon=g["min_lon"],
                min_lat=g["min_lat"],
                max_lon=g["max_lon"],
                max_lat=g["max_lat"],
                geom_geojson=g["geom_geojson"],
                status=TaskStatus.UNASSIGNED.value,
                updated_at=datetime.utcnow()
            ))
            grid_count += 1
        db.commit()

    return StudyAreaResponse(
        id=new_area.id,
        name=new_area.name,
        description=new_area.description,
        center_lat=new_area.center_lat,
        center_lon=new_area.center_lon,
        default_zoom=new_area.default_zoom,
        total_tasks=grid_count,
        approved_tasks=0,
        in_progress_tasks=0,
        submitted_tasks=0,
        contributors_count=0,
        priority=new_area.priority or "MEDIUM",
        difficulty=new_area.difficulty or "Moderate",
        campaign="GEOSTEVIA",
        created_at=new_area.created_at
    )

@router.put("/projects/{project_id}", response_model=StudyAreaResponse)
def update_project(
    project_id: int,
    project_in: UpdateProjectRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_active_admin)
) -> Any:
    """Admin edits project metadata"""
    area = db.query(StudyArea).filter(StudyArea.id == project_id).first()
    if not area:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan")

    if project_in.name is not None:
        # Check name uniqueness
        clash = db.query(StudyArea).filter(StudyArea.name == project_in.name, StudyArea.id != project_id).first()
        if clash:
            raise HTTPException(status_code=400, detail="Nama proyek sudah digunakan")
        area.name = project_in.name
    if project_in.description is not None:
        area.description = project_in.description
    if project_in.center_lat is not None:
        area.center_lat = project_in.center_lat
    if project_in.center_lon is not None:
        area.center_lon = project_in.center_lon
    if project_in.default_zoom is not None:
        area.default_zoom = project_in.default_zoom
    if project_in.priority is not None:
        area.priority = project_in.priority
    if project_in.difficulty is not None:
        area.difficulty = project_in.difficulty

    db.commit()
    db.refresh(area)

    total = db.query(func.count(TaskGrid.id)).filter(TaskGrid.study_area_id == area.id).scalar() or 0
    approved = db.query(func.count(TaskGrid.id)).filter(
        TaskGrid.study_area_id == area.id, TaskGrid.status == "APPROVED"
    ).scalar() or 0
    in_prog = db.query(func.count(TaskGrid.id)).filter(
        TaskGrid.study_area_id == area.id, TaskGrid.status.in_(["IN_PROGRESS", "ASSIGNED"])
    ).scalar() or 0
    submitted = db.query(func.count(TaskGrid.id)).filter(
        TaskGrid.study_area_id == area.id, TaskGrid.status == "SUBMITTED"
    ).scalar() or 0
    contributors = db.query(func.count(func.distinct(TaskGrid.assigned_user_id))).filter(
        TaskGrid.study_area_id == area.id, TaskGrid.assigned_user_id.isnot(None)
    ).scalar() or 0

    return StudyAreaResponse(
        id=area.id, name=area.name, description=area.description,
        center_lat=area.center_lat, center_lon=area.center_lon,
        default_zoom=area.default_zoom, total_tasks=total,
        approved_tasks=approved, in_progress_tasks=in_prog,
        submitted_tasks=submitted, contributors_count=contributors,
        priority=area.priority or "MEDIUM",
        difficulty=area.difficulty or "Moderate",
        campaign="GEOSTEVIA",
        created_at=area.created_at
    )

@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_active_admin)
) -> Any:
    """Admin deletes a project and all its grids (cascade)"""
    area = db.query(StudyArea).filter(StudyArea.id == project_id).first()
    if not area:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan")

    # Cascade: delete annotations first, then grids, then area
    db.query(Annotation).filter(
        Annotation.task_grid_id.in_(
            db.query(TaskGrid.id).filter(TaskGrid.study_area_id == project_id)
        )
    ).delete(synchronize_session=False)
    db.query(TaskGrid).filter(TaskGrid.study_area_id == project_id).delete(synchronize_session=False)
    db.delete(area)
    db.commit()
    return {"message": f"Proyek '{area.name}' dan semua grid-nya berhasil dihapus"}


@router.post("/projects/{project_id}/reset")
def reset_project_progress(
    project_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_active_admin)
) -> Any:
    """
    Admin resets all task progress in a project:
    - Deletes all annotations created in the project's task grids
    - Resets all task grids to UNASSIGNED
    - Clears assigned_user_id, reviewer_notes, and completed_at
    """
    area = db.query(StudyArea).filter(StudyArea.id == project_id).first()
    if not area:
        raise HTTPException(status_code=404, detail="Proyek tidak ditemukan")

    total_tasks_count = db.query(TaskGrid.id).filter(TaskGrid.study_area_id == project_id).count()
    deleted_annotations_count = 0
    if total_tasks_count > 0:
        deleted_annotations_count = db.query(Annotation).filter(
            Annotation.task_grid_id.in_(
                db.query(TaskGrid.id).filter(TaskGrid.study_area_id == project_id)
            )
        ).delete(synchronize_session=False)
        db.query(TaskGrid).filter(TaskGrid.study_area_id == project_id).update(
            {
                TaskGrid.status: TaskStatus.UNASSIGNED.value,
                TaskGrid.assigned_user_id: None,
                TaskGrid.reviewer_notes: None,
                TaskGrid.completed_at: None,
                TaskGrid.updated_at: datetime.utcnow(),
            },
            synchronize_session=False
        )

    db.commit()
    return {
        "message": f"Progres proyek '{area.name}' berhasil direset. {total_tasks_count} grid dikembalikan ke status Tersedia, dan {deleted_annotations_count} poligon anotasi dibersihkan.",
        "project_id": project_id,
        "reset_tasks_count": total_tasks_count,
        "deleted_annotations_count": deleted_annotations_count
    }


# ─────────────────────────────────────────────
# IMPORT CUSTOM GRID (SHAPEFILE .ZIP / GEOJSON)
# ─────────────────────────────────────────────

@router.post("/import-grid")
async def import_custom_grid(
    file: UploadFile = File(...),
    study_area_id: Optional[int] = Form(None),
    import_mode: str = Form("append"),
    new_project_name: Optional[str] = Form(None),
    new_project_desc: Optional[str] = Form(None),
    years_str: str = Form("2026,2017"),
    grid_id_col: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_active_admin)
) -> Any:
    """
    Imports custom grids from an uploaded Shapefile (.zip) or GeoJSON (.geojson / .json).
    - Reprojects to EPSG:4326 (WGS84) automatically
    - Supports 'append' (tambah grid baru) or 'replace' (ganti seluruh grid)
    - If ID column not found, automatically sorts top-left to bottom-right and names GRID_01, GRID_02, etc.
    """
    import tempfile, zipfile, os, shutil
    import geopandas as gpd
    from shapely.geometry import mapping

    if not file.filename:
        raise HTTPException(status_code=400, detail="File tidak valid")
        
    filename = file.filename.lower()
    if not (filename.endswith('.zip') or filename.endswith('.geojson') or filename.endswith('.json') or filename.endswith('.shp')):
        raise HTTPException(
            status_code=400,
            detail="Format file tidak didukung. Harap unggah Shapefile (.zip) atau GeoJSON (.geojson / .json)"
        )

    if filename.endswith('.shp'):
        raise HTTPException(
            status_code=400,
            detail="File Shapefile (.shp) membutuhkan file pendamping (.shx, .dbf, dan .prj). Harap gabungkan dalam file arsip .zip (misal: kalimantan_tiles.zip) atau gunakan file .geojson."
        )

    # Parse years
    try:
        years = [int(y.strip()) for y in years_str.split(',') if y.strip()]
        if not years:
            years = [2026, 2017]
    except Exception:
        years = [2026, 2017]

    with tempfile.TemporaryDirectory() as tmpdir:
        temp_file_path = os.path.join(tmpdir, file.filename)
        with open(temp_file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        try:
            if filename.endswith('.zip'):
                extract_dir = os.path.join(tmpdir, "extracted")
                os.makedirs(extract_dir, exist_ok=True)
                with zipfile.ZipFile(temp_file_path, 'r') as zf:
                    zf.extractall(extract_dir)
                
                # Find .shp file (including in subdirectories)
                shp_files = []
                for root, _, files in os.walk(extract_dir):
                    for fn in files:
                        if fn.lower().endswith('.shp'):
                            shp_files.append(os.path.join(root, fn))
                            
                if not shp_files:
                    raise HTTPException(
                        status_code=400,
                        detail="File .zip tidak berisi file Shapefile (.shp). Pastikan menyertakan .shp, .shx, .dbf, dan .prj."
                    )
                gdf = gpd.read_file(shp_files[0])
            else:
                gdf = gpd.read_file(temp_file_path)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Gagal membaca file geospasial: {str(e)}")

        if gdf.empty:
            raise HTTPException(status_code=400, detail="File vektor kosong (tidak memiliki feature poligon).")

        # Reproject to EPSG:4326 if needed
        try:
            if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
                gdf = gdf.to_crs(epsg=4326)
        except Exception as e:
            print(f"Reprojection notice: {e}")

        # Ensure project exists or create new project
        target_area = None
        if study_area_id:
            target_area = db.query(StudyArea).filter(StudyArea.id == study_area_id).first()

        total_bounds = gdf.total_bounds # minx, miny, maxx, maxy
        center_lon = float((total_bounds[0] + total_bounds[2]) / 2.0)
        center_lat = float((total_bounds[1] + total_bounds[3]) / 2.0)
            
        if not target_area:
            base_name = os.path.splitext(file.filename)[0].replace('_', ' ')
            proj_name = new_project_name or f"Proyek Custom ({base_name})"
            
            target_area = StudyArea(
                name=proj_name,
                description=new_project_desc or f"Diimpor dari file {file.filename} pada {datetime.now().strftime('%d %b %Y')}",
                center_lat=center_lat,
                center_lon=center_lon,
                default_zoom=9
            )
            db.add(target_area)
            db.commit()
            db.refresh(target_area)
        else:
            # If replacing existing project, delete old tasks and update coordinates
            if import_mode == "replace":
                db.query(TaskGrid).filter(TaskGrid.study_area_id == target_area.id).delete()
                target_area.center_lat = center_lat
                target_area.center_lon = center_lon
                db.commit()

        # Detect grid code column if requested or automatically
        code_col = None
        is_auto_requested = bool(grid_id_col and grid_id_col.strip().upper() == "AUTO")
        
        if not is_auto_requested:
            if grid_id_col and grid_id_col.strip() in gdf.columns:
                code_col = grid_id_col.strip()
            elif not grid_id_col or not grid_id_col.strip():
                # Auto-detect candidates
                candidates = ['tile_id', 'tile', 'grid_code', 'grid_id', 'id', 'kode', 'kode_grid', 'name', 'nama', 'grid', 'fid']
                for c in candidates:
                    for col in gdf.columns:
                        if col.lower() == c:
                            code_col = col
                            break
                    if code_col:
                        break

        # If no ID column found or user requested AUTO:
        # Spatially sort features from top-left (North-West) to bottom-right (South-East)
        digits = max(2, len(str(len(gdf))))
        if not code_col or code_col not in gdf.columns:
            step_est = (gdf.bounds['maxy'] - gdf.bounds['miny']).median()
            gdf['_centroid_y'] = gdf.geometry.centroid.y
            gdf['_centroid_x'] = gdf.geometry.centroid.x
            if step_est and step_est > 0:
                gdf['_row_key'] = (gdf['_centroid_y'] / (step_est * 0.9)).round()
                gdf = gdf.sort_values(by=['_row_key', '_centroid_x'], ascending=[False, True]).reset_index(drop=True)
            else:
                gdf = gdf.sort_values(by=['_centroid_y', '_centroid_x'], ascending=[False, True]).reset_index(drop=True)

        # Fetch existing codes globally and for this project to prevent unique constraint collisions
        global_codes = set(
            row[0] for row in db.query(TaskGrid.grid_code).all()
        )
        project_codes = set(
            row[0] for row in db.query(TaskGrid.grid_code)
            .filter(TaskGrid.study_area_id == target_area.id)
            .all()
        )

        created_tasks = []
        for idx, row in gdf.iterrows():
            geom = row.geometry
            if geom is None or geom.is_empty:
                continue
                
            b = geom.bounds # minx, miny, maxx, maxy
            min_lon, min_lat, max_lon, max_lat = float(b[0]), float(b[1]), float(b[2]), float(b[3])
            
            if code_col and code_col in row and str(row[code_col]).strip():
                raw_code = str(row[code_col]).strip().replace(' ', '_')
            else:
                raw_code = f"GRID_{idx+1:0{digits}d}"
                
            geom_json = mapping(geom)
            
            for yr in years:
                grid_code_yr = f"{raw_code}_{yr}"
                
                # If already in this project, skip (in append mode)
                if grid_code_yr in project_codes:
                    continue

                # If this code belongs to another project, add project prefix to guarantee global uniqueness
                if grid_code_yr in global_codes:
                    grid_code_yr = f"P{target_area.id}_{grid_code_yr}"
                    if grid_code_yr in global_codes:
                        continue

                project_codes.add(grid_code_yr)
                global_codes.add(grid_code_yr)
                    
                task = TaskGrid(
                    grid_code=grid_code_yr,
                    study_area_id=target_area.id,
                    year=yr,
                    min_lon=min_lon,
                    min_lat=min_lat,
                    max_lon=max_lon,
                    max_lat=max_lat,
                    geom_geojson=json.dumps(geom_json),
                    status=TaskStatus.UNASSIGNED.value
                )
                db.add(task)
                created_tasks.append(task)

        db.commit()
        mode_label = "Ganti Total (Replace)" if import_mode == "replace" else "Tambah (Append)"
        return {
            "message": f"Berhasil mengimpor {len(gdf)} grid menjadi {len(created_tasks)} tugas ({mode_label})!",
            "study_area_id": target_area.id,
            "study_area_name": target_area.name,
            "feature_count": len(gdf),
            "created_tasks_count": len(created_tasks),
            "import_mode": import_mode,
            "years": years,
            "columns": [c for c in gdf.columns if not c.startswith('_') and c != 'geometry']
        }




class TaskGridResponse(BaseModel):
    id: int
    grid_code: str
    study_area_id: int
    study_area_name: Optional[str] = None
    year: int
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float
    geom_geojson: str
    assigned_user_id: Optional[int] = None
    assigned_user_name: Optional[str] = None
    status: str
    reviewer_notes: Optional[str] = None
    annotation_count: int = 0
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class TaskStatusUpdate(BaseModel):
    status: str
    reviewer_notes: Optional[str] = None

class TaskAssignRequest(BaseModel):
    user_id: Optional[int] = None

class TaskReviewPinCreate(BaseModel):
    lat: float
    lon: float
    note: str
    annotation_id: Optional[int] = None

class TaskReviewPinUpdate(BaseModel):
    note: Optional[str] = None
    status: Optional[str] = None  # PENDING, RESOLVED

class TaskReviewPinResponse(BaseModel):
    id: int
    task_grid_id: int
    annotation_id: Optional[int] = None
    lat: float
    lon: float
    note: str
    status: str
    reviewer_id: int
    reviewer_name: Optional[str] = None
    resolved_by_id: Optional[int] = None
    resolved_by_name: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class CreateTaskRequest(BaseModel):
    study_area_id: int
    grid_code: str
    year: Optional[int] = 2026
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float
    assigned_user_id: Optional[int] = None

@router.post("/", response_model=TaskGridResponse)
def create_task(
    task_in: CreateTaskRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_active_admin)
) -> Any:
    """Admin creates a new task grid tile"""
    existing = db.query(TaskGrid).filter(TaskGrid.grid_code == task_in.grid_code).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Grid code '{task_in.grid_code}' sudah terdaftar")
    
    geom_dict = {
        "type": "Polygon",
        "coordinates": [[
            [task_in.min_lon, task_in.min_lat],
            [task_in.max_lon, task_in.min_lat],
            [task_in.max_lon, task_in.max_lat],
            [task_in.min_lon, task_in.max_lat],
            [task_in.min_lon, task_in.min_lat]
        ]]
    }
    
    initial_status = "ASSIGNED" if task_in.assigned_user_id else "UNASSIGNED"
    
    new_task = TaskGrid(
        grid_code=task_in.grid_code,
        study_area_id=task_in.study_area_id,
        year=task_in.year or 2026,
        min_lon=task_in.min_lon,
        min_lat=task_in.min_lat,
        max_lon=task_in.max_lon,
        max_lat=task_in.max_lat,
        geom_geojson=json.dumps(geom_dict),
        assigned_user_id=task_in.assigned_user_id,
        status=initial_status,
        updated_at=datetime.utcnow()
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    assignee_name = new_task.assignee.full_name if new_task.assignee else None
    study_name = new_task.study_area.name if new_task.study_area else None

    return TaskGridResponse(
        id=new_task.id,
        grid_code=new_task.grid_code,
        study_area_id=new_task.study_area_id,
        study_area_name=study_name,
        year=new_task.year,
        min_lon=new_task.min_lon,
        min_lat=new_task.min_lat,
        max_lon=new_task.max_lon,
        max_lat=new_task.max_lat,
        geom_geojson=new_task.geom_geojson,
        assigned_user_id=new_task.assigned_user_id,
        assigned_user_name=assignee_name,
        status=new_task.status,
        reviewer_notes=new_task.reviewer_notes,
        annotation_count=0,
        updated_at=new_task.updated_at
    )

@router.get("/", response_model=List[TaskGridResponse])
def get_tasks(
    study_area_id: Optional[int] = None,
    year: Optional[int] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    assigned_to_me: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    query = db.query(TaskGrid).options(
        joinedload(TaskGrid.assignee),
        joinedload(TaskGrid.study_area)
    )
    
    if study_area_id:
        query = query.filter(TaskGrid.study_area_id == study_area_id)
    if year:
        query = query.filter(TaskGrid.year == year)
    if status_filter and isinstance(status_filter, str):
        query = query.filter(TaskGrid.status == status_filter)
    if assigned_to_me:
        query = query.filter(TaskGrid.assigned_user_id == current_user.id)
        
    tasks = query.all()
    
    # Batch query annotation count to avoid N+1 query loop and avoid SQLite >999 IN-parameter limit
    ann_counts = {}
    if tasks:
        task_ids = [t.id for t in tasks]
        q_cnt = db.query(
            Annotation.task_grid_id,
            func.count(Annotation.id)
        )
        if len(task_ids) <= 500:
            q_cnt = q_cnt.filter(Annotation.task_grid_id.in_(task_ids))
        counts_res = q_cnt.group_by(Annotation.task_grid_id).all()
        ann_counts = {grid_id: count for grid_id, count in counts_res}
    
    result = []
    for t in tasks:
        ann_cnt = ann_counts.get(t.id, 0)
        assignee_name = t.assignee.full_name if t.assignee else None
        study_name = t.study_area.name if t.study_area else None
        
        result.append(TaskGridResponse(
            id=t.id,
            grid_code=t.grid_code,
            study_area_id=t.study_area_id,
            study_area_name=study_name,
            year=t.year,
            min_lon=t.min_lon,
            min_lat=t.min_lat,
            max_lon=t.max_lon,
            max_lat=t.max_lat,
            geom_geojson=t.geom_geojson,
            assigned_user_id=t.assigned_user_id,
            assigned_user_name=assignee_name,
            status=t.status,
            reviewer_notes=t.reviewer_notes,
            annotation_count=ann_cnt,
            updated_at=t.updated_at
        ))
    return result

@router.get("/{task_id}", response_model=TaskGridResponse)
def get_task_detail(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task grid not found")
        
    ann_cnt = db.query(func.count(Annotation.id)).filter(Annotation.task_grid_id == task.id).scalar() or 0
    assignee_name = task.assignee.full_name if task.assignee else None
    study_name = task.study_area.name if task.study_area else None

    return TaskGridResponse(
        id=task.id,
        grid_code=task.grid_code,
        study_area_id=task.study_area_id,
        study_area_name=study_name,
        year=task.year,
        min_lon=task.min_lon,
        min_lat=task.min_lat,
        max_lon=task.max_lon,
        max_lat=task.max_lat,
        geom_geojson=task.geom_geojson,
        assigned_user_id=task.assigned_user_id,
        assigned_user_name=assignee_name,
        status=task.status,
        reviewer_notes=task.reviewer_notes,
        annotation_count=ann_cnt,
        updated_at=task.updated_at
    )

@router.get("/{task_id}/siblings")
def get_task_siblings(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Returns corresponding tasks for this exact spatial grid in other available years."""
    current = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not current:
        raise HTTPException(status_code=404, detail="Task grid not found")
        
    parts = current.grid_code.rsplit("_", 1)
    if len(parts) == 2 and parts[1].isdigit() and len(parts[1]) == 4:
        base_code = parts[0]
    else:
        base_code = current.grid_code

    query = db.query(TaskGrid).filter(
        TaskGrid.study_area_id == current.study_area_id,
        TaskGrid.id != current.id
    )
    if current.tile_key:
        query = query.filter(
            (TaskGrid.tile_key == current.tile_key) | (TaskGrid.grid_code.like(f"{base_code}\\_%", escape="\\"))
        )
    else:
        query = query.filter(TaskGrid.grid_code.like(f"{base_code}\\_%", escape="\\"))

    candidates = query.order_by(TaskGrid.year.desc()).all()
    
    result = []
    for s in candidates:
        s_parts = s.grid_code.rsplit("_", 1)
        s_base = s_parts[0] if (len(s_parts) == 2 and s_parts[1].isdigit() and len(s_parts[1]) == 4) else s.grid_code
        is_match = bool((current.tile_key and s.tile_key == current.tile_key) or (s_base == base_code))
        if not is_match:
            continue

        ann_cnt = db.query(func.count(Annotation.id)).filter(Annotation.task_grid_id == s.id).scalar() or 0
        assignee_name = s.assignee.full_name if s.assignee else None
        result.append({
            "id": s.id,
            "grid_code": s.grid_code,
            "year": s.year,
            "status": s.status,
            "annotation_count": ann_cnt,
            "assigned_user_name": assignee_name
        })
    return result

@router.post("/{task_id}/claim")
def claim_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    HOT OSM style: Contributor claims/locks a grid tile to start annotating.
    Only UNASSIGNED grids can be claimed by contributors.
    Admins can force-assign any grid.
    """
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Non-admin users can ONLY claim UNASSIGNED grids or grids without an active assignee
    if current_user.role != "admin":
        if task.assigned_user_id is not None and task.assigned_user_id != current_user.id:
            status_labels = {
                "IN_PROGRESS": "sedang dikerjakan",
                "SUBMITTED": "menunggu review QC",
                "REVISION_NEEDED": "dalam proses revisi",
                "APPROVED": "sudah disetujui",
                "ASSIGNED": "sudah di-assign"
            }
            label = status_labels.get(task.status, task.status)
            assignee_info = f" oleh {task.assignee.full_name}" if task.assignee else ""
            raise HTTPException(
                status_code=400,
                detail=f"Grid ini tidak tersedia — status saat ini: {label}{assignee_info}. Hanya grid berstatus 'Tersedia' yang bisa diambil."
            )
        if task.status in ["SUBMITTED", "APPROVED"]:
            raise HTTPException(
                status_code=400,
                detail=f"Grid ini berstatus '{task.status}' dan sedang dalam proses review QC / sudah selesai."
            )

    task.assigned_user_id = current_user.id
    task.status = "IN_PROGRESS"
    task.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(task)
    return {
        "message": f"Berhasil mengklaim grid {task.grid_code}",
        "task_id": task.id,
        "status": task.status,
        "assigned_user_name": current_user.full_name
    }

@router.post("/{task_id}/unclaim")
def unclaim_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Release task back to pool.
    - Admin can unclaim ANY task (even if assigned_user_id is null/orphaned).
    - Annotators can unclaim tasks assigned to THEMSELVES.
    All existing annotation data remains safely preserved in database.
    """
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    is_admin = current_user.role == "admin"
    is_assignee = task.assigned_user_id == current_user.id

    if not is_admin and not is_assignee:
        raise HTTPException(
            status_code=403,
            detail="Hanya Administrator atau pengguna yang ditugaskan yang dapat melepas grid ini ke antrean umum."
        )

    task.assigned_user_id = None
    task.status = "UNASSIGNED"
    task.reviewer_notes = None
    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    return {
        "message": f"Grid {task.grid_code} berhasil dikembalikan ke antrean umum. Data poligon anotasi tetap tersimpan aman.",
        "task_id": task.id
    }

@router.post("/{task_id}/reset-annotations")
def reset_task_annotations(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Reset all polygon annotations on a specific task grid.
    Permitted for Administrator or the user currently assigned to the task.
    Deletes all annotations on this grid and sets status to IN_PROGRESS.
    Does NOT affect any other grids.
    """
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    is_admin = current_user.role == "admin"
    is_assignee = task.assigned_user_id == current_user.id

    if not is_admin and not is_assignee:
        raise HTTPException(
            status_code=403,
            detail="Hanya Administrator atau pengguna yang ditugaskan yang dapat mereset poligon grid ini."
        )

    deleted_count = db.query(Annotation).filter(Annotation.task_grid_id == task_id).delete()
    if task.assigned_user_id:
        task.status = "IN_PROGRESS"
    else:
        task.status = "UNASSIGNED"
    task.reviewer_notes = None
    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)

    return {
        "message": f"Berhasil mereset {deleted_count} poligon pada grid {task.grid_code}. Anda dapat memulai digitasi dari awal.",
        "task_id": task.id,
        "deleted_count": deleted_count
    }

@router.post("/{task_id}/assign")
def assign_task(
    task_id: int,
    assign_req: TaskAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_reviewer)
) -> Any:
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    assignee_name = None
    if assign_req.user_id:
        target_user = db.query(User).filter(User.id == assign_req.user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")
        task.assigned_user_id = target_user.id
        assignee_name = target_user.full_name or target_user.username
        if task.status == TaskStatus.UNASSIGNED.value:
            task.status = TaskStatus.ASSIGNED.value
    else:
        task.assigned_user_id = None
        task.status = TaskStatus.UNASSIGNED.value
        
    db.commit()
    db.refresh(task)
    return {
        "message": f"Grid {task.grid_code} berhasil ditugaskan ke {assignee_name}" if assignee_name else f"Penugasan grid {task.grid_code} berhasil dilepas.",
        "task_id": task.id,
        "assigned_to": task.assigned_user_id,
        "assigned_user_name": assignee_name,
        "status": task.status
    }

@router.post("/{task_id}/status")
def update_task_status(
    task_id: int,
    status_update: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    new_status = status_update.status.upper()
    old_status = task.status

    # Idempotent status update: if already in the desired status, succeed gracefully
    if old_status == new_status:
        if status_update.reviewer_notes is not None:
            task.reviewer_notes = status_update.reviewer_notes
            task.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(task)
        return task

    # Define valid transitions
    VALID_TRANSITIONS = {
        "UNASSIGNED": ["ASSIGNED", "IN_PROGRESS", "SUBMITTED"],
        "ASSIGNED": ["IN_PROGRESS", "UNASSIGNED", "SUBMITTED"],
        "IN_PROGRESS": ["SUBMITTED", "APPROVED"],
        "SUBMITTED": ["APPROVED", "REVISION_NEEDED", "IN_PROGRESS"],
        "REVISION_NEEDED": ["IN_PROGRESS", "SUBMITTED", "APPROVED"],
        "APPROVED": ["REVISION_NEEDED", "IN_PROGRESS"],  # Admin/Dosen can reopen
    }

    # Permissions check
    user_role = (current_user.role or "").strip().lower()
    if user_role not in ["admin", "dosen", "supervisi", "reviewer"]:
        if task.assigned_user_id is None:
            task.assigned_user_id = current_user.id
        elif task.assigned_user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Hanya dapat mengubah status grid milik sendiri")
        # Contributors can transition from ASSIGNED / IN_PROGRESS / REVISION_NEEDED / UNASSIGNED -> SUBMITTED or IN_PROGRESS
        allowed_contributor = {
            "UNASSIGNED": ["IN_PROGRESS", "SUBMITTED"],
            "ASSIGNED": ["IN_PROGRESS", "SUBMITTED"],
            "IN_PROGRESS": ["SUBMITTED"],
            "REVISION_NEEDED": ["IN_PROGRESS", "SUBMITTED"],
        }
        contributor_allowed = allowed_contributor.get(old_status, [])
        if new_status not in contributor_allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Kontributor hanya dapat submit grid (status saat ini: {old_status})"
            )
    else:
        # Admin or Dosen Reviewer: validate transition is logical
        allowed = VALID_TRANSITIONS.get(old_status, [])
        if new_status not in allowed and new_status != "UNASSIGNED":
            raise HTTPException(
                status_code=400,
                detail=f"Transisi status tidak valid: {old_status} → {new_status}. Transisi yang diperbolehkan: {allowed}"
            )

    if new_status == "SUBMITTED":
        total_polys = db.query(func.count(Annotation.id)).filter(Annotation.task_grid_id == task.id).scalar() or 0
        if total_polys == 0:
            raise HTTPException(
                status_code=400,
                detail="Tidak dapat submit: grid belum memiliki poligon anotasi."
            )
        class0_count = (
            db.query(func.count(Annotation.id))
            .filter(Annotation.task_grid_id == task.id, Annotation.class_id == 0)
            .scalar()
            or 0
        )
        if class0_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Tidak dapat submit: masih terdapat {class0_count} poligon kelas 0 (Belum Teridentifikasi). Klasifikasikan semua poligon terlebih dahulu."
            )

    task.status = new_status
    task.updated_at = datetime.utcnow()
    if new_status == "UNASSIGNED":
        task.assigned_user_id = None
        task.completed_at = None
    if status_update.reviewer_notes is not None:
        task.reviewer_notes = status_update.reviewer_notes
    if new_status == "APPROVED":
        task.completed_at = datetime.utcnow()

    db.commit()
    db.refresh(task)
    return {"message": f"Status berhasil diubah: {old_status} → {new_status}", "task_id": task.id, "status": task.status}

@router.get("/stats/summary")
def get_project_stats(
    db: Session = Depends(get_db)
) -> Any:
    total_tasks = db.query(func.count(TaskGrid.id)).scalar() or 0
    unassigned = db.query(func.count(TaskGrid.id)).filter(TaskGrid.status == "UNASSIGNED").scalar() or 0
    assigned = db.query(func.count(TaskGrid.id)).filter(TaskGrid.status == "ASSIGNED").scalar() or 0
    in_progress = db.query(func.count(TaskGrid.id)).filter(TaskGrid.status == "IN_PROGRESS").scalar() or 0
    submitted = db.query(func.count(TaskGrid.id)).filter(TaskGrid.status == "SUBMITTED").scalar() or 0
    approved = db.query(func.count(TaskGrid.id)).filter(TaskGrid.status == "APPROVED").scalar() or 0
    revision = db.query(func.count(TaskGrid.id)).filter(TaskGrid.status == "REVISION_NEEDED").scalar() or 0
    total_annotations = db.query(func.count(Annotation.id)).scalar() or 0

    # Stats per student
    students = db.query(User).filter(func.lower(User.role) != "admin").all()
    student_stats = []
    for s in students:
        s_assigned = db.query(func.count(TaskGrid.id)).filter(TaskGrid.assigned_user_id == s.id).scalar() or 0
        s_submitted = db.query(func.count(TaskGrid.id)).filter(TaskGrid.assigned_user_id == s.id, TaskGrid.status == "SUBMITTED").scalar() or 0
        s_approved = db.query(func.count(TaskGrid.id)).filter(TaskGrid.assigned_user_id == s.id, TaskGrid.status == "APPROVED").scalar() or 0
        s_annotations = db.query(func.count(Annotation.id)).filter(Annotation.user_id == s.id).scalar() or 0
        
        student_stats.append({
            "user_id": s.id,
            "name": s.full_name,
            "username": s.username,
            "assigned_tasks": s_assigned,
            "submitted_tasks": s_submitted,
            "approved_tasks": s_approved,
            "total_polygons": s_annotations
        })

    student_stats.sort(key=lambda x: (x["total_polygons"], x["approved_tasks"], x["assigned_tasks"]), reverse=True)

    return {
        "total_tasks": total_tasks,
        "unassigned": unassigned,
        "assigned": assigned,
        "in_progress": in_progress,
        "submitted": submitted,
        "approved": approved,
        "revision_needed": revision,
        "total_polygons": total_annotations,
        "ready_for_dl_export": approved,
        "student_contributions": student_stats
    }


# ─────────────────────────────────────────────
# REVIEW PINS / NOTES PER POLYGON & MAP
# ─────────────────────────────────────────────

@router.get("/{task_id}/review-pins", response_model=List[TaskReviewPinResponse])
def get_task_review_pins(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """List all review pins/notes for a task grid"""
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    pins = db.query(TaskReviewPin).filter(TaskReviewPin.task_grid_id == task_id).order_by(TaskReviewPin.created_at.asc()).all()
    results = []
    for p in pins:
        results.append(TaskReviewPinResponse(
            id=p.id,
            task_grid_id=p.task_grid_id,
            annotation_id=p.annotation_id,
            lat=p.lat,
            lon=p.lon,
            note=p.note,
            status=p.status,
            reviewer_id=p.reviewer_id,
            reviewer_name=p.reviewer.full_name if p.reviewer else None,
            resolved_by_id=p.resolved_by_id,
            resolved_by_name=p.resolver.full_name if p.resolver else None,
            resolved_at=p.resolved_at,
            created_at=p.created_at,
            updated_at=p.updated_at
        ))
    return results

@router.post("/{task_id}/review-pins", response_model=TaskReviewPinResponse)
def create_task_review_pin(
    task_id: int,
    pin_in: TaskReviewPinCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Reviewer, Admin, or assigned Annotator adds an evaluation pin/note to a grid (independent of polygons or optionally attached)"""
    task = db.query(TaskGrid).filter(TaskGrid.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    role = (current_user.role or "").strip().lower()
    if role not in ["admin", "dosen", "supervisi", "reviewer"] and task.assigned_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Hanya Reviewer/Dosen, Admin, atau Petugas Grid yang dapat menambahkan pin catatan")

    if pin_in.annotation_id:
        ann = db.query(Annotation).filter(Annotation.id == pin_in.annotation_id, Annotation.task_grid_id == task_id).first()
        if not ann:
            # If specified annotation was not found, just detach it gracefully
            pin_in.annotation_id = None

    new_pin = TaskReviewPin(
        task_grid_id=task_id,
        annotation_id=pin_in.annotation_id,
        lat=pin_in.lat,
        lon=pin_in.lon,
        note=pin_in.note,
        status="PENDING",
        reviewer_id=current_user.id
    )
    db.add(new_pin)
    db.commit()
    db.refresh(new_pin)

    return TaskReviewPinResponse(
        id=new_pin.id,
        task_grid_id=new_pin.task_grid_id,
        annotation_id=new_pin.annotation_id,
        lat=new_pin.lat,
        lon=new_pin.lon,
        note=new_pin.note,
        status=new_pin.status,
        reviewer_id=new_pin.reviewer_id,
        reviewer_name=current_user.full_name,
        resolved_by_id=None,
        resolved_by_name=None,
        resolved_at=None,
        created_at=new_pin.created_at,
        updated_at=new_pin.updated_at
    )

@router.patch("/{task_id}/review-pins/{pin_id}", response_model=TaskReviewPinResponse)
def update_task_review_pin(
    task_id: int,
    pin_id: int,
    pin_update: TaskReviewPinUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Update review pin status (e.g. Mapper marks as RESOLVED or PENDING) or edit note"""
    pin = db.query(TaskReviewPin).filter(TaskReviewPin.id == pin_id, TaskReviewPin.task_grid_id == task_id).first()
    if not pin:
        raise HTTPException(status_code=404, detail="Review pin not found")

    if pin_update.status is not None:
        new_st = pin_update.status.upper()
        if new_st not in ["PENDING", "RESOLVED"]:
            raise HTTPException(status_code=400, detail="Status harus PENDING atau RESOLVED")
        pin.status = new_st
        if new_st == "RESOLVED":
            pin.resolved_by_id = current_user.id
            pin.resolved_at = datetime.utcnow()
        else:
            pin.resolved_by_id = None
            pin.resolved_at = None

    if pin_update.note is not None:
        role = (current_user.role or "").strip().lower()
        if role not in ["admin", "dosen", "supervisi", "reviewer"] and pin.reviewer_id != current_user.id:
            raise HTTPException(status_code=403, detail="Hanya pembuat catatan atau Reviewer yang dapat mengubah teks catatan")
        pin.note = pin_update.note

    db.commit()
    db.refresh(pin)

    return TaskReviewPinResponse(
        id=pin.id,
        task_grid_id=pin.task_grid_id,
        annotation_id=pin.annotation_id,
        lat=pin.lat,
        lon=pin.lon,
        note=pin.note,
        status=pin.status,
        reviewer_id=pin.reviewer_id,
        reviewer_name=pin.reviewer.full_name if pin.reviewer else None,
        resolved_by_id=pin.resolved_by_id,
        resolved_by_name=pin.resolver.full_name if pin.resolver else None,
        resolved_at=pin.resolved_at,
        created_at=pin.created_at,
        updated_at=pin.updated_at
    )

@router.delete("/{task_id}/review-pins/{pin_id}")
def delete_task_review_pin(
    task_id: int,
    pin_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Delete a review pin (Reviewer, Admin, or the pin author)"""
    pin = db.query(TaskReviewPin).filter(TaskReviewPin.id == pin_id, TaskReviewPin.task_grid_id == task_id).first()
    if not pin:
        raise HTTPException(status_code=404, detail="Review pin not found")

    role = (current_user.role or "").strip().lower()
    if role not in ["admin", "dosen", "supervisi", "reviewer"] and pin.reviewer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Hanya pembuat catatan atau Reviewer/Admin yang dapat menghapus catatan")

    db.delete(pin)
    db.commit()
    return {"success": True, "message": "Catatan review berhasil dihapus"}


# ─────────────────────────────────────────────
# MAPPER LEADERBOARD & PRODUCTIVITY ANALYTICS
# ─────────────────────────────────────────────

@router.get("/analytics/leaderboard")
def get_mapper_leaderboard(
    study_area_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Returns gamified leaderboard and productivity metrics for mappers:
    ranks, polygon counts, completed grids, approval ratings, and achievement badges.
    """
    users = db.query(User).filter(User.is_active == True).all()

    leaderboard = []
    for u in users:
        # Base query for tasks assigned to this user
        grid_q = db.query(TaskGrid).filter(TaskGrid.assigned_user_id == u.id)
        if study_area_id:
            grid_q = grid_q.filter(TaskGrid.study_area_id == study_area_id)

        total_grids = grid_q.count()
        ann_stats = db.query(
            func.count(Annotation.id),
            func.coalesce(func.sum(Annotation.area_sqm), 0.0)
        ).filter(Annotation.user_id == u.id).first()

        total_polygons = ann_stats[0] if ann_stats else 0
        if total_grids == 0 and total_polygons == 0:
            continue

        approved_grids = grid_q.filter(TaskGrid.status == "APPROVED").count()
        submitted_grids = grid_q.filter(TaskGrid.status == "SUBMITTED").count()
        in_progress_grids = grid_q.filter(TaskGrid.status == "IN_PROGRESS").count()

        total_area_ha = round((ann_stats[1] / 10000.0) if ann_stats else 0.0, 2)

        # QC Approval Rate calculation
        total_reviewed = approved_grids + grid_q.filter(TaskGrid.status == "REVISION_NEEDED").count()
        approval_rate = round((approved_grids / total_reviewed * 100.0), 1) if total_reviewed > 0 else 100.0

        # Dynamic Gamification Badge
        if approved_grids >= 25 or total_polygons >= 4000:
            badge = {"title": "🌟 Master Cartographer", "color": "amber", "level": 4}
        elif approved_grids >= 10 or total_polygons >= 1500:
            badge = {"title": "🎖️ Senior Mapper", "color": "indigo", "level": 3}
        elif approved_grids >= 3 or total_polygons >= 400:
            badge = {"title": "🚀 Active Contributor", "color": "emerald", "level": 2}
        else:
            badge = {"title": "🌱 Junior Annotator", "color": "slate", "level": 1}

        # Overall Score
        score = (approved_grids * 120) + (submitted_grids * 40) + int(total_polygons * 0.5)

        leaderboard.append({
            "user_id": u.id,
            "full_name": u.full_name or u.username or f"User #{u.id}",
            "role": u.role,
            "email": u.email,
            "total_grids": total_grids,
            "approved_grids": approved_grids,
            "submitted_grids": submitted_grids,
            "in_progress_grids": in_progress_grids,
            "total_polygons": total_polygons,
            "total_area_ha": total_area_ha,
            "approval_rate": approval_rate,
            "score": score,
            "badge": badge
        })

    # Sort by score descending
    leaderboard.sort(key=lambda x: (x["score"], x["approved_grids"], x["total_polygons"]), reverse=True)

    # Assign rank
    for idx, item in enumerate(leaderboard, start=1):
        item["rank"] = idx

    return {
        "leaderboard": leaderboard,
        "total_active_mappers": len(leaderboard)
    }


