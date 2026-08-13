"use client";

import { useTrackerByStage } from "@/lib/jobs-context";
import { STAGES, STAGE_META } from "@/lib/types";
import { cn } from "@/lib/utils";

const TONE_TEXT: Record<string, string> = {
  cyan: "text-[var(--cyan)]",
  acc: "text-[var(--acc)]",
  amber: "text-[var(--amber)]",
  red: "text-[var(--red)]",
};
const TONE_BG: Record<string, string> = {
  cyan: "bg-[rgba(103,232,249,.40)]",
  acc: "bg-[rgba(74,222,128,.45)]",
  amber: "bg-[rgba(245,217,124,.40)]",
  red: "bg-[rgba(248,113,113,.40)]",
};

export function PipelineBar() {
  const byStage = useTrackerByStage();
  const total = STAGES.reduce((acc, s) => acc + byStage[s].length, 0);

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-7 gap-1">
        {STAGES.map((s) => {
          const count = byStage[s].length;
          const pct = total ? (count / total) * 100 : 0;
          const meta = STAGE_META[s];
          return (
            <div key={s} className="flex flex-col gap-1">
              <div className="flex items-baseline justify-between font-mono text-[10px]">
                <span className={cn("font-medium", TONE_TEXT[meta.color])}>
                  {s.toLowerCase()}
                </span>
                <span className="tabular-nums text-[var(--text-mute)]">
                  {String(count).padStart(2, "0")}
                </span>
              </div>
              <div className="relative h-1.5 overflow-hidden rounded-[1px] bg-[var(--bg-2)]">
                <div
                  className={cn("h-full", TONE_BG[meta.color])}
                  style={{ width: `${Math.max(pct, count ? 8 : 0)}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-7 items-end gap-1 font-mono text-[9.5px] text-[var(--text-mute)]">
        {STAGES.map((s, i) => (
          <div key={s} className="flex items-center gap-1">
            {i < STAGES.length - 1 ? <span>→</span> : <span>✦</span>}
            <span>{STAGE_META[s].glyph}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
