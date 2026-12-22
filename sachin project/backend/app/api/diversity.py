from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, resolve_company_id
from app.models.analytics import DiversityAggregate
from app.models.workforce import User
from app.services.ai_engine import compute_diversity_analytics

router = APIRouter(prefix="/api/diversity", tags=["diversity"])


@router.get("")
def get_diversity_dashboard(
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    data = compute_diversity_analytics(db, company_id, persist=True)
    db.commit()
    return data


@router.get("/snapshots")
def list_diversity_snapshots(
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(DiversityAggregate)
        .filter(DiversityAggregate.company_id == company_id)
        .order_by(DiversityAggregate.snapshot_date.desc())
        .limit(300)
        .all()
    )
    return [
        {
            "snapshot_date": r.snapshot_date,
            "dimension": r.dimension,
            "bucket": r.bucket,
            "employee_count": r.employee_count,
            "share_percent": r.share_percent,
            "suppressed_for_privacy": r.suppressed_for_privacy,
        }
        for r in rows
    ]
