from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, resolve_company_id
from app.models.work import Task, TaskAssignment
from app.models.workforce import User
from app.schemas.org import TaskAssignmentCreate, TaskAssignmentOut, TaskCreate, TaskOut
from app.services.crud import create_tenant_row, list_tenant_rows

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def list_tasks(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows, _ = list_tenant_rows(db, Task, company_id, order_by=Task.id.asc())
    return rows


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "project_manager")),
    db: Session = Depends(get_db),
):
    row = create_tenant_row(db, Task, company_id, payload.model_dump())
    db.commit()
    db.refresh(row)
    return row


@router.get("/assignments", response_model=list[TaskAssignmentOut])
def list_assignments(company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    rows, _ = list_tenant_rows(db, TaskAssignment, company_id, order_by=TaskAssignment.assigned_date.desc())
    return rows


@router.post("/assignments", response_model=TaskAssignmentOut, status_code=201)
def create_assignment(
    payload: TaskAssignmentCreate,
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "project_manager")),
    db: Session = Depends(get_db),
):
    row = create_tenant_row(db, TaskAssignment, company_id, payload.model_dump())
    db.commit()
    db.refresh(row)
    return row
