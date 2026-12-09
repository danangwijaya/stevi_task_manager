from sqlalchemy import Column, Integer, String, Boolean, Float, Text, DateTime, ForeignKey, Index, text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.db.session import Base

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    DOSEN = "dosen"
    ANNOTATOR = "annotator"

class TaskStatus(str, enum.Enum):
    UNASSIGNED = "UNASSIGNED"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REVISION_NEEDED = "REVISION_NEEDED"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default=UserRole.ANNOTATOR.value, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Profil & Administrasi Dokumen (Opsional)
    phone = Column(String(50), nullable=True)
    institution = Column(String(255), nullable=True)
    department = Column(String(255), nullable=True)
    nim_nip = Column(String(100), nullable=True)
    gender = Column(String(10), nullable=True) # L / P
    address = Column(Text, nullable=True)

    # Relationships
    assigned_tasks = relationship("TaskGrid", back_populates="assignee", foreign_keys="TaskGrid.assigned_user_id")
    annotations = relationship("Annotation", back_populates="author")

class StudyArea(Base):
    __tablename__ = "study_areas"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    center_lat = Column(Float, nullable=False)
    center_lon = Column(Float, nullable=False)
    default_zoom = Column(Integer, default=11)
    priority = Column(String(20), default="MEDIUM") # URGENT, HIGH, MEDIUM, LOW
    difficulty = Column(String(30), default="Moderate") # Beginner, Moderate, Challenging
    bounds_geojson = Column(Text, nullable=True) # GeoJSON boundary
    created_at = Column(DateTime, default=datetime.utcnow)

    tasks = relationship("TaskGrid", back_populates="study_area", cascade="all, delete-orphan")

class TaskGrid(Base):
    __tablename__ = "task_grids"
    
    id = Column(Integer, primary_key=True, index=True)
    grid_code = Column(String(50), unique=True, index=True, nullable=False)
    study_area_id = Column(Integer, ForeignKey("study_areas.id"), nullable=False, index=True)
    year = Column(Integer, default=2026, nullable=False, index=True)
    
    # Bounding Box in WGS84
    min_lon = Column(Float, nullable=False)
    min_lat = Column(Float, nullable=False)
    max_lon = Column(Float, nullable=False)
    max_lat = Column(Float, nullable=False)
    geom_geojson = Column(Text, nullable=False) # Polygon GeoJSON
    
    # Raster COG Integration (Dynamic multi-year support)
    tile_key = Column(String(100), index=True, nullable=True) # e.g. "0000000000-0000008192"
    raster_file_2022 = Column(String(255), nullable=True)
    raster_file_2025 = Column(String(255), nullable=True)
    
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    status = Column(String(30), default=TaskStatus.UNASSIGNED.value, nullable=False, index=True)
    reviewer_notes = Column(Text, nullable=True)
    
    # Tahapan QC & Finishing
    qc1_approved = Column(Boolean, default=False, nullable=True)
    qc2_approved = Column(Boolean, default=False, nullable=True)
    finishing_approved = Column(Boolean, default=False, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    study_area = relationship("StudyArea", back_populates="tasks")
    assignee = relationship("User", back_populates="assigned_tasks", foreign_keys=[assigned_user_id])
    annotations = relationship("Annotation", back_populates="task_grid", cascade="all, delete-orphan")
    review_pins = relationship("TaskReviewPin", back_populates="task_grid", cascade="all, delete-orphan")
    snapshots = relationship("GridSnapshot", back_populates="task_grid", cascade="all, delete-orphan", order_by="desc(GridSnapshot.version_number)")

class Annotation(Base):
    __tablename__ = "annotations"
    
    id = Column(Integer, primary_key=True, index=True)
    task_grid_id = Column(Integer, ForeignKey("task_grids.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    class_id = Column(Integer, nullable=False, index=True) # 1 to 12
    class_name = Column(String(100), nullable=False)
    geom_geojson = Column(Text, nullable=False) # GeoJSON Feature geometry
    area_sqm = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # Key the client assigns to a polygon it creates; makes re-sent inserts idempotent (delta save)
    client_uid = Column(String(64), nullable=True)

    __table_args__ = (
        Index("uq_annotations_grid_client_uid", "task_grid_id", "client_uid", unique=True,
              postgresql_where=text("client_uid IS NOT NULL"), sqlite_where=text("client_uid IS NOT NULL")),
    )

    # Relationships
    task_grid = relationship("TaskGrid", back_populates="annotations")
    author = relationship("User", back_populates="annotations")
    review_pins = relationship("TaskReviewPin", back_populates="annotation")

class TaskReviewPin(Base):
    __tablename__ = "task_review_pins"

    id = Column(Integer, primary_key=True, index=True)
    task_grid_id = Column(Integer, ForeignKey("task_grids.id"), nullable=False, index=True)
    annotation_id = Column(Integer, ForeignKey("annotations.id"), nullable=True, index=True)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    note = Column(Text, nullable=False)
    status = Column(String(20), default="PENDING", nullable=False) # PENDING, RESOLVED
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    resolved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    task_grid = relationship("TaskGrid", back_populates="review_pins")
    annotation = relationship("Annotation", back_populates="review_pins")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    resolver = relationship("User", foreign_keys=[resolved_by_id])

class LandCoverClass(Base):
    __tablename__ = "land_cover_classes"
    
    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    color_hex = Column(String(10), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)

class ExportJob(Base):
    __tablename__ = "export_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    status = Column(String(30), default="PENDING")
    year = Column(Integer, nullable=False)
    total_patches = Column(Integer, default=0)
    zip_file_path = Column(String(255), nullable=True)
    log_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

class GridSnapshot(Base):
    __tablename__ = "grid_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    task_grid_id = Column(Integer, ForeignKey("task_grids.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    version_number = Column(Integer, nullable=False, default=1)
    note = Column(String(255), nullable=True) # e.g. "Draf Disimpan", "Sebelum Auto-Heal QC", "Rollback ke v2"
    features_count = Column(Integer, nullable=False, default=0)
    geojson_data = Column(Text, nullable=False) # JSON string of FeatureCollection
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    task_grid = relationship("TaskGrid", back_populates="snapshots")
    author = relationship("User", foreign_keys=[user_id])

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(50), nullable=False, index=True) # SAVE_ANNOTATIONS, RESTORE_SNAPSHOT, AUTO_HEAL, OVERLAP_RESOLVED, STATUS_CHANGE, DELETE_ANNOTATION
    entity_type = Column(String(50), nullable=False, index=True) # task_grid, annotation, user
    entity_id = Column(Integer, nullable=True, index=True)
    task_grid_id = Column(Integer, ForeignKey("task_grids.id", ondelete="SET NULL"), nullable=True, index=True)
    details = Column(Text, nullable=True) # JSON string or descriptive text
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    task_grid = relationship("TaskGrid", foreign_keys=[task_grid_id])


class SpatialDataset(Base):
    __tablename__ = "sdi_datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    data_type = Column(String(20), nullable=False, index=True)  # 'vector' | 'raster'
    source_format = Column(String(20), nullable=False)  # 'shp' | 'gdb' | 'gpkg' | 'geojson' | 'geotiff'
    geometry_type = Column(String(50), nullable=True)  # 'Polygon', 'MultiPolygon', 'LineString', 'Point', etc.
    srid = Column(Integer, default=4326, nullable=False)
    feature_count = Column(Integer, default=0, nullable=False)
    bbox_json = Column(Text, nullable=True)  # JSON [minx, miny, maxx, maxy] in EPSG:4326
    fields_schema_json = Column(Text, nullable=True)  # JSON [{"name": ..., "type": ...}]
    raster_meta_json = Column(Text, nullable=True)  # JSON {width, height, bands, dtype, nodata, band_stats}
    file_path = Column(String(500), nullable=True)
    symbology_json = Column(Text, nullable=True)
    publish_wms = Column(Boolean, default=False, nullable=False)
    publish_tms = Column(Boolean, default=False, nullable=False)
    publish_wfs = Column(Boolean, default=False, nullable=False)
    is_public = Column(Boolean, default=True, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    features = relationship("SpatialFeature", back_populates="dataset", cascade="all, delete-orphan")
    owner = relationship("User", foreign_keys=[created_by])


class SpatialFeature(Base):
    __tablename__ = "sdi_features"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("sdi_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    fid = Column(Integer, nullable=False, index=True)
    properties_json = Column(Text, nullable=False, default="{}")
    geometry_geojson = Column(Text, nullable=False)
    minx = Column(Float, nullable=False, index=True)
    miny = Column(Float, nullable=False, index=True)
    maxx = Column(Float, nullable=False, index=True)
    maxy = Column(Float, nullable=False, index=True)

    dataset = relationship("SpatialDataset", back_populates="features")

    __table_args__ = (
        Index("idx_sdi_feat_bbox", "dataset_id", "minx", "miny", "maxx", "maxy"),
    )


class AnalysisSourceConfig(Base):
    __tablename__ = "analysis_source_configs"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(64), unique=True, nullable=False, default="default")
    config_json = Column(Text, nullable=False, default="{}")
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    aoi_mode = Column(String(32), nullable=False, index=True)
    aoi_label = Column(String(255), nullable=True)
    aoi_geojson = Column(Text, nullable=False)
    aggregation_level = Column(String(32), nullable=False, default="ue")
    status = Column(String(32), nullable=False, default="completed")
    error_message = Column(Text, nullable=True)
    summary_json = Column(Text, nullable=False, default="{}")
    result_geojson_path = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class AnalysisThreadMessage(Base):
    __tablename__ = "analysis_thread_messages"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(16), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    map_action_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)



