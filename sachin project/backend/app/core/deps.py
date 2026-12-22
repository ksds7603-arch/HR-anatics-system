from fastapi import Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.workforce import Employee, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authentication token")
    try:
        payload = decode_access_token(creds.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive or missing user")
    return user


def require_roles(*allowed_roles: str):
    def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user

    return _checker


def resolve_company_id(
    user: User = Depends(get_current_user),
    company_id: int | None = Query(default=None),
) -> int:
    if user.role == "super_admin":
        if company_id is None:
            raise HTTPException(status_code=400, detail="company_id query parameter required for super_admin")
        return company_id
    if company_id is not None and company_id != user.company_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-tenant access denied")
    if user.company_id is None:
        raise HTTPException(status_code=403, detail="User is not bound to a company")
    return user.company_id


def get_employee_for_user(db: Session, user: User) -> Employee | None:
    if user.company_id is None:
        return None
    emp = db.query(Employee).filter(Employee.company_id == user.company_id, Employee.user_id == user.id).first()
    if not emp:
        emp = db.query(Employee).filter(Employee.company_id == user.company_id, Employee.email == user.email).first()
    return emp
