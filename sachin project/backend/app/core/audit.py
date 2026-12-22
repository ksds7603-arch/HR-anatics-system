from sqlalchemy.orm import Session
from app.models.tenant import AuditLog


def log_audit(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: str | int | None = None,
    company_id: int | None = None,
    user_id: int | None = None,
    details: dict | None = None,
    ip_address: str | None = None,
) -> None:
    db.add(
        AuditLog(
            company_id=company_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            details_json=details or {},
            ip_address=ip_address,
        )
    )
