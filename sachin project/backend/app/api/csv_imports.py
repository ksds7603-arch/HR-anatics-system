import io
import json
from datetime import date, timedelta
import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.core.audit import log_audit
from app.core.database import get_db
from app.core.deps import require_roles, resolve_company_id
from app.models.work import CsvImport, CsvImportError, DailyTaskRecord
from app.models.workforce import User
from app.schemas.csv_import import CsvImportErrorOut, CsvImportOut, CsvPreviewOut
from app.services.csv_pipeline import import_tabular_records, preview_tabular_file

router = APIRouter(prefix="/api/csv", tags=["csv"])


@router.get("/sample-template")
def download_sample_template(fmt: str = Query(default="xlsx", pattern="^(xlsx|csv)$")):
    base = date.today() - timedelta(days=5)
    sample_rows = []
    specs = [
        ("EMP011", "Sanya Mehta", "Engineering", "Backend Engineer", "Python", "Build API Endpoints", "high", "high", 8, 7.5),
        ("EMP012", "Kabir Nair", "Operations", "Quality Analyst", "Excel", "Daily Quality Audit", "medium", "medium", 6, 6.0),
        ("EMP013", "Divya Rao", "Warehouse", "Logistics Lead", "Inventory Management", "Dispatch & Packing", "medium", "high", 7, 7.5),
    ]
    for d in range(6):
        day = (base + timedelta(days=d)).isoformat()
        dl = (base + timedelta(days=d + 1)).isoformat()
        for code, name, dept, role, cat, tname, comp, prio, est, act in specs:
            done = 9 if d % 2 == 0 else 8
            sample_rows.append(
                {
                    "employee_id": code,
                    "employee_name": name,
                    "department": dept,
                    "designation": role,
                    "task_name": tname,
                    "task_category": cat,
                    "assigned_date": day,
                    "deadline": dl,
                    "assigned_quantity": 10,
                    "completed_quantity": done,
                    "partial_quantity": 10 - done,
                    "pending_quantity": 0,
                    "task_complexity": comp,
                    "priority": prio,
                    "estimated_hours": est,
                    "actual_hours": act,
                    "status": "completed" if done == 10 else "partial",
                }
            )
    df = pd.DataFrame(sample_rows)
    if fmt == "csv":
        return Response(
            content=df.to_csv(index=False).encode("utf-8"),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="sample_daily_tasks.csv"'},
        )
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="DailyTasks", index=False)
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="sample_daily_tasks.xlsx"'},
    )


@router.post("/preview", response_model=CsvPreviewOut)
async def preview_csv(
    file: UploadFile = File(...),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager", "project_manager")),
):
    try:
        data = await file.read()
        return preview_tabular_file(file.filename or "upload.csv", data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/upload", response_model=CsvImportOut, status_code=201)
async def upload_csv(
    file: UploadFile = File(...),
    column_mapping: str = Form(default=""),
    auto_create_employees: bool = Form(default=False),
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager", "project_manager")),
    db: Session = Depends(get_db),
):
    try:
        mapping = json.loads(column_mapping) if column_mapping.strip() else None
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in column_mapping")

    data = await file.read()
    try:
        imp = import_tabular_records(
            db=db,
            company_id=company_id,
            user_id=user.id,
            file_name=file.filename or "upload.csv",
            data=data,
            column_mapping=mapping,
            auto_create_employees=auto_create_employees,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    log_audit(db, "csv_upload", "csv_import", imp.id, company_id, user.id, {"imported": imp.imported_rows, "errors": imp.error_rows})
    db.commit()
    db.refresh(imp)
    return imp


@router.get("/imports", response_model=list[CsvImportOut])
def list_imports(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    return (
        db.query(CsvImport)
        .filter(CsvImport.company_id == company_id)
        .order_by(CsvImport.created_at.desc())
        .limit(100)
        .all()
    )


@router.get("/imports/{import_id}/errors", response_model=list[CsvImportErrorOut])
def get_import_errors(import_id: int, company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    return (
        db.query(CsvImportError)
        .filter(CsvImportError.company_id == company_id, CsvImportError.csv_import_id == import_id)
        .order_by(CsvImportError.row_number.asc())
        .all()
    )


@router.get("/records")
def list_daily_records(
    company_id: int = Depends(resolve_company_id),
    employee_id: int | None = None,
    limit: int = 200,
    db: Session = Depends(get_db),
):
    q = db.query(DailyTaskRecord).filter(DailyTaskRecord.company_id == company_id)
    if employee_id is not None:
        q = q.filter(DailyTaskRecord.employee_id == employee_id)
    rows = q.order_by(DailyTaskRecord.record_date.desc()).limit(min(limit, 500)).all()
    return [
        {
            "id": r.id,
            "employee_id": r.employee_id,
            "record_date": r.record_date,
            "task_name": r.task_name,
            "task_category": r.task_category,
            "assigned_quantity": r.assigned_quantity,
            "completed_quantity": r.completed_quantity,
            "partial_quantity": r.partial_quantity,
            "pending_quantity": r.pending_quantity,
            "task_complexity": r.task_complexity,
            "priority": r.priority,
            "estimated_hours": r.estimated_hours,
            "actual_hours": r.actual_hours,
            "status": r.status,
        }
        for r in rows
    ]
