"use client";

import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import type { Job, Stage } from "@/lib/types";
import { STAGE_META } from "@/lib/types";
import { TrackerCard } from "./tracker-card";
import { cn } from "@/lib/utils";

const HEADER_TONE: Record<string, string> = {
  cyan:  "text-[var(--cyan)]  border-[rgba(103,232,249,.25)]",
  acc:   "text-[var(--acc)]   border-[rgba(74,222,128,.25)]",
  amber: "text-[var(--amber)] border-[rgba(245,217,124,.2)]",
  red:   "text-[var(--red)]   border-[rgba(248,113,113,.2)]",
};

const COUNT_TONE: Record<string, string> = {
  cyan:  "text-[var(--cyan)]  border-[rgba(103,232,249,.35)] bg-[rgba(103,232,249,.04)]",
  acc:   "text-[var(--acc)]   border-[rgba(74,222,128,.35)]  bg-[rgba(74,222,128,.04)]",
  amber: "text-[var(--amber)] border-[rgba(245,217,124,.3)]  bg-[rgba(245,217,124,.03)]",
  red:   "text-[var(--red)]   border-[rgba(248,113,113,.3)]  bg-[rgba(248,113,113,.03)]",
};

export function KanbanColumn({
  stage,
  jobs,
  onCardClick,
}: {
  stage: Stage;
  jobs: Job[];
  onCardClick?: (job: Job) => void;
}) {
  const meta = STAGE_META[stage];
  const { isOver, setNodeRef } = useDroppable({
    id: `col:${stage}`,
    data: { type: "column", stage },
  });

  return (
    <div
      className={cn(
        "flex w-[240px] shrink-0 flex-col rounded-[4px] border transition-colors duration-120",
        isOver
          ? "border-[var(--acc)]/30 bg-[var(--bg-1)]/90"
          : "border-[var(--border)] bg-[var(--bg-1)]/30",
      )}
    >
      {/* sticky-ish column header */}
      <div className="flex shrink-0 items-center justify-between gap-2 border-b border-[var(--border)] px-2.5 py-2">
        <div className="flex items-center gap-2 min-w-0">
          <span
            className={cn(
              "flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-[2px] border font-mono text-[10.5px]",
              HEADER_TONE[meta.color],
            )}
          >
            {meta.glyph}
          </span>
          <div className="min-w-0">
            <div className="font-mono text-[10.5px] font-medium uppercase tracking-[0.11em] text-[var(--text)]">
              {stage}
            </div>
            <div className="truncate text-[9px] text-[var(--text-mute)]">
              {meta.description}
            </div>
          </div>
        </div>
        <span
          className={cn(
            "shrink-0 rounded-[2px] border px-1.5 py-px font-mono text-[10px] tabular-nums",
            jobs.length === 0
              ? "border-[var(--border-bright)] text-[var(--text-mute)]"
              : COUNT_TONE[meta.color],
          )}
        >
          {String(jobs.length).padStart(2, "0")}
        </span>
      </div>

      {/* scrollable card list */}
      <SortableContext
        items={jobs.map((j) => j.id)}
        strategy={verticalListSortingStrategy}
      >
        <div
          ref={setNodeRef}
          className="flex min-h-[80px] flex-1 flex-col gap-1.5 overflow-y-auto p-2"
          style={{ maxHeight: "calc(100dvh - 256px)" }}
        >
          {jobs.map((j) => (
            <TrackerCard key={j.id} job={j} stage={stage} onClick={() => onCardClick?.(j)} />
          ))}
          {jobs.length === 0 && (
            <div className="rounded-[3px] border border-dashed border-[var(--border)] px-2 py-5 text-center font-mono text-[9.5px] text-[var(--text-mute)]">
              drop here
            </div>
          )}
        </div>
      </SortableContext>
    </div>
  );
}
