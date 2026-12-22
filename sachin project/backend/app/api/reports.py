from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, resolve_company_id
from app.models.analytics import AiRecommendation, HrReview, PerformanceMetric, TrainingRecord
from app.models.tenant import Department
from app.models.workforce import Employee, User
from app.services.ai_engine import compute_diversity_analytics, compute_skills_compatibility
from app.services.reports import build_report_bytes

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/export")
def export_report(
    report_type: str = Query(
        default="daily",
        pattern="^(daily|weekly|monthly|department|skills_compatibility|training|diversity|hr_review)$",
    ),
    fmt: str = Query(default="csv", pattern="^(csv|xlsx|pdf)$"),
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager", "project_manager")),
    db: Session = Depends(get_db),
):
    today = date.today()
    emps = {e.id: e for e in db.query(Employee).filter(Employee.company_id == company_id).all()}
    depts = {d.id: d.name for d in db.query(Department).filter(Department.company_id == company_id).all()}
    rows: list[dict] = []
    period_label = today.isoformat()
    methodology = "Database-backed verified records."

    if report_type in ("daily", "weekly", "monthly"):
        days = {"daily": 1, "weekly": 7, "monthly": 30}[report_type]
        start = today - timedelta(days=days)
        period_label = f"{start.isoformat()} to {today.isoformat()}"
        methodology = "Complexity & priority weighted completion + deadline adherence + effort efficiency + blocker mitigation."
        metrics = (
            db.query(PerformanceMetric)
            .filter(PerformanceMetric.company_id == company_id, PerformanceMetric.metric_date >= start)
            .order_by(PerformanceMetric.metric_date.desc())
            .all()
        )
        for m in metrics:
            emp = emps.get(m.employee_id)
            rows.append(
                {
                    "employee_code": emp.employee_code if emp else m.employee_id,
                    "employee_name": emp.full_name if emp else "",
                    "date": m.metric_date.isoformat(),
                    "assigned": m.assigned_tasks,
                    "completed": m.completed_tasks,
                    "completion_rate": m.completion_rate,
                    "weighted_score": m.complexity_weighted_score,
                    "on_time_rate": m.on_time_rate,
                    "source": m.data_source,
                }
            )
    elif report_type == "department":
        period_label = "All recorded metrics"
        methodology = "Department-level aggregation of employee complexity-weighted performance metrics."
        metrics = db.query(PerformanceMetric).filter(PerformanceMetric.company_id == company_id).all()
        by_dept: dict[str, list[float]] = {}
        for m in metrics:
            emp = emps.get(m.employee_id)
            dname = depts.get(emp.department_id, "Unassigned") if emp else "Unassigned"
            by_dept.setdefault(dname, []).append(m.complexity_weighted_score)
        for dname, scores in by_dept.items():
            rows.append({"department": dname, "records": len(scores), "avg_weighted_score": round(sum(scores) / len(scores), 2)})
    elif report_type == "skills_compatibility":
        period_label = "Current active skills & task history"
        methodology = "Exact skill overlap + TF-IDF semantic similarity between employee skills and assigned tasks."
        for emp_id, emp in emps.items():
            c = compute_skills_compatibility(db, company_id, emp_id)
            rows.append(
                {
                    "employee_code": emp.employee_code,
                    "employee_name": emp.full_name,
                    "compatibility_score": c["compatibility_score"],
                    "skills_match": ", ".join(c["skills_match"]),
                    "missing_skills": ", ".join(c["missing_skills"]),
                }
            )
    elif report_type == "training":
        period_label = "Active & historical training assignments"
        for tr in db.query(TrainingRecord).filter(TrainingRecord.company_id == company_id).all():
            emp = emps.get(tr.employee_id)
            rows.append(
                {
                    "employee_code": emp.employee_code if emp else tr.employee_id,
                    "topic": tr.topic,
                    "status": tr.status,
                    "due_date": tr.due_date.isoformat() if tr.due_date else "",
                }
            )
    elif report_type == "diversity":
        period_label = f"Snapshot {today.isoformat()}"
        methodology = "Strictly isolated demographic aggregation with k-anonymity minimum group threshold."
        div = compute_diversity_analytics(db, company_id, persist=False)
        for dim, buckets in div["distributions"].items():
            for b in buckets:
                rows.append({"dimension": dim, **b})
    elif report_type == "hr_review":
        period_label = "All HR review & AI recommendation decisions"
        for hr in db.query(HrReview).filter(HrReview.company_id == company_id).all():
            emp = emps.get(hr.employee_id)
            rows.append(
                {
                    "employee_code": emp.employee_code if emp else hr.employee_id,
                    "review_status": hr.review_status,
                    "human_decision_notes": hr.human_decision_notes,
                    "employee_explanation": hr.employee_explanation,
                }
            )

    try:
        content, media_type, ext = build_report_bytes(
            title=f"HR Analytics — {report_type.replace('_', ' ').title()} Report",
            period_label=period_label,
            methodology=methodology,
            rows=rows,
            fmt=fmt,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{report_type}_report.{ext}"'},
    )
