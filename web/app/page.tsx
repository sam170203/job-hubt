"use client";

import { HeroShell } from "@/components/home/hero-shell";
import { StatCard } from "@/components/home/stat-card";
import { WidgetCard } from "@/components/home/widget-card";
import { PipelineBar } from "@/components/home/pipeline-bar";
import { ActivityFeed } from "@/components/home/activity-feed";
import { InboxPreview } from "@/components/home/inbox-preview";
import { SyncWidget } from "@/components/home/sync-widget";
import { countByDay, useJobs, useStats } from "@/lib/jobs-context";
import Link from "next/link";
import { Inbox, Kanban } from "lucide-react";

export default function HomePage() {
  const stats = useStats();
  const { jobs, states } = useJobs();
  const percent = (v: number | null) => (v === null ? "—" : Math.round(v * 100));

  return (
    <div className="mx-auto max-w-[1400px] px-4 py-5">
      <HeroShell />

      {/* stat grid */}
      <section className="mb-4 grid gap-3 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="inbox / new"
          value={stats.newJobs}
          tone="cyan"
          spark={countByDay(jobs.map((j) => j.discoveredAt))}
          delta="found per day · last 10 days"
        />
        <StatCard
          label="applied / today"
          value={stats.appliedToday}
          tone="acc"
          spark={countByDay(Object.values(states).map((s) => s.appliedAt))}
          delta={`${stats.activeApplications} active · last 10 days`}
        />
        <StatCard
          label="match avg"
          value={percent(stats.matchAvg)}
          unit={stats.matchAvg === null ? undefined : "%"}
          tone="acc"
          delta={`from ${stats.scoredJobs} scored jobs`}
        />
        <StatCard
          label="interview rate"
          value={percent(stats.interviewRate)}
          unit={stats.interviewRate === null ? undefined : "%"}
          tone="amber"
          delta="interviews ÷ applications · all time"
        />
      </section>

      {/* row: pipeline + activity */}
      <section className="mb-4 grid gap-3 lg:grid-cols-3">
        <WidgetCard
          title="pipeline"
          hint="// 7-stage funnel"
          className="lg:col-span-2"
          asideRight={
            <Link
              href="/tracker"
              className="flex items-center gap-1 text-[10.5px] text-[var(--text-dim)] hover:text-[var(--acc)]"
            >
              <Kanban className="h-3 w-3" strokeWidth={1.5} />
              open tracker
            </Link>
          }
        >
          <PipelineBar />
        </WidgetCard>

        <WidgetCard
          title="activity"
          hint="// stream"
          asideRight={
            <span className="font-mono text-[10px] text-[var(--text-mute)]">
              tail -f events
            </span>
          }
        >
          <ActivityFeed />
        </WidgetCard>
      </section>

      {/* row: inbox preview + data sync */}
      <section className="mb-4 grid gap-3 lg:grid-cols-3">
        <WidgetCard
          title="inbox preview"
          hint="// top unhandled"
          className="lg:col-span-2"
          asideRight={
            <Link
              href="/inbox"
              className="flex items-center gap-1 text-[10.5px] text-[var(--text-dim)] hover:text-[var(--acc)]"
            >
              <Inbox className="h-3 w-3" strokeWidth={1.5} />
              open inbox
            </Link>
          }
        >
          <InboxPreview />
        </WidgetCard>

        <WidgetCard title="data sync" hint="// job sources">
          <SyncWidget />
        </WidgetCard>
      </section>

      {/* footer */}
      <footer className="font-mono text-[10px] text-[var(--text-mute)]">
        <div className="ascii-rule">
          ────────────────────────────────────────────────────────────────────────────────
        </div>
        <div className="mt-2 flex items-center justify-between">
          <span>jobos · v1.0.0</span>
          <span>
            <span className="text-[var(--acc)]">●</span> built for hunting ·{" "}
            <span className="text-[var(--text-dim)]">⌘ K</span> for everything
          </span>
        </div>
      </footer>
    </div>
  );
}

