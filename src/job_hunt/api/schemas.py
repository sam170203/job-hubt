"""Pydantic schemas for the JobOS API."""

from __future__ import annotations

import json
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from job_hunt.clock import UtcDatetime
from job_hunt.tracker.stages import Stage


def _json_object(value: str) -> str:
    try:
        parsed = json.loads(value)
    except ValueError as exc:
        raise ValueError("must be valid JSON") from exc
    if not isinstance(parsed, dict):
        raise ValueError("must be a JSON object")
    return value


JsonObjectStr = Annotated[str, Field(max_length=100_000), AfterValidator(_json_object)]


class JobResponse(BaseModel):
    id: str
    company: str
    title: str
    location: str
    country: str | None
    salary: str | None
    workMode: str | None
    tier: str | None
    matchScore: float | None
    skills: list[str]
    postedAt: str
    source: str
    url: str
    jdExcerpt: str
    tagline: str
    discoveredAt: str | None = None

    model_config = {"from_attributes": True}


class ApplicationStateResponse(BaseModel):
    jobId: str
    stage: str | None
    savedAt: str | None
    appliedAt: str | None
    resumeVersion: str | None
    resumeId: str | None = None
    hidden: bool
    position: int
    outcomeData: str | None = None
    snoozedUntil: str | None = None

    model_config = {"from_attributes": True}


class UpsertApplicationRequest(BaseModel):
    jobId: str
    stage: Stage | None = None
    savedAt: UtcDatetime | None = None
    appliedAt: UtcDatetime | None = None
    resumeVersion: str | None = Field(default=None, max_length=64)
    resumeId: str | None = None
    hidden: bool = False
    position: int = 1
    outcomeData: JsonObjectStr | None = None


class PatchApplicationRequest(BaseModel):
    """Only the fields present in the request are changed; ``null`` clears one."""

    stage: Stage | None = None
    savedAt: UtcDatetime | None = None
    appliedAt: UtcDatetime | None = None
    resumeVersion: str | None = Field(default=None, max_length=64)
    resumeId: str | None = None
    hidden: bool | None = None
    position: int | None = None
    outcomeData: JsonObjectStr | None = None


class SnoozeRequest(BaseModel):
    until: UtcDatetime | None


class SyncStatusResponse(BaseModel):
    lastSync: str | None
    jobCount: int
    newToday: int


# ── Feedback schemas ──────────────────────────────────────────────────────


class OutcomeRequest(BaseModel):
    stage: Stage
    savedAt: UtcDatetime | None = None
    appliedAt: UtcDatetime | None = None
    resumeVersion: str | None = None
    position: int | None = None


class RejectionRequest(BaseModel):
    stage: str
    reasonCategory: str | None = None
    reasonRaw: str | None = None
    feedbackText: str | None = None
    ghosted: bool = False


class RejectionResponse(BaseModel):
    id: int
    applicationId: int | None = None
    trackerStateId: int | None = None
    stage: str
    reasonCategory: str | None = None
    reasonRaw: str | None = None
    feedbackText: str | None = None
    ghosted: bool
    createdAt: str

    model_config = {"from_attributes": True}


class InterviewRoundRequest(BaseModel):
    roundNumber: int
    roundType: str | None = None
    scheduledAt: UtcDatetime | None = None
    durationMinutes: int | None = None
    interviewers: str | None = None
    topicsCovered: str | None = None
    prepTimeMinutes: int | None = None
    selfRating: int | None = None
    outcome: str | None = None
    notes: str | None = None


class InterviewRoundResponse(BaseModel):
    id: int
    applicationId: int | None = None
    trackerStateId: int | None = None
    roundNumber: int
    roundType: str | None = None
    scheduledAt: str | None = None
    durationMinutes: int | None = None
    interviewers: str | None = None
    topicsCovered: str | None = None
    prepTimeMinutes: int | None = None
    selfRating: int | None = None
    outcome: str | None = None
    notes: str | None = None
    createdAt: str

    model_config = {"from_attributes": True}


class InterviewRoundPatchRequest(BaseModel):
    outcome: str | None = None
    selfRating: int | None = None
    notes: str | None = None


class OfferRequest(BaseModel):
    salaryBase: int | None = None
    salaryBonus: int | None = None
    equityValue: int | None = None
    equityType: str | None = None
    signingBonus: int | None = None
    benefitsNotes: str | None = None
    deadline: UtcDatetime | None = None
    decision: str | None = None
    decisionReason: str | None = None
    counterAttempted: bool = False
    counterResult: str | None = None


class OfferResponse(BaseModel):
    id: int
    applicationId: int | None = None
    trackerStateId: int | None = None
    salaryBase: int | None = None
    salaryBonus: int | None = None
    equityValue: int | None = None
    equityType: str | None = None
    signingBonus: int | None = None
    benefitsNotes: str | None = None
    deadline: str | None = None
    decision: str | None = None
    decisionReason: str | None = None
    counterAttempted: bool
    counterResult: str | None = None
    createdAt: str

    model_config = {"from_attributes": True}


class OfferPatchRequest(BaseModel):
    decision: str | None = None
    decisionReason: str | None = None
    counterAttempted: bool | None = None
    counterResult: str | None = None


# ── Resume schemas ────────────────────────────────────────────────────────


class ResumeResponse(BaseModel):
    id: str
    name: str
    tags: list[str]
    roleProfile: str | None
    extractedSkills: list[str]
    extractedText: str | None
    uploadedAt: str
    version: str
    filenameOriginal: str
    isActive: bool
    applicationsCount: int
    interviewsCount: int
    offersCount: int

    model_config = {"from_attributes": True}


class ResumePatchRequest(BaseModel):
    name: str | None = None
    tags: list[str] | None = None
    version: str | None = None
    roleProfile: str | None = None


class JdSkill(BaseModel):
    name: str
    importance: float = Field(default=0.5, ge=0, le=1)


class ResumeMatchRequest(BaseModel):
    resumeId: str
    jobId: str
    jdSkills: list[JdSkill] = []
    jdText: str = ""
    jdRoleProfile: str | None = None
    jdSeniority: str | None = None
    jdMinYears: float | None = None
    jdRequiresDegree: bool | None = None


class ResumeMatchResponse(BaseModel):
    score: float
    matchedSkills: list[str]
    missingSkills: list[str]
    atsScore: float
    skillOverlap: float
    experienceAlignment: float
    roleAlignment: float
    seniorityAlignment: float
    keywordDensity: float
    educationMatch: float
    missingPenalty: float
    confidenceLabel: str


class ScoredResumeResponse(BaseModel):
    resumeId: str
    resumeName: str
    score: float
    matchedSkills: list[str]
    missingSkills: list[str]
    atsScore: float
    skillOverlap: float
    experienceAlignment: float
    roleAlignment: float
    seniorityAlignment: float
    keywordDensity: float
    educationMatch: float
    missingPenalty: float
    confidenceLabel: str


class JobMatchResponse(BaseModel):
    matches: list[ScoredResumeResponse]


class RecommendationResponse(BaseModel):
    jobId: str
    score: int
    decision: str
    reasons: list[str]
    matchedSkills: list[str]
    missingSkills: list[str]
    bestResumeId: str | None = None
    bestResumeName: str | None = None


class TodayQueueItem(BaseModel):
    job: JobResponse
    recommendation: RecommendationResponse
    state: ApplicationStateResponse | None = None


class ResumeKeywordCount(BaseModel):
    keyword: str
    count: int


class ResumeParsingResponse(BaseModel):
    extractedText: str
    extractedSkills: list[str]
    keywords: list[ResumeKeywordCount]
    roleProfile: str


# ── Reminders, drafts, weekly review ──────────────────────────────────────


class ReminderResponse(BaseModel):
    id: int
    jobId: str
    company: str
    title: str
    kind: str
    note: str
    dueAt: str
    snoozedUntil: str | None
    status: str


class ActivityResponse(BaseModel):
    id: int
    ts: str
    kind: str
    jobId: str
    company: str
    title: str
    fromStage: str | None
    toStage: str | None


class CreateReminderRequest(BaseModel):
    jobId: str
    dueAt: UtcDatetime
    note: str = Field(min_length=1, max_length=500)


class ReminderActionRequest(BaseModel):
    action: Literal["done", "dismiss", "snooze"]
    until: UtcDatetime | None = None


class CreateDraftRequest(BaseModel):
    jobId: str
    kind: Literal["follow_up_1", "follow_up_2", "scheduling", "outreach"]


class PatchDraftRequest(BaseModel):
    recipient: str | None = Field(default=None, max_length=320)
    subject: str | None = Field(default=None, max_length=300)
    body: str | None = Field(default=None, max_length=20_000)


class ResolveDraftRequest(BaseModel):
    sent: bool


class DraftResponse(BaseModel):
    id: int
    jobId: str
    company: str
    title: str
    kind: str
    recipient: str | None
    subject: str
    body: str
    status: str
    error: str | None
    updatedAt: str
    sentAt: str | None


class GmailStatusResponse(BaseModel):
    canSend: bool
    reason: str | None


class ResumeWeekResponse(BaseModel):
    resumeId: str
    name: str
    applied: int


class WeeklyReviewResponse(BaseModel):
    weekStart: str
    weekEnd: str
    saved: int
    applied: int
    skipped: int
    responses: int
    interviews: int
    offers: int
    rejections: int
    followUpsSent: int
    remindersDone: int
    appliedByDay: list[int]
    resumes: list[ResumeWeekResponse]
    appliedTotal: int
    respondedTotal: int


# ── Skills ────────────────────────────────────────────────────────────────

SkillName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class CreateSkillRequest(BaseModel):
    skillName: SkillName


class PatchSkillRequest(BaseModel):
    skillName: SkillName | None = None
    stars: int | None = None
