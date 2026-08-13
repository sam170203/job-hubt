"use client";

import { HeroShell } from "@/components/home/hero-shell";
import { StatCard } from "@/components/home/stat-card";
import { WidgetCard } from "@/components/home/widget-card";
import { PipelineBar } from "@/components/home/pipeline-bar";
import { ActivityFeed } from "@/components/home/activity-feed";
import { InboxPreview } from "@/components/home/inbox-preview";
import { SyncWidget } from "@/components/home/sync-widget";
import { useStats } from "@/lib/jobs-context";
import Link from "next/link";
import { Inbox, Kanban } from "lucide-react";

export default function HomePage() {
  const stats = useStats();
  const matchPct = Math.round(stats.matchAvg * 100);
  const interviewPct = Math.round(stats.interviewRate * 100);

  return (
    <div className="mx-auto max-w-[1400px] px-4 py-5">
      <HeroShell />

      {/* stat grid */}
      <section className="mb-4 grid gap-3 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="inbox / new"
          value={stats.newJobs}
          tone="cyan"
          spark={[4, 6, 8, 5, 7, 11, 12, 9, 14, stats.newJobs]}
          delta={`▲ unhandled · src:5 scrapers`}
        />
        <StatCard
          label="applied / today"
          value={stats.appliedToday}
          tone="acc"
          spark={[0, 1, 1, 2, 1, 3, 2, 4, 2, stats.appliedToday + 1]}
          delta={`■ tracker · ${stats.totalApplications} active`}
        />
        <StatCard
          label="match avg"
          value={matchPct}
          unit="%"
          tone="acc"
          spark={[62, 65, 71, 74, 68, 77, 80, 82, 81, matchPct]}
          delta={`▲ resume × jd cosine fit`}
        />
        <StatCard
          label="interview rate"
          value={interviewPct}
          unit="%"
          tone="amber"
          spark={[0, 5, 5, 10, 12, 18, 22, 30, 28, interviewPct]}
          delta={`interviews ÷ applications · 7d`}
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

      {/* row: inbox preview + ai insights placeholder */}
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

        <WidgetCard title="data sync" hint="// greenhouse · lever">
          <SyncWidget />
        </WidgetCard>
      </section>

      {/* footer */}
      <footer className="font-mono text-[10px] text-[var(--text-mute)]">
        <div className="ascii-rule">
          ────────────────────────────────────────────────────────────────────────────────
        </div>
        <div className="mt-2 flex items-center justify-between">
          <span>jobos · phase 1 mvp · localStorage · 25 seeded jobs</span>
          <span>
            <span className="text-[var(--acc)]">●</span> built for hunting ·{" "}
            <span className="text-[var(--text-dim)]">⌘ K</span> for everything
          </span>
        </div>
      </footer>
    </div>
  );
}

