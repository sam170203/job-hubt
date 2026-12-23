"use client";

import { useJobs } from "@/lib/jobs-context";
import { TimeAgo } from "@/components/term/time-ago";
import { STAGE_META, type ActivityEvent } from "@/lib/types";
import { cn } from "@/lib/utils";

const KIND: Record<string, { glyph: string; tone: string; text: string }> = {
  skipped: { glyph: "×", tone: "text-[var(--text-mute)]", text: "skipped" },
  unskipped: { glyph: "◇", tone: "text-[var(--text-dim)]", text: "brought back" },
  snoozed: { glyph: "◎", tone: "text-[var(--amber)]", text: "snoozed" },
  unsnoozed: { glyph: "◎", tone: "text-[var(--text-dim)]", text: "snooze ended" },
  email_sent: { glyph: "◉", tone: "text-[var(--acc)]", text: "email sent" },
};

function describe(e: ActivityEvent) {
  if (e.kind !== "stage") {
    return KIND[e.kind] ?? { glyph: "·", tone: "text-[var(--text-mute)]", text: e.kind };
  }
  const glyph = e.toStage ? STAGE_META[e.toStage].glyph : "·";
  const tone = e.toStage === "Rejected" ? "text-[var(--red)]" : "text-[var(--acc)]";
  return { glyph, tone, text: e.toStage ? `→ ${e.toStage}` : "removed from tracker" };
}

export function ActivityFeed() {
  const { activity } = useJobs();
  const items = activity.slice(0, 12);

  return (
    <div className="space-y-2 font-mono text-[11px]">
      {items.map((e) => {
        const { glyph, tone, text } = describe(e);
        return (
        <div
          key={e.id}
          className="flex items-start gap-2 rounded-[3px] border border-transparent px-1.5 py-1 transition-colors hover:border-[var(--border)] hover:bg-[var(--bg-1)]"
        >
          <span
            className={cn(
              "mt-px font-mono text-[12px] leading-none",
              tone,
            )}
          >
            {glyph}
          </span>
          <div className="min-w-0 flex-1">
            <div className="truncate text-[var(--text)]">{e.company} {text}</div>
            <div className="truncate text-[10px] text-[var(--text-mute)]">
              {e.title} · <TimeAgo iso={e.ts} />
            </div>
          </div>
        </div>
        );
      })}
      {items.length === 0 && (
        <div className="rounded-[3px] border border-dashed border-[var(--border)] px-3 py-6 text-center text-[10.5px] text-[var(--text-mute)]">
          no activity yet
        </div>
      )}
    </div>
  );
}
