"use client";

import {
  ArrowUpRight,
  Bookmark,
  CheckCheck,
  CheckSquare,
  Clock,
  ExternalLink,
  EyeOff,
  RotateCcw,
} from "lucide-react";
import { toast } from "sonner";
import type { Job, JobState, Resume } from "@/lib/types";
import { useJobs } from "@/lib/jobs-context";
import { MatchScore } from "@/components/term/match-score";
import { SkillChip } from "@/components/term/skill-chip";
import { TimeAgo } from "@/components/term/time-ago";
import { cn } from "@/lib/utils";
import { SnoozeMenu } from "@/components/today/snooze-menu";
import { formatWhen } from "@/lib/snooze";
import { rankResumesForJob } from "@/lib/resume-scoring";

const SOURCE_LABEL: Record<string, string> = {
  greenhouse: "greenhouse",
  lever: "lever",
  wellfound: "wellfound",
  x: "x.com",
  gmail: "gmail",
  hn: "hacker news",
};

export function JobDetailPanel({
  job,
  state,
  resumes = [],
  onMarkApplied,
}: {
  job: Job;
  state: JobState | undefined;
  resumes?: Resume[];
  onMarkApplied: (job: Job) => void;
}) {
  const { saveJob, openJob, rejectJob, unrejectJob, snoozeJob } = useJobs();
  const rankedResumes = resumes.length > 0 ? rankResumesForJob(resumes, job) : [];
  const stage = state?.stage ?? null;
  const isApplied = !!(stage && stage !== "Interested");
  const isSaved = stage === "Interested";

  return (
    <div className="flex h-full flex-col">
      {/* scrollable body */}
      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        {/* breadcrumb */}
        <div className="mb-4 flex items-center gap-1.5 font-mono text-[10.5px] text-[var(--text-mute)]">
          <span className="text-[var(--text-dim)]">~/inbox</span>
          <span>›</span>
          <span className="text-[var(--cyan)]">{SOURCE_LABEL[job.source] ?? job.source}</span>
          <span>›</span>
          <span>{job.company.toLowerCase().replace(/\s+/g, "-")}</span>
        </div>

        {/* header */}
        <div className="mb-5 flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h2 className="font-mono text-[22px] font-medium leading-tight tracking-tight text-[var(--cyan)]">
              {job.company}
            </h2>
            <h3 className="mt-1 font-mono text-[16px] text-[var(--text)]">
              {job.title}
            </h3>
            {job.tagline && (
              <p className="mt-1.5 font-mono text-[11.5px] italic text-[var(--text-mute)]">
                {"// "}{job.tagline}
              </p>
            )}
          </div>
          <div className="flex shrink-0 flex-col items-end gap-2">
            <MatchScore value={job.matchScore} />
            <a
              href={job.url}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1 font-mono text-[10.5px] text-[var(--text-dim)] transition-colors hover:text-[var(--acc)]"
            >
              open ats
              <ArrowUpRight className="h-3.5 w-3.5" strokeWidth={1.5} />
            </a>
          </div>
        </div>

        <div className="mb-5 border-t border-[var(--border)]" />

        {/* meta chips */}
        <div className="mb-6 flex flex-wrap gap-2">
          <MetaChip label="loc" value={job.location} />
          <MetaChip
            label="mode"
            value={job.workMode ?? "unknown"}
            tone={
              job.workMode === "remote"
                ? "acc"
                : job.workMode === "hybrid"
                  ? "amber"
                  : undefined
            }
          />
          <MetaChip label="tier" value={job.tier ?? "unknown"} />
          {job.salary && <MetaChip label="comp" value={job.salary} tone="acc" />}
          <MetaChip label="src" value={SOURCE_LABEL[job.source] ?? job.source} />
          <MetaChip
            label="posted"
            value={
              <>
                <TimeAgo iso={job.postedAt} /> ago
              </>
            }
          />
        </div>

        {/* skills */}
        <div className="mb-6">
          <SectionLabel>skills</SectionLabel>
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {job.skills.map((s) => (
              <SkillChip key={s} label={s} />
            ))}
          </div>
        </div>

        {/* resume match */}
        {rankedResumes.length > 0 && (
          <div className="mb-6">
            <SectionLabel>resume match</SectionLabel>
            <div className="mt-2.5 space-y-2">
              {rankedResumes.slice(0, 2).map((rm, i) => (
                <div
                  key={rm.resumeId}
                  className="rounded-[4px] border border-[var(--border)] bg-[var(--bg)]/60 px-3 py-2.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="font-mono text-[9px] text-[var(--text-mute)]">
                        {i === 0 ? "recommended" : "alternative"}
                      </span>
                      <span className="truncate font-mono text-[11px] text-[var(--text-dim)]">
                        {rm.resumeName}
                      </span>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className="font-mono text-[10px] text-[var(--text-mute)]">
                        ats:{" "}
                        <span className="text-[var(--text-dim)]">{rm.atsScore === null ? "—" : `${rm.atsScore}%`}</span>
                      </span>
                      <span
                        className={cn(
                          "font-mono text-[12px] font-medium",
                          (rm.score ?? 0) >= 70
                            ? "text-[var(--acc)]"
                            : (rm.score ?? 0) >= 40
                              ? "text-[var(--amber)]"
                              : "text-[var(--text-dim)]",
                        )}
                      >
                        {rm.score === null ? "—" : `${rm.score}%`}
                      </span>
                    </div>
                  </div>
                  {rm.matchedSkills.length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {rm.matchedSkills.slice(0, 5).map((s) => (
                        <span
                          key={s}
                          className="rounded-[2px] bg-[rgba(74,222,128,.08)] px-1.5 py-0.5 font-mono text-[9px] text-[var(--acc)]/80"
                        >
                          {s}
                        </span>
                      ))}
                      {rm.missingSkills.slice(0, 3).map((s) => (
                        <span
                          key={s}
                          className="rounded-[2px] bg-[var(--bg-2)] px-1.5 py-0.5 font-mono text-[9px] text-[var(--text-mute)] line-through"
                        >
                          {s}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* jd excerpt */}
        <div className="mb-6">
          <SectionLabel>job description</SectionLabel>
          <div className="relative mt-2.5 rounded-[4px] border border-[var(--border)] bg-[var(--bg)]/60 px-4 py-3">
            <span className="absolute top-0 bottom-0 left-0 w-[2px] rounded-l-[4px] bg-[var(--acc)]/25" />
            <div className="mb-1.5 font-mono text-[10px] text-[var(--text-mute)]">
              <span className="text-[var(--text-dim)]">$</span> cat jd.txt
            </div>
            <p className="font-mono text-[12px] leading-relaxed text-[var(--text)]/85">
              {job.jdExcerpt}
            </p>
          </div>
        </div>

        {/* applied banner */}
        {isApplied && (
          <div className="mb-4 flex items-center gap-2 rounded-[4px] border border-[rgba(74,222,128,.3)] bg-[rgba(74,222,128,.06)] px-3 py-2.5 font-mono text-[12px] text-[var(--acc)]">
            <CheckCheck className="h-4 w-4" strokeWidth={1.8} />
            {stage?.toLowerCase()}
            {state?.appliedAt && (
              <>
                {" "}· applied <TimeAgo iso={state.appliedAt} /> ago
              </>
            )}
          </div>
        )}
      </div>

      {/* sticky action bar */}
      <div className="shrink-0 border-t border-[var(--border)] bg-[var(--bg-1)]/80 px-6 py-3 backdrop-blur">
        <div className="flex items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            {state?.hidden ? (
              <ActionBtn
                tone="default"
                icon={RotateCcw}
                label="bring back"
                onClick={async () => {
                  if (await unrejectJob(job.id)) toast.success(`Back in inbox → ${job.company}`);
                }}
              />
            ) : isApplied ? (
              <span className="flex items-center gap-1.5 rounded-[3px] border border-[rgba(74,222,128,.45)] bg-[rgba(74,222,128,.08)] px-3 py-1.5 font-mono text-[12px] text-[var(--acc)]">
                <CheckCheck className="h-3.5 w-3.5" strokeWidth={1.8} />
                applied
              </span>
            ) : (
              <>
                <ActionBtn
                  tone="default"
                  icon={ExternalLink}
                  label="open ats"
                  onClick={() => openJob(job.id)}
                />
                <ActionBtn
                  tone="acc"
                  icon={CheckSquare}
                  kbd="A"
                  label="mark applied"
                  onClick={() => onMarkApplied(job)}
                />
                <ActionBtn
                  tone={isSaved ? "amber" : "default"}
                  icon={Bookmark}
                  kbd="S"
                  label={isSaved ? "saved" : "save"}
                  onClick={async () => {
                    if (!isSaved && (await saveJob(job.id))) {
                      toast.success(`Saved → ${job.company}`);
                    }
                  }}
                />
                <ActionBtn
                  tone="red"
                  icon={EyeOff}
                  kbd="R"
                  label="skip"
                  onClick={() => void rejectJob(job.id)}
                />
                {state?.snoozedUntil ? (
                  <button
                    onClick={() => void snoozeJob(job.id, null)}
                    title={`Snoozed until ${formatWhen(state.snoozedUntil)}`}
                    className="rounded-[3px] border border-[var(--amber)]/40 px-3 py-1.5 font-mono text-[12px] text-[var(--amber)]"
                  >
                    end snooze
                  </button>
                ) : (
                  <SnoozeMenu
                    onPick={async (until) => {
                      if (await snoozeJob(job.id, until)) {
                        toast.success(`Snoozed until ${formatWhen(until)}`);
                      }
                    }}
                  >
                    <button className="flex items-center gap-2 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-3 py-1.5 font-mono text-[12px] text-[var(--text-dim)] transition-colors hover:text-[var(--text)]">
                      <Clock className="h-3.5 w-3.5" strokeWidth={1.5} />
                      snooze
                    </button>
                  </SnoozeMenu>
                )}
              </>
            )}
          </div>
          <span className="font-mono text-[9.5px] text-[var(--text-mute)]">
            <kbd className="term-kbd">J</kbd>
            <span className="mx-0.5">/</span>
            <kbd className="term-kbd">K</kbd> navigate ·{" "}
            <kbd className="term-kbd">/</kbd> search
          </span>
        </div>
      </div>
    </div>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-3">
      <span className="shrink-0 font-mono text-[9.5px] uppercase tracking-[0.14em] text-[var(--text-mute)]">
        {children}
      </span>
      <div className="h-px flex-1 bg-[var(--border)]" />
    </div>
  );
}

function MetaChip({
  label,
  value,
  tone,
}: {
  label: string;
  value: React.ReactNode;
  tone?: "acc" | "amber";
}) {
  const valueClass =
    tone === "acc"
      ? "text-[var(--acc)]"
      : tone === "amber"
        ? "text-[var(--amber)]"
        : "text-[var(--text)]";

  return (
    <div className="flex items-center gap-1 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-2)] px-2 py-1 font-mono text-[10.5px]">
      <span className="text-[var(--text-mute)]">{label}:</span>
      <span className={valueClass}>{value}</span>
    </div>
  );
}

function ActionBtn({
  tone,
  icon: Icon,
  kbd,
  label,
  onClick,
}: {
  tone: "acc" | "amber" | "red" | "default";
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
  kbd?: string;
  label: string;
  onClick: () => void;
}) {
  const toneClass = {
    acc: "hover:border-[var(--acc)]/50 hover:text-[var(--acc)] hover:bg-[rgba(74,222,128,.06)]",
    amber:
      "border-[rgba(245,217,124,.3)] text-[var(--amber)] bg-[rgba(245,217,124,.06)]",
    red: "hover:border-[var(--red)]/50 hover:text-[var(--red)] hover:bg-[rgba(248,113,113,.06)]",
    default:
      "hover:border-[var(--border-bright)] hover:text-[var(--text)]",
  }[tone];

  return (
    <button
      onClick={onClick}
      className={cn(
        "group flex items-center gap-2 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-3 py-1.5 font-mono text-[12px] text-[var(--text-dim)] transition-colors",
        toneClass,
      )}
    >
      <Icon className="h-3.5 w-3.5" strokeWidth={1.5} />
      {label}
      {kbd && (
        <kbd className="ml-0.5 rounded-[2px] border border-[var(--border)] px-1 py-px text-[10px] text-[var(--text-mute)] group-hover:text-[var(--text-dim)]">
          {kbd}
        </kbd>
      )}
    </button>
  );
}
