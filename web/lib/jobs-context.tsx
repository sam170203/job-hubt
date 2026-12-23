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
import { toast } from "sonner";
import {
  fetchActivity,
  fetchApplicationStates,
  fetchJobs,
  fetchSyncStatus,
  snoozeJob as snoozeJobRequest,
  upsertApplicationState,
} from "./api-client";
import { errorMessage } from "./http";
import {
  type ActivityEvent,
  type Job,
  type JobState,
  type OutcomeData,
  type Stage,
  STAGES,
} from "./types";

const LAST_VISIT_KEY = "jobos:last-visit:v2";

export interface SyncMeta {
  syncedAt: string | null;
  jobCount: number;
  newToday: number;
  newSinceVisit: number;
}

export type SyncStatus = "idle" | "syncing" | "done" | "error";
export type ApiStatus = "loading" | "ok" | "offline";

/** Resolves to true once the server has stored the change. */
type Saved = Promise<boolean>;

interface JobsContextValue {
  jobs: Job[];
  states: Record<string, JobState>;
  activity: ActivityEvent[];
  syncStatus: SyncStatus;
  syncMeta: SyncMeta;
  triggerSync: () => void;
  apiStatus: ApiStatus;
  /** Goes up after every stored change; lists that depend on history reload on it. */
  revision: number;
  noteChange: () => void;
  saveJob: (jobId: string) => Saved;
  openJob: (jobId: string) => void;
  markApplied: (jobId: string, resume?: { id: string; version: string }) => Saved;
  rejectJob: (jobId: string) => Saved;
  unrejectJob: (jobId: string) => Saved;
  snoozeJob: (jobId: string, until: string | null) => Saved;
  updateOutcome: (jobId: string, data: OutcomeData) => Saved;
  /** `index` is the zero-based place in the target column; omit for the end. */
  moveCardToStage: (jobId: string, stage: Stage, index?: number) => Saved;
}

const JobsContext = createContext<JobsContextValue | null>(null);

const BLANK_STATE: JobState = {
  stage: null,
  savedAt: null,
  appliedAt: null,
  hidden: false,
  position: 1,
  resumeVersion: null,
  resumeId: null,
  outcome: null,
  snoozedUntil: null,
};

type States = Record<string, JobState>;

function columnIds(states: States, stage: Stage): string[] {
  return Object.keys(states)
    .filter((id) => states[id].stage === stage)
    .sort((a, b) => states[a].position - states[b].position);
}

function endOf(states: States, stage: Stage): number {
  return Math.max(0, ...columnIds(states, stage).map((id) => states[id].position)) + 1;
}

/** When the previous visit started. Reading it also records this visit. */
function takeLastVisit(): string | null {
  try {
    const last = localStorage.getItem(LAST_VISIT_KEY);
    localStorage.setItem(LAST_VISIT_KEY, new Date().toISOString());
    return last;
  } catch {
    return null; // storage blocked: the counter just stays at zero
  }
}

export function JobsProvider({ children }: { children: React.ReactNode }) {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [states, setStates] = useState<States>({});
  const [activity, setActivity] = useState<ActivityEvent[]>([]);
  const [revision, setRevision] = useState(0);
  const [syncStatus, setSyncStatus] = useState<SyncStatus>("idle");
  const [apiStatus, setApiStatus] = useState<ApiStatus>("loading");
  const [syncMeta, setSyncMeta] = useState<SyncMeta>({
    syncedAt: null,
    jobCount: 0,
    newToday: 0,
    newSinceVisit: 0,
  });

  // `current` is what the screen shows; `confirmed` is what the server stored.
  const current = useRef<States>({});
  const confirmed = useRef<States>({});
  const queues = useRef(new Map<string, Promise<unknown>>());
  const pending = useRef(new Map<string, number>());
  const loading = useRef(false);
  const lastVisit = useRef<string | null | undefined>(undefined);

  const show = useCallback((jobId: string, state: JobState | undefined) => {
    const next = { ...current.current };
    if (state) next[jobId] = state;
    else delete next[jobId];
    current.current = next;
    setStates(next);
  }, []);

  const load = useCallback(async () => {
    if (loading.current) return;
    loading.current = true;
    if (lastVisit.current === undefined) lastVisit.current = takeLastVisit();
    setSyncStatus("syncing");
    try {
      const [jobList, serverStates, status, events] = await Promise.all([
        fetchJobs(),
        fetchApplicationStates(),
        fetchSyncStatus(),
        fetchActivity(),
      ]);
      // Keep edits that are still on their way to the server.
      const merged = { ...serverStates };
      for (const id of pending.current.keys()) {
        if (current.current[id]) merged[id] = current.current[id];
      }
      confirmed.current = serverStates;
      current.current = merged;
      setStates(merged);
      setJobs(jobList);
      setActivity(events);
      const since = lastVisit.current;
      setSyncMeta({
        syncedAt: status.lastSync,
        jobCount: status.jobCount,
        newToday: status.newToday,
        newSinceVisit: since
          ? jobList.filter((j) => j.discoveredAt && j.discoveredAt >= since).length
          : 0,
      });
      setApiStatus("ok");
      setSyncStatus("done");
    } catch {
      setApiStatus("offline");
      setSyncStatus("error");
    } finally {
      loading.current = false;
    }
  }, []);

  useEffect(() => {
    // Deferred so the effect itself does not set state.
    const timer = setTimeout(load, 0);
    return () => clearTimeout(timer);
  }, [load]);

  const noteChange = useCallback(() => {
    setRevision((n) => n + 1);
    fetchActivity().then(setActivity, () => {});
  }, []);

  /**
   * Show `next` at once, then store it. Writes for one job run in order. If one
   * fails, the job goes back to what the server has and the user is told.
   */
  const commit = useCallback(
    (jobId: string, next: JobState, write: () => Promise<JobState>): Saved => {
      show(jobId, next);
      pending.current.set(jobId, (pending.current.get(jobId) ?? 0) + 1);

      const run = async () => {
        let ok = true;
        try {
          confirmed.current = { ...confirmed.current, [jobId]: await write() };
        } catch (err) {
          ok = false;
          toast.error(`Not saved. ${errorMessage(err)}`);
        }
        const left = (pending.current.get(jobId) ?? 1) - 1;
        if (left > 0) {
          pending.current.set(jobId, left);
        } else {
          pending.current.delete(jobId);
          queues.current.delete(jobId);
          show(jobId, confirmed.current[jobId]);
        }
        if (ok) noteChange();
        return ok;
      };
      const result = (queues.current.get(jobId) ?? Promise.resolve()).then(run);
      queues.current.set(jobId, result);
      return result;
    },
    [show, noteChange],
  );

  const change = useCallback(
    (jobId: string, patch: Partial<JobState>): Saved => {
      const next = { ...(current.current[jobId] ?? BLANK_STATE), ...patch };
      return commit(jobId, next, () => upsertApplicationState(jobId, next));
    },
    [commit],
  );

  const saveJob = useCallback(
    async (jobId: string) => {
      if (current.current[jobId]?.stage) return true;
      return change(jobId, {
        stage: "Interested",
        savedAt: new Date().toISOString(),
        position: endOf(current.current, "Interested"),
      });
    },
    [change],
  );

  const openJob = useCallback(
    (jobId: string) => {
      const job = jobs.find((j) => j.id === jobId);
      if (job) window.open(job.url, "_blank", "noopener,noreferrer");
    },
    [jobs],
  );

  const markApplied = useCallback(
    (jobId: string, resume?: { id: string; version: string }) => {
      const now = new Date().toISOString();
      return change(jobId, {
        stage: "Applied",
        savedAt: current.current[jobId]?.savedAt ?? now,
        appliedAt: now,
        position: endOf(current.current, "Applied"),
        ...(resume && { resumeId: resume.id, resumeVersion: resume.version }),
      });
    },
    [change],
  );

  const updateOutcome = useCallback(
    (jobId: string, outcome: OutcomeData) => change(jobId, { outcome }),
    [change],
  );

  const unrejectJob = useCallback((jobId: string) => change(jobId, { hidden: false }), [change]);

  const rejectJob = useCallback(
    async (jobId: string) => {
      const saved = await change(jobId, { hidden: true });
      if (saved) {
        toast(`Skipped → ${jobs.find((j) => j.id === jobId)?.company ?? "job"}`, {
          action: { label: "Undo", onClick: () => void unrejectJob(jobId) },
        });
      }
      return saved;
    },
    [change, jobs, unrejectJob],
  );

  const snoozeJob = useCallback(
    (jobId: string, until: string | null) => {
      const next = { ...(current.current[jobId] ?? BLANK_STATE), snoozedUntil: until };
      return commit(jobId, next, () => snoozeJobRequest(jobId, until));
    },
    [commit],
  );

  const moveCardToStage = useCallback(
    async (jobId: string, stage: Stage, index?: number) => {
      const now = new Date().toISOString();
      const cur = current.current[jobId] ?? BLANK_STATE;
      const move: Partial<JobState> = {
        stage,
        savedAt: cur.savedAt ?? now,
        appliedAt: stage === "Interested" ? cur.appliedAt : (cur.appliedAt ?? now),
      };
      if (index === undefined) {
        return change(jobId, { ...move, position: endOf(current.current, stage) });
      }
      const order = columnIds(current.current, stage).filter((id) => id !== jobId);
      order.splice(index, 0, jobId);
      const writes = order.flatMap((id, i) => {
        const position = i + 1;
        if (id === jobId) return [change(id, { ...move, position })];
        return current.current[id].position === position ? [] : [change(id, { position })];
      });
      return (await Promise.all(writes)).every(Boolean);
    },
    [change],
  );

  const value = useMemo<JobsContextValue>(
    () => ({
      jobs,
      states,
      activity,
      syncStatus,
      syncMeta,
      triggerSync: load,
      apiStatus,
      revision,
      noteChange,
      saveJob,
      openJob,
      markApplied,
      rejectJob,
      unrejectJob,
      snoozeJob,
      updateOutcome,
      moveCardToStage,
    }),
    [
      jobs, states, activity, syncStatus, syncMeta, load, apiStatus, revision, noteChange,
      saveJob, openJob, markApplied, rejectJob, unrejectJob, snoozeJob,
      updateOutcome, moveCardToStage,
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

export function useInboxJobs(showHidden = false) {
  const { jobs, states } = useJobs();
  return jobs
    .filter((j) => !!states[j.id]?.hidden === showHidden)
    .sort((a, b) => {
      const da = a.discoveredAt ?? a.postedAt;
      const db = b.discoveredAt ?? b.postedAt;
      if (da !== db) return db.localeCompare(da);
      return (b.matchScore ?? -1) - (a.matchScore ?? -1);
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

const INTERVIEWING = new Set<Stage>(["Interview", "HR", "Offer"]);

export function useStats() {
  const { jobs, states } = useJobs();
  const today = new Date().toDateString();
  const isToday = (iso: string | null) => !!iso && new Date(iso).toDateString() === today;

  const tracked = jobs.map((j) => states[j.id]).filter((s) => s?.stage);
  const applied = tracked.filter((s) => s.stage !== "Interested");
  const interviews = tracked.filter((s) => INTERVIEWING.has(s.stage!)).length;
  const scores = jobs.flatMap((j) =>
    !states[j.id]?.hidden && j.matchScore !== null ? [j.matchScore] : [],
  );
  return {
    newJobs: jobs.filter((j) => !states[j.id]?.hidden && !states[j.id]?.stage).length,
    appliedToday: applied.filter((s) => isToday(s.appliedAt)).length,
    interviews,
    offers: tracked.filter((s) => s.stage === "Offer").length,
    /** null when there is nothing to average or divide by */
    interviewRate: applied.length ? interviews / applied.length : null,
    matchAvg: scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : null,
    scoredJobs: scores.length,
    activeApplications: applied.filter((s) => s.stage !== "Rejected").length,
  };
}

/** Counts per local day for the last `days` days, oldest first. */
export function countByDay(dates: (string | null | undefined)[], days = 10): number[] {
  const start = new Date();
  start.setHours(0, 0, 0, 0);
  const counts = new Array<number>(days).fill(0);
  for (const iso of dates) {
    if (!iso) continue;
    const day = new Date(iso);
    day.setHours(0, 0, 0, 0);
    // Rounding absorbs the hour gained or lost when the clocks change.
    const ago = Math.round((start.getTime() - day.getTime()) / 86_400_000);
    if (ago >= 0 && ago < days) counts[days - 1 - ago]++;
  }
  return counts;
}
