from datetime import date, datetime
from pydantic import BaseModel, Field
from app.schemas.common import OrmModel


class CompanyUpdate(BaseModel):
    name: str | None = None
    industry: str | None = None
    settings_json: dict | None = None
    is_active: bool | None = None


class CompanyOut(OrmModel):
    id: int
    name: str
    slug: str
    industry: str
    settings_json: dict
    is_active: bool
    created_at: datetime


class SubscriptionOut(OrmModel):
    id: int
    company_id: int
    plan_name: str
    max_employees: int
    max_cameras: int
    status: str


class BranchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    location: str = ""
    timezone: str = "UTC"


class BranchOut(OrmModel):
    id: int
    company_id: int
    name: str
    location: str
    timezone: str


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    branch_id: int | None = None
    category: str = "Operations"


class DepartmentOut(OrmModel):
    id: int
    company_id: int
    branch_id: int | None
    name: str
    category: str


class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=1, max_length=64)
    full_name: str = Field(min_length=1, max_length=200)
    email: str = ""
    department_id: int | None = None
    branch_id: int | None = None
    designation: str = "Associate"
    employment_type: str = "Full-Time"
    hire_date: date | None = None
    location: str = ""
    work_mode: str = "Office"
    gender: str | None = None
    age_group: str | None = None
    experience_years: float = 0.0
    user_id: int | None = None


class EmployeeUpdate(BaseModel):
    full_name: str | None = None
    email: str | None = None
    department_id: int | None = None
    branch_id: int | None = None
    designation: str | None = None
    employment_type: str | None = None
    location: str | None = None
    work_mode: str | None = None
    gender: str | None = None
    age_group: str | None = None
    experience_years: float | None = None
    is_active: bool | None = None


class EmployeeOut(OrmModel):
    id: int
    company_id: int
    user_id: int | None
    branch_id: int | None
    department_id: int | None
    employee_code: str
    full_name: str
    email: str
    designation: str
    employment_type: str
    hire_date: date | None
    location: str
    work_mode: str
    gender: str | None
    age_group: str | None
    experience_years: float
    is_active: bool


class ProjectCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    department_id: int | None = None
    description: str = ""
    status: str = "active"
    start_date: date | None = None
    end_date: date | None = None


class ProjectOut(OrmModel):
    id: int
    company_id: int
    department_id: int | None
    code: str
    name: str
    description: str
    status: str
    start_date: date | None
    end_date: date | None


class TaskCreate(BaseModel):
    task_code: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=240)
    project_id: int | None = None
    category: str = "General"
    required_skills_json: list[str] = Field(default_factory=list)
    complexity: str = "medium"
    priority: str = "medium"
    estimated_hours: float = 1.0
    deadline: date | None = None


class TaskOut(OrmModel):
    id: int
    company_id: int
    project_id: int | None
    task_code: str
    title: str
    category: str
    required_skills_json: list[str]
    complexity: str
    priority: str
    estimated_hours: float
    deadline: date | None


class TaskAssignmentCreate(BaseModel):
    task_id: int
    employee_id: int
    assigned_date: date
    deadline: date | None = None
    assigned_quantity: float = 1.0
    dependencies_count: int = 0
    available_resources_score: float = 1.0


class TaskAssignmentOut(OrmModel):
    id: int
    company_id: int
    task_id: int
    employee_id: int
    assigned_date: date
    deadline: date | None
    assigned_quantity: float
    dependencies_count: int
    available_resources_score: float
    status: str
