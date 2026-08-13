"""Pydantic schemas for the JobOS API."""

from __future__ import annotations

from pydantic import BaseModel


class JobResponse(BaseModel):
    id: str
    company: str
    title: str
    location: str
    country: str
    salary: str | None
    workMode: str
    tier: str
    matchScore: float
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
    stage: str
    savedAt: str | None
    appliedAt: str | None
    resumeVersion: str | None
    resumeId: str | None = None
    hidden: bool
    position: int
    outcomeData: str | None = None

    model_config = {"from_attributes": True}


class UpsertApplicationRequest(BaseModel):
    jobId: str
    stage: str
    savedAt: str | None = None
    appliedAt: str | None = None
    resumeVersion: str | None = None
    resumeId: str | None = None
    hidden: bool = False
    position: int = 1
    outcomeData: str | None = None


class PatchApplicationRequest(BaseModel):
    stage: str | None = None
    savedAt: str | None = None
    appliedAt: str | None = None
    resumeVersion: str | None = None
    resumeId: str | None = None
    hidden: bool | None = None
    position: int | None = None
    outcomeData: str | None = None


class SyncStatusResponse(BaseModel):
    lastSync: str | None
    jobCount: int
    newToday: int


# ── Feedback schemas ──────────────────────────────────────────────────────


class OutcomeRequest(BaseModel):
    stage: str
    savedAt: str | None = None
    appliedAt: str | None = None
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
    scheduledAt: str | None = None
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
    deadline: str | None = None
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


class ResumeMatchRequest(BaseModel):
    resumeId: str
    jobId: str
    jdSkills: list[dict] = []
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
