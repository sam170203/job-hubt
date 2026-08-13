"use client";

import { LayoutGrid, TableProperties } from "lucide-react";
import { STAGE_META, STAGES, type Stage } from "@/lib/types";
import { cn } from "@/lib/utils";

export type TrackerView = "kanban" | "table";

export function TrackerToolbar({
  view,
  onView,
  stageFilter,
  onStageFilter,
  totalCount,
}: {
  view: TrackerView;
  onView: (v: TrackerView) => void;
  stageFilter: Stage | "all";
  onStageFilter: (s: Stage | "all") => void;
  totalCount: number;
}) {
  return (
    <div className="flex flex-wrap items-center gap-2 border-b border-[var(--border)] bg-[var(--bg)]/60 px-4 py-2 backdrop-blur">
      {/* left: breadcrumb */}
      <div className="flex items-center gap-2 font-mono text-[11px]">
        <span className="text-[var(--text-mute)]">~/</span>
        <span className="text-[var(--text)]">tracker</span>
        <span className="text-[var(--text-mute)]">·</span>
        <span className="tabular-nums text-[var(--text-dim)]">
          <span className="text-[var(--text)]">{totalCount}</span>{" "}
          <span className="text-[var(--text-mute)]">active</span>
        </span>
      </div>

      <div className="flex-1" />

      {/* center: stage filter chips */}
      <div className="flex flex-wrap items-center gap-1">
        <FilterChip
          label="all"
          active={stageFilter === "all"}
          onClick={() => onStageFilter("all")}
        />
        {STAGES.map((s) => {
          const meta = STAGE_META[s];
          return (
            <FilterChip
              key={s}
              label={s.toLowerCase()}
              active={stageFilter === s}
              glyph={meta.glyph}
              color={meta.color}
              onClick={() => onStageFilter(s)}
            />
          );
        })}
      </div>

      {/* right: view toggle */}
      <div className="flex items-center rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] p-0.5">
        <ViewBtn
          active={view === "kanban"}
          icon={LayoutGrid}
          label="kanban"
          onClick={() => onView("kanban")}
        />
        <ViewBtn
          active={view === "table"}
          icon={TableProperties}
          label="table"
          onClick={() => onView("table")}
        />
      </div>
    </div>
  );
}

function FilterChip({
  label,
  active,
  glyph,
  color,
  onClick,
}: {
  label: string;
  active: boolean;
  glyph?: string;
  color?: string;
  onClick: () => void;
}) {
  const accentColor =
    color === "cyan"
      ? "text-[var(--cyan)] border-[rgba(103,232,249,.35)] bg-[rgba(103,232,249,.05)]"
      : color === "acc"
        ? "text-[var(--acc)] border-[rgba(74,222,128,.35)] bg-[rgba(74,222,128,.05)]"
        : color === "amber"
          ? "text-[var(--amber)] border-[rgba(245,217,124,.3)] bg-[rgba(245,217,124,.04)]"
          : color === "red"
            ? "text-[var(--red)] border-[rgba(248,113,113,.3)] bg-[rgba(248,113,113,.04)]"
            : "";

  return (
    <button
      onClick={onClick}
      className={cn(
        "flex items-center gap-1 rounded-[3px] border px-2 py-0.5 font-mono text-[10px] transition-colors",
        active && accentColor
          ? accentColor
          : active
            ? "border-[var(--border-bright)] bg-[var(--bg-2)] text-[var(--text)]"
            : "border-transparent text-[var(--text-mute)] hover:text-[var(--text-dim)]",
      )}
    >
      {glyph && <span className="text-[9px] opacity-70">{glyph}</span>}
      {label}
    </button>
  );
}

function ViewBtn({
  active,
  icon: Icon,
  label,
  onClick,
}: {
  active: boolean;
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "flex items-center gap-1.5 rounded-[2px] px-2.5 py-1 font-mono text-[10.5px] transition-colors",
        active
          ? "bg-[var(--bg-2)] text-[var(--text)]"
          : "text-[var(--text-mute)] hover:text-[var(--text-dim)]",
      )}
    >
      <Icon className="h-3 w-3" strokeWidth={1.5} />
      {label}
    </button>
  );
}
