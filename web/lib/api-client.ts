import type { Job, JobState, Recommendation, Resume, TodayQueueItem, TrackedSkill } from "./types";

export const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const TIMEOUT_MS = 5_000;

// ── Helpers ───────────────────────────────────────────────────────────────

/**
 * Extracts the numeric DB id from a "db:123" formatted string.
 * Returns null for seed-style ids like "openai-001".
 */
export function parseDbId(jobId: string): number | null {
  if (!jobId.startsWith("db:")) return null;
  const n = parseInt(jobId.slice(3), 10);
  return isNaN(n) ? null : n;
}

async function fetchWithTimeout(url: string, init?: RequestInit): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(url, { ...init, signal: controller.signal });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status} ${res.statusText} — ${url}`);
    }
    return res;
  } finally {
    clearTimeout(timer);
  }
}

// ── Raw API shapes ────────────────────────────────────────────────────────

interface ApiJob {
  id: string;
  company: string;
  title: string;
  location: string;
  country: string;
  salary: string | null;
  workMode: string;
  tier: string;
  matchScore: number;
  skills: string[];
  postedAt: string;
  source: string;
  url: string;
  jdExcerpt: string;
  tagline: string;
  discoveredAt?: string;
}

interface ApiApplicationState {
  jobId: string;
  stage: string;
  savedAt: string | null;
  appliedAt: string | null;
  resumeVersion: string | null;
  resumeId?: string | null;
  hidden: boolean;
  position: number;
  outcomeData?: string | null;
}

interface ApiRecommendation {
  jobId: string;
  score: number;
  decision: string;
  reasons: string[];
  matchedSkills: string[];
  missingSkills: string[];
  bestResumeId: string | null;
  bestResumeName: string | null;
}

interface ApiTodayQueueItem {
  job: ApiJob;
  recommendation: ApiRecommendation;
  state: ApiApplicationState | null;
}

// ── Mappers (map API JSON once at the boundary) ──────────────────────────

function mapApiJob(j: ApiJob): Job {
  return {
    id: j.id,
    company: j.company,
    title: j.title,
    location: j.location,
    country: j.country,
    salary: j.salary,
    workMode: j.workMode as Job["workMode"],
    tier: j.tier as Job["tier"],
    matchScore: j.matchScore,
    skills: j.skills,
    postedAt: j.postedAt,
    source: j.source as Job["source"],
    url: j.url,
    jdExcerpt: j.jdExcerpt,
    tagline: j.tagline,
    discoveredAt: j.discoveredAt,
  };
}

function mapApiState(s: ApiApplicationState): JobState {
  return {
    stage: s.stage as JobState["stage"],
    savedAt: s.savedAt,
    appliedAt: s.appliedAt,
    hidden: s.hidden,
    position: s.position,
    resumeVersion: s.resumeVersion,
    resumeId: s.resumeId ?? null,
    outcome: s.outcomeData ? JSON.parse(s.outcomeData) : null,
  };
}

// ── API functions ─────────────────────────────────────────────────────────

export async function fetchJobs(params?: { limit?: number; q?: string }): Promise<Job[]> {
  const url = new URL(`${BASE_URL}/api/jobs`);
  if (params?.limit != null) url.searchParams.set("limit", String(params.limit));
  if (params?.q) url.searchParams.set("q", params.q);

  const res = await fetchWithTimeout(url.toString());
  const data: ApiJob[] = await res.json();

  return data.map(mapApiJob);
}

export async function fetchApplicationStates(): Promise<Record<string, JobState>> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/applications`);
  const data: ApiApplicationState[] = await res.json();

  const dict: Record<string, JobState> = {};
  for (const s of data) {
    dict[s.jobId] = mapApiState(s);
  }
  return dict;
}

export async function upsertApplicationState(jobId: string, state: JobState): Promise<void> {
  await fetchWithTimeout(`${BASE_URL}/api/applications`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      jobId,
      stage: state.stage ?? "Interested",
      savedAt: state.savedAt,
      appliedAt: state.appliedAt,
      resumeVersion: state.resumeVersion,
      resumeId: state.resumeId ?? null,
      hidden: state.hidden,
      position: state.position,
      outcomeData: state.outcome ? JSON.stringify(state.outcome) : null,
    }),
  });
}

export async function patchApplicationState(
  jobId: string,
  patch: Partial<JobState>,
): Promise<void> {
  const numericId = parseDbId(jobId);
  if (numericId === null) return; // seed job — skip
  const pathJobId = `db:${numericId}`;

  const body: Record<string, unknown> = {};
  if (patch.stage !== undefined) body.stage = patch.stage;
  if (patch.savedAt !== undefined) body.savedAt = patch.savedAt;
  if (patch.appliedAt !== undefined) body.appliedAt = patch.appliedAt;
  if (patch.resumeVersion !== undefined) body.resumeVersion = patch.resumeVersion;
  if (patch.hidden !== undefined) body.hidden = patch.hidden;
  if (patch.position !== undefined) body.position = patch.position;
  if (patch.outcome !== undefined) body.outcomeData = patch.outcome ? JSON.stringify(patch.outcome) : null;

  await fetchWithTimeout(`${BASE_URL}/api/applications/${encodeURIComponent(pathJobId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function fetchSyncStatus(): Promise<{
  lastSync: string | null;
  jobCount: number;
  newToday: number;
}> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/sync/status`);
  return res.json();
}

export async function fetchTodayQueue(limit = 15): Promise<TodayQueueItem[]> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/today/queue?limit=${limit}`);
  const data: ApiTodayQueueItem[] = await res.json();

  return data.map((item) => ({
    job: mapApiJob(item.job),
    recommendation: {
      jobId: item.recommendation.jobId,
      score: item.recommendation.score,
      decision: item.recommendation.decision as Recommendation["decision"],
      reasons: item.recommendation.reasons,
      matchedSkills: item.recommendation.matchedSkills,
      missingSkills: item.recommendation.missingSkills,
      bestResumeId: item.recommendation.bestResumeId,
      bestResumeName: item.recommendation.bestResumeName,
    },
    state: item.state ? mapApiState(item.state) : null,
  }));
}

// ── Feedback API ─────────────────────────────────────────────────────────

export async function setOutcome(
  applicationId: number,
  body: { stage: string; savedAt?: string | null; appliedAt?: string | null; position?: number },
): Promise<void> {
  await fetchWithTimeout(`${BASE_URL}/api/applications/${applicationId}/outcome`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function recordRejection(
  applicationId: number,
  body: {
    stage: string;
    reasonCategory?: string | null;
    reasonRaw?: string | null;
    feedbackText?: string | null;
    ghosted?: boolean;
  },
): Promise<{ id: number }> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/applications/${applicationId}/rejection`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

export async function addInterviewRound(
  applicationId: number,
  body: {
    roundNumber: number;
    roundType?: string | null;
    scheduledAt?: string | null;
    durationMinutes?: number | null;
    interviewers?: string | null;
    topicsCovered?: string | null;
    prepTimeMinutes?: number | null;
    selfRating?: number | null;
    outcome?: string | null;
    notes?: string | null;
  },
): Promise<{ id: number }> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/applications/${applicationId}/interview-rounds`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

export async function patchInterviewRound(
  roundId: number,
  body: { outcome?: string | null; selfRating?: number | null; notes?: string | null },
): Promise<void> {
  await fetchWithTimeout(`${BASE_URL}/api/interview-rounds/${roundId}/outcome`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function recordOffer(
  applicationId: number,
  body: {
    salaryBase?: number | null;
    salaryBonus?: number | null;
    equityValue?: number | null;
    equityType?: string | null;
    signingBonus?: number | null;
    benefitsNotes?: string | null;
    deadline?: string | null;
    decision?: string | null;
    decisionReason?: string | null;
    counterAttempted?: boolean;
    counterResult?: string | null;
  },
): Promise<{ id: number }> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/applications/${applicationId}/offer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

// ── Resume API ────────────────────────────────────────────────────────────

export async function fetchResumes(): Promise<Resume[]> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/resumes`);
  return res.json();
}

export async function uploadResume(
  file: File,
  meta: { name: string; version: string; tags: string[]; roleProfile?: string },
): Promise<Resume> {
  const form = new FormData();
  form.append("file", file);
  form.append("name", meta.name);
  form.append("version", meta.version);
  form.append("tags", meta.tags.join(","));
  if (meta.roleProfile) form.append("role_profile", meta.roleProfile);

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30_000);
  try {
    const res = await fetch(`${BASE_URL}/api/resumes`, {
      method: "POST",
      body: form,
      signal: controller.signal,
    });
    if (!res.ok) {
      let detail = "";
      try { const body = await res.json(); detail = body.detail ?? ""; } catch { /* ignore */ }
      throw new Error(`HTTP ${res.status}${detail ? ` — ${detail}` : " — upload failed"}`);
    }
    return res.json();
  } finally {
    clearTimeout(timer);
  }
}

export async function patchResume(
  resumeId: string,
  body: { name?: string; tags?: string[]; version?: string; roleProfile?: string },
): Promise<Resume> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/resumes/${resumeId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

export async function deleteResume(resumeId: string): Promise<void> {
  await fetchWithTimeout(`${BASE_URL}/api/resumes/${resumeId}`, { method: "DELETE" });
}

export async function matchResumeToJob(
  resumeId: string,
  jobId: string,
  opts?: { jdSkills?: Array<{ name: string; importance?: number }>; jdText?: string; jdRoleProfile?: string },
): Promise<{
  score: number;
  matchedSkills: string[];
  missingSkills: string[];
  atsScore: number;
  confidenceLabel: string;
}> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/resumes/match`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      resumeId,
      jobId,
      jdSkills: opts?.jdSkills ?? [],
      jdText: opts?.jdText ?? "",
      jdRoleProfile: opts?.jdRoleProfile ?? null,
    }),
  });
  return res.json();
}

// ── Skill tracker API ────────────────────────────────────────────────────

export async function fetchSkills(): Promise<TrackedSkill[]> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/skills`);
  return res.json();
}

export async function createSkill(skillName: string): Promise<TrackedSkill> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/skills`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ skillName }),
  });
  return res.json();
}

export async function updateSkillStars(
  skillId: number,
  stars: number,
): Promise<TrackedSkill> {
  const res = await fetchWithTimeout(`${BASE_URL}/api/skills/${skillId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ stars }),
  });
  return res.json();
}

export async function deleteSkill(skillId: number): Promise<void> {
  await fetchWithTimeout(`${BASE_URL}/api/skills/${skillId}`, {
    method: "DELETE",
  });
}

export async function patchOfferDecision(
  offerId: number,
  body: { decision?: string | null; decisionReason?: string | null; counterAttempted?: boolean; counterResult?: string | null },
): Promise<void> {
  await fetchWithTimeout(`${BASE_URL}/api/offers/${offerId}/decision`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}
