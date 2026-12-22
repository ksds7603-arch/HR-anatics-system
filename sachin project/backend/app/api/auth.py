from datetime import datetime, timezone
import re
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.core.audit import log_audit
from app.core.database import get_db
from app.core.deps import get_current_user, require_roles, resolve_company_id
from app.core.security import ROLES, create_access_token, hash_password, verify_password
from app.models.tenant import AuditLog, Company, Subscription
from app.models.workforce import User
from app.schemas.auth import (
    CreateUserRequest,
    LoginRequest,
    RegisterCompanyRequest,
    TokenOut,
    UserOut,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "company"
    return base[:80]


@router.post("/register-company", response_model=TokenOut, status_code=201)
def register_company(payload: RegisterCompanyRequest, request: Request, db: Session = Depends(get_db)):
    email_clean = payload.admin_email.strip().lower()
    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    slug = _slugify(payload.company_name)
    if db.query(Company).filter(Company.slug == slug).first():
        slug = f"{slug}-{int(datetime.now(timezone.utc).timestamp())}"

    company = Company(name=payload.company_name.strip(), slug=slug, industry=payload.industry.strip())
    db.add(company)
    db.flush()

    db.add(Subscription(company_id=company.id, plan_name="enterprise", status="active"))
    user = User(
        company_id=company.id,
        email=email_clean,
        password_hash=hash_password(payload.password),
        full_name=payload.admin_name.strip(),
        role="company_admin",
    )
    db.add(user)
    db.flush()

    log_audit(
        db,
        action="register_company",
        resource_type="company",
        resource_id=company.id,
        company_id=company.id,
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    token = create_access_token(user.id, user.role, user.company_id)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    user.last_login_at = datetime.now(timezone.utc)
    log_audit(
        db,
        action="login",
        resource_type="user",
        resource_id=user.id,
        company_id=user.company_id,
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return TokenOut(access_token=create_access_token(user.id, user.role, user.company_id), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/change-password")
def change_password(
    current_password: str,
    new_password: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if len(new_password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    user.password_hash = hash_password(new_password)
    log_audit(db, "change_password", "user", user.id, user.company_id, user.id)
    db.commit()
    return {"status": "password_updated"}


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    payload: CreateUserRequest,
    user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    if payload.role not in ROLES:
        raise HTTPException(status_code=400, detail="Invalid role")
    if payload.role == "super_admin" and user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only super_admin can create super_admin users")
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already exists")

    target_company_id = payload.company_id if user.role == "super_admin" else user.company_id
    if payload.role != "super_admin" and target_company_id is None:
        raise HTTPException(status_code=400, detail="company_id required")

    new_user = User(
        company_id=None if payload.role == "super_admin" else target_company_id,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(new_user)
    log_audit(db, "create_user", "user", None, target_company_id, user.id, {"role": payload.role})
    db.commit()
    db.refresh(new_user)
    return new_user


@router.get("/users", response_model=list[UserOut])
def list_users(
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin", "hr_manager")),
    db: Session = Depends(get_db),
):
    return db.query(User).filter(User.company_id == company_id).order_by(User.id.asc()).all()


@router.get("/audit-logs")
def list_audit_logs(
    company_id: int = Depends(resolve_company_id),
    _user: User = Depends(require_roles("super_admin", "company_admin")),
    limit: int = 100,
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.company_id == company_id)
        .order_by(AuditLog.created_at.desc())
        .limit(min(limit, 250))
        .all()
    )
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "details": r.details_json,
            "ip_address": r.ip_address,
            "created_at": r.created_at,
        }
        for r in rows
    ]
