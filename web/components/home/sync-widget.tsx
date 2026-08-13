"use client";

import { RefreshCw } from "lucide-react";
import { useJobs } from "@/lib/jobs-context";
import { TimeAgo } from "@/components/term/time-ago";
import { cn } from "@/lib/utils";

export function SyncWidget() {
  const { syncStatus, syncMeta, triggerSync } = useJobs();

  const isSyncing = syncStatus === "syncing";

  return (
    <div className="rounded-[4px] border border-[var(--border)] bg-[var(--bg-1)]/40 p-3 font-mono">
      {/* header */}
      <div className="mb-2.5 flex items-center justify-between">
        <span className="text-[9.5px] uppercase tracking-[0.12em] text-[var(--text-mute)]">
          latest sync
        </span>
        <button
          onClick={triggerSync}
          disabled={isSyncing}
          className={cn(
            "flex items-center gap-1 rounded-[2px] border border-[var(--border-bright)] px-1.5 py-0.5 text-[9.5px] text-[var(--text-mute)] transition-colors",
            isSyncing
              ? "cursor-not-allowed opacity-50"
              : "hover:border-[var(--acc)]/50 hover:text-[var(--acc)]",
          )}
        >
          <RefreshCw
            className={cn("h-2.5 w-2.5", isSyncing && "animate-spin")}
            strokeWidth={1.5}
          />
          {isSyncing ? "syncing…" : "refresh"}
        </button>
      </div>

      {/* rows */}
      <div className="space-y-1.5 text-[11px]">
        <SyncRow
          label="last sync"
          value={
            syncMeta.syncedAt ? (
              <>
                <TimeAgo iso={syncMeta.syncedAt} /> ago
              </>
            ) : (
              <span className="text-[var(--text-mute)]">never</span>
            )
          }
          tone={syncStatus === "error" ? "red" : "default"}
        />
        <SyncRow
          label="jobs found today"
          value={
            <span className={syncMeta.newToday > 0 ? "text-[var(--acc)]" : ""}>
              {syncMeta.newToday}
            </span>
          }
        />
        <SyncRow
          label="new since last visit"
          value={
            <span className={syncMeta.newSinceVisit > 0 ? "text-[var(--cyan)]" : ""}>
              {syncMeta.newSinceVisit}
            </span>
          }
        />
        <SyncRow
          label="total indexed"
          value={syncMeta.jobCount > 0 ? syncMeta.jobCount : "—"}
        />
      </div>

      {/* status line */}
      <div className="mt-2.5 flex items-center gap-1.5 text-[9.5px] text-[var(--text-mute)]">
        <span
          className={cn(
            "h-1.5 w-1.5 rounded-full",
            isSyncing
              ? "animate-pulse bg-[var(--amber)]"
              : syncStatus === "error"
                ? "bg-[var(--red)]"
                : syncMeta.syncedAt
                  ? "bg-[var(--acc)]"
                  : "bg-[var(--border-bright)]",
          )}
        />
        {isSyncing
          ? "fetching fastapi · sqlite…"
          : syncStatus === "error"
            ? "sync failed — check connection"
            : syncMeta.syncedAt
              ? `fastapi · sqlite · ${syncMeta.jobCount} indexed`
              : "waiting for first sync"}
      </div>
    </div>
  );
}

function SyncRow({
  label,
  value,
  tone,
}: {
  label: string;
  value: React.ReactNode;
  tone?: "red" | "default";
}) {
  return (
    <div className="flex items-center justify-between gap-2">
      <span className="text-[var(--text-mute)]">{label}</span>
      <span
        className={cn(
          "tabular-nums",
          tone === "red" ? "text-[var(--red)]" : "text-[var(--text)]",
        )}
      >
        {value}
      </span>
    </div>
  );
}
