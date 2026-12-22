from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, get_employee_for_user, require_roles, resolve_company_id
from app.models.workforce import Employee, EmployeeResume, EmployeeSkill, User
from app.schemas.resume import ResumeOut, ResumeSkillsPatch, SkillOut
from app.services.ai_engine import compute_skills_compatibility
from app.services.crud import get_tenant_row
from app.services.resume_parser import save_and_parse_resume

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("/upload/{employee_id}", response_model=ResumeOut, status_code=201)
async def upload_resume(
    employee_id: int,
    file: UploadFile = File(...),
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    get_tenant_row(db, Employee, company_id, employee_id, "Employee")
    data = await file.read()
    try:
        resume = save_and_parse_resume(db, company_id, employee_id, user.id, file.filename or "resume.pdf", data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    db.commit()
    db.refresh(resume)
    return resume


@router.get("/employee/{employee_id}", response_model=list[ResumeOut])
def get_employee_resumes(
    employee_id: int,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        if not own or own.id != employee_id:
            raise HTTPException(status_code=403, detail="Access restricted to own resumes")
    return (
        db.query(EmployeeResume)
        .filter(EmployeeResume.company_id == company_id, EmployeeResume.employee_id == employee_id)
        .order_by(EmployeeResume.created_at.desc())
        .all()
    )


@router.get("/employee/{employee_id}/skills", response_model=list[SkillOut])
def get_employee_skills(employee_id: int, company_id: int = Depends(resolve_company_id), db: Session = Depends(get_db)):
    return (
        db.query(EmployeeSkill)
        .filter(EmployeeSkill.company_id == company_id, EmployeeSkill.employee_id == employee_id)
        .order_by(EmployeeSkill.skill_name.asc())
        .all()
    )


@router.put("/employee/{employee_id}/skills", response_model=list[SkillOut])
def update_employee_skills(
    employee_id: int,
    payload: ResumeSkillsPatch,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_tenant_row(db, Employee, company_id, employee_id, "Employee")
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        if not own or own.id != employee_id:
            raise HTTPException(status_code=403, detail="Cannot edit another employee's skills")
    elif user.role not in ("super_admin", "company_admin", "hr_manager"):
        raise HTTPException(status_code=403, detail="Insufficient permissions to edit skills")

    db.query(EmployeeSkill).filter(
        EmployeeSkill.company_id == company_id, EmployeeSkill.employee_id == employee_id
    ).delete()
    can_verify = user.role in ("super_admin", "company_admin", "hr_manager")
    for s in payload.skills:
        db.add(
            EmployeeSkill(
                company_id=company_id,
                employee_id=employee_id,
                skill_name=s.skill_name.strip(),
                category=s.category,
                proficiency=s.proficiency,
                source="hr_corrected" if can_verify else "employee_corrected",
                verified_by_hr=s.verified_by_hr and can_verify,
            )
        )
    if payload.hr_verified and can_verify:
        db.query(EmployeeResume).filter(
            EmployeeResume.company_id == company_id, EmployeeResume.employee_id == employee_id
        ).update({"hr_verified": True})
    db.commit()
    return (
        db.query(EmployeeSkill)
        .filter(EmployeeSkill.company_id == company_id, EmployeeSkill.employee_id == employee_id)
        .all()
    )


@router.get("/employee/{employee_id}/compatibility")
def skills_compatibility(
    employee_id: int,
    company_id: int = Depends(resolve_company_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_tenant_row(db, Employee, company_id, employee_id, "Employee")
    if user.role == "employee":
        own = get_employee_for_user(db, user)
        if not own or own.id != employee_id:
            raise HTTPException(status_code=403, detail="Access restricted to own compatibility report")
    return compute_skills_compatibility(db, company_id, employee_id)
