from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, get_employee_for_user, require_roles, resolve_company_id
from app.models.analytics import HrReview, PerformanceMetric, TrainingRecord
from app.models.work import DailyTaskRecord
from app.models.workforce import Employee, EmployeeResume, EmployeeSkill, User
from app.schemas.common import PageOut
from app.schemas.org import EmployeeCreate, EmployeeOut, EmployeeUpdate
from app.services.ai_engine import compute_skills_compatibility, evaluate_employee_period
from app.services.crud import create_tenant_row, get_tenant_row, list_tenant_rows, update_tenant_row

router = APIRouter(prefix="/api/employees", tags=["employees"])


@router.get("", response_model=PageOut[EmployeeOut])
def list_employees(
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    search: str = Query(default=""),
    department_id: int | None = Query(default=None),
    skip: int = 0,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
):
    filters = []
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        if not own:
            return PageOut(items=[], total=0, skip=skip, limit=limit)
        filters.append(Employee.id == own.id)
    if department_id is not None:
        filters.append(Employee.department_id == department_id)
    if search.strip():
        pat = f"%{search.strip()}%"
        filters.append(or_(Employee.full_name.ilike(pat), Employee.employee_code.ilike(pat), Employee.designation.ilike(pat)))

    items, total = list_tenant_rows(db, Employee, company_id, filters=filters, order_by=Employee.id.asc(), skip=skip, limit=limit)
    return PageOut(items=items, total=total, skip=skip, limit=limit)


@router.post("", response_model=EmployeeOut, status_code=201)
def create_employee(
    payload: EmployeeCreate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    dup = (
        db.query(Employee)
        .filter(Employee.company_id == company_id, Employee.employee_code == payload.employee_code)
        .first()
    )
    if dup:
        raise HTTPException(status_code=409, detail="Employee code already exists in this company")
    emp = create_tenant_row(db, Employee, company_id, payload.model_dump())
    db.commit()
    db.refresh(emp)
    return emp


@router.patch("/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    emp = update_tenant_row(db, Employee, company_id, employee_id, payload.model_dump(exclude_none=True), "Employee")
    db.commit()
    db.refresh(emp)
    return emp


@router.get("/{employee_id}/profile")
def get_employee_profile(
    employee_id: int,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    emp = get_tenant_row(db, Employee, company_id, employee_id, "Employee")
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        if not own or own.id != emp.id:
            raise HTTPException(status_code=403, detail="Employees can only view their own profile")

    skills = db.query(EmployeeSkill).filter(EmployeeSkill.company_id == company_id, EmployeeSkill.employee_id == emp.id).all()
    resumes = db.query(EmployeeResume).filter(EmployeeResume.company_id == company_id, EmployeeResume.employee_id == emp.id).order_by(EmployeeResume.created_at.desc()).all()
    metrics = db.query(PerformanceMetric).filter(PerformanceMetric.company_id == company_id, PerformanceMetric.employee_id == emp.id).order_by(PerformanceMetric.metric_date.desc()).limit(30).all()
    tasks = db.query(DailyTaskRecord).filter(DailyTaskRecord.company_id == company_id, DailyTaskRecord.employee_id == emp.id).order_by(DailyTaskRecord.record_date.desc()).limit(50).all()
    training = db.query(TrainingRecord).filter(TrainingRecord.company_id == company_id, TrainingRecord.employee_id == emp.id).order_by(TrainingRecord.created_at.desc()).all()
    reviews = db.query(HrReview).filter(HrReview.company_id == company_id, HrReview.employee_id == emp.id).order_by(HrReview.created_at.desc()).all()

    eval_7d = evaluate_employee_period(db, company_id, emp.id, period_type="7d", persist=False)
    eval_30d = evaluate_employee_period(db, company_id, emp.id, period_type="30d", persist=False)
    compat = compute_skills_compatibility(db, company_id, emp.id)

    # Restrict sensitive personal diversity fields from project_manager view
    emp_data = EmployeeOut.model_validate(emp).model_dump()
    if user.role == "project_manager":
        emp_data["gender"] = None
        emp_data["age_group"] = None

    return {
        "employee": emp_data,
        "skills": [{"id": s.id, "skill_name": s.skill_name, "category": s.category, "proficiency": s.proficiency, "source": s.source, "verified_by_hr": s.verified_by_hr} for s in skills],
        "resumes": [{"id": r.id, "file_name": r.file_name, "file_type": r.file_type, "parsed_data": r.parsed_data_json, "hr_verified": r.hr_verified, "created_at": r.created_at} for r in resumes],
        "daily_metrics": [{"metric_date": m.metric_date, "assigned_tasks": m.assigned_tasks, "completed_tasks": m.completed_tasks, "pending_tasks": m.pending_tasks, "completion_rate": m.completion_rate, "complexity_weighted_score": m.complexity_weighted_score, "on_time_rate": m.on_time_rate, "data_source": m.data_source} for m in metrics],
        "evaluations": {
            "7d": {"assessment_label": eval_7d.assessment_label, "avg_weighted_score": eval_7d.avg_weighted_score, "trend_direction": eval_7d.trend_direction, "days_with_data": eval_7d.days_with_data, "is_sufficient_data": eval_7d.is_sufficient_data},
            "30d": {"assessment_label": eval_30d.assessment_label, "avg_weighted_score": eval_30d.avg_weighted_score, "trend_direction": eval_30d.trend_direction, "days_with_data": eval_30d.days_with_data, "is_sufficient_data": eval_30d.is_sufficient_data},
        },
        "skills_compatibility": compat,
        "recent_tasks": [{"id": t.id, "record_date": t.record_date, "task_name": t.task_name, "task_category": t.task_category, "assigned_quantity": t.assigned_quantity, "completed_quantity": t.completed_quantity, "pending_quantity": t.pending_quantity, "task_complexity": t.task_complexity, "status": t.status} for t in tasks],
        "training_history": [{"id": tr.id, "topic": tr.topic, "status": tr.status, "due_date": tr.due_date, "completion_notes": tr.completion_notes} for tr in training],
        "hr_reviews": [{"id": hr.id, "review_status": hr.review_status, "human_decision_notes": hr.human_decision_notes, "employee_explanation": hr.employee_explanation, "created_at": hr.created_at} for hr in reviews],
    }
