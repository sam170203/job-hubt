"use client";

import Link from "next/link";
import { useInboxJobs, useJobs } from "@/lib/jobs-context";
import { MatchScore } from "@/components/term/match-score";
import { ArrowRight } from "lucide-react";

export function InboxPreview() {
  const jobs = useInboxJobs();
  const { states } = useJobs();
  const top = jobs.filter((j) => !states[j.id]?.stage).slice(0, 4);

  return (
    <div className="space-y-1.5">
      {top.map((j) => (
        <Link
          key={j.id}
          href="/inbox"
          className="group flex items-center gap-2.5 rounded-[3px] border border-transparent px-2 py-1.5 transition-colors hover:border-[var(--border)] hover:bg-[var(--bg-1)]"
        >
          <MatchScore value={j.matchScore} size="sm" />
          <div className="min-w-0 flex-1">
            <div className="truncate font-mono text-[12px]">
              <span className="text-[var(--cyan)]">{j.company}</span>
              <span className="mx-1 text-[var(--text-mute)]">·</span>
              <span className="text-[var(--text)]">{j.title}</span>
            </div>
            <div className="truncate font-mono text-[10px] text-[var(--text-mute)]">
              {j.location} · {j.workMode} · {j.skills.slice(0, 4).join(", ")}
            </div>
          </div>
          <ArrowRight
            className="h-3 w-3 shrink-0 text-[var(--text-mute)] opacity-0 transition-opacity group-hover:opacity-100"
            strokeWidth={1.5}
          />
        </Link>
      ))}
      {top.length === 0 && (
        <div className="rounded-[3px] border border-dashed border-[var(--border)] px-3 py-6 text-center text-[10.5px] text-[var(--text-mute)]">
          inbox empty — saved or applied to all visible jobs
        </div>
      )}
    </div>
  );
}
