from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, resolve_company_id
from app.models.tenant import Department
from app.models.workforce import User
from app.schemas.org import DepartmentCreate, DepartmentOut
from app.services.crud import create_tenant_row, list_tenant_rows

router = APIRouter(prefix="/api/departments", tags=["departments"])


@router.get("", response_model=list[DepartmentOut])
def list_departments(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows, _ = list_tenant_rows(db, Department, company_id, order_by=Department.name.asc())
    return rows


@router.post("", response_model=DepartmentOut, status_code=201)
def create_department(
    payload: DepartmentCreate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    row = create_tenant_row(db, Department, company_id, payload.model_dump())
    db.commit()
    db.refresh(row)
    return row
