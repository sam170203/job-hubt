"use client";

import { useEffect, useRef, useState } from "react";
import { SlidersHorizontal, Search } from "lucide-react";
import { useInboxJobs, useJobs } from "@/lib/jobs-context";
import { JobRow } from "./job-row";
import { JobDetailPanel } from "./job-detail";
import { ResumeSelectDialog } from "@/components/resumes/resume-select-dialog";
import { useResumes } from "@/lib/hooks/use-resumes";
import type { Job, Resume, WorkMode } from "@/lib/types";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { getBestMatch } from "@/lib/resume-scoring";

const MODE_FILTERS: Array<{ label: string; value: WorkMode | "all" }> = [
  { label: "all", value: "all" },
  { label: "remote", value: "remote" },
  { label: "hybrid", value: "hybrid" },
  { label: "onsite", value: "onsite" },
];

export function InboxPane() {
  const [showHidden, setShowHidden] = useState(false);
  const jobs = useInboxJobs(showHidden);
  const { states, markApplied, saveJob, rejectJob } = useJobs();
  const { resumes } = useResumes();
  const [focusIdx, setFocusIdx] = useState(0);
  const [query, setQuery] = useState("");
  const [modeFilter, setModeFilter] = useState<WorkMode | "all">("all");
  const [pendingApplyJob, setPendingApplyJob] = useState<Job | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  const openApplyDialog = (job: Job) => setPendingApplyJob(job);

  const apply = async (resume?: Resume) => {
    const job = pendingApplyJob;
    setPendingApplyJob(null);
    if (job && (await markApplied(job.id, resume))) toast.success(`Applied → ${job.company}`);
  };

  // filter
  const filtered = jobs.filter((j) => {
    if (modeFilter !== "all" && j.workMode !== modeFilter) return false;
    if (!query.trim()) return true;
    const q = query.toLowerCase();
    return (
      j.company.toLowerCase().includes(q) ||
      j.title.toLowerCase().includes(q) ||
      j.skills.join(" ").toLowerCase().includes(q) ||
      j.location.toLowerCase().includes(q)
    );
  });

  const clampedFocus = Math.min(focusIdx, Math.max(0, filtered.length - 1));
  const selectedJob = filtered[clampedFocus] ?? null;

  // global keyboard handler
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (pendingApplyJob) return; // the dialog has its own keys
      const t = e.target as HTMLElement | null;
      const inInput =
        t &&
        (t.tagName === "INPUT" ||
          t.tagName === "TEXTAREA" ||
          t.isContentEditable);

      // "/" focuses search even from anywhere
      if (!inInput && e.key === "/") {
        e.preventDefault();
        searchRef.current?.focus();
        return;
      }

      if (inInput) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      const k = e.key.toLowerCase();

      if (k === "j" || k === "arrowdown") {
        e.preventDefault();
        setFocusIdx((i) => Math.min(filtered.length - 1, i + 1));
        return;
      }
      if (k === "k" || k === "arrowup") {
        e.preventDefault();
        setFocusIdx((i) => Math.max(0, i - 1));
        return;
      }

      const job = filtered[clampedFocus];
      if (!job) return;
      if (k === "a") { e.preventDefault(); openApplyDialog(job); }
      if (k === "s") { e.preventDefault(); saveJob(job.id); }
      if (k === "r") { e.preventDefault(); rejectJob(job.id); }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [filtered, clampedFocus, saveJob, rejectJob, pendingApplyJob]);

  // keep focused row in view
  useEffect(() => {
    const el = listRef.current?.querySelector<HTMLElement>(
      `[data-row-idx="${clampedFocus}"]`,
    );
    el?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [clampedFocus]);

  return (
    // status-bar h-7 (28px) + top-nav h-11 (44px) + hint-bar h-7 (28px) = 100px = 6.25rem
    <div className="flex h-[calc(100dvh-6.25rem)] border-t border-[var(--border)]">
      {/* ── LEFT PANEL ── */}
      <div className="flex w-[340px] shrink-0 flex-col border-r border-[var(--border)] xl:w-[380px]">
        {/* search */}
        <div className="flex shrink-0 items-center gap-2 border-b border-[var(--border)] px-3 py-2">
          <span className="text-[13px] text-[var(--acc)]">›</span>
          <Search
            className="h-3 w-3 shrink-0 text-[var(--text-mute)]"
            strokeWidth={1.5}
          />
          <input
            ref={searchRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                setQuery("");
                (e.target as HTMLInputElement).blur();
              }
            }}
            placeholder="search jobs…"
            className="flex-1 bg-transparent font-mono text-[12px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)]"
          />
          {query && (
            <button
              onClick={() => setQuery("")}
              className="shrink-0 text-[11px] text-[var(--text-mute)] hover:text-[var(--text)]"
            >
              ×
            </button>
          )}
          <span className="shrink-0 font-mono text-[9.5px] text-[var(--text-mute)]">
            <span className="text-[var(--text-dim)]">{filtered.length}</span>/
            {jobs.length}
          </span>
        </div>

        {/* filter chips */}
        <div className="flex shrink-0 items-center gap-1.5 border-b border-[var(--border)] px-3 py-1.5">
          <SlidersHorizontal
            className="h-3 w-3 shrink-0 text-[var(--text-mute)]"
            strokeWidth={1.5}
          />
          {MODE_FILTERS.map(({ label, value }) => (
            <button
              key={value}
              onClick={() => setModeFilter(value)}
              className={cn(
                "rounded-[3px] border px-2 py-0.5 font-mono text-[9.5px] transition-colors",
                modeFilter === value
                  ? "border-[var(--acc)]/60 bg-[rgba(74,222,128,.08)] text-[var(--acc)]"
                  : "border-[var(--border-bright)] text-[var(--text-mute)] hover:text-[var(--text-dim)]",
              )}
            >
              {label}
            </button>
          ))}
          <button
            onClick={() => setShowHidden((v) => !v)}
            aria-pressed={showHidden}
            className={cn(
              "ml-auto rounded-[3px] border px-2 py-0.5 font-mono text-[9.5px] transition-colors",
              showHidden
                ? "border-[var(--amber)]/60 bg-[rgba(245,217,124,.08)] text-[var(--amber)]"
                : "border-[var(--border-bright)] text-[var(--text-mute)] hover:text-[var(--text-dim)]",
            )}
          >
            skipped
          </button>
        </div>

        {/* row list */}
        <div ref={listRef} className="min-h-0 flex-1 overflow-y-auto">
          {filtered.map((j, i) => (
            <JobRow
              key={j.id}
              job={j}
              state={states[j.id]}
              index={i}
              focused={i === clampedFocus}
              onClick={() => setFocusIdx(i)}
              bestResumeScore={getBestMatch(resumes, j)?.score}
            />
          ))}
          {filtered.length === 0 && (
            <div className="px-4 py-10 text-center font-mono text-[11px] text-[var(--text-mute)]">
              <span className="text-[var(--text-dim)]">grep:</span> no matches
              <div className="mt-1 text-[10px]">
                clear filter or try a different query
              </div>
            </div>
          )}
        </div>

        {/* left footer */}
        <div className="shrink-0 border-t border-[var(--border)] px-3 py-1.5 font-mono text-[9.5px] text-[var(--text-mute)]">
          newest first ·{" "}
          <span className="text-[var(--text-dim)]">J/K</span> navigate ·{" "}
          <span className="text-[var(--text-dim)]">/</span> search
        </div>
      </div>

      {/* ── RIGHT PANEL ── */}
      <div className="min-w-0 flex-1">
        {selectedJob ? (
          <JobDetailPanel
            job={selectedJob}
            state={states[selectedJob.id]}
            resumes={resumes}
            onMarkApplied={openApplyDialog}
          />
        ) : (
          <div className="flex h-full items-center justify-center font-mono text-[12px] text-[var(--text-mute)]">
            <div className="text-center">
              <div className="mb-1 text-[var(--text-dim)]">no jobs to show</div>
              <div className="text-[10.5px]">run <span className="text-[var(--acc)]">jobos scrape</span> to find jobs</div>
            </div>
          </div>
        )}
      </div>

      {/* ── RESUME SELECT DIALOG ── */}
      <ResumeSelectDialog
        open={pendingApplyJob !== null}
        job={pendingApplyJob}
        resumes={resumes}
        onConfirm={(resumeId) => void apply(resumes.find((r) => r.id === resumeId))}
        onSkip={() => void apply()}
        onClose={() => setPendingApplyJob(null)}
      />
    </div>
  );
}
