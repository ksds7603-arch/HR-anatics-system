from datetime import date, datetime
from pydantic import BaseModel, Field
from app.schemas.common import OrmModel


class PerformanceMetricOut(OrmModel):
    id: int
    employee_id: int
    metric_date: date
    assigned_tasks: float
    completed_tasks: float
    partial_tasks: float
    pending_tasks: float
    completion_rate: float
    on_time_rate: float
    complexity_weighted_score: float
    workload_index: float
    camera_supporting_ratio: float | None
    data_source: str


class EvaluationOut(OrmModel):
    id: int
    employee_id: int
    period_type: str
    start_date: date
    end_date: date
    days_with_data: int
    is_sufficient_data: bool
    assessment_label: str
    avg_completion_rate: float
    avg_weighted_score: float
    on_time_rate: float
    trend_direction: str
    trend_slope: float
    methodology_notes: str


class RecommendationOut(OrmModel):
    id: int
    company_id: int
    employee_id: int
    recommendation_type: str
    evaluation_period: str
    data_sources_json: list
    performance_summary: str
    identified_concern: str
    supporting_evidence_json: list
    possible_explanations_json: list
    confidence_level: float
    recommended_action: str
    hr_verification_status: str
    reviewed_by: int | None
    created_at: datetime


class RecommendationVerifyIn(BaseModel):
    hr_verification_status: str = Field(pattern="^(approved|dismissed|needs_follow_up|pending_review)$")
    notes: str = ""


class TrainingCreate(BaseModel):
    employee_id: int
    recommendation_id: int | None = None
    topic: str = Field(min_length=2, max_length=240)
    target_skills_json: list[str] = Field(default_factory=list)
    due_date: date | None = None


class TrainingUpdate(BaseModel):
    status: str = Field(pattern="^(assigned|in_progress|completed|cancelled)$")
    completion_notes: str = ""


class TrainingOut(OrmModel):
    id: int
    company_id: int
    employee_id: int
    recommendation_id: int | None
    topic: str
    target_skills_json: list
    assigned_by: int | None
    due_date: date | None
    status: str
    completion_notes: str
    created_at: datetime


class HrReviewCreate(BaseModel):
    employee_id: int
    recommendation_id: int | None = None
    review_status: str = "open"
    human_decision_notes: str = ""
    employee_explanation: str = ""


class HrReviewUpdate(BaseModel):
    review_status: str | None = None
    human_decision_notes: str | None = None
    employee_explanation: str | None = None


class HrReviewOut(OrmModel):
    id: int
    company_id: int
    employee_id: int
    recommendation_id: int | None
    reviewer_id: int | None
    review_status: str
    human_decision_notes: str
    employee_explanation: str
    created_at: datetime
    updated_at: datetime
