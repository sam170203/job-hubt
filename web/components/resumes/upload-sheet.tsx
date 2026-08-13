"use client";

import { useCallback, useRef, useState } from "react";
import { Upload } from "lucide-react";
import { toast } from "sonner";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { Resume } from "@/lib/types";

const ROLE_PROFILES = ["Backend", "ML", "GenAI", "Fullstack", "Data", "Other"];

export function UploadSheet({
  open,
  onClose,
  onUploaded,
  initialFile,
}: {
  open: boolean;
  onClose: () => void;
  onUploaded: (
    file: File,
    meta: { name: string; version: string; tags: string[]; roleProfile?: string },
  ) => Promise<Resume>;
  initialFile?: File | null;
}) {
  const [file, setFile] = useState<File | null>(initialFile ?? null);
  const [name, setName] = useState("");
  const [version, setVersion] = useState("v1");
  const [tagsInput, setTagsInput] = useState("");
  const [roleProfile, setRoleProfile] = useState("");
  const [dragging, setDragging] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback((f: File) => {
    setFile(f);
    if (!name) setName(f.name.replace(/\.pdf$/i, ""));
  }, [name]);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const f = e.dataTransfer.files[0];
      if (f?.type === "application/pdf") handleFile(f);
    },
    [handleFile],
  );

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setSubmitting(true);
    try {
      const tags = tagsInput
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      await onUploaded(file, {
        name: name.trim() || file.name.replace(/\.pdf$/i, ""),
        version: version.trim() || "v1",
        tags,
        roleProfile: roleProfile || undefined,
      });
      toast.success(`Uploaded "${name || file.name}"`);
      onClose();
      setFile(null);
      setName("");
      setVersion("v1");
      setTagsInput("");
      setRoleProfile("");
    } catch {
      toast.error("Upload failed — check the file and try again");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Sheet open={open} onOpenChange={(o) => !o && onClose()}>
      <SheetContent
        side="right"
        className="flex w-[400px] flex-col border-[var(--border)] bg-[var(--bg-elev)] p-0 font-mono sm:max-w-[400px]"
      >
        <SheetHeader className="border-b border-[var(--border)] px-5 py-4">
          <SheetTitle className="font-mono text-[13px] font-medium text-[var(--text)]">
            upload resume
          </SheetTitle>
        </SheetHeader>

        <form onSubmit={onSubmit} className="flex flex-1 flex-col gap-5 overflow-y-auto p-5">
          {/* drop zone */}
          <div
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => fileRef.current?.click()}
            className={cn(
              "flex cursor-pointer flex-col items-center justify-center gap-2 rounded-[4px] border-2 border-dashed py-8 transition-colors",
              dragging
                ? "border-[var(--acc)] bg-[var(--acc)]/5"
                : "border-[var(--border-bright)] hover:border-[var(--acc)]/50 hover:bg-[var(--bg-1)]",
            )}
          >
            <Upload className="h-5 w-5 text-[var(--text-dim)]" strokeWidth={1.5} />
            {file ? (
              <span className="text-center text-[11px] text-[var(--acc)]">{file.name}</span>
            ) : (
              <>
                <span className="text-[11px] text-[var(--text-dim)]">drop PDF here or click to browse</span>
                <span className="text-[10px] text-[var(--text-mute)]">max 10 MB</span>
              </>
            )}
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </div>

          {/* name */}
          <div className="flex flex-col gap-1.5">
            <label className="text-[10px] text-[var(--text-mute)]">name *</label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Backend Resume"
              className="h-8 font-mono text-[11.5px]"
            />
          </div>

          {/* version */}
          <div className="flex flex-col gap-1.5">
            <label className="text-[10px] text-[var(--text-mute)]">version</label>
            <Input
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              placeholder="v1"
              className="h-8 font-mono text-[11.5px]"
            />
          </div>

          {/* tags */}
          <div className="flex flex-col gap-1.5">
            <label className="text-[10px] text-[var(--text-mute)]">tags (comma separated)</label>
            <Input
              value={tagsInput}
              onChange={(e) => setTagsInput(e.target.value)}
              placeholder="Backend, Python, Systems"
              className="h-8 font-mono text-[11.5px]"
            />
          </div>

          {/* role profile */}
          <div className="flex flex-col gap-1.5">
            <label className="text-[10px] text-[var(--text-mute)]">role profile (auto-detected if blank)</label>
            <div className="flex flex-wrap gap-1.5">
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
          </div>

          <div className="mt-auto flex gap-2.5">
            <Button
              type="button"
              variant="outline"
              onClick={onClose}
              className="flex-1 h-8 font-mono text-[11px]"
            >
              cancel
            </Button>
            <Button
              type="submit"
              disabled={!file || submitting}
              className="flex-1 h-8 font-mono text-[11px]"
            >
              {submitting ? "uploading…" : "upload →"}
            </Button>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}
