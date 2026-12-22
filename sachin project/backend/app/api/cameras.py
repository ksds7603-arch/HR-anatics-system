from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, resolve_company_id
from app.core.security import encrypt_secret
from app.models.camera import ActivitySummary, Camera
from app.models.workforce import User
from app.schemas.camera import ActivitySummaryOut, CameraCreate, CameraEventIn, CameraOut
from app.services.camera_cv import (
    analyze_frame_privacy_safe,
    capture_and_analyze_device,
    record_camera_event_and_summarize,
    test_camera_connection,
)
from app.services.crud import get_tenant_row, list_tenant_rows

router = APIRouter(prefix="/api/cameras", tags=["cameras"])


@router.get("", response_model=list[CameraOut])
def list_cameras(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows, _ = list_tenant_rows(db, Camera, company_id, order_by=Camera.id.asc())
    return rows


@router.post("", response_model=CameraOut, status_code=201)
def create_camera(
    payload: CameraCreate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin")),
    db: Session = Depends(get_db),
):
    cam = Camera(
        company_id=company_id,
        branch_id=payload.branch_id,
        department_id=payload.department_id,
        name=payload.name,
        work_zone=payload.work_zone,
        zone_type=payload.zone_type,
        protocol=payload.protocol,
        stream_url_encrypted=encrypt_secret(payload.stream_url),
        status="configured" if payload.stream_url else "unconfigured",
        privacy_notice_enabled=payload.privacy_notice_enabled,
        facial_recognition_enabled=False,
        retention_days=payload.retention_days,
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return cam


@router.post("/{camera_id}/test")
def test_camera(
    camera_id: int,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin")),
    db: Session = Depends(get_db),
):
    cam = get_tenant_row(db, Camera, company_id, camera_id, "Camera")
    res = test_camera_connection(cam)
    db.commit()
    return {"camera_id": cam.id, **res}


@router.post("/events")
def ingest_camera_event(
    payload: CameraEventIn,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "project_manager")),
    db: Session = Depends(get_db),
):
    cam = get_tenant_row(db, Camera, company_id, payload.camera_id, "Camera")
    try:
        ev, summary = record_camera_event_and_summarize(
            db,
            company_id,
            cam,
            payload.employee_id,
            payload.work_zone,
            payload.activity_type,
            payload.confidence,
            payload.duration_seconds,
            payload.event_time,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    db.commit()
    return {"event_id": ev.id, "summary_id": summary.id, "task_relevant_ratio": summary.task_relevant_ratio}


@router.post("/{camera_id}/analyze-frame")
async def analyze_camera_frame(
    camera_id: int,
    employee_id: int | None = None,
    file: UploadFile = File(...),
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "project_manager")),
    db: Session = Depends(get_db),
):
    cam = get_tenant_row(db, Camera, company_id, camera_id, "Camera")
    data = await file.read()
    try:
        cv_res = analyze_frame_privacy_safe(data, cam.zone_type)
        ev, summary = record_camera_event_and_summarize(
            db,
            company_id,
            cam,
            employee_id,
            cam.work_zone,
            cv_res["activity_type"],
            cv_res["confidence"],
            60,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    db.commit()
    return {"cv_result": cv_res, "event_id": ev.id, "summary_id": summary.id}


@router.post("/{camera_id}/capture-local")
def capture_local_camera(
    camera_id: int,
    employee_id: int | None = None,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "project_manager")),
    db: Session = Depends(get_db),
):
    cam = get_tenant_row(db, Camera, company_id, camera_id, "Camera")
    try:
        cv_res = capture_and_analyze_device(cam)
        ev, summary = record_camera_event_and_summarize(
            db,
            company_id,
            cam,
            employee_id,
            cam.work_zone,
            cv_res["activity_type"],
            cv_res["confidence"],
            60,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    db.commit()
    return {"cv_result": cv_res, "event_id": ev.id, "summary_id": summary.id}


@router.get("/summaries", response_model=list[ActivitySummaryOut])
def list_activity_summaries(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows, _ = list_tenant_rows(db, ActivitySummary, company_id, order_by=ActivitySummary.summary_date.desc())
    return rows
