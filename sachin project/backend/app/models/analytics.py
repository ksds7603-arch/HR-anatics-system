from datetime import date
from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.base import TenantMixin, TimestampMixin


class PerformanceMetric(TimestampMixin, TenantMixin, Base):
    __tablename__ = "performance_metrics"
    __table_args__ = (UniqueConstraint("company_id", "employee_id", "metric_date", name="uq_perf_emp_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)
    metric_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    assigned_tasks: Mapped[float] = mapped_column(Float, default=0.0)
    completed_tasks: Mapped[float] = mapped_column(Float, default=0.0)
    partial_tasks: Mapped[float] = mapped_column(Float, default=0.0)
    pending_tasks: Mapped[float] = mapped_column(Float, default=0.0)
    completion_rate: Mapped[float] = mapped_column(Float, default=0.0)
    on_time_rate: Mapped[float] = mapped_column(Float, default=0.0)
    complexity_weighted_score: Mapped[float] = mapped_column(Float, default=0.0)
    workload_index: Mapped[float] = mapped_column(Float, default=1.0)
    camera_supporting_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_source: Mapped[str] = mapped_column(String(40), default="csv")


class PerformanceEvaluation(TimestampMixin, TenantMixin, Base):
    __tablename__ = "performance_evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)
    period_type: Mapped[str] = mapped_column(String(40), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    days_with_data: Mapped[int] = mapped_column(Integer, default=0)
    is_sufficient_data: Mapped[bool] = mapped_column(Boolean, default=False)
    assessment_label: Mapped[str] = mapped_column(String(120), default="Insufficient Data for Reliable Assessment")
    avg_completion_rate: Mapped[float] = mapped_column(Float, default=0.0)
    avg_weighted_score: Mapped[float] = mapped_column(Float, default=0.0)
    on_time_rate: Mapped[float] = mapped_column(Float, default=0.0)
    trend_direction: Mapped[str] = mapped_column(String(40), default="insufficient_data")
    trend_slope: Mapped[float] = mapped_column(Float, default=0.0)
    methodology_notes: Mapped[str] = mapped_column(Text, default="")


class AiRecommendation(TimestampMixin, TenantMixin, Base):
    __tablename__ = "ai_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)
    recommendation_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    evaluation_period: Mapped[str] = mapped_column(String(80), nullable=False)
    data_sources_json: Mapped[list] = mapped_column(JSON, default=list)
    performance_summary: Mapped[str] = mapped_column(Text, nullable=False)
    identified_concern: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence_json: Mapped[list] = mapped_column(JSON, default=list)
    possible_explanations_json: Mapped[list] = mapped_column(JSON, default=list)
    confidence_level: Mapped[float] = mapped_column(Float, default=0.0)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    hr_verification_status: Mapped[str] = mapped_column(String(40), default="pending_review")
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class TrainingRecord(TimestampMixin, TenantMixin, Base):
    __tablename__ = "training_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)
    recommendation_id: Mapped[int | None] = mapped_column(ForeignKey("ai_recommendations.id", ondelete="SET NULL"), nullable=True)
    topic: Mapped[str] = mapped_column(String(240), nullable=False)
    target_skills_json: Mapped[list] = mapped_column(JSON, default=list)
    assigned_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="assigned")
    completion_notes: Mapped[str] = mapped_column(Text, default="")


class HrReview(TimestampMixin, TenantMixin, Base):
    __tablename__ = "hr_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False)
    recommendation_id: Mapped[int | None] = mapped_column(ForeignKey("ai_recommendations.id", ondelete="SET NULL"), nullable=True)
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    review_status: Mapped[str] = mapped_column(String(40), default="open")
    human_decision_notes: Mapped[str] = mapped_column(Text, default="")
    employee_explanation: Mapped[str] = mapped_column(Text, default="")


class DiversityAggregate(TimestampMixin, TenantMixin, Base):
    __tablename__ = "diversity_aggregates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    dimension: Mapped[str] = mapped_column(String(60), nullable=False)
    bucket: Mapped[str] = mapped_column(String(120), nullable=False)
    employee_count: Mapped[int] = mapped_column(Integer, default=0)
    share_percent: Mapped[float] = mapped_column(Float, default=0.0)
    suppressed_for_privacy: Mapped[bool] = mapped_column(Boolean, default=False)
