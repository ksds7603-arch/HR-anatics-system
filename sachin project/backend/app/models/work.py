from datetime import date
from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.base import TenantMixin, TimestampMixin


class Project(TimestampMixin, TenantMixin, Base):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("company_id", "code", name="uq_project_company_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(40), default="active")
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class Task(TimestampMixin, TenantMixin, Base):
    __tablename__ = "tasks"
    __table_args__ = (UniqueConstraint("company_id", "task_code", name="uq_task_company_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    task_code: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    category: Mapped[str] = mapped_column(String(100), default="General")
    required_skills_json: Mapped[list] = mapped_column(JSON, default=list)
    complexity: Mapped[str] = mapped_column(String(40), default="medium")
    priority: Mapped[str] = mapped_column(String(40), default="medium")
    estimated_hours: Mapped[float] = mapped_column(Float, default=1.0)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)


class TaskAssignment(TimestampMixin, TenantMixin, Base):
    __tablename__ = "task_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True, nullable=False)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)
    assigned_date: Mapped[date] = mapped_column(Date, nullable=False)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    assigned_quantity: Mapped[float] = mapped_column(Float, default=1.0)
    dependencies_count: Mapped[int] = mapped_column(Integer, default=0)
    available_resources_score: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(40), default="assigned")


class CsvImport(TimestampMixin, TenantMixin, Base):
    __tablename__ = "csv_imports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), default="")
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    imported_rows: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, default=0)
    column_mapping_json: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(40), default="completed")


class CsvImportError(TenantMixin, Base):
    __tablename__ = "csv_import_errors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    csv_import_id: Mapped[int] = mapped_column(ForeignKey("csv_imports.id", ondelete="CASCADE"), index=True, nullable=False)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    field_name: Mapped[str] = mapped_column(String(120), default="")
    error_message: Mapped[str] = mapped_column(String(500), nullable=False)
    raw_row_json: Mapped[dict] = mapped_column(JSON, default=dict)


class DailyTaskRecord(TimestampMixin, TenantMixin, Base):
    __tablename__ = "daily_task_records"
    __table_args__ = (UniqueConstraint("company_id", "row_fingerprint", name="uq_daily_record_fingerprint"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
    csv_import_id: Mapped[int | None] = mapped_column(ForeignKey("csv_imports.id", ondelete="SET NULL"), nullable=True)
    record_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    task_name: Mapped[str] = mapped_column(String(240), nullable=False)
    task_category: Mapped[str] = mapped_column(String(100), default="General")
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    assigned_quantity: Mapped[float] = mapped_column(Float, default=0.0)
    completed_quantity: Mapped[float] = mapped_column(Float, default=0.0)
    partial_quantity: Mapped[float] = mapped_column(Float, default=0.0)
    pending_quantity: Mapped[float] = mapped_column(Float, default=0.0)
    task_complexity: Mapped[str] = mapped_column(String(40), default="medium")
    priority: Mapped[str] = mapped_column(String(40), default="medium")
    estimated_hours: Mapped[float] = mapped_column(Float, default=0.0)
    actual_hours: Mapped[float] = mapped_column(Float, default=0.0)
    on_leave: Mapped[bool] = mapped_column(Boolean, default=False)
    dependencies_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    resource_constrained: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(40), default="completed")
    row_fingerprint: Mapped[str] = mapped_column(String(128), nullable=False)
