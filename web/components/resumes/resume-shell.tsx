"use client";

import { useEffect, useState, useCallback } from "react";
import { FileText, Loader2 } from "lucide-react";
import type { Resume } from "@/lib/types";
import { fetchResumes, deleteResume } from "@/lib/api-client";
import { ResumeList } from "@/components/resumes/resume-list";
import { ResumeUploadDialog } from "@/components/resumes/resume-upload-dialog";
import { ResumeJobMatchPanel } from "@/components/resumes/resume-job-match-panel";
import { useJobs } from "@/lib/jobs-context";
import { cn } from "@/lib/utils";

type View = "list" | "detail";

export function ResumeShell() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Resume | null>(null);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [view, setView] = useState<View>("list");
  const { jobs } = useJobs();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchResumes();
      setResumes(data);
    } catch {
      // offline — keep current
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function loadOnMount() {
      try {
        const data = await fetchResumes();
        if (!cancelled) setResumes(data);
      } catch {
        // offline — keep current
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadOnMount();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleSelect = useCallback((r: Resume) => {
    setSelected(r);
    setView("detail");
  }, []);

  const handleUploaded = useCallback(() => {
    setUploadOpen(false);
    load();
  }, [load]);

  const handleDelete = useCallback(async (id: string) => {
    await deleteResume(id);
    if (selected?.id === id) setSelected(null);
    load();
  }, [load, selected]);

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center gap-3">
        <Loader2 className="h-5 w-5 animate-spin text-[var(--text-mute)]" />
        <span className="font-mono text-[12px] text-[var(--text-dim)]">loading resumes…</span>
      </div>
    );
  }

  return (
    <>
      <div className="flex flex-1">
        {/* sidebar */}
        <div className={cn("w-80 shrink-0", view === "detail" && "hidden lg:block")}>
          <ResumeList
            resumes={resumes}
            selectedId={selected?.id ?? null}
            onSelect={handleSelect}
            onUpload={() => setUploadOpen(true)}
          />
        </div>

        {/* main panel */}
        <div className={cn("flex-1", view === "list" && "hidden lg:flex")}>
          {selected ? (
            <ResumeJobMatchPanel
              resume={selected}
              jobs={jobs}
              resumes={resumes}
              onBack={() => setView("list")}
              onDelete={handleDelete}
            />
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
              <FileText className="h-10 w-10 text-[var(--text-mute)]" strokeWidth={1} />
              <p className="font-mono text-[13px] text-[var(--text-dim)]">
                Select a resume or upload a new one
              </p>
              <button
                onClick={() => setUploadOpen(true)}
                className="rounded-[3px] border border-[var(--acc)]/50 px-4 py-2 font-mono text-[11px] text-[var(--acc)] hover:bg-[var(--acc)]/5"
              >
                + Upload Resume
              </button>
            </div>
          )}
        </div>
      </div>

      <ResumeUploadDialog
        open={uploadOpen}
        onOpenChange={setUploadOpen}
        onUploaded={handleUploaded}
      />
    </>
  );
}
