from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, String, Text, UniqueConstraint

from job_hunt.models import Base


class IngestedJob(Base):
    __tablename__ = "ingested_jobs"
    __table_args__ = (UniqueConstraint("source", "source_job_id", name="uq_ingested_source_job"),)

    id = Column(String(255), primary_key=True)
    source = Column(String(32), nullable=False)
    source_job_id = Column(String(255), nullable=False)
    source_company = Column(String(255))

    company = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    location = Column(String(255))
    remote = Column(Integer)
    salary_min = Column(Integer)
    salary_max = Column(Integer)
    salary_currency = Column(String(16), default="USD")
    priority_score = Column(Integer)
    skills = Column(Text)
    description = Column(Text)

    apply_url = Column(Text)
    source_url = Column(Text)

    posted_at = Column(DateTime)
    discovered_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime)

    seniority = Column(String(32))
    category = Column(String(32))

    dedup_group_id = Column(String(255))
    is_active = Column(Integer, default=1)


class IngestionError(Base):
    __tablename__ = "ingestion_errors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(32), nullable=False)
    raw_payload = Column(Text, nullable=False)
    error_msg = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False)


class DiscoveryCandidate(Base):
    __tablename__ = "discovery_candidates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_name = Column(String(255), nullable=False)
    source_hint = Column(String(255))
    greenhouse_token = Column(String(255))
    lever_slug = Column(String(255))
    discovered_from = Column(String(32))
    discovered_at = Column(DateTime, nullable=False)
    reviewed = Column(Integer, default=0)
    added = Column(Integer, default=0)
