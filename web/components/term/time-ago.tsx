"use client";

import { useEffect, useState } from "react";

export function timeAgo(iso: string, ref: Date = new Date()): string {
  const dt = new Date(iso).getTime();
  const diff = Math.max(0, ref.getTime() - dt);
  const m = Math.floor(diff / 60_000);
  if (m < 1) return "just now";
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h`;
  const d = Math.floor(h / 24);
  if (d < 30) return `${d}d`;
  const mo = Math.floor(d / 30);
  return `${mo}mo`;
}

export function TimeAgo({ iso }: { iso: string }) {
  const [now, setNow] = useState<Date | null>(() => new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 60_000);
    return () => clearInterval(t);
  }, []);
  return (
    <span suppressHydrationWarning className="tabular-nums">
      {now ? timeAgo(iso, now) : timeAgo(iso, new Date(0))}
    </span>
  );
}
