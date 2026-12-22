from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.audit import log_audit
from app.core.database import get_db
from app.core.deps import get_current_user, get_employee_for_user, require_roles, resolve_company_id
from app.models.analytics import HrReview
from app.models.workforce import Employee, User
from app.schemas.analytics import HrReviewCreate, HrReviewOut, HrReviewUpdate
from app.services.crud import get_tenant_row

router = APIRouter(prefix="/api/hr", tags=["hr"])


@router.get("/reviews", response_model=list[HrReviewOut])
def list_reviews(
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(HrReview).filter(HrReview.company_id == company_id)
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        q = q.filter(HrReview.employee_id == (own.id if own else -1))
    return q.order_by(HrReview.created_at.desc()).all()


@router.post("/reviews", response_model=HrReviewOut, status_code=201)
def create_review(
    payload: HrReviewCreate,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    get_tenant_row(db, Employee, company_id, payload.employee_id, "Employee")
    row = HrReview(company_id=company_id, reviewer_id=user.id, **payload.model_dump())
    db.add(row)
    log_audit(db, "create_hr_review", "hr_review", None, company_id, user.id, {"employee_id": payload.employee_id})
    db.commit()
    db.refresh(row)
    return row


@router.patch("/reviews/{review_id}", response_model=HrReviewOut)
def update_review(
    review_id: int,
    payload: HrReviewUpdate,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = get_tenant_row(db, HrReview, company_id, review_id, "HrReview")
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        if not own or own.id != row.employee_id:
            raise HTTPException(status_code=403, detail="Cannot update another employee's review")
        if payload.employee_explanation is not None:
            row.employee_explanation = payload.employee_explanation
    elif user.role in ("super_admin", "company_admin", "hr_manager"):
        for k, v in payload.model_dump(exclude_none=True).items():
            setattr(row, k, v)
    else:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    db.commit()
    db.refresh(row)
    return row
