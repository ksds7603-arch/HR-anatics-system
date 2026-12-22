from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, get_employee_for_user, require_roles, resolve_company_id
from app.models.analytics import TrainingRecord
from app.models.workforce import Employee, User
from app.schemas.analytics import TrainingCreate, TrainingOut, TrainingUpdate
from app.services.crud import get_tenant_row

router = APIRouter(prefix="/api/training", tags=["training"])


@router.get("", response_model=list[TrainingOut])
def list_training(
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(TrainingRecord).filter(TrainingRecord.company_id == company_id)
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        q = q.filter(TrainingRecord.employee_id == (own.id if own else -1))
    return q.order_by(TrainingRecord.created_at.desc()).all()


@router.post("", response_model=TrainingOut, status_code=201)
def create_training(
    payload: TrainingCreate,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    get_tenant_row(db, Employee, company_id, payload.employee_id, "Employee")
    row = TrainingRecord(company_id=company_id, assigned_by=user.id, **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch("/{training_id}", response_model=TrainingOut)
def update_training(
    training_id: int,
    payload: TrainingUpdate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager", "employee")),
    db: Session = Depends(get_db),
):
    row = get_tenant_row(db, TrainingRecord, company_id, training_id, "TrainingRecord")
    row.status = payload.status
    if payload.completion_notes:
        row.completion_notes = payload.completion_notes
    db.commit()
    db.refresh(row)
    return row
