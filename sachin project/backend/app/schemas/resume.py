from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.common import OrmModel


class SkillIn(BaseModel):
    skill_name: str = Field(min_length=1, max_length=120)
    category: str = "Technical"
    proficiency: str = "Intermediate"
    verified_by_hr: bool = False


class SkillOut(OrmModel):
    id: int
    employee_id: int
    skill_name: str
    category: str
    proficiency: str
    source: str
    verified_by_hr: bool


class ResumeOut(OrmModel):
    id: int
    company_id: int
    employee_id: int
    file_name: str
    file_type: str
    parsed_data_json: dict
    hr_verified: bool
    created_at: datetime


class ResumeSkillsPatch(BaseModel):
    skills: list[SkillIn]
    hr_verified: bool = False
