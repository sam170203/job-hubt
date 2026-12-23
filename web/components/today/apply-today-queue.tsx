import { Bookmark, CheckSquare, Clock, ExternalLink, EyeOff } from "lucide-react";
import { SnoozeMenu } from "@/components/today/snooze-menu";
import { cn } from "@/lib/utils";
import type { RecommendationDecision, TodayQueueItem } from "@/lib/types";

export interface ApplyTodayQueueProps {
  items: TodayQueueItem[];
  onApply: (jobId: string) => void;
  onSave: (jobId: string) => void;
  onSkip: (jobId: string) => void;
  onSnooze: (jobId: string, until: string) => void;
  onOpen: (jobId: string) => void;
}

const DECISION_STYLE: Record<
  RecommendationDecision,
  { badge: string; label: string }
> = {
  apply: { badge: "bg-green-950/60 text-green-400 ring-1 ring-green-800/50", label: "apply" },
  consider: { badge: "bg-amber-950/60 text-amber-400 ring-1 ring-amber-800/50", label: "consider" },
  skip: { badge: "bg-red-950/60 text-red-400 ring-1 ring-red-800/50", label: "skip" },
};

function iconButton(className: string) {
  return cn(
    "rounded p-1 text-[var(--text-mute)] transition-colors",
    className,
  );
}

function ApplyTodayRow({
  item,
  onApply,
  onSave,
  onSkip,
  onSnooze,
  onOpen,
}: {
  item: TodayQueueItem;
  onApply: (jobId: string) => void;
  onSave: (jobId: string) => void;
  onSkip: (jobId: string) => void;
  onSnooze: (jobId: string, until: string) => void;
  onOpen: (jobId: string) => void;
}) {
  const { job, recommendation, state } = item;
  const decision = DECISION_STYLE[recommendation.decision] ?? DECISION_STYLE.consider;
  const reasons = recommendation.reasons.slice(0, 3);
  const missing = recommendation.missingSkills.slice(0, 3);
  const alreadyTracked = state?.stage != null;

  return (
    <div className="group grid grid-cols-[5.75rem_1fr_auto] items-center gap-2 py-2">
      {/* score + decision */}
      <div className="flex items-center gap-1.5">
        <span className="font-mono text-[13px] font-medium tabular-nums text-[var(--text)]">
          {recommendation.score}
        </span>
        <span
          className={cn(
            "rounded-full px-1.5 py-0.5 font-mono text-[8.5px] uppercase tracking-wide",
            decision.badge,
          )}
        >
          {decision.label}
        </span>
      </div>

      {/* company + role + evidence */}
      <div className="min-w-0">
        <div className="flex items-baseline gap-1.5">
          <span className="font-mono text-[11px] font-medium text-[var(--cyan)]">
            {job.company}
          </span>
          <span className="truncate font-mono text-[10.5px] text-[var(--text-dim)]">
            {job.title}
          </span>
        </div>
        <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5">
          {reasons.map((r) => (
            <span key={r} className="text-[9px] text-[var(--text-mute)]">
              {r}
            </span>
          ))}
          {recommendation.bestResumeName && (
            <span className="text-[9px] text-sky-400/70">
              {recommendation.bestResumeName}
            </span>
          )}
          {missing.length > 0 && (
            <span className="text-[9px] text-red-400/70">
              missing {missing.join(", ")}
            </span>
          )}
        </div>
      </div>

      {/* actions */}
      <div className="flex items-center gap-0.5 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100 has-[[data-state=open]]:opacity-100 [@media(hover:none)]:opacity-100">
        <button
          onClick={() => onOpen(job.id)}
          title="Open ATS"
          aria-label={`Open ATS ${job.company}`}
          className={iconButton("hover:bg-[var(--bg-2)] hover:text-[var(--text-dim)]")}
        >
          <ExternalLink className="h-3.5 w-3.5" strokeWidth={1.5} />
        </button>
        <button
          onClick={() => onApply(job.id)}
          title="Apply"
          aria-label={`Apply ${job.company}`}
          className={iconButton("hover:bg-[var(--bg-2)] hover:text-green-400")}
        >
          <CheckSquare className="h-3.5 w-3.5" strokeWidth={1.5} />
        </button>
        {!alreadyTracked && (
          <button
            onClick={() => onSave(job.id)}
            title="Save"
          aria-label={`Save ${job.company}`}
            className={iconButton("hover:bg-[var(--bg-2)] hover:text-[var(--text-dim)]")}
          >
            <Bookmark className="h-3.5 w-3.5" strokeWidth={1.5} />
          </button>
        )}
        <button
          onClick={() => onSkip(job.id)}
          title="Skip"
          aria-label={`Skip ${job.company}`}
          className={iconButton("hover:bg-[var(--bg-2)] hover:text-red-400")}
        >
          <EyeOff className="h-3.5 w-3.5" strokeWidth={1.5} />
        </button>
        <SnoozeMenu onPick={(until) => onSnooze(job.id, until)}>
          <button
            title="Snooze"
            aria-label={`Snooze ${job.company}`}
            className={iconButton("hover:bg-[var(--bg-2)] hover:text-[var(--amber)]")}
          >
            <Clock className="h-3.5 w-3.5" strokeWidth={1.5} />
          </button>
        </SnoozeMenu>
      </div>
    </div>
  );
}

export function ApplyTodayQueue({
  items,
  onApply,
  onSave,
  onSkip,
  onSnooze,
  onOpen,
}: ApplyTodayQueueProps) {
  if (items.length === 0) {
    return (
      <div className="py-5 text-center text-[11px] text-[var(--text-mute)]">
        Nothing to apply to right now. New jobs appear here after the next search.
      </div>
    );
  }

  return (
    <div className="divide-y divide-[var(--border-dim)]">
      {items.map((item) => (
        <ApplyTodayRow
          key={item.job.id}
          item={item}
          onApply={onApply}
          onSave={onSave}
          onSkip={onSkip}
          onSnooze={onSnooze}
          onOpen={onOpen}
        />
      ))}
    </div>
  );
}
