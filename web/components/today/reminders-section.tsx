"use client";

import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { actOnReminder, fetchDrafts, fetchDueReminders } from "@/lib/api-client";
import { errorMessage } from "@/lib/http";
import { useJobs } from "@/lib/jobs-context";
import { formatWhen } from "@/lib/snooze";
import type { Draft, DraftKind, Reminder } from "@/lib/types";
import { useDraftDialog } from "@/components/today/draft-dialog";
import { SnoozeMenu } from "@/components/today/snooze-menu";
import { Card, Divider, EmptyRow, LoadError, SectionTitle } from "@/components/today/today-ui";
import { cn } from "@/lib/utils";

const ACTION =
  "rounded px-1.5 py-1 text-[10.5px] text-[var(--text-mute)] transition-colors hover:bg-[var(--bg-2)] hover:text-[var(--text)]";

const DRAFT_NOTE: Record<Draft["status"], string> = {
  draft: "draft",
  sending: "sending",
  sent: "sent",
  failed: "not sent",
  unknown: "please check",
};

export function RemindersSection() {
  const { revision, noteChange, moveCardToStage } = useJobs();
  const [reminders, setReminders] = useState<Reminder[] | null>(null);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    () =>
      Promise.all([fetchDueReminders(), fetchDrafts()]).then(
        ([due, all]) => {
          setReminders(due);
          setDrafts(all.filter((d) => d.status !== "sent"));
          setError(null);
        },
        (err) => setError(errorMessage(err)),
      ),
    [],
  );

  // Any change to a job may add or close reminders.
  useEffect(() => {
    void load();
  }, [load, revision]);

  const { openFor, openExisting, dialog } = useDraftDialog();

  const act = async (r: Reminder, action: "done" | "dismiss" | "snooze", until?: string) => {
    try {
      await actOnReminder(r.id, action, until);
      if (until) toast.success(`Reminder moved to ${formatWhen(until)}`);
    } catch (err) {
      toast.error(errorMessage(err));
    }
    noteChange();
  };

  return (
    <Card>
      <SectionTitle
        count={reminders?.length ?? 0}
        countTone={reminders?.length ? "amber" : "neutral"}
      >
        Reminders
      </SectionTitle>

      {error ? (
        <LoadError message={error} onRetry={load} />
      ) : reminders === null ? (
        <EmptyRow>Loading…</EmptyRow>
      ) : reminders.length === 0 ? (
        <EmptyRow>Nothing due right now.</EmptyRow>
      ) : (
        <ul>
          {reminders.map((r, i) => (
            <li key={r.id}>
              {i > 0 && <Divider />}
              <div className="py-2">
                <div className="truncate font-mono text-[11px]">
                  <span className="font-medium text-[var(--cyan)]">{r.company}</span>
                  <span className="ml-1.5 text-[10px] text-[var(--text-dim)]">{r.title}</span>
                </div>
                <p className="mt-0.5 text-[11px] text-[var(--text-dim)]">{r.note}</p>
                <div className="mt-1 -ml-1.5 flex flex-wrap items-center">
                  {(r.kind === "follow_up_1" || r.kind === "follow_up_2") && (
                    <button
                      onClick={() => openFor(r.jobId, r.kind as DraftKind)}
                      className={cn(ACTION, "text-[var(--acc)] hover:text-[var(--acc)]")}
                    >
                      write email
                    </button>
                  )}
                  {r.kind === "no_reply" && (
                    <button onClick={() => void moveCardToStage(r.jobId, "Rejected")} className={ACTION}>
                      close application
                    </button>
                  )}
                  <button onClick={() => act(r, "done")} className={ACTION}>
                    done
                  </button>
                  <SnoozeMenu onPick={(until) => act(r, "snooze", until)}>
                    <button className={ACTION}>later</button>
                  </SnoozeMenu>
                  <button onClick={() => act(r, "dismiss")} className={ACTION}>
                    dismiss
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      {drafts.length > 0 && (
        <div className="mt-3 border-t border-[var(--border)] pt-3">
          <SectionTitle count={drafts.length}>Email drafts</SectionTitle>
          {drafts.map((d) => (
            <button
              key={d.id}
              onClick={() => openExisting(d)}
              className="flex w-full items-center justify-between gap-2 rounded px-1.5 py-1.5 text-left font-mono text-[11px] hover:bg-[var(--bg-2)]"
            >
              <span className="truncate text-[var(--text-dim)]">
                <span className="text-[var(--cyan)]">{d.company}</span> · {d.subject}
              </span>
              <span
                className={cn(
                  "shrink-0 text-[10px] text-[var(--text-mute)]",
                  d.status === "failed" && "text-[var(--red)]",
                  d.status === "unknown" && "text-[var(--amber)]",
                )}
              >
                {DRAFT_NOTE[d.status]}
              </span>
            </button>
          ))}
        </div>
      )}
      {dialog}
    </Card>
  );
}
