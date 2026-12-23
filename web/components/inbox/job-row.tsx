"use client";

import type { Job, JobState } from "@/lib/types";
import { MatchScore } from "@/components/term/match-score";
import { TimeAgo } from "@/components/term/time-ago";
import { FreshnessBadge } from "@/components/term/freshness-badge";
import { cn } from "@/lib/utils";

export function JobRow({
  job,
  state,
  index,
  focused,
  onClick,
  bestResumeScore,
}: {
  job: Job;
  state: JobState | undefined;
  index: number;
  focused: boolean;
  onClick: () => void;
  bestResumeScore?: number | null;
}) {
  const stage = state?.stage ?? null;
  const isApplied = !!(stage && stage !== "Interested");
  const isSaved = stage === "Interested";

  return (
    <button
      onClick={onClick}
      data-row-idx={index}
      className={cn(
        "group relative w-full text-left",
        "flex items-center gap-2.5 px-3 py-2.5",
        "border-l-2 border-b border-b-[var(--border-dim)] transition-all",
        focused
          ? "border-l-[var(--acc)] bg-[var(--bg-1)]"
          : "border-l-transparent hover:border-l-[var(--border-bright)] hover:bg-[var(--bg-row-hover)]",
      )}
    >
      <MatchScore value={job.matchScore} size="sm" className="shrink-0" />

      <div className="min-w-0 flex-1">
        <div className="flex items-baseline gap-1.5">
          <span
            className={cn(
              "shrink-0 font-mono text-[11.5px] font-medium",
              focused
                ? "text-[var(--cyan)]"
                : "text-[var(--text-dim)] group-hover:text-[var(--cyan)]/80",
            )}
          >
            {job.company}
          </span>
          <span className="shrink-0 text-[10.5px] text-[var(--text-mute)]">·</span>
          <span className="truncate font-mono text-[11px] text-[var(--text)]">
            {job.title}
          </span>
        </div>
        <div className="mt-0.5 flex items-center gap-1 font-mono text-[9.5px] text-[var(--text-mute)]">
          <span>{job.location}</span>
          <span>·</span>
          <span
            className={
              job.workMode === "remote"
                ? "text-[var(--acc)]/70"
                : job.workMode === "hybrid"
                  ? "text-[var(--amber)]/70"
                  : ""
            }
          >
            {job.workMode ?? "mode unknown"}
          </span>
          <span>·</span>
          <TimeAgo iso={job.postedAt} />
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-1.5">
        <FreshnessBadge discoveredAt={job.discoveredAt} />
        {bestResumeScore != null && (
          <span
            className={cn(
              "font-mono text-[9px]",
              bestResumeScore >= 70
                ? "text-[var(--acc)]/70"
                : bestResumeScore >= 40
                  ? "text-[var(--amber)]/70"
                  : "text-[var(--text-mute)]",
            )}
          >
            cv:{bestResumeScore}%
          </span>
        )}
        {isApplied ? (
          <span className="font-mono text-[9px] text-[var(--acc)]/70">applied</span>
        ) : state?.snoozedUntil ? (
          <span className="font-mono text-[9px] text-[var(--amber)]/70">snoozed</span>
        ) : isSaved ? (
          <span className="font-mono text-[9px] text-[var(--cyan)]/70">saved</span>
        ) : null}
      </div>
    </button>
  );
}
