"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, ChevronDown, ChevronUp, ChevronsUpDown } from "lucide-react";
import { useJobs } from "@/lib/jobs-context";
import { OutcomeDrawer } from "./outcome-drawer";
import { STAGES, STAGE_META, type Job, type JobState, type Stage } from "@/lib/types";
import { MatchScore } from "@/components/term/match-score";
import { cn } from "@/lib/utils";

type SortCol =
  | "company"
  | "role"
  | "stage"
  | "applied"
  | "resume"
  | "match"
  | "days";

interface Row {
  job: Job;
  state: JobState;
}

function daysSince(iso: string | null): number {
  if (!iso) return 0;
  return Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
}

function fmtDate(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

const STAGE_COLOR: Record<Stage, string> = {
  Interested: "text-[var(--cyan)]  border-[rgba(103,232,249,.3)]  bg-[rgba(103,232,249,.04)]",
  Applied:    "text-[var(--acc)]   border-[rgba(74,222,128,.3)]   bg-[rgba(74,222,128,.04)]",
  OA:         "text-[var(--amber)] border-[rgba(245,217,124,.3)]  bg-[rgba(245,217,124,.04)]",
  Interview:  "text-[var(--amber)] border-[rgba(245,217,124,.35)] bg-[rgba(245,217,124,.05)]",
  HR:         "text-[var(--amber)] border-[rgba(245,217,124,.3)]  bg-[rgba(245,217,124,.04)]",
  Offer:      "text-[var(--acc)]   border-[rgba(74,222,128,.4)]   bg-[rgba(74,222,128,.06)]",
  Rejected:   "text-[var(--red)]   border-[rgba(248,113,113,.3)]  bg-[rgba(248,113,113,.04)]",
};

const STAGE_ORDER = Object.fromEntries(STAGES.map((s, i) => [s, i]));

export function TableView({ stageFilter }: { stageFilter: Stage | "all" }) {
  const { jobs, states } = useJobs();
  const [sortCol, setSortCol] = useState<SortCol>("stage");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [focusIdx, setFocusIdx] = useState(0);
  const [drawerJob, setDrawerJob] = useState<Job | null>(null);
  const tableRef = useRef<HTMLDivElement>(null);

  // build rows from tracker jobs only
  const rows: Row[] = [];
  for (const job of jobs) {
    const state = states[job.id];
    if (!state?.stage) continue;
    if (stageFilter !== "all" && state.stage !== stageFilter) continue;
    rows.push({ job, state });
  }

  // sort
  const sorted = [...rows].sort((a, b) => {
    let cmp = 0;
    switch (sortCol) {
      case "company":
        cmp = a.job.company.localeCompare(b.job.company);
        break;
      case "role":
        cmp = a.job.title.localeCompare(b.job.title);
        break;
      case "stage":
        cmp = (STAGE_ORDER[a.state.stage!] ?? 0) - (STAGE_ORDER[b.state.stage!] ?? 0);
        break;
      case "applied":
        cmp = (a.state.appliedAt ?? "").localeCompare(b.state.appliedAt ?? "");
        break;
      case "resume":
        cmp = (a.state.resumeVersion ?? "").localeCompare(b.state.resumeVersion ?? "");
        break;
      case "match":
        cmp = (a.job.matchScore ?? -1) - (b.job.matchScore ?? -1);
        break;
      case "days":
        cmp = daysSince(a.state.appliedAt) - daysSince(b.state.appliedAt);
        break;
    }
    return sortDir === "asc" ? cmp : -cmp;
  });

  const clampedFocus = Math.min(focusIdx, Math.max(0, sorted.length - 1));

  // keyboard nav
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA")) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      if (e.key === "j" || e.key === "ArrowDown") {
        e.preventDefault();
        setFocusIdx((i) => Math.min(sorted.length - 1, i + 1));
      } else if (e.key === "k" || e.key === "ArrowUp") {
        e.preventDefault();
        setFocusIdx((i) => Math.max(0, i - 1));
      } else if (e.key === "Enter") {
        const row = sorted[clampedFocus];
        if (row) setDrawerJob(row.job);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [sorted, clampedFocus]);

  // scroll focused row into view
  useEffect(() => {
    tableRef.current
      ?.querySelector<HTMLElement>(`[data-trow="${clampedFocus}"]`)
      ?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [clampedFocus]);

  function toggleSort(col: SortCol) {
    if (sortCol === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortCol(col);
      setSortDir("asc");
    }
  }

  return (
    <div ref={tableRef} className="overflow-x-auto">
      <table className="w-full min-w-[760px] border-collapse font-mono text-[11.5px]">
        <thead>
          <tr className="border-b border-[var(--border)] bg-[var(--bg-1)]/60">
            <Th className="w-8 text-center">#</Th>
            <Th sortable onClick={() => toggleSort("company")}>
              <span className="flex items-center gap-1.5">
                Company <SortIcon col="company" sortCol={sortCol} sortDir={sortDir} />
              </span>
            </Th>
            <Th sortable onClick={() => toggleSort("role")}>
              <span className="flex items-center gap-1.5">
                Role <SortIcon col="role" sortCol={sortCol} sortDir={sortDir} />
              </span>
            </Th>
            <Th sortable onClick={() => toggleSort("stage")}>
              <span className="flex items-center gap-1.5">
                Stage <SortIcon col="stage" sortCol={sortCol} sortDir={sortDir} />
              </span>
            </Th>
            <Th sortable onClick={() => toggleSort("applied")}>
              <span className="flex items-center gap-1.5">
                Applied <SortIcon col="applied" sortCol={sortCol} sortDir={sortDir} />
              </span>
            </Th>
            <Th sortable onClick={() => toggleSort("resume")}>
              <span className="flex items-center gap-1.5">
                Resume <SortIcon col="resume" sortCol={sortCol} sortDir={sortDir} />
              </span>
            </Th>
            <Th sortable onClick={() => toggleSort("match")}>
              <span className="flex items-center gap-1.5">
                Match <SortIcon col="match" sortCol={sortCol} sortDir={sortDir} />
              </span>
            </Th>
            <Th sortable onClick={() => toggleSort("days")}>
              <span className="flex items-center gap-1.5">
                Days <SortIcon col="days" sortCol={sortCol} sortDir={sortDir} />
              </span>
            </Th>
            <Th className="w-8 text-center">JD</Th>
          </tr>
        </thead>
        <tbody>
          {sorted.map(({ job, state }, i) => {
            const focused = i === clampedFocus;
            const days = daysSince(state.appliedAt);
            const stage = state.stage!;
            return (
              <tr
                key={job.id}
                data-trow={i}
                onClick={() => setDrawerJob(job)}
                className={cn(
                  "group cursor-pointer border-b border-[var(--border-dim)] transition-colors",
                  focused
                    ? "bg-[var(--bg-1)] outline outline-[0.5px] outline-[var(--acc)]/20"
                    : "hover:bg-[var(--bg-row-hover)]",
                )}
              >
                {/* index */}
                <td className="px-3 py-2 text-center text-[10px] text-[var(--text-mute)]">
                  {String(i + 1).padStart(2, "0")}
                </td>
                {/* company */}
                <td className="px-3 py-2">
                  <span
                    className={cn(
                      "font-medium",
                      focused ? "text-[var(--cyan)]" : "text-[var(--text-dim)] group-hover:text-[var(--cyan)]/80",
                    )}
                  >
                    {job.company}
                  </span>
                </td>
                {/* role */}
                <td className="max-w-[200px] px-3 py-2">
                  <span className="truncate block text-[var(--text)]">{job.title}</span>
                </td>
                {/* stage */}
                <td className="px-3 py-2">
                  <span
                    className={cn(
                      "inline-flex items-center gap-1 rounded-[2px] border px-1.5 py-0.5 text-[10px]",
                      STAGE_COLOR[stage],
                    )}
                  >
                    <span>{STAGE_META[stage].glyph}</span>
                    {stage}
                  </span>
                </td>
                {/* applied date */}
                <td className="px-3 py-2 text-[10.5px] text-[var(--text-dim)]">
                  {fmtDate(state.appliedAt)}
                </td>
                {/* resume version */}
                <td className="px-3 py-2">
                  {state.resumeVersion ? (
                    <span className="rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-2)] px-1.5 py-0.5 text-[10px] text-[var(--text-dim)]">
                      {state.resumeVersion}
                    </span>
                  ) : (
                    <span className="text-[var(--text-mute)]">—</span>
                  )}
                </td>
                {/* match score */}
                <td className="px-3 py-2">
                  <MatchScore value={job.matchScore} size="sm" />
                </td>
                {/* days since applied */}
                <td className="px-3 py-2 text-center tabular-nums text-[var(--text-dim)]">
                  {state.appliedAt ? (
                    <span
                      className={cn(
                        days > 14 ? "text-[var(--amber)]" : "",
                        days > 30 ? "text-[var(--red)]" : "",
                      )}
                    >
                      {days}
                    </span>
                  ) : (
                    <span className="text-[var(--text-mute)]">—</span>
                  )}
                </td>
                {/* jd link */}
                <td className="px-3 py-2 text-center">
                  <a
                    href={job.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center text-[var(--text-mute)] hover:text-[var(--acc)]"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <ArrowUpRight className="h-3.5 w-3.5" strokeWidth={1.5} />
                  </a>
                </td>
              </tr>
            );
          })}
          {sorted.length === 0 && (
            <tr>
              <td
                colSpan={9}
                className="px-4 py-12 text-center text-[11px] text-[var(--text-mute)]"
              >
                <span className="text-[var(--text-dim)]">no applications</span>{" "}
                in this stage
              </td>
            </tr>
          )}
        </tbody>
      </table>

      <OutcomeDrawer
        job={drawerJob}
        open={drawerJob !== null}
        onOpenChange={(o) => { if (!o) setDrawerJob(null); }}
      />
    </div>
  );
}

function SortIcon({
  col,
  sortCol,
  sortDir,
}: {
  col: SortCol;
  sortCol: SortCol;
  sortDir: "asc" | "desc";
}) {
  if (sortCol !== col)
    return <ChevronsUpDown className="h-3 w-3 opacity-30" strokeWidth={1.5} />;
  return sortDir === "asc" ? (
    <ChevronUp className="h-3 w-3 text-[var(--acc)]" strokeWidth={1.5} />
  ) : (
    <ChevronDown className="h-3 w-3 text-[var(--acc)]" strokeWidth={1.5} />
  );
}

function Th({
  children,
  className,
  sortable,
  onClick,
}: {
  children: React.ReactNode;
  className?: string;
  sortable?: boolean;
  onClick?: () => void;
}) {
  return (
    <th
      onClick={onClick}
      className={cn(
        "px-3 py-2 text-left font-mono text-[10px] font-medium uppercase tracking-[0.1em] text-[var(--text-mute)] select-none",
        sortable && "cursor-pointer hover:text-[var(--text-dim)]",
        className,
      )}
    >
      {children}
    </th>
  );
}
