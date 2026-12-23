"""SQLAlchemy ORM models. Schema per spec §6."""

from __future__ import annotations

import uuid as _uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(_uuid.uuid4())
    )
    filename_original: Mapped[str] = mapped_column(String(255), nullable=False)
    filename_stored: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    tags: Mapped[list[str] | None] = mapped_column(JSON)
    role_profile: Mapped[str | None] = mapped_column(String(64))
    extracted_skills: Mapped[list[str] | None] = mapped_column(JSON)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="v1")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    applications_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interviews_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    offers_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_source_external"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(255))
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    jd_text: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(255))
    posted_at: Mapped[datetime | None] = mapped_column(DateTime)
    scraped_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    role_tag: Mapped[str | None] = mapped_column(String(32))
    seniority_tag: Mapped[str | None] = mapped_column(String(32))
    tech_tags: Mapped[list[str] | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="new")
    notes: Mapped[str | None] = mapped_column(Text)
    work_mode: Mapped[str | None] = mapped_column(String(16))
    country: Mapped[str | None] = mapped_column(String(64))
    india_state: Mapped[str | None] = mapped_column(String(64))
    company_tier: Mapped[str | None] = mapped_column(String(16))
    match_score: Mapped[float | None] = mapped_column()
    hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    applications: Mapped[list[Application]] = relationship(back_populates="job")


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    resume_variant: Mapped[str | None] = mapped_column(String(64))
    cover_note_path: Mapped[str | None] = mapped_column(Text)
    channel: Mapped[str | None] = mapped_column(String(32))
    interview_rounds: Mapped[str | None] = mapped_column(Text)
    offer_comp: Mapped[str | None] = mapped_column(Text)
    outcome_reason: Mapped[str | None] = mapped_column(Text)
    what_to_improve: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[str | None] = mapped_column(Text)
    followup_sent_at: Mapped[datetime | None] = mapped_column(DateTime)
    days_to_reply: Mapped[int | None] = mapped_column(Integer)
    stage: Mapped[str | None] = mapped_column(String(32))
    saved_at: Mapped[datetime | None] = mapped_column(DateTime)
    position: Mapped[int | None] = mapped_column(Integer, default=1)

    job: Mapped[Job] = relationship(back_populates="applications")
    events: Mapped[list[Event]] = relationship(back_populates="application")
    rejection_details: Mapped[list[RejectionDetail]] = relationship(back_populates="application")
    interview_rounds: Mapped[list[InterviewRound]] = relationship(back_populates="application")
    offers: Mapped[list[Offer]] = relationship(back_populates="application")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    happened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    source: Mapped[str | None] = mapped_column(String(32))
    raw_text: Mapped[str | None] = mapped_column(Text)

    application: Mapped[Application] = relationship(back_populates="events")


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str | None] = mapped_column(String(255))
    company: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str | None] = mapped_column(String(255))
    x_handle: Mapped[str | None] = mapped_column(String(64))
    linkedin_url: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(String(255))
    last_touched_at: Mapped[datetime | None] = mapped_column(DateTime)
    notes: Mapped[str | None] = mapped_column(Text)


class GmailMessage(Base):
    __tablename__ = "gmail_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    msg_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    from_addr: Mapped[str | None] = mapped_column(String(255))
    subject: Mapped[str | None] = mapped_column(Text)
    received_at: Mapped[datetime | None] = mapped_column(DateTime)
    job_id_match: Mapped[int | None] = mapped_column(ForeignKey("jobs.id"))
    parsed_signal: Mapped[str | None] = mapped_column(String(32))


class StagingRaw(Base):
    __tablename__ = "staging_raw"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    scraped_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    promoted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CompanyBlocklist(Base):
    __tablename__ = "company_blocklist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class SavedView(Base):
    __tablename__ = "saved_views"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    filters_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class SchemaMigration(Base):
    __tablename__ = "schema_migrations"

    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class TrackerState(Base):
    __tablename__ = "tracker_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False, unique=True)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    saved_at: Mapped[datetime | None] = mapped_column(DateTime)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime)
    resume_version: Mapped[str | None] = mapped_column(String(64))
    resume_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("resumes.id"), nullable=True
    )
    hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    outcome_data: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    snoozed_until: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    job: Mapped[Job] = relationship()
    resume: Mapped[Resume | None] = relationship()


# ==============================================================================
# FEEDBACK SYSTEM
# ==============================================================================


class RejectionDetail(Base):
    __tablename__ = "rejection_details"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int | None] = mapped_column(
        ForeignKey("applications.id"), nullable=True
    )
    tracker_state_id: Mapped[int | None] = mapped_column(
        ForeignKey("tracker_states.id"), nullable=True, index=True
    )
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    reason_category: Mapped[str | None] = mapped_column(String(32))
    reason_raw: Mapped[str | None] = mapped_column(Text)
    feedback_text: Mapped[str | None] = mapped_column(Text)
    ghosted: Mapped[bool] = mapped_column(nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    application: Mapped[Application] = relationship(back_populates="rejection_details")


class InterviewRound(Base):
    __tablename__ = "interview_rounds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int | None] = mapped_column(
        ForeignKey("applications.id"), nullable=True
    )
    tracker_state_id: Mapped[int | None] = mapped_column(
        ForeignKey("tracker_states.id"), nullable=True, index=True
    )
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    round_type: Mapped[str | None] = mapped_column(String(32))
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    interviewers: Mapped[str | None] = mapped_column(Text)
    topics_covered: Mapped[str | None] = mapped_column(Text)
    prep_time_minutes: Mapped[int | None] = mapped_column(Integer)
    self_rating: Mapped[int | None] = mapped_column(Integer)
    outcome: Mapped[str | None] = mapped_column(String(16))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    application: Mapped[Application] = relationship(back_populates="interview_rounds")


class Offer(Base):
    __tablename__ = "offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int | None] = mapped_column(
        ForeignKey("applications.id"), nullable=True
    )
    tracker_state_id: Mapped[int | None] = mapped_column(
        ForeignKey("tracker_states.id"), nullable=True, index=True
    )
    salary_base: Mapped[int | None] = mapped_column(Integer)
    salary_bonus: Mapped[int | None] = mapped_column(Integer)
    equity_value: Mapped[int | None] = mapped_column(Integer)
    equity_type: Mapped[str | None] = mapped_column(String(32))
    signing_bonus: Mapped[int | None] = mapped_column(Integer)
    benefits_notes: Mapped[str | None] = mapped_column(Text)
    deadline: Mapped[datetime | None] = mapped_column(DateTime)
    decision: Mapped[str | None] = mapped_column(String(16))
    decision_reason: Mapped[str | None] = mapped_column(String(64))
    counter_attempted: Mapped[bool] = mapped_column(nullable=False, default=False)
    counter_result: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    application: Mapped[Application] = relationship(back_populates="offers")


# ==============================================================================
# PIPELINE & EXPORT
# ==============================================================================


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    trigger: Mapped[str] = mapped_column(String(32), nullable=False)
    counts_json: Mapped[dict | None] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class ExportLog(Base):
    __tablename__ = "export_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    export_type: Mapped[str] = mapped_column(String(32), nullable=False)
    export_scope: Mapped[str] = mapped_column(String(32), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    filters_json: Mapped[dict | None] = mapped_column(JSON)
    exported_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    file_path: Mapped[str | None] = mapped_column(Text)
    file_size_bytes: Mapped[int | None] = mapped_column()


# ==============================================================================
# ANALYTICS — DENORMALISED EVENT LOG
# ==============================================================================


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable=False)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False)
    event_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    happened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    resume_variant: Mapped[str | None] = mapped_column(String(64))
    channel: Mapped[str | None] = mapped_column(String(32))
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    company_tier: Mapped[str | None] = mapped_column(String(16))
    role_tag: Mapped[str | None] = mapped_column(String(32))
    seniority_tag: Mapped[str | None] = mapped_column(String(32))
    work_mode: Mapped[str | None] = mapped_column(String(16))
    country: Mapped[str | None] = mapped_column(String(64))
    match_score: Mapped[float | None] = mapped_column()
    tech_tags: Mapped[dict | None] = mapped_column(JSON)
    source: Mapped[str | None] = mapped_column(String(32))
    days_since_apply: Mapped[int | None] = mapped_column(Integer)
    days_since_last_event: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    application: Mapped[Application] = relationship()
    job: Mapped[Job] = relationship()


class DailyMetric(Base):
    __tablename__ = "daily_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, unique=True)
    jobs_scraped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    jobs_new: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    jobs_shortlisted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    jobs_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    jobs_hidden: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_submitted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_replied: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_interviewing: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_rejected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_ghosted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_offer: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_followed_up: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reply_rate: Mapped[float | None] = mapped_column()
    interview_rate: Mapped[float | None] = mapped_column()
    offer_rate: Mapped[float | None] = mapped_column()
    ghost_rate: Mapped[float | None] = mapped_column()
    avg_days_to_reply: Mapped[float | None] = mapped_column()
    avg_days_to_interview: Mapped[float | None] = mapped_column()
    avg_days_to_rejection: Mapped[float | None] = mapped_column()
    unique_companies_replied: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unique_companies_ghosted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    resume_performance: Mapped[dict | None] = mapped_column(JSON)
    skill_performance: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    week_start: Mapped[datetime] = mapped_column(DateTime, nullable=False, unique=True)
    week_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    summary_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    total_applied: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_replied: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_interviewing: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_offers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_ghosted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reply_rate_pct: Mapped[float | None] = mapped_column()
    interview_rate_pct: Mapped[float | None] = mapped_column()
    offer_rate_pct: Mapped[float | None] = mapped_column()
    top_company: Mapped[str | None] = mapped_column(String(255))
    top_resume_variant: Mapped[str | None] = mapped_column(String(64))
    avg_match_score: Mapped[float | None] = mapped_column()
    generated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


# ==============================================================================
# ANALYTICS — AGGREGATES
# ==============================================================================


class SkillPerformance(Base):
    __tablename__ = "skill_performance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    skill_name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    times_mentioned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applications_made: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    replies_received: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interviews_secured: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    offers_received: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reply_rate: Mapped[float | None] = mapped_column()
    interview_rate: Mapped[float | None] = mapped_column()
    offer_rate: Mapped[float | None] = mapped_column()
    applications_30d: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    replies_30d: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interviews_30d: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class ResumePerformance(Base):
    __tablename__ = "resume_performance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_variant: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    total_applications: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_replies: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_interviews: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_offers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_ghosted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reply_rate: Mapped[float | None] = mapped_column()
    interview_rate: Mapped[float | None] = mapped_column()
    offer_rate: Mapped[float | None] = mapped_column()
    avg_days_to_reply: Mapped[float | None] = mapped_column()
    avg_match_score: Mapped[float | None] = mapped_column()
    first_used_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class CompanyResponseStats(Base):
    __tablename__ = "company_response_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    total_applied: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_replied: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_interviewing: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_offers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_ghosted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reply_rate: Mapped[float | None] = mapped_column()
    interview_rate: Mapped[float | None] = mapped_column()
    offer_rate: Mapped[float | None] = mapped_column()
    avg_days_to_reply: Mapped[float | None] = mapped_column()
    avg_match_score_applied: Mapped[float | None] = mapped_column()
    company_tier: Mapped[str | None] = mapped_column(String(16))
    last_applied_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_outcome_at: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class ApplicationTimingAnalytics(Base):
    __tablename__ = "application_timing_analytics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable=False)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime)
    days_since_posted: Mapped[int | None] = mapped_column(Integer)
    hour_of_day: Mapped[int | None] = mapped_column(Integer)
    day_of_week: Mapped[str | None] = mapped_column(String(16))
    day_of_month: Mapped[int | None] = mapped_column(Integer)
    month: Mapped[int | None] = mapped_column(Integer)
    quarter: Mapped[int | None] = mapped_column(Integer)
    is_weekend: Mapped[bool | None] = mapped_column()
    is_business_hours: Mapped[bool | None] = mapped_column()
    days_since_previous_application: Mapped[int | None] = mapped_column(Integer)
    applications_that_week: Mapped[int | None] = mapped_column(Integer)
    outcome: Mapped[str | None] = mapped_column(String(32))
    days_to_outcome: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    application: Mapped[Application] = relationship()
    job: Mapped[Job] = relationship()


# ==============================================================================
# FEATURE STORE — ML PIPELINE
# ==============================================================================


class FeatureDefinition(Base):
    __tablename__ = "feature_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feature_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    feature_type: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(64))
    source_table: Mapped[str | None] = mapped_column(String(128))
    source_column: Mapped[str | None] = mapped_column(String(128))
    transform_expr: Mapped[str | None] = mapped_column(Text)
    is_derived: Mapped[bool] = mapped_column(nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class FeatureVector(Base):
    __tablename__ = "feature_vectors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable=False)
    feature_set_version: Mapped[str] = mapped_column(String(32), nullable=False)
    features: Mapped[dict] = mapped_column(JSON, nullable=False)
    label: Mapped[str | None] = mapped_column(String(32))
    label_value: Mapped[float | None] = mapped_column()
    training_window: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    application: Mapped[Application] = relationship()


class ModelRegistryEntry(Base):
    __tablename__ = "model_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    model_type: Mapped[str] = mapped_column(String(64), nullable=False)
    feature_set_version: Mapped[str] = mapped_column(String(32), nullable=False)
    target: Mapped[str] = mapped_column(String(32), nullable=False)
    hyperparameters: Mapped[dict | None] = mapped_column(JSON)
    metrics: Mapped[dict | None] = mapped_column(JSON)
    feature_importance: Mapped[dict | None] = mapped_column(JSON)
    training_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    training_rows: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=False)
    model_artifact_path: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable=False)
    model_id: Mapped[int] = mapped_column(ForeignKey("model_registry.id"), nullable=False)
    predicted_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    score: Mapped[float] = mapped_column(nullable=False)
    prediction_class: Mapped[str | None] = mapped_column(String(32))
    confidence: Mapped[float | None] = mapped_column()
    features_used: Mapped[dict | None] = mapped_column(JSON)
    actual_outcome: Mapped[str | None] = mapped_column(String(32))
    was_correct: Mapped[bool | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class SkillTracker(Base):
    __tablename__ = "skill_tracker"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    skill_name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    stars: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


# ==============================================================================
# DAILY WORKFLOW — tracker history, reminders, drafts
# ==============================================================================


class TrackerEvent(Base):
    """Append-only history of what happened to a tracked job."""

    __tablename__ = "tracker_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    from_stage: Mapped[str | None] = mapped_column(String(32))
    to_stage: Mapped[str | None] = mapped_column(String(32))
    happened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    job: Mapped[Job] = relationship()


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    #: Makes generation idempotent: one row per real-world occasion.
    dedupe_key: Mapped[str | None] = mapped_column(String(160), unique=True)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    snoozed_until: Mapped[datetime | None] = mapped_column(DateTime)
    #: After this moment the reminder is pointless and is no longer listed.
    expires_at: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime)

    job: Mapped[Job] = relationship()


class Draft(Base):
    __tablename__ = "drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    recipient: Mapped[str | None] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    error: Mapped[str | None] = mapped_column(Text)
    gmail_message_id: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime)

    job: Mapped[Job] = relationship()


# ==============================================================================
# AUTH — single owner
# ==============================================================================


class AuthCredential(Base):
    __tablename__ = "auth_credentials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
