"use client";

import { FileText, Plus } from "lucide-react";
import type { Resume } from "@/lib/types";
import { cn } from "@/lib/utils";

const PROFILE_COLORS: Record<string, string> = {
  Backend: "text-[var(--acc)] border-[var(--acc)]/40",
  ML: "text-[var(--cyan)] border-[var(--cyan)]/40",
  GenAI: "text-[var(--amber)] border-[var(--amber)]/40",
  Fullstack: "text-purple-400 border-purple-400/40",
  Data: "text-orange-400 border-orange-400/40",
  Other: "text-[var(--text-dim)] border-[var(--border-bright)]",
};

function interviewRate(r: Resume): string {
  if (r.applicationsCount === 0) return "—";
  return Math.round((r.interviewsCount / r.applicationsCount) * 100) + "%";
}

export function ResumeList({
  resumes,
  selectedId,
  onSelect,
  onUpload,
}: {
  resumes: Resume[];
  selectedId: string | null;
  onSelect: (r: Resume) => void;
  onUpload: () => void;
}) {
  return (
    <div className="flex h-full flex-col border-r border-[var(--border)]">
      {/* header */}
      <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
        <span className="font-mono text-[11px] text-[var(--text-dim)]">
          ~/resumes
        </span>
        <button
          onClick={onUpload}
          className="flex items-center gap-1.5 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2.5 py-1 font-mono text-[10.5px] text-[var(--acc)] transition-colors hover:border-[var(--acc)]/60 hover:bg-[var(--acc)]/5"
        >
          <Plus className="h-3 w-3" strokeWidth={2} />
          upload
        </button>
      </div>

      {/* list */}
      <div className="min-h-0 flex-1 overflow-y-auto">
        {resumes.length === 0 ? (
          <div className="flex flex-col items-center justify-center gap-3 px-6 py-16 text-center">
            <FileText className="h-8 w-8 text-[var(--text-mute)]" strokeWidth={1} />
            <p className="font-mono text-[11.5px] text-[var(--text-dim)]">
              No resumes yet.
            </p>
            <p className="font-mono text-[10.5px] text-[var(--text-mute)]">
              Upload your first resume to start tracking which one performs best.
            </p>
            <button
              onClick={onUpload}
              className="mt-1 rounded-[3px] border border-[var(--acc)]/50 px-3 py-1.5 font-mono text-[10.5px] text-[var(--acc)] hover:bg-[var(--acc)]/5"
            >
              + Upload Resume
            </button>
          </div>
        ) : (
          resumes.map((r) => (
            <ResumeCard
              key={r.id}
              resume={r}
              selected={r.id === selectedId}
              onClick={() => onSelect(r)}
            />
          ))
        )}
      </div>
    </div>
  );
}

function ResumeCard({
  resume: r,
  selected,
  onClick,
}: {
  resume: Resume;
  selected: boolean;
  onClick: () => void;
}) {
  const profileColor = PROFILE_COLORS[r.roleProfile ?? "Other"] ?? PROFILE_COLORS.Other;

  return (
    <button
      onClick={onClick}
      className={cn(
        "group w-full text-left",
        "flex flex-col gap-1.5 border-b border-b-[var(--border-dim)] px-4 py-3 transition-all",
        "border-l-2",
        selected
          ? "border-l-[var(--acc)] bg-[var(--bg-1)]"
          : "border-l-transparent hover:border-l-[var(--border-bright)] hover:bg-[var(--bg-row-hover)]",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-[12px] font-medium text-[var(--text)]">
          {r.name}
        </span>
        <div className="flex shrink-0 items-center gap-1.5">
          <span className="font-mono text-[9px] text-[var(--text-mute)]">{r.version}</span>
          {r.roleProfile && (
            <span
              className={cn(
                "rounded-[2px] border px-1.5 py-px font-mono text-[9px]",
                profileColor,
              )}
            >
              {r.roleProfile}
            </span>
          )}
        </div>
      </div>

      {r.tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {r.tags.slice(0, 3).map((t) => (
            <span
              key={t}
              className="rounded-[2px] bg-[var(--bg-2)] px-1.5 py-px font-mono text-[9px] text-[var(--text-mute)]"
            >
              {t}
            </span>
          ))}
          {r.tags.length > 3 && (
            <span className="font-mono text-[9px] text-[var(--text-mute)]">
              +{r.tags.length - 3} more
            </span>
          )}
        </div>
      )}

      <div className="font-mono text-[9.5px] text-[var(--text-mute)]">
        <span>{r.applicationsCount} apps</span>
        <span className="mx-1">·</span>
        <span>{r.interviewsCount} interviews</span>
        <span className="mx-1">·</span>
        <span>{r.offersCount} offers</span>
        <span className="mx-1">·</span>
        <span className="text-[var(--acc)]/80">{interviewRate(r)} hit rate</span>
      </div>
    </button>
  );
}
