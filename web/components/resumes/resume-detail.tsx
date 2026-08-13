"use client";

import { useState } from "react";
import { Download, Pencil, Trash2, Check, X } from "lucide-react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import type { Resume } from "@/lib/types";
import { cn } from "@/lib/utils";
import { BASE_URL } from "@/lib/api-client";

const ROLE_PROFILES = ["Backend", "ML", "GenAI", "Fullstack", "Data", "Other"];

function StatBar({ label, value, max }: { label: string; value: number; max: number }) {
  const pct = max > 0 ? Math.round((value / max) * 100) : 0;
  return (
    <div className="flex flex-col gap-1">
      <div className="flex justify-between font-mono text-[10px]">
        <span className="text-[var(--text-mute)]">{label}</span>
        <span className="text-[var(--text-dim)]">{value}</span>
      </div>
      <div className="h-[3px] rounded-full bg-[var(--bg-2)]">
        <div
          className="h-full rounded-full bg-[var(--acc)]"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export function ResumeDetail({
  resume,
  onUpdate,
  onDelete,
}: {
  resume: Resume;
  onUpdate: (patch: { name?: string; tags?: string[]; version?: string; roleProfile?: string }) => Promise<void>;
  onDelete: () => Promise<void>;
}) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(resume.name);
  const [version, setVersion] = useState(resume.version);
  const [tagsInput, setTagsInput] = useState(resume.tags.join(", "));
  const [roleProfile, setRoleProfile] = useState(resume.roleProfile ?? "");
  const [deleting, setDeleting] = useState(false);
  const [saving, setSaving] = useState(false);

  const saveEdit = async () => {
    setSaving(true);
    try {
      await onUpdate({
        name: name.trim(),
        version: version.trim(),
        tags: tagsInput.split(",").map((t) => t.trim()).filter(Boolean),
        roleProfile: roleProfile || undefined,
      });
      setEditing(false);
      toast.success("Resume updated");
    } catch {
      toast.error("Update failed");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm(`Delete "${resume.name}"? This cannot be undone.`)) return;
    setDeleting(true);
    try {
      await onDelete();
      toast.success("Resume deleted");
    } catch {
      toast.error("Delete failed");
      setDeleting(false);
    }
  };

  const maxApps = resume.applicationsCount || 1;

  return (
    <div className="flex h-full flex-col overflow-y-auto px-6 py-5">
      {/* header */}
      <div className="mb-5 flex items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          {editing ? (
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mb-1 h-8 font-mono text-[15px] font-medium"
              autoFocus
            />
          ) : (
            <h2 className="font-mono text-[18px] font-medium text-[var(--cyan)]">
              {resume.name}
            </h2>
          )}
          <div className="mt-1 flex items-center gap-2">
            {editing ? (
              <Input
                value={version}
                onChange={(e) => setVersion(e.target.value)}
                className="h-6 w-16 font-mono text-[10px]"
                placeholder="v1"
              />
            ) : (
              <span className="font-mono text-[10.5px] text-[var(--text-mute)]">{resume.version}</span>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {editing ? (
            <>
              <button onClick={saveEdit} disabled={saving} className="rounded-[3px] p-1.5 text-[var(--acc)] hover:bg-[var(--acc)]/10">
                <Check className="h-3.5 w-3.5" strokeWidth={2} />
              </button>
              <button onClick={() => setEditing(false)} className="rounded-[3px] p-1.5 text-[var(--text-dim)] hover:bg-[var(--bg-1)]">
                <X className="h-3.5 w-3.5" strokeWidth={2} />
              </button>
            </>
          ) : (
            <button onClick={() => setEditing(true)} className="rounded-[3px] p-1.5 text-[var(--text-dim)] hover:bg-[var(--bg-1)] hover:text-[var(--text)]">
              <Pencil className="h-3.5 w-3.5" strokeWidth={1.5} />
            </button>
          )}
        </div>
      </div>

      <div className="mb-5 border-t border-[var(--border)]" />

      {/* role profile */}
      <div className="mb-5">
        <SectionLabel>role profile</SectionLabel>
        {editing ? (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {ROLE_PROFILES.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setRoleProfile(roleProfile === p ? "" : p)}
                className={cn(
                  "rounded-[3px] border px-2.5 py-1 font-mono text-[10px] transition-colors",
                  roleProfile === p
                    ? "border-[var(--acc)] bg-[var(--acc)]/10 text-[var(--acc)]"
                    : "border-[var(--border-bright)] text-[var(--text-dim)] hover:border-[var(--acc)]/50",
                )}
              >
                {p}
              </button>
            ))}
          </div>
        ) : (
          <div className="mt-1.5">
            <span className="rounded-[3px] border border-[var(--acc)]/40 px-2 py-0.5 font-mono text-[10.5px] text-[var(--acc)]">
              {resume.roleProfile ?? "—"}
            </span>
          </div>
        )}
      </div>

      {/* tags */}
      <div className="mb-5">
        <SectionLabel>tags</SectionLabel>
        {editing ? (
          <Input
            value={tagsInput}
            onChange={(e) => setTagsInput(e.target.value)}
            placeholder="Backend, Python, Systems"
            className="mt-2 h-8 font-mono text-[11px]"
          />
        ) : (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {resume.tags.length > 0 ? resume.tags.map((t) => (
              <span key={t} className="rounded-[2px] bg-[var(--bg-2)] px-2 py-0.5 font-mono text-[10px] text-[var(--text-dim)]">
                {t}
              </span>
            )) : <span className="font-mono text-[10px] text-[var(--text-mute)]">no tags</span>}
          </div>
        )}
      </div>

      {/* skills */}
      <div className="mb-5">
        <SectionLabel>extracted skills ({resume.extractedSkills.length})</SectionLabel>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {resume.extractedSkills.length > 0 ? (
            resume.extractedSkills.map((s) => (
              <span
                key={s}
                className="rounded-[2px] border border-[var(--border-bright)] px-2 py-0.5 font-mono text-[9.5px] text-[var(--text-dim)]"
              >
                {s}
              </span>
            ))
          ) : (
            <span className="font-mono text-[10px] text-[var(--text-mute)]">no skills extracted</span>
          )}
        </div>
      </div>

      {/* analytics */}
      <div className="mb-5">
        <SectionLabel>performance</SectionLabel>
        <div className="mt-3 flex flex-col gap-3">
          <StatBar label="applications" value={resume.applicationsCount} max={maxApps} />
          <StatBar label="interviews" value={resume.interviewsCount} max={maxApps} />
          <StatBar label="offers" value={resume.offersCount} max={maxApps} />
        </div>
        {resume.applicationsCount > 0 && (
          <p className="mt-2 font-mono text-[10px] text-[var(--text-mute)]">
            interview rate:{" "}
            <span className="text-[var(--acc)]">
              {Math.round((resume.interviewsCount / resume.applicationsCount) * 100)}%
            </span>
          </p>
        )}
      </div>

      <div className="mb-5 border-t border-[var(--border)]" />

      {/* actions */}
      <div className="flex gap-2.5">
        <a
          href={`${BASE_URL}/api/resumes/${resume.id}/download`}
          target="_blank"
          rel="noopener noreferrer"
          className="flex flex-1 items-center justify-center gap-1.5 rounded-[3px] border border-[var(--border-bright)] px-3 py-1.5 font-mono text-[10.5px] text-[var(--text-dim)] transition-colors hover:border-[var(--acc)]/50 hover:text-[var(--acc)]"
        >
          <Download className="h-3 w-3" strokeWidth={1.5} />
          download
        </a>
        <button
          onClick={handleDelete}
          disabled={deleting}
          className="flex items-center gap-1.5 rounded-[3px] border border-red-900/40 px-3 py-1.5 font-mono text-[10.5px] text-red-400/70 transition-colors hover:border-red-500/50 hover:text-red-400"
        >
          <Trash2 className="h-3 w-3" strokeWidth={1.5} />
          {deleting ? "deleting…" : "delete"}
        </button>
      </div>
    </div>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <span className="font-mono text-[10px] uppercase tracking-widest text-[var(--text-mute)]">
      {children}
    </span>
  );
}
