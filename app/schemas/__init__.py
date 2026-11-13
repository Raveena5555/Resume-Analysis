from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SignupIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    file_name: str
    status: str
    error: str | None = None
    created_at: datetime


class ResumeStatusOut(ResumeOut):
    candidate_id: int | None = None


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    current_company: str | None = None
    current_title: str | None = None
    total_exp_years: float | None = None
    summary: str | None = None
    skills: list[str] = []
    experiences: list = []
    projects: list = []
    education: list = []
    suggested_role: str | None = None
    role_requirements: dict = {}
    created_at: datetime


class JobIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=30)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    must_have: list[str]
    nice_to_have: list[str]
    min_exp: float
    created_at: datetime


class MatchOut(BaseModel):
    candidate_id: int
    candidate_name: str | None
    current_title: str | None
    current_company: str | None
    email: str | None
    final_score: float
    semantic_score: float
    skill_score: float
    exp_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: str | None


class ExtractedResume(BaseModel):
    """Normalised output of the extraction step (rules and/or LLM)."""
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    current_company: str | None = None
    current_title: str | None = None
    total_exp_years: float | None = None
    summary: str | None = None
    skills: list[str] = []
    experiences: list[dict] = []
    projects: list[dict] = []
    education: list[str] = []
