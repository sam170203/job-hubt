"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, AlertCircle, FileQuestion, CalendarX, TrendingUp } from "lucide-react";
import { toast } from "sonner";
import { useJobs } from "@/lib/jobs-context";
import { useResumes } from "@/lib/hooks/use-resumes";
import { fetchTodayQueue } from "@/lib/api-client";
import { errorMessage } from "@/lib/http";
import { formatWhen } from "@/lib/snooze";
import { ResumeSelectDialog } from "@/components/resumes/resume-select-dialog";
import { ApplyTodayQueue } from "@/components/today/apply-today-queue";
import { RemindersSection } from "@/components/today/reminders-section";
import { WeeklyReviewSection } from "@/components/today/weekly-review";
import { Card, Divider, EmptyRow, LoadError, SectionTitle } from "@/components/today/today-ui";
import { cn } from "@/lib/utils";
import type { Job, Resume, TodayQueueItem } from "@/lib/types";

// ── Section 1: Apply Today ────────────────────────────────────────────────

function ApplyTodaySection() {
  const { states, apiStatus, markApplied, saveJob, openJob, rejectJob, snoozeJob } = useJobs();
  const { resumes } = useResumes();
  const [items, setItems] = useState<TodayQueueItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [applying, setApplying] = useState<Job | null>(null);

  const load = useCallback(
    () =>
      fetchTodayQueue(15).then(
        (rows) => {
          setItems(rows);
          setError(null);
        },
        (err) => setError(errorMessage(err)),
      ),
    [],
  );

  useEffect(() => {
    void load();
  }, [load, apiStatus]);

  // Hide a job as soon as it is handled; it comes back if saving fails or is undone.
  const visible = (items ?? []).filter(({ job, state }) => {
    const now = states[job.id];
    return (
      !now?.hidden &&
      (now?.snoozedUntil ?? null) === (state?.snoozedUntil ?? null) &&
      (now?.stage ?? null) === (state?.stage ?? null)
    );
  });

  const report = async (saved: Promise<boolean>, message: string) => {
    if (await saved) toast.success(message);
  };
  const company = (jobId: string) => items?.find((i) => i.job.id === jobId)?.job.company ?? "job";

  const apply = (resume?: Resume) => {
    if (applying) void report(markApplied(applying.id, resume), `Applied → ${applying.company}`);
    setApplying(null);
  };

  return (
    <Card>
      <SectionTitle
        count={visible.length}
        countTone="green"
        action={
          <Link href="/inbox" className="flex items-center gap-1 text-[10px] text-[var(--text-mute)] hover:text-[var(--text-dim)]">
            Full inbox <ArrowRight className="h-3 w-3" strokeWidth={1.5} />
          </Link>
        }
      >
        Apply Today
      </SectionTitle>

      {error ? (
        <LoadError message={error} onRetry={load} />
      ) : items === null ? (
        <EmptyRow>Loading…</EmptyRow>
      ) : (
        <ApplyTodayQueue
          items={visible}
          onApply={(id) => setApplying(visible.find((i) => i.job.id === id)?.job ?? null)}
          onSave={(id) => void report(saveJob(id), `Saved → ${company(id)}`)}
          onSkip={(id) => void rejectJob(id)}
          onSnooze={(id, until) =>
            void report(snoozeJob(id, until), `Snoozed → ${company(id)} until ${formatWhen(until)}`)
          }
          onOpen={openJob}
        />
      )}

      <ResumeSelectDialog
        open={applying !== null}
        job={applying}
        resumes={resumes}
        onConfirm={(id) => apply(resumes.find((r) => r.id === id))}
        onSkip={() => apply()}
        onClose={() => setApplying(null)}
      />
    </Card>
  );
}

// ── Section 3: Attention Required ────────────────────────────────────────

type AttentionItem = {
  id: string;
  kind: "no_resume" | "interview_gap" | "incomplete_outcome";
  label: string;
  sub: string;
};

function AttentionSection() {
  const { jobs, states } = useJobs();

  const items = useMemo(() => {
    const result: AttentionItem[] = [];

    for (const job of jobs) {
      const s = states[job.id];
      if (!s?.stage) continue;

      // Applied but no resume selected
      if (
        (s.stage === "Applied" || s.stage === "OA" || s.stage === "Interview") &&
        !s.resumeId && !s.resumeVersion
      ) {
        result.push({
          id: `no_resume-${job.id}`,
          kind: "no_resume",
          label: job.company,
          sub: `${s.stage} · no resume linked`,
        });
      }

      // Interview/OA stage with no rounds logged
      if (
        (s.stage === "Interview" || s.stage === "OA") &&
        (!s.outcome?.rounds || s.outcome.rounds.length === 0)
      ) {
        result.push({
          id: `interview_gap-${job.id}`,
          kind: "interview_gap",
          label: job.company,
          sub: `${s.stage} · no rounds recorded`,
        });
      }

      // Rejected with no outcome reason
      if (s.stage === "Rejected" && (!s.outcome || !s.outcome.rejectionType)) {
        result.push({
          id: `incomplete_outcome-${job.id}`,
          kind: "incomplete_outcome",
          label: job.company,
          sub: "Rejected · no reason logged",
        });
      }
    }

    return result.slice(0, 10);
  }, [jobs, states]);

  const iconFor = (kind: AttentionItem["kind"]) => {
    switch (kind) {
      case "no_resume":        return FileQuestion;
      case "interview_gap":    return CalendarX;
      case "incomplete_outcome": return AlertCircle;
    }
  };

  return (
    <Card>
      <SectionTitle
        count={items.length}
        countTone={items.length > 0 ? "red" : "neutral"}
        action={
          <Link href="/tracker" className="text-[10px] text-[var(--text-mute)] hover:text-[var(--text-dim)]">
            Open tracker →
          </Link>
        }
      >
        Attention Required
      </SectionTitle>

      {items.length === 0 ? (
        <EmptyRow>Everything looks good.</EmptyRow>
      ) : (
        <div className="space-y-0">
          {items.map((item, idx) => {
            const Icon = iconFor(item.kind);
            return (
              <div key={item.id}>
                {idx > 0 && <Divider />}
                <div className="flex items-start gap-2.5 py-2">
                  <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--text-mute)]" strokeWidth={1.5} />
                  <div className="min-w-0">
                    <div className="font-mono text-[10.5px] font-medium text-[var(--text-dim)]">
                      {item.label}
                    </div>
                    <div className="mt-0.5 text-[9.5px] text-[var(--text-mute)]">{item.sub}</div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}

// ── Section 4: Upcoming Interviews ────────────────────────────────────────

function InterviewsSection() {
  const { jobs, states } = useJobs();

  const [now] = useState(() => new Date());

  const active = useMemo(() => {
    return jobs
      .filter((j) => {
        const s = states[j.id];
        return s?.stage === "Interview" || s?.stage === "HR" || s?.stage === "OA";
      })
      .map((j) => ({ job: j, state: states[j.id]! }))
      .sort((a, b) => {
        const order: Record<string, number> = { Interview: 0, HR: 1, OA: 2 };
        return (order[a.state.stage ?? ""] ?? 9) - (order[b.state.stage ?? ""] ?? 9);
      });
  }, [jobs, states]);

  return (
    <Card>
      <SectionTitle
        count={active.length}
        countTone={active.length > 0 ? "amber" : "neutral"}
      >
        Upcoming Interviews
      </SectionTitle>

      {active.length === 0 ? (
        <EmptyRow>No active interview rounds.</EmptyRow>
      ) : (
        <div className="space-y-0">
          {active.map(({ job, state }, idx) => {
            const rounds = state.outcome?.rounds ?? [];
            const pending = rounds.filter((r) => r.outcome === "pending");
            const upcoming = pending
              .flatMap((r) => (r.scheduledAt && new Date(r.scheduledAt) > now ? [r.scheduledAt] : []))
              .sort()[0];
            const stageColor =
              state.stage === "HR"
                ? "bg-amber-950/50 text-amber-400"
                : state.stage === "Interview"
                  ? "bg-sky-950/50 text-sky-400"
                  : "bg-[var(--bg-2)] text-[var(--text-dim)]";

            return (
              <div key={job.id}>
                {idx > 0 && <Divider />}
                <div className="py-2">
                  <div className="flex items-center gap-2">
                    <div className="min-w-0 flex-1">
                      <span className="font-mono text-[11px] font-medium text-[var(--cyan)]">
                        {job.company}
                      </span>
                      <span className="ml-1.5 font-mono text-[10px] text-[var(--text-dim)]">
                        {job.title}
                      </span>
                    </div>
                    <span className={cn("shrink-0 rounded-full px-2 py-0.5 font-mono text-[9.5px]", stageColor)}>
                      {state.stage}
                    </span>
                  </div>

                  {upcoming && (
                    <div className="mt-1 font-mono text-[10.5px] text-[var(--amber)]">
                      {formatWhen(upcoming)}
                    </div>
                  )}

                  {rounds.length > 0 ? (
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {rounds.map((r) => (
                        <span
                          key={r.id}
                          className={cn(
                            "rounded border px-1.5 py-px font-mono text-[9px]",
                            r.outcome === "passed"
                              ? "border-green-800/50 text-green-400"
                              : r.outcome === "failed"
                                ? "border-red-800/40 text-red-400/60 line-through"
                                : "border-[var(--border-bright)] text-[var(--text-mute)]",
                          )}
                        >
                          {r.roundType ?? "round"}
                        </span>
                      ))}
                      {pending.length > 0 && (
                        <span className="font-mono text-[9px] text-amber-400">
                          {pending.length} pending
                        </span>
                      )}
                    </div>
                  ) : (
                    <div className="mt-1 font-mono text-[9.5px] text-[var(--text-mute)]">
                      No rounds logged · add in tracker
                    </div>
                  )}

                  {state.outcome?.rejectionNote && (
                    <div className="mt-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 font-mono text-[9.5px] text-[var(--text-mute)]">
                      {state.outcome.rejectionNote}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}

// ── Section 6: Market Pulse ───────────────────────────────────────────────

function MarketPulse() {
  const { jobs, states } = useJobs();
  const [now] = useState(() => Date.now());

  const { topSkills, growingSkills, missingSkills } = useMemo(() => {
    const recentCutoff = now - 7 * 86_400_000;
    const priorCutoff = now - 14 * 86_400_000;

    const recentCount = new Map<string, number>();
    const priorCount = new Map<string, number>();
    const totalCount = new Map<string, number>();

    for (const job of jobs) {
      const ms = new Date(job.discoveredAt ?? job.postedAt).getTime();
      for (const skill of job.skills) {
        totalCount.set(skill, (totalCount.get(skill) ?? 0) + 1);
        if (ms >= recentCutoff) recentCount.set(skill, (recentCount.get(skill) ?? 0) + 1);
        else if (ms >= priorCutoff) priorCount.set(skill, (priorCount.get(skill) ?? 0) + 1);
      }
    }

    const topSkills = [...totalCount.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
      .map(([skill, count]) => ({ skill, count }));

    const growingSkills = [...recentCount.entries()]
      .map(([skill, recent]) => {
        const prior = priorCount.get(skill) ?? 0;
        // From zero there is no percentage; such a skill is simply new.
        const growth = prior === 0 ? null : (recent - prior) / prior;
        return { skill, growth, recent };
      })
      .filter((s) => s.recent >= 2 && (s.growth === null || s.growth > 0))
      .sort((a, b) => (b.growth ?? 0) - (a.growth ?? 0) || b.recent - a.recent)
      .slice(0, 6)
      .map(({ skill, growth }) => ({
        skill,
        label: growth === null ? "new" : `+${Math.round(growth * 100)}%`,
      }));

    const missingMap = new Map<string, number>();
    for (const s of Object.values(states)) {
      if (!s?.outcome?.missingSkills) continue;
      for (const sk of s.outcome.missingSkills.split(",").map((x) => x.trim()).filter(Boolean)) {
        missingMap.set(sk, (missingMap.get(sk) ?? 0) + 1);
      }
    }
    const missingSkills = [...missingMap.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([skill, count]) => ({ skill, count }));

    return { topSkills, growingSkills, missingSkills };
  }, [jobs, states, now]);

  return (
    <Card>
      <SectionTitle>Market Pulse</SectionTitle>

      <div className="space-y-4">
        {/* Top requested skills */}
        <div>
          <div className="mb-2 text-[9.5px] uppercase tracking-wide text-[var(--text-mute)]">
            Most requested
          </div>
          {topSkills.length === 0 ? (
            <EmptyRow>No data</EmptyRow>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {topSkills.map(({ skill, count }) => (
                <div
                  key={skill}
                  className="flex items-center gap-1 rounded border border-[var(--border-bright)] bg-[var(--bg)] px-2 py-0.5 font-mono text-[9.5px]"
                >
                  <span className="text-[var(--text-dim)]">{skill}</span>
                  <span className="text-[9px] text-[var(--text-mute)] tabular-nums">{count}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Fastest growing */}
        {growingSkills.length > 0 && (
          <div>
            <div className="mb-2 flex items-center gap-1 text-[9.5px] uppercase tracking-wide text-[var(--text-mute)]">
              <TrendingUp className="h-3 w-3" strokeWidth={1.5} />
              Fastest growing (7d)
            </div>
            <div className="flex flex-wrap gap-1.5">
              {growingSkills.map(({ skill, label }) => (
                <div
                  key={skill}
                  className="flex items-center gap-1 rounded border border-sky-800/40 bg-sky-950/20 px-2 py-0.5 font-mono text-[9.5px]"
                >
                  <span className="text-sky-400">{skill}</span>
                  <span className="text-[9px] text-sky-400/60 tabular-nums">{label}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Most common missing */}
        {missingSkills.length > 0 && (
          <div>
            <div className="mb-2 text-[9.5px] uppercase tracking-wide text-[var(--text-mute)]">
              Most common gaps (from rejections)
            </div>
            <div className="flex flex-wrap gap-1.5">
              {missingSkills.map(({ skill, count }) => (
                <div
                  key={skill}
                  className="flex items-center gap-1 rounded border border-red-800/40 bg-red-950/20 px-2 py-0.5 font-mono text-[9.5px]"
                >
                  <span className="text-red-400">{skill}</span>
                  <span className="text-[9px] text-red-400/50 tabular-nums">×{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {topSkills.length === 0 && growingSkills.length === 0 && missingSkills.length === 0 && (
          <EmptyRow>Not enough job data yet.</EmptyRow>
        )}
      </div>
    </Card>
  );
}

// ── Page header stats ─────────────────────────────────────────────────────

function PageHeader() {
  const { jobs, states } = useJobs();

  const { inbox, pipeline, today: todayApps } = useMemo(() => {
    const today = new Date().toDateString();
    let inbox = 0, pipeline = 0, todayApps = 0;
    for (const job of jobs) {
      const s = states[job.id];
      if (!s?.hidden && !s?.stage) inbox++;
      if (s?.stage && s.stage !== "Rejected") pipeline++;
      if (s?.appliedAt && new Date(s.appliedAt).toDateString() === today) todayApps++;
    }
    return { inbox, pipeline, today: todayApps };
  }, [jobs, states]);

  const todayStr = new Date().toLocaleDateString("en-US", {
    weekday: "long",
    month: "long",
    day: "numeric",
  });

  return (
    <div className="mb-6 flex items-end justify-between gap-4 border-b border-[var(--border)] pb-4">
      <div>
        <div className="flex items-baseline gap-2">
          <h1 className="font-mono text-[15px] font-medium text-[var(--text)]">Daily Command Center</h1>
          <span className="font-mono text-[11px] text-[var(--text-mute)]">{todayStr}</span>
        </div>
      </div>
      <div className="flex items-center gap-3 font-mono text-[10px] text-[var(--text-mute)]">
        <span>
          <span className="text-[var(--text-dim)]">{inbox}</span> in inbox
        </span>
        <span className="text-[var(--border-bright)]">·</span>
        <span>
          <span className="text-[var(--text-dim)]">{pipeline}</span> in pipeline
        </span>
        <span className="text-[var(--border-bright)]">·</span>
        <span>
          <span className="text-green-400">{todayApps}</span> applied today
        </span>
      </div>
    </div>
  );
}

// ── Main Shell ─────────────────────────────────────────────────────────────

export function TodayShell() {
  return (
    <div className="mx-auto max-w-[1400px] px-4 py-5">
      <PageHeader />

      {/* Primary: Apply Today full-width */}
      <div className="mb-4">
        <ApplyTodaySection />
      </div>

      {/* Secondary row: Reminders | Attention | Interviews */}
      <div className="mb-4 grid gap-4 lg:grid-cols-3">
        <RemindersSection />
        <AttentionSection />
        <InterviewsSection />
      </div>

      {/* Tertiary row: Weekly Review | Market Pulse */}
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <WeeklyReviewSection />
        <MarketPulse />
      </div>
    </div>
  );
}
