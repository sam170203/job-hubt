"use client";

import { useJobs } from "@/lib/jobs-context";
import { TimeAgo } from "@/components/term/time-ago";
import { cn } from "@/lib/utils";

const KIND_TONE: Record<string, string> = {
  applied: "text-[var(--acc)]",
  saved: "text-[var(--cyan)]",
  rejected: "text-[var(--text-mute)]",
  stage_changed: "text-[var(--amber)]",
  reply_received: "text-[var(--acc)]",
  interview_scheduled: "text-[var(--amber)]",
};

const KIND_GLYPH: Record<string, string> = {
  applied: "▶",
  saved: "◇",
  rejected: "×",
  stage_changed: "→",
  reply_received: "◉",
  interview_scheduled: "◎",
};

export function ActivityFeed() {
  const { activity } = useJobs();
  const items = activity.slice(0, 12);

  return (
    <div className="space-y-2 font-mono text-[11px]">
      {items.map((e) => (
        <div
          key={e.id}
          className="flex items-start gap-2 rounded-[3px] border border-transparent px-1.5 py-1 transition-colors hover:border-[var(--border)] hover:bg-[var(--bg-1)]"
        >
          <span
            className={cn(
              "mt-px font-mono text-[12px] leading-none",
              KIND_TONE[e.kind] ?? "text-[var(--text-mute)]",
            )}
          >
            {KIND_GLYPH[e.kind] ?? "·"}
          </span>
          <div className="min-w-0 flex-1">
            <div className="truncate text-[var(--text)]">{e.label}</div>
            <div className="text-[10px] text-[var(--text-mute)]">
              <TimeAgo iso={e.ts} /> ago · src:user
            </div>
          </div>
        </div>
      ))}
      {items.length === 0 && (
        <div className="rounded-[3px] border border-dashed border-[var(--border)] px-3 py-6 text-center text-[10.5px] text-[var(--text-mute)]">
          no activity yet
        </div>
      )}
    </div>
  );
}
