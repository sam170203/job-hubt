"use client";

import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import {
  deleteDraft,
  editDraft,
  fetchDrafts,
  fetchGmailStatus,
  openDraft,
  resolveDraft,
  sendDraft,
} from "@/lib/api-client";
import { errorMessage } from "@/lib/http";
import { useJobs } from "@/lib/jobs-context";
import type { Draft, DraftKind } from "@/lib/types";
import { cn } from "@/lib/utils";

const KIND_LABEL: Record<DraftKind, string> = {
  follow_up_1: "follow-up",
  follow_up_2: "second follow-up",
  scheduling: "scheduling",
  outreach: "outreach",
};

export function useDraftDialog() {
  const { noteChange } = useJobs();
  const [draft, setDraft] = useState<Draft | null>(null);

  const openFor = useCallback(
    async (jobId: string, kind: DraftKind) => {
      try {
        setDraft(await openDraft(jobId, kind));
        noteChange();
      } catch (err) {
        toast.error(errorMessage(err));
      }
    },
    [noteChange],
  );

  const dialog = draft && (
    <DraftDialog
      key={draft.id}
      initial={draft}
      onClose={() => {
        setDraft(null);
        noteChange();
      }}
    />
  );
  return { openFor, openExisting: setDraft, dialog };
}

const FIELD =
  "w-full rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg)] px-2.5 py-2 font-mono text-[16px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/60 disabled:opacity-60 sm:text-[12px]";
const BUTTON =
  "h-8 rounded-[3px] border border-[var(--border-bright)] px-3 font-mono text-[11px] text-[var(--text-dim)] transition-colors hover:text-[var(--text)] disabled:cursor-not-allowed disabled:opacity-40";
const PRIMARY =
  "border-[var(--acc)]/50 bg-[rgba(74,222,128,.08)] text-[var(--acc)] hover:bg-[rgba(74,222,128,.14)] hover:text-[var(--acc)]";

function DraftDialog({ initial, onClose }: { initial: Draft; onClose: () => void }) {
  const [draft, setDraft] = useState(initial);
  const [form, setForm] = useState({
    recipient: initial.recipient ?? "",
    subject: initial.subject,
    body: initial.body,
  });
  const [gmail, setGmail] = useState<{ canSend: boolean; reason: string | null } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetchGmailStatus().then(setGmail, (err) =>
      setGmail({ canSend: false, reason: errorMessage(err) }),
    );
  }, []);

  const editable = draft.status === "draft" || draft.status === "failed";
  const dirty =
    form.recipient.trim() !== (draft.recipient ?? "") ||
    form.subject !== draft.subject ||
    form.body !== draft.body;

  /** Runs one request at a time and shows its error. */
  async function run(task: () => Promise<void>) {
    setBusy(true);
    try {
      await task();
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (dirty) setDraft(await editDraft(draft.id, form));
  }

  const send = () =>
    run(async () => {
      await save();
      try {
        await sendDraft(draft.id);
      } catch (err) {
        // The server knows whether it failed or is unclear. Show that state.
        const latest = (await fetchDrafts()).find((d) => d.id === draft.id);
        if (latest) setDraft(latest);
        throw err;
      }
      toast.success(`Email sent to ${form.recipient.trim()}`);
      onClose();
    });

  const resolve = (sent: boolean) =>
    run(async () => {
      if (editable) await save();
      const updated = await resolveDraft(draft.id, sent);
      if (sent) {
        toast.success("Marked as sent");
        onClose();
      } else {
        setDraft(updated);
      }
    });

  const close = () =>
    run(async () => {
      if (editable) await save();
      onClose();
    });

  const set = (key: keyof typeof form) => (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
  ) => setForm((f) => ({ ...f, [key]: e.target.value }));

  return (
    <Dialog open onOpenChange={(open) => !open && !busy && void close()}>
      <DialogContent className="max-h-[calc(100dvh-2rem)] gap-0 overflow-y-auto rounded-md border border-[var(--border-bright)] bg-[var(--bg-elev)] p-0 font-mono sm:max-w-[560px]">
        <div className="border-b border-[var(--border)] px-5 py-4 pr-12">
          <DialogTitle className="font-mono text-[13px] font-medium text-[var(--text)]">
            {KIND_LABEL[draft.kind]} email
          </DialogTitle>
          <DialogDescription className="mt-1 text-[11px] text-[var(--text-mute)]">
            {draft.company} · {draft.title}
          </DialogDescription>
        </div>

        {(draft.status === "unknown" || draft.status === "sending") && (
          <div role="alert" className="border-b border-[var(--border)] px-5 py-4 text-[12px]">
            <p className="text-[var(--amber)]">
              We could not confirm whether this email went out. Check your Gmail Sent folder.
            </p>
            <div className="mt-3 flex gap-2">
              <button disabled={busy} onClick={() => resolve(true)} className={BUTTON}>
                it was sent
              </button>
              <button disabled={busy} onClick={() => resolve(false)} className={BUTTON}>
                it was not sent
              </button>
            </div>
          </div>
        )}

        <div className="space-y-3 px-5 py-4 text-[11px] text-[var(--text-mute)]">
          <label className="block">
            to
            <input
              type="email"
              value={form.recipient}
              onChange={set("recipient")}
              disabled={!editable}
              placeholder="recruiter@company.com"
              className={cn(FIELD, "mt-1")}
            />
          </label>
          <label className="block">
            subject
            <input
              value={form.subject}
              onChange={set("subject")}
              disabled={!editable}
              className={cn(FIELD, "mt-1")}
            />
          </label>
          <label className="block">
            message
            <textarea
              value={form.body}
              onChange={set("body")}
              disabled={!editable}
              rows={11}
              className={cn(FIELD, "mt-1 resize-y leading-relaxed")}
            />
          </label>
          {draft.status === "failed" && draft.error && (
            <p role="alert" className="text-[var(--red)]">
              Not sent: {draft.error}
            </p>
          )}
          {editable && gmail && !gmail.canSend && (
            <p className="leading-relaxed">
              Sending from JobOS is off. {gmail.reason} You can still copy it or open it in your
              mail app.
            </p>
          )}
        </div>

        {editable && (
          <div className="flex flex-wrap items-center gap-2 border-t border-[var(--border)] px-5 py-3">
            <button
              disabled={busy}
              onClick={() =>
                run(async () => {
                  await deleteDraft(draft.id);
                  onClose();
                })
              }
              className={cn(BUTTON, "hover:border-[var(--red)]/50 hover:text-[var(--red)]")}
            >
              delete
            </button>
            <span className="flex-1" />
            <button
              onClick={() =>
                navigator.clipboard.writeText(form.body).then(
                  () => toast.success("Message copied"),
                  () => toast.error("Could not copy. Select the text instead."),
                )
              }
              className={BUTTON}
            >
              copy
            </button>
            <a
              href={`mailto:${encodeURIComponent(form.recipient.trim())}?subject=${encodeURIComponent(form.subject)}&body=${encodeURIComponent(form.body)}`}
              className={cn(BUTTON, "inline-flex items-center")}
            >
              mail app
            </a>
            <button disabled={busy} onClick={() => resolve(true)} className={BUTTON}>
              i sent it myself
            </button>
            <button
              disabled={busy || !gmail?.canSend || !form.recipient.trim()}
              onClick={send}
              className={cn(BUTTON, PRIMARY)}
            >
              {busy ? "working…" : "send"}
            </button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
