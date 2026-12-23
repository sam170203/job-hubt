"use client";

import { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { fetchWeeklyReview } from "@/lib/api-client";
import { errorMessage } from "@/lib/http";
import { useJobs } from "@/lib/jobs-context";
import type { WeeklyReview } from "@/lib/types";
import { Card, EmptyRow, LoadError, SectionTitle, StatChip } from "@/components/today/today-ui";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

/** Calendar arithmetic on YYYY-MM-DD, free of time zones. */
function addDays(date: string, days: number): string {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

function formatDay(date: string): string {
  return new Date(`${date}T00:00:00Z`).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

function localToday(): string {
  const d = new Date();
  return [d.getFullYear(), d.getMonth() + 1, d.getDate()]
    .map((n) => String(n).padStart(2, "0"))
    .join("-");
}

const NAV_BUTTON =
  "rounded p-1 text-[var(--text-mute)] hover:bg-[var(--bg-2)] hover:text-[var(--text)] disabled:cursor-not-allowed disabled:opacity-30";

export function WeeklyReviewSection() {
  const { revision } = useJobs();
  const [weekOf, setWeekOf] = useState<string | undefined>();
  const [review, setReview] = useState<WeeklyReview | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    let stale = false;
    fetchWeeklyReview(weekOf).then(
      (r) => {
        if (stale) return;
        setReview(r);
        setError(null);
      },
      (err) => !stale && setError(errorMessage(err)),
    );
    return () => {
      stale = true;
    };
  }, [weekOf]);

  useEffect(() => load(), [load, revision]);

  const isCurrent = !review || review.weekEnd >= localToday();
  const responseRate = review?.appliedTotal
    ? Math.round((review.respondedTotal / review.appliedTotal) * 100)
    : null;

  return (
    <Card>
      <SectionTitle
        action={
          review && (
            <div className="flex items-center gap-1 font-mono text-[10.5px] text-[var(--text-dim)]">
              <button
                aria-label="Previous week"
                onClick={() => setWeekOf(addDays(review.weekStart, -7))}
                className={NAV_BUTTON}
              >
                <ChevronLeft className="h-3.5 w-3.5" strokeWidth={1.5} />
              </button>
              <span className="tabular-nums">
                {formatDay(review.weekStart)} – {formatDay(review.weekEnd)}
              </span>
              <button
                aria-label="Next week"
                disabled={isCurrent}
                onClick={() => setWeekOf(addDays(review.weekStart, 7))}
                className={NAV_BUTTON}
              >
                <ChevronRight className="h-3.5 w-3.5" strokeWidth={1.5} />
              </button>
            </div>
          )
        }
      >
        Weekly Review
      </SectionTitle>

      {error ? (
        <LoadError message={error} onRetry={load} />
      ) : !review ? (
        <EmptyRow>Loading…</EmptyRow>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <StatChip label="Applied" value={review.applied} tone="green" />
            <StatChip label="Replies" value={review.responses} tone="blue" />
            <StatChip label="Interviews" value={review.interviews} tone="amber" />
            <StatChip label="Offers" value={review.offers} tone={review.offers ? "green" : "neutral"} />
          </div>

          <dl className="mt-3 grid grid-cols-7 gap-1 text-center font-mono" aria-label="Applied per day">
            {DAYS.map((day, i) => (
              <div key={day}>
                <dt className="text-[10px] text-[var(--text-mute)]">{day}</dt>
                <dd
                  className={
                    review.appliedByDay[i]
                      ? "text-[13px] tabular-nums text-[var(--acc)]"
                      : "text-[13px] tabular-nums text-[var(--text-mute)]"
                  }
                >
                  {review.appliedByDay[i]}
                </dd>
              </div>
            ))}
          </dl>

          <p className="mt-3 border-t border-[var(--border)] pt-3 text-[11px] leading-relaxed text-[var(--text-dim)]">
            Saved {review.saved} · Skipped {review.skipped} · Emails sent {review.followUpsSent} ·
            Reminders done {review.remindersDone} · Rejected {review.rejections}
            {review.resumes.length > 0 && (
              <>
                <br />
                Resumes used: {review.resumes.map((r) => `${r.name} (${r.applied})`).join(", ")}
              </>
            )}
            {responseRate !== null && (
              <>
                <br />
                All time: {review.respondedTotal} of {review.appliedTotal} applications got a reply (
                {responseRate}%)
              </>
            )}
          </p>
        </>
      )}
    </Card>
  );
}
