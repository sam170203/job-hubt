"use client";

import { useEffect, useRef, useState } from "react";
import { JobCard } from "./job-card";
import { useInboxJobs, useJobs } from "@/lib/jobs-context";
import { Filter, Search } from "lucide-react";

export function InboxList() {
  const jobs = useInboxJobs();
  const { states, markApplied, saveJob, rejectJob } = useJobs();
  const [focusIdx, setFocusIdx] = useState(0);
  const [query, setQuery] = useState("");
  const containerRef = useRef<HTMLDivElement>(null);

  // filter by query
  const filtered = query.trim()
    ? jobs.filter((j) => {
        const q = query.toLowerCase();
        return (
          j.company.toLowerCase().includes(q) ||
          j.title.toLowerCase().includes(q) ||
          j.skills.join(" ").toLowerCase().includes(q) ||
          j.location.toLowerCase().includes(q)
        );
      })
    : jobs;

  // hotkeys
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable)) return;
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
      const job = filtered[focusIdx];
      if (!job) return;
      if (k === "a") {
        e.preventDefault();
        markApplied(job.id);
      }
      if (k === "s") {
        e.preventDefault();
        saveJob(job.id);
      }
      if (k === "r") {
        e.preventDefault();
        rejectJob(job.id);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [filtered, focusIdx, markApplied, saveJob, rejectJob]);

  // keep focused card in view
  useEffect(() => {
    const el = containerRef.current?.querySelector<HTMLElement>(
      `[data-card-idx="${focusIdx}"]`,
    );
    el?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [focusIdx]);

  return (
    <div className="space-y-4">
      {/* command-prompt search */}
      <div className="flex items-center gap-3 rounded-md border border-[var(--border-bright)] bg-[var(--bg-1)]/60 px-3 py-2.5 backdrop-blur">
        <span className="text-[var(--acc)]">›</span>
        <Search className="h-3.5 w-3.5 text-[var(--text-mute)]" strokeWidth={1.5} />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="filter by company, role, skill, location… (try: rust, openai, remote)"
          className="h-6 flex-1 bg-transparent text-[12.5px] tracking-tight text-[var(--text)] outline-none placeholder:text-[var(--text-mute)]"
        />
        <Filter className="h-3.5 w-3.5 text-[var(--text-mute)]" strokeWidth={1.5} />
        <span className="text-[10.5px] text-[var(--text-mute)]">
          <span className="text-[var(--text-dim)]">{filtered.length}</span> /{" "}
          {jobs.length} rows
        </span>
      </div>

      {/* ascii rule */}
      <div className="ascii-rule text-[10px]">
        ─── inbox · sorted by match_score desc ──────────────────────────────────────────────
      </div>

      <div ref={containerRef} className="space-y-3">
        {filtered.map((j, i) => (
          <div
            key={j.id}
            data-card-idx={i}
            onMouseEnter={() => setFocusIdx(i)}
            className={
              i === focusIdx
                ? "outline outline-1 outline-offset-2 outline-[var(--acc)]/40 rounded-md transition-all"
                : ""
            }
          >
            <JobCard job={j} state={states[j.id]} index={i} />
          </div>
        ))}
        {filtered.length === 0 && (
          <div className="rounded-md border border-dashed border-[var(--border-bright)] bg-[var(--bg-1)]/40 px-6 py-12 text-center font-mono text-[11.5px] text-[var(--text-mute)]">
            <span className="text-[var(--text-dim)]">grep:</span> no rows match{" "}
            <span className="text-[var(--text)]">&quot;{query}&quot;</span>
            <div className="mt-1">
              press <kbd className="term-kbd">esc</kbd> or clear the filter
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
