import { request } from "./http";
import {
  EMPTY_OUTCOME,
  type ActivityEvent,
  type Draft,
  type DraftKind,
  type Job,
  type JobState,
  type Recommendation,
  type Reminder,
  type Resume,
  type TodayQueueItem,
  type TrackedSkill,
  type WeeklyReview,
} from "./types";

// ── Raw API shapes ────────────────────────────────────────────────────────

interface ApiJob {
  id: string;
  company: string;
  title: string;
  location: string;
  country: string | null;
  salary: string | null;
  workMode: string | null;
  tier: string | null;
  matchScore: number | null;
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
  stage: string | null;
  savedAt: string | null;
  appliedAt: string | null;
  resumeVersion: string | null;
  resumeId?: string | null;
  hidden: boolean;
  position: number;
  outcomeData?: string | null;
  snoozedUntil: string | null;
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

function parseOutcome(raw: string | null | undefined): JobState["outcome"] {
  if (!raw) return null;
  try {
    // Older records lack newer fields.
    return { ...EMPTY_OUTCOME, ...JSON.parse(raw) };
  } catch {
    return null;
  }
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
    outcome: parseOutcome(s.outcomeData),
    snoozedUntil: s.snoozedUntil,
  };
}

// ── API functions ─────────────────────────────────────────────────────────

export async function fetchJobs(): Promise<Job[]> {
  // The newest jobs, plus every job acted on, however old.
  const [recent, tracked] = await Promise.all([
    request<ApiJob[]>("/api/jobs?limit=500"),
    request<ApiJob[]>("/api/jobs?limit=1000&tracked=true"),
  ]);
  const byId = new Map([...recent, ...tracked].map((j) => [j.id, j]));
  return [...byId.values()].map(mapApiJob);
}

export async function fetchApplicationStates(): Promise<Record<string, JobState>> {
  const data = await request<ApiApplicationState[]>("/api/applications");
  return Object.fromEntries(data.map((s) => [s.jobId, mapApiState(s)]));
}

export async function upsertApplicationState(jobId: string, state: JobState): Promise<JobState> {
  return mapApiState(
    await request<ApiApplicationState>("/api/applications", {
      method: "POST",
      json: {
        jobId,
        stage: state.stage,
        savedAt: state.savedAt,
        appliedAt: state.appliedAt,
        resumeVersion: state.resumeVersion,
        resumeId: state.resumeId,
        hidden: state.hidden,
        position: state.position,
        outcomeData: state.outcome ? JSON.stringify(state.outcome) : null,
      },
    }),
  );
}

export async function snoozeJob(jobId: string, until: string | null): Promise<JobState> {
  return mapApiState(
    await request<ApiApplicationState>(`/api/applications/${encodeURIComponent(jobId)}/snooze`, {
      method: "POST",
      json: { until },
    }),
  );
}

export function fetchActivity(): Promise<ActivityEvent[]> {
  return request("/api/activity?limit=20");
}

export function fetchSyncStatus(): Promise<{
  lastSync: string | null;
  jobCount: number;
  newToday: number;
}> {
  return request("/api/sync/status");
}

export async function fetchTodayQueue(limit = 15): Promise<TodayQueueItem[]> {
  const data = await request<ApiTodayQueueItem[]>(`/api/today/queue?limit=${limit}`);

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

// ── Reminders ─────────────────────────────────────────────────────────────

export function fetchDueReminders(): Promise<Reminder[]> {
  return request("/api/reminders");
}

export function createReminder(jobId: string, dueAt: string, note: string): Promise<Reminder> {
  return request("/api/reminders", { method: "POST", json: { jobId, dueAt, note } });
}

export function actOnReminder(
  id: number,
  action: "done" | "dismiss" | "snooze",
  until?: string,
): Promise<Reminder> {
  return request(`/api/reminders/${id}/action`, { method: "POST", json: { action, until } });
}

// ── Email drafts ──────────────────────────────────────────────────────────

export function fetchGmailStatus(): Promise<{ canSend: boolean; reason: string | null }> {
  return request("/api/gmail/status");
}

export function fetchDrafts(): Promise<Draft[]> {
  return request("/api/drafts");
}

export function openDraft(jobId: string, kind: DraftKind): Promise<Draft> {
  return request("/api/drafts", { method: "POST", json: { jobId, kind } });
}

export function editDraft(
  id: number,
  patch: { recipient: string; subject: string; body: string },
): Promise<Draft> {
  return request(`/api/drafts/${id}`, { method: "PATCH", json: patch });
}

export function deleteDraft(id: number): Promise<void> {
  return request(`/api/drafts/${id}`, { method: "DELETE" });
}

export function sendDraft(id: number): Promise<Draft> {
  return request(`/api/drafts/${id}/send`, { method: "POST", timeoutMs: 60_000 });
}

export function resolveDraft(id: number, sent: boolean): Promise<Draft> {
  return request(`/api/drafts/${id}/resolve`, { method: "POST", json: { sent } });
}

// ── Weekly review ─────────────────────────────────────────────────────────

export function fetchWeeklyReview(weekOf?: string): Promise<WeeklyReview> {
  const params = new URLSearchParams({
    tz: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
  });
  if (weekOf) params.set("weekOf", weekOf);
  return request(`/api/review/weekly?${params}`);
}

// ── Resume API ────────────────────────────────────────────────────────────

export function fetchResumes(): Promise<Resume[]> {
  return request("/api/resumes");
}

export function uploadResume(
  file: File,
  meta: { name: string; version: string; tags: string[]; roleProfile?: string },
): Promise<Resume> {
  const form = new FormData();
  form.append("file", file);
  form.append("name", meta.name);
  form.append("version", meta.version);
  form.append("tags", meta.tags.join(","));
  if (meta.roleProfile) form.append("role_profile", meta.roleProfile);
  return request("/api/resumes", { method: "POST", body: form, timeoutMs: 30_000 });
}

export function patchResume(
  resumeId: string,
  body: { name?: string; tags?: string[]; version?: string; roleProfile?: string },
): Promise<Resume> {
  return request(`/api/resumes/${resumeId}`, { method: "PATCH", json: body });
}

export function deleteResume(resumeId: string): Promise<void> {
  return request(`/api/resumes/${resumeId}`, { method: "DELETE" });
}

// ── Skill tracker API ─────────────────────────────────────────────────────

export function fetchSkills(): Promise<TrackedSkill[]> {
  return request("/api/skills");
}

export function createSkill(skillName: string): Promise<TrackedSkill> {
  return request("/api/skills", { method: "POST", json: { skillName } });
}

export function updateSkillStars(skillId: number, stars: number): Promise<TrackedSkill> {
  return request(`/api/skills/${skillId}`, { method: "PATCH", json: { stars } });
}

export function deleteSkill(skillId: number): Promise<void> {
  return request(`/api/skills/${skillId}`, { method: "DELETE" });
}
