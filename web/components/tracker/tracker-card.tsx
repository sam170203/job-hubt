"use client";

import { useRef } from "react";
import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { Job, Stage } from "@/lib/types";
import { useJobs } from "@/lib/jobs-context";
import { MatchScore } from "@/components/term/match-score";
import { TimeAgo } from "@/components/term/time-ago";
import { ArrowUpRight, GripVertical } from "lucide-react";
import { cn } from "@/lib/utils";

const STAGE_ACCENT: Record<Stage, string> = {
  Interested: "rgba(103,232,249,.45)",
  Applied:    "rgba(74,222,128,.45)",
  OA:         "rgba(245,217,124,.4)",
  Interview:  "rgba(245,217,124,.5)",
  HR:         "rgba(245,217,124,.45)",
  Offer:      "rgba(74,222,128,.65)",
  Rejected:   "rgba(248,113,113,.3)",
};

export function TrackerCard({
  job,
  stage,
  isOverlay,
  onClick,
}: {
  job: Job;
  stage: Stage;
  isOverlay?: boolean;
  onClick?: () => void;
}) {
  const { states } = useJobs();
  const state = states[job.id];
  const ageDate = state?.appliedAt ?? state?.savedAt ?? null;

  const sortable = useSortable({
    id: job.id,
    data: { type: "card", stage, jobId: job.id },
  });

  const style = isOverlay
    ? undefined
    : {
        transform: CSS.Transform.toString(sortable.transform),
        transition: sortable.transition,
      };

  const pointerStart = useRef<{ x: number; y: number } | null>(null);

  return (
    <div
      ref={isOverlay ? undefined : sortable.setNodeRef}
      style={style}
      {...(isOverlay ? {} : sortable.attributes)}
      {...(isOverlay ? {} : sortable.listeners)}
      onPointerDown={isOverlay ? undefined : (e) => {
        pointerStart.current = { x: e.clientX, y: e.clientY };
      }}
      onClick={isOverlay ? undefined : (e) => {
        if ((e.target as HTMLElement).closest("a")) return;
        if (!pointerStart.current) return;
        const moved =
          Math.abs(e.clientX - pointerStart.current.x) > 4 ||
          Math.abs(e.clientY - pointerStart.current.y) > 4;
        pointerStart.current = null;
        if (!moved) onClick?.();
      }}
      className={cn(
        "group/card relative cursor-grab overflow-hidden rounded-[3px] border bg-[var(--bg-1)] active:cursor-grabbing",
        "transition-colors duration-100",
        sortable.isDragging && !isOverlay && "opacity-20",
        isOverlay
          ? "border-[var(--acc)]/25 shadow-[0_20px_40px_-10px_rgba(0,0,0,0.75)] ring-1 ring-[var(--acc)]/15 rotate-[0.6deg]"
          : "border-[var(--border)] hover:border-[var(--border-bright)] hover:bg-[var(--bg-1)]/80",
      )}
    >
      {/* stage color accent */}
      <span
        className="absolute top-0 left-0 h-full w-[2px] rounded-l-[3px]"
        style={{ background: STAGE_ACCENT[stage] }}
      />

      <div className="px-2.5 py-2 pl-4">
        {/* top row: age + grip */}
        <div className="mb-1 flex items-center justify-between">
          <span className="font-mono text-[9.5px] text-[var(--text-mute)]">
            {ageDate ? (
              <>
                <TimeAgo iso={ageDate} /> ago
              </>
            ) : (
              "—"
            )}
          </span>
          <GripVertical
            className="h-3 w-3 text-[var(--text-mute)] opacity-0 transition-opacity group-hover/card:opacity-50"
            strokeWidth={1.5}
          />
        </div>

        {/* company + role */}
        <div className="mb-2">
          <div className="truncate font-mono text-[12px] font-medium text-[var(--cyan)]">
            {job.company}
          </div>
          <div className="truncate font-mono text-[11px] text-[var(--text-dim)]">
            {job.title}
          </div>
        </div>

        {/* bottom row: match + resume + jd link */}
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MatchScore value={job.matchScore} size="sm" />
            {state?.resumeVersion && (
              <span className="rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-2)] px-1 font-mono text-[9.5px] text-[var(--text-mute)]">
                {state.resumeVersion}
              </span>
            )}
          </div>
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            onPointerDown={(e) => e.stopPropagation()}
            className="flex items-center gap-0.5 font-mono text-[9.5px] text-[var(--text-mute)] hover:text-[var(--acc)]"
          >
            jd <ArrowUpRight className="h-2.5 w-2.5" strokeWidth={1.5} />
          </a>
        </div>
      </div>
    </div>
  );
}
