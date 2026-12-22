import hashlib
import io
from datetime import date, datetime
from typing import Any
import pandas as pd
from sqlalchemy.orm import Session
from app.core.storage import storage
from app.models.tenant import Department
from app.models.work import CsvImport, CsvImportError, DailyTaskRecord, Project, Task
from app.models.workforce import Employee
from app.services.ai_engine import recompute_employee_daily_metric

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "employee_id": ("employee_id", "emp_id", "employee_code", "staff_id", "worker_id"),
    "employee_name": ("employee_name", "name", "full_name", "worker_name"),
    "department": ("department", "dept", "department_name"),
    "designation": ("designation", "role", "job_title", "title"),
    "project_id": ("project_id", "project_code", "project"),
    "task_id": ("task_id", "task_code"),
    "task_name": ("task_name", "task", "task_title", "work_item"),
    "task_category": ("task_category", "category", "work_category"),
    "assigned_date": ("assigned_date", "date", "work_date", "record_date"),
    "deadline": ("deadline", "due_date", "target_date"),
    "assigned_quantity": ("assigned_quantity", "assigned", "assigned_tasks", "target_qty"),
    "completed_quantity": ("completed_quantity", "completed", "completed_tasks", "done_qty"),
    "partial_quantity": ("partial_quantity", "partial", "in_progress_qty"),
    "pending_quantity": ("pending_quantity", "pending", "remaining_qty"),
    "task_complexity": ("task_complexity", "complexity", "difficulty"),
    "priority": ("priority", "urgency"),
    "estimated_hours": ("estimated_hours", "est_hours", "planned_hours"),
    "actual_hours": ("actual_hours", "hours_worked", "spent_hours"),
    "status": ("status", "task_status"),
    "on_leave": ("on_leave", "approved_leave", "leave"),
    "dependencies_blocked": ("dependencies_blocked", "blocked", "has_dependencies"),
    "resource_constrained": ("resource_constrained", "missing_resources", "resource_issue"),
}


def _read_dataframe(file_name: str, data: bytes) -> pd.DataFrame:
    lower = file_name.lower()
    buf = io.BytesIO(data)
    if lower.endswith(".csv"):
        df = pd.read_csv(buf, dtype=str, keep_default_na=False)
    elif lower.endswith((".xlsx", ".xls")):
        df = pd.read_excel(buf, dtype=str, keep_default_na=False)
    else:
        raise ValueError("Unsupported file type. Upload .csv, .xlsx, or .xls")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def suggest_column_mapping(columns: list[str]) -> dict[str, str]:
    normalized = {c.lower().replace(" ", "_"): c for c in columns}
    mapping: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[canonical] = normalized[alias]
                break
    return mapping


def preview_tabular_file(file_name: str, data: bytes) -> dict[str, Any]:
    df = _read_dataframe(file_name, data)
    cols = list(df.columns)
    return {
        "file_name": file_name,
        "columns": cols,
        "suggested_mapping": suggest_column_mapping(cols),
        "sample_rows": df.head(10).to_dict(orient="records"),
        "total_rows": len(df),
    }


def _parse_date(val: Any) -> date | None:
    s = str(val or "").strip()
    if not s or s.lower() in ("nan", "none", "null"):
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Invalid date: {s}")


def _parse_float(val: Any, default: float = 0.0) -> float:
    s = str(val or "").strip()
    if not s or s.lower() in ("nan", "none", "null"):
        return default
    num = float(s)
    if num < 0:
        raise ValueError("Negative numeric value is not permitted")
    return num


def _parse_bool(val: Any) -> bool:
    return str(val or "").strip().lower() in ("1", "true", "yes", "y")


def import_tabular_records(
    db: Session,
    company_id: int,
    user_id: int,
    file_name: str,
    data: bytes,
    column_mapping: dict[str, str] | None = None,
    auto_create_employees: bool = False,
) -> CsvImport:
    df = _read_dataframe(file_name, data)
    mapping = column_mapping or suggest_column_mapping(list(df.columns))
    storage_key, file_hash = storage.save_bytes(company_id, "csv_imports", file_name, data)

    csv_imp = CsvImport(
        company_id=company_id,
        uploaded_by=user_id,
        file_name=file_name,
        file_hash=file_hash,
        storage_key=storage_key,
        total_rows=len(df),
        column_mapping_json=mapping,
        status="processing",
    )
    db.add(csv_imp)
    db.flush()

    employees_by_code = {
        e.employee_code.strip().upper(): e
        for e in db.query(Employee).filter(Employee.company_id == company_id).all()
    }
    depts_by_name = {
        d.name.strip().lower(): d for d in db.query(Department).filter(Department.company_id == company_id).all()
    }
    projects_by_code = {
        p.code.strip().upper(): p for p in db.query(Project).filter(Project.company_id == company_id).all()
    }
    tasks_by_code = {
        t.task_code.strip().upper(): t for t in db.query(Task).filter(Task.company_id == company_id).all()
    }
    existing_fps = {
        r[0]
        for r in db.query(DailyTaskRecord.row_fingerprint)
        .filter(DailyTaskRecord.company_id == company_id)
        .all()
    }

    imported = 0
    duplicates = 0
    errors = 0
    affected_emp_dates: set[tuple[int, date]] = set()

    def _get(row: dict[str, Any], canonical: str) -> str:
        col = mapping.get(canonical, canonical)
        return str(row.get(col, "")).strip()

    for idx, row in enumerate(df.to_dict(orient="records"), start=2):
        try:
            emp_code = _get(row, "employee_id").upper()
            task_name = _get(row, "task_name")
            assigned_date_raw = _get(row, "assigned_date")
            assigned_raw = _get(row, "assigned_quantity")

            for req_name, req_val in (
                ("employee_id", emp_code),
                ("task_name", task_name),
                ("assigned_date", assigned_date_raw),
                ("assigned_quantity", assigned_raw),
            ):
                if not req_val:
                    raise ValueError(f"Missing required field '{req_name}'")

            rec_date = _parse_date(assigned_date_raw)
            if rec_date is None:
                raise ValueError("Missing assigned_date")
            deadline = _parse_date(_get(row, "deadline"))
            assigned_qty = _parse_float(assigned_raw)
            completed_qty = _parse_float(_get(row, "completed_quantity"), 0.0)
            partial_qty = _parse_float(_get(row, "partial_quantity"), 0.0)
            pending_raw = _get(row, "pending_quantity")
            pending_qty = (
                _parse_float(pending_raw)
                if pending_raw
                else max(0.0, assigned_qty - completed_qty - partial_qty)
            )
            est_hours = _parse_float(_get(row, "estimated_hours"), 0.0)
            act_hours = _parse_float(_get(row, "actual_hours"), 0.0)

            emp = employees_by_code.get(emp_code)
            if not emp:
                if not auto_create_employees:
                    raise ValueError(f"Unknown employee_id '{emp_code}'")
                dept_name = _get(row, "department")
                dept = depts_by_name.get(dept_name.lower()) if dept_name else None
                if dept_name and not dept:
                    dept = Department(company_id=company_id, name=dept_name)
                    db.add(dept)
                    db.flush()
                    depts_by_name[dept_name.lower()] = dept
                emp = Employee(
                    company_id=company_id,
                    employee_code=emp_code,
                    full_name=_get(row, "employee_name") or emp_code,
                    department_id=dept.id if dept else None,
                    designation=_get(row, "designation") or "Associate",
                    employment_type=str(row.get("employment_type", "")).strip() or "Full-Time",
                    location=str(row.get("location", "")).strip(),
                    gender=str(row.get("gender", "")).strip() or None,
                    age_group=str(row.get("age_group", "")).strip() or None,
                    experience_years=float(row.get("experience_years") or 0.0),
                )
                db.add(emp)
                db.flush()
                employees_by_code[emp_code] = emp

            proj_code = _get(row, "project_id").upper()
            proj = projects_by_code.get(proj_code) if proj_code else None
            task_code = _get(row, "task_id").upper()
            task = tasks_by_code.get(task_code) if task_code else None

            fp_raw = f"{company_id}|{emp_code}|{rec_date.isoformat()}|{task_name.lower()}|{proj_code}"
            fingerprint = hashlib.sha256(fp_raw.encode("utf-8")).hexdigest()
            if fingerprint in existing_fps:
                duplicates += 1
                continue
            existing_fps.add(fingerprint)

            complexity = (_get(row, "task_complexity") or "medium").lower()
            if complexity not in ("low", "medium", "high", "critical"):
                complexity = "medium"
            priority = (_get(row, "priority") or "medium").lower()
            if priority not in ("low", "medium", "high", "urgent"):
                priority = "medium"

            db.add(
                DailyTaskRecord(
                    company_id=company_id,
                    employee_id=emp.id,
                    project_id=proj.id if proj else None,
                    task_id=task.id if task else None,
                    csv_import_id=csv_imp.id,
                    record_date=rec_date,
                    task_name=task_name,
                    task_category=_get(row, "task_category") or "General",
                    deadline=deadline,
                    assigned_quantity=assigned_qty,
                    completed_quantity=completed_qty,
                    partial_quantity=partial_qty,
                    pending_quantity=pending_qty,
                    task_complexity=complexity,
                    priority=priority,
                    estimated_hours=est_hours,
                    actual_hours=act_hours,
                    on_leave=_parse_bool(_get(row, "on_leave")),
                    dependencies_blocked=_parse_bool(_get(row, "dependencies_blocked")),
                    resource_constrained=_parse_bool(_get(row, "resource_constrained")),
                    status=(_get(row, "status") or "completed").lower(),
                    row_fingerprint=fingerprint,
                )
            )
            imported += 1
            affected_emp_dates.add((emp.id, rec_date))
        except Exception as exc:
            errors += 1
            db.add(
                CsvImportError(
                    company_id=company_id,
                    csv_import_id=csv_imp.id,
                    row_number=idx,
                    field_name="",
                    error_message=str(exc)[:490],
                    raw_row_json=row,
                )
            )

    db.flush()
    for emp_id, rec_date in affected_emp_dates:
        recompute_employee_daily_metric(db, company_id, emp_id, rec_date)

    csv_imp.imported_rows = imported
    csv_imp.duplicate_rows = duplicates
    csv_imp.error_rows = errors
    csv_imp.status = "completed_with_errors" if errors else "completed"
    db.flush()
    return csv_imp
