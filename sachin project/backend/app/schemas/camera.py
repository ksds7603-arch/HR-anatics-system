from datetime import date, datetime
from pydantic import BaseModel, Field
from app.schemas.common import OrmModel


class CameraCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    branch_id: int | None = None
    department_id: int | None = None
    work_zone: str = Field(min_length=1, max_length=120)
    zone_type: str = "factory"
    protocol: str = "RTSP"
    stream_url: str = ""
    privacy_notice_enabled: bool = True
    retention_days: int = Field(default=14, ge=1, le=90)


class CameraOut(OrmModel):
    id: int
    company_id: int
    branch_id: int | None
    department_id: int | None
    name: str
    work_zone: str
    zone_type: str
    protocol: str
    status: str
    privacy_notice_enabled: bool
    facial_recognition_enabled: bool
    retention_days: int
    last_heartbeat_at: datetime | None


class CameraEventIn(BaseModel):
    camera_id: int
    employee_id: int | None = None
    work_zone: str
    activity_type: str
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    duration_seconds: int = Field(default=60, ge=0)
    event_time: datetime | None = None


class ActivitySummaryOut(OrmModel):
    id: int
    camera_id: int
    employee_id: int | None
    summary_date: date
    work_zone: str
    active_minutes: float
    work_cycle_count: int
    task_relevant_ratio: float
    supporting_notes: str
