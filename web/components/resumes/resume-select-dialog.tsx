"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { CheckCircle2, Circle } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { Job, Resume, ResumeMatch } from "@/lib/types";
import { rankResumesForJob } from "@/lib/resume-scoring";
import { cn } from "@/lib/utils";

function ScoreBar({ value }: { value: number | null }) {
  if (value === null) {
    return <span className="font-mono text-[10px] text-[var(--text-mute)]">no skills listed for this job</span>;
  }
  return (
    <div className="flex items-center gap-2">
      <div className="h-[3px] w-16 rounded-full bg-[var(--bg-2)]">
        <div
          className={cn(
            "h-full rounded-full",
            value >= 70 ? "bg-[var(--acc)]" : value >= 40 ? "bg-[var(--amber)]" : "bg-[var(--text-mute)]",
          )}
          style={{ width: `${value}%` }}
        />
      </div>
      <span className="font-mono text-[10px] text-[var(--text-dim)]">{value}%</span>
    </div>
  );
}

export function ResumeSelectDialog({
  open,
  job,
  resumes,
  onConfirm,
  onSkip,
  onClose,
}: {
  open: boolean;
  job: Job | null;
  resumes: Resume[];
  onConfirm: (resumeId: string) => void;
  onSkip: () => void;
  onClose: () => void;
}) {
  const [selection, setSelection] = useState<{
    jobId: string | null;
    open: boolean;
    resumeId: string | null;
  }>({ jobId: null, open: false, resumeId: null });

  const ranked = useMemo<ResumeMatch[]>(
    () => (job && resumes.length > 0 ? rankResumesForJob(resumes, job) : []),
    [job, resumes],
  );

  const selectedId =
    selection.jobId === (job?.id ?? null) && selection.open === open
      ? selection.resumeId
      : (ranked[0]?.resumeId ?? null);

  const selectResume = useCallback(
    (resumeId: string) => setSelection({ jobId: job?.id ?? null, open, resumeId }),
    [job, open],
  );

  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Enter" && selectedId) {
        e.preventDefault();
        onConfirm(selectedId);
      }
      const idx = parseInt(e.key) - 1;
      if (!isNaN(idx) && idx >= 0 && idx < ranked.length) {
        selectResume(ranked[idx].resumeId);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, selectedId, ranked, onConfirm, selectResume]);

  const noResumes = resumes.length === 0;

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="border-[var(--border-bright)] bg-[var(--bg-elev)] p-0 font-mono sm:max-w-[440px]">
        <DialogHeader className="border-b border-[var(--border)] px-5 py-4">
          <DialogTitle className="font-mono text-[13px] font-medium text-[var(--text)]">
            which resume did you use?
          </DialogTitle>
          {job && (
            <p className="mt-1 font-mono text-[10.5px] text-[var(--text-mute)]">
              {job.company} · {job.title}
            </p>
          )}
        </DialogHeader>

        <div className="px-5 py-4">
          {noResumes ? (
            <div className="flex flex-col items-center gap-3 py-4 text-center">
              <p className="font-mono text-[11.5px] text-[var(--text-dim)]">
                No resumes uploaded yet.
              </p>
              <a
                href="/resumes"
                className="font-mono text-[10.5px] text-[var(--acc)] hover:underline"
              >
                → Upload a resume first
              </a>
            </div>
          ) : (
            <div className="flex flex-col gap-1.5">
              {ranked.map((match, i) => (
                <button
                  key={match.resumeId}
                  onClick={() => selectResume(match.resumeId)}
                  className={cn(
                    "flex w-full items-center gap-3 rounded-[4px] border px-3 py-2.5 text-left transition-all",
                    selectedId === match.resumeId
                      ? "border-[var(--acc)]/60 bg-[var(--acc)]/5"
                      : "border-[var(--border)] hover:border-[var(--border-bright)] hover:bg-[var(--bg-1)]",
                  )}
                >
                  <span className="shrink-0 font-mono text-[9px] text-[var(--text-mute)]">
                    {i + 1}
                  </span>
                  {selectedId === match.resumeId ? (
                    <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-[var(--acc)]" strokeWidth={2} />
                  ) : (
                    <Circle className="h-3.5 w-3.5 shrink-0 text-[var(--border-bright)]" strokeWidth={1.5} />
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-[11.5px] font-medium text-[var(--text)]">
                        {match.resumeName}
                      </span>
                      {i === 0 && (
                        <span className="rounded-[2px] border border-[var(--acc)]/40 px-1.5 py-px font-mono text-[8.5px] text-[var(--acc)]">
                          rec
                        </span>
                      )}
                    </div>
                    <div className="mt-1">
                      <ScoreBar value={match.score} />
                    </div>
                    {selectedId === match.resumeId && (
                      <div className="mt-1.5 font-mono text-[9.5px]">
                        {match.matchedSkills.length > 0 && (
                          <p className="text-[var(--acc)]/80">
                            matched: {match.matchedSkills.slice(0, 4).join(", ")}
                            {match.matchedSkills.length > 4 && ` +${match.matchedSkills.length - 4}`}
                          </p>
                        )}
                        {match.missingSkills.length > 0 && (
                          <p className="text-[var(--text-mute)]">
                            missing: {match.missingSkills.slice(0, 3).join(", ")}
                            {match.missingSkills.length > 3 && ` +${match.missingSkills.length - 3}`}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="flex gap-2.5 border-t border-[var(--border)] px-5 py-3">
          <Button
            variant="outline"
            onClick={onSkip}
            className="h-8 flex-1 font-mono text-[10.5px]"
          >
            skip
          </Button>
          {!noResumes && (
            <Button
              onClick={() => selectedId && onConfirm(selectedId)}
              disabled={!selectedId}
              className="h-8 flex-1 font-mono text-[10.5px]"
            >
              mark applied →
            </Button>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
