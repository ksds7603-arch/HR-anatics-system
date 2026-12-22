from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, resolve_company_id
from app.models.work import Project
from app.models.workforce import User
from app.schemas.org import ProjectCreate, ProjectOut
from app.services.crud import create_tenant_row, list_tenant_rows

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[ProjectOut])
def list_projects(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows, _ = list_tenant_rows(db, Project, company_id, order_by=Project.id.asc())
    return rows


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    payload: ProjectCreate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "project_manager")),
    db: Session = Depends(get_db),
):
    proj = create_tenant_row(db, Project, company_id, payload.model_dump())
    db.commit()
    db.refresh(proj)
    return proj
