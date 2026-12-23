"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { useStats } from "@/lib/jobs-context";

function pageLabel(path: string): string {
  if (path === "/") return "home";
  if (path.startsWith("/inbox")) return "inbox";
  if (path.startsWith("/tracker")) return "tracker";
  return path.slice(1) || "home";
}

function useNowTicking() {
  const [now, setNow] = useState<Date | null>(() => new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);
  return now;
}

export function StatusBar() {
  const path = usePathname();
  const now = useNowTicking();
  const stats = useStats();
  const label = pageLabel(path);

  return (
    <div className="sticky top-0 z-40 border-b border-[var(--border)] bg-[var(--bg-1)]/85 backdrop-blur supports-[backdrop-filter]:bg-[var(--bg-1)]/65">
      <div className="relative mx-auto flex h-7 max-w-[1600px] items-center gap-3 px-3 font-mono text-[11px] text-[var(--text-dim)]">
        {/* left: brand + session */}
        <div className="flex items-center gap-2">
          <span className="text-[var(--acc)] dot-blink">●</span>
          <span className="font-medium tracking-[0.02em] text-[var(--text)]">
            jobos
          </span>
          <span className="text-[var(--text-mute)]">:</span>
          <span className="text-[var(--acc)]/90">~/{label}</span>
          <span className="ml-1 hidden text-[var(--text-mute)] sm:inline">
            ╱
          </span>
          <span className="hidden text-[var(--text-mute)] sm:inline">
            sess 0
          </span>
        </div>

        {/* spacer */}
        <div className="ml-2 hidden flex-1 items-center gap-3 lg:flex">
          <span className="text-[var(--text-mute)]">│</span>
          <span>
            <span className="text-[var(--text-mute)]">jobs:</span>{" "}
            <span className="text-[var(--text)]">{stats.newJobs}</span>
          </span>
          <span>
            <span className="text-[var(--text-mute)]">applied:</span>{" "}
            <span className="text-[var(--text)]">
              {stats.appliedToday}
              <span className="text-[var(--text-mute)]">/today</span>
            </span>
          </span>
          <span>
            <span className="text-[var(--text-mute)]">interviews:</span>{" "}
            <span className="text-[var(--text)]">{stats.interviews}</span>
          </span>
          <span>
            <span className="text-[var(--text-mute)]">match-avg:</span>{" "}
            <span className="text-[var(--acc)]">
              {stats.matchAvg === null ? "—" : `${(stats.matchAvg * 100).toFixed(0)}%`}
            </span>
          </span>
        </div>

        <div className="flex-1 lg:hidden" />

        {/* right: clock + host */}
        <div className="flex items-center gap-3">
          <span>
            <span className="text-[var(--text-mute)]">host:</span>{" "}
            <span className="text-[var(--text)]">{window.location.hostname}</span>
          </span>
          <span className="text-[var(--text-mute)]">│</span>
          <span suppressHydrationWarning className="tabular-nums text-[var(--text)]">
            {now
              ? now.toLocaleTimeString("en-US", { hour12: false })
              : "--:--:--"}
          </span>
        </div>
      </div>
    </div>
  );
}
