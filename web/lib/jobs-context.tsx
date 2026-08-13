"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { SEED_JOBS, SEED_ACTIVITY } from "./seed";
import {
  type ActivityEvent,
  type Job,
  type JobState,
  type OutcomeData,
  type Stage,
  STAGES,
} from "./types";
import {
  fetchJobs,
  fetchApplicationStates,
  fetchSyncStatus,
  upsertApplicationState,
  parseDbId,
} from "./api-client";

// ── Storage keys ──────────────────────────────────────────────────────────

const STATE_KEY = "jobos:state:v1";
const SYNC_KEY  = "jobos:sync:v1";

// ── Persisted shapes ──────────────────────────────────────────────────────

interface PersistedState {
  states: Record<string, JobState>;
  activity: ActivityEvent[];
}

export interface SyncMeta {
  syncedAt: string | null;
  jobCount: number;
  newToday: number;
  newSinceVisit: number;
  lastVisitAt: string | null;
}

export type SyncStatus = "idle" | "syncing" | "done" | "error";
export type ApiStatus = "loading" | "ok" | "offline";

// ── Context value ─────────────────────────────────────────────────────────

interface JobsContextValue {
  jobs: Job[];
  states: Record<string, JobState>;
  activity: ActivityEvent[];
  // sync
  syncStatus: SyncStatus;
  syncMeta: SyncMeta;
  triggerSync: () => void;
  // api
  apiStatus: ApiStatus;
  // mutations
  saveJob: (jobId: string) => void;
  openJob: (jobId: string) => void;
  markApplied: (jobId: string, resumeId?: string) => void;
  rejectJob: (jobId: string) => void;
  unrejectJob: (jobId: string) => void;
  toggleApplied: (jobId: string) => void;
  updateOutcome: (jobId: string, data: OutcomeData) => void;
  moveCardToStage: (jobId: string, stage: Stage, position?: number) => void;
  reorderInStage: (jobIds: string[], stage: Stage) => void;
  reseed: () => void;
}

const JobsContext = createContext<JobsContextValue | null>(null);

// ── Helpers ───────────────────────────────────────────────────────────────

function blankState(): JobState {
  return {
    stage: null,
    savedAt: null,
    appliedAt: null,
    hidden: false,
    position: 1,
    resumeVersion: null,
    resumeId: null,
    outcome: null,
  };
}

function initialStates(): Record<string, JobState> {
  const states: Record<string, JobState> = {};
  for (const j of SEED_JOBS) states[j.id] = blankState();

  const preseed: Array<[string, Stage, string, string | null]> = [
    ["anthropic-002", "Applied",    "2026-06-10T00:14:00Z", "v2"],
    ["stripe-003",    "Applied",    "2026-06-09T11:00:00Z", "v2"],
    ["modal-014",     "Applied",    "2026-06-09T21:50:00Z", "v1"],
    ["cursor-018",    "Interested", "2026-06-09T18:42:00Z", null],
    ["warp-023",      "Interested", "2026-06-09T17:14:00Z", null],
    ["openai-001",    "OA",         "2026-06-08T19:55:00Z", "v2"],
    ["perplexity-015","OA",         "2026-06-07T12:00:00Z", "v1"],
    ["vercel-004",    "Interview",  "2026-06-05T22:08:00Z", "v3"],
    ["huggingface-016","Interview", "2026-06-07T14:00:00Z", "v2"],
    ["linear-005",    "HR",         "2026-06-07T08:30:00Z", "v2"],
    ["ramp-009",      "Offer",      "2026-06-06T16:00:00Z", "v2"],
    ["atlassian-008", "Rejected",   "2026-06-04T10:00:00Z", "v1"],
    ["loom-024",      "Rejected",   "2026-06-02T17:30:00Z", "v1"],
  ];
  let pos = 1;
  for (const [id, stage, when, resumeVersion] of preseed) {
    if (!states[id]) continue;
    states[id] = {
      stage,
      savedAt: when,
      appliedAt: stage === "Interested" ? null : when,
      hidden: false,
      position: pos++,
      resumeVersion,
      resumeId: null,
      outcome: null,
    };
  }
  return states;
}

function initialActivity(): ActivityEvent[] {
  return SEED_ACTIVITY.map((e) => ({
    id: e.id,
    ts: e.ts,
    kind: e.kind as ActivityEvent["kind"],
    jobId: e.jobId,
    label: e.label,
  }));
}

function defaultSyncMeta(): SyncMeta {
  return {
    syncedAt: null,
    jobCount: 0,
    newToday: 0,
    newSinceVisit: 0,
    lastVisitAt: null,
  };
}

// ── Provider ──────────────────────────────────────────────────────────────

export function JobsProvider({ children }: { children: React.ReactNode }) {
  const [states, setStates]           = useState<Record<string, JobState>>(initialStates);
  const [activity, setActivity]       = useState<ActivityEvent[]>(initialActivity);
  const [apiJobs, setApiJobs]         = useState<Job[] | null>(null);
  const [syncStatus, setSyncStatus]   = useState<SyncStatus>("idle");
  const [syncMeta, setSyncMeta]       = useState<SyncMeta>(defaultSyncMeta);
  const [apiStatus, setApiStatus]     = useState<ApiStatus>("loading");
  const hydrated = useRef(false);

  // ── Hydrate from localStorage ──────────────────────────────────────────
  useEffect(() => {
    let cancelled = false;
    queueMicrotask(() => {
      if (cancelled) return;
      try {
        const raw = localStorage.getItem(STATE_KEY);
        if (raw) {
          const parsed: PersistedState = JSON.parse(raw);
          if (parsed?.states) setStates({ ...initialStates(), ...parsed.states });
          if (parsed?.activity) setActivity(parsed.activity);
        }
      } catch { /* ignore */ }

      try {
        const raw = localStorage.getItem(SYNC_KEY);
        if (raw) {
          const meta: SyncMeta = JSON.parse(raw);
          setSyncMeta({ ...meta, lastVisitAt: new Date().toISOString() });
        }
      } catch { /* ignore */ }

      hydrated.current = true;
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // ── Persist job states + activity ──────────────────────────────────────
  useEffect(() => {
    if (!hydrated.current) return;
    try {
      localStorage.setItem(STATE_KEY, JSON.stringify({ states, activity }));
    } catch { /* quota / private mode */ }
  }, [states, activity]);

  // ── Persist sync meta ──────────────────────────────────────────────────
  useEffect(() => {
    if (!hydrated.current) return;
    try {
      localStorage.setItem(SYNC_KEY, JSON.stringify(syncMeta));
    } catch { /* quota */ }
  }, [syncMeta]);

  // ── Load from API ──────────────────────────────────────────────────────
  const loadFromApi = useCallback(async () => {
    if (syncStatus === "syncing") return;
    setSyncStatus("syncing");
    try {
      const [jobs, apiStates, statusData] = await Promise.all([
        fetchJobs({ limit: 500 }),
        fetchApplicationStates(),
        fetchSyncStatus(),
      ]);

      setApiJobs(jobs);

      // Merge API states: "db:" prefixed jobs get API state, seeds stay from localStorage
      setStates((prev) => {
        const next = { ...prev };
        // Ensure every API job has at least a blank state
        for (const j of jobs) {
          if (!next[j.id]) next[j.id] = blankState();
        }
        // Override "db:" states with API data
        for (const [jobId, s] of Object.entries(apiStates)) {
          next[jobId] = s;
        }
        return next;
      });

      const now = new Date().toISOString();
      setSyncMeta((prev) => ({
        syncedAt: statusData.lastSync ?? now,
        jobCount: statusData.jobCount,
        newToday: statusData.newToday,
        newSinceVisit: jobs.filter(
          (j) => j.discoveredAt && prev.lastVisitAt && j.discoveredAt >= prev.lastVisitAt,
        ).length,
        lastVisitAt: prev.lastVisitAt ?? now,
      }));

      setApiStatus("ok");
      setSyncStatus("done");
    } catch {
      setApiStatus("offline");
      setSyncStatus("error");
    }
  }, [syncStatus]);

  // ── Auto-load on mount (background) ───────────────────────────────────
  useEffect(() => {
    const timer = setTimeout(() => {
      loadFromApi();
    }, 600); // slight delay so UI renders first
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const triggerSync = useCallback(() => {
    loadFromApi();
  }, [loadFromApi]);

  // ── Derived job list ───────────────────────────────────────────────────
  // When API has returned jobs, use those exclusively (no seeds mixed in)
  const jobs = useMemo(() => apiJobs ?? SEED_JOBS, [apiJobs]);

  // ── Activity helper ────────────────────────────────────────────────────
  const pushActivity = useCallback((ev: Omit<ActivityEvent, "id" | "ts">) => {
    setActivity((prev) => {
      const e: ActivityEvent = {
        ...ev,
        id: `ev-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`,
        ts: new Date().toISOString(),
      };
      return [e, ...prev].slice(0, 50);
    });
  }, []);

  const nextPosition = useCallback(
    (stage: Stage, current: Record<string, JobState>) => {
      let max = 0;
      for (const s of Object.values(current)) {
        if (s.stage === stage && s.position > max) max = s.position;
      }
      return max + 1;
    },
    [],
  );

  // ── API write helper ───────────────────────────────────────────────────
  const apiWrite = useCallback(
    (jobId: string, newState: JobState) => {
      if (apiStatus === "ok" && parseDbId(jobId) !== null) {
        // fire-and-forget, don't block UI
        upsertApplicationState(jobId, newState).catch(() => {/* silent */});
      }
    },
    [apiStatus],
  );

  // ── Mutations ──────────────────────────────────────────────────────────
  const saveJob = useCallback(
    (jobId: string) => {
      let nextState: JobState | null = null;
      setStates((prev) => {
        const cur = prev[jobId];
        if (!cur || cur.stage) return prev;
        const s: JobState = {
          ...cur,
          stage: "Interested",
          savedAt: new Date().toISOString(),
          position: nextPosition("Interested", prev),
          resumeVersion: null,
        };
        nextState = s;
        return { ...prev, [jobId]: s };
      });
      const job = jobs.find((j) => j.id === jobId);
      if (job) {
        pushActivity({ kind: "saved", jobId, toStage: "Interested", label: `Saved → ${job.company} · ${job.title}` });
      }
      if (nextState) apiWrite(jobId, nextState);
    },
    [nextPosition, pushActivity, jobs, apiWrite],
  );

  const openJob = useCallback(
    (jobId: string) => {
      const job = jobs.find((j) => j.id === jobId);
      if (job && typeof window !== "undefined") {
        window.open(job.url, "_blank", "noopener,noreferrer");
      }
    },
    [jobs],
  );

  const markApplied = useCallback(
    (jobId: string, resumeId?: string) => {
      const now = new Date().toISOString();
      let nextState: JobState | null = null;
      setStates((prev) => {
        const cur = prev[jobId];
        if (!cur) return prev;
        const s: JobState = {
          ...cur,
          stage: "Applied",
          savedAt: cur.savedAt ?? now,
          appliedAt: now,
          position: nextPosition("Applied", prev),
          resumeVersion: cur.resumeVersion ?? "v1",
          resumeId: resumeId ?? cur.resumeId ?? null,
        };
        nextState = s;
        return { ...prev, [jobId]: s };
      });
      const job = jobs.find((j) => j.id === jobId);
      if (job) {
        pushActivity({ kind: "applied", jobId, toStage: "Applied", label: `Applied → ${job.company} · ${job.title}` });
      }
      if (nextState) apiWrite(jobId, nextState);
    },
    [nextPosition, pushActivity, jobs, apiWrite],
  );

  const toggleApplied = useCallback(
    (jobId: string) => {
      setStates((prev) => {
        const cur = prev[jobId];
        if (!cur) return prev;
        let s: JobState;
        if (cur.stage === "Applied") {
          s = { ...cur, stage: cur.savedAt ? "Interested" : null, appliedAt: null };
        } else {
          const now = new Date().toISOString();
          s = {
            ...cur,
            stage: "Applied",
            appliedAt: now,
            savedAt: cur.savedAt ?? now,
            position: nextPosition("Applied", prev),
          };
        }
        apiWrite(jobId, s);
        return { ...prev, [jobId]: s };
      });
    },
    [nextPosition, apiWrite],
  );

  const updateOutcome = useCallback(
    (jobId: string, data: OutcomeData) => {
      let nextState: JobState | null = null;
      setStates((prev) => {
        const cur = prev[jobId];
        if (!cur) return prev;
        const s: JobState = { ...cur, outcome: data };
        nextState = s;
        return { ...prev, [jobId]: s };
      });
      if (nextState) apiWrite(jobId, nextState);
    },
    [apiWrite],
  );

  const rejectJob = useCallback(
    (jobId: string) => {
      setStates((prev) => {
        const cur = prev[jobId];
        if (!cur) return prev;
        const s: JobState = { ...cur, hidden: true };
        apiWrite(jobId, s);
        return { ...prev, [jobId]: s };
      });
      const job = jobs.find((j) => j.id === jobId);
      if (job) {
        pushActivity({ kind: "rejected", jobId, label: `Hidden → ${job.company} · ${job.title}` });
      }
    },
    [pushActivity, jobs, apiWrite],
  );

  const unrejectJob = useCallback((jobId: string) => {
    setStates((prev) => {
      const cur = prev[jobId];
      if (!cur) return prev;
      const s: JobState = { ...cur, hidden: false };
      apiWrite(jobId, s);
      return { ...prev, [jobId]: s };
    });
  }, [apiWrite]);

  const moveCardToStage = useCallback(
    (jobId: string, stage: Stage, position?: number) => {
      setStates((prev) => {
        const cur = prev[jobId];
        if (!cur) return prev;
        const fromStage = cur.stage;
        const pos = position ?? nextPosition(stage, prev);
        const stamps: Partial<JobState> = {};
        if (stage !== "Interested" && !cur.appliedAt) {
          stamps.appliedAt = new Date().toISOString();
        }
        const next: JobState = {
          ...cur,
          ...stamps,
          stage,
          position: pos,
          savedAt: cur.savedAt ?? new Date().toISOString(),
        };
        apiWrite(jobId, next);
        if (fromStage !== stage) {
          setTimeout(() => {
            const job = jobs.find((j) => j.id === jobId);
            if (job) {
              pushActivity({ kind: "stage_changed", jobId, fromStage, toStage: stage, label: `${job.company} · ${job.title} → ${stage}` });
            }
          }, 0);
        }
        return { ...prev, [jobId]: next };
      });
    },
    [nextPosition, pushActivity, jobs, apiWrite],
  );

  const reorderInStage = useCallback((jobIds: string[], stage: Stage) => {
    setStates((prev) => {
      const next = { ...prev };
      jobIds.forEach((id, idx) => {
        const cur = next[id];
        if (!cur) return;
        next[id] = { ...cur, stage, position: idx + 1 };
      });
      return next;
    });
  }, []);

  const reseed = useCallback(() => {
    try { localStorage.removeItem(STATE_KEY); } catch {}
    try { localStorage.removeItem(SYNC_KEY); } catch {}
    setStates(initialStates());
    setActivity(initialActivity());
    setApiJobs(null);
    setSyncMeta(defaultSyncMeta());
    setSyncStatus("idle");
    setApiStatus("loading");
  }, []);

  const value = useMemo<JobsContextValue>(
    () => ({
      jobs,
      states,
      activity,
      syncStatus,
      syncMeta,
      triggerSync,
      apiStatus,
      saveJob,
      openJob,
      markApplied,
      rejectJob,
      unrejectJob,
      toggleApplied,
      updateOutcome,
      moveCardToStage,
      reorderInStage,
      reseed,
    }),
    [
      jobs, states, activity,
      syncStatus, syncMeta, triggerSync,
      apiStatus,
      saveJob, openJob, markApplied, rejectJob, unrejectJob,
      toggleApplied, updateOutcome, moveCardToStage, reorderInStage, reseed,
    ],
  );

  return <JobsContext.Provider value={value}>{children}</JobsContext.Provider>;
}

// ── Hooks ─────────────────────────────────────────────────────────────────

export function useJobs() {
  const ctx = useContext(JobsContext);
  if (!ctx) throw new Error("useJobs must be used inside <JobsProvider>");
  return ctx;
}

export function useInboxJobs() {
  const { jobs, states } = useJobs();
  return jobs
    .filter((j) => !states[j.id]?.hidden)
    .sort((a, b) => {
      const da = a.discoveredAt ?? a.postedAt;
      const db = b.discoveredAt ?? b.postedAt;
      if (da !== db) return db.localeCompare(da);
      return b.matchScore - a.matchScore;
    });
}

export function useTrackerByStage() {
  const { jobs, states } = useJobs();
  const byStage: Record<Stage, Job[]> = {
    Interested: [], Applied: [], OA: [], Interview: [], HR: [], Offer: [], Rejected: [],
  };
  const positions = new Map<string, number>();
  for (const j of jobs) {
    const s = states[j.id];
    if (s?.stage) {
      byStage[s.stage].push(j);
      positions.set(j.id, s.position);
    }
  }
  for (const stage of STAGES) {
    byStage[stage].sort((a, b) => (positions.get(a.id) ?? 0) - (positions.get(b.id) ?? 0));
  }
  return byStage;
}

export function useStats() {
  const { jobs, states, activity } = useJobs();
  const visible = jobs.filter((j) => !states[j.id]?.hidden);
  let interviews = 0, offers = 0, appliedToday = 0;
  const today = new Date().toISOString().slice(0, 10);
  for (const j of jobs) {
    const s = states[j.id];
    if (!s?.stage) continue;
    if (s.stage === "Interview" || s.stage === "HR" || s.stage === "Offer") interviews++;
    if (s.stage === "Offer") offers++;
    if (s.appliedAt && s.appliedAt.slice(0, 10) === today) appliedToday++;
  }
  const applied = Object.values(states).filter(
    (s) => s?.stage && s.stage !== "Interested" && s.stage !== "Rejected",
  ).length;
  const interviewRate = applied ? interviews / Math.max(applied, 1) : 0;
  const matchAvg =
    visible.reduce((acc, j) => acc + j.matchScore, 0) / Math.max(visible.length, 1);
  return {
    newJobs: jobs.filter((j) => !states[j.id]?.hidden && !states[j.id]?.stage).length,
    appliedToday,
    inTracker: Object.values(states).filter((s) => s?.stage).length,
    interviews,
    offers,
    interviewRate,
    matchAvg,
    activityCount: activity.length,
    totalApplications: applied + offers,
  };
}
