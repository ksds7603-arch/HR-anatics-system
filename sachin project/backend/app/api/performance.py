from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, get_employee_for_user, resolve_company_id
from app.models.analytics import PerformanceMetric
from app.models.tenant import Department
from app.models.workforce import Employee, User
from app.schemas.analytics import EvaluationOut, PerformanceMetricOut
from app.services.ai_engine import evaluate_employee_period
from app.services.crud import get_tenant_row

router = APIRouter(prefix="/api/performance", tags=["performance"])


@router.get("/daily", response_model=list[PerformanceMetricOut])
def list_daily_performance(
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    employee_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(PerformanceMetric).filter(PerformanceMetric.company_id == company_id)
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        q = q.filter(PerformanceMetric.employee_id == (own.id if own else -1))
    elif employee_id is not None:
        q = q.filter(PerformanceMetric.employee_id == employee_id)
    if start_date:
        q = q.filter(PerformanceMetric.metric_date >= start_date)
    if end_date:
        q = q.filter(PerformanceMetric.metric_date <= end_date)
    return q.order_by(PerformanceMetric.metric_date.desc()).limit(300).all()


@router.get("/employee/{employee_id}/evaluation", response_model=EvaluationOut)
def get_employee_evaluation(
    employee_id: int,
    period_type: str = Query(default="30d", pattern="^(daily|7d|10d|30d|custom)$"),
    start_date: date | None = None,
    end_date: date | None = None,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_tenant_row(db, Employee, company_id, employee_id, "Employee")
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        if not own or own.id != employee_id:
            raise HTTPException(status_code=403, detail="Employees can only evaluate their own performance")
    ev = evaluate_employee_period(db, company_id, employee_id, period_type, start_date, end_date, persist=True)
    db.commit()
    db.refresh(ev)
    return ev


@router.get("/department-comparison")
def department_comparison(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows = (
        db.query(
            Department.name,
            func.count(func.distinct(Employee.id)),
            func.avg(PerformanceMetric.completion_rate),
            func.avg(PerformanceMetric.complexity_weighted_score),
            func.avg(PerformanceMetric.on_time_rate),
        )
        .join(Employee, Employee.department_id == Department.id)
        .join(PerformanceMetric, PerformanceMetric.employee_id == Employee.id)
        .filter(Department.company_id == company_id)
        .group_by(Department.name)
        .all()
    )
    return [
        {
            "department": r[0],
            "evaluated_employees": int(r[1]),
            "avg_completion_rate": round(float(r[2] or 0), 2),
            "avg_weighted_score": round(float(r[3] or 0), 2),
            "avg_on_time_rate": round(float(r[4] or 0), 2),
        }
        for r in rows
    ]
