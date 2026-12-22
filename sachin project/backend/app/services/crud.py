from typing import Any, TypeVar
from fastapi import HTTPException
from sqlalchemy.orm import Session

ModelT = TypeVar("ModelT")


def list_tenant_rows(
    db: Session,
    model: type[ModelT],
    company_id: int,
    filters: list[Any] | None = None,
    order_by: Any = None,
    skip: int = 0,
    limit: int = 100,
) -> tuple[list[ModelT], int]:
    q = db.query(model).filter(model.company_id == company_id)
    for f in filters or []:
        q = q.filter(f)
    total = q.count()
    if order_by is not None:
        q = q.order_by(order_by)
    return q.offset(skip).limit(limit).all(), total


def get_tenant_row(db: Session, model: type[ModelT], company_id: int, row_id: int, label: str = "Record") -> ModelT:
    row = db.query(model).filter(model.company_id == company_id, model.id == row_id).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return row


def create_tenant_row(db: Session, model: type[ModelT], company_id: int, data: dict) -> ModelT:
    row = model(company_id=company_id, **data)
    db.add(row)
    db.flush()
    return row


def update_tenant_row(
    db: Session, model: type[ModelT], company_id: int, row_id: int, data: dict, label: str = "Record"
) -> ModelT:
    row = get_tenant_row(db, model, company_id, row_id, label)
    for key, val in data.items():
        if val is not None:
            setattr(row, key, val)
    db.flush()
    return row
