export type WorkMode = "remote" | "hybrid" | "onsite";
export type CompanyTier = "startup" | "scaleup" | "mnc";
export type Source = "greenhouse" | "lever" | "wellfound" | "x" | "gmail" | "hn";

export type Stage =
  | "Interested"
  | "Applied"
  | "OA"
  | "Interview"
  | "HR"
  | "Offer"
  | "Rejected";

export const STAGES: Stage[] = [
  "Interested",
  "Applied",
  "OA",
  "Interview",
  "HR",
  "Offer",
  "Rejected",
];

export interface Job {
  id: string;
  company: string;
  title: string;
  location: string;
  country: string;
  salary: string | null;
  workMode: WorkMode;
  tier: CompanyTier;
  matchScore: number; // 0..1
  skills: string[];
  postedAt: string; // ISO
  source: Source;
  url: string;
  jdExcerpt: string;
  tagline: string;
  discoveredAt?: string; // ISO — set by ingestion pipeline; undefined for seeds
}

export type RejectionCategory = typeof REJECTION_REASONS[number]["value"];

export interface OutcomeRound {
  id: string;
  roundType: string;
  topics: string;
  selfRating: number; // 0 = unset, 1-5
  outcome: "pending" | "passed" | "failed";
  recordedAt: string;
}

export interface OutcomeData {
  rejectionType: RejectionCategory | "";
  rejectionNote: string;
  missingSkills: string; // comma-separated
  rounds: OutcomeRound[];
  offerBase: number | null;
  offerBonus: string;
  offerEquity: string;
  offerEquityType: string;
  offerDecision: "accepted" | "declined" | null;
}

export const EMPTY_OUTCOME: OutcomeData = {
  rejectionType: "",
  rejectionNote: "",
  missingSkills: "",
  rounds: [],
  offerBase: null,
  offerBonus: "",
  offerEquity: "",
  offerEquityType: "",
  offerDecision: null,
};

export interface JobState {
  stage: Stage | null;
  savedAt: string | null;
  appliedAt: string | null;
  hidden: boolean;
  position: number; // ordering within kanban column
  resumeVersion: string | null;
  resumeId: string | null;
  outcome: OutcomeData | null;
}

export interface ActivityEvent {
  id: string;
  ts: string;
  kind:
    | "applied"
    | "saved"
    | "rejected"
    | "stage_changed"
    | "reply_received"
    | "interview_scheduled";
  jobId: string;
  fromStage?: Stage | null;
  toStage?: Stage | null;
  label: string;
}

export const STAGE_META: Record<
  Stage,
  { color: string; glyph: string; description: string }
> = {
  Interested: { color: "cyan", glyph: "◇", description: "Shortlisted, not yet applied" },
  Applied: { color: "acc", glyph: "▶", description: "Resume submitted" },
  OA: { color: "amber", glyph: "◆", description: "Online assessment in flight" },
  Interview: { color: "amber", glyph: "◉", description: "Live interview scheduled" },
  HR: { color: "amber", glyph: "◎", description: "HR round / comp talk" },
  Offer: { color: "acc", glyph: "★", description: "Offer received" },
  Rejected: { color: "red", glyph: "×", description: "Closed out" },
};

export interface RejectionDetail {
  id: number;
  applicationId: number;
  stage: string;
  reasonCategory: string | null;
  reasonRaw: string | null;
  feedbackText: string | null;
  ghosted: boolean;
  createdAt: string;
}

export interface InterviewRound {
  id: number;
  applicationId: number;
  roundNumber: number;
  roundType: string | null;
  scheduledAt: string | null;
  durationMinutes: number | null;
  interviewers: string | null;
  topicsCovered: string | null;
  prepTimeMinutes: number | null;
  selfRating: number | null;
  outcome: string | null;
  notes: string | null;
  createdAt: string;
}

export interface Offer {
  id: number;
  applicationId: number;
  salaryBase: number | null;
  salaryBonus: number | null;
  equityValue: number | null;
  equityType: string | null;
  signingBonus: number | null;
  benefitsNotes: string | null;
  deadline: string | null;
  decision: string | null;
  decisionReason: string | null;
  counterAttempted: boolean;
  counterResult: string | null;
  createdAt: string;
}

export interface Resume {
  id: string;
  name: string;
  tags: string[];
  roleProfile: string | null;
  extractedSkills: string[];
  extractedText: string | null;
  uploadedAt: string;
  version: string;
  filenameOriginal: string;
  isActive: boolean;
  applicationsCount: number;
  interviewsCount: number;
  offersCount: number;
}

export interface TrackedSkill {
  id: number;
  skillName: string;
  stars: number; // 0–5
  createdAt: string;
  updatedAt: string;
}

export interface ResumeMatch {
  resumeId: string;
  resumeName: string;
  score: number;       // 0–100, skills overlap
  atsScore: number;    // 0–100, keyword density
  matchedSkills: string[];
  missingSkills: string[];
  totalJobSkills: number;
}

export type RecommendationDecision = "apply" | "consider" | "skip";

export interface Recommendation {
  jobId: string;
  score: number; // 0–100
  decision: RecommendationDecision;
  reasons: string[];
  matchedSkills: string[];
  missingSkills: string[];
  bestResumeId: string | null;
  bestResumeName: string | null;
}

export interface TodayQueueItem {
  job: Job;
  recommendation: Recommendation;
  state: JobState | null;
}

export const REJECTION_REASONS = [
  { value: "skills_mismatch", label: "Skills mismatch" },
  { value: "experience_level", label: "Experience level" },
  { value: "role_filled", label: "Role already filled" },
  { value: "hiring_freeze", label: "Hiring freeze" },
  { value: "culture_fit", label: "Culture fit" },
  { value: "compensation", label: "Compensation" },
  { value: "visa", label: "Visa / sponsorship" },
  { value: "overqualified", label: "Overqualified" },
  { value: "not_specified", label: "Not specified" },
  { value: "other", label: "Other" },
] as const;

export const ROUND_TYPES = [
  { value: "phone_screen", label: "Phone screen" },
  { value: "technical", label: "Technical" },
  { value: "coding", label: "Coding" },
  { value: "system_design", label: "System design" },
  { value: "behavioral", label: "Behavioral" },
  { value: "onsite", label: "Onsite" },
  { value: "final", label: "Final" },
  { value: "hr", label: "HR" },
] as const;
