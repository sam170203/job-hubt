"use client";

import { useState, useRef, useCallback } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Upload, FileText, X, Loader2 } from "lucide-react";
import { uploadResume } from "@/lib/api-client";
import { cn } from "@/lib/utils";

const MAX_BYTES = 10 * 1024 * 1024; // the API has the same limit

export function ResumeUploadDialog({
  open,
  onOpenChange,
  onUploaded,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  onUploaded: () => void;
}) {
  const [dragOver, setDragOver] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [tags, setTags] = useState("");
  const [version, setVersion] = useState("v1");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const pick = useCallback((f: File | undefined) => {
    if (!f) return;
    if (f.type !== "application/pdf") return setError("Only PDF files are accepted.");
    if (f.size > MAX_BYTES) return setError("This file is larger than 10 MB.");
    setFile(f);
    setName(f.name.replace(/\.pdf$/i, ""));
    setError("");
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      pick(e.dataTransfer.files[0]);
    },
    [pick],
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => pick(e.target.files?.[0]),
    [pick],
  );

  const handleUpload = useCallback(async () => {
    if (!file) return;
    setUploading(true);
    setError("");
    try {
      await uploadResume(file, {
        name: name || file.name.replace(/\.pdf$/i, ""),
        version,
        tags: tags ? tags.split(",").map((t) => t.trim()).filter(Boolean) : [],
      });
      setFile(null);
      setName("");
      setTags("");
      setVersion("v1");
      onUploaded();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed. Check connection and try again.");
    } finally {
      setUploading(false);
    }
  }, [file, name, version, tags, onUploaded]);

  const handleClose = useCallback(() => {
    if (!uploading) {
      setFile(null);
      setName("");
      setTags("");
      setVersion("v1");
      setError("");
      onOpenChange(false);
    }
  }, [uploading, onOpenChange]);

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="w-[440px] max-w-[calc(100vw-2rem)] rounded-xl border-[var(--border-bright)] bg-[var(--bg)] p-0 font-mono text-[12px] shadow-2xl">
        <DialogHeader className="border-b border-[var(--border)] px-5 py-3.5">
          <DialogTitle className="flex items-center gap-2 text-[13px] font-medium text-[var(--text)]">
            <Upload className="h-4 w-4 text-[var(--acc)]" strokeWidth={1.5} />
            upload resume
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 px-5 py-4">
          {/* drop zone */}
          {!file ? (
            <div
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              onClick={() => inputRef.current?.click()}
              className={cn(
                "flex cursor-pointer flex-col items-center gap-2 rounded-lg border-2 border-dashed px-6 py-8 transition-colors",
                dragOver
                  ? "border-[var(--acc)] bg-[var(--acc)]/5"
                  : "border-[var(--border)] hover:border-[var(--border-bright)] hover:bg-[var(--bg-1)]/50",
              )}
            >
              <Upload className="h-8 w-8 text-[var(--text-mute)]" strokeWidth={1} />
              <p className="text-[11px] text-[var(--text-dim)]">
                Drag & drop your PDF here, or click to browse
              </p>
              <p className="text-[9.5px] text-[var(--text-mute)]">PDF only · max 10 MB</p>
              <input
                ref={inputRef}
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={handleFileSelect}
              />
            </div>
          ) : (
            <div className="flex items-center gap-3 rounded-lg border border-[var(--border)] bg-[var(--bg-1)]/50 px-3 py-2.5">
              <FileText className="h-5 w-5 shrink-0 text-[var(--acc)]" strokeWidth={1.5} />
              <div className="min-w-0 flex-1">
                <p className="truncate text-[11px] text-[var(--text)]">{file.name}</p>
                <p className="text-[9.5px] text-[var(--text-mute)]">
                  {(file.size / 1024).toFixed(1)} KB
                </p>
              </div>
              <button
                onClick={() => setFile(null)}
                className="shrink-0 rounded p-0.5 text-[var(--text-mute)] hover:text-[var(--text)]"
                disabled={uploading}
              >
                <X className="h-4 w-4" strokeWidth={1.5} />
              </button>
            </div>
          )}

          {/* metadata fields */}
          <div className="space-y-2.5">
            <div>
              <label className="mb-1 block text-[9.5px] text-[var(--text-mute)]">name</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. ML Engineer Resume"
                className="w-full rounded-[3px] border border-[var(--border)] bg-[var(--bg-1)] px-2.5 py-1.5 text-[11px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/50"
              />
            </div>
            <div className="flex gap-3">
              <div className="flex-1">
                <label className="mb-1 block text-[9.5px] text-[var(--text-mute)]">version</label>
                <input
                  value={version}
                  onChange={(e) => setVersion(e.target.value)}
                  placeholder="v1"
                  className="w-full rounded-[3px] border border-[var(--border)] bg-[var(--bg-1)] px-2.5 py-1.5 text-[11px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/50"
                />
              </div>
              <div className="flex-1">
                <label className="mb-1 block text-[9.5px] text-[var(--text-mute)]">tags</label>
                <input
                  value={tags}
                  onChange={(e) => setTags(e.target.value)}
                  placeholder="ML, Python, CV"
                  className="w-full rounded-[3px] border border-[var(--border)] bg-[var(--bg-1)] px-2.5 py-1.5 text-[11px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/50"
                />
              </div>
            </div>
          </div>

          {error && (
            <p className="rounded-[3px] border border-[var(--red)]/50 bg-[var(--red)]/5 px-2.5 py-1.5 text-[10.5px] text-[var(--red)]">
              {error}
            </p>
          )}
        </div>

        {/* footer */}
        <div className="flex items-center justify-end gap-2 border-t border-[var(--border)] px-5 py-3">
          <button
            onClick={handleClose}
            className="rounded-[3px] border border-[var(--border-bright)] px-3 py-1.5 text-[10.5px] text-[var(--text-dim)] transition-colors hover:text-[var(--text)]"
            disabled={uploading}
          >
            cancel
          </button>
          <button
            onClick={handleUpload}
            disabled={!file || uploading}
            className={cn(
              "flex items-center gap-1.5 rounded-[3px] px-3 py-1.5 text-[10.5px] transition-colors",
              !file || uploading
                ? "cursor-not-allowed border border-[var(--border)] text-[var(--text-mute)]"
                : "border border-[var(--acc)]/50 text-[var(--acc)] hover:bg-[var(--acc)]/5",
            )}
          >
            {uploading && <Loader2 className="h-3 w-3 animate-spin" strokeWidth={2} />}
            {uploading ? "uploading…" : "upload"}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
