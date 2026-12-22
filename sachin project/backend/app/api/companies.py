from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, require_roles, resolve_company_id
from app.models.tenant import Branch, Company, Subscription
from app.models.workforce import User
from app.schemas.org import BranchCreate, BranchOut, CompanyOut, CompanyUpdate, SubscriptionOut
from app.services.crud import create_tenant_row, list_tenant_rows

router = APIRouter(prefix="/api/companies", tags=["companies"])


@router.get("", response_model=list[CompanyOut])
def list_companies(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "super_admin":
        return db.query(Company).order_by(Company.id.asc()).all()
    if user.company_id is None:
        return []
    return db.query(Company).filter(Company.id == user.company_id).all()


@router.get("/current", response_model=CompanyOut)
def get_current_company(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Company not found")
    return comp


@router.patch("/current", response_model=CompanyOut)
def update_current_company(
    payload: CompanyUpdate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin")),
    db: Session = Depends(get_db),
):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Company not found")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(comp, k, v)
    db.commit()
    db.refresh(comp)
    return comp


@router.get("/subscription", response_model=SubscriptionOut | None)
def get_subscription(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    return db.query(Subscription).filter(Subscription.company_id == company_id).first()


@router.get("/branches", response_model=list[BranchOut])
def list_branches(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows, _ = list_tenant_rows(db, Branch, company_id, order_by=Branch.id.asc())
    return rows


@router.post("/branches", response_model=BranchOut, status_code=201)
def create_branch(
    payload: BranchCreate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin")),
    db: Session = Depends(get_db),
):
    branch = create_tenant_row(db, Branch, company_id, payload.model_dump())
    db.commit()
    db.refresh(branch)
    return branch
