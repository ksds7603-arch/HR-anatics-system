from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user, get_employee_for_user, require_roles, resolve_company_id
from app.models.analytics import AiRecommendation, PerformanceMetric, TrainingRecord
from app.models.camera import Camera
from app.models.tenant import Company, Department
from app.models.work import CsvImport, DailyTaskRecord
from app.models.workforce import Employee, User
from app.services.ai_engine import analyze_task_complexity
from app.services.jobs import JOB_STATUS, enqueue_analysis_job
from app.services.seed_demo import seed_company_demo_data

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.post("/run")
def run_analysis(
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
):
    return enqueue_analysis_job(company_id)


@router.post("/seed-demo")
def seed_demo(
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    if get_settings().environment == "production":
        raise HTTPException(status_code=403, detail="Demo seeding disabled in production")
    return seed_company_demo_data(db, company_id, user.id)


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str, company_id: int = Depends(resolve_company_id)):
    job = JOB_STATUS.get(job_id)
    if not job or job.get("company_id") != company_id:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/task-complexity")
def task_complexity(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    return analyze_task_complexity(db, company_id)


@router.get("/dashboard")
def get_dashboard(
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_companies = db.query(Company).count() if user.role == "super_admin" else 1
    emp_q = db.query(Employee).filter(Employee.company_id == company_id)
    task_q = db.query(DailyTaskRecord).filter(DailyTaskRecord.company_id == company_id)
    metric_q = db.query(PerformanceMetric).filter(PerformanceMetric.company_id == company_id)
    rec_q = db.query(AiRecommendation).filter(AiRecommendation.company_id == company_id)
    train_q = db.query(TrainingRecord).filter(TrainingRecord.company_id == company_id)

    if user.role == "employee":
        own = get_employee_for_user(db, user)
        emp_id = own.id if own else -1
        emp_q = emp_q.filter(Employee.id == emp_id)
        task_q = task_q.filter(DailyTaskRecord.employee_id == emp_id)
        metric_q = metric_q.filter(PerformanceMetric.employee_id == emp_id)
        rec_q = rec_q.filter(AiRecommendation.employee_id == emp_id)
        train_q = train_q.filter(TrainingRecord.employee_id == emp_id)

    total_employees = emp_q.count()
    active_employees = emp_q.filter(Employee.is_active.is_(True)).count()
    total_departments = db.query(Department).filter(Department.company_id == company_id).count()

    task_totals = task_q.with_entities(
        func.coalesce(func.sum(DailyTaskRecord.assigned_quantity), 0.0),
        func.coalesce(func.sum(DailyTaskRecord.completed_quantity), 0.0),
        func.coalesce(func.sum(DailyTaskRecord.pending_quantity), 0.0),
    ).first()
    assigned_tasks, completed_tasks, pending_tasks = [round(float(x), 2) for x in task_totals]
    avg_completion = round((completed_tasks / assigned_tasks) * 100, 2) if assigned_tasks > 0 else 0.0

    cameras = db.query(Camera).filter(Camera.company_id == company_id).all()
    cam_online = sum(1 for c in cameras if c.status == "online")
    last_import = (
        db.query(CsvImport).filter(CsvImport.company_id == company_id).order_by(CsvImport.created_at.desc()).first()
    )

    employees_requiring_review = (
        rec_q.filter(
            AiRecommendation.recommendation_type == "hr_review",
            AiRecommendation.hr_verification_status == "pending_review",
        )
        .with_entities(AiRecommendation.employee_id)
        .distinct()
        .count()
    )
    training_recs = rec_q.filter(AiRecommendation.recommendation_type == "training_required").count()

    # Daily trend series from real metrics
    trend_rows = (
        metric_q.with_entities(
            PerformanceMetric.metric_date,
            func.avg(PerformanceMetric.completion_rate),
            func.avg(PerformanceMetric.complexity_weighted_score),
        )
        .group_by(PerformanceMetric.metric_date)
        .order_by(PerformanceMetric.metric_date.asc())
        .limit(30)
        .all()
    )

    return {
        "kpis": {
            "total_companies": total_companies,
            "total_employees": total_employees,
            "active_employees": active_employees,
            "total_departments": total_departments,
            "assigned_tasks": assigned_tasks,
            "completed_tasks": completed_tasks,
            "pending_tasks": pending_tasks,
            "average_task_completion": avg_completion,
            "camera_status": {"total": len(cameras), "online": cam_online},
            "csv_import_status": {
                "last_file": last_import.file_name if last_import else None,
                "status": last_import.status if last_import else "no_imports",
                "imported_rows": last_import.imported_rows if last_import else 0,
            },
            "employees_requiring_review": employees_requiring_review,
            "training_recommendations": training_recs,
            "active_trainings": train_q.filter(TrainingRecord.status != "completed").count(),
        },
        "performance_trend": [
            {
                "date": r[0].isoformat(),
                "completion_rate": round(float(r[1]), 2),
                "weighted_score": round(float(r[2]), 2),
            }
            for r in trend_rows
        ],
    }
