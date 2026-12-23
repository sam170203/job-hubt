export type WorkMode = "remote" | "hybrid" | "onsite" | "unknown";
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
  country: string | null;
  salary: string | null;
  workMode: WorkMode | null;
  tier: CompanyTier | null;
  matchScore: number | null; // 0..1, null until scored
  skills: string[];
  postedAt: string; // ISO
  source: Source;
  url: string;
  jdExcerpt: string;
  tagline: string;
  discoveredAt?: string; // ISO
}

export type RejectionCategory = typeof REJECTION_REASONS[number]["value"];

export interface OutcomeRound {
  id: string;
  roundType: string;
  topics: string;
  selfRating: number; // 0 = unset, 1-5
  outcome: "pending" | "passed" | "failed";
  recordedAt: string;
  scheduledAt?: string | null; // ISO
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
  offerDeadline: string | null; // ISO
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
  offerDeadline: null,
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
  snoozedUntil: string | null;
}

export interface ActivityEvent {
  id: number;
  ts: string;
  kind: string;
  jobId: string;
  company: string;
  title: string;
  fromStage: Stage | null;
  toStage: Stage | null;
}

export type DraftKind = "follow_up_1" | "follow_up_2" | "scheduling" | "outreach";

export interface Reminder {
  id: number;
  jobId: string;
  company: string;
  title: string;
  kind: string;
  note: string;
  dueAt: string;
  snoozedUntil: string | null;
  status: string;
}

export interface Draft {
  id: number;
  jobId: string;
  company: string;
  title: string;
  kind: DraftKind;
  recipient: string | null;
  subject: string;
  body: string;
  status: "draft" | "sending" | "sent" | "failed" | "unknown";
  error: string | null;
  updatedAt: string;
  sentAt: string | null;
}

export interface WeeklyReview {
  weekStart: string; // YYYY-MM-DD, a Monday
  weekEnd: string;
  saved: number;
  applied: number;
  skipped: number;
  responses: number;
  interviews: number;
  offers: number;
  rejections: number;
  followUpsSent: number;
  remindersDone: number;
  appliedByDay: number[]; // Monday first
  resumes: { resumeId: string; name: string; applied: number }[];
  appliedTotal: number;
  respondedTotal: number;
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
  score: number | null; // 0–100, skills overlap; null if the job lists no skills
  atsScore: number | null; // 0–100, keyword density; null if there is no text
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
