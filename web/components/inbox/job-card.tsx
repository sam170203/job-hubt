"use client";

import { motion } from "framer-motion";
import {
  ArrowUpRight,
  Bookmark,
  CheckSquare,
  EyeOff,
  CheckCheck,
  RotateCcw,
} from "lucide-react";
import type { Job, JobState } from "@/lib/types";
import { useJobs } from "@/lib/jobs-context";
import { MatchScore } from "@/components/term/match-score";
import { SkillChip } from "@/components/term/skill-chip";
import { TimeAgo } from "@/components/term/time-ago";
import { Checkbox } from "@/components/ui/checkbox";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const SOURCE_LABEL: Record<string, string> = {
  greenhouse: "greenhouse",
  lever: "lever",
  wellfound: "wellfound",
  x: "x.com",
  gmail: "gmail",
};

export function JobCard({
  job,
  state,
  index,
}: {
  job: Job;
  state: JobState | undefined;
  index: number;
}) {
  const { saveJob, markApplied, rejectJob, unrejectJob, toggleApplied } = useJobs();
  const stage = state?.stage ?? null;
  const isApplied = stage && stage !== "Interested";
  const isSaved = stage === "Interested";

  return (
    <motion.article
      layout
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.16, ease: [0.2, 0.8, 0.2, 1] }}
      className={cn(
        "term-card term-card-glow group relative overflow-hidden p-4",
        "border-[var(--border)] hover:shadow-[0_0_0_1px_rgba(74,222,128,.10),0_8px_30px_-12px_rgba(74,222,128,.18)]",
      )}
    >
      {/* corner index + crosshair markers (terminal voice) */}
      <span className="pointer-events-none absolute top-0 left-0 select-none font-mono text-[9.5px] leading-none text-[var(--text-mute)]">
        <span className="block px-1.5 py-1">
          <span className="text-[var(--text-dim)]">#</span>
          {String(index + 1).padStart(2, "0")}
        </span>
      </span>
      <span className="pointer-events-none absolute top-1 right-1.5 h-1.5 w-1.5 border-t border-r border-[var(--border-bright)]" />
      <span className="pointer-events-none absolute bottom-1 left-1.5 h-1.5 w-1.5 border-b border-l border-[var(--border-bright)]" />

      {/* header row */}
      <div className="mb-3 flex items-start justify-between gap-3 pl-4">
        <div className="min-w-0">
          <div className="mb-0.5 flex items-center gap-2 text-[11px] text-[var(--text-mute)]">
            <span className="text-[var(--text-dim)]">~/inbox</span>
            <span>›</span>
            <span className="text-[var(--cyan)]">{SOURCE_LABEL[job.source]}</span>
            <span>›</span>
            <span className="text-[var(--text-dim)]">
              <TimeAgo iso={job.postedAt} /> ago
            </span>
          </div>
          <div className="flex items-baseline gap-2">
            <h3 className="font-mono text-[15px] font-medium tracking-tight text-[var(--cyan)]">
              {job.company}
            </h3>
            <span className="text-[var(--text-mute)]">·</span>
            <span className="truncate text-[13px] font-medium text-[var(--text)]">
              {job.title}
            </span>
          </div>
          <div className="mt-0.5 text-[11px] italic text-[var(--text-mute)]">
            {"// "}{job.tagline}
          </div>
        </div>

        <div className="flex flex-col items-end gap-1.5">
          <MatchScore value={job.matchScore} />
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 text-[10.5px] text-[var(--text-dim)] hover:text-[var(--acc)]"
          >
            open ats <ArrowUpRight className="h-3 w-3" strokeWidth={1.5} />
          </a>
        </div>
      </div>

      {/* meta line */}
      <div className="mb-2 flex flex-wrap items-center gap-2 pl-4 font-mono text-[11px] text-[var(--text-dim)]">
        <span className="flex items-center gap-1">
          <span className="text-[var(--text-mute)]">loc:</span>
          <span className="text-[var(--text)]">{job.location}</span>
        </span>
        <span className="text-[var(--text-mute)]">·</span>
        <span className="flex items-center gap-1">
          <span className="text-[var(--text-mute)]">mode:</span>
          <span
            className={cn(
              "rounded-[2px] px-1 text-[10.5px]",
              job.workMode === "remote"
                ? "bg-[rgba(74,222,128,.06)] text-[var(--acc)]"
                : job.workMode === "hybrid"
                  ? "bg-[rgba(245,217,124,.06)] text-[var(--amber)]"
                  : "bg-[var(--bg-2)] text-[var(--text-dim)]",
            )}
          >
            {job.workMode}
          </span>
        </span>
        <span className="text-[var(--text-mute)]">·</span>
        <span>
          <span className="text-[var(--text-mute)]">tier:</span>{" "}
          <span className="text-[var(--text)]">{job.tier}</span>
        </span>
        {job.salary ? (
          <>
            <span className="text-[var(--text-mute)]">·</span>
            <span>
              <span className="text-[var(--text-mute)]">comp:</span>{" "}
              <span className="text-[var(--text)]">{job.salary}</span>
            </span>
          </>
        ) : null}
      </div>

      {/* skills */}
      <div className="mb-3 flex flex-wrap gap-1.5 pl-4">
        {job.skills.map((s) => (
          <SkillChip key={s} label={s} />
        ))}
      </div>

      {/* jd excerpt */}
      <div className="mb-3 pl-4">
        <div className="relative rounded-[3px] border border-[var(--border)] bg-[var(--bg)]/40 px-3 py-2 font-mono text-[11.5px] leading-relaxed text-[var(--text-dim)]">
          <span className="absolute -left-[1px] top-2 bottom-2 w-[2px] bg-[var(--acc)]/30" />
          <span className="text-[var(--text-mute)]">$ cat jd.txt</span>
          <p className="mt-1 line-clamp-2 text-[var(--text)]/85">
            {job.jdExcerpt}
          </p>
        </div>
      </div>

      {/* actions */}
      <div className="flex items-center justify-between gap-3 pl-4">
        <div className="flex items-center gap-1.5">
          {state?.hidden ? (
            <button
              onClick={() => {
                unrejectJob(job.id);
                toast.success(`unhid → ${job.company}`);
              }}
              className="flex items-center gap-1.5 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1 text-[11px] text-[var(--text-dim)] hover:border-[var(--acc)]/50 hover:text-[var(--acc)]"
            >
              <RotateCcw className="h-3 w-3" strokeWidth={1.5} />
              un-hide
            </button>
          ) : isApplied ? (
            <span className="flex items-center gap-1.5 rounded-[3px] border border-[rgba(74,222,128,.45)] bg-[rgba(74,222,128,.08)] px-2 py-1 text-[11px] text-[var(--acc)]">
              <CheckCheck className="h-3 w-3" strokeWidth={1.8} />
              applied
              <span className="opacity-70">·</span>
              <span className="opacity-80">
                <TimeAgo iso={state?.appliedAt ?? new Date().toISOString()} /> ago
              </span>
            </span>
          ) : (
            <>
              <Action
                tone="acc"
                icon={CheckSquare}
                kbd="A"
                label="mark applied"
                onClick={() => {
                  markApplied(job.id);
                  toast.success(`applied → ${job.company}`);
                }}
              />
              <Action
                tone={isSaved ? "amber" : "default"}
                icon={Bookmark}
                kbd="S"
                label={isSaved ? "saved" : "save"}
                onClick={() => {
                  if (!isSaved) {
                    saveJob(job.id);
                    toast.success(`saved → ${job.company}`);
                  }
                }}
              />
              <Action
                tone="red"
                icon={EyeOff}
                kbd="R"
                label="reject"
                onClick={() => {
                  rejectJob(job.id);
                  toast(`hidden → ${job.company}`);
                }}
              />
            </>
          )}
        </div>

        <label className="flex cursor-pointer items-center gap-1.5 text-[11px] text-[var(--text-dim)] hover:text-[var(--text)]">
          <Checkbox
            checked={!!isApplied}
            onCheckedChange={() => {
              toggleApplied(job.id);
              if (!isApplied) toast.success(`applied → ${job.company}`);
            }}
            className="border-[var(--border-bright)] data-[state=checked]:border-[var(--acc)] data-[state=checked]:bg-[var(--acc)] data-[state=checked]:text-[var(--acc-fg)]"
          />
          <span>applied</span>
        </label>
      </div>
    </motion.article>
  );
}

function Action({
  tone,
  icon: Icon,
  kbd,
  label,
  onClick,
}: {
  tone: "acc" | "amber" | "red" | "default";
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
  kbd: string;
  label: string;
  onClick: () => void;
}) {
  const toneClass = {
    acc: "hover:border-[var(--acc)]/50 hover:text-[var(--acc)] hover:bg-[rgba(74,222,128,.06)]",
    amber: "hover:border-[var(--amber)]/50 hover:text-[var(--amber)] hover:bg-[rgba(245,217,124,.06)]",
    red: "hover:border-[var(--red)]/50 hover:text-[var(--red)] hover:bg-[rgba(248,113,113,.06)]",
    default: "hover:border-[var(--text-dim)] hover:text-[var(--text)]",
  }[tone];

  return (
    <button
      onClick={onClick}
      className={cn(
        "group flex items-center gap-1.5 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1 text-[11px] text-[var(--text-dim)] transition-colors",
        toneClass,
      )}
    >
      <Icon className="h-3 w-3" strokeWidth={1.5} />
      {label}
      <kbd className="ml-0.5 rounded-[2px] border border-[var(--border)] px-1 py-px text-[9px] text-[var(--text-mute)] group-hover:text-[var(--text-dim)]">
        {kbd}
      </kbd>
    </button>
  );
}
