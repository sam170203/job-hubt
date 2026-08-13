"use client";

import { useState, useMemo } from "react";
import {
  ArrowLeft,
  Trash2,
  Check,
  X,
  Award,
  Target,
  Loader2,
} from "lucide-react";
import type { Job, Resume, ResumeMatch } from "@/lib/types";
import { rankResumesForJob } from "@/lib/resume-scoring";
import { SkillChip } from "@/components/term/skill-chip";
import { TimeAgo } from "@/components/term/time-ago";
import { cn } from "@/lib/utils";

const PROFILE_COLORS: Record<string, string> = {
  Backend: "text-[var(--acc)] border-[var(--acc)]/40",
  ML: "text-[var(--cyan)] border-[var(--cyan)]/40",
  GenAI: "text-[var(--amber)] border-[var(--amber)]/40",
  Fullstack: "text-purple-400 border-purple-400/40",
  Data: "text-orange-400 border-orange-400/40",
};

function interviewRate(r: Resume): string {
  if (r.applicationsCount === 0) return "—";
  return Math.round((r.interviewsCount / r.applicationsCount) * 100) + "%";
}

function offerRate(r: Resume): string {
  if (r.applicationsCount === 0) return "—";
  return Math.round((r.offersCount / r.applicationsCount) * 100) + "%";
}

interface Props {
  resume: Resume;
  jobs: Job[];
  resumes: Resume[];
  onBack: () => void;
  onDelete: (id: string) => void;
}

export function ResumeJobMatchPanel({ resume, jobs, resumes, onBack, onDelete }: Props) {
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const selectedJob = useMemo(
    () => jobs.find((j) => j.id === selectedJobId) ?? null,
    [jobs, selectedJobId],
  );

  const match = useMemo((): ResumeMatch | null => {
    if (!selectedJob) return null;
    const all = rankResumesForJob(resumes, selectedJob);
    return all.find((m) => m.resumeId === resume.id) ?? null;
  }, [resume, selectedJob, resumes]);

  const bestForJob = useMemo((): ResumeMatch | null => {
    if (!selectedJob) return null;
    const all = rankResumesForJob(resumes, selectedJob);
    return all[0] ?? null;
  }, [selectedJob, resumes]);

  const isRecommended = bestForJob?.resumeId === resume.id;

  const profileColor = PROFILE_COLORS[resume.roleProfile ?? ""] ?? "text-[var(--text-dim)] border-[var(--border-bright)]";

  return (
    <div className="flex h-full flex-col">
      {/* header */}
      <div className="flex items-center justify-between border-b border-[var(--border)] px-5 py-3">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="rounded-[3px] p-1 text-[var(--text-mute)] hover:text-[var(--text)]"
          >
            <ArrowLeft className="h-4 w-4" strokeWidth={1.5} />
          </button>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[13px] font-medium text-[var(--text)]">
                {resume.name}
              </span>
              <span className={cn("rounded-[2px] border px-1.5 py-px font-mono text-[9px]", profileColor)}>
                {resume.roleProfile ?? "Other"}
              </span>
              <span className="font-mono text-[9px] text-[var(--text-mute)]">
                {resume.version}
              </span>
            </div>
            <div className="mt-0.5 font-mono text-[9.5px] text-[var(--text-mute)]">
              uploaded <TimeAgo iso={resume.uploadedAt} /> ago
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {confirmDelete ? (
            <div className="flex items-center gap-1.5 rounded-[3px] border border-[var(--red)]/50 bg-[var(--red)]/5 px-2.5 py-1.5">
              <span className="font-mono text-[10px] text-[var(--red)]">delete?</span>
              <button
                onClick={() => { onDelete(resume.id); setConfirmDelete(false); }}
                className="font-mono text-[10px] text-[var(--red)] underline hover:no-underline"
              >
                yes
              </button>
              <button
                onClick={() => setConfirmDelete(false)}
                className="font-mono text-[10px] text-[var(--text-mute)] underline hover:no-underline"
              >
                no
              </button>
            </div>
          ) : (
            <button
              onClick={() => setConfirmDelete(true)}
              className="rounded-[3px] p-1.5 text-[var(--text-mute)] hover:text-[var(--red)]"
            >
              <Trash2 className="h-3.5 w-3.5" strokeWidth={1.5} />
            </button>
          )}
        </div>
      </div>

      <div className="flex min-h-0 flex-1">
        {/* resume info */}
        <div className="w-72 shrink-0 overflow-y-auto border-r border-[var(--border)] p-4">
          {/* stats */}
          <SectionLabel>performance</SectionLabel>
          <div className="mb-4 mt-2 grid grid-cols-2 gap-2">
            <StatBox label="applications" value={String(resume.applicationsCount)} />
            <StatBox label="interviews" value={String(resume.interviewsCount)} tone="amber" />
            <StatBox label="offers" value={String(resume.offersCount)} tone="acc" />
            <StatBox label="hit rate" value={interviewRate(resume)} />
          </div>
          <StatBox label="offer rate" value={offerRate(resume)} tone="acc" className="mb-4" />

          {/* skills */}
          <SectionLabel>skills</SectionLabel>
          <div className="mb-4 mt-2 flex flex-wrap gap-1.5">
            {resume.extractedSkills.length === 0 ? (
              <span className="font-mono text-[10px] text-[var(--text-mute)]">none extracted</span>
            ) : (
              resume.extractedSkills.map((s) => <SkillChip key={s} label={s} />)
            )}
          </div>

          {/* tags */}
          {resume.tags.length > 0 && (
            <>
              <SectionLabel>tags</SectionLabel>
              <div className="mb-4 mt-2 flex flex-wrap gap-1">
                {resume.tags.map((t) => (
                  <span key={t} className="rounded-[2px] bg-[var(--bg-2)] px-1.5 py-px font-mono text-[9px] text-[var(--text-mute)]">
                    {t}
                  </span>
                ))}
              </div>
            </>
          )}
        </div>

        {/* match panel */}
        <div className="flex flex-1 flex-col overflow-y-auto">
          {/* job selector */}
          <div className="border-b border-[var(--border)] p-4">
            <label className="mb-1.5 block font-mono text-[9.5px] text-[var(--text-mute)]">
              match against job
            </label>
            <select
              value={selectedJobId ?? ""}
              onChange={(e) => setSelectedJobId(e.target.value || null)}
              className="w-full rounded-[3px] border border-[var(--border)] bg-[var(--bg-1)] px-2.5 py-1.5 font-mono text-[11px] text-[var(--text)] outline-none focus:border-[var(--acc)]/50"
            >
              <option value="">— select a job —</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.company} — {j.title}
                </option>
              ))}
            </select>
          </div>

          {/* match results */}
          {selectedJob && match ? (
            <div className="flex-1 p-4">
              {/* Job header */}
              <div className="mb-4 rounded-[4px] border border-[var(--border)] bg-[var(--bg-1)]/50 px-4 py-3">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-mono text-[12px] font-medium text-[var(--cyan)]">
                      {selectedJob.company}
                    </span>
                    <span className="mx-1.5 font-mono text-[11px] text-[var(--text-dim)]">
                      /
                    </span>
                    <span className="font-mono text-[11px] text-[var(--text)]">
                      {selectedJob.title}
                    </span>
                  </div>
                  {isRecommended && (
                    <span className="flex items-center gap-1 rounded-[3px] border border-[var(--acc)]/50 bg-[var(--acc)]/5 px-2 py-1 font-mono text-[9px] text-[var(--acc)]">
                      <Award className="h-3 w-3" strokeWidth={1.5} />
                      recommended
                    </span>
                  )}
                </div>
              </div>

              {/* Match score card */}
              <div className="mb-4 grid grid-cols-2 gap-3">
                <MatchCard
                  label="overall match"
                  value={match.score}
                  format="pct"
                />
                <MatchCard
                  label="ATS score"
                  value={match.atsScore}
                  format="raw"
                />
              </div>

              {/* Skill breakdown */}
              <div className="mb-4">
                <SectionLabel>
                  matched skills ({match.matchedSkills.length})
                </SectionLabel>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {match.matchedSkills.length === 0 ? (
                    <span className="font-mono text-[10px] text-[var(--text-mute)]">none</span>
                  ) : (
                    match.matchedSkills.map((s) => (
                      <span key={s} className="flex items-center gap-1 rounded-[2px] border border-[var(--acc)]/40 bg-[var(--acc)]/5 px-1.5 py-px font-mono text-[9.5px] text-[var(--acc)]">
                        <Check className="h-2.5 w-2.5" strokeWidth={2.5} />
                        {s}
                      </span>
                    ))
                  )}
                </div>
              </div>

              <div className="mb-4">
                <SectionLabel>
                  missing skills ({match.missingSkills.length})
                </SectionLabel>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {match.missingSkills.length === 0 ? (
                    <span className="font-mono text-[10px] text-[var(--text-mute)]">none</span>
                  ) : (
                    match.missingSkills.map((s) => (
                      <span key={s} className="flex items-center gap-1 rounded-[2px] border border-[var(--red)]/40 bg-[var(--red)]/5 px-1.5 py-px font-mono text-[9.5px] text-[var(--red)]/80">
                        <X className="h-2.5 w-2.5" strokeWidth={2.5} />
                        {s}
                      </span>
                    ))
                  )}
                </div>
              </div>

              {/* component breakdown */}
              {match.totalJobSkills !== undefined && (
                <div>
                  <SectionLabel>coverage</SectionLabel>
                  <div className="mt-2 space-y-1.5">
                    <CompRow label="skills matched" value={match.matchedSkills.length} />
                    <CompRow label="total job skills" value={match.totalJobSkills} />
                  </div>
                </div>
              )}

              {/* other resumes comparison */}
              {resumes.length > 1 && (
                <div className="mt-5 border-t border-[var(--border)] pt-4">
                  <SectionLabel>other resumes for this job</SectionLabel>
                  <div className="mt-2 space-y-1.5">
                    {rankResumesForJob(resumes, selectedJob)
                      .filter((m) => m.resumeId !== resume.id)
                      .slice(0, 3)
                      .map((m) => (
                        <div key={m.resumeId} className="flex items-center justify-between rounded-[3px] border border-[var(--border)] px-3 py-2">
                          <span className="font-mono text-[10.5px] text-[var(--text-dim)]">
                            {m.resumeName}
                          </span>
                          <div className="flex items-center gap-2">
                            <span className={cn(
                              "font-mono text-[10px] tabular-nums",
                              m.score >= 0.65 ? "text-[var(--acc)]" : m.score >= 0.5 ? "text-[var(--amber)]" : "text-[var(--red)]",
                            )}>
                              {Math.round(m.score * 100)}%
                            </span>
                            {m.score > match.score && (
                              <span className="font-mono text-[9px] text-[var(--amber)]">better</span>
                            )}
                          </div>
                        </div>
                      ))}
                  </div>
                </div>
              )}
            </div>
          ) : selectedJob && !match ? (
            <div className="flex flex-1 items-center justify-center gap-2 text-[var(--text-mute)]">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span className="font-mono text-[11px]">computing match…</span>
            </div>
          ) : (
            <div className="flex flex-1 items-center justify-center gap-2 text-[var(--text-mute)]">
              <Target className="h-5 w-5" strokeWidth={1} />
              <span className="font-mono text-[11px]">
                select a job to see match score
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-2">
      <span className="shrink-0 font-mono text-[9px] uppercase tracking-[0.14em] text-[var(--text-mute)]">
        {children}
      </span>
      <div className="h-px flex-1 bg-[var(--border)]" />
    </div>
  );
}

function StatBox({
  label,
  value,
  tone,
  className,
}: {
  label: string;
  value: string;
  tone?: "acc" | "amber";
  className?: string;
}) {
  const valueClass = tone === "acc"
    ? "text-[var(--acc)]"
    : tone === "amber"
      ? "text-[var(--amber)]"
      : "text-[var(--text)]";
  return (
    <div className={cn("rounded-[3px] border border-[var(--border)] px-2.5 py-2", className)}>
      <div className="font-mono text-[9px] text-[var(--text-mute)]">{label}</div>
      <div className={cn("font-mono text-[13px] font-medium tabular-nums", valueClass)}>{value}</div>
    </div>
  );
}

function MatchCard({
  label,
  value,
  format,
}: {
  label: string;
  value: number;
  format: "pct" | "raw";
}) {
  const display = format === "pct" ? Math.round(value * 100) : Math.round(value);
  const tone = format === "pct"
    ? value >= 0.65 ? "high" : value >= 0.5 ? "mid" : "low"
    : value >= 70 ? "high" : value >= 50 ? "mid" : "low";

  const colors = {
    high: "border-[var(--acc)]/40 bg-[var(--acc)]/5 text-[var(--acc)]",
    mid: "border-[var(--amber)]/40 bg-[var(--amber)]/5 text-[var(--amber)]",
    low: "border-[var(--red)]/40 bg-[var(--red)]/5 text-[var(--red)]",
  }[tone];

  return (
    <div className={cn("rounded-[4px] border px-4 py-3", colors)}>
      <div className="font-mono text-[9px] uppercase tracking-[0.1em] opacity-70">{label}</div>
      <div className="mt-1 font-mono text-[22px] font-medium tabular-nums">{display}<span className="text-[12px] opacity-60">{format === "pct" ? "%" : "/100"}</span></div>
    </div>
  );
}

function CompRow({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center justify-between rounded-[2px] px-2 py-1 font-mono text-[10.5px]">
      <span className="text-[var(--text-dim)]">{label}</span>
      <span className="tabular-nums text-[var(--text)]">{value}</span>
    </div>
  );
}
