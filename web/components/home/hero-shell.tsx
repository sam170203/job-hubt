"use client";

import { useEffect, useState } from "react";
import { useStats } from "@/lib/jobs-context";

const ROTATING = [
  "you are the dispatcher.",
  "signal > noise.",
  "ship resumes, not vibes.",
  "every hour you don’t hunt, the offer drifts.",
  "build · apply · iterate.",
];

function useToday() {
  const [today] = useState<string>(() => {
    const d = new Date();
    return d.toLocaleDateString("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  });
  return today;
}

export function HeroShell() {
  const today = useToday();
  const stats = useStats();
  const [tagIdx, setTagIdx] = useState(0);

  useEffect(() => {
    const t = setInterval(
      () => setTagIdx((i) => (i + 1) % ROTATING.length),
      4400,
    );
    return () => clearInterval(t);
  }, []);

  return (
    <header className="grid-bg relative mb-4 overflow-hidden rounded-md border border-[var(--border)] bg-[var(--bg-1)]/40 px-5 py-6">
      <span className="scan-line" />
      <span className="pointer-events-none absolute top-2 right-3 font-mono text-[10px] text-[var(--text-mute)]">
        terminal://career-os/session/0
      </span>

      <div className="font-mono text-[10.5px] uppercase tracking-[0.20em] text-[var(--text-mute)]">
        <span className="text-[var(--acc)]">$</span> jobos
        <span className="text-[var(--text-dim)]">@{window.location.hostname}</span>
        <span className="text-[var(--text-mute)]"> · </span>
        <span className="text-[var(--text-dim)]">v1.0.0</span>
        {today ? (
          <>
            <span className="text-[var(--text-mute)]"> · </span>
            <span suppressHydrationWarning className="text-[var(--text-dim)]">
              {today}
            </span>
          </>
        ) : null}
      </div>

      <div className="mt-2 flex items-baseline gap-3">
        <h1 className="font-mono text-[40px] leading-none tracking-[-0.01em] text-[var(--text)] text-glow">
          career-os
        </h1>
        <span className="font-mono text-[14px] text-[var(--acc)]/80">
          ./run
        </span>
        <span className="cursor-blink text-[var(--acc)]" />
      </div>

      <div className="mt-2 font-mono text-[12.5px] text-[var(--text-dim)]">
        <span className="text-[var(--text-mute)]">›</span>{" "}
        <span className="italic">{ROTATING[tagIdx]}</span>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-x-6 gap-y-1 font-mono text-[11px] text-[var(--text-dim)] md:grid-cols-4">
        <ReadoutLine label="inbox" value={stats.newJobs} note="unhandled" />
        <ReadoutLine
          label="applied"
          value={stats.appliedToday}
          note="today"
          tone="acc"
        />
        <ReadoutLine
          label="interviews"
          value={stats.interviews}
          note="active"
          tone="amber"
        />
        <ReadoutLine
          label="offers"
          value={stats.offers}
          note="standing"
          tone="acc"
        />
      </div>
    </header>
  );
}

function ReadoutLine({
  label,
  value,
  note,
  tone,
}: {
  label: string;
  value: number | string;
  note: string;
  tone?: "acc" | "amber";
}) {
  const colors = tone === "acc"
    ? "text-[var(--acc)]"
    : tone === "amber"
      ? "text-[var(--amber)]"
      : "text-[var(--text)]";
  return (
    <div className="flex items-baseline gap-2">
      <span className="text-[var(--text-mute)]">[{label}]</span>
      <span className={`tabular-nums font-medium ${colors}`}>{value}</span>
      <span className="text-[var(--text-mute)]">{note}</span>
    </div>
  );
}
