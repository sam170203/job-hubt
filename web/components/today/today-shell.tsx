"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import {
  ExternalLink,
  Bookmark,
  CheckSquare,
  Copy,
  Check,
  ArrowRight,
  AlertCircle,
  Clock,
  FileQuestion,
  CalendarX,
  TrendingUp,
} from "lucide-react";
import { toast } from "sonner";
import { useJobs } from "@/lib/jobs-context";
import { useResumes } from "@/lib/hooks/use-resumes";
import { getBestMatch } from "@/lib/resume-scoring";
import { FreshnessBadge } from "@/components/term/freshness-badge";
import { cn } from "@/lib/utils";
import type { Job, JobState } from "@/lib/types";

// ── Utils ──────────────────────────────────────────────────────────────────

function daysSince(iso: string | null | undefined): number {
  if (!iso) return 999;
  return Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000));
}

function computeAps(job: Job): number {
  const days = daysSince(job.discoveredAt ?? job.postedAt);
  const fresh =
    days === 0 ? 1.0
    : days <= 1 ? 0.85
    : days <= 3 ? 0.6
    : days <= 7 ? 0.3
    : 0.0;
  return job.matchScore * 0.7 + fresh * 0.3;
}

function followUpTemplate(job: Job, state: JobState): string {
  const days = daysSince(state.appliedAt);
  const topSkill = job.skills[0] ?? "engineering";
  return `Subject: Following up – ${job.title} at ${job.company}

Hi ${job.company} Recruiting Team,

I wanted to follow up on my application for the ${job.title} role, submitted ${days} days ago. I remain very interested in this opportunity and believe my background in ${topSkill} is a strong match.

Please let me know if you need anything additional from me, or if there's a timeline I should be aware of.

Thank you for your time.`;
}

// ── Primitives ─────────────────────────────────────────────────────────────

function SectionTitle({
  children,
  count,
  countTone = "neutral",
  action,
}: {
  children: React.ReactNode;
  count?: number;
  countTone?: "green" | "amber" | "red" | "blue" | "neutral";
  action?: React.ReactNode;
}) {
  const badgeClass = {
    green:   "bg-green-950/60 text-green-400 ring-1 ring-green-800/50",
    amber:   "bg-amber-950/60 text-amber-400 ring-1 ring-amber-800/50",
    red:     "bg-red-950/60   text-red-400   ring-1 ring-red-800/50",
    blue:    "bg-sky-950/60   text-sky-400   ring-1 ring-sky-800/50",
    neutral: "bg-[var(--bg-2)] text-[var(--text-dim)] ring-1 ring-[var(--border-bright)]",
  }[countTone];

  return (
    <div className="mb-3 flex items-center gap-2">
      <h2 className="text-[11px] font-medium tracking-wide text-[var(--text-dim)] uppercase">
        {children}
      </h2>
      {count !== undefined && (
        <span className={cn("rounded-full px-1.5 py-0.5 font-mono text-[10px] tabular-nums", badgeClass)}>
          {count}
        </span>
      )}
      {action && <div className="ml-auto">{action}</div>}
    </div>
  );
}

function Card({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={cn("rounded-md border border-[var(--border)] bg-[var(--bg-1)] p-4", className)}>
      {children}
    </div>
  );
}

function EmptyRow({ children }: { children: React.ReactNode }) {
  return (
    <div className="py-5 text-center text-[11px] text-[var(--text-mute)]">{children}</div>
  );
}

function Divider() {
  return <div className="my-0.5 h-px bg-[var(--border-dim)]" />;
}

// ── Stat chip used in Weekly Progress ─────────────────────────────────────

function StatChip({
  label,
  value,
  sub,
  tone = "neutral",
}: {
  label: string;
  value: number | string;
  sub?: string;
  tone?: "green" | "amber" | "blue" | "neutral";
}) {
  const valueClass = {
    green:   "text-green-400",
    amber:   "text-amber-400",
    blue:    "text-sky-400",
    neutral: "text-[var(--text)]",
  }[tone];

  return (
    <div className="flex flex-col gap-0.5 rounded-md border border-[var(--border)] bg-[var(--bg)] px-3 py-2.5">
      <span className="text-[10px] text-[var(--text-mute)]">{label}</span>
      <span className={cn("font-mono text-[22px] font-medium leading-none tabular-nums", valueClass)}>
        {value}
      </span>
      {sub && <span className="text-[9.5px] text-[var(--text-mute)]">{sub}</span>}
    </div>
  );
}

// ── Copy button ────────────────────────────────────────────────────────────

function CopyButton({ text, label = "copy" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <button
      onClick={handleCopy}
      className="flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-[var(--text-mute)] transition-colors hover:bg-[var(--bg-2)] hover:text-[var(--text-dim)]"
    >
      {copied ? (
        <Check className="h-3 w-3 text-green-400" strokeWidth={1.5} />
      ) : (
        <Copy className="h-3 w-3" strokeWidth={1.5} />
      )}
      {copied ? "copied" : label}
    </button>
  );
}

// ── Section 1: Top Opportunities ──────────────────────────────────────────

function OpportunitiesSection() {
  const { jobs, states, markApplied, saveJob, openJob } = useJobs();
  const { resumes } = useResumes();

  const ranked = useMemo(() => {
    return jobs
      .filter((j) => {
        const s = states[j.id];
        return !s?.hidden && !s?.stage;
      })
      .map((j) => ({
        job: j,
        aps: computeAps(j),
        bestMatch: getBestMatch(resumes, j),
      }))
      .sort((a, b) => b.aps - a.aps)
      .slice(0, 15);
  }, [jobs, states, resumes]);

  if (ranked.length === 0) {
    return (
      <Card>
        <SectionTitle count={0}>Top Opportunities</SectionTitle>
        <EmptyRow>Inbox is clear — no unhandled jobs.</EmptyRow>
      </Card>
    );
  }

  return (
    <Card>
      <SectionTitle
        count={ranked.length}
        countTone="green"
        action={
          <Link href="/inbox" className="flex items-center gap-1 text-[10px] text-[var(--text-mute)] hover:text-[var(--text-dim)]">
            Full inbox <ArrowRight className="h-3 w-3" strokeWidth={1.5} />
          </Link>
        }
      >
        Top Opportunities
      </SectionTitle>

      {/* column headers */}
      <div className="mb-1.5 grid grid-cols-[1.5rem_1fr_3.5rem_3rem_auto] items-center gap-2 px-0.5 text-[9px] uppercase tracking-wide text-[var(--text-mute)]">
        <span>#</span>
        <span>Company / Role</span>
        <span className="text-right">APS</span>
        <span className="text-right">CV</span>
        <span />
      </div>

      <div className="divide-y divide-[var(--border-dim)]">
        {ranked.map(({ job, aps, bestMatch }, i) => (
          <div key={job.id} className="group grid grid-cols-[1.5rem_1fr_3.5rem_3rem_auto] items-center gap-2 py-2">
            {/* rank */}
            <span className="font-mono text-[9.5px] text-[var(--text-mute)]">
              {String(i + 1).padStart(2, "0")}
            </span>

            {/* company + role */}
            <div className="min-w-0">
              <div className="flex items-baseline gap-1.5">
                <span className="font-mono text-[11px] font-medium text-[var(--cyan)]">
                  {job.company}
                </span>
                <span className="truncate font-mono text-[10.5px] text-[var(--text-dim)]">
                  {job.title}
                </span>
              </div>
              <div className="mt-0.5 flex items-center gap-1.5">
                <FreshnessBadge discoveredAt={job.discoveredAt} />
                <span className="text-[9px] text-[var(--text-mute)]">
                  {job.workMode === "remote" ? (
                    <span className="text-green-400/70">remote</span>
                  ) : (
                    job.workMode
                  )}
                </span>
                {job.salary && (
                  <span className="text-[9px] text-[var(--text-mute)]">· {job.salary}</span>
                )}
              </div>
            </div>

            {/* APS */}
            <span className="text-right font-mono text-[10.5px] tabular-nums text-[var(--text-dim)]">
              {Math.round(aps * 100)}
            </span>

            {/* CV match */}
            <span
              className={cn(
                "text-right font-mono text-[10.5px] tabular-nums",
                bestMatch === null
                  ? "text-[var(--text-mute)]"
                  : bestMatch.score >= 70
                    ? "text-green-400"
                    : bestMatch.score >= 40
                      ? "text-amber-400"
                      : "text-[var(--text-dim)]",
              )}
            >
              {bestMatch ? `${bestMatch.score}%` : "—"}
            </span>

            {/* actions */}
            <div className="flex items-center gap-1 opacity-0 transition-opacity group-hover:opacity-100">
              <button
                onClick={() => openJob(job.id)}
                title="Open ATS"
                className="rounded p-1 text-[var(--text-mute)] transition-colors hover:bg-[var(--bg-2)] hover:text-[var(--text-dim)]"
              >
                <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.5} />
              </button>
              <button
                onClick={() => { saveJob(job.id); toast.success(`Saved → ${job.company}`); }}
                title="Save"
                className="rounded p-1 text-[var(--text-mute)] transition-colors hover:bg-[var(--bg-2)] hover:text-[var(--text-dim)]"
              >
                <Bookmark className="h-3.5 w-3.5" strokeWidth={1.5} />
              </button>
              <button
                onClick={() => { markApplied(job.id); toast.success(`Applied → ${job.company}`); }}
                title="Mark applied"
                className="rounded p-1 text-[var(--text-mute)] transition-colors hover:bg-[var(--bg-2)] hover:text-green-400"
              >
                <CheckSquare className="h-3.5 w-3.5" strokeWidth={1.5} />
              </button>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ── Section 2: Follow-Ups Due ─────────────────────────────────────────────

function FollowUpSection() {
  const { jobs, states } = useJobs();
  const [previewId, setPreviewId] = useState<string | null>(null);

  const followUps = useMemo(() => {
    return jobs
      .filter((j) => {
        const s = states[j.id];
        return s?.stage === "Applied" && s.appliedAt && daysSince(s.appliedAt) >= 7;
      })
      .map((j) => ({
        job: j,
        state: states[j.id]!,
        days: daysSince(states[j.id]?.appliedAt),
      }))
      .sort((a, b) => b.days - a.days);
  }, [jobs, states]);

  return (
    <Card>
      <SectionTitle
        count={followUps.length}
        countTone={followUps.length > 0 ? "amber" : "neutral"}
      >
        Follow-Ups Due
      </SectionTitle>

      {followUps.length === 0 ? (
        <EmptyRow>All applications within 7 days.</EmptyRow>
      ) : (
        <div className="space-y-0">
          {followUps.map(({ job, state, days }, idx) => {
            const template = followUpTemplate(job, state);
            const isPreview = previewId === job.id;
            const priority = days >= 21 ? "high" : days >= 14 ? "medium" : "low";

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
                    <span
                      className={cn(
                        "shrink-0 rounded-full px-2 py-0.5 font-mono text-[9.5px] tabular-nums",
                        priority === "high"
                          ? "bg-red-950/50 text-red-400"
                          : priority === "medium"
                            ? "bg-amber-950/50 text-amber-400"
                            : "bg-[var(--bg-2)] text-[var(--text-mute)]",
                      )}
                    >
                      {days}d
                    </span>
                  </div>

                  <div className="mt-1.5 flex items-center gap-0.5">
                    <button
                      onClick={() => setPreviewId(isPreview ? null : job.id)}
                      className="flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-[var(--text-mute)] transition-colors hover:bg-[var(--bg-2)] hover:text-[var(--text-dim)]"
                    >
                      {isPreview ? "hide" : "preview"}
                    </button>
                    <CopyButton text={template} label="copy" />
                    <a
                      href={`mailto:?subject=${encodeURIComponent(`Following up – ${job.title} at ${job.company}`)}&body=${encodeURIComponent(template)}`}
                      className="flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-[var(--text-mute)] transition-colors hover:bg-[var(--bg-2)] hover:text-[var(--text-dim)]"
                    >
                      open draft
                    </a>
                  </div>

                  {isPreview && (
                    <div className="mt-2 rounded border border-[var(--border)] bg-[var(--bg)] p-2.5 font-mono text-[9.5px] leading-relaxed text-[var(--text-dim)] whitespace-pre-wrap">
                      {template}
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

// ── Section 3: Attention Required ────────────────────────────────────────

type AttentionItem = {
  id: string;
  kind: "stale" | "no_resume" | "interview_gap" | "incomplete_outcome";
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

      // Applications waiting > 7 days with no follow-up logged
      if (s.stage === "Applied" && s.appliedAt && daysSince(s.appliedAt) >= 7) {
        result.push({
          id: `stale-${job.id}`,
          kind: "stale",
          label: job.company,
          sub: `Applied ${daysSince(s.appliedAt)}d ago · no update`,
        });
      }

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
      case "stale":            return Clock;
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

// ── Section 5: Weekly Progress ────────────────────────────────────────────

function WeeklyProgress() {
  const { jobs, states } = useJobs();
  const [now] = useState(() => Date.now());

  const stats = useMemo(() => {
    const weekAgo = now - 7 * 86_400_000;

    let appliedThisWeek = 0;
    let interviewsActive = 0;
    let offers = 0;
    let totalApplied = 0;
    let totalResponded = 0;

    for (const job of jobs) {
      const s = states[job.id];
      if (!s?.stage) continue;

      if (s.appliedAt && new Date(s.appliedAt).getTime() >= weekAgo) {
        appliedThisWeek++;
      }

      if (
        s.stage === "Applied" ||
        s.stage === "OA" ||
        s.stage === "Interview" ||
        s.stage === "HR" ||
        s.stage === "Offer" ||
        s.stage === "Rejected"
      ) {
        totalApplied++;
      }

      if (
        s.stage === "OA" ||
        s.stage === "Interview" ||
        s.stage === "HR" ||
        s.stage === "Offer" ||
        s.stage === "Rejected"
      ) {
        totalResponded++;
      }

      if (s.stage === "Interview" || s.stage === "HR") interviewsActive++;
      if (s.stage === "Offer") offers++;
    }

    const responseRate = totalApplied > 0 ? Math.round((totalResponded / totalApplied) * 100) : 0;

    return { appliedThisWeek, interviewsActive, offers, responseRate };
  }, [jobs, states, now]);

  return (
    <Card>
      <SectionTitle>Weekly Progress</SectionTitle>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <StatChip
          label="Applied this week"
          value={stats.appliedThisWeek}
          tone="green"
        />
        <StatChip
          label="Active interviews"
          value={stats.interviewsActive}
          tone="amber"
          sub="Interview + HR"
        />
        <StatChip
          label="Offers"
          value={stats.offers}
          tone={stats.offers > 0 ? "green" : "neutral"}
        />
        <StatChip
          label="Response rate"
          value={`${stats.responseRate}%`}
          sub="responded ÷ applied"
          tone={stats.responseRate >= 20 ? "green" : stats.responseRate >= 10 ? "amber" : "neutral"}
        />
      </div>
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
        const growth = prior === 0 ? recent : (recent - prior) / prior;
        return { skill, growth, recent };
      })
      .filter((s) => s.recent >= 2)
      .sort((a, b) => b.growth - a.growth)
      .slice(0, 6)
      .map(({ skill, growth }) => ({
        skill,
        growthPct: Math.round(growth * 100),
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
              {growingSkills.map(({ skill, growthPct }) => (
                <div
                  key={skill}
                  className="flex items-center gap-1 rounded border border-sky-800/40 bg-sky-950/20 px-2 py-0.5 font-mono text-[9.5px]"
                >
                  <span className="text-sky-400">{skill}</span>
                  {growthPct > 0 && (
                    <span className="text-[9px] text-sky-400/60 tabular-nums">+{growthPct}%</span>
                  )}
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
    const todayStr = new Date().toISOString().slice(0, 10);
    let inbox = 0, pipeline = 0, todayApps = 0;
    for (const job of jobs) {
      const s = states[job.id];
      if (!s?.hidden && !s?.stage) inbox++;
      if (s?.stage && s.stage !== "Rejected") pipeline++;
      if (s?.appliedAt?.slice(0, 10) === todayStr) todayApps++;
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

      {/* Primary: Opportunities full-width */}
      <div className="mb-4">
        <OpportunitiesSection />
      </div>

      {/* Secondary row: Follow-ups | Attention | Interviews */}
      <div className="mb-4 grid gap-4 lg:grid-cols-3">
        <FollowUpSection />
        <AttentionSection />
        <InterviewsSection />
      </div>

      {/* Tertiary row: Weekly Progress | Market Pulse */}
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <WeeklyProgress />
        <MarketPulse />
      </div>
    </div>
  );
}
