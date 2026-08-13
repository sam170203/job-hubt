"""Initial schema — all core + analytics + feature-store tables.

Revision ID: 0001
Revises:
Create Date: 2026-06-10 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------ #
    # 1. CORE TRANSACTION TABLES                                         #
    # ------------------------------------------------------------------ #
    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("external_id", sa.String(255), nullable=True),
        sa.Column("company", sa.String(255), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("jd_text", sa.Text(), nullable=True),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("posted_at", sa.DateTime(), nullable=True),
        sa.Column("scraped_at", sa.DateTime(), nullable=False),
        sa.Column("role_tag", sa.String(32), nullable=True),
        sa.Column("seniority_tag", sa.String(32), nullable=True),
        sa.Column("tech_tags", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="new"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("work_mode", sa.String(16), nullable=True),
        sa.Column("country", sa.String(64), nullable=True),
        sa.Column("india_state", sa.String(64), nullable=True),
        sa.Column("company_tier", sa.String(16), nullable=True),
        sa.Column("match_score", sa.Float(), nullable=True),
        sa.Column("hidden", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("source", "external_id", name="uq_source_external"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "contacts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("company", sa.String(255), nullable=True),
        sa.Column("role", sa.String(255), nullable=True),
        sa.Column("x_handle", sa.String(64), nullable=True),
        sa.Column("linkedin_url", sa.Text(), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("last_touched_at", sa.DateTime(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "company_blocklist",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("company_name"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "saved_views",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("filters_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("name"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "staging_raw",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("external_id", sa.String(255), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("scraped_at", sa.DateTime(), nullable=False),
        sa.Column("promoted", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "schema_migrations",
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("applied_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("version"),
    )

    # ------------------------------------------------------------------ #
    # 2. APPLICATION TRACKING                                             #
    # ------------------------------------------------------------------ #
    op.create_table(
        "applications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("applied_at", sa.DateTime(), nullable=False),
        sa.Column("resume_variant", sa.String(64), nullable=True),
        sa.Column("cover_note_path", sa.Text(), nullable=True),
        sa.Column("channel", sa.String(32), nullable=True),
        sa.Column("interview_rounds", sa.Text(), nullable=True),
        sa.Column("offer_comp", sa.Text(), nullable=True),
        sa.Column("outcome_reason", sa.Text(), nullable=True),
        sa.Column("what_to_improve", sa.Text(), nullable=True),
        sa.Column("tags", sa.Text(), nullable=True),
        sa.Column("followup_sent_at", sa.DateTime(), nullable=True),
        sa.Column("days_to_reply", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("happened_at", sa.DateTime(), nullable=False),
        sa.Column("source", sa.String(32), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "gmail_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("msg_id", sa.String(128), nullable=False),
        sa.Column("from_addr", sa.String(255), nullable=True),
        sa.Column("subject", sa.Text(), nullable=True),
        sa.Column("received_at", sa.DateTime(), nullable=True),
        sa.Column("job_id_match", sa.Integer(), nullable=True),
        sa.Column("parsed_signal", sa.String(32), nullable=True),
        sa.Column("recruiter_name", sa.String(255), nullable=True),
        sa.Column("company", sa.String(255), nullable=True),
        sa.Column("role", sa.String(255), nullable=True),
        sa.Column("snippet", sa.Text(), nullable=True),
        sa.Column("user_status", sa.String(32), nullable=True, server_default="new"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("next_action_date", sa.Date(), nullable=True),
        sa.Column("linkedin_url", sa.Text(), nullable=True),
        sa.Column("salary_band", sa.String(64), nullable=True),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["job_id_match"], ["jobs.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("msg_id"),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------ #
    # 3. PIPELINE & EXPORT                                                #
    # ------------------------------------------------------------------ #
    op.create_table(
        "pipeline_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("trigger", sa.String(32), nullable=False),
        sa.Column("counts_json", sa.JSON(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "export_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("export_type", sa.String(32), nullable=False),
        sa.Column("export_scope", sa.String(32), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("filters_json", sa.JSON(), nullable=True),
        sa.Column("exported_at", sa.DateTime(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------ #
    # 4. ANALYTICS — EVENT LOG                                            #
    # ------------------------------------------------------------------ #
    op.create_table(
        "analytics_events",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("event_kind", sa.String(32), nullable=False),
        sa.Column("happened_at", sa.DateTime(), nullable=False),
        sa.Column("resume_variant", sa.String(64), nullable=True),
        sa.Column("channel", sa.String(32), nullable=True),
        sa.Column("company", sa.String(255), nullable=False),
        sa.Column("company_tier", sa.String(16), nullable=True),
        sa.Column("role_tag", sa.String(32), nullable=True),
        sa.Column("seniority_tag", sa.String(32), nullable=True),
        sa.Column("work_mode", sa.String(16), nullable=True),
        sa.Column("country", sa.String(64), nullable=True),
        sa.Column("match_score", sa.Float(), nullable=True),
        sa.Column("tech_tags", sa.JSON(), nullable=True),
        sa.Column("source", sa.String(32), nullable=True),
        sa.Column("days_since_apply", sa.Integer(), nullable=True),
        sa.Column("days_since_last_event", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------ #
    # 5. ANALYTICS — DAILY & WEEKLY AGGREGATES                            #
    # ------------------------------------------------------------------ #
    op.create_table(
        "daily_metrics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("jobs_scraped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("jobs_new", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("jobs_shortlisted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("jobs_skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("jobs_hidden", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_submitted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_replied", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_interviewing", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_rejected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_ghosted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_offer", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_followed_up", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reply_rate", sa.Float(), nullable=True),
        sa.Column("interview_rate", sa.Float(), nullable=True),
        sa.Column("offer_rate", sa.Float(), nullable=True),
        sa.Column("ghost_rate", sa.Float(), nullable=True),
        sa.Column("avg_days_to_reply", sa.Float(), nullable=True),
        sa.Column("avg_days_to_interview", sa.Float(), nullable=True),
        sa.Column("avg_days_to_rejection", sa.Float(), nullable=True),
        sa.Column("unique_companies_replied", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unique_companies_ghosted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("resume_performance", sa.JSON(), nullable=True),
        sa.Column("skill_performance", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("date"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "weekly_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("week_end", sa.Date(), nullable=False),
        sa.Column("summary_json", sa.JSON(), nullable=False),
        sa.Column("total_applied", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_replied", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_interviewing", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_offers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_ghosted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reply_rate_pct", sa.Float(), nullable=True),
        sa.Column("interview_rate_pct", sa.Float(), nullable=True),
        sa.Column("offer_rate_pct", sa.Float(), nullable=True),
        sa.Column("top_company", sa.String(255), nullable=True),
        sa.Column("top_resume_variant", sa.String(64), nullable=True),
        sa.Column("avg_match_score", sa.Float(), nullable=True),
        sa.Column("generated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("week_start"),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------ #
    # 6. ANALYTICS — AGGREGATES                                           #
    # ------------------------------------------------------------------ #
    op.create_table(
        "skill_performance",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("skill_name", sa.String(128), nullable=False),
        sa.Column("times_mentioned", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applications_made", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("replies_received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interviews_secured", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("offers_received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reply_rate", sa.Float(), nullable=True),
        sa.Column("interview_rate", sa.Float(), nullable=True),
        sa.Column("offer_rate", sa.Float(), nullable=True),
        sa.Column("applications_30d", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("replies_30d", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interviews_30d", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_used_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("skill_name"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "resume_performance",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("resume_variant", sa.String(64), nullable=False),
        sa.Column("total_applications", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_replies", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_interviews", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_offers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_ghosted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reply_rate", sa.Float(), nullable=True),
        sa.Column("interview_rate", sa.Float(), nullable=True),
        sa.Column("offer_rate", sa.Float(), nullable=True),
        sa.Column("avg_days_to_reply", sa.Float(), nullable=True),
        sa.Column("avg_match_score", sa.Float(), nullable=True),
        sa.Column("first_used_at", sa.DateTime(), nullable=True),
        sa.Column("last_used_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("resume_variant"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "company_response_stats",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("total_applied", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_replied", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_interviewing", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_offers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_ghosted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reply_rate", sa.Float(), nullable=True),
        sa.Column("interview_rate", sa.Float(), nullable=True),
        sa.Column("offer_rate", sa.Float(), nullable=True),
        sa.Column("avg_days_to_reply", sa.Float(), nullable=True),
        sa.Column("avg_match_score_applied", sa.Float(), nullable=True),
        sa.Column("company_tier", sa.String(16), nullable=True),
        sa.Column("last_applied_at", sa.DateTime(), nullable=True),
        sa.Column("last_outcome_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("company_name"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "application_timing_analytics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("applied_at", sa.DateTime(), nullable=False),
        sa.Column("posted_at", sa.DateTime(), nullable=True),
        sa.Column("days_since_posted", sa.Integer(), nullable=True),
        sa.Column("hour_of_day", sa.Integer(), nullable=True),
        sa.Column("day_of_week", sa.String(16), nullable=True),
        sa.Column("day_of_month", sa.Integer(), nullable=True),
        sa.Column("month", sa.Integer(), nullable=True),
        sa.Column("quarter", sa.Integer(), nullable=True),
        sa.Column("is_weekend", sa.Boolean(), nullable=True),
        sa.Column("is_business_hours", sa.Boolean(), nullable=True),
        sa.Column("days_since_previous_application", sa.Integer(), nullable=True),
        sa.Column("applications_that_week", sa.Integer(), nullable=True),
        sa.Column("outcome", sa.String(32), nullable=True),
        sa.Column("days_to_outcome", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------ #
    # 7. FEATURE STORE — ML PIPELINE                                      #
    # ------------------------------------------------------------------ #
    op.create_table(
        "feature_definitions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("feature_name", sa.String(255), nullable=False),
        sa.Column("feature_type", sa.String(32), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(64), nullable=True),
        sa.Column("source_table", sa.String(128), nullable=True),
        sa.Column("source_column", sa.String(128), nullable=True),
        sa.Column("transform_expr", sa.Text(), nullable=True),
        sa.Column("is_derived", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("feature_name"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "feature_vectors",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("feature_set_version", sa.String(32), nullable=False),
        sa.Column("features", sa.JSON(), nullable=False),
        sa.Column("label", sa.String(32), nullable=True),
        sa.Column("label_value", sa.Float(), nullable=True),
        sa.Column("training_window", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "model_registry",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("model_name", sa.String(128), nullable=False),
        sa.Column("model_version", sa.String(32), nullable=False),
        sa.Column("model_type", sa.String(64), nullable=False),
        sa.Column("feature_set_version", sa.String(32), nullable=False),
        sa.Column("target", sa.String(32), nullable=False),
        sa.Column("hyperparameters", sa.JSON(), nullable=True),
        sa.Column("metrics", sa.JSON(), nullable=True),
        sa.Column("feature_importance", sa.JSON(), nullable=True),
        sa.Column("training_date", sa.DateTime(), nullable=False),
        sa.Column("training_rows", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("model_artifact_path", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("model_name", "model_version", name="uq_model_registry_version"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "predictions",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("model_id", sa.Integer(), nullable=False),
        sa.Column("predicted_at", sa.DateTime(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("prediction_class", sa.String(32), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("features_used", sa.JSON(), nullable=True),
        sa.Column("actual_outcome", sa.String(32), nullable=True),
        sa.Column("was_correct", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["model_id"], ["model_registry.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    # ------------------------------------------------------------------ #
    # 8. INDEXES                                                          #
    # ------------------------------------------------------------------ #
    # Jobs
    op.create_index("ix_jobs_company", "jobs", ["company"])
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_scraped_at", "jobs", ["scraped_at"])
    op.create_index("ix_jobs_role_tag", "jobs", ["role_tag"])
    op.create_index("ix_jobs_company_tier", "jobs", ["company_tier"])
    op.create_index("ix_jobs_source", "jobs", ["source"])
    # Applications
    op.create_index("ix_applications_job_id", "applications", ["job_id"])
    op.create_index("ix_applications_applied_at", "applications", ["applied_at"])
    op.create_index("ix_applications_resume_variant", "applications", ["resume_variant"])
    op.create_index("ix_applications_channel", "applications", ["channel"])
    # Events
    op.create_index("ix_events_application_id", "events", ["application_id"])
    op.create_index("ix_events_kind", "events", ["kind"])
    op.create_index("ix_events_happened_at", "events", ["happened_at"])
    # Analytics events
    op.create_index("ix_analytics_events_application_id", "analytics_events", ["application_id"])
    op.create_index("ix_analytics_events_job_id", "analytics_events", ["job_id"])
    op.create_index("ix_analytics_events_event_kind", "analytics_events", ["event_kind"])
    op.create_index("ix_analytics_events_happened_at", "analytics_events", ["happened_at"])
    op.create_index("ix_analytics_events_company", "analytics_events", ["company"])
    # Feature vectors
    op.create_index("ix_feature_vectors_application_id", "feature_vectors", ["application_id"])
    op.create_index("ix_feature_vectors_version", "feature_vectors", ["feature_set_version"])
    # Predictions
    op.create_index("ix_predictions_application_id", "predictions", ["application_id"])
    op.create_index("ix_predictions_model_id", "predictions", ["model_id"])
    # Gmail messages
    op.create_index("ix_gmail_messages_received_at", "gmail_messages", ["received_at"])
    op.create_index("ix_gmail_messages_from_addr", "gmail_messages", ["from_addr"])
    # Application timing
    op.create_index("ix_timing_application_id", "application_timing_analytics", ["application_id"])
    # Company response stats
    op.create_index("ix_company_response_name", "company_response_stats", ["company_name"])

    # ------------------------------------------------------------------ #
    # 9. TRIGGERS (PostgreSQL only — skip for SQLite)                     #
    # ------------------------------------------------------------------ #
    # The updated_at triggers are defined in schema.sql for PostgreSQL.
    # For SQLite, application code handles updated_at.
    # This migration is dialect-agnostic; triggers are applied separately.


def downgrade() -> None:
    op.drop_table("predictions")
    op.drop_table("model_registry")
    op.drop_table("feature_vectors")
    op.drop_table("feature_definitions")
    op.drop_table("application_timing_analytics")
    op.drop_table("company_response_stats")
    op.drop_table("resume_performance")
    op.drop_table("skill_performance")
    op.drop_table("weekly_reports")
    op.drop_table("daily_metrics")
    op.drop_table("analytics_events")
    op.drop_table("export_log")
    op.drop_table("pipeline_runs")
    op.drop_table("gmail_messages")
    op.drop_table("events")
    op.drop_table("applications")
    op.drop_table("staging_raw")
    op.drop_table("saved_views")
    op.drop_table("company_blocklist")
    op.drop_table("contacts")
    op.drop_table("schema_migrations")
    op.drop_table("jobs")
