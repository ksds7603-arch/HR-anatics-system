from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.audit import log_audit
from app.core.database import get_db
from app.core.deps import get_current_user, get_employee_for_user, require_roles, resolve_company_id
from app.models.analytics import AiRecommendation
from app.models.workforce import User
from app.schemas.analytics import RecommendationOut, RecommendationVerifyIn
from app.services.ai_engine import generate_recommendations
from app.services.crud import get_tenant_row

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.get("", response_model=list[RecommendationOut])
def list_recommendations(
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    recommendation_type: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(AiRecommendation).filter(AiRecommendation.company_id == company_id)
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        q = q.filter(AiRecommendation.employee_id == (own.id if own else -1))
    if recommendation_type:
        q = q.filter(AiRecommendation.recommendation_type == recommendation_type)
    return q.order_by(AiRecommendation.created_at.desc()).limit(200).all()


@router.post("/generate", response_model=list[RecommendationOut])
def run_recommendation_engine(
    employee_id: int | None = None,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    created = generate_recommendations(db, company_id, employee_id=employee_id)
    log_audit(db, "generate_recommendations", "ai_recommendation", None, company_id, user.id, {"count": len(created)})
    db.commit()
    for c in created:
        db.refresh(c)
    return created


@router.patch("/{recommendation_id}/verify", response_model=RecommendationOut)
def verify_recommendation(
    recommendation_id: int,
    payload: RecommendationVerifyIn,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    rec = get_tenant_row(db, AiRecommendation, company_id, recommendation_id, "Recommendation")
    rec.hr_verification_status = payload.hr_verification_status
    rec.reviewed_by = user.id
    log_audit(db, "verify_recommendation", "ai_recommendation", rec.id, company_id, user.id, {"status": payload.hr_verification_status, "notes": payload.notes})
    db.commit()
    db.refresh(rec)
    return rec
