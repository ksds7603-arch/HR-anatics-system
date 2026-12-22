from pydantic import BaseModel, Field
from app.schemas.common import OrmModel


class RegisterCompanyRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    industry: str = "General"
    admin_name: str = Field(min_length=2, max_length=200)
    admin_email: str = Field(min_length=4, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class CreateUserRequest(BaseModel):
    email: str
    full_name: str
    password: str = Field(min_length=8, max_length=128)
    role: str = "employee"
    company_id: int | None = None


class UserOut(OrmModel):
    id: int
    company_id: int | None
    email: str
    full_name: str
    role: str
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
